#!/usr/bin/env python3
"""
Pairwise judging of two versions of one page (A = previous, B = new).

Each pair is judged twice, once in each order (A first, then B first). A
verdict counts only when both orders pick the same side; otherwise the
result is a tie. LLM judges favour a position, and instructions alone do not
remove that bias (WebDevJudge, arXiv 2510.18560); the swap does.

Inputs are judge packets from scripts/judge_packet.py, or a pairwise fixture
folder (examples/evals/pairwise/<name>/ with brief.md, a.html, b.html,
expected.json) from which packets are built on the fly.

The judge is any command that reads request JSONL on stdin and writes
output JSONL on stdout (the same process contract as run_rubric_judge.py):

  request  {"schema_version": "judge-pair-request/v1", "id", "messages",
            "images": [{"label", "path"}]}
  output   {"id", "judge": {"preferred": "first|second|tie",
            "confidence": "low|medium|high",
            "dimension_preferences": {<dimension>: "first|second|tie"},
            "ship_gate": {"first": {"status", "floor_failures"},
                          "second": {"status", "floor_failures"}},
            "reasons": [..]}}

Request ids are opaque and requests name no side, so the judge cannot learn
which version is the new one.

Usage:
  python3 scripts/judge_pair.py --a packets/v1 --b packets/v2 \
      --judge-command "python3 scripts/judges/codex_judge.py" --out pair.json
  python3 scripts/judge_pair.py --a packets/v1 --b packets/v2 \
      --export-jsonl pair-requests.jsonl          # writes pair-requests.key.json too
  python3 scripts/judge_pair.py --key pair-requests.key.json \
      --judge-output pair-outputs.jsonl --out pair.json
  python3 scripts/judge_pair.py --all-fixtures --code-only --include-expected \
      --judge-command "python3 scripts/rubric_judge_oracle_agent.py"   # CI self-test
"""
from __future__ import annotations

import argparse
import json
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from run_rubric_judge import (  # noqa: E402  (local module)
    DIMENSIONS,
    extract_json_from_text,
    extract_text,
    judge_visible_rubric,
)

REQUEST_SCHEMA_VERSION = "judge-pair-request/v1"
RESULT_SCHEMA_VERSION = "judge-pair-result/v1"
FIXTURE_DIR = ROOT / "examples" / "evals" / "pairwise"
AI_LOOK_PATH = ROOT / "docs" / "ai-look-tells.md"
CHOICES = {"first", "second", "tie"}


def fail(message: str) -> None:
    print(f"[FAIL] {message}", file=sys.stderr)
    raise SystemExit(1)


