#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# NOTE(iteration-1 transfer): this is the WEB file set. Domain bodies are stubs;
# content-depth checks below are guarded behind WDS_STRICT (see main()).
REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
    "SKILL.md",
    ".github/workflows/validate.yml",
    ".github/workflows/release-validate.yml",
    ".claude/skills/web-design-skill/SKILL.md",
    ".claude/agents/web-design-judge.md",
    "agents/openai.yaml",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "skill/templates.md",
    "skill/usage.md",
    "docs/clarification-policy.md",
    "docs/commands.md",
    "docs/context-defaults.md",
    "docs/benchmark-report-format.md",
    "docs/design-quality.md",
    "docs/design-quality-rubric.md",
    "docs/design-tool-handoff.md",
    "docs/design-tool-runbooks.md",
    "docs/domain-packs/index.md",
    "docs/domain-packs/marketing-landing.md",
    "docs/domain-packs/ecommerce.md",
    "docs/domain-packs/content-publishing.md",
    "docs/domain-packs/docs-dev-portal.md",
    "docs/domain-packs/webapp-dashboard.md",
    "docs/evals.md",
    "docs/golden-examples.md",
    "docs/guardrails.md",
    "docs/github-publishing.md",
    "docs/heuristics.md",
    "docs/inspiration-sources.md",
    "docs/judged-mode.md",
    "docs/motion-and-animation.md",
    "docs/llm-judge-runner.md",
    "docs/patterns-catalog.md",
    "docs/principles.md",
    "docs/quality-bars.md",
    "docs/release-automation.md",
    "docs/rendered-output-qa.md",
    "docs/self-review.md",
    "docs/sources.md",
    "docs/synthetic-case-studies.md",
    "docs/versioning.md",
    "docs/visual-benchmark-playbooks.md",
    "docs/visual-review-fixtures.md",
    "docs/weaknesses.md",
    "docs/ai-look-tells.md",
    "THIRD_PARTY_NOTICES.md",
    "docs/workflow.md",
    "examples/web-flow.md",
    "examples/clarification-policy.md",
    "examples/generate-page.md",
    "examples/rationale-handoff.md",
    "examples/review-page.md",
    "examples/rubric-before-after.md",
    "examples/type-spacing-grid.md",
    "examples/ui-spec.md",
    "examples/marketing-landing.md",
    "examples/anti-patterns.md",
    "examples/benchmark-report.md",
    "examples/case-studies/ecommerce-product-detail.md",
    "examples/case-studies/ecommerce-checkout-funnel.md",
    "examples/case-studies/marketing-landing-hero.md",
    "examples/case-studies/saas-pricing-page.md",
    "examples/case-studies/webapp-data-table-dashboard.md",
    "examples/case-studies/webapp-settings-account.md",
    "examples/case-studies/content-article-readability.md",
    "examples/case-studies/docs-dev-portal-navigation.md",
    "examples/case-studies/web-form-multi-step.md",
    "examples/case-studies/search-results-faceted-web.md",
    "examples/case-studies/empty-error-state-web.md",
    "examples/case-studies/responsive-reflow-breakpoints.md",
    "examples/golden/marketing-landing.md",
    "examples/golden/ecommerce-pdp-checkout.md",
    "examples/golden/content-article.md",
    "examples/golden/docs-portal.md",
    "examples/golden/webapp-dashboard.md",
    "examples/golden/web-form.md",
    "examples/golden/settings-account.md",
    "examples/evals/rubric-score-1.json",
    "examples/evals/rubric-score-2.json",
    "examples/evals/rubric-score-3.json",
    "examples/evals/rubric-score-4.json",
    "examples/evals/rubric-score-5.json",
    "examples/evals/rubric-score-3-ai-look-free-axis.json",
    "examples/evals/rubric-score-4-ai-look-brief-asked.json",
    "examples/evals/rubric-score-3-floor-reduced-motion.json",
    "examples/evals/rubric-score-4-reflex-waived.json",
    "examples/rendered-output-qa/report-schema.json",
    "examples/rendered-output-qa/sample-report.json",
    "examples/design-tool/tokens.tokens.json",
    "examples/visual-review-fixtures/ecommerce-pdp-desktop.md",
    "examples/visual-review-fixtures/webapp-dashboard-data-table.md",
    "examples/visual-review-fixtures/marketing-landing-above-fold.md",
    "examples/visual-review-fixtures/saas-pricing-comparison.md",
    "examples/visual-review-fixtures/content-article-longform.md",
    "examples/visual-review-fixtures/web-form-checkout-desktop.md",
    "scripts/bump_version.py",
    "scripts/install.sh",
    "scripts/rubric_judge_oracle_agent.py",
    "scripts/run_rubric_judge.py",
    "scripts/validate_release.py",
    "scripts/rendered_qa.py",
    "scripts/judge_packet.py",
    "scripts/judge_pair.py",
    "scripts/judge_selftest.py",
    "scripts/owner_pair_review.py",
    "scripts/judges/codex_judge.py",
    "examples/evals/pairwise/bakery-direction/brief.md",
    "examples/evals/pairwise/bakery-direction/a.html",
    "examples/evals/pairwise/bakery-direction/b.html",
    "examples/evals/pairwise/bakery-direction/b.css",
    "examples/evals/pairwise/bakery-direction/expected.json",
    "examples/evals/pairwise/salon-contrast/brief.md",
    "examples/evals/pairwise/salon-contrast/a.html",
    "examples/evals/pairwise/salon-contrast/b.html",
    "examples/evals/pairwise/salon-contrast/expected.json",
    "assets/logo-light.svg",
    "assets/logo-dark.svg",
]

MARKDOWN_GLOBS = [
    "README.md",
    "SKILL.md",
    ".claude/skills/*/SKILL.md",
    ".claude/agents/*.md",
    "docs/*.md",
    "skill/*.md",
    "examples/*.md",
    "examples/**/*.md",
]

DUPLICATE_HEADING_ALLOWED_FILES = {
    "docs/evals.md",
    "docs/visual-benchmark-playbooks.md",
    "skill/modes.md",
    "examples/anti-patterns.md",
    "examples/clarification-policy.md",
}

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FRONTMATTER_RE = re.compile(
    r"^---\n(?P<body>.*?)\n---\n",
    re.DOTALL,
)
EXAMPLE_OUTPUT_RE = re.compile(
    r"## Example output\s*\n\s*```md\n(?P<body>.*?)\n```",
    re.DOTALL,
)

EXAMPLE_RESPONSE_FILES = [
    "examples/generate-page.md",
    "examples/web-flow.md",
    "examples/ui-spec.md",
    "examples/review-page.md",
    "examples/type-spacing-grid.md",
    "examples/rationale-handoff.md",
    "examples/marketing-landing.md",
]

RUBRIC_EVAL_FIXTURES = [
    "examples/evals/rubric-score-1.json",
    "examples/evals/rubric-score-2.json",
    "examples/evals/rubric-score-3.json",
    "examples/evals/rubric-score-4.json",
    "examples/evals/rubric-score-5.json",
    "examples/evals/rubric-score-3-ai-look-free-axis.json",
    "examples/evals/rubric-score-4-ai-look-brief-asked.json",
    "examples/evals/rubric-score-3-floor-reduced-motion.json",
    "examples/evals/rubric-score-4-reflex-waived.json",
]

RUBRIC_DIMENSIONS = {
    "attention_path_and_hierarchy",
    "composition_and_spacing",
    "typography_craft",
    "color_state_and_contrast",
    "density_and_rhythm",
    "interaction_polish_and_motion",
    "context_and_brand_fit",
    "production_readiness",
}

RUBRIC_FIXTURE_REQUIRED_FIELDS = {
    "id",
    "rubric_version",
    "mode",
    "prompt",
    "response_excerpt",
    "expected_score",
    "expected_verdict",
    "expected_cap",
    "hard_limits",
    "dimension_scores",
    "expected_failed_dimensions",
    "expected_rationale",
    "improvement_suggestions",
}

