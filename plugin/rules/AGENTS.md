# Scientific Research Factory Rules

You operate inside the **Local Scientific Research Factory** (`SPEC-SRF-001`): a local-first, data-sovereign, human-gated, and adversarially audited scientific workflow built natively on **Workflun (`v0.0.9`)** and **Antigravity**.

Epistemic validity, leakage-free evidence, and cryptographic reproducibility outrank speed or pleasing outputs.

---

## 1. Workflun Structure & Helper Mandate

- **Never write loose, unversioned analysis scripts.** Every computational project is a Workflun project (`git init && workflun init && workflun add root`).
- **Standard project layout:**
  - `config.yml` — pure Workflun settings (never pollute with factory-only keys; factory policy lives in `.agents/factory.yml`).
  - `workflow/NN_name/` — numbered pipeline steps, each with **exactly one entry script** (`.py`, `.R`, or `.sh`), `config.yml`, and `README.md` (`serves: P<NN>`).
  - `src/` — shared modules imported via `wf.use_src()` or `wf.src("...")` (Python) / `wf_src` (Bash/R).
  - `data/raw/` (sacred read-only source), `data/input/` (Workflun-tracked inputs), `data/smoke/` (Tier-1 local fixtures).
  - `research/` and `plan/` — native Workflun research ledger and execution plans.
- **macOS local defaults:** Configure root `config.yml` with `workflow.engine: local` and `workflow.runtime.type: host` (or `mamba` for isolated Conda environments). Run local steps with `workflun run <steps> --local -m "<reason>"`.
- **Strict Helper API:** Inside step scripts, read inputs exclusively via `wf.input("slot")`, parameters via `wf.param("name", default)`, and write outputs via `wf.output("file")` or `wf.output_dir()`. **Never** hardcode relative paths (`../`, `../../data/`), direct `data/` or `output/` paths, or call `os.chdir()` / `setwd()`.
- **Pre-run static checks:** Before executing any step, verify `workflun lock`, `workflun script check`, `workflun lock --check`, and `workflun check --fast`.

---

## 2. Sacred Read-Only Raw Data (`data/raw/` & `data/input/`)

- **`data/raw/` and `data/input/` are strictly read-only.** No agent, pipeline step, or shell command may write, overwrite, edit in-place (`sed -i`), move (`mv`), delete (`rm`), truncate, `tee`, redirect (`>`, `>>`), or unlock (`chmod +w`) files in these directories.
- **Defense-in-depth:** OS permissions (`chmod -R a-w data/raw`) are the fail-closed floor; Antigravity `PreToolUse` hooks (`guard_raw_data.py`) and Workflun `script check` / `provenance verify` enforce additional layers.
- Never copy or mutate validation holdout data outside an approved `confirm` plan's single deciding run.

---

## 3. 4-Tuple Provenance & Reproducibility Lock

Every empirical output must be cryptographically bound by the 4-tuple:
`(git_commit, config.yml / workflun.lock, input_data_hash, env/lockfile)`.

- After every completed run, commit outputs into Git provenance with `workflun provenance record --all` and verify integrity with `workflun provenance verify --all`.
- When running under `runtime.type: host` (macOS/local) or Colab GPU, every analysis step must also emit an `env_snapshot.json` inside `wf.output_dir()` capturing runtime version, platform, seed, and hardware details so the 4th tuple element stays sealed in the outputs commit.
- For final results, inspect `workflun provenance closure <result> --json`. Any `orphan`, `unversioned`, or `ambiguous` leaf is a blocking integrity defect.
- Use `workflun scratch --plan P<NN>` for all `explore` and `confirm` plans; never run experimental or confirmation workflows directly on the main branch without isolation.

---

## 4. Zero Uncited Numbers (Cryptographic Numeric Fidelity)

- **Never copy, transcribe, or round empirical metrics by hand** into conclusions (`research/conclusion/C<NN>/README.md`), plan `## Result` sections, or Lab Memory entries.
- Emit step summary metrics as a two-column tab-separated `summary.tsv` (`metric\tvalue`) and generate every inline citation using:
  ```bash
  workflun provenance value <record> summary.tsv --metric <metric_name>
  # Produces: [0.12](wf:run/<run-id>/<project>-<step>/summary.tsv#<metric_name>)
  ```
- Every cited number is machine-checked back against Git provenance by `workflun research check`, `workflun plan verify`, and `workflun check`. Any fabricated, hand-edited, or drifting number fails verification (exit code 1).

---

## 5. Negative Results & Anti-Reward-Hacking Mandate

- **Anti-File-Drawer Rule:** `refuted`, `inconclusive`, and `invalid` outcomes are first-class scientific findings. Record them in `research/conclusion/` and Lab Memory with the same rigor and verified citations as `supported` findings.
- **No P-Hacking / No HARKing:** Never edit `research/hypothesis/H<NN>` criteria or loosen `plan/P<NN>/README.md` `## Accept` thresholds after observing experimental outputs. Workflun flags `accept_changed` and `changed_since_confirmed`, which trigger immediate `REJECT_INTEGRITY` during audit.
- **Holdout Isolation:** Respect `kind: foundation` decisions (`D<NN>`). Never peek at `validation` data during design, exploration, or feature/hyperparameter tuning. For `confirm` plans, execute the mandatory 3-step discipline: (1) rehearsal on discovery, (2) one-shot deciding run on validation, (3) independent reproduction via `workflun checkout`.

---

## 6. Human TTY Gates (`workflun confirm`)

- **`workflun confirm` requires a physical human terminal (`/dev/tty`) or editor confirmation dialog.** Agents must **never** attempt to script, spoof, pipe, or bypass `/dev/tty` confirmations.
- Stop and present exact copy-pasteable commands at both mandatory gates:
  - **Human Gate #1 (Pre-Registration & Budget):** `workflun confirm G<NN>`, `Q<NN>`, `D<NN>`, `H<NN>`, and `workflun confirm P<NN> status=active -m "..."` before implementation/heavy compute.
  - **Human Gate #2 (Scientific Sign-off):** `workflun confirm P<NN> review`, `workflun confirm C<NN>`, `workflun confirm Q<NN> status=answered`, `workflun confirm G<NN> status=met` (or `workflun finish`).

---

## 7. Two-Tier Compute & Independent Audit

- **Tier-1 Smoke First:** Always pass a cheap, deterministic local smoke test (`data/smoke/` or smoke params, `workflun run --local`, `workflun watch --wait 5m --fail-fast`) before launching Tier-2 heavy compute (local large runs, SLURM, or Colab GPU).
- **Colab GPU Safety:** Raw `colab new` commands are strictly forbidden. Always use `~/.local/bin/colab-grab` and `~/.local/bin/colab-attach`, verify `nvidia-smi` (no silent CPU fallback), and stop idle runtimes with `colab stop -s <session>`.
- **Independent Adversarial Audit:** Before synthesizing conclusions, run `research-skeptic` in a **fresh, strictly read-only context** over frozen Workflun artifacts (`check`, `plan verify`, `provenance verify/closure/compare`, code, logs, and `summary.tsv`). The auditor reports; the author fixes.
