---
name: rf-intake
description: >-
  Stage 1 of the Scientific Research Factory: initialize or inspect a Workflun
  research project, inventory data/raw strictly read-only, search prior positive
  and negative Lab Memory findings plus literature, and draft Workflun G/Q/A entries.
  Use when starting a new research project, intake, or follow-up question.
---

# Stage 1 — Intake, Lab-Memory & Literature Grounding

Establish epistemic grounding before designing experiments or writing analysis code. Prevent duplicate dead ends by checking prior negative findings first.

## Prerequisites & Guardrails

- **Read-only on raw data:** Never modify, move, or write to `data/raw/` or `data/input/`.
- **No validation peeking:** If a dataset already has a discovery/validation split, inspect schema and sample counts only — never inspect validation outcomes.
- **Workflun-native:** All project state lives in Workflun (`config.yml`, `research/`, `plan/`, `workflow/`), with factory policy in `.agents/factory.yml`.

## Procedure

### 1. Inspect or Bootstrap the Workflun Project

If the directory is already a Workflun project, read its current state first:
```bash
workflun status --json
workflun brief --depth open --json
```

If starting a brand-new research project, bootstrap it cleanly (handling spaces in paths):
```bash
git init
workflun init
workflun add root
```
Ensure root `config.yml` uses macOS local defaults (`workflow.engine: local`, `workflow.runtime.type: host` or `mamba`), create `data/raw`, `data/input`, `data/smoke`, `src/`, and place `.agents/factory.yml` (see `templates/factory.yml` or `templates/init_research_project.sh`). Once raw data is placed into `data/raw/`, lock it fail-closed at the OS layer:
```bash
chmod -R a-w "data/raw"
```

### 2. Read-Only Raw Data Inventory

Inspect files in `data/raw/` and `data/input/` using read-only commands only (`ls -lh`, `wc -l`, `head -n 5`, `shasum -a 256`):
- Record file names, byte sizes, SHA-256 checksums, column headers, sample/donor ID structure, potential batch or replicate grouping columns, and missingness patterns.
- Identify candidate stratification units (e.g., donor, patient, batch) to prevent leakage during Stage 2 design.

### 3. Query Cross-Project Lab Memory (Positive & Negative Findings)

Read `lab_memory_path` from `.agents/factory.yml` (default `~/lab-memory`). If `index.json` or `entries/LM-*.yaml` exists:
- Filter by overlapping `domain_tags`, dataset names, methods, and `failure_mode`.
- Prioritize prior `refuted`, `inconclusive`, `invalid`, and `abandoned_method` records so Stage 2 avoids repeating known confounders or failed designs.

### 4. Literature Grounding

Survey domain baselines, known confounders, standard statistical tests, and required negative controls using available literature/search tools. Summarize concise citations and methodological constraints.

### 5. Draft Workflun Research Entries (`G`, `Q`, `A`)

Create structured research ledger entries via real Workflun v0.0.9 commands (always pass `--by agent`):
```bash
workflun research new goal "<Concise scientific deliverable or aim>" --by agent -m "intake: define primary research goal"
workflun research new question "<Specific empirical question>" --set goals=G01 --by agent -m "intake: define primary question"
workflun research new assumption "<Key assumption taken without direct testing>" --by agent -m "intake: document core assumption"
```
Fill in the body sections of each generated `research/<category>/<ID>_<slug>/README.md`, then commit edits cleanly:
```bash
workflun research set G01 -m "intake: populate goal scope and background"
workflun research set Q01 -m "intake: populate question context"
workflun research set A01 -m "intake: populate assumption rationale"
```

### 6. Verify & Produce `IntakeGroundingReport`

Run:
```bash
workflun research check
workflun brief --depth open --json
```
Deliver a concise `IntakeGroundingReport` containing:
- `prior_lab_failures[]` and `prior_lab_successes[]`
- `literature_summary[]`
- `dataset_constraints[]` (schema, sample counts, grouping/batch units, checksums)
- `recommended_baselines[]`
- Created Workflun IDs (`G<NN>`, `Q<NN>`, `A<NN>`) ready for Stage 2 (`rf-design`).
