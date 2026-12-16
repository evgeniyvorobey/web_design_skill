# AI-Look Tells and the Direction Check

This document names the visual and copy defaults that make a page read as AI-generated, and adds one step that catches them before anything is built: write a short direction plan, then check it against the brief.

It extends weakness #13 *Default AI look* in [`weaknesses.md`](weaknesses.md). It does not replace the inert-page test in [`design-quality.md`](design-quality.md): a page can avoid every tell below and still be faceless.

**Reviewed:** 2026-12-15. **Review again by:** 2027-06-15.

The list has a short life. The fonts that a 2025 guide recommended as "high-impact" choices were on several 2026 reject lists, and suppressing one default (purple gradients on white) moved the model to the next one (cream, an editorial serif and a clay accent). Treat every entry as a dated observation, not a permanent rule. `scripts/validate_repo.py` prints a warning once the review date has passed.

---

## Two rules that come first

1. **The brief wins.** If the brief, the brand guide, or the user's own words ask for a look, use it exactly, even when it matches a cluster below. A requested look is a choice, not a tell. Name the source in the rationale ("cream ground from the brand guide").
2. **A tell is a default on a free axis.** An axis is free when the brief does not fix it: ground colour, accent, type, layout form, decoration. A cluster on a free axis without a reason tied to this brief is a default the model reached for, not a design decision.

---

## Visual clusters

AI-generated pages currently gather around five clusters. Each is legitimate for some briefs; each appears regardless of subject, which is what makes it a tell. The hex values are reference points, not exact matches: a near neighbour counts.

| # | Cluster | Typical values and signs |
|---|---------|--------------------------|
| 1 | Warm cream editorial | Cream ground near `#F4F1EA`; a high-contrast serif display face; a terracotta or warm-clay accent near `#D97757`. This accent is also the interaction colour of Anthropic's own Claude products, so on a client page it reads as a tell twice over. |
| 2 | Dark with one acid accent | Near-black ground; a single bright acid-green or vermilion accent carrying every highlight. |
| 3 | Broadsheet | Hairline rules, zero border-radius everywhere, dense newspaper-style columns on a page that is not news. |
| 4 | SaaS card kit | Content cut into identical rounded cards; one radius on every element regardless of hierarchy; the same soft grey shadow (`rgba(0,0,0,.1)`) under each card; gradient washes as decoration. |
| 5 | Template chrome | Details that appear whatever the subject: a tracked-out ALL-CAPS eyebrow above every heading; meta strings joined with middle dots (`A · B · C`); labels built as `WORD — fragment` with a spaced em dash; tinted near-black (`#0B0B0B`, `#111`) standing in for black; a monospace face for small data labels; `→` appended to link and button text. |

Clusters 1–5 are adapted from Anthropic's `frontend-design` skill (Apache-2.0); see [Attribution](#attribution).

### Second-order defaults

Avoiding one cluster often lands on the next. "Not purple" becomes cream editorial; "not cream" becomes dark-plus-acid; "not cards" becomes broadsheet. Swapping one default for its neighbour is still a default. The test is not "which cluster did I avoid" but "which part of this plan came from the brief".

---

## Copy and interface-text tells

These come from public practitioner discussion in December 2026 and are written here in the skill's own words.

