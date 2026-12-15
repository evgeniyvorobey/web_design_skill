# Judged Mode

Judged mode is an optional orchestration layer for higher-confidence design output.

It is triggered by:

```text
/web-design-skill --judge [task]
```

or by an equivalent explicit instruction such as:

```text
Use the web-design-skill with judge mode.
```

The flag means: produce the design artifact, run an independent rubric judge pass in the same session when the host supports subagents, revise if needed, then return the final answer with a compact judge summary.

---

## Core rule

`--judge` must not require the user to run `scripts/run_rubric_judge.py` manually.

The runner remains useful for CI, fixtures, and external command validation. Judged mode is the interactive user-facing workflow.

---

## Workflow

1. Strip the `--judge` flag from the task before mode classification.
2. Run the normal web-design-skill workflow and draft the response privately.
3. Build a judge packet containing:
   - selected mode
   - responsive/breakpoint and browser/engine scope
   - user prompt
   - assumptions
   - draft response
   - relevant rubric dimensions from `docs/design-quality-rubric.md`
   - relevant fail conditions from `docs/evals.md` and `docs/weaknesses.md`
   - when the design exists as a page (HTML, a dev server, a deployed URL): a **judge packet** from `scripts/judge_packet.py` — screenshots at 390px and 1440px (first viewport and full page), the rendered HTML and CSS, and the brief. Code plus pictures judge better than either alone.
   - when a previous version of the same page exists: its packet too, for a **pairwise** comparison (see *Judges and pairwise comparison*).
4. If the host environment supports a separate agent, subagent, or parallel reviewer, send the packet to that judge agent. In Claude Code, prefer the companion `web-design-judge` custom agent when available; it runs on a different model than the generator (see *Judges and pairwise comparison*).
5. The judge agent must only score and critique. It must not rewrite the design.
6. If the judge reports `ship_gate: blocked`, fix every Floor failure before returning, whatever the score. If the judge score is below 4/5 and the issue can be fixed without inventing facts, revise the draft and re-check the affected dimensions.
7. Return the final response, not the rough draft.
8. Add a compact `Judge summary` section at the end.

---

## Judges and pairwise comparison

A judge from the generator's own model family tends to prefer that family's output. Pairwise comparison against a previous version agrees with human experts more often than a single 1–5 score, and code plus screenshots beats either alone. The best published LLM judge still agrees with experts only about 70% of the time, against about 85% between experts (WebDevJudge, arXiv 2510.18560). So the skill offers three judges, from cheapest to most independent:

| Judge | How | Independence | Cost | Data leaves the machine |
|-------|-----|--------------|------|-------------------------|
| B. `web-design-judge` subagent | Claude Code custom agent on `sonnet`, reads the packet with Read | other model, same family: self-preference reduced, not removed | inside the Claude plan | no more than the session itself |
| A. Codex CLI | `scripts/judges/codex_judge.py` as `--judge-command`; `codex exec`, read-only sandbox, empty folder, screenshots attached | other family (OpenAI) | the Codex plan limits or API tokens; a pairwise verdict is 2 calls | yes: prompt, code and screenshots go to OpenAI |
| C. The owner | `scripts/owner_pair_review.py build`, open `review.html`, choose, `resolve` | human: highest | 2–5 minutes of the owner's time per page (estimate) | no |

The judges can be combined, for example B on every draft, A on each version of a page, and C before the client sees it. The skill does not choose for the owner.

**Pairwise runs.** `scripts/judge_pair.py` sends each pair twice, in both orders, under opaque ids and neutral image names, so the judge cannot tell which version is new. A verdict counts only when both orders pick the same version; otherwise the result is a tie. Each side gets its own ship gate; one run that finds a Floor failure blocks that side.

```bash
uv run --with playwright python3 scripts/judge_packet.py dist/ --brief brief.md --out packets/v2 --offline
python3 scripts/judge_pair.py --a packets/v1 --b packets/v2 \
  --judge-command "python3 scripts/judges/codex_judge.py" --out pair-v2.json
python3 scripts/owner_pair_review.py build --a packets/v1 --b packets/v2 --out review-v2/
```

---

## Judge agent prompt contract

The judge agent should receive only the minimum packet needed to score the draft.

Use this instruction:

```text
You are an independent web design-quality judge.

Score the draft against the web-design-skill rubric from 1 to 5.
If the packet has screenshots and code, judge what was painted and
what the code says, not what the draft claims.
Apply caps and hard limits before assigning the final score.
Do not rewrite the draft.
Check the Floor first: set ship_gate to blocked, unverified or pass,
and list waivers and unwaived reflexes (docs/design-quality-rubric.md, Gate tiers).
Return only:
- score
- verdict
- ship gate, Floor failures, waivers, unwaived reflexes
- weakest dimensions
- hard limits or caps
- top revision suggestions
```

The judge pass is LLM-agnostic. It may run in Claude Code, Codex, another hosted model, a local model, or a company gateway. The skill only depends on the judge returning a concise rubric result.

---

## Fallback behavior

If a separate judge agent is not available in the host environment:

- do not ask the user to run a script manually
- run the normal internal rubric self-review
- label the final `Judge summary` as `Single-agent fallback`
- keep the response useful instead of blocking

This fallback is less independent than a real subagent pass, but it preserves the `/web-design-skill --judge` user experience.

---

## Final response addition

When judged mode is active, append:

```md
## Judge summary
- Mode: independent judge (B: sonnet subagent | A: Codex | C: owner) | single-agent fallback
- Evidence: text draft | judge packet (390px + 1440px screenshots, code) | pairwise vs [previous version]
- Score: [1-5]/5
- Verdict: [short phrase]
- Ship gate: [pass | blocked | unverified] — [Floor failures and unverified items, or "none"]
- Waivers: [Waiver lines, or "none"]
- Weakest dimensions: [dimension list]
- Revisions applied: [1-3 concrete changes, or "None"]
```

A returned answer never carries `Ship gate: blocked`: fix the Floor failure, or, if the fix needs input the user has not given, return the answer with the blocking item named in `Next actions`.

Keep this section compact. Do not expose hidden chain-of-thought or raw judge transcripts.

---

## When not to judge

If the request is a clarification-only response because blocking information is missing, do not run a judge pass. Ask the blocking questions first. The next substantive answer can use judged mode after the missing input is resolved.
