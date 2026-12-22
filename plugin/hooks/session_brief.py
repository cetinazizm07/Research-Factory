#!/usr/bin/env python3
"""SessionStart hook for Scientific Research Factory.

If the active cwd or workspace is inside a Workflun project (`config.yml` +
`workflow/` or `.workflun/`), runs `workflun brief --depth glance` with a short
timeout and injects the brief as a SessionStart systemMessage. Outside Workflun
projects (or if workflun is unavailable), exits cleanly with `{}`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, Optional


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
            has_config = (cur / "config.yml").is_file()
            has_wf = (cur / ".workflun").is_dir() or (cur / "workflow").is_dir()
            if has_config and has_wf:
                return cur
    return None


def main() -> None:
    raw_stdin = sys.stdin.read()
    payload = {}
    if raw_stdin.strip():
        try:
            parsed = json.loads(raw_stdin)
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = {}

    candidates = []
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
        sys.stdout.write("{}\n")
        sys.exit(0)

    wf_bin = find_workflun_bin()
    if wf_bin is None:
        sys.stdout.write("{}\n")
        sys.exit(0)

    brief_text = ""
    try:
        res = subprocess.run(
            [wf_bin, "-r", str(project_root), "brief", "--depth", "glance"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            brief_text = res.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        sys.stdout.write("{}\n")
        sys.exit(0)

    if not brief_text:
        sys.stdout.write("{}\n")
        sys.exit(0)

    # Cap injected text to stay lightweight
    if len(brief_text) > 3500:
        brief_text = brief_text[:3500] + "\n... [truncated]"

    factory_note = ""
    if (project_root / ".agents" / "factory.yml").is_file():
        factory_note = "Factory policy: .agents/factory.yml active (data/raw & data/input read-only).\n"

    message = (
        f"[Scientific Research Factory — Workflun Session Brief]\n"
        f"Project: {project_root}\n"
        f"{factory_note}\n"
        f"{brief_text}"
    )

    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": message,
                }
            }
        ]
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
