#!/usr/bin/env python3
"""
Build a judge packet: what the web-design judge sees of one version of a page.

A packet is a folder:

  manifest.json        judge-packet/v1: target, viewports, files, sha256 hashes
  brief.md             the brief the page answers
  shots/phone-first.png    390x844, first viewport
  shots/phone-full.png     390 wide, full page (cut at --max-full-height)
  shots/desktop-first.png  1440x900, first viewport
  shots/desktop-full.png   1440 wide, full page (cut at --max-full-height)
  code/page.html       rendered DOM (or the source file in --code-only mode)
  code/styles.css      same-origin stylesheets, concatenated

Code and pictures together judge better than either alone (WebDevJudge,
arXiv 2510.18560), so a packet carries both.

Usage:
  uv run --with playwright python3 scripts/judge_packet.py TARGET \
      --brief brief.md --out packets/v2 [--label v2] [--offline]
  python3 scripts/judge_packet.py page.html --brief brief.md \
      --out packets/v2 --code-only

  TARGET  http(s) URL, a directory (served locally; --page picks the file),
          or a path to an .html file. Use the built output, not the source.

Browser: Playwright's bundled Chromium when it is installed, otherwise the
local Google Chrome (channel "chrome"). This script downloads nothing.
--offline blocks every request that does not go to the local server.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "judge-packet/v1"
VIEWPORTS = [
    {"name": "phone", "width": 390, "height": 844},
    {"name": "desktop", "width": 1440, "height": 900},
]
MAX_CODE_BYTES = 150_000


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cap_text(text: str, limit: int = MAX_CODE_BYTES) -> tuple[str, bool]:
    data = text.encode("utf-8")
    if len(data) <= limit:
        return text, False
    cut = data[:limit].decode("utf-8", errors="ignore")
    return cut + "\n<!-- judge-packet: truncated at %d bytes -->\n" % limit, True


def launch(playwright):
    try:
        return playwright.chromium.launch()
    except Exception:
        # No bundled browser: use the installed Chrome instead of downloading one.
        return playwright.chromium.launch(channel="chrome")


LINK_TAG = re.compile(r"<link\b[^>]*>", re.I)
TAG_ATTR = re.compile(r"""([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))""")


def stylesheet_hrefs(html: str) -> list[str]:
    """hrefs of <link rel="stylesheet"> tags, whatever the attribute order."""
    hrefs = []
    for tag in LINK_TAG.findall(html):
        attrs = {m.group(1).lower(): next(v for v in m.group(2, 3, 4) if v is not None) for m in TAG_ATTR.finditer(tag)}
        if "stylesheet" in attrs.get("rel", "").lower().split() and attrs.get("href"):
            hrefs.append(attrs["href"])
    return hrefs


def local_css(html_path: Path, html: str) -> str:
    parts = []
    for href in stylesheet_hrefs(html):
        if re.match(r"^[a-z]+:", href) or href.startswith("//"):
            continue
        css_path = (html_path.parent / href.split("?")[0]).resolve()
        if css_path.is_file():
            parts.append(f"/* {href} */\n" + css_path.read_text(encoding="utf-8", errors="replace"))
    return "\n\n".join(parts)


def capture(url: str, out: Path, max_full_height: int, offline: bool) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Playwright is missing. Run with: uv run --with playwright python3 scripts/judge_packet.py ... "
                 "(or judge_pair.py under the same uv command), or pass --code-only.")

    shots = out / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    result: dict = {"viewports": []}
    with sync_playwright() as playwright:
        browser = launch(playwright)
        result["browser"] = f"chromium {browser.version}"
        html, css = "", ""
        for viewport in VIEWPORTS:
            page = browser.new_page(viewport={"width": viewport["width"], "height": viewport["height"]})
            if offline:
                local_prefix = url.split("/", 3)[:3]
                origin = "/".join(local_prefix)
                page.route(
                    "**/*",
                    lambda route: route.continue_()
                    if route.request.url.startswith(origin) or route.request.url.startswith("data:")
                    else route.abort(),
                )
            page.goto(url, wait_until="load")
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except Exception:
                pass
            # Scroll through once so lazy media loads, then return to the top.
            page.evaluate(
                """async () => {
                    const step = innerHeight * 0.8;
                    for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
                        scrollTo(0, y); await new Promise(r => setTimeout(r, 120));
                    }
                    scrollTo(0, 0); await new Promise(r => setTimeout(r, 300));
                }"""
            )
            name = viewport["name"]
            first = shots / f"{name}-first.png"
            full = shots / f"{name}-full.png"
            page.screenshot(path=str(first), animations="disabled")
            height = page.evaluate("document.documentElement.scrollHeight")
            clip_height = min(height, max_full_height)
            page.screenshot(
                path=str(full),
                full_page=True,
                animations="disabled",
                clip={"x": 0, "y": 0, "width": viewport["width"], "height": clip_height},
            )
            result["viewports"].append(
                {
                    **viewport,
                    "first": f"shots/{name}-first.png",
                    "full": f"shots/{name}-full.png",
                    "page_height": height,
                    "full_truncated": height > max_full_height,
                }
            )
            if not html:
                html = page.evaluate("document.documentElement.outerHTML")
                css = page.evaluate(
                    """async () => {
                        const out = [];
                        for (const link of document.querySelectorAll('link[rel~="stylesheet"]')) {
                            try {
                                if (new URL(link.href).origin !== location.origin) continue;
                                out.push('/* ' + link.getAttribute('href') + ' */\\n' + await (await fetch(link.href)).text());
                            } catch (e) {}
                        }
                        return out.join('\\n\\n');
                    }"""
                )
            page.close()
        browser.close()
    result["html"], result["css"] = "<!DOCTYPE html>\n" + html, css
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a judge packet (screenshots + code + brief).")
    ap.add_argument("target")
    ap.add_argument("--brief", required=True, help="markdown or text file with the brief")
    ap.add_argument("--out", required=True, help="packet folder to create (must not exist)")
    ap.add_argument("--page", default="index.html", help="file to open when TARGET is a directory")
    ap.add_argument("--label", default="", help="version label, e.g. v2")
    ap.add_argument("--max-full-height", type=int, default=6000)
    ap.add_argument("--offline", action="store_true", help="block requests that leave the local server")
    ap.add_argument("--code-only", action="store_true",
                    help="no browser: copy the HTML file and its local CSS (CI and quick checks)")
    args = ap.parse_args()

    out = Path(args.out)
    if out.exists():
        sys.exit(f"Packet folder already exists: {out}")
    brief_path = Path(args.brief)
    if not brief_path.is_file():
        sys.exit(f"Brief not found: {brief_path}")

    out.mkdir(parents=True)
    (out / "code").mkdir()
    shutil.copyfile(brief_path, out / "brief.md")

    manifest: dict = {
        "schema_version": SCHEMA_VERSION,
        "label": args.label,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target": args.target,
        "brief": "brief.md",
        "viewports": [],
        "code": {},
    }

    if args.code_only:
        source = Path(args.target)
        if source.is_dir():
            source = source / args.page
        if not source.is_file():
            sys.exit(f"--code-only needs an HTML file or folder: {args.target}")
        html = source.read_text(encoding="utf-8", errors="replace")
        css = local_css(source, html)
        manifest["mode"] = "code-only"
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from rendered_qa import serve  # local helper: serves a folder on 127.0.0.1

        url, kind = serve(args.target, args.page)
        captured = capture(url, out, args.max_full_height, args.offline)
        html, css = captured["html"], captured["css"]
        manifest.update(mode="rendered", target_kind=kind, browser=captured["browser"],
                        viewports=captured["viewports"], offline=args.offline)

    html, html_cut = cap_text(html)
    css, css_cut = cap_text(css)
    (out / "code" / "page.html").write_text(html, encoding="utf-8")
    (out / "code" / "styles.css").write_text(css, encoding="utf-8")
    manifest["code"] = {"html": "code/page.html", "css": "code/styles.css",
                        "html_truncated": html_cut, "css_truncated": css_cut}

    manifest["sha256"] = {
        str(path.relative_to(out)): sha256(path)
        for path in sorted(out.rglob("*"))
        if path.is_file() and path.name != "manifest.json"
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Judge packet written: {out} ({manifest['mode']}, {len(manifest['sha256'])} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