MODE_REQUIREMENTS = {
    "Generate web page concept": {
        "sections": [
            "Page goal",
            "Primary user task",
            "Information hierarchy",
            "Recommended layout structure",
            "Suggested components",
            "Interaction notes",
            "Empty / loading / error states",
            "Responsive and browser behavior",
            "Accessibility considerations",
            "Design quality calibration",
            "Rationale for major choices",
            "Alternatives considered",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility considerations"],
        "must_contain": [
            ("Design quality calibration", r"Attention path:"),
            ("Design quality calibration", r"Composition and spacing:"),
            ("Design quality calibration", r"Production checks:"),
            ("Design quality calibration", r"\b[1-5]/5\b"),
        ],
    },
    "Design web user flow": {
        "sections": [
            "Flow goal",
            "Entry points",
            "Ordered steps / views",
            "Decision points",
            "Back/forward and URL state",
            "Failure and recovery paths",
            "Responsive and browser behavior",
            "Accessibility and usability risks",
            "Simplification opportunities",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility and usability risks"],
    },
    "Create responsive UI spec": {
        "sections": [
            "Screen or flow scope",
            "Structural zones",
            "Components by section",
            "State definitions",
            "Behavior rules",
            "Content guidance",
            "Spacing and layout notes",
            "Typography rules",
            "Accessibility requirements",
            "Design quality requirements",
            "Responsive and browser implementation notes",
            "Key decision tradeoffs",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility requirements"],
        "must_contain": [
            ("Spacing and layout notes", r"\b\d+(?:\.\d+)?\s?(px|rem)\b|space-\d+"),
            ("Typography rules", r"\b\d+(?:\.\d+)?\s?(px|rem)\b"),
            ("Design quality requirements", r"Attention path:"),
            ("Design quality requirements", r"Production checks:"),
            ("Design quality requirements", r"\b[1-5]/5\b"),
        ],
    },
    "Review page for usability/accessibility": {
        "sections": [
            "Quick summary",
            "Strengths",
            "Findings",
            "Design quality score (current → projected)",
            "Severity index",
            "Platform-convention mismatches",
            "Unresolved assumptions",
            "Next actions",
        ],
        "accessibility_sections": ["Findings"],
        "requires_sub_case": True,
        "must_contain": [
            ("Design quality score (current → projected)", r"Current:\s*\b[1-5]/5\b"),
            (
                "Design quality score (current → projected)",
                r"Projected:\s*\b[1-5]/5\b",
            ),
        ],
        "must_not_contain": [
            # The projected score must be a flat median, never an inflated "up to N/5".
            ("Design quality score (current → projected)", r"Projected:\s*up to"),
        ],
    },
    "Create typography, spacing and grid system": {
        "sections": [
            "Type roles",
            "Size hierarchy",
            "Weight usage",
            "Line-height guidance",
            "Spacing scale",
            "Density rules",
            "Visual rhythm rules",
            "Pointer, target-size and input implications",
            "Accessibility considerations",
            "Usage examples",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility considerations"],
        "must_contain": [
            ("Size hierarchy", r"\b\d+(?:\.\d+)?\s?(px|rem)\b"),
            ("Line-height guidance", r"\b1\.[0-9]\b|\b\d+(?:\.\d+)?\s?(px|rem)\b"),
            ("Pointer, target-size and input implications", r"24\s?px|2\.5\.8|44\s?px"),
            # Require a real spacing scale, not an incidental digit (e.g. the `4` in `4/5`):
            # either an explicit "multiples of 4/8" or two scale values on one line.
            (
                "Visual rhythm rules",
                r"multiples? of (4|8)\b|\b(8|12|16|24|32|48|64)\b[^\n]*\b(8|12|16|24|32|48|64)\b",
            ),
            ("Visual rhythm rules", r"\b[1-5]/5\b"),
        ],
    },
    "Prepare design rationale / handoff": {
        "sections": [
            "Design objective",
            "Target users and context",
            "Key design decisions",
            "Pattern choices and why",
            "Design quality rationale",
            "Responsive and browser alignment",
            "Accessibility and usability considerations",
            "States and edge cases",
            "Implementation notes",
            "Open questions",
            "Validation plan / recommended testing focus",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility and usability considerations"],
        "must_contain": [
            ("Key design decisions", r"alternative considered:"),
            ("Pattern choices and why", r"\bover\b"),
            ("Design quality rationale", r"mechanism:"),
            ("Design quality rationale", r"\b[1-5]/5\b"),
        ],
    },
    "Generate / critique a marketing landing page (conversion / CRO)": {
        "sections": [
            "Conversion goal and primary CTA",
            "Above-the-fold (hero) structure",
            "Scroll narrative and section rhythm",
            "Value proposition and messaging hierarchy",
            "Social proof and trust signals",
            "CTA hierarchy and placement",
            "Objection handling / FAQ",
            "Accessibility considerations",
            "Performance considerations (Core Web Vitals, media weight)",
            "SEO and shareability",
            "Design quality calibration",
            "Conversion-rate reasoning",
            "Next actions",
        ],
        "accessibility_sections": ["Accessibility considerations"],
        "must_contain": [
            ("Design quality calibration", r"Attention path:"),
            ("Design quality calibration", r"Production checks:"),
            ("Design quality calibration", r"\b[1-5]/5\b"),
            (
                "Performance considerations (Core Web Vitals, media weight)",
                r"\bLCP\b|\bINP\b|\bCLS\b",
            ),
        ],
    },
}

BANNED_RESPONSE_PATTERNS = [
    r"\bWCAG-compliant\b",
    r"\bpasses accessibility\b",
    r"\bfully accessible\b",
    r"\baccessibility compliant\b",
]
GENERIC_NEXT_ACTIONS = {
    "test it",
    "validate",
    "iterate",
    "improve",
    "build this design",
}

WEAKNESS_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "skill/templates.md",
    "skill/usage.md",
    "docs/evals.md",
    "docs/guardrails.md",
    "docs/self-review.md",
    "docs/sources.md",
    "docs/workflow.md",
]

WEAKNESS_REQUIRED_PATTERNS = [
    "generic artifact",
    "template completion",
    "first-idea bias",
    "aesthetic laundering",
    "evidence overreach",
    "responsive flattening",
    "happy-path-only design",
    "weak handoff",
    "default ai look",
]

DESIGN_QUALITY_RUBRIC_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "skill/templates.md",
    "skill/usage.md",
    "docs/design-quality.md",
    "docs/evals.md",
    "docs/guardrails.md",
    "docs/self-review.md",
    "docs/sources.md",
    "docs/workflow.md",
]

DESIGN_QUALITY_RUBRIC_REQUIRED_PATTERNS = [
    "1/5",
    "2/5",
    "3/5",
    "4/5",
    "5/5",
    "Attention path",
    "Production readiness",
    "Improvement ladder",
]

RUBRIC_EVAL_REFERENCE_FILES = [
    "README.md",
    "docs/design-quality-rubric.md",
    "docs/evals.md",
    "docs/llm-judge-runner.md",
    "skill/metadata.yaml",
]

GOLDEN_EXAMPLE_FILES = [
    "examples/golden/marketing-landing.md",
    "examples/golden/ecommerce-pdp-checkout.md",
    "examples/golden/content-article.md",
    "examples/golden/docs-portal.md",
    "examples/golden/webapp-dashboard.md",
    "examples/golden/web-form.md",
    "examples/golden/settings-account.md",
]

LLM_JUDGE_RUNNER_REFERENCE_FILES = [
    "README.md",
    ".github/workflows/validate.yml",
    "docs/evals.md",
    "docs/llm-judge-runner.md",
    "skill/metadata.yaml",
]

CLARIFICATION_POLICY_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "skill/templates.md",
    "skill/usage.md",
    "docs/evals.md",
    "docs/guardrails.md",
    "docs/self-review.md",
    "docs/sources.md",
    "docs/workflow.md",
]

JUDGED_MODE_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    ".claude/agents/web-design-judge.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/usage.md",
    "docs/commands.md",
    "docs/evals.md",
]

JUDGED_MODE_REQUIRED_PATTERNS = [
    "--judge",
    "Judge summary",
    "independent judge",
    "web-design-judge",
    "Single-agent fallback",
]

VISUAL_BENCHMARK_REFERENCE_FILES = [
    "SKILL.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/usage.md",
    "docs/inspiration-sources.md",
]

VISUAL_BENCHMARK_REQUIRED_PATTERNS = [
    "Awwwards",
    "CSS Design Awards",
    "Land-book",
    "Mobbin Web",
    "Do not use benchmarks as evidence",
    "Translate references into implementable mechanisms",
]

# Per-source playbook sections that must each carry the full sub-section structure.
# These map to `## <source>` headings in docs/visual-benchmark-playbooks.md.
VISUAL_BENCHMARK_PLAYBOOK_SOURCES = [
    "Awwwards",
    "CSS Design Awards / FWA / Webby",
    "Land-book / SiteInspire / Godly",
    "Mobbin Web / Refero / Page Flows",
]

GOLDEN_EXAMPLE_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/usage.md",
    "docs/design-quality-rubric.md",
    "docs/evals.md",
]