- **The interface describes its own machinery.** Text about the stack, the model, or the build ("Powered by a real-time engine", "Built with modern tooling") where a visitor needs a fact about the business.
- **Status badges on things that never change.** "Live", "Active", "Verified" or a pulsing dot on a permanent state. A badge earns its place only when the state can change and the visitor needs to know it did.
- **Performative copy.** Hype phrases and invented superlatives instead of plain, literal labels. On a small-business page this also risks invented facts (see weakness #5 *Evidence overreach*).
- **Cards inside cards.** Nested bordered containers used to group what whitespace, a rule, or type hierarchy would group more clearly.
- **Decorative emoji and icon sprinkles.** Icons next to every heading with no meaning; mixed icon sets. Use one icon set, only where an icon speeds recognition.
- **Numbered section markers on non-sequences.** `01 / 02 / 03` on content that has no order, and a single coloured word in the headline as the only idea. (This item is adapted from the `frontend-design` avoid list.)

---

## Direction check: plan, then compare against the brief

Run this check in Modes A, C, E and G whenever the brief leaves at least one visual axis free. In Mode F, run it on the design being rationalized. It costs a few lines and replaces a later redesign.

### Step 1 — Write a compact direction plan

- **Colour:** 4–6 named hex values with their roles (ground, ink, primary action, accent, support).
- **Type:** the typefaces and their roles (display, body, labels), with fallbacks.
- **Layout:** the layout concept in one sentence plus a small ASCII wireframe of the first viewport; the alignment rule (left, centred, mixed and why).
- **Principles:** two or three lines on what makes this page belong to this business and no other.

### Step 2 — Compare the plan against the brief

For every free axis, ask:

1. Does this choice match one of the five clusters or a copy tell? If yes, is there a reason in the brief, the content, or the audience? Without one, replace it.
2. **Similar-brief test:** would I produce the same plan for a different business of the same kind (another bakery, another salon)? If yes, the plan is generic on that axis. Take the replacement from the subject's own world: its materials, signage, tools, place, trade vocabulary.
3. Is there one owned asset or signature moment (the inert-page test in [`design-quality.md`](design-quality.md))? If not, add one before building.

### Studio directions ledger (when the studio keeps one)

The steps above compare the plan with the brief. A studio that ships many sites also needs to know that the new site does not repeat its own last ones. If the studio keeps a directions ledger, compare the plan with it here, before Step 3. The ledger and its check live in the studio's private repository, never in this skill, because they hold client names. Without a ledger, skip this step and say nothing.

The comparison contract, so any ledger gives the same answer:

- **Records:** one record per shipped site: client, ship date, palette (ground, ink, action, optional accent, as hex), display and body fonts, first-screen form from a fixed list (full-bleed photo, split text and media, type only, band headline, product hero, video, collage grid, map first, list first, form first, other).
- **Window:** the last **five** sites of other clients. Earlier work for the same client shares its brand on purpose and does not count.
- **Axes:** palette (near ground and a near hued action or accent colour; neutral greys and near-blacks do not count), display font, first-screen form.
- **Verdict:** one shared axis with a prior site is allowed. Two or more shared axes with one prior site is a **clash**. Revise a clash like a cluster hit, from the subject's own world, or keep it with `Waiver: <axis> vs <record-id> — <reason tied to the brief>`.
- **Record:** add the result to the Step 3 line, for example `Ledger: pass, palette shared with one prior site.` After the site ships, add its final values (from the code, not the plan) to the ledger.

The ledger only rejects a repeat. It does not choose a direction; Step 2 and the brief do.

### Step 3 — Record what changed

Write one line per revision: what changed and why. Put the lines inside the existing `Rationale for major choices` / `Alternatives considered` content (Mode A), `Key decision tradeoffs` (Mode C) or `Design quality calibration` (Mode G). Do not add a new required section; the output contract is unchanged.

Example line:

> Direction check: replaced the cream `#F4F1EA` ground and clay accent (cluster 1, not in the brief) with a white body, a rye-crust brown `#5A3A22` hero band and the oven-door enamel blue `#1F4E79` from the shop photos as the action colour; dropped the tracked-caps eyebrows (cluster 5).

### Step 4 — Only then build

Write the spec, tokens or code from the revised plan.

---

## Over-correction guard

Removing tells is not a design. A page stripped of every default with no positive idea in their place is sparse and still generic. Do not:

- remove all motion because some motion is a tell — keep motion that serves feedback, orientation or state, per [`motion-and-animation.md`](motion-and-animation.md)
- swap a requested look for an "untold" one — rule 1 wins
- treat a clean tell scan as quality — the rubric dimensions still decide the score

---

## Use in reviews (Mode D) and scoring

- **Tier:** every cluster and copy tell here is a **Reflex** item in the gate tiers of [`design-quality-rubric.md`](design-quality-rubric.md). It may stay only with a `Waiver:` line whose reason points at the brief, the content or the audience. Invented facts in copy are a **Floor** item, not a reflex: they block the ship gate.
- **D1 and rendered artifacts:** name a cluster or copy tell as an `observed` finding, with the evidence (the hex value, the repeated eyebrow, the badge text). Rate it by user impact: usually cosmetic-to-minor, higher when it undermines trust (fake "Verified" badges, invented claims).
- **D2 description only:** report a tell only when the description states it. Do not infer palettes or fonts.
- **Scoring:** a cluster on a free axis with no reason tied to the brief limits `context_and_brand_fit` to 3 and caps the design at **3/5**, the same cap as the inert-page test. A cluster the brief asked for has no effect on the score. See [`design-quality-rubric.md`](design-quality-rubric.md).

---

## Maintenance

- Keep the review date current. When it passes, re-check each cluster against new public sources and the studio's own recent output, then update the date.
- Add a cluster only when it appears in at least two independent sources or in at least two of the studio's own unrelated outputs.
- Remove a cluster when it stops appearing; keep its line in `CHANGELOG.md`.
- Add a matching eval fixture under `examples/evals/` for every new cluster that changes a score.

---

## Attribution

- **Visual clusters 1–5 and the plan-then-review step** are adapted from the `frontend-design` skill by Anthropic, licensed under the Apache License 2.0 (<https://github.com/anthropics/skills/tree/main/skills/frontend-design>). Changes: rewritten in this skill's words; merged into the skill's weakness, self-review and rubric layers; added the similar-brief test as a numbered step, the record line, the review and scoring rules, the over-correction guard and the review date. See [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).
- **Copy and interface-text tells** draw on public practitioner discussion of "LLM UI smells" (December 2026). That source states no licence, so no text is copied; the items are restated in this skill's own words.
