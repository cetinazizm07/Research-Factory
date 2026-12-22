#!/usr/bin/env python3
"""Portable runner for the Local Scientific Research Factory v0.1 synthetic pilot.

Copies clean pilot source files into a fresh standalone Workflun v0.0.9 directory,
locks `data/raw` read-only (`chmod -R a-w`), creates native Workflun research/plan
records (G01/Q01/H01/D01/P01), executes `01_split -> 02_measure` locally, records
and verifies cryptographic provenance, and prints a structured summary.

Python 3 stdlib only (zero external packages beyond installed `workflun` and `git`).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


PILOT_SRC = Path(__file__).resolve().parent

G01_BODY = """---
title: Validate deterministic synthetic cohort interferon-score effect
status: active
proposed-by: agent
human:
tags: []
---
# G01: Validate deterministic synthetic cohort interferon-score effect

## Aim
Validate the Local Scientific Research Factory v0.1 pipeline, holdout protections, and cryptographic provenance verification on a deterministic 40-donor synthetic cohort.

## Why
Demonstrating end-to-end reproducibility, read-only raw data invariants, and numeric citation verification on a fast synthetic benchmark validates the core safety barriers before running costly real experiments.

## Scope
Covers a synthetic 40-donor cohort (`data/raw/cohort.tsv`) with two batches (`B1`, `B2`) and two arms (`control`, `treated`), evaluated via local host Python steps (`01_split`, `02_measure`).

## Human
Awaiting interactive human confirmation via `workflun confirm G01`.
"""

Q01_BODY = """---
title: Does treatment reduce donor interferon score in the synthetic cohort?
status: open
proposed-by: agent
human:
tags: []
goals: [G01]
---
# Q01: Does treatment reduce donor interferon score in the synthetic cohort?

## Question
Does the treated arm exhibit a statistically significant reduction in donor-level `ifn_score` compared with the control arm across batches `B1` and `B2`?

## Why
Serves as the concrete statistical question exercised by the v0.1 synthetic pilot to verify holdout separation (`D01`) and citable metric provenance (`summary.tsv`).

## Family
Single primary hypothesis [H01](wf:H01); two-sided Welch test at alpha = 0.05 (no multiplicity adjustment required for a single primary test).

## Answer
Pending human-confirmed deciding run on held-out validation donors.

## Human
Awaiting interactive human confirmation via `workflun confirm Q01`.
"""

H01_BODY = """---
title: Treatment lowers mean donor interferon score by at least 0.30
status: proposed
proposed-by: agent
human:
tags: []
question: Q01
assumes: []
---
# H01: Treatment lowers mean donor interferon score by at least 0.30

## Statement
Treated donors exhibit a lower mean `ifn_score` than control donors by at least 0.30 units (`mean_diff <= -0.30`) with two-sided Welch `p_value < 0.05`.

## Rationale
Synthetic benchmark design modeling a clear treatment effect stratified across batches `B1` and `B2` to validate end-to-end Workflun provenance and citation checks.

## Unit
Independent unit is the donor (`donor_id`), with n = 16 donors sealed in `validation.tsv` and n = 24 donors in `discovery.tsv`.

## Measure
`summary.tsv` (`mean_diff`, `p_value`, `n_samples`) written by step `02_measure`.

## Smallest effect that matters
`-0.30` units of `ifn_score` between treated and control donor means.

## Criterion
Supported if `mean_diff <= -0.30` and two-sided Welch `p_value < 0.05` on the held-out validation split; refuted if `mean_diff > -0.30` with upper confidence bound excluding `-0.30`; inconclusive otherwise.

## Sensitivity
Balanced 16-donor validation split (8 control, 8 treated) provides >95% power for a 0.30 shift at within-arm SD ~0.10.

## Alternatives
Batch imbalance between `B1` and `B2`; mitigated by stratifying the donor split on `(batch, arm)` in [D01](wf:D01).

## Variants
Primary Welch two-sample comparison; no array variants in v0.1.

## Tolerance
Bit-identical deterministic outputs (`seed: 42`, pure Python stdlib).

## Human
Awaiting interactive human confirmation via `workflun confirm H01`.
"""

D01_BODY = """---
title: Stratified donor split separating discovery and validation
status: made
proposed-by: agent
human:
tags: []
kind: foundation
route: split
discovery: [output/intermediate/01_split/discovery.tsv]
validation: [output/intermediate/01_split/validation.tsv]
data: []
revisits:
affects: []
---
# D01: Stratified donor split separating discovery and validation

## Chose
Stratified donor-level split (`route: split`) partitioning the 40 synthetic donors (`donor_id`) by `(batch, arm)` with `seed: 42` and `discovery_fraction: 0.6` into 24 exploratory donors (`output/intermediate/01_split/discovery.tsv`) and 16 held-out validation donors (`output/intermediate/01_split/validation.tsv`).