GOLDEN_EXAMPLE_AREAS = {
    "Marketing landing": "examples/golden/marketing-landing.md",
    "Ecommerce PDP + checkout": "examples/golden/ecommerce-pdp-checkout.md",
    "Content article": "examples/golden/content-article.md",
    "Docs / dev portal": "examples/golden/docs-portal.md",
    "Web-app dashboard": "examples/golden/webapp-dashboard.md",
    "Web form": "examples/golden/web-form.md",
    "Settings / account": "examples/golden/settings-account.md",
}

RELEASE_AUTOMATION_REFERENCE_FILES = [
    "README.md",
    "docs/release-automation.md",
    "docs/versioning.md",
    "skill/metadata.yaml",
]

RELEASE_AUTOMATION_REQUIRED_PATTERNS = [
    "validate_repo.py",
    "run_rubric_judge.py",
    "rubric_judge_oracle_agent.py",
    "version/tag sanity",
    "validate_release.py",
]

SYNTHETIC_CASE_STUDY_FILES = [
    "examples/case-studies/ecommerce-product-detail.md",
    "examples/case-studies/ecommerce-checkout-funnel.md",
    "examples/case-studies/marketing-landing-hero.md",
    "examples/case-studies/saas-pricing-page.md",
    "examples/case-studies/webapp-data-table-dashboard.md",
    "examples/case-studies/webapp-settings-account.md",
    "examples/case-studies/content-article-readability.md",
    "examples/case-studies/docs-dev-portal-navigation.md",
    "examples/case-studies/web-form-multi-step.md",
    "examples/case-studies/search-results-faceted-web.md",
    "examples/case-studies/empty-error-state-web.md",
    "examples/case-studies/responsive-reflow-breakpoints.md",
]

SYNTHETIC_CASE_STUDY_SECTIONS = [
    "## Prompt",
    "## Weak response",
    "## Why this is weak",
    "## Strong response",
    "## Why this is stronger",
    "## Regression checks",
]

DOMAIN_PACK_FILES = [
    "docs/domain-packs/marketing-landing.md",
    "docs/domain-packs/ecommerce.md",
    "docs/domain-packs/content-publishing.md",
    "docs/domain-packs/docs-dev-portal.md",
    "docs/domain-packs/webapp-dashboard.md",
]

DOMAIN_PACK_SECTIONS = [
    "## When To Use",
    "## Primary User Jobs",
    "## Trust And Safety Risks",
    "## Common Web Surfaces",
    "## Hierarchy Guidance",
    "## State And Recovery Requirements",
    "## Accessibility Notes",
    "## Responsive And Browser Notes",
    "## Evidence And Compliance Boundaries",
    "## Design-Quality Traps",
    "## Handoff Checks",
]

VISUAL_REVIEW_FIXTURE_FILES = [
    "examples/visual-review-fixtures/ecommerce-pdp-desktop.md",
    "examples/visual-review-fixtures/webapp-dashboard-data-table.md",
    "examples/visual-review-fixtures/marketing-landing-above-fold.md",
    "examples/visual-review-fixtures/saas-pricing-comparison.md",
    "examples/visual-review-fixtures/content-article-longform.md",
    "examples/visual-review-fixtures/web-form-checkout-desktop.md",
]

VISUAL_REVIEW_FIXTURE_SECTIONS = [
    "## Review setup",
    "## Page description",
    "## Viewport specs",
    "## Visible hierarchy",
    "## Components",
    "## Typography",
    "## Color and state notes",
    "## Interaction states",
    "## Known constraints",
    "## Expected critique",
    "## Prohibited critique",
    "## Severity expectations",
    "## Rubric score expectation",
]

BENCHMARK_REPORT_REQUIRED_PATTERNS = [
    "3-5 references",
    "Reference Input Schema",
    "Final Report Template",
    "Borrow",
    "Do not copy",
    "Translate to tokens/components/states",
    "Evidence boundaries",
    "Red Flags",
]

RENDERED_OUTPUT_QA_REQUIRED_PATTERNS = [
    "optional workflow",
    "Playwright",
    "breakpoint ladder",
    "320px reflow",
    "overlap",
    "clipping",
    "text overflow",
    "target size",
    "contrast risk",
    "reduced-motion",
    "forced-colors",
    "axe-core",
    "focus order",
    "rendered-output-qa/v1",
    "Width sweep",
    "Height sweep",
    "single-line labels",
    "edge alignment",
    "naturalWidth",
    "real iOS Safari device",
    "Built output",
    "scripts/rendered_qa.py",
]

CLARIFICATION_POLICY_REQUIRED_PATTERNS = [
    "Ask only when",
    "at most **three**",
    "Clarifying questions",
    "Why this blocks",
    "Fast path",
    "Proceed-with-assumptions",
]

MOTION_REFERENCE_FILES = [
    "SKILL.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "docs/quality-bars.md",
    "docs/design-quality.md",
    "docs/self-review.md",
    "docs/workflow.md",
]

MOTION_REQUIRED_PATTERNS = [
    "cubic-bezier",
    "prefers-reduced-motion",
    "Web Animations API",
    "View Transitions",
    "scroll-driven",
    "ease-out",
    "transform",
    "Motion plan",
    "animations.dev",
    "Codrops",
    "Paint once, move the layer",
    "overflow: clip",
    "Pause ambient loops during scroll",
    "21st.dev",
]

DESIGN_TOOL_REFERENCE_FILES = [
    "SKILL.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "docs/self-review.md",
]

DESIGN_TOOL_REQUIRED_PATTERNS = [
    "DTCG",
    "2025.10",
    "$value",
    "$type",
    "{group",
    "design-tokens+json",
    ".tokens",
    "design extract",
    "Figma",
    "Pencil",
    "Penpot",
    "Style Dictionary",
    "var(--",
    "Ready for dev",
    "$extensions",
]

RUNBOOKS_REFERENCE_FILES = [
    "SKILL.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "skill/modes.md",
    "docs/design-tool-handoff.md",
    "docs/self-review.md",
]

# Runbooks must name the REAL tool calls (not paraphrases), cover the reverse
# DTCG->native mapping, idempotency, the alias-ordering rule, and the honest
# prompt-based boundary. These are concrete-runbook signals, distinct from the
# conceptual-contract patterns above; do not collapse the two lists.
RUNBOOKS_REQUIRED_PATTERNS = [
    # real READ call names (Figma MCP + Pencil MCP)
    "get_metadata",
    "get_variable_defs",
    "get_design_context",
    "get_editor_state",
    "get_variables",
    "batch_get",
    # real REVERSE call names / endpoints
    "use_figma",
    "figma-use",
    "set_variables",
    "batch_design",
    "POST /v1/files",
    "file_variables:write",
    "file_variables:read",
    "VARIABLE_ALIAS",
    "tempIdToRealId",
    # reverse mapping + correctness invariants
    "reverse mapping",
    "resolvedType",
    "RGBA",
    "idempoten",
    "alias",
    "topological",
    # the honest boundary, preserved
    "honest boundary",
    "host's MCP connector",
    # coverage of the four profiles
    "Figma",
    "Pencil",
    "Penpot",
    "Sketch",
]

