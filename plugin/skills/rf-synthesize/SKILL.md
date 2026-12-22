---
name: rf-synthesize
description: >-
  Stages 7 and 8 of the Scientific Research Factory: generate cryptographically
  verified metric citations via `workflun provenance value`, record positive and
  negative conclusions (C), verify and close plans (P), update cross-project Lab
  Memory (YAML + MD + index.json), and prepare Human Gate #2 TTY sign-off commands.
  Use only after Stage 6 adversarial audit returns PASS or CONDITIONAL_PASS.
---

# Stages 7–8 — Synthesis, Lab Memory Archival & Human Gate #2

Transform audited experimental outputs into cryptographically verified scientific conclusions and durable cross-project Lab Memory — recording **negative, inconclusive, and invalid results with the exact same rigor as supported ones**.

## Prerequisites

- Stage 6 (`rf-audit` / `research-skeptic`) MUST have returned `PASS` or `CONDITIONAL_PASS`.
- Never fabricate, transcribe, or hand-round numbers. Every empirical value MUST come from `workflun provenance value`.

## Procedure

### 1. Extract Cryptographically Verified Metric Citations

Query every metric from recorded `summary.tsv` (or line-based result files) using Workflun:
```bash
workflun provenance value <record> summary.tsv --metric mean_diff --json
workflun provenance value <record> summary.tsv --metric p_value --json
workflun provenance value <record> summary.tsv --metric n_samples --json
```
Copy the exact returned citation links verbatim, e.g.:
```markdown
[-0.112](wf:run/7d3b23c49ead7351/root-02_measure/summary.tsv#mean_diff)
```

### 2. Draft the Workflun Conclusion (`C<NN>`) — Anti-File-Drawer Mandate

Create the conclusion entry for **any** completed outcome (`supported`, `refuted`, `inconclusive`, or `invalid`):
```bash
workflun research new conclusion "<Clear, falsifiable conclusion title>" \
  --set level=<0..4> \
  --set from=P<NN> \
  --set hypothesis=H<NN> \
  --set outcome=<supported|refuted|inconclusive|invalid> \
  --set answers=Q<NN> \
  --by agent -m "synthesize: record audited conclusion for H<NN>"
```
Populate `research/conclusion/C<NN>_<slug>/README.md` with:
- Exact `[value](wf:run/...)` citations for every empirical number.
- `## Sources` listing the provenance records and foundation split `D<NN>`.
- Explicit limitations, any `CONDITIONAL_PASS` warnings from Stage 6, and failure-mode diagnosis if `refuted`/`inconclusive`/`invalid`.

Commit the conclusion body:
```bash
workflun research set C<NN> -m "synthesize: write verified metrics and evidence summary"
```

### 3. Verify Plan & Run Full Integrity Check

Update `plan/P<NN>_<slug>/README.md` `## Result` using verified `wf:run/...` citations, then verify and close the plan:
```bash
workflun plan set P<NN> -m "synthesize: record verified plan Result"
workflun plan verify P<NN> --json
workflun plan set P<NN> status=done -m "synthesize: all Accept criteria verified and audited"
workflun check --json
```
Confirm `workflun check --json` reports `"ok": true` (zero citation mismatches, zero provenance errors).

### 4. Update Cross-Project Lab Memory

Locate `lab_memory_path` from `.agents/factory.yml` (default `~/lab-memory`). Create:
- `entries/LM-YYYY-NNNN.yaml` containing:
  - `schema_version: 1`, `id`, `created_at`, `project` (`name`, `repo_url_or_path`, `workflun_ids`)
  - `classification` (`domain_tags`, `outcome`, `evidence_level`, `human_confirmed: false` until Gate #2, `audit_verdict`)
  - `provenance_lock` (4-tuple: `launch_commit`, `outputs_commit`, `run_id`, `step_target`, `definition_id`, `execution_id`, `env_lock_ref`, `input_data_fingerprints`)
  - `verified_metrics[]` (exact `workflun provenance value` entries)
  - `scientific_summary` (`claim_tested`, `finding`, `failure_mode`, `lessons_for_future_intake[]`)
  - `compute_profile` (`tier1_smoke_seconds`, `tier2_engine`, `tier2_hardware`, `tier2_wall_seconds`, `estimated_cost_usd`)
- `entries/LM-YYYY-NNNN.md`: concise human-readable summary of findings and lessons.
- Update `index.json` with the new record's metadata (`id`, `domain_tags`, `outcome`, `failure_mode`, `project`, `date`).

### 5. Stop at Stage 8 — Human Gate #2 Sign-off Briefing

Present the Stage 6 audit verdict, verified conclusions, negative-result lessons, and exact copy-pasteable commands for the human researcher to execute in their own TTY:
```bash
workflun confirm P<NN> review -m "Visual and methodological review complete"
workflun confirm C<NN> -m "Conclusion confirmed"    # or: workflun confirm C<NN> --dispute
workflun confirm Q<NN> status=answered -m "Question answered by C<NN>"
workflun confirm G<NN> status=met -m "Goal achieved"
# When all project goals are met:
workflun finish
```
If follow-up hypotheses emerge, loop cleanly back to Stage 1 (`rf-intake`) or draft a new plan version (`workflun plan new --version-of P<NN>`).
