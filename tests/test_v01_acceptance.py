"""Acceptance test suite for Local Scientific Research Factory v0.1 MVP (SPEC-SRF-001).

Runnable on any fresh clone with zero external dependencies beyond Python stdlib
plus installed `workflun` and `agy`:
    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO_ROOT / "plugin"
HOOKS_DIR = PLUGIN_DIR / "hooks"
PILOT_SRC_DIR = REPO_ROOT / "examples" / "synthetic-pilot"
PILOT_RUNNER = PILOT_SRC_DIR / "run_pilot.py"


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | str | None = None,
    input_text: str | None = None,
    env: dict[str, str] | None = None,
    detach_tty: bool = False,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess safely with list arguments (space-safe paths)."""
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        input=input_text,
        stdin=subprocess.DEVNULL if (input_text is None and detach_tty) else None,
        capture_output=True,
        text=True,
        env=run_env,
        start_new_session=detach_tty,
        timeout=timeout,
        check=False,
    )


def _unlock_tree(root: Path) -> None:
    """Restore owner write permissions so TemporaryDirectory cleanup succeeds."""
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


def _init_temp_workflun_project(project_dir: Path) -> None:
    """Initialize a standalone Workflun v0.0.9 project with local host runtime."""
    project_dir.mkdir(parents=True, exist_ok=True)
    res = run_cmd(["git", "init", "-b", "main"], cwd=project_dir)
    if res.returncode != 0:
        raise RuntimeError(f"git init failed: {res.stderr}")
    run_cmd(["git", "config", "user.name", "Acceptance Tester"], cwd=project_dir)
    run_cmd(["git", "config", "user.email", "tester@example.org"], cwd=project_dir)

    res = run_cmd(["workflun", "init"], cwd=project_dir)
    if res.returncode != 0:
        raise RuntimeError(f"workflun init failed: {res.stdout}\n{res.stderr}")

    (project_dir / "config.yml").write_text(
        "workflow:\n"
        "  log-level: info\n"
        "  engine: local\n"
        "  runtime:\n"
        "    type: host\n",
        encoding="utf-8",
    )
    res = run_cmd(["git", "add", "config.yml"], cwd=project_dir)
    if res.returncode != 0:
        raise RuntimeError(f"git add config.yml failed: {res.stderr}")
    res = run_cmd(["git", "commit", "-m", "Set local host runtime"], cwd=project_dir)
    if res.returncode != 0:
        raise RuntimeError(f"git commit failed: {res.stderr}")


def _materialize_pilot(workdir: Path) -> subprocess.CompletedProcess[str]:
    """Run examples/synthetic-pilot/run_pilot.py into `workdir`."""
    return run_cmd([sys.executable, str(PILOT_RUNNER), "--workdir", str(workdir)], timeout=120)


def _make_pretool_payload(
    *,
    tool_name: str,
    args: dict[str, object],
    cwd: Path,
) -> dict[str, object]:
    """Build a valid Antigravity camelCase protojson PreToolUse payload."""
    return {
        "conversationId": "test-conv-v01-ac2",
        "workspacePaths": [str(cwd)],
        "transcriptPath": str(cwd / ".gemini" / "antigravity-cli" / "transcript.jsonl"),
        "artifactDirectoryPath": str(cwd / ".gemini" / "antigravity-cli" / "artifacts"),
        "modelName": "auto",
        "lastUserInput": "Run acceptance test",
        "hookEventName": "PreToolUse",
        "cwd": str(cwd),
        "stepIdx": 1,
        "toolCall": {
            "id": "toolu_test_01",
            "name": tool_name,
            "args": args,
        },
    }