# Substring presence alone can't tell a real runbook from a keyword-stuffed stub,
# nor catch a flipped correctness rule (e.g. RGBA 0-1 -> 0-255). These bindings
# tie a keyword to its CORRECT rule and assert the doc has real runbook structure.
# All are ADD-ONLY hardening: they cannot fail a currently-valid runbook and they
# loosen nothing. (Dashes below allow en/em-dash or hyphen; "0..1" is also valid.)
RUNBOOKS_REQUIRED_REGEXES = [
    (
        r"every channel[^\n]{0,12}0\s*(?:[–—-]|\.\.)\s*1",
        "Figma color rule must state every channel as 0-1 (not 0-255)",
    ),
    (
        r"target[^\n]{0,40}before[^\n]{0,40}referrer",
        "alias-ordering rule must state targets before referrers",
    ),
    (
        r"set_variables[^\n]{0,160}(?:hex|#)",
        "Pencil reverse rule must state colors are hex strings",
    ),
]
RUNBOOKS_MIN_NUMBERED_STEPS = 12
RUNBOOKS_MIN_CHARS = 8000


def fail(message: str) -> None:
    print(f"[FAIL] {message}")
    raise SystemExit(1)


def validate_required_files() -> None:
    missing = [path for path in REQUIRED_FILES if not (ROOT / path).exists()]
    if missing:
        fail(f"Missing required files: {', '.join(missing)}")


def validate_skill_frontmatter() -> None:
    skill_path = ROOT / "SKILL.md"
    content = skill_path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(content)
    if not match:
        fail("SKILL.md must begin with YAML frontmatter")

    frontmatter = match.group("body")
    if "name:" not in frontmatter or "description:" not in frontmatter:
        fail("SKILL.md frontmatter must contain both name and description")


def validate_weakness_layer() -> None:
    weakness_doc = (ROOT / "docs/weaknesses.md").read_text(encoding="utf-8").lower()
    missing_patterns = [
        pattern for pattern in WEAKNESS_REQUIRED_PATTERNS if pattern not in weakness_doc
    ]
    if missing_patterns:
        fail(
            "docs/weaknesses.md is missing required weakness patterns: "
            + ", ".join(missing_patterns)
        )

    missing_references = []
    for relative_path in WEAKNESS_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "weaknesses.md" not in text and "weakness_prevention" not in text:
            missing_references.append(relative_path)

    if missing_references:
        fail(
            "Weakness layer is not referenced by required files: "
            + ", ".join(missing_references)
        )


AI_LOOK_DOC = "docs/ai-look-tells.md"

AI_LOOK_REQUIRED_PATTERNS = [
    "**Reviewed:**",
    "**Review again by:**",
    "The brief wins",
    "#F4F1EA",
    "#D97757",
    "rgba(0,0,0,.1)",
    "#0B0B0B",
    "Template chrome",
    "Second-order defaults",
    "Direction check",
    "Similar-brief test",
    "Studio directions ledger",
    "last **five** sites of other clients",
    "Over-correction guard",
    "Apache License 2.0",
]

AI_LOOK_REFERENCE_FILES = [
    "SKILL.md",
    ".claude/skills/web-design-skill/SKILL.md",
    ".claude/agents/web-design-judge.md",
    "README.md",
    "skill/skill.md",
    "skill/metadata.yaml",
    "docs/weaknesses.md",
    "docs/self-review.md",
    "docs/design-quality.md",
    "docs/design-quality-rubric.md",
    "docs/evals.md",
    "docs/sources.md",
    "examples/anti-patterns.md",
]


def validate_ai_look_layer() -> None:
    doc = (ROOT / AI_LOOK_DOC).read_text(encoding="utf-8")
    errors: list[str] = []

    for pattern in AI_LOOK_REQUIRED_PATTERNS:
        if pattern not in doc:
            errors.append(f"{AI_LOOK_DOC}: missing `{pattern}`")

    review_by = re.search(r"\*\*Review again by:\*\* (\d{4}-\d{2}-\d{2})", doc)
    if not review_by:
        errors.append(f"{AI_LOOK_DOC}: review date must be written as YYYY-MM-DD")
    elif review_by.group(1) < date.today().isoformat():
        # A stale list is a maintenance task, not a broken repository: warn only.
        print(
            f"[WARN] {AI_LOOK_DOC} passed its review date {review_by.group(1)}; "
            "re-check the clusters and update the date.",
            file=sys.stderr,
        )

    for relative_path in AI_LOOK_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "ai-look-tells.md" not in text:
            errors.append(f"{relative_path}: missing reference to {AI_LOOK_DOC}")

    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for pattern in ["frontend-design", "Apache License", "Changes made", AI_LOOK_DOC]:
        if pattern not in notices:
            errors.append(f"THIRD_PARTY_NOTICES.md: missing `{pattern}`")

    weaknesses = (ROOT / "docs/weaknesses.md").read_text(encoding="utf-8")
    if "### 13. Default AI look" not in weaknesses:
        errors.append("docs/weaknesses.md: missing weakness #13 Default AI look")

    fixtures = {
        "examples/evals/rubric-score-3-ai-look-free-axis.json": (3, True),
        "examples/evals/rubric-score-4-ai-look-brief-asked.json": (4, False),
    }
    for relative_path, (score, capped) in fixtures.items():
        fixture = json.loads((ROOT / relative_path).read_text(encoding="utf-8"))
        if fixture.get("expected_score") != score:
            errors.append(f"{relative_path}: expected_score must be {score}")
        cap = fixture.get("expected_cap", "")
        if capped and "AI look" not in cap:
            errors.append(f"{relative_path}: expected_cap must name the AI-look cap")
        if not capped and cap != "No cap":
            errors.append(f"{relative_path}: a look the brief asked for must carry `No cap`")

    if errors:
        fail("AI-look layer validation failed:\n" + "\n".join(errors))


SHIP_GATE_REQUIRED_PATTERNS = [
    "## Gate tiers: Floor, Reflex, Finish",
    "### Floor — never waived",
    "### Reflex — waived only on the record",
    "### Finish — the rubric",
    "Ship gate: pass | blocked | unverified",
    "Waiver: <default> — <reason tied to the brief, the content or the audience>",
    "Never report `pass` on missing evidence",
    "Unverified items:",
    "Contrast",
    "Focus",
    "Reduced motion",
    "Invented facts",
    "Broken phone layout",
    "Hallmark 2.0 (MIT)",
]

SHIP_GATE_REFERENCE_FILES = {
    "docs/judged-mode.md": "ship_gate",
    ".claude/agents/web-design-judge.md": "Ship gate",
    "docs/self-review.md": "Ship gate",
    "docs/rendered-output-qa.md": "ship gate",
    "docs/evals.md": "ship gate",
    "docs/ai-look-tells.md": "Reflex",
    "docs/sources.md": "Gate tiers",
    "skill/metadata.yaml": "ship_gate:",
    "scripts/run_rubric_judge.py": "compare_ship_gate",
    "scripts/rubric_judge_oracle_agent.py": "ship_gate",
}


