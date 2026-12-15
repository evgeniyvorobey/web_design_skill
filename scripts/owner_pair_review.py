#!/usr/bin/env python3
"""
Blind pairwise review by the owner: the human judge.

build    copies the screenshots of two judge packets into a review folder,
         puts them on a random side (left / right), and writes review.html.
         The page shows phone and desktop shots side by side, the brief,
         three choices and a notes field. It names no version. The side
         mapping goes to key.json: do not open it before choosing.
resolve  reads the verdict file saved from the page and maps left / right
         back to A (previous) and B (new). Output: judge-pair-result/v1
         with "judge": "owner".

Nothing leaves the machine. Open review.html in any browser.

Usage:
  python3 scripts/owner_pair_review.py build --a packets/v1 --b packets/v2 --out review/
  python3 scripts/owner_pair_review.py resolve review/ ~/Downloads/verdict.json --out pair-owner.json
"""
from __future__ import annotations

import argparse
import html
import json
import secrets
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SHOTS = [("phone", "first"), ("phone", "full"), ("desktop", "first"), ("desktop", "full")]


def fail(message: str) -> None:
    print(f"[FAIL] {message}", file=sys.stderr)
    raise SystemExit(1)


def manifest(packet: Path) -> dict:
    path = packet / "manifest.json"
    if not path.is_file():
        fail(f"Not a judge packet: {packet}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("mode") != "rendered":
        fail(f"{packet}: owner review needs screenshots; build the packet without --code-only")
    return data


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blind review</title>
<style>
:root{{color-scheme:light dark}}
body{{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:Canvas;color:CanvasText}}
header,main{{max-width:1500px;margin:0 auto;padding:16px}}
h1{{font-size:24px;margin:0 0 8px}}
details{{margin:8px 0 16px}}
pre{{white-space:pre-wrap;font:14px/1.5 ui-monospace,Menlo,monospace}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 16px}}
button{{font:inherit;padding:10px 16px;min-height:44px;border:2px solid CanvasText;background:Canvas;color:CanvasText;border-radius:6px;cursor:pointer}}
button[aria-pressed=true]{{background:CanvasText;color:Canvas}}
button:focus-visible,textarea:focus-visible{{outline:3px solid Highlight;outline-offset:2px}}
.pair{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}}
figure{{margin:0}} figcaption{{font-weight:700;margin-bottom:6px}}
.pair img{{width:100%;height:auto;border:1px solid GrayText;display:none}}
.pair img.on{{display:block}}
.phone .pair img{{max-width:390px}}
textarea{{width:100%;min-height:90px;font:inherit}}
#out{{display:none}}
</style></head><body>
<header><h1>Which version would you ship?</h1>
<p>The sides are random. Look at both widths, then choose. Do not open <code>key.json</code> before you choose.</p>
<details><summary>Brief</summary><pre>{brief}</pre></details>
<div class="tabs" role="group" aria-label="View">{tabs}</div></header>
<main id="view" class="phone"><div class="pair">
<figure><figcaption>Left</figcaption>{left}</figure>
<figure><figcaption>Right</figcaption>{right}</figure>
</div>
<h2>Your choice</h2>
<div class="tabs" role="group" aria-label="Choice">
<button type="button" data-pick="left" aria-pressed="false">Left is better</button>
<button type="button" data-pick="tie" aria-pressed="false">No real difference</button>
<button type="button" data-pick="right" aria-pressed="false">Right is better</button></div>
<label for="notes">Why (one or two lines)</label>
<textarea id="notes"></textarea>
<p><button type="button" id="save">Save verdict.json</button></p>
<div id="out"><p>If the download did not start, copy this text into <code>verdict.json</code>:</p><pre id="json"></pre></div>
</main>
<script>
{{
const review = {review_id};
let pick = null;
const shots = document.querySelectorAll('.pair img');
function show(view) {{
  shots.forEach(img => img.classList.toggle('on', img.dataset.view === view));
  document.querySelectorAll('[data-view-btn]').forEach(b => b.setAttribute('aria-pressed', b.dataset.viewBtn === view));
  document.getElementById('view').className = view.startsWith('phone') ? 'phone' : 'desktop';
}}
document.querySelectorAll('[data-view-btn]').forEach(b => b.addEventListener('click', () => show(b.dataset.viewBtn)));
document.querySelectorAll('[data-pick]').forEach(b => b.addEventListener('click', () => {{
  pick = b.dataset.pick;
  document.querySelectorAll('[data-pick]').forEach(x => x.setAttribute('aria-pressed', x === b));
}}));
document.getElementById('save').addEventListener('click', () => {{
  if (!pick) {{ alert('Choose left, right, or no real difference first.'); return; }}
  const verdict = {{schema_version: 'owner-pair-verdict/v1', review_id: review, choice: pick,
    notes: document.getElementById('notes').value, saved_at: new Date().toISOString()}};
  const text = JSON.stringify(verdict, null, 2);
  document.getElementById('json').textContent = text;
  document.getElementById('out').style.display = 'block';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], {{type: 'application/json'}}));
  a.download = 'verdict.json'; a.click();
}});
show('phone-first');
}}
</script></body></html>
"""


def build(args: argparse.Namespace) -> None:
    a_manifest, b_manifest = manifest(args.a), manifest(args.b)
    brief_a = (args.a / a_manifest.get("brief", "brief.md")).read_text(encoding="utf-8")
    brief_b = (args.b / b_manifest.get("brief", "brief.md")).read_text(encoding="utf-8")
    if brief_a.strip() != brief_b.strip():
        fail("The two packets answer different briefs")
    out: Path = args.out
    if out.exists():
        fail(f"Review folder already exists: {out}")
    (out / "img").mkdir(parents=True)

    left_side = secrets.choice(["A", "B"])
    sides = {"left": left_side, "right": "B" if left_side == "A" else "A"}
    packets = {"A": (args.a, a_manifest), "B": (args.b, b_manifest)}
    columns = {}
    for position, side in sides.items():
        packet, data = packets[side]
        tags = []
        for viewport in data.get("viewports", []):
            for kind in ("first", "full"):
                source = packet / viewport[kind]
                target = f"img/{position}-{viewport['name']}-{kind}.png"
                shutil.copyfile(source, out / target)
                tags.append(
                    f'<img src="{target}" data-view="{viewport["name"]}-{kind}" '
                    f'alt="{position} version, {viewport["name"]} {viewport["width"]}px, '
                    f'{"first viewport" if kind == "first" else "full page"}">'
                )
        columns[position] = "\n".join(tags)

    tabs = "".join(
        f'<button type="button" data-view-btn="{name}-{kind}" aria-pressed="false">'
        f'{name.title()} · {"first screen" if kind == "first" else "full page"}</button>'
        for name, kind in SHOTS
    )
    review_id = secrets.token_hex(6)
    (out / "review.html").write_text(
        PAGE.format(brief=html.escape(brief_a), tabs=tabs, left=columns["left"], right=columns["right"],
                    review_id=json.dumps(review_id)),
        encoding="utf-8",
    )
    key = {"schema_version": "owner-pair-key/v1", "review_id": review_id, "sides": sides,
           "a": str(args.a.resolve()), "b": str(args.b.resolve())}
    (out / "key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Open {out / 'review.html'} and save verdict.json; then run `resolve`.")


def resolve(args: argparse.Namespace) -> None:
    key = json.loads((args.review / "key.json").read_text(encoding="utf-8"))
    verdict = json.loads(args.verdict.read_text(encoding="utf-8"))
    if verdict.get("schema_version") != "owner-pair-verdict/v1":
        fail("Not an owner verdict file")
    if verdict.get("review_id") != key["review_id"]:
        fail("The verdict belongs to another review (review_id differs)")
    choice = verdict.get("choice")
    if choice not in {"left", "right", "tie"}:
        fail("choice must be left, right or tie")
    side = "tie" if choice == "tie" else key["sides"][choice]
    result = {
        "schema_version": "judge-pair-result/v1",
        "judge": "owner",
        "a": key["a"],
        "b": key["b"],
        "verdict": side,
        "consistent": True,
        "runs": [{"order": f"left={key['sides']['left']}", "preferred_side": side}],
        "reasons": [verdict.get("notes", "")] if verdict.get("notes") else [],
        "resolved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (args.out.write_text(text + "\n", encoding="utf-8") if args.out else print(text))
    print(f"[OK] Owner verdict: {side}", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description="Blind owner review of two judge packets.")
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--a", type=Path, required=True, help="packet of the previous version")
    b.add_argument("--b", type=Path, required=True, help="packet of the new version")
    b.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("resolve")
    r.add_argument("review", type=Path)
    r.add_argument("verdict", type=Path)
    r.add_argument("--out", type=Path)
    args = ap.parse_args()
    build(args) if args.command == "build" else resolve(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
