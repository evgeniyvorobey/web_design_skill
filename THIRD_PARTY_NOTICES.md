# Third-Party Notices

This repository is licensed under the MIT License (see [`LICENSE`](LICENSE)). Some content is adapted from third-party work under the licences below.

---

## Anthropic `frontend-design` skill

- **Source:** <https://github.com/anthropics/skills/tree/main/skills/frontend-design> (read from a local copy of the skill's `SKILL.md`, 2026-12-15)
- **Author:** Anthropic (the publisher of the skill; its licence file names no copyright holder)
- **Licence:** Apache License, Version 2.0 — <https://www.apache.org/licenses/LICENSE-2.0>
- **Used in:** [`docs/ai-look-tells.md`](docs/ai-look-tells.md) (visual clusters 1–5, the numbered-marker / coloured-headline-word item, and the plan-then-review step), and the summaries of those items in [`docs/weaknesses.md`](docs/weaknesses.md) #13 and [`docs/self-review.md`](docs/self-review.md).
- **Changes made:** the material was rewritten in this skill's own words and structure; reference hex values were kept as facts. Additions that are not in the source: the similar-brief test as a numbered step, the one-line record of each revision, the Mode D evidence rules, the scoring cap, the over-correction guard, and the review date. The adapted material is distributed under the Apache License 2.0; the rest of this repository stays under the MIT License.

---

## Hallmark 2.0

- **Source:** <https://github.com/Nutlope/hallmark> (README and `skills/hallmark/SKILL.md`, version 2.0.0, as summarised in a studio research review on 2026-12-15)
- **Licence:** MIT License
- **Used in:** the three-tier gate model (a Floor that never ships, Reflex defaults waived only on the record, Finish craft checks) in [`docs/design-quality-rubric.md`](docs/design-quality-rubric.md) *Gate tiers*.
- **What was taken:** the three tiers, recorded waivers, and the five Floor categories (contrast, focus, reduced motion, invented facts, broken phone layout). No Hallmark text, code, gate file or theme was copied: the thresholds and WCAG mapping, the evidence rules, the waiver format, the `unverified` status and the judge JSON fields are this skill's own.

---

## Ideas without copied text

The following sources informed this skill, but no text was copied from them, so no licence notice is required. They are listed for credit.

- Public practitioner discussion of "LLM UI smells" (December 2026; the source states no licence) — copy and interface-text tells in [`docs/ai-look-tells.md`](docs/ai-look-tells.md).
