---
name: rf-design
description: >-
  Stages 2 and 3 of the Scientific Research Factory: blinded experimental design,
  falsifiable hypotheses (H), foundation holdout decisions (D), Workflun plans (P)
  with machine-checkable Accept thresholds and compute budgets, and Human Gate #1
  TTY confirmation preparation. Use before implementing pipeline steps.
---

# Stages 2–3 — Experimental Design & Human Gate #1

Lock falsifiable hypotheses, leakage-free data splits, acceptance thresholds, and compute budgets **before** writing pipeline code or inspecting holdout data.

## Blinded Design Rules

- Operate strictly from `IntakeGroundingReport`, dataset metadata/schemas, and prior assumptions (`G`, `Q`, `A`).
- **Never read validation holdout files or compute validation metrics during design.**
- Never promise or run `workflun confirm` on behalf of the user — Workflun strictly requires a physical human `/dev/tty` or editor dialog.

## Procedure

### 1. Register Falsifiable Hypotheses (`H<NN>`)

Every hypothesis must specify a primary endpoint, expected effect direction/magnitude, statistical test, covariate/batch adjustment, multiple-testing control, and explicit failure criterion:
```bash
workflun research new hypothesis "<Falsifiable hypothesis statement>" \
  --set question=Q01 --by agent -m "design: register falsifiable hypothesis H01"
```
Populate the hypothesis criteria in `research/hypothesis/H01_*/README.md`, then commit:
```bash
workflun research set H01 -m "design: write statistical test and falsification criteria"
```

### 2. Lock Holdout Boundary with a Foundation Decision (`D<NN>`)

Define how discovery and validation data are separated so Workflun's run-time holdout guard blocks unauthorized validation reads:
```bash
workflun research new decision "<Stratified discovery/validation split policy>" \
  --set kind=foundation \
  --set route=split \
  --set discovery="output/intermediate/01_split/discovery.tsv" \
  --set validation="output/intermediate/01_split/validation.tsv" \
  --by agent -m "design: lock discovery/validation holdout boundary"
```
*(When splitting is not applicable, use `--set route=pre-specified --set data=<glob>` or `--set route=same-data --set data=<glob>`.)*
Verify that correlated units (donors, patients, processing batches) are never split across discovery and validation.

### 3. Draft Execution Plan (`P<NN>`) with Accept Thresholds & Budget

Select the appropriate plan kind:
- `build`: foundational preprocessing, QC, and deterministic cohort splitting (main branch).
- `explore`: hypothesis generation, modeling, and parameter tuning on **discovery only** (isolated `workflun scratch --plan` worktree).
- `confirm`: pre-registered hypothesis test with rehearsal on discovery + **one-shot deciding run** on validation + reproduction checkout.

Create the plan:
```bash
# Example: build or explore plan
workflun plan new --kind build "<Plan title>" \
  --set serves=G01,Q01 --by agent -m "design: propose build plan"

# Example: confirm plan testing H01 under D01
workflun plan new --kind confirm "<Test H01 on held-out validation>" \
  --set serves=Q01 --set tests=H01 --set foundation=D01 --set budget=20 \
  --by agent -m "design: propose confirmation plan"
```

Edit `plan/P<NN>_<slug>/README.md` to complete:
- **`## Accept` table:** Concrete, machine-checkable rows referencing step outputs (e.g., `summary.tsv` metrics, file existence, determinism checks) with unambiguous numeric thresholds.
- **`## Review` checklist:** Items requiring human visual/domain review at Human Gate #2.
- **`## Tasks` checklist:** Discrete implementation and verification steps.
- **Controls & Compute Budget:** Specify negative/null controls, confounding checks, Tier-1 local smoke duration (`<= 120s`), and Tier-2 compute estimate (engine, hardware, wall time, run count).

Commit the edited plan README:
```bash
workflun plan set P01 -m "design: specify Accept table, Review items, controls, and budget"
```

### 4. Validate Protocol Consistency

Run static checks to ensure zero broken links or malformed frontmatter:
```bash
workflun research check
workflun plan check
workflun plan show P01 --json
```

### 5. Stop at Stage 3 — Human Gate #1 Briefing

Present a clear design summary (hypotheses, holdout globs, `## Accept` thresholds, negative controls, and compute budget) alongside exact copy-pasteable commands for the human researcher to run in their own interactive terminal:
```bash
workflun confirm settings registration=human budget=20
workflun confirm G01 -m "Goal approved"
workflun confirm Q01 -m "Question approved"
workflun confirm D01 -m "Discovery/validation split boundary approved"
workflun confirm H01 -m "Hypothesis and statistical thresholds pre-registered"
workflun confirm P01 status=active -m "Plan and compute budget approved"
```
Do **not** advance to Tier-2 compute or `confirm` execution until the human confirms these gates.
