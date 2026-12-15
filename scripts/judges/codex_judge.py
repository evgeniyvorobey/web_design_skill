#!/usr/bin/env python3
"""
Judge adapter: send each judge request to the Codex CLI (an OpenAI model),
so the judge comes from another model family than the generator.

Works with both request contracts:
  rubric-judge-request/v1  from scripts/run_rubric_judge.py
  judge-pair-request/v1    from scripts/judge_pair.py (with screenshots)

Process contract: request JSONL on stdin, output JSONL on stdout
({"id", "judge": {...}}), logs on stderr, non-zero exit on failure.

Only `messages` and `images` of a request are sent. Any `expected` field is
dropped here as a second guard (the runners already leave it out unless
--include-expected is given for the oracle).

Each request runs as `codex exec` in a new empty folder with a read-only
sandbox, no saved session, and images attached with -i. The prompt, the code
and the screenshots leave this machine for OpenAI through the user's own
Codex login; the cost counts against that plan or API key.

Usage:
  python3 scripts/run_rubric_judge.py \
      --judge-command "python3 scripts/judges/codex_judge.py"
  python3 scripts/judge_pair.py --a packets/v1 --b packets/v2 \
      --judge-command "python3 scripts/judges/codex_judge.py"
  python3 scripts/judges/codex_judge.py --dry-run < requests.jsonl   # print commands only
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_rubric_judge import extract_json_from_text  # noqa: E402  (local module)


def build_prompt(record: dict) -> str:
    parts = []
    for message in record.get("messages", []):
        parts.append(f"## {str(message.get('role', 'user')).upper()}\n\n{message.get('content', '')}")
    images = record.get("images") or []
    if images:
        listing = "\n".join(f"- Image {index}: {image['label']}" for index, image in enumerate(images, start=1))
        parts.append("## ATTACHED IMAGES (in attachment order)\n\n" + listing)
    parts.append(
        "## OUTPUT\n\nDo not run commands or read files. Reply with the JSON object only, "
        "no prose and no code fence."
    )
    return "\n\n".join(parts)


def command_for(record: dict, workdir: Path, out_file: Path, model: str | None) -> list[str]:
    command = [
        "codex", "exec",
        "--sandbox", "read-only",
        "--skip-git-repo-check",
        "--ephemeral",
        "--color", "never",
        "-C", str(workdir),
        "-o", str(out_file),
    ]
    if model:
        command += ["-m", model]
    for image in record.get("images") or []:
        path = Path(image["path"])
        if not path.is_file():
            raise FileNotFoundError(f"image not found: {path}")
        command += ["-i", str(path)]  # last: -i takes several values
    return command


def main() -> int:
    ap = argparse.ArgumentParser(description="Codex CLI judge adapter (stdin JSONL -> stdout JSONL).")
    ap.add_argument("--model", help="model for codex exec -m; default is the user's Codex config")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per request")
    ap.add_argument("--dry-run", action="store_true", help="print the codex commands to stderr; call nothing")
    args = ap.parse_args()

    if not args.dry_run and shutil.which("codex") is None:
        print("[FAIL] codex CLI not found on PATH", file=sys.stderr)
        return 1

    for lineno, line in enumerate(sys.stdin, start=1):
        if not line.strip():
            continue
        record = json.loads(line)
        record.pop("expected", None)
        record_id = record.get("id")
        if not record_id:
            print(f"[FAIL] stdin:{lineno}: missing id", file=sys.stderr)
            return 1
        prompt = build_prompt(record)
        with tempfile.TemporaryDirectory(prefix="codex-judge-") as tmp:
            workdir = Path(tmp) / "empty"
            workdir.mkdir()
            out_file = Path(tmp) / "last-message.txt"
            command = command_for(record, workdir, out_file, args.model)
            if args.dry_run:
                print(f"[DRY-RUN] {record_id}: {' '.join(command)}  (prompt: {len(prompt)} chars on stdin)",
                      file=sys.stderr)
                continue
            print(f"[codex-judge] {record_id}: {len(record.get('images') or [])} images, {len(prompt)} chars",
                  file=sys.stderr)
            try:
                done = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=args.timeout)
            except subprocess.TimeoutExpired:
                print(f"[FAIL] {record_id}: codex timed out after {args.timeout}s", file=sys.stderr)
                return 1
            if done.returncode != 0:
                print(f"[FAIL] {record_id}: codex exited {done.returncode}\n{done.stderr[-2000:]}", file=sys.stderr)
                return 1
            text = out_file.read_text(encoding="utf-8") if out_file.is_file() else done.stdout
            try:
                judgement = extract_json_from_text(text)
            except ValueError as exc:
                print(f"[FAIL] {record_id}: no JSON in codex reply ({exc})", file=sys.stderr)
                return 1
        print(json.dumps({"id": record_id, "judge": judgement}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
