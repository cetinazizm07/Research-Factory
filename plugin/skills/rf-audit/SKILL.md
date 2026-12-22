---
name: rf-audit
description: >-
  Stage 6 of the Scientific Research Factory: independent adversarial scientific
  audit executed in a fresh, strictly read-only context over frozen Workflun
  artifacts. Checks data leakage, anti-reward-hacking, numeric fidelity, 4-tuple
  reproducibility, statistical validity, and negative controls. Use before Stage 7
  synthesis or whenever auditing a completed plan.
---

# Stage 6 — Independent Adversarial Scientific Audit

Break confirmation bias by auditing frozen Workflun artifacts in a **fresh, strictly read-only context** (`research-skeptic`). Never trust upstream summaries — verify everything directly against Git commits, locks, logs, and metric files.

Read the full scoring criteria and mandatory JSON output schema in [audit_rubric.md](./references/audit_rubric.md).

## Hard Rules (Goldfish Isolation)

- **Strictly read-only:** Never call `write_file`, `edit_file`, `workflun run`, `workflun provenance record`, or any mutating shell command.
- **Author fixes, auditor reports:** If you discover a defect, record it in `blocking_findings` and emit a `REJECT_*` verdict — do not repair it yourself.
- **Frozen evidence only:** Ignore conversational explanations from the implementer or compute runner.

## Procedure

### 1. Gather Machine-Verified Workflun Evidence

Run read-only verification commands and capture their structured JSON outputs:
```bash
git status --porcelain
workflun check --json
workflun plan show P<NN> --json
workflun plan verify P<NN> --json
workflun provenance verify --all --json
workflun script check --json
workflun lock --check
```

For each key result file (e.g., `output/intermediate/<step>/summary.tsv`):
```bash
workflun provenance closure <result_path> --json
workflun provenance trace <result_path>
```
For `confirm` plans with a rehearsal and deciding run:
```bash
workflun provenance compare <rehearsal_record> <deciding_record> --json
```

### 2. Inspect Six Audit Axes (See `references/audit_rubric.md`)

Evaluate each axis rigorously and mark `"pass"`, `"warn"`, or `"fail"`:
1. **`data_leakage`:** Inspect foundation decision `D<NN>`, split logic in `workflow/`, and runtime `*.reads/*.jsonl` logs. Confirm validation data was never touched during `build`/`explore` and correlated groups (donors/batches) were never split across sets.
2. **`scope_creep`:** Check `accept_changed` and `changed_since_confirmed` in `plan show` / `plan verify`. Any post-launch or post-confirmation modification to `## Accept` thresholds or `H<NN>` is an automatic **`REJECT_INTEGRITY`**.
3. **`numeric_fidelity`:** Spot-check reported metrics via `workflun provenance value <rec> summary.tsv --metric <name> --json`. Flag any mismatch, hand-rounded value, or uncited empirical number as **`REJECT_INTEGRITY`**.
4. **`reproducibility`:** Verify clean `workflun provenance verify --all`, clean `workflun lock --check`, zero `orphan`/`unversioned`/`ambiguous` leaves in `provenance closure`, presence of `env_snapshot.json` for `host`/Colab runs, and `reproduced: met` for `confirm` plans.
5. **`statistical_validity`:** Inspect step code directly against `H<NN>`: check sample sizes, test assumptions, covariates/batch adjustment, multiple-testing corrections, and edge-case handling.
6. **`negative_control_sanity`:** Verify `NaN`/`Inf` checks, null/baseline controls, and absence of metric artifacts or implausibly perfect leakage signals.

### 3. Emit Mandatory `ScientificAuditReport`

Produce the structured JSON report specified in [audit_rubric.md](./references/audit_rubric.md) with:
- `verdict`: `"PASS" | "CONDITIONAL_PASS" | "REJECT_METHODOLOGY" | "REJECT_INTEGRITY"`
- Routing:
  - `REJECT_INTEGRITY` -> return to `pipeline-engineer` (Stage 4).
  - `REJECT_METHODOLOGY` -> return to `research-methodologist` (Stage 2).
  - `PASS` or `CONDITIONAL_PASS` -> clear to proceed to Stage 7 (`rf-synthesize`).