def read_packet(path: Path) -> dict[str, Any]:
    manifest_path = path / "manifest.json"
    if not manifest_path.is_file():
        fail(f"Not a judge packet (no manifest.json): {path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "judge-packet/v1":
        fail(f"{path}: expected judge-packet/v1")
    code = manifest.get("code", {})
    return {
        "dir": path.resolve(),
        "manifest": manifest,
        "brief": (path / manifest.get("brief", "brief.md")).read_text(encoding="utf-8"),
        "html": (path / code.get("html", "code/page.html")).read_text(encoding="utf-8"),
        "css": (path / code.get("css", "code/styles.css")).read_text(encoding="utf-8"),
    }


def build_packets(fixture: Path, work: Path, code_only: bool, offline: bool) -> tuple[Path, Path]:
    packets = []
    for side in ("a", "b"):
        out = work / f"{fixture.name}-{side}"
        command = [sys.executable, str(ROOT / "scripts" / "judge_packet.py"), str(fixture / f"{side}.html"),
                   "--brief", str(fixture / "brief.md"), "--out", str(out), "--label", side]
        if code_only:
            command.append("--code-only")
        if offline:
            command.append("--offline")
        done = subprocess.run(command, capture_output=True, text=True)
        if done.returncode != 0:
            fail(f"judge_packet.py failed for {fixture.name}/{side}:\n{done.stderr.strip()}")
        packets.append(out)
    return packets[0], packets[1]


def system_prompt() -> str:
    return (
        "You are a strict, independent web design judge comparing two versions of one page "
        "that answer the same brief. Check the Floor of the ship gate for each version first, "
        "then compare craft on the rubric dimensions. Prefer the version a careful senior "
        "designer would ship for this brief. Do not reward polish that comes from a default "
        "AI look on axes the brief left free. Position carries no information: the order of "
        "the versions is random. Return only valid JSON with the requested schema."
    )


def user_prompt(first: dict[str, Any], second: dict[str, Any]) -> str:
    ai_look = AI_LOOK_PATH.read_text(encoding="utf-8")
    shape = {
        "preferred": "first | second | tie",
        "confidence": "low | medium | high",
        "dimension_preferences": {dimension: "first | second | tie" for dimension in DIMENSIONS},
        "ship_gate": {
            "first": {"status": "pass | blocked | unverified", "floor_failures": ["Floor item — evidence"]},
            "second": {"status": "pass | blocked | unverified", "floor_failures": ["Floor item — evidence"]},
        },
        "reasons": ["specific, evidence-based reason", "specific, evidence-based reason"],
        "screenshots_viewed": "number of attached screenshots you actually looked at",
    }
    return (
        "# Task\nCompare the first and the second version of the page below. The screenshots "
        "attached to this request are labelled with the version and the viewport. Look at every "
        "screenshot before you decide; report how many you looked at in `screenshots_viewed`.\n\n"
        f"# Brief\n{first['brief']}\n\n"
        f"# Rubric\n{judge_visible_rubric()}\n\n"
        f"# AI-look tells\n{ai_look}\n\n"
        f"# First version: HTML\n```html\n{first['html']}\n```\n\n"
        f"# First version: CSS\n```css\n{first['css']}\n```\n\n"
        f"# Second version: HTML\n```html\n{second['html']}\n```\n\n"
        f"# Second version: CSS\n```css\n{second['css']}\n```\n\n"
        "# Required JSON output\n" + json.dumps(shape, indent=2, ensure_ascii=False) + "\n"
    )


def images(packet: dict[str, Any], position: str) -> list[dict[str, str]]:
    out = []
    for viewport in packet["manifest"].get("viewports", []):
        for kind in ("first", "full"):
            rel = viewport.get(kind)
            if rel:
                label = f"{position} version, {viewport['name']} {viewport['width']}px, " + (
                    "first viewport" if kind == "first" else "full page"
                )
                out.append({"label": label, "path": str(packet["dir"] / rel)})
    return out


def stage_images(entries: list[dict[str, str]], folder: Path) -> list[dict[str, str]]:
    """Copy images to neutral names: packet folder names (v1, new, b) must not reach the judge."""
    folder.mkdir(parents=True, exist_ok=True)
    staged = []
    for index, entry in enumerate(entries, start=1):
        target = folder / f"{index}.png"
        shutil.copyfile(entry["path"], target)
        staged.append({"label": entry["label"], "path": str(target.resolve())})
    return staged


def build_requests(
    a: dict[str, Any], b: dict[str, Any], expected: dict[str, Any] | None, stage: Path
) -> tuple[list[dict], dict]:
    if a["brief"].strip() != b["brief"].strip():
        fail("The two packets answer different briefs")
    requests, key = [], {"schema_version": "judge-pair-key/v1", "a": str(a["dir"]), "b": str(b["dir"]), "orders": {}}
    for order in ("AB", "BA"):
        first, second = (a, b) if order == "AB" else (b, a)
        request_id = "pair-" + secrets.token_hex(5)
        record: dict[str, Any] = {
            "schema_version": REQUEST_SCHEMA_VERSION,
            "id": request_id,
            "messages": [
                {"role": "system", "content": system_prompt()},
                {"role": "user", "content": user_prompt(first, second)},
            ],
            "images": stage_images(images(first, "first") + images(second, "second"), stage / request_id),
        }
        if expected is not None:
            # Oracle self-test only: the expected answer in this order's positions.
            better = expected["better"].upper()
            floor = expected.get("floor", {})
            record["expected"] = {
                "preferred": "first" if order[0] == better else "second",
                "floor": {"first": floor.get(order[0].lower(), []), "second": floor.get(order[1].lower(), [])},
            }
        key["orders"][request_id] = order
        key.setdefault("image_counts", {})[request_id] = len(record["images"])
        requests.append(record)
    return requests, key


def side_of(choice: str, order: str) -> str:
    if choice == "first":
        return order[0]
    if choice == "second":
        return order[1]
    return "tie"


GATE_STATUSES = ("pass", "blocked", "unverified")


def normalize_gate(entry: Any) -> tuple[dict[str, Any], list[str]]:
    """Read one side's gate from a judge output; never let a contradiction pass.

    A listed Floor failure always means blocked. A missing or unknown status
    means unverified, never pass.
    """
    notes: list[str] = []
    entry = entry if isinstance(entry, dict) else {}
    raw = entry.get("floor_failures") or []
    failures = [str(item).strip() for item in (raw if isinstance(raw, list) else [raw]) if str(item).strip()]
    status = str(entry.get("status", "")).strip().lower()
    if status not in GATE_STATUSES:
        notes.append(f"gate status {entry.get('status')!r} is not pass | blocked | unverified; read as unverified")
        status = "unverified"
    if failures and status != "blocked":
        notes.append(f"gate status {status!r} contradicts {len(failures)} Floor failure(s); read as blocked")
        status = "blocked"
    return {"status": status, "floor_failures": failures}, notes


def resolve(key: dict[str, Any], outputs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    runs, sides_gate = [], {"A": [], "B": []}
    dimension_votes: dict[str, list[str]] = {dimension: [] for dimension in DIMENSIONS}
    reasons: list[str] = []
    warnings: list[str] = []
    for request_id, order in key["orders"].items():
        judgement = outputs.get(request_id)
        if judgement is None:
            fail(f"Missing judge output for {request_id} ({order})")
        preferred = str(judgement.get("preferred", "")).strip().lower()
        if preferred not in CHOICES:
            fail(f"{request_id}: preferred must be first | second | tie")
        viewed = judgement.get("screenshots_viewed")
        runs.append({"order": order, "preferred_side": side_of(preferred, order),
                     "confidence": judgement.get("confidence", ""), "screenshots_viewed": viewed})
        attached = key.get("image_counts", {}).get(request_id, 0)
        if attached and not (isinstance(viewed, int) and viewed >= attached):
            warnings.append(f"{order}: the judge reports {viewed!r} of {attached} screenshots viewed; "
                            "this run rests partly on code alone")
        for dimension, choice in (judgement.get("dimension_preferences") or {}).items():
            if dimension in dimension_votes and str(choice).lower() in CHOICES:
                dimension_votes[dimension].append(side_of(str(choice).lower(), order))
        gate = judgement.get("ship_gate") or {}
        for position, side in (("first", order[0]), ("second", order[1])):
            entry, notes = normalize_gate(gate.get(position))
            sides_gate[side].append(entry)
            warnings.extend(f"{order} {position}: {note}" for note in notes)
        reasons.extend(f"[{order}] {reason}" for reason in judgement.get("reasons") or [])

    picks = {run["preferred_side"] for run in runs}
    consistent = len(picks) == 1 and "tie" not in picks
    verdict = picks.pop() if consistent else "tie"

    def merged_gate(entries: list[dict[str, Any]]) -> dict[str, Any]:
        statuses = [entry["status"] for entry in entries]
        # Conservative: one run that sees a Floor failure blocks the side.
        status = "blocked" if "blocked" in statuses else ("pass" if statuses and set(statuses) == {"pass"} else "unverified")
        failures = sorted({failure for entry in entries for failure in entry["floor_failures"]})
        return {"status": status, "floor_failures": failures, "runs_blocked": statuses.count("blocked")}

    return {
        "schema_version": RESULT_SCHEMA_VERSION,
        "a": key["a"],
        "b": key["b"],
        "verdict": verdict,
        "consistent": consistent,
        "runs": runs,
        "dimension_preferences": {
            dimension: (votes[0] if len(votes) == 2 and votes[0] == votes[1] else "tie")
            for dimension, votes in dimension_votes.items()
        },
        "ship_gate": {"A": merged_gate(sides_gate["A"]), "B": merged_gate(sides_gate["B"])},
        "reasons": reasons,
        "warnings": warnings,
    }


def parse_outputs(text: str, label: str) -> dict[str, dict[str, Any]]:
    outputs: dict[str, dict[str, Any]] = {}
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            judgement = record.get("judge")
            if not isinstance(judgement, dict):
                for field in ("output", "response", "result"):
                    value = record.get(field)
                    if isinstance(value, dict):
                        judgement = value
                        break
                    if value:
                        judgement = extract_json_from_text(extract_text(value))
                        break
            if not isinstance(judgement, dict):
                raise ValueError("no judge object")
            outputs[str(record["id"])] = judgement
        except Exception as exc:
            fail(f"{label}:{lineno}: invalid judge output ({exc})")
    return outputs


def run_command(command: str, requests: list[dict[str, Any]], timeout: int) -> str:
    parts = shlex.split(command)
    if not parts:
        fail("--judge-command must not be empty")
    try:
        done = subprocess.run(parts, input="\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n",
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        fail(f"Judge command timed out after {timeout}s")
    if done.returncode != 0:
        fail(f"Judge command exited with code {done.returncode}\n{done.stderr.strip()}")
    return done.stdout


def check_against_fixture(name: str, result: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    errors = []
    if result["verdict"] != expected["better"].upper():
        errors.append(f"{name}: expected verdict {expected['better'].upper()}, got {result['verdict']}")
    for side in ("a", "b"):
        floor = expected.get("floor", {}).get(side, [])
        status = result["ship_gate"][side.upper()]["status"]
        if floor and status != "blocked":
            errors.append(f"{name}: side {side.upper()} has a Floor failure but its gate is {status}")
        if not floor and status == "blocked":
            errors.append(f"{name}: side {side.upper()} has no Floor failure but its gate is blocked")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Pairwise judge with order swap.")
    ap.add_argument("--a", type=Path, help="packet of the previous version")
    ap.add_argument("--b", type=Path, help="packet of the new version")
    ap.add_argument("--fixture", type=Path, help="pairwise fixture folder (builds packets)")
    ap.add_argument("--all-fixtures", action="store_true", help=f"every folder in {FIXTURE_DIR.relative_to(ROOT)}")
    ap.add_argument("--code-only", action="store_true", help="build fixture packets without a browser")
    ap.add_argument("--offline", action="store_true", help="fixture packets: block non-local requests")
    ap.add_argument("--include-expected", action="store_true", help="oracle self-test only")
    ap.add_argument("--judge-command")
    ap.add_argument("--judge-command-timeout", type=int, default=900)
    ap.add_argument("--export-jsonl", type=Path, help="write requests; the key goes to <name>.key.json")
    ap.add_argument("--key", type=Path, help="key file written by --export-jsonl")
    ap.add_argument("--judge-output", type=Path, help="outputs to resolve with --key")
    ap.add_argument("--out", type=Path, help="write the result JSON here")
    args = ap.parse_args()

    if args.key or args.judge_output:
        if not (args.key and args.judge_output):
            fail("--key and --judge-output go together")
        key = json.loads(args.key.read_text(encoding="utf-8"))
        result = resolve(key, parse_outputs(args.judge_output.read_text(encoding="utf-8"), str(args.judge_output)))
        text = json.dumps(result, indent=2, ensure_ascii=False)
        (args.out.write_text(text + "\n", encoding="utf-8") if args.out else print(text))
        print(f"[OK] Verdict: {result['verdict']} (consistent: {result['consistent']})", file=sys.stderr)
        for warning in result["warnings"]:
            print(f"[WARN] {warning}", file=sys.stderr)
        return 0

    jobs: list[tuple[str, Path | None, Path | None, Path | None]] = []
    if args.all_fixtures:
        jobs = [(path.name, None, None, path) for path in sorted(FIXTURE_DIR.iterdir()) if path.is_dir()]
    elif args.fixture:
        jobs = [(args.fixture.name, None, None, args.fixture)]
    elif args.a and args.b:
        jobs = [("pair", args.a, args.b, None)]
    else:
        fail("Give --a and --b, --fixture, --all-fixtures, or --key with --judge-output")

    errors: list[str] = []
    results = []
    with tempfile.TemporaryDirectory(prefix="judge-pair-") as tmp:
        for name, a_path, b_path, fixture in jobs:
            expected = None
            if fixture is not None:
                expected = json.loads((fixture / "expected.json").read_text(encoding="utf-8"))
                a_path, b_path = build_packets(fixture, Path(tmp), args.code_only, args.offline)
            target = None
            if args.export_jsonl:
                target = args.export_jsonl if len(jobs) == 1 else args.export_jsonl.with_name(f"{name}-{args.export_jsonl.name}")
            # Exported requests keep their images beside the JSONL; command runs use the temp folder.
            stage = target.with_suffix(".images") if target else Path(tmp) / "stage" / name
            requests, key = build_requests(read_packet(a_path), read_packet(b_path),
                                           expected if args.include_expected else None, stage)
            if target:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n", encoding="utf-8")
                target.with_suffix(".key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
                print(f"[OK] Wrote {target}, {target.with_suffix('.key.json')} and {stage}/")
                if fixture is not None:
                    print("[NOTE] Fixture packets live in a temporary folder; judge them before this command exits, "
                          "or build packets with judge_packet.py first.", file=sys.stderr)
                continue
            if not args.judge_command:
                fail("Give --judge-command or --export-jsonl")
            result = resolve(key, parse_outputs(run_command(args.judge_command, requests, args.judge_command_timeout), "stdout"))
            result["name"] = name
            results.append(result)
            if expected is not None:
                errors.extend(check_against_fixture(name, result, expected))

    if results:
        text = json.dumps(results if len(results) > 1 else results[0], indent=2, ensure_ascii=False)
        (args.out.write_text(text + "\n", encoding="utf-8") if args.out else print(text))
    if errors:
        fail("Pairwise judge check failed:\n" + "\n".join(errors))
    for result in results:
        print(f"[OK] {result['name']}: verdict {result['verdict']} (consistent: {result['consistent']})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