def validate_ship_gate_layer() -> None:
    rubric = (ROOT / "docs/design-quality-rubric.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for pattern in SHIP_GATE_REQUIRED_PATTERNS:
        if pattern not in rubric:
            errors.append(f"docs/design-quality-rubric.md: missing `{pattern}`")

    for relative_path, marker in SHIP_GATE_REFERENCE_FILES.items():
        if marker not in (ROOT / relative_path).read_text(encoding="utf-8"):
            errors.append(f"{relative_path}: missing ship-gate wiring `{marker}`")

    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for pattern in ["Hallmark 2.0", "MIT License", "docs/design-quality-rubric.md"]:
        if pattern not in notices:
            errors.append(f"THIRD_PARTY_NOTICES.md: missing `{pattern}`")

    statuses_seen: set[str] = set()
    waived_pass = False
    for relative_path in RUBRIC_EVAL_FIXTURES:
        fixture = json.loads((ROOT / relative_path).read_text(encoding="utf-8"))
        gate = fixture.get("expected_ship_gate")
        if gate is None:
            continue
        status = gate.get("status")
        if status not in {"pass", "blocked", "unverified"}:
            errors.append(f"{relative_path}: expected_ship_gate.status must be pass | blocked | unverified")
            continue
        statuses_seen.add(status)
        for key in ("floor_failures", "unverified_items", "waivers", "unwaived_reflexes"):
            if not isinstance(gate.get(key), list):
                errors.append(f"{relative_path}: expected_ship_gate.{key} must be a list")
        if status == "blocked" and not gate.get("floor_failures"):
            errors.append(f"{relative_path}: a blocked gate must name its Floor failures")
        if status == "pass" and (gate.get("floor_failures") or gate.get("unverified_items")):
            errors.append(f"{relative_path}: a passing gate must list no Floor failures or unverified items")
        if status == "unverified" and (gate.get("floor_failures") or not gate.get("unverified_items")):
            errors.append(f"{relative_path}: an unverified gate names unverified items and no Floor failures")
        for waiver in gate.get("waivers") or []:
            if not str(waiver).startswith("Waiver: "):
                errors.append(f"{relative_path}: waiver must start with `Waiver: `")
        if status == "pass" and gate.get("waivers"):
            waived_pass = True

    if statuses_seen != {"pass", "blocked", "unverified"}:
        errors.append("Rubric fixtures must cover the pass, blocked and unverified ship gates")
    if not waived_pass:
        errors.append("Rubric fixtures must include a passing ship gate with recorded waivers")

    if errors:
        fail("Ship-gate layer validation failed:\n" + "\n".join(errors))


PAIR_JUDGE_REQUIRED = {
    "docs/judged-mode.md": [
        "## Judges and pairwise comparison",
        "judge_packet.py",
        "judge_pair.py",
        "codex_judge.py",
        "owner_pair_review.py",
        "arXiv 2510.18560",
        "both orders",
    ],
    "docs/llm-judge-runner.md": [
        "## Blind requests",
        "## Matching a live judge",
        "## Pairwise protocol",
        "## Judge adapters",
        "judge-pair-request/v1",
        "--include-expected",
    ],
    ".claude/agents/web-design-judge.md": ["model: sonnet", "tools: Read, Grep, Glob", "screenshots_viewed"],
    "scripts/run_rubric_judge.py": ["def blind_id", "--include-expected", "judge_visible_evals", "HARD_LIMIT_MIN_OVERLAP"],
    "scripts/judge_pair.py": ["judge-pair-request/v1", "judge-pair-result/v1", "stage_images", '("AB", "BA")'],
    "scripts/judge_packet.py": ["judge-packet/v1", '"width": 390', '"width": 1440', "--code-only", 'channel="chrome"'],
    "scripts/judges/codex_judge.py": ['record.pop("expected", None)', '"--sandbox", "read-only"', "--ephemeral"],
    "scripts/rubric_judge_oracle_agent.py": ["judge-pair-request/v1"],
    ".github/workflows/validate.yml": ["--include-expected", "judge_pair.py --all-fixtures"],
    "scripts/validate_release.py": ["judge_pair.py"],
}


def validate_pair_judge_layer() -> None:
    errors: list[str] = []
    for relative_path, patterns in PAIR_JUDGE_REQUIRED.items():
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for pattern in patterns:
            if pattern not in text:
                errors.append(f"{relative_path}: missing `{pattern}`")

    fixture_root = ROOT / "examples/evals/pairwise"
    fixtures = [path for path in sorted(fixture_root.iterdir()) if path.is_dir()]
    if len(fixtures) < 2:
        errors.append("examples/evals/pairwise: needs at least two pair fixtures")
    floor_sides = 0
    for fixture in fixtures:
        name = fixture.relative_to(ROOT)
        for required in ("brief.md", "a.html", "b.html", "expected.json"):
            if not (fixture / required).is_file():
                errors.append(f"{name}: missing {required}")
        try:
            expected = json.loads((fixture / "expected.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{name}/expected.json: {exc}")
            continue
        if expected.get("schema_version") != "judge-pair-fixture/v1":
            errors.append(f"{name}: expected.json needs judge-pair-fixture/v1")
        if expected.get("better") not in {"a", "b"}:
            errors.append(f"{name}: better must be a or b")
        floor = expected.get("floor")
        if not isinstance(floor, dict) or set(floor) != {"a", "b"}:
            errors.append(f"{name}: floor must list a and b")
        else:
            floor_sides += sum(1 for side in floor.values() if side)
            if floor.get(expected.get("better")):
                errors.append(f"{name}: the better side cannot have a Floor failure")
    if floor_sides == 0:
        errors.append("examples/evals/pairwise: at least one fixture must have a Floor failure on one side")

    if errors:
        fail("Pairwise judge layer validation failed:\n" + "\n".join(errors))


def validate_design_quality_rubric_layer() -> None:
    rubric_doc = (ROOT / "docs/design-quality-rubric.md").read_text(encoding="utf-8")
    missing_patterns = [
        pattern
        for pattern in DESIGN_QUALITY_RUBRIC_REQUIRED_PATTERNS
        if pattern not in rubric_doc
    ]
    if missing_patterns:
        fail(
            "docs/design-quality-rubric.md is missing required rubric patterns: "
            + ", ".join(missing_patterns)
        )

    missing_references = []
    for relative_path in DESIGN_QUALITY_RUBRIC_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if (
            "design-quality-rubric.md" not in text
            and "design_quality_rubric" not in text
        ):
            missing_references.append(relative_path)

    if missing_references:
        fail(
            "Design-quality rubric layer is not referenced by required files: "
            + ", ".join(missing_references)
        )


def validate_rubric_eval_pack() -> None:
    seen_scores: set[int] = set()
    errors: list[str] = []

    for relative_path in RUBRIC_EVAL_FIXTURES:
        fixture_path = ROOT / relative_path
        try:
            fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{relative_path}: invalid JSON ({exc})")
            continue

        missing_fields = RUBRIC_FIXTURE_REQUIRED_FIELDS - fixture.keys()
        if missing_fields:
            errors.append(
                f"{relative_path}: missing fields {', '.join(sorted(missing_fields))}"
            )
            continue

        score = fixture["expected_score"]
        if not isinstance(score, int) or score < 1 or score > 5:
            errors.append(f"{relative_path}: expected_score must be an integer 1..5")
        else:
            seen_scores.add(score)
            expected_filename_marker = f"score-{score}"
            if expected_filename_marker not in fixture_path.name:
                errors.append(
                    f"{relative_path}: filename must contain `{expected_filename_marker}`"
                )

        dimensions = fixture["dimension_scores"]
        if not isinstance(dimensions, dict):
            errors.append(f"{relative_path}: dimension_scores must be an object")
        else:
            missing_dimensions = RUBRIC_DIMENSIONS - dimensions.keys()
            extra_dimensions = dimensions.keys() - RUBRIC_DIMENSIONS
            if missing_dimensions:
                errors.append(
                    f"{relative_path}: missing dimension scores {', '.join(sorted(missing_dimensions))}"
                )
            if extra_dimensions:
                errors.append(
                    f"{relative_path}: unknown dimension scores {', '.join(sorted(extra_dimensions))}"
                )
            for dimension, value in dimensions.items():
                if not isinstance(value, int) or value < 1 or value > 5:
                    errors.append(
                        f"{relative_path}: dimension `{dimension}` must be an integer 1..5"
                    )

        if not isinstance(fixture["hard_limits"], list):
            errors.append(f"{relative_path}: hard_limits must be a list")
        if not isinstance(fixture["expected_failed_dimensions"], list):
            errors.append(f"{relative_path}: expected_failed_dimensions must be a list")
        if not isinstance(fixture["improvement_suggestions"], list) or len(fixture["improvement_suggestions"]) < 2:
            errors.append(
                f"{relative_path}: improvement_suggestions must contain at least 2 items"
            )
        if not re.search(r"\S", fixture["expected_rationale"]):
            errors.append(f"{relative_path}: expected_rationale must not be empty")

    expected_scores = {1, 2, 3, 4, 5}
    if seen_scores != expected_scores:
        errors.append(
            "Rubric eval fixtures must cover scores 1..5; found "
            + ", ".join(str(score) for score in sorted(seen_scores))
        )

    before_after = (ROOT / "examples/rubric-before-after.md").read_text(encoding="utf-8")
    for pattern in [
        "## Weak response",
        "## Improved response",
        "2/5",
        "4/5",
        "What would make it 5/5",
    ]:
        if pattern not in before_after:
            errors.append(f"examples/rubric-before-after.md: missing `{pattern}`")

    for relative_path in RUBRIC_EVAL_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "examples/evals" not in text and "rubric-before-after.md" not in text:
            errors.append(f"{relative_path}: missing rubric eval pack reference")

    if errors:
        fail("Rubric eval pack validation failed:\n" + "\n".join(errors))


def validate_llm_judge_runner_contract() -> None:
    runner = (ROOT / "scripts/run_rubric_judge.py").read_text(encoding="utf-8")
    errors: list[str] = []
    for pattern in [
        "--dry-run",
        "--export-jsonl",
        "--export-expected-output",
        "--judge-output",
        "--judge-command",
        "--judge-command-output",
        "rubric-judge-request/v1",
        "dimension_scores",
        "improvement_suggestions",
    ]:
        if pattern not in runner:
            errors.append(f"scripts/run_rubric_judge.py: missing `{pattern}`")

    docs = (ROOT / "docs/llm-judge-runner.md").read_text(encoding="utf-8")
    for pattern in [
        "python3 scripts/run_rubric_judge.py --dry-run",
        "--judge-command",
        "LLM-agnostic contract",
        "schema_version",
        "stdin",
        "stdout",
        "rubric_judge_oracle_agent.py",
        "Judge output contract",
        "Pass criteria",
    ]:
        if pattern not in docs:
            errors.append(f"docs/llm-judge-runner.md: missing `{pattern}`")

    for relative_path in LLM_JUDGE_RUNNER_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "run_rubric_judge.py" not in text and "llm_judge_runner" not in text:
            errors.append(f"{relative_path}: missing LLM judge runner reference")

    if errors:
        fail("LLM judge runner contract validation failed:\n" + "\n".join(errors))


def validate_clarification_policy_layer() -> None:
    policy = (ROOT / "docs/clarification-policy.md").read_text(encoding="utf-8")
    errors: list[str] = []
    for pattern in CLARIFICATION_POLICY_REQUIRED_PATTERNS:
        if pattern not in policy:
            errors.append(f"docs/clarification-policy.md: missing `{pattern}`")

    example = (ROOT / "examples/clarification-policy.md").read_text(encoding="utf-8")
    for pattern in [
        "## Example 1: Blocking visual review",
        "## Example 2: Non-blocking concept request",
        "## Example 3: Policy-sensitive spec",
        "## Clarifying questions",
        "## Fast path",
    ]:
        if pattern not in example:
            errors.append(f"examples/clarification-policy.md: missing `{pattern}`")

    for relative_path in CLARIFICATION_POLICY_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "clarification-policy.md" not in text and "clarification_policy" not in text:
            errors.append(f"{relative_path}: missing clarification policy reference")

    if errors:
        fail("Clarification policy validation failed:\n" + "\n".join(errors))


def validate_judged_mode_layer() -> None:
    policy = (ROOT / "docs/judged-mode.md").read_text(encoding="utf-8")
    errors: list[str] = []
    for pattern in JUDGED_MODE_REQUIRED_PATTERNS:
        if pattern not in policy:
            errors.append(f"docs/judged-mode.md: missing `{pattern}`")

    for relative_path in JUDGED_MODE_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "judged-mode.md" not in text and "--judge" not in text:
            errors.append(f"{relative_path}: missing judged mode reference")

    if errors:
        fail("Judged mode validation failed:\n" + "\n".join(errors))


def validate_visual_benchmark_playbooks() -> None:
    doc = (ROOT / "docs/visual-benchmark-playbooks.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for pattern in VISUAL_BENCHMARK_REQUIRED_PATTERNS:
        if pattern not in doc:
            errors.append(f"docs/visual-benchmark-playbooks.md: missing `{pattern}`")

    for source in VISUAL_BENCHMARK_PLAYBOOK_SOURCES:
        section = extract_section(doc, source)
        if not section:
            errors.append(f"docs/visual-benchmark-playbooks.md: missing `## {source}` section")
            continue
        for pattern in [
            "### When to use",
            "### What to extract as inspiration",
            "### What NOT to treat as evidence",
            "### Checklist",
            "### Red flags",
        ]:
            if pattern not in section:
                errors.append(
                    f"docs/visual-benchmark-playbooks.md: `## {source}` missing `{pattern}`"
                )

    for relative_path in VISUAL_BENCHMARK_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if (
            "visual-benchmark-playbooks.md" not in text
            and "benchmark_playbooks" not in text
        ):
            errors.append(f"{relative_path}: missing visual benchmark playbooks reference")

    if errors:
        fail("Visual benchmark playbooks validation failed:\n" + "\n".join(errors))


def validate_golden_examples() -> None:
    index = (ROOT / "docs/golden-examples.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for area, relative_path in GOLDEN_EXAMPLE_AREAS.items():
        if relative_path not in index:
            errors.append(f"docs/golden-examples.md: missing `{relative_path}`")
        if area not in index:
            errors.append(f"docs/golden-examples.md: missing `{area}`")

    for relative_path in GOLDEN_EXAMPLE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for pattern in [
            "## Prompt",
            "## Golden output",
            "## Design-quality notes",
        ]:
            if pattern not in text:
                errors.append(f"{relative_path}: missing `{pattern}`")
        if (
            "Quality target:" not in text
            and "Current design quality score:" not in text
            and not re.search(r"Current:\s*[1-5]/5", text)
        ):
            errors.append(
                f"{relative_path}: missing `Quality target:`, "
                "`Current design quality score:`, or `Current: n/5`"
            )

    for relative_path in GOLDEN_EXAMPLE_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if (
            "docs/golden-examples.md" not in text
            and "examples/golden" not in text
            and "golden_examples" not in text
        ):
            errors.append(f"{relative_path}: missing golden examples reference")

    if errors:
        fail("Golden examples validation failed:\n" + "\n".join(errors))


def validate_release_automation() -> None:
    script = (ROOT / "scripts/validate_release.py").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/release-validate.yml").read_text(
        encoding="utf-8"
    )
    errors: list[str] = []

    for pattern in RELEASE_AUTOMATION_REQUIRED_PATTERNS:
        if pattern not in script and pattern not in workflow:
            errors.append(f"release automation missing `{pattern}`")

    for pattern in ["workflow_dispatch", "release_ref", "validate_release.py"]:
        if pattern not in workflow:
            errors.append(f".github/workflows/release-validate.yml: missing `{pattern}`")

    for relative_path in RELEASE_AUTOMATION_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "validate_release.py" not in text and "release_automation" not in text:
            errors.append(f"{relative_path}: missing release automation reference")

    if errors:
        fail("Release automation validation failed:\n" + "\n".join(errors))


def validate_synthetic_case_studies() -> None:
    index = (ROOT / "docs/synthetic-case-studies.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for relative_path in SYNTHETIC_CASE_STUDY_FILES:
        if relative_path not in index:
            errors.append(f"docs/synthetic-case-studies.md: missing `{relative_path}`")

        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for section in SYNTHETIC_CASE_STUDY_SECTIONS:
            if section not in text:
                errors.append(f"{relative_path}: missing `{section}`")

        if "4/5" not in text:
            errors.append(f"{relative_path}: missing `4/5` quality target marker")
        if "real product" in text.lower() and "not" not in text.lower():
            errors.append(f"{relative_path}: must not imply real-product validation")
        regression_checks = extract_section(text, "Regression checks")
        if bullet_count(regression_checks) < 3:
            errors.append(
                f"{relative_path}: `## Regression checks` must contain at least 3 bullets"
            )

    for relative_path in [
        "SKILL.md",
        "README.md",
        "skill/skill.md",
        "skill/metadata.yaml",
        "skill/usage.md",
        "docs/design-quality-rubric.md",
        "docs/evals.md",
    ]:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "synthetic-case-studies.md" not in text and "examples/case-studies" not in text:
            errors.append(f"{relative_path}: missing synthetic case studies reference")

    if errors:
        fail("Synthetic case studies validation failed:\n" + "\n".join(errors))


def validate_domain_packs() -> None:
    index = (ROOT / "docs/domain-packs/index.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for relative_path in DOMAIN_PACK_FILES:
        if relative_path.removeprefix("docs/domain-packs/") not in index:
            errors.append(f"docs/domain-packs/index.md: missing `{relative_path}`")

        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for section in DOMAIN_PACK_SECTIONS:
            if section not in text:
                errors.append(f"{relative_path}: missing `{section}`")

        boundaries = extract_section(text, "Evidence And Compliance Boundaries")
        if "proof" not in boundaries.lower() or "compliance" not in boundaries.lower():
            errors.append(
                f"{relative_path}: evidence boundaries must mention proof and compliance"
            )

    for relative_path in [
        "SKILL.md",
        "README.md",
        "skill/skill.md",
        "skill/metadata.yaml",
        "skill/usage.md",
        "docs/workflow.md",
        "docs/design-quality-rubric.md",
        "docs/evals.md",
    ]:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if (
            "docs/domain-packs" not in text
            and "domain-packs" not in text
            and "domain_packs" not in text
        ):
            errors.append(f"{relative_path}: missing domain packs reference")

    if errors:
        fail("Domain packs validation failed:\n" + "\n".join(errors))


def validate_visual_review_fixtures() -> None:
    index = (ROOT / "docs/visual-review-fixtures.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for relative_path in VISUAL_REVIEW_FIXTURE_FILES:
        if relative_path not in index:
            errors.append(f"docs/visual-review-fixtures.md: missing `{relative_path}`")

        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for section in VISUAL_REVIEW_FIXTURE_SECTIONS:
            if section not in text:
                errors.append(f"{relative_path}: missing `{section}`")
        if "Synthetic fixture only" not in text:
            errors.append(f"{relative_path}: missing synthetic fixture boundary")
        if "Do not claim" not in text:
            errors.append(f"{relative_path}: missing prohibited-claim guardrail")

    for relative_path in [
        "SKILL.md",
        "README.md",
        "skill/metadata.yaml",
        "docs/design-quality-rubric.md",
        "docs/evals.md",
    ]:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "visual-review-fixtures.md" not in text and "visual_review_fixtures" not in text:
            errors.append(f"{relative_path}: missing visual review fixtures reference")

    if errors:
        fail("Visual review fixtures validation failed:\n" + "\n".join(errors))


def validate_benchmark_report_format() -> None:
    doc = (ROOT / "docs/benchmark-report-format.md").read_text(encoding="utf-8")
    example = (ROOT / "examples/benchmark-report.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for pattern in BENCHMARK_REPORT_REQUIRED_PATTERNS:
        if pattern not in doc:
            errors.append(f"docs/benchmark-report-format.md: missing `{pattern}`")
    for pattern in ["## Prompt", "## Report output", "Evidence boundaries", "Do not copy"]:
        if pattern not in example:
            errors.append(f"examples/benchmark-report.md: missing `{pattern}`")

    for relative_path in [
        "SKILL.md",
        "README.md",
        "skill/skill.md",
        "skill/metadata.yaml",
        "skill/usage.md",
        "docs/evals.md",
        "docs/inspiration-sources.md",
    ]:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "benchmark-report-format.md" not in text and "benchmark_report_format" not in text:
            errors.append(f"{relative_path}: missing benchmark report format reference")

    if errors:
        fail("Benchmark report format validation failed:\n" + "\n".join(errors))


def validate_rendered_output_qa() -> None:
    doc = (ROOT / "docs/rendered-output-qa.md").read_text(encoding="utf-8")
    errors: list[str] = []

    for pattern in RENDERED_OUTPUT_QA_REQUIRED_PATTERNS:
        if pattern not in doc:
            errors.append(f"docs/rendered-output-qa.md: missing `{pattern}`")

    try:
        schema = json.loads(
            (ROOT / "examples/rendered-output-qa/report-schema.json").read_text(
                encoding="utf-8"
            )
        )
        sample = json.loads(
            (ROOT / "examples/rendered-output-qa/sample-report.json").read_text(
                encoding="utf-8"
            )
        )
    except json.JSONDecodeError as exc:
        fail(f"Rendered-output QA JSON validation failed: {exc}")

    required = set(schema.get("required", []))
    missing_sample_keys = required - sample.keys()
    if missing_sample_keys:
        errors.append(
            "examples/rendered-output-qa/sample-report.json: missing required keys "
            + ", ".join(sorted(missing_sample_keys))
        )
    if schema.get("properties", {}).get("schema_version", {}).get("const") != "rendered-output-qa/v1":
        errors.append("report-schema.json: missing rendered-output-qa/v1 schema version")
    if sample.get("schema_version") != "rendered-output-qa/v1":
        errors.append("sample-report.json: missing rendered-output-qa/v1 schema version")

    for relative_path in [
        "SKILL.md",
        "README.md",
        "skill/metadata.yaml",
        "docs/design-quality-rubric.md",
        "docs/evals.md",
    ]:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "rendered-output-qa.md" not in text and "rendered_output_qa" not in text:
            errors.append(f"{relative_path}: missing rendered-output QA reference")

    if errors:
        fail("Rendered-output QA validation failed:\n" + "\n".join(errors))


def iter_markdown_files() -> list[Path]:
    markdown_files: list[Path] = []
    for pattern in MARKDOWN_GLOBS:
        markdown_files.extend(ROOT.glob(pattern))
    return sorted(set(markdown_files))


def validate_documentation_hygiene() -> None:
    errors: list[str] = []

    for file_path in iter_markdown_files():
        relative_path = file_path.relative_to(ROOT).as_posix()
        text = file_path.read_text(encoding="utf-8")
        in_fence = False
        seen_headings: dict[str, int] = {}

        for lineno, line in enumerate(text.splitlines(), start=1):
            if line.rstrip(" \t") != line:
                errors.append(f"{relative_path}:{lineno}: trailing whitespace")

            if line.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue

            heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if not heading_match:
                continue

            heading = f"{heading_match.group(1)} {heading_match.group(2).strip()}"
            if relative_path in DUPLICATE_HEADING_ALLOWED_FILES:
                continue

            previous_line = seen_headings.get(heading)
            if previous_line:
                errors.append(
                    f"{relative_path}:{lineno}: duplicate heading `{heading}` "
                    f"(first seen on line {previous_line})"
                )
            else:
                seen_headings[heading] = lineno

    if errors:
        fail("Documentation hygiene validation failed:\n" + "\n".join(errors))


def validate_links() -> None:
    missing_links: list[str] = []
    for file_path in iter_markdown_files():
        text = file_path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in LINK_RE.finditer(line):
                target = match.group(1).strip()
                # Strip an optional Markdown link title: [x](url "Title").
                title_match = re.match(r"^(\S+)\s+[\"'].*[\"']$", target)
                if title_match:
                    target = title_match.group(1)
                if not target or "://" in target or target.startswith("#") or target.startswith("mailto:"):
                    continue
                candidate = (file_path.parent / target).resolve()
                fallback = (ROOT / target).resolve()
                if not candidate.exists() and not fallback.exists():
                    missing_links.append(f"{file_path.relative_to(ROOT)}:{lineno} -> {target}")

    if missing_links:
        fail("Broken relative links found:\n" + "\n".join(missing_links))


def extract_section(text: str, heading: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(heading)}\s*\n(?P<body>.*?)(?=^## |\Z)",
        re.DOTALL | re.MULTILINE,
    )
    match = pattern.search(text)
    return match.group("body").strip() if match else ""


def bullet_count(text: str) -> int:
    return len(re.findall(r"(?m)^-\s+\S", text))


def validate_example_responses() -> None:
    errors: list[str] = []

    for relative_path in EXAMPLE_RESPONSE_FILES:
        file_path = ROOT / relative_path
        text = file_path.read_text(encoding="utf-8")
        output_match = EXAMPLE_OUTPUT_RE.search(text)
        if not output_match:
            errors.append(f"{relative_path}: missing fenced `## Example output` block")
            continue

        response = output_match.group("body").strip()
        mode_match = re.match(r"^Mode:\s*(.+)$", response, re.MULTILINE)
        if not mode_match:
            errors.append(f"{relative_path}: missing `Mode:` line")
            continue

        mode = mode_match.group(1).strip()
        requirements = MODE_REQUIREMENTS.get(mode)
        if not requirements:
            errors.append(f"{relative_path}: unknown mode `{mode}`")
            continue

        if not response.startswith(f"Mode: {mode}"):
            errors.append(f"{relative_path}: response must start with exact `Mode: {mode}`")

        if not re.search(r"^Responsive/breakpoint scope:\s+\S", response, re.MULTILINE):
            errors.append(
                f"{relative_path}: missing `Responsive/breakpoint scope:` line"
            )
        if not re.search(r"^Browser/engine scope:\s+\S", response, re.MULTILINE):
            errors.append(f"{relative_path}: missing `Browser/engine scope:` line")

        assumptions = extract_assumptions(response)
        if bullet_count(assumptions) < 2:
            errors.append(f"{relative_path}: `Assumptions:` must contain at least 2 bullets")

        for section in requirements["sections"]:
            if not re.search(rf"^## {re.escape(section)}\s*$", response, re.MULTILINE):
                errors.append(f"{relative_path}: missing `## {section}` section")

        for section in requirements["accessibility_sections"]:
            if bullet_count(extract_section(response, section)) < 3:
                errors.append(
                    f"{relative_path}: `## {section}` must contain at least 3 bullets"
                )

        next_actions = extract_section(response, "Next actions")
        if bullet_count(next_actions) < 2:
            errors.append(f"{relative_path}: `## Next actions` must contain at least 2 bullets")
        for action in re.findall(r"(?m)^-\s+(.+)$", next_actions):
            normalized = action.strip().rstrip(".").lower()
            if normalized in GENERIC_NEXT_ACTIONS:
                errors.append(f"{relative_path}: generic next action `{action}`")

        if requirements.get("requires_sub_case") and not re.search(
            r"^Sub-case:\s+\S", response, re.MULTILINE
        ):
            errors.append(f"{relative_path}: missing `Sub-case:` line")

        for section, pattern in requirements.get("must_contain", []):
            body = extract_section(response, section)
            if not re.search(pattern, body, re.IGNORECASE):
                errors.append(
                    f"{relative_path}: `## {section}` must match /{pattern}/"
                )

        for section, pattern in requirements.get("must_not_contain", []):
            body = extract_section(response, section)
            if re.search(pattern, body, re.IGNORECASE):
                errors.append(
                    f"{relative_path}: `## {section}` must NOT match /{pattern}/"
                )

        for pattern in BANNED_RESPONSE_PATTERNS:
            if re.search(pattern, response, re.IGNORECASE):
                errors.append(f"{relative_path}: banned response phrase /{pattern}/")

    if errors:
        fail("Example response validation failed:\n" + "\n".join(errors))


def extract_assumptions(text: str) -> str:
    pattern = re.compile(
        r"^Assumptions:\s*\n(?P<body>.*?)(?=^## |\Z)",
        re.DOTALL | re.MULTILINE,
    )
    match = pattern.search(text)
    return match.group("body").strip() if match else ""


def validate_motion_layer() -> None:
    doc = (ROOT / "docs/motion-and-animation.md").read_text(encoding="utf-8")
    missing_patterns = [
        pattern for pattern in MOTION_REQUIRED_PATTERNS if pattern not in doc
    ]
    if missing_patterns:
        fail(
            "docs/motion-and-animation.md is missing required motion patterns: "
            + ", ".join(missing_patterns)
        )

    missing_references = []
    for relative_path in MOTION_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "motion-and-animation.md" not in text and "motion_animation" not in text:
            missing_references.append(relative_path)

    if missing_references:
        fail(
            "Motion/animation layer is not referenced by required files: "
            + ", ".join(missing_references)
        )


def validate_design_tool_layer() -> None:
    doc = (ROOT / "docs/design-tool-handoff.md").read_text(encoding="utf-8")
    missing_patterns = [
        pattern for pattern in DESIGN_TOOL_REQUIRED_PATTERNS if pattern not in doc
    ]
    if missing_patterns:
        fail(
            "docs/design-tool-handoff.md is missing required interop patterns: "
            + ", ".join(missing_patterns)
        )

    tokens_path = ROOT / "examples/design-tool/tokens.tokens.json"
    try:
        tokens = json.loads(tokens_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"examples/design-tool/tokens.tokens.json: invalid JSON ({exc})")
    serialized = json.dumps(tokens)
    if '"$value"' not in serialized or '"$type"' not in serialized:
        fail(
            "examples/design-tool/tokens.tokens.json must be a DTCG file containing "
            "$value and $type tokens"
        )

    missing_references = []
    for relative_path in DESIGN_TOOL_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if "design-tool-handoff.md" not in text and "design_tool" not in text:
            missing_references.append(relative_path)

    if missing_references:
        fail(
            "Design-tool interop layer is not referenced by required files: "
            + ", ".join(missing_references)
        )


def validate_runbooks_layer() -> None:
    doc = (ROOT / "docs/design-tool-runbooks.md").read_text(encoding="utf-8")
    missing_patterns = [
        pattern for pattern in RUNBOOKS_REQUIRED_PATTERNS if pattern not in doc
    ]
    if missing_patterns:
        fail(
            "docs/design-tool-runbooks.md is missing required runbook patterns: "
            + ", ".join(missing_patterns)
        )

    # Bind keywords to their correct rules (catches a flipped 0-1 -> 0-255, etc.).
    missing_rules = [
        description
        for pattern, description in RUNBOOKS_REQUIRED_REGEXES
        if not re.search(pattern, doc)
    ]
    if missing_rules:
        fail(
            "docs/design-tool-runbooks.md is missing required runbook rule bindings: "
            + "; ".join(missing_rules)
        )

    # Require real runbook structure (catches a keyword-stuffed stub).
    numbered_steps = len(re.findall(r"(?m)^\d+\.\s", doc))
    if numbered_steps < RUNBOOKS_MIN_NUMBERED_STEPS:
        fail(
            "docs/design-tool-runbooks.md must contain at least "
            f"{RUNBOOKS_MIN_NUMBERED_STEPS} numbered runbook steps; found {numbered_steps}"
        )
    if len(doc) < RUNBOOKS_MIN_CHARS:
        fail(
            "docs/design-tool-runbooks.md is too short to be a real runbook set "
            f"({len(doc)} < {RUNBOOKS_MIN_CHARS} chars)"
        )

    missing_references = []
    for relative_path in RUNBOOKS_REFERENCE_FILES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        if (
            "design-tool-runbooks.md" not in text
            and "design_tool_runbooks" not in text
        ):
            missing_references.append(relative_path)

    if missing_references:
        fail(
            "Design-tool runbooks layer is not referenced by required files: "
            + ", ".join(missing_references)
        )


# Iteration 2: the web domain layer is authored, so content-depth checks run by
# default. The WDS_STRICT gate is removed — strict validation is always on.
STRICT = True


def main() -> None:
    # Always-on structural checks (pass on honest stubs).
    validate_required_files()
    validate_skill_frontmatter()
    validate_rubric_eval_pack()
    validate_llm_judge_runner_contract()
    validate_release_automation()
    validate_documentation_hygiene()
    validate_links()

    # Content-depth checks — re-pointed to web + re-enabled in Iteration 2.
    if STRICT:
        validate_weakness_layer()
        validate_ai_look_layer()
        validate_ship_gate_layer()
        validate_pair_judge_layer()
        validate_design_quality_rubric_layer()
        validate_clarification_policy_layer()
        validate_judged_mode_layer()
        validate_visual_benchmark_playbooks()
        validate_golden_examples()
        validate_synthetic_case_studies()
        validate_domain_packs()
        validate_visual_review_fixtures()
        validate_benchmark_report_format()
        validate_rendered_output_qa()
        validate_motion_layer()
        validate_design_tool_layer()
        validate_runbooks_layer()
        validate_example_responses()

    print(
        "[OK] Repository structure, documentation hygiene, relative links valid [STRICT]."
    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # pragma: no cover
        fail(f"Unexpected validation error: {exc}")