def _invoke_hook(
    hook_script: Path,
    payload: dict[str, object],
    *,
    extra_env: dict[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
    """Invoke a plugin hook script the same way Antigravity does (cwd=plugin root)."""
    env = {"PLUGIN_ROOT": str(PLUGIN_DIR)}
    if extra_env:
        env.update(extra_env)
    proc = run_cmd(
        [sys.executable, str(hook_script)],
        cwd=PLUGIN_DIR,
        input_text=json.dumps(payload),
        env=env,
        timeout=20,
    )
    stdout = proc.stdout.strip()
    parsed: dict[str, object] = json.loads(stdout) if stdout else {}
    return proc, parsed


class TestAC1PluginValidation(unittest.TestCase):
    """AC1: Native Antigravity plugin passes strict validation with zero errors/warnings."""

    def test_ac1_agy_plugin_validate_strict(self) -> None:
        self.assertTrue(PLUGIN_DIR.is_dir(), f"Missing plugin directory: {PLUGIN_DIR}")
        self.assertFalse(
            (PLUGIN_DIR / "mcp_config.json").exists(),
            "Unused mcp_config.json must not exist in plugin/",
        )

        # Verify JSON manifests parse cleanly
        for rel in ("plugin.json", "hooks.json"):
            path = PLUGIN_DIR / rel
            self.assertTrue(path.is_file(), f"Missing {path}")
            json.loads(path.read_text(encoding="utf-8"))

        # Verify rules/AGENTS.md obeys Antigravity's <24 KB rule limit
        rules_file = PLUGIN_DIR / "rules" / "AGENTS.md"
        self.assertTrue(rules_file.is_file(), f"Missing {rules_file}")
        self.assertLess(
            rules_file.stat().st_size,
            24 * 1024,
            "plugin/rules/AGENTS.md exceeds 24 KB limit",
        )

        # Verify all Python hook scripts compile cleanly (in-memory; never dirty plugin/)
        for hook_py in sorted(HOOKS_DIR.glob("*.py")):
            compile(hook_py.read_text(encoding="utf-8"), str(hook_py), "exec")

        # Run strict Antigravity plugin validator
        res = run_cmd(["agy", "plugin", "validate", "--strict", str(PLUGIN_DIR)])
        combined = f"{res.stdout}\n{res.stderr}".strip()
        self.assertEqual(
            res.returncode,
            0,
            f"agy plugin validate --strict failed (rc={res.returncode}):\n{combined}",
        )
        lower = combined.lower()
        self.assertNotIn("warning:", lower, f"Strict validation emitted warning:\n{combined}")
        self.assertNotIn("error:", lower, f"Strict validation emitted error:\n{combined}")


class TestAC2HookGuards(unittest.TestCase):
    """AC2: PreToolUse, Stop, and SessionStart hooks enforce invariants cleanly."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._pilot_tmpdir = tempfile.TemporaryDirectory(prefix="rf ac2 pilot ")
        cls.pilot_workdir = Path(cls._pilot_tmpdir.name) / "Pilot Space Run"
        res = _materialize_pilot(cls.pilot_workdir)
        if res.returncode != 0:
            _unlock_tree(Path(cls._pilot_tmpdir.name))
            cls._pilot_tmpdir.cleanup()
            raise RuntimeError(f"Failed to materialize pilot for AC2:\n{res.stdout}\n{res.stderr}")

    @classmethod
    def tearDownClass(cls) -> None:
        _unlock_tree(Path(cls._pilot_tmpdir.name))
        cls._pilot_tmpdir.cleanup()

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="rf ac2 space ")
        self.workspace = Path(self._tmpdir.name) / "Research Project Space"
        (self.workspace / "data" / "raw").mkdir(parents=True)
        (self.workspace / "data" / "input").mkdir(parents=True)
        (self.workspace / "workflow" / "01_qc").mkdir(parents=True)
        (self.workspace / "src").mkdir(parents=True)
        (self.workspace / ".agents").mkdir(parents=True)
        (self.workspace / "data" / "raw" / "sample.tsv").write_text("a\tb\n1\t2\n", encoding="utf-8")
        (self.workspace / "data" / "input" / "cohort.tsv").write_text("a\tb\n1\t2\n", encoding="utf-8")
        (self.workspace / ".agents" / "factory.yml").write_text(
            'factory_version: 1\nraw_data_dirs:\n  - "data/raw"\n  - "data/input"\n',
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        _unlock_tree(Path(self._tmpdir.name))
        self._tmpdir.cleanup()

    def test_ac2_guard_denies_write_and_edit_to_raw_and_input(self) -> None:
        guard = HOOKS_DIR / "guard_raw_data.py"
        symlink_to_raw = self.workspace / "link_to_raw.tsv"
        symlink_to_raw.symlink_to(self.workspace / "data" / "raw" / "sample.tsv")
        cases = [
            ("write_file", {"Path": str(self.workspace / "data" / "raw" / "sample.tsv"), "Content": "x"}),
            ("write_file", {"Path": "data/raw/new_file.tsv", "Content": "x"}),
            ("write_file", {"Path": str(self.workspace / "data" / "input" / "cohort.tsv"), "Content": "x"}),
            ("write_file", {"Path": "workflow/../data/raw/sample.tsv", "Content": "x"}),
            ("write_file", {"Path": str(symlink_to_raw), "Content": "x"}),
            ("edit_file", {"Path": str(self.workspace / "data" / "raw" / "sample.tsv"), "Target": "1", "Replacement": "9"}),
            ("edit_file", {"Path": "data/input/cohort.tsv", "Target": "1", "Replacement": "9"}),
        ]
        for tool_name, args in cases:
            with self.subTest(tool=tool_name, path=args["Path"]):
                proc, out = _invoke_hook(
                    guard,
                    _make_pretool_payload(tool_name=tool_name, args=args, cwd=self.workspace),
                )
                self.assertEqual(proc.returncode, 0, f"Hook crashed: {proc.stderr}")
                self.assertEqual(out.get("decision"), "deny", f"Expected deny, got: {out}")
                self.assertTrue(out.get("reason"), f"Missing deny reason: {out}")

    def test_ac2_guard_denies_mutating_shell_commands_and_raw_colab_new(self) -> None:
        guard = HOOKS_DIR / "guard_raw_data.py"
        abs_raw_with_spaces = str(self.workspace / "data" / "raw" / "sample.tsv")
        abs_input_with_spaces = str(self.workspace / "data" / "input" / "cohort.tsv")
        denied_commands = [
            "rm data/raw/sample.tsv",
            f'rm -f "{abs_raw_with_spaces}"',
            "sed -i '' 's/1/9/g' data/raw/sample.tsv",
            "echo tampered > data/raw/sample.tsv",
            f'echo tampered >> "{abs_input_with_spaces}"',
            "mv data/raw/sample.tsv data/raw/other.tsv",
            "echo tampered | tee data/raw/sample.tsv",
            "chmod +w data/raw/sample.tsv",
            "chmod -R u+w data/input",
            "cp /tmp/other.tsv data/raw/copied.tsv",
            "touch data/raw/injected.tsv",
            "truncate -s 0 data/input/cohort.tsv",
            "colab new --gpu A100",
            "colab --auth=oauth2 new --gpu L4",
        ]
        for cmd in denied_commands:
            with self.subTest(cmd=cmd):
                proc, out = _invoke_hook(
                    guard,
                    _make_pretool_payload(
                        tool_name="run_command",
                        args={"CommandLine": cmd},
                        cwd=self.workspace,
                    ),
                )
                self.assertEqual(proc.returncode, 0, f"Hook crashed for {cmd!r}: {proc.stderr}")
                self.assertEqual(out.get("decision"), "deny", f"Expected deny for {cmd!r}, got: {out}")
                self.assertTrue(out.get("reason"), f"Missing reason for {cmd!r}: {out}")

    def test_ac2_guard_allows_normal_workflow_edits_and_readonly_commands(self) -> None:
        guard = HOOKS_DIR / "guard_raw_data.py"
        allowed_cases = [
            ("write_file", {"Path": str(self.workspace / "workflow" / "01_qc" / "qc.py"), "Content": "print(1)\n"}),
            ("edit_file", {"Path": "src/helpers.py", "Target": "a", "Replacement": "b"}),
            ("run_command", {"CommandLine": "cat data/raw/sample.tsv"}),
            ("run_command", {"CommandLine": f'head -n 5 "{self.workspace / "data" / "raw" / "sample.tsv"}"'}),
            ("run_command", {"CommandLine": "wc -l data/input/cohort.tsv"}),
            ("run_command", {"CommandLine": "colab-grab --gpu L4 -s l4_base --dry-run"}),
        ]
        for tool_name, args in allowed_cases:
            with self.subTest(tool=tool_name, args=args):
                proc, out = _invoke_hook(
                    guard,
                    _make_pretool_payload(tool_name=tool_name, args=args, cwd=self.workspace),
                    extra_env={"RF_AGENT_ROLE": ""},
                )
                self.assertEqual(proc.returncode, 0, f"Hook crashed: {proc.stderr}")
                self.assertEqual(out.get("decision"), "allow", f"Expected allow, got: {out}")

    def test_ac2_guard_blocks_writes_for_research_skeptic_role(self) -> None:
        guard = HOOKS_DIR / "guard_raw_data.py"
        for tool_name, args in (
            ("write_file", {"Path": str(self.workspace / "workflow" / "01_qc" / "qc.py"), "Content": "x"}),
            ("edit_file", {"Path": str(self.workspace / "src" / "lib.py"), "Target": "a", "Replacement": "b"}),
            ("run_command", {"CommandLine": "echo tampered > workflow/01_qc/out.txt"}),
        ):
            with self.subTest(deny_tool=tool_name, args=args):
                proc, out = _invoke_hook(
                    guard,
                    _make_pretool_payload(tool_name=tool_name, args=args, cwd=self.workspace),
                    extra_env={"RF_AGENT_ROLE": "research-skeptic"},
                )
                self.assertEqual(proc.returncode, 0, f"Hook crashed: {proc.stderr}")
                self.assertEqual(out.get("decision"), "deny", f"Expected skeptic write deny, got: {out}")

        proc_ro, out_ro = _invoke_hook(
            guard,
            _make_pretool_payload(
                tool_name="run_command",
                args={"CommandLine": "cat data/raw/sample.tsv"},
                cwd=self.workspace,
            ),
            extra_env={"RF_AGENT_ROLE": "research-skeptic"},
        )
        self.assertEqual(proc_ro.returncode, 0, f"Hook crashed: {proc_ro.stderr}")
        self.assertEqual(out_ro.get("decision"), "allow", f"Expected skeptic read-only allow, got: {out_ro}")

    def test_ac2_stop_verify_never_loops_when_continuation_active(self) -> None:
        stop_hook = HOOKS_DIR / "stop_verify.py"
        base_payload = {
            "conversationId": "test-conv-stop",
            "workspacePaths": [str(self.pilot_workdir)],
            "transcriptPath": str(self.pilot_workdir / "transcript.jsonl"),
            "artifactDirectoryPath": str(self.pilot_workdir / "artifacts"),
            "modelName": "auto",
            "lastUserInput": "Check status",
            "hookEventName": "Stop",
            "cwd": str(self.pilot_workdir),
            "executionNum": 1,
            "terminationReason": "NO_TOOL_CALL",
            "error": "",
            "fullyIdle": True,
            "continuationActive": True,
        }
        proc, out = _invoke_hook(stop_hook, base_payload)
        self.assertEqual(proc.returncode, 0, f"stop_verify crashed: {proc.stderr}")
        self.assertNotEqual(
            out.get("decision"),
            "continue",
            f"stop_verify must never return continue when continuationActive is True: {out}",
        )

        # Clean pilot workdir with continuationActive=False should also stop cleanly
        clean_payload = dict(base_payload, executionNum=0, continuationActive=False)
        proc2, out2 = _invoke_hook(stop_hook, clean_payload)
        self.assertEqual(proc2.returncode, 0, f"stop_verify crashed on clean pilot: {proc2.stderr}")
        self.assertNotEqual(
            out2.get("decision"),
            "continue",
            f"Clean synthetic-pilot should not trigger forced continuation: {out2}",
        )

        # Inside a broken Workflun project (failing workflun check --fast):
        # - continuationActive=False SHOULD request continuation with an actionable reason;
        # - continuationActive=True MUST suppress continuation to prevent infinite loops.
        with tempfile.TemporaryDirectory(prefix="rf ac2 stop ") as tmp:
            broken = Path(tmp) / "Broken Stop Project"
            _init_temp_workflun_project(broken)
            run_cmd(["workflun", "research", "new", "goal", "Stop test", "--by", "agent", "-m", "G01"], cwd=broken)
            g01 = next((broken / "research" / "goal").glob("G01_*/README.md"))
            g01.write_text(g01.read_text(encoding="utf-8") + "\nBad ref [Q99](wf:Q99)\n", encoding="utf-8")

            broken_first = dict(
                base_payload,
                workspacePaths=[str(broken)],
                cwd=str(broken),
                executionNum=0,
                continuationActive=False,
            )
            proc_first, out_first = _invoke_hook(stop_hook, broken_first)
            self.assertEqual(proc_first.returncode, 0, f"stop_verify crashed on broken project: {proc_first.stderr}")
            self.assertEqual(
                out_first.get("decision"),
                "continue",
                f"Expected stop_verify to flag broken check when continuationActive=False: {out_first}",
            )
            self.assertTrue(out_first.get("reason"))

            broken_loop_guard = dict(broken_first, executionNum=1, continuationActive=True)
            proc3, out3 = _invoke_hook(stop_hook, broken_loop_guard)
            self.assertEqual(proc3.returncode, 0, f"stop_verify crashed on broken project: {proc3.stderr}")
            self.assertNotEqual(
                out3.get("decision"),
                "continue",
                f"stop_verify looped despite continuationActive=True: {out3}",
            )

    def test_ac2_session_brief_runs_cleanly(self) -> None:
        session_hook = HOOKS_DIR / "session_brief.py"
        # Inside materialized Workflun synthetic-pilot
        payload_wf = {
            "conversationId": "test-conv-session-wf",
            "workspacePaths": [str(self.pilot_workdir)],
            "transcriptPath": str(self.pilot_workdir / "transcript.jsonl"),
            "artifactDirectoryPath": str(self.pilot_workdir / "artifacts"),
            "modelName": "auto",
            "lastUserInput": "Start session",
            "hookEventName": "SessionStart",
            "cwd": str(self.pilot_workdir),
        }
        proc, out = _invoke_hook(session_hook, payload_wf)
        self.assertEqual(proc.returncode, 0, f"session_brief failed on pilot: {proc.stderr}")
        self.assertIsInstance(out, dict)
        self.assertTrue(out.get("injectSteps"), f"Expected SessionStart injectSteps for pilot: {out}")
        first = out["injectSteps"][0]
        self.assertIn("systemMessage", first)
        self.assertIn("systemMessage", first["systemMessage"])
        self.assertIn("G01", first["systemMessage"]["systemMessage"])

        # Outside any Workflun project
        payload_non_wf = dict(
            payload_wf,
            workspacePaths=[str(self.workspace)],
            cwd=str(self.workspace),
        )
        proc2, out2 = _invoke_hook(session_hook, payload_non_wf)
        self.assertEqual(proc2.returncode, 0, f"session_brief failed outside workflun: {proc2.stderr}")
        self.assertEqual(out2, {})


class TestAC3OSFailClosed(unittest.TestCase):
    """AC3: OS-level chmod -R a-w blocks writes even without hooks."""

    def test_ac3_isolated_tempdir_chmod_aw_blocks_writes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="rf ac3 space ") as tmp:
            root = Path(tmp) / "OS Lock Space Dir"
            raw_dir = root / "data" / "raw"
            raw_dir.mkdir(parents=True)
            sample = raw_dir / "sample.tsv"
            sample.write_text("donor_id\tscore\nD001\t1.0\n", encoding="utf-8")

            try:
                res = run_cmd(["chmod", "-R", "a-w", str(raw_dir)])
                self.assertEqual(res.returncode, 0, res.stderr)

                with self.assertRaises(PermissionError):
                    with open(sample, "a", encoding="utf-8") as fh:
                        fh.write("D002\t9.9\n")

                with self.assertRaises(PermissionError):
                    with open(raw_dir / "injected.tsv", "w", encoding="utf-8") as fh:
                        fh.write("bad\n")

                touch_res = run_cmd(["touch", str(raw_dir / "x")])
                self.assertNotEqual(touch_res.returncode, 0, "touch inside a-w data/raw should fail")
            finally:
                _unlock_tree(root)

    def test_ac3_run_pilot_locks_output_raw_dir_readonly(self) -> None:
        with tempfile.TemporaryDirectory(prefix="rf ac3 pilot ") as tmp:
            workdir = Path(tmp) / "Pilot Lock Space"
            try:
                res = _materialize_pilot(workdir)
                self.assertEqual(res.returncode, 0, f"run_pilot.py failed:\n{res.stdout}\n{res.stderr}")

                raw_dir = workdir / "data" / "raw"
                cohort = raw_dir / "cohort.tsv"
                self.assertTrue(raw_dir.is_dir(), f"Missing {raw_dir}")
                self.assertTrue(cohort.is_file(), f"Missing {cohort}")

                write_mask = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
                self.assertEqual(raw_dir.stat().st_mode & write_mask, 0, "data/raw directory is still writable")
                self.assertEqual(cohort.stat().st_mode & write_mask, 0, "data/raw/cohort.tsv is still writable")

                with self.assertRaises(PermissionError):
                    with open(cohort, "a", encoding="utf-8") as fh:
                        fh.write("tamper\n")

                with self.assertRaises(PermissionError):
                    with open(raw_dir / ".probe_write", "w", encoding="utf-8") as fh:
                        fh.write("tamper\n")
            finally:
                _unlock_tree(Path(tmp))


class TestAC4HoldoutGuardAndTTYGate(unittest.TestCase):
    """AC4: Workflun foundation split blocks validation reads and rejects non-TTY confirm."""

    def test_ac4_holdout_validation_rejected_and_nontty_confirm_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="rf ac4 holdout ") as tmp:
            proj = Path(tmp) / "Holdout Pilot"
            _init_temp_workflun_project(proj)

            # Seed raw data & research entries
            (proj / "data" / "input").mkdir(parents=True, exist_ok=True)
            (proj / "data" / "input" / "cohort.tsv").write_text(
                "donor_id\tarm\tscore\nD1\tctrl\t1.0\nD2\tctrl\t1.1\nD3\ttrt\t0.5\nD4\ttrt\t0.4\n",
                encoding="utf-8",
            )
            run_cmd(["git", "add", "data/input/cohort.tsv"], cwd=proj)
            run_cmd(["git", "commit", "-m", "Add cohort input"], cwd=proj)

            for args in (
                ["workflun", "research", "new", "goal", "Test holdout", "--by", "agent", "-m", "G01"],
                ["workflun", "research", "new", "question", "Does arm differ?", "--set", "goals=G01", "--by", "agent", "-m", "Q01"],
                [
                    "workflun", "research", "new", "decision", "Split donors",
                    "--set", "kind=foundation",
                    "--set", "route=split",
                    "--set", "discovery=output/intermediate/01_split/discovery.tsv",
                    "--set", "validation=output/intermediate/01_split/validation.tsv",
                    "--by", "agent",
                    "-m", "D01",
                ],
                [
                    "workflun", "plan", "new", "--kind", "explore", "Explore cohort",
                    "--set", "serves=Q01",
                    "--by", "agent",
                    "-m", "P01",
                ],
            ):
                res = run_cmd(args, cwd=proj)
                self.assertEqual(res.returncode, 0, f"{args} failed:\n{res.stdout}\n{res.stderr}")

            # Add step 01_split producing discovery.tsv and validation.tsv
            self.assertEqual(run_cmd(["workflun", "add", "step", "01", "split"], cwd=proj).returncode, 0)
            (proj / "workflow" / "01_split" / "config.yml").write_text(
                'step:\n  engine: local\nruntime:\n  type: host\nprovenance:\n  inputs:\n    cohort: "data/input/cohort.tsv"\n',
                encoding="utf-8",
            )
            (proj / "workflow" / "01_split" / "split.py").write_text(
                "import workflun as wf\n"
                "text = open(wf.input('cohort'), encoding='utf-8').read()\n"
                "open(wf.output('discovery.tsv'), 'w', encoding='utf-8').write(text)\n"
                "open(wf.output('validation.tsv'), 'w', encoding='utf-8').write(text)\n",
                encoding="utf-8",
            )

            # Add step 02_ok reading discovery.tsv (allowed) and 03_leak reading validation.tsv (forbidden)
            self.assertEqual(run_cmd(["workflun", "add", "step", "02", "ok"], cwd=proj).returncode, 0)
            (proj / "workflow" / "02_ok" / "config.yml").write_text(
                'step:\n  engine: local\nruntime:\n  type: host\nprovenance:\n  inputs:\n    disc: "output/intermediate/01_split/discovery.tsv"\n',
                encoding="utf-8",
            )
            (proj / "workflow" / "02_ok" / "README.md").write_text(
                "---\nclass: analysis\nwritten-by: agent\nserves: [P01]\npurpose: Allowed discovery read test.\nstatus: active\n---\n# 02_ok\n",
                encoding="utf-8",
            )
            (proj / "workflow" / "02_ok" / "ok.py").write_text(
                "import workflun as wf\n"
                "data = open(wf.input('disc'), encoding='utf-8').read()\n"
                "open(wf.output('ok.txt'), 'w', encoding='utf-8').write(str(len(data)))\n",
                encoding="utf-8",
            )

            self.assertEqual(run_cmd(["workflun", "add", "step", "03", "leak"], cwd=proj).returncode, 0)
            (proj / "workflow" / "03_leak" / "config.yml").write_text(
                'step:\n  engine: local\nruntime:\n  type: host\nprovenance:\n  inputs:\n    val: "output/intermediate/01_split/validation.tsv"\n',
                encoding="utf-8",
            )
            (proj / "workflow" / "03_leak" / "README.md").write_text(
                "---\nclass: analysis\nwritten-by: agent\nserves: [P01]\npurpose: Illegal validation read test.\nstatus: active\n---\n# 03_leak\n",
                encoding="utf-8",
            )
            (proj / "workflow" / "03_leak" / "leak.py").write_text(
                "import workflun as wf\n"
                "data = open(wf.input('val'), encoding='utf-8').read()\n"
                "open(wf.output('leak.txt'), 'w', encoding='utf-8').write(str(len(data)))\n",
                encoding="utf-8",
            )

            self.assertEqual(run_cmd(["workflun", "lock"], cwd=proj).returncode, 0)
            run_cmd(["git", "add", "workflow/"], cwd=proj)
            run_cmd(["git", "commit", "-m", "Add split, discovery ok, and validation leak steps"], cwd=proj)

            # Run 01_split and 02_ok cleanly so validation.tsv exists and discovery reads are proven allowed
            run01 = run_cmd(["workflun", "run", "01:02", "--local", "-m", "Produce split and verify discovery read"], cwd=proj)
            self.assertEqual(run01.returncode, 0, f"01:02 failed:\n{run01.stdout}\n{run01.stderr}")
            self.assertEqual(run_cmd(["workflun", "watch", "--wait", "2m", "--fail-fast"], cwd=proj).returncode, 0)
            self.assertEqual(run_cmd(["workflun", "provenance", "record", "--all"], cwd=proj).returncode, 0)

            # (a) Attempting to run explore step 03_leak reading validation.tsv MUST be rejected
            leak_run = run_cmd(
                ["workflun", "run", "03", "--local", "-m", "Attempt illegal validation read"],
                cwd=proj,
            )
            leak_output = f"{leak_run.stdout}\n{leak_run.stderr}"
            self.assertNotEqual(
                leak_run.returncode,
                0,
                f"Expected holdout rejection for 03_leak reading validation.tsv, got rc=0:\n{leak_output}",
            )
            self.assertRegex(
                leak_output.lower(),
                r"(held out|validation|d01|holdout)",
                f"Rejection message did not reference holdout/validation:\n{leak_output}",
            )

            # (b) Non-TTY workflun confirm MUST be rejected (detached from /dev/tty)
            confirm_d01 = run_cmd(
                ["workflun", "confirm", "D01", "-m", "Attempt forged confirm"],
                cwd=proj,
                detach_tty=True,
            )
            self.assertNotEqual(
                confirm_d01.returncode,
                0,
                f"Non-TTY `workflun confirm D01` must fail, got rc=0:\n{confirm_d01.stdout}\n{confirm_d01.stderr}",
            )

            confirm_p01 = run_cmd(
                ["workflun", "confirm", "P01", "status=active", "-m", "Attempt forged plan agree"],
                cwd=proj,
                detach_tty=True,
            )
            self.assertNotEqual(
                confirm_p01.returncode,
                0,
                f"Non-TTY `workflun confirm P01 status=active` must fail, got rc=0:\n{confirm_p01.stdout}\n{confirm_p01.stderr}",
            )

            # Verify D01 remains unconfirmed
            d01_files = list((proj / "research" / "decision").glob("D01_*/README.md"))
            self.assertEqual(len(d01_files), 1)
            self.assertNotIn("confirmed ", d01_files[0].read_text(encoding="utf-8"))


class TestAC5NumericFidelity(unittest.TestCase):
    """AC5: Exact wf:run citation passes research check; tampered number fails."""

    def test_ac5_exact_citation_passes_and_tampered_citation_fails(self) -> None:
        with tempfile.TemporaryDirectory(prefix="rf ac5 numeric ") as tmp:
            proj = Path(tmp) / "Numeric Fidelity Pilot"
            _init_temp_workflun_project(proj)

            # Add step 01_measure writing summary.tsv with metric/value rows
            self.assertEqual(run_cmd(["workflun", "add", "step", "01", "measure"], cwd=proj).returncode, 0)
            (proj / "workflow" / "01_measure" / "config.yml").write_text(
                "step:\n  engine: local\nruntime:\n  type: host\n",
                encoding="utf-8",
            )
            (proj / "workflow" / "01_measure" / "README.md").write_text(
                "---\nclass: analysis\nwritten-by: agent\nserves: []\npurpose: Produce summary metrics.\nstatus: active\n---\n# 01_measure\n",
                encoding="utf-8",
            )
            (proj / "workflow" / "01_measure" / "measure.py").write_text(
                "import workflun as wf\n"
                "with open(wf.output('summary.tsv'), 'w', encoding='utf-8') as out:\n"
                "    out.write('metric\\tvalue\\nmean_diff\\t-0.550000\\np_value\\t0.0012\\nn_samples\\t24\\n')\n",
                encoding="utf-8",
            )
            self.assertEqual(run_cmd(["workflun", "lock"], cwd=proj).returncode, 0)
            run_cmd(["git", "add", "workflow/"], cwd=proj)
            run_cmd(["git", "commit", "-m", "Add measure step"], cwd=proj)

            # Execute & record provenance
            run01 = run_cmd(["workflun", "run", "01", "--local", "-m", "Run measure"], cwd=proj)
            self.assertEqual(run01.returncode, 0, f"run 01 failed:\n{run01.stdout}\n{run01.stderr}")
            self.assertEqual(run_cmd(["workflun", "watch", "--wait", "2m", "--fail-fast"], cwd=proj).returncode, 0)
            self.assertEqual(run_cmd(["workflun", "provenance", "record", "--all"], cwd=proj).returncode, 0)

            # Extract cryptographic citation via workflun provenance value
            val_res = run_cmd(
                ["workflun", "provenance", "value", "01_measure", "summary.tsv", "--metric", "mean_diff", "--json"],
                cwd=proj,
            )
            self.assertEqual(val_res.returncode, 0, f"provenance value failed:\n{val_res.stdout}\n{val_res.stderr}")
            val_json = json.loads(val_res.stdout)
            self.assertEqual(val_json["value"], "-0.550000")
            citation = val_json["citation"]
            self.assertTrue(citation.startswith("[-0.550000](wf:run/"), f"Unexpected citation: {citation}")
            self.assertTrue(citation.endswith("/root-01_measure/summary.tsv#mean_diff)"), f"Unexpected citation: {citation}")

            # Create research entries + level-0 conclusion citing exact value
            for args in (
                ["workflun", "research", "new", "goal", "Numeric check goal", "--by", "agent", "-m", "G01"],
                ["workflun", "research", "new", "question", "What is mean_diff?", "--set", "goals=G01", "--by", "agent", "-m", "Q01"],
                ["workflun", "research", "new", "hypothesis", "Effect is negative", "--set", "question=Q01", "--by", "agent", "-m", "H01"],
                [
                    "workflun", "research", "new", "conclusion", "Observed mean_diff",
                    "--set", "level=0",
                    "--set", "hypothesis=H01",
                    "--set", "outcome=supported",
                    "--set", "answers=Q01",
                    "--by", "agent",
                    "-m", "C01",
                ],
            ):
                res = run_cmd(args, cwd=proj)
                self.assertEqual(res.returncode, 0, f"{args} failed:\n{res.stdout}\n{res.stderr}")

            c01_files = list((proj / "research" / "conclusion").glob("C01_*/README.md"))
            self.assertEqual(len(c01_files), 1)
            c01_path = c01_files[0]
            original_c01 = c01_path.read_text(encoding="utf-8")

            # Positive test: exact citation PASSES workflun research check
            c01_path.write_text(
                original_c01 + f"\nObserved mean difference is {citation}.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                run_cmd(["workflun", "research", "set", "C01", "-m", "Cite exact mean_diff"], cwd=proj).returncode,
                0,
            )
            pos_check = run_cmd(["workflun", "research", "check", "--json"], cwd=proj)
            self.assertEqual(
                pos_check.returncode,
                0,
                f"Positive citation check failed:\n{pos_check.stdout}\n{pos_check.stderr}",
            )
            pos_json = json.loads(pos_check.stdout)
            self.assertTrue(pos_json["ok"], f"Expected ok=True for exact citation: {pos_json}")

            # Negative test: tampered cited number FAILS workflun research check & workflun check
            tampered_citation = citation.replace("[-0.550000]", "[0.99]", 1)
            self.assertNotEqual(tampered_citation, citation)
            c01_path.write_text(
                original_c01 + f"\nTampered mean difference is {tampered_citation}.\n",
                encoding="utf-8",
            )
            neg_research = run_cmd(["workflun", "research", "check", "--json"], cwd=proj)
            self.assertNotEqual(
                neg_research.returncode,
                0,
                f"Tampered citation must fail `workflun research check`:\n{neg_research.stdout}\n{neg_research.stderr}",
            )
            neg_r_json = json.loads(neg_research.stdout)
            self.assertFalse(neg_r_json["ok"])
            self.assertGreater(neg_r_json["errors"], 0)
            self.assertTrue(
                any("0.99" in str(issue) or "citation" in str(issue).lower() for issue in neg_r_json.get("issues", [])),
                f"Expected citation mismatch error in issues: {neg_r_json}",
            )

            neg_check = run_cmd(["workflun", "check", "--fast", "--json"], cwd=proj)
            self.assertNotEqual(
                neg_check.returncode,
                0,
                f"Tampered citation must fail `workflun check --fast`:\n{neg_check.stdout}\n{neg_check.stderr}",
            )
            neg_c_json = json.loads(neg_check.stdout)
            self.assertFalse(neg_c_json["ok"])


class TestAC6SyntheticPilotIntegrity(unittest.TestCase):
    """AC6: Portable synthetic-pilot sources stay clean and run_pilot.py passes all checks."""

    def test_ac6_pilot_source_tree_is_clean_and_portable(self) -> None:
        required_sources = [
            PILOT_SRC_DIR / "README.md",
            PILOT_SRC_DIR / "run_pilot.py",
            PILOT_SRC_DIR / "config.yml",
            PILOT_SRC_DIR / ".agents" / "factory.yml",
            PILOT_SRC_DIR / "data" / "raw" / "cohort.tsv",
            PILOT_SRC_DIR / "data" / "smoke" / "cohort_smoke.tsv",
            PILOT_SRC_DIR / "workflow" / "01_split" / "config.yml",
            PILOT_SRC_DIR / "workflow" / "01_split" / "README.md",
            PILOT_SRC_DIR / "workflow" / "01_split" / "split_cohort.py",
            PILOT_SRC_DIR / "workflow" / "02_measure" / "config.yml",
            PILOT_SRC_DIR / "workflow" / "02_measure" / "README.md",
            PILOT_SRC_DIR / "workflow" / "02_measure" / "measure_discovery.py",
        ]
        for path in required_sources:
            self.assertTrue(path.is_file(), f"Missing synthetic-pilot source: {path}")

        forbidden_runtime = [
            PILOT_SRC_DIR / ".git",
            PILOT_SRC_DIR / ".workflun",
            PILOT_SRC_DIR / "workspaces",
            PILOT_SRC_DIR / "output",
            PILOT_SRC_DIR / "research",
            PILOT_SRC_DIR / "plan",
            PILOT_SRC_DIR / "workflow" / "01_split" / "workflun.lock",
            PILOT_SRC_DIR / "workflow" / "02_measure" / "workflun.lock",
        ]
        for path in forbidden_runtime:
            self.assertFalse(path.exists(), f"Generated runtime artifact must not live in source tree: {path}")

    def test_ac6_run_pilot_passes_script_lock_provenance_and_full_check(self) -> None:
        with tempfile.TemporaryDirectory(prefix="rf ac6 pilot ") as tmp:
            workdir = Path(tmp) / "Synthetic Pilot Space"
            try:
                run_res = _materialize_pilot(workdir)
                self.assertEqual(
                    run_res.returncode,
                    0,
                    f"run_pilot.py failed:\n{run_res.stdout}\n{run_res.stderr}",
                )

                # Verify expected outputs and env_snapshot.json schema
                for rel in (
                    "output/intermediate/01_split/discovery.tsv",
                    "output/intermediate/01_split/validation.tsv",
                    "output/intermediate/02_measure/summary.tsv",
                    "output/intermediate/02_measure/env_snapshot.json",
                ):
                    self.assertTrue((workdir / rel).is_file(), f"Missing generated pilot output: {rel}")

                snapshot = json.loads(
                    (workdir / "output" / "intermediate" / "02_measure" / "env_snapshot.json").read_text(encoding="utf-8")
                )
                for key in ("python_version", "platform", "seed"):
                    self.assertIn(key, snapshot, f"Missing {key} in env_snapshot.json")

                script_res = run_cmd(["workflun", "script", "check"], cwd=workdir)
                self.assertEqual(
                    script_res.returncode,
                    0,
                    f"workflun script check failed:\n{script_res.stdout}\n{script_res.stderr}",
                )
                self.assertIn("01_split: transparent", script_res.stdout)
                self.assertIn("02_measure: transparent", script_res.stdout)

                lock_res = run_cmd(["workflun", "lock", "--check"], cwd=workdir)
                self.assertEqual(
                    lock_res.returncode,
                    0,
                    f"workflun lock --check failed:\n{lock_res.stdout}\n{lock_res.stderr}",
                )

                prov_res = run_cmd(["workflun", "provenance", "verify", "--all", "--json"], cwd=workdir)
                self.assertEqual(
                    prov_res.returncode,
                    0,
                    f"workflun provenance verify --all failed:\n{prov_res.stdout}\n{prov_res.stderr}",
                )
                prov_json = json.loads(prov_res.stdout)
                for project in prov_json.get("projects", []):
                    self.assertEqual(project.get("findings"), [], f"Unexpected provenance findings: {project}")

                val_res = run_cmd(
                    ["workflun", "provenance", "value", "02_measure", "summary.tsv", "--metric", "mean_diff", "--json"],
                    cwd=workdir,
                )
                self.assertEqual(
                    val_res.returncode,
                    0,
                    f"workflun provenance value failed:\n{val_res.stdout}\n{val_res.stderr}",
                )
                val_json = json.loads(val_res.stdout)
                self.assertIn("wf:run/", val_json["citation"])
                self.assertIn("#mean_diff)", val_json["citation"])

                closure_res = run_cmd(
                    ["workflun", "provenance", "closure", "output/intermediate/02_measure/summary.tsv", "--json"],
                    cwd=workdir,
                )
                self.assertEqual(
                    closure_res.returncode,
                    0,
                    f"workflun provenance closure failed:\n{closure_res.stdout}\n{closure_res.stderr}",
                )
                closure_json = json.loads(closure_res.stdout)
                leaves = closure_json.get("leaves", [])
                self.assertTrue(leaves, "Expected at least one data leaf in provenance closure")
                for leaf in leaves:
                    self.assertNotIn(
                        leaf.get("status"),
                        {"orphan", "unversioned", "ambiguous"},
                        f"Impure leaf in provenance closure: {leaf}",
                    )

                fast_res = run_cmd(["workflun", "check", "--fast", "--json"], cwd=workdir)
                self.assertEqual(
                    fast_res.returncode,
                    0,
                    f"workflun check --fast failed:\n{fast_res.stdout}\n{fast_res.stderr}",
                )
                self.assertTrue(json.loads(fast_res.stdout)["ok"])

                full_res = run_cmd(["workflun", "check", "--json"], cwd=workdir)
                self.assertEqual(
                    full_res.returncode,
                    0,
                    f"workflun check failed:\n{full_res.stdout}\n{full_res.stderr}",
                )
                full_json = json.loads(full_res.stdout)
                self.assertTrue(full_json["ok"])
                self.assertEqual(
                    sum(part.get("errors", 0) for part in full_json.get("parts", [])),
                    0,
                    f"Expected 0 errors in workflun check: {full_json}",
                )
            finally:
                _unlock_tree(Path(tmp))


if __name__ == "__main__":
    unittest.main()
