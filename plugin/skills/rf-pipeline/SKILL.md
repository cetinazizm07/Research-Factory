---
name: rf-pipeline
description: >-
  Stages 4 and 5 of the Scientific Research Factory: implement reproducible Workflun
  steps with the strict helper API, run static lock/script checks, execute Tier-1
  local smoke tests followed by gated Tier-2 compute (local, SLURM, or Colab GPU),
  and record full Git provenance. Use when coding or running scientific pipelines.
---

# Stages 4–5 — Reproducible Pipeline Implementation & Two-Tier Execution

Build transparent, deterministic Workflun steps and run them through strict two-tier execution (cheap local smoke first, gated heavy compute second) with unbroken 4-tuple provenance.

## Stage 4 — Workflun Implementation

### 1. Confirm Plan State & Choose Workspace

Inspect plan status and active workspace requirements first:
```bash
workflun status --json
workflun plan show P01 --json
```
- For **`build` / `change`** plans: implement on the main project branch.
- For **`explore` / `confirm`** plans: create and work inside an isolated Workflun worktree:
  ```bash
  workflun scratch --plan P01
  # Work inside workspaces/<p01-slug>/
  ```

### 2. Scaffold Steps & Shared Code

Add numbered steps and keep shared library code under `src/`:
```bash
workflun add step 01 split
workflun add step 02 measure
```
Every `workflow/NN_name/` step MUST satisfy:
- **Exactly one entry script** (`.py`, `.R`, or `.sh`).
- `config.yml` declaring all inputs under `provenance.inputs` and parameters under `script:`.
- `README.md` declaring `serves: P<NN>` in YAML frontmatter.

### 3. Strict Workflun Helper API & Output Conventions

Inside Python step scripts:
```python
import json, platform, sys
from pathlib import Path
from workflun import wf

# Shared library code in src/
wf.use_src()

# Declared inputs & parameters (NEVER hardcode ../ or data/ paths or call os.chdir())
cohort_path = Path(wf.input("cohort"))
seed = int(wf.param("seed", 42))

# Outputs inside step's managed output directory
summary_path = Path(wf.output("summary.tsv"))
env_path = Path(wf.output("env_snapshot.json"))
```
- **Machine-verifiable metrics (`summary.tsv`):** Write two tab-separated columns (`metric\tvalue`) with unique metric names so `workflun provenance value <rec> summary.tsv --metric <name>` extracts exact citations.
- **Host/Colab 4th-tuple lock (`env_snapshot.json`):** For `runtime.type: host` (macOS/local) and Colab runs, write Python/R version, OS/platform, seed, and key package versions into `wf.output("env_snapshot.json")`.
- **Path & determinism hygiene:** Quote paths cleanly (workspaces may contain spaces), sort inputs deterministically, and pin all RNG seeds from `wf.param("seed")`.

### 4. Mandatory Static Verification Gates

Run all four checks before any execution:
```bash
workflun lock
workflun script check
workflun lock --check
workflun check --fast
```
Fix every finding (path leaks, undeclared slots, stale locks) before proceeding to Stage 5.

---

## Stage 5a — Tier-1 Cheap Local Smoke Test (Mandatory First)

Validate schema, determinism, NaN/Inf absence, and runtime/memory envelope locally using `data/smoke/` or smoke parameters before launching heavy compute:
```bash
workflun run 01:02 --local -m "tier1-smoke: verify schema, determinism, and summary.tsv"
workflun watch --wait 5m --fail-fast
```
Verify:
- Exit status 0 for every step.
- Expected output files exist, non-empty, no `NaN`/`Inf` in `summary.tsv`.
- Runtime and memory scale cleanly within the approved plan budget.

---

## Stage 5b — Tier-2 Gated Heavy Compute

Only launch after Tier-1 smoke passes and Human Gate #1 (`P<NN>` `status: active`) is confirmed.

### Option A — Local Workstation (macOS / Linux)
```bash
workflun run 01:02 --local -m "P01: full local execution"
workflun watch --wait 30m --record
workflun provenance record --all
```

### Option B — SLURM HPC
```bash
workflun env <env_name>           # build/verify Guix or Mamba env
workflun run 01:02 -m "P01: SLURM execution"
workflun watch --wait 30m --record
```

### Option C — Google Colab GPU (`colab-grab` / `colab-attach` ONLY)
**Raw `colab new` is strictly prohibited** (blocked by `PreToolUse` hook). Follow the two-stage safe workflow:
```bash
# Zero-billing pre-check
colab --auth=oauth2 sessions
colab --auth=oauth2 usage

# Stage 1: immediate L4 GPU (verifies nvidia-smi, blocks double-billing)
colab-grab --gpu L4 -s l4_base

# Optional Stage 2: queue A100 in background while keeping L4 alive
colab-grab --gpu A100 -s a100_work --allow-existing --log-file ~/.config/colab-cli/grab_a100.log

# Or attach to an active browser [?] GPU runtime (blocks silent CPU fallback)
colab-attach --gpu A100 -s a100_work
```
Download outputs + `colab_env_snapshot.json` into `wf.output_dir()`, record provenance, and immediately terminate idle GPUs:
```bash
colab stop -s l4_base
```

### `confirm` Plan Three-Step Discipline (One-Shot + Repro)
1. **Rehearsal:** Run on `discovery` inside `workspaces/<p>-<slug>/` -> `workflun provenance record --all`.
2. **One-Shot Deciding Run:** Switch only the declared input slot to `validation` and run **once** -> `workflun provenance record --all` (Workflun refuses a second deciding run or parameter tweak).
3. **Independent Reproduction:**
   ```bash
   workflun checkout <run-id>/<step> --name repro-<p>
   # Inside workspaces/repro-<p>/: rerun step and record
   workflun provenance record --all
   ```

### Final Post-Run Verification
```bash
workflun provenance record --all
workflun provenance verify --all --json
workflun status --json
```
Hand off frozen artifacts (without conversational persuasion) to Stage 6 (`rf-audit`).
