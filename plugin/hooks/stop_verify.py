#!/usr/bin/env python3
"""Stop hook for Scientific Research Factory.

Checks whether a Workflun project has actionable unrecorded finished launches or
fast integrity check errors before letting the agent stop.

CRITICAL anti-loop guarantees:
- Only triggers when terminationReason == "NO_TOOL_CALL".
- Never triggers when continuationActive is True.
- Always exits 0 with valid camelCase Stop contract JSON.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional

IN_FLIGHT_STATES = {"waiting", "running", "queued", "pending", "not-started"}
IN_FLIGHT_JOB_STATUSES = {"queued", "running", "not-started", "pending"}


def is_finished_unrecorded(item: object) -> bool:
    """Return True only for finished (non-in-flight) unrecorded launch entries."""
    if not isinstance(item, dict):
        return False
    state = str(item.get("state") or "").strip().lower()
    job_status = str(item.get("job_status") or "").strip().lower()
    if state in IN_FLIGHT_STATES:
        return False
    if job_status in IN_FLIGHT_JOB_STATUSES:
        return False
    return True


def allow_stop() -> None:
    sys.stdout.write(json.dumps({"decision": "allow"}) + "\n")
    sys.exit(0)


def continue_stop(reason: str) -> None:
    sys.stdout.write(
        json.dumps({"decision": "continue", "reason": reason}, ensure_ascii=False) + "\n"
    )
    sys.exit(0)


def find_workflun_bin() -> Optional[str]:
    found = shutil.which("workflun")
    if found:
        return found
    home_local = Path.home() / ".local" / "bin" / "workflun"
    if home_local.is_file() and os.access(home_local, os.X_OK):
        return str(home_local)
    return None


def find_workflun_project(candidates: Iterable[str]) -> Optional[Path]:
    for raw in candidates:
        if not raw:
            continue
        p = Path(os.path.expanduser(raw))
        try:
            start = p if p.is_dir() else p.parent
        except OSError:
            continue
        for cur in [start, *start.parents]:
            if (cur / ".workflun").is_dir() and (cur / "config.yml").is_file():
                return cur
    return None


def run_json_cmd(cmd: List[str], cwd: Path, timeout: int) -> Optional[dict]:
    try:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = (res.stdout or "").strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def main() -> None:
    raw_stdin = sys.stdin.read()
    if not raw_stdin.strip():
        allow_stop()

    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        allow_stop()

    if not isinstance(payload, dict):
        allow_stop()

    # Anti-loop and non-normal termination guards
    if payload.get("continuationActive") is True:
        allow_stop()

    termination_reason = str(payload.get("terminationReason") or "").strip()
    if termination_reason != "NO_TOOL_CALL":
        allow_stop()

    candidates: List[str] = []
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(cwd.strip())
    ws = payload.get("workspacePaths") or []
    if isinstance(ws, list):
        for item in ws:
            if isinstance(item, str) and item.strip():
                candidates.append(item.strip())
    candidates.append(os.getcwd())

    project_root = find_workflun_project(candidates)
    if project_root is None:
        allow_stop()

    wf_bin = find_workflun_bin()
    if wf_bin is None:
        allow_stop()

    issues: List[str] = []

    # 1. Check for unrecorded finished launches
    status_doc = run_json_cmd(
        [wf_bin, "-r", str(project_root), "status", "--json"],
        cwd=project_root,
        timeout=8,
    )
    if status_doc and not status_doc.get("error"):
        raw_unrecorded = status_doc.get("unrecorded_launches") or []
        finished_unrecorded = (
            [item for item in raw_unrecorded if is_finished_unrecorded(item)]
            if isinstance(raw_unrecorded, list)
            else []
        )
        unrecorded_steps: List[str] = []
        for item in status_doc.get("attention") or []:
            if isinstance(item, dict) and item.get("state") == "unrecorded":
                tid = str(item.get("target_id") or "").strip()
                if tid and tid not in unrecorded_steps:
                    unrecorded_steps.append(tid)
        for item in finished_unrecorded:
            tid = str(item.get("target_id") or "").strip()
            if tid and tid not in unrecorded_steps:
                unrecorded_steps.append(tid)
        if finished_unrecorded or unrecorded_steps:
            detail = (
                f" ({', '.join(unrecorded_steps)})"
                if unrecorded_steps
                else f" ({len(finished_unrecorded)} launch(es))"
            )
            issues.append(
                f"Unrecorded finished Workflun launches{detail}: run `workflun provenance record --all`."
            )

    # 2. Check fast integrity checks (errors only; warnings pass)
    check_doc = run_json_cmd(
        [wf_bin, "-r", str(project_root), "check", "--fast", "--json"],
        cwd=project_root,
        timeout=10,
    )
    if check_doc and not check_doc.get("error") and check_doc.get("ok") is False:
        failing_parts: List[str] = []
        for part in check_doc.get("parts") or []:
            if not isinstance(part, dict):
                continue
            if part.get("skipped"):
                continue
            if part.get("ok") is False:
                name = str(part.get("name") or "unknown")
                errs = part.get("errors")
                if isinstance(errs, int) and errs > 0:
                    failing_parts.append(f"{name} ({errs} error(s))")
                elif errs is None:
                    failing_parts.append(name)
        if failing_parts:
            issues.append(
                "Workflun integrity check (`workflun check --fast`) failed in: "
                + ", ".join(failing_parts)
                + ". Inspect with `workflun check --fast --json` and resolve before concluding."
            )

    if issues:
        continue_stop("Scientific Research Factory stop-check failed: " + " | ".join(issues))

    allow_stop()


if __name__ == "__main__":
    main()