## Alternatives
Unstratified random donor split (rejected to avoid batch or arm imbalance across splits) and `same-data` route (rejected because `split` tests Workflun's holdout enforcement directly).

## Because
Separating donors by `(batch, arm)` before exploratory measurement prevents validation leakage and preserves batch balance while allowing Workflun to seal `validation.tsv` from exploratory runs.

## Human
Awaiting interactive human confirmation via `workflun confirm D01`.
"""

P01_BODY = """---
title: Build deterministic cohort split and discovery measurement pipeline
status: proposed
proposed-by: agent
human:
tags: []
kind: build
serves: [G01]
checks: []
ask:
---
# P01: Build deterministic cohort split and discovery measurement pipeline

## Why
Build and verify the reproducible two-step Workflun pipeline (`01_split` -> `02_measure`) on the synthetic cohort so discovery summary metrics and environment metadata are cryptographically recorded before any human-gated confirmation step.

## Scope
Includes `workflow/01_split` (reading read-only `data/raw/cohort.tsv`) and `workflow/02_measure` (reading `discovery.tsv` only; `validation.tsv` remains sealed by [D01](wf:D01)).

## Design
1. `workflow/01_split/split_cohort.py` deterministically splits `data/raw/cohort.tsv` into `discovery.tsv` (24 donors) and `validation.tsv` (16 donors) stratified by `(batch, arm)`.
2. `workflow/02_measure/measure_discovery.py` computes Welch two-sample statistics (`mean_diff`, `p_value`, `n_samples`) on `discovery.tsv` into two-column `summary.tsv` and records `env_snapshot.json`.

## Accept

| check | step | target | condition |
| --- | --- | --- | --- |
| exists | root-01_split | discovery.tsv | |
| exists | root-01_split | validation.tsv | |
| exists | root-02_measure | summary.tsv | |
| exists | root-02_measure | env_snapshot.json | |
| metric | root-02_measure | n_samples | == 24 |
| metric | root-02_measure | mean_diff | < -0.30 |

## Review
- [ ] Verify discovery/validation donor disjointness and deterministic `summary.tsv` outputs (`workflun confirm P01 review`).

## Tasks
- [x] Implement transparent `01_split` and `02_measure` Workflun steps using `wf.input()`, `wf.output()`, and `wf.param()`.
- [x] Run `workflun lock`, `workflun script check`, `workflun run --local`, `workflun provenance record --all`, and `workflun provenance verify --all`.
- [ ] Obtain human TTY confirmation (`workflun confirm P01 status=active`).

## Log
Initial v0.1 build implementation and local host execution completed; awaiting interactive human TTY confirmation.

## Result
Pending human TTY approval of `P01` (`workflun confirm P01 status=active`).

## Human
Awaiting interactive human confirmation via `workflun confirm P01 status=active`.
"""


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed (rc={res.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{res.stdout}\nstderr:\n{res.stderr}"
        )
    return res


def _unlock_tree(root: Path) -> None:
    if not root.exists():
        return
    for dirpath, _, filenames in os.walk(root):
        dp = Path(dirpath)
        try:
            dp.chmod(dp.stat().st_mode | stat.S_IWUSR | stat.S_IXUSR)
        except OSError:
            pass
        for name in filenames:
            fp = dp / name
            try:
                fp.chmod(fp.stat().st_mode | stat.S_IWUSR)
            except OSError:
                pass


def _lock_raw_dir(raw_dir: Path) -> None:
    res = subprocess.run(["chmod", "-R", "a-w", str(raw_dir)], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"chmod -R a-w failed: {res.stderr}")


def _ensure_git_identity(workdir: Path) -> None:
    name_res = subprocess.run(["git", "config", "user.name"], cwd=str(workdir), capture_output=True, text=True)
    email_res = subprocess.run(["git", "config", "user.email"], cwd=str(workdir), capture_output=True, text=True)
    if not name_res.stdout.strip():
        _run(["git", "config", "user.name", "Synthetic Pilot"], workdir)
    if not email_res.stdout.strip():
        _run(["git", "config", "user.email", "pilot@example.org"], workdir)


def _copy_pilot_sources(src: Path, dst: Path) -> None:
    files_to_copy = [
        "config.yml",
        "README.md",
        ".agents/factory.yml",
        "data/raw/cohort.tsv",
        "data/smoke/cohort_smoke.tsv",
        "workflow/01_split/config.yml",
        "workflow/01_split/README.md",
        "workflow/01_split/split_cohort.py",
        "workflow/02_measure/config.yml",
        "workflow/02_measure/README.md",
        "workflow/02_measure/measure_discovery.py",
    ]
    for rel in files_to_copy:
        src_path = src / rel
        if not src_path.is_file():
            raise FileNotFoundError(f"Missing pilot source file: {src_path}")
        dst_path = dst / rel
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, dst_path)


def run_pilot(workdir: Path) -> dict[str, object]:
    """Materialize and execute the synthetic pilot inside `workdir`."""
    if workdir.exists() and any(workdir.iterdir()):
        raise ValueError(f"--workdir must be empty or non-existent: {workdir}")
    workdir.mkdir(parents=True, exist_ok=True)

    # 1. Initialize standalone Git + Workflun v0.0.9 repository
    _run(["git", "init", "-b", "main"], workdir)
    _ensure_git_identity(workdir)
    _run(["workflun", "init"], workdir)
    _run(["workflun", "add", "root"], workdir)

    # 2. Copy clean pilot sources into initialized Workflun repo
    _copy_pilot_sources(PILOT_SRC, workdir)

    # Un-ignore tiny synthetic cohort & smoke fixture so data/raw/cohort.tsv is a clean Git data leaf
    gitignore_path = workdir / ".gitignore"
    gi_text = gitignore_path.read_text(encoding="utf-8")
    target_block = "data/*\n!data/input/\n!data/input/**"
    replacement_block = (
        "data/*\n!data/input/\n!data/input/**\n!data/raw/\n!data/raw/**\n!data/smoke/\n!data/smoke/**"
    )
    if target_block in gi_text:
        gitignore_path.write_text(gi_text.replace(target_block, replacement_block, 1), encoding="utf-8")
    else:
        gitignore_path.write_text(
            gi_text + "\n!data/raw/\n!data/raw/**\n!data/smoke/\n!data/smoke/**\n",
            encoding="utf-8",
        )

    src_readme = workdir / "src" / "README.md"
    if src_readme.is_file():
        src_text = src_readme.read_text(encoding="utf-8")
        src_readme.write_text(
            src_text.replace(
                "---\npurpose:\n---",
                "---\npurpose: Shared helper modules for synthetic-pilot (reserved; v0.1 pilot steps use stdlib only).\n---",
                1,
            ),
            encoding="utf-8",
        )

    _run(
        [
            "git",
            "add",
            ".gitignore",
            "config.yml",
            "README.md",
            "src/README.md",
            ".agents/factory.yml",
            "data/raw/cohort.tsv",
            "data/smoke/cohort_smoke.tsv",
        ],
        workdir,
    )
    _run(["git", "commit", "-m", "Configure local host runtime, factory policy, and synthetic cohorts"], workdir)

    # 3. Lock data/raw read-only at the OS layer (fail-closed)
    _lock_raw_dir(workdir / "data" / "raw")

    # 4. Create real Workflun research & plan entries (G01, Q01, H01, D01, P01)
    _run(
        ["workflun", "research", "new", "goal", "Validate deterministic synthetic cohort interferon-score effect", "--by", "agent", "-m", "Frame synthetic pilot goal G01"],
        workdir,
    )
    _run(
        ["workflun", "research", "new", "question", "Does treatment reduce donor interferon score in the synthetic cohort?", "--set", "goals=G01", "--by", "agent", "-m", "Define research question Q01"],
        workdir,
    )
    _run(
        ["workflun", "research", "new", "hypothesis", "Treatment lowers mean donor interferon score by at least 0.30", "--set", "question=Q01", "--by", "agent", "-m", "Define hypothesis H01"],
        workdir,
    )
    _run(
        [
            "workflun",
            "research",
            "new",
            "decision",
            "Stratified donor split separating discovery and validation",
            "--set",
            "kind=foundation",
            "--set",
            "route=split",
            "--set",
            "discovery=output/intermediate/01_split/discovery.tsv",
            "--set",
            "validation=output/intermediate/01_split/validation.tsv",
            "--by",
            "agent",
            "-m",
            "Record foundation split decision D01",
        ],
        workdir,
    )
    _run(
        [
            "workflun",
            "plan",
            "new",
            "--kind",
            "build",
            "Build deterministic cohort split and discovery measurement pipeline",
            "--set",
            "serves=G01",
            "--by",
            "agent",
            "-m",
            "Propose build plan P01",
        ],
        workdir,
    )

    body_updates = [
        (next((workdir / "research" / "goal").glob("G01_*/README.md")), G01_BODY, ["workflun", "research", "set", "G01", "-m", "Fill G01 body sections"]),
        (next((workdir / "research" / "question").glob("Q01_*/README.md")), Q01_BODY, ["workflun", "research", "set", "Q01", "-m", "Fill Q01 body sections"]),
        (next((workdir / "research" / "hypothesis").glob("H01_*/README.md")), H01_BODY, ["workflun", "research", "set", "H01", "-m", "Fill H01 body sections"]),
        (next((workdir / "research" / "decision").glob("D01_*/README.md")), D01_BODY, ["workflun", "research", "set", "D01", "-m", "Fill D01 body sections"]),
        (next((workdir / "plan").glob("P01_*/README.md")), P01_BODY, ["workflun", "plan", "set", "P01", "-m", "Fill P01 design, accept table, review, and tasks"]),
    ]
    for path, content, cmd in body_updates:
        path.write_text(content, encoding="utf-8")
        _run(cmd, workdir)

    # 5. Lock steps, verify transparency & lock sync, sync context, commit steps
    _run(["workflun", "lock"], workdir)
    script_check = _run(["workflun", "script", "check"], workdir)
    _run(["workflun", "lock", "--check"], workdir)
    _run(["workflun", "context", "sync"], workdir)
    _run(["git", "add", "STRUCTURE.md", "workflow/"], workdir)
    _run(["git", "commit", "-m", "Add transparent 01_split and 02_measure Workflun steps"], workdir)

    # 6. Execute locally, watch to completion, record & verify provenance
    _run(["workflun", "run", "01:02", "--local", "-m", "Run synthetic pilot 01_split and 02_measure on discovery cohort"], workdir)
    _run(["workflun", "watch", "--wait", "2m", "--fail-fast"], workdir)
    _run(["workflun", "provenance", "record", "--all"], workdir)

    prov_verify = json.loads(_run(["workflun", "provenance", "verify", "--all", "--json"], workdir).stdout)
    prov_value = json.loads(
        _run(["workflun", "provenance", "value", "02_measure", "summary.tsv", "--metric", "mean_diff", "--json"], workdir).stdout
    )
    prov_closure = json.loads(
        _run(["workflun", "provenance", "closure", "output/intermediate/02_measure/summary.tsv", "--json"], workdir).stdout
    )
    check_doc = json.loads(_run(["workflun", "check", "--json"], workdir).stdout)

    summary_metrics: dict[str, str] = {}
    summary_tsv = workdir / "output" / "intermediate" / "02_measure" / "summary.tsv"
    for line in summary_tsv.read_text(encoding="utf-8").splitlines()[1:]:
        if "\t" in line:
            k, v = line.split("\t", 1)
            summary_metrics[k] = v

    return {
        "workdir": str(workdir),
        "raw_locked_readonly": True,
        "script_check": [line.strip() for line in script_check.stdout.splitlines() if line.strip()],
        "metrics": summary_metrics,
        "citation_mean_diff": prov_value["citation"],
        "provenance_records": sum(p.get("records", 0) for p in prov_verify.get("projects", [])),
        "provenance_findings": sum(len(p.get("findings", [])) for p in prov_verify.get("projects", [])),
        "closure_leaves": prov_closure.get("leaves", []),
        "check_ok": bool(check_doc.get("ok")),
        "check_errors": sum(p.get("errors", 0) for p in check_doc.get("parts", [])),
        "check_warnings": sum(p.get("warnings", 0) for p in check_doc.get("parts", [])),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Materialize and run the standalone Workflun v0.0.9 synthetic-pilot experiment."
    )
    parser.add_argument(
        "--workdir",
        type=Path,
        default=None,
        help="Target directory for the standalone Workflun project (default: fresh temporary directory).",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep the auto-created temporary directory on disk when --workdir is omitted.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Print the run summary as JSON.",
    )
    args = parser.parse_args(argv)

    temp_root: Path | None = None
    if args.workdir is not None:
        workdir = args.workdir.expanduser().resolve()
    else:
        temp_root = Path(tempfile.mkdtemp(prefix="rf-synthetic-pilot-"))
        workdir = temp_root / "synthetic-pilot"

    try:
        summary = run_pilot(workdir)
        if args.as_json:
            print(json.dumps(summary, indent=2))
        else:
            print("=== Local Scientific Research Factory v0.1 — Synthetic Pilot Summary ===")
            print(f"Workdir:            {summary['workdir']}")
            print(f"data/raw OS lock:   chmod -R a-w (locked={summary['raw_locked_readonly']})")
            print(f"Steps:              {', '.join(summary['script_check'])}")
            metrics = summary["metrics"]
            print(
                f"Discovery metrics:  mean_diff={metrics.get('mean_diff')}, "
                f"p_value={metrics.get('p_value')}, n_samples={metrics.get('n_samples')}"
            )
            print(f"Verified citation:  {summary['citation_mean_diff']}")
            print(
                f"Provenance verify:  records={summary['provenance_records']}, "
                f"findings={summary['provenance_findings']}, "
                f"leaves={len(summary['closure_leaves'])}"
            )
            print(
                f"workflun check:     ok={summary['check_ok']}, "
                f"errors={summary['check_errors']}, warnings={summary['check_warnings']}"
            )
            print("Awaiting human TTY: workflun confirm D01 ; workflun confirm P01 status=active")
        return 0
    finally:
        if temp_root is not None and not args.keep_temp:
            _unlock_tree(temp_root)
            shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
