---
purpose: Validate Local Scientific Research Factory v0.1 end-to-end on a deterministic synthetic donor interferon-score cohort.
finished:
registration: autonomous
budget: 30
---
# synthetic-pilot

Deterministic bioinformatics/statistics micro-experiment validating the Local Scientific Research Factory (`SPEC-SRF-001` v0.1 MVP) on top of real Workflun `v0.0.9`.

A synthetic 40-donor cohort (`data/raw/cohort.tsv`) with balanced treatment arms (`control` vs `treated`) and processing batches (`B1`, `B2`) is deterministically split by donor into held-out `validation.tsv` and exploratory `discovery.tsv`, and summary statistics (`mean_diff`, `p_value`, `n_samples`) plus an environment snapshot (`env_snapshot.json`) are measured strictly on `discovery.tsv`.

## Quickstart (Portable Runner)

This directory contains clean, Git-trackable source files with **no nested `.git/` or generated runtime state** so it clones cleanly from GitHub. Execute the full reproducible Workflun pipeline into a fresh working directory with:

```bash
# Run in a fresh temporary directory (auto-cleaned after printing summary)
python3 run_pilot.py

# Or materialize and inspect a standalone Workflun v0.0.9 repo on disk
python3 run_pilot.py --workdir "/tmp/synthetic-pilot-run"
```

What `run_pilot.py` does automatically inside `--workdir`:
1. Copies the pilot sources (`config.yml`, `README.md`, `.agents/factory.yml`, `data/`, `workflow/`).
2. Initializes a standalone Git + Workflun `v0.0.9` repository (`git init`, `workflun init`, `workflun add root`).
3. Commits the synthetic raw data and **locks `data/raw/` read-only at the OS layer (`chmod -R a-w data/raw`)** so writes fail closed even without hooks.
4. Creates real Workflun research & plan records (`G01`, `Q01`, `H01`, `D01` foundation split, `P01` build plan).
5. Runs `workflun lock`, `workflun script check`, `workflun lock --check`, `workflun run 01:02 --local`, `workflun watch`, `workflun provenance record --all`, `workflun provenance verify --all`, `workflun provenance value`, `workflun provenance closure`, and `workflun check --json`.

## Layout

All steps live in the root project under `workflow/`:

- `workflow/01_split/`: Deterministic stratified donor split of `data/raw/cohort.tsv` into `discovery.tsv` and `validation.tsv`.
- `workflow/02_measure/`: Computes Welch two-sample summary statistics (`mean_diff`, `p_value`, `n_samples`) on `discovery.tsv` into two-column `summary.tsv` and records `env_snapshot.json`.

## Data from outside

- `data/raw/cohort.tsv`: Synthetic 40-donor cohort generated deterministically for v0.1 acceptance testing (no real human subjects; zero external license/consent restrictions). `run_pilot.py` locks `data/raw/` read-only (`chmod -R a-w data/raw`) inside the generated Workflun workspace.
- `data/smoke/cohort_smoke.tsv`: Small 8-donor smoke fixture matching the `cohort.tsv` schema.

## Conventions

- Execution runs locally (`workflow.engine: local`, `runtime.type: host`) using Python 3 stdlib only (no external packages required).
- Fixed seed (`seed: 42`) and deterministic donor-stratified splitting guarantee byte-identical reproducibility across runs.
- `summary.tsv` uses two-column `metric\tvalue` format so `workflun provenance value 02_measure summary.tsv --metric mean_diff` produces cryptographically verified `wf:run/...` citations.

## Human Gate Items Awaiting Interactive TTY Confirmation

Agents never forge `/dev/tty` confirmations. Inside a materialized `--workdir`, a human researcher seals the protocol and settings interactively with:

```bash
workflun confirm settings registration=human budget=20
workflun confirm D01 -m "Approve stratified discovery/validation donor split"
workflun confirm H01 -m "Pre-register interferon score hypothesis"
workflun confirm P01 status=active -m "Approve initial build plan"
```

## People

Local Scientific Research Factory v0.1 pilot (synthetic validation project).
