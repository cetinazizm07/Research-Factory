#!/usr/bin/env python3
"""PreToolUse guard for Scientific Research Factory.

Enforces:
1. Read-only raw data invariants (data/raw, data/input, and .agents/factory.yml raw_data_dirs)
   across write_file, edit_file, and run_command (including paths with spaces and symlinks).
2. Read-only enforcement when RF_AGENT_ROLE=research-skeptic.
3. Unconditional block on raw `colab new` invocations (must use colab-grab / colab-attach).

Contract (Antigravity PreToolUse camelCase protojson):
- Reads JSON payload from stdin.
- Exits 0 and emits {"decision": "allow"} or {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

DEFAULT_RAW_DIRS = ["data/raw", "data/input"]

WRITE_TOOLS = {
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "delete_file",
}

SEGMENT_SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "\n"}
REDIR_OPERATORS = {">", ">>", ">|", "&>", "&>>", "<>"}
SHELL_WRAPPERS = {"env", "command", "nohup", "time", "nice", "sudo", "exec", "builtin"}
SHELL_INTERPRETERS = {"sh", "bash", "zsh", "dash", "ksh"}
SCRIPT_INTERPRETERS = {
    "python",
    "python3",
    "rscript",
    "r",
    "perl",
    "ruby",
    "node",
    "nodejs",
}

ALWAYS_MUTATING_CMDS = {
    "rm",
    "rmdir",
    "unlink",
    "shred",
    "mv",
    "touch",
    "truncate",
    "tee",
    "mkdir",
    "mkfifo",
    "mknod",
    "chflags",
    "chattr",
    "chown",
    "chgrp",
    "patch",
    "sponge",
    "ed",
    "ex",
    "vi",
    "vim",
    "nvim",
    "nano",
    "emacs",
}

COPY_DEST_CMDS = {"cp", "rsync", "ln", "install"}
INPLACE_EDIT_CMDS = {"sed", "gsed", "perl", "ruby", "awk", "gawk"}
INPLACE_COMPRESS_CMDS = {"gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz", "zstd", "unzstd"}

SKEPTIC_MUTATING_WORKFLUN = {
    "run",
    "add",
    "init",
    "lock",
    "env",
    "scratch",
    "promote",
    "checkout",
    "transfer",
    "step",
    "finish",
    "restart",
    "upgrade",
    "confirm",
    "submit",
    "export",
    "secret",
    "agents",
}

SKEPTIC_MUTATING_GIT = {
    "add",
    "commit",
    "rm",
    "mv",
    "reset",
    "checkout",
    "restore",
    "apply",
    "merge",
    "rebase",
    "cherry-pick",
    "stash",
    "clean",
    "push",
    "pull",
    "init",
    "tag",
    "notes",
}

INLINE_WRITE_PATTERNS = [
    r"""open\s*\([^)]*,\s*(?:mode\s*=\s*)?['"][^'"]*[wax+][^'"]*['"]""",
    r"""\.open\s*\([^)]*['"][^'"]*[wax+][^'"]*['"]""",
    r"""\.(?:write_text|write_bytes|unlink|rmdir|rename|replace|chmod|touch|mkdir)\s*\(""",
    r"""os\.(?:remove|unlink|rmdir|removedirs|rename|replace|truncate|chmod|open|mkdir|makedirs)\s*\(""",
    r"""shutil\.(?:rmtree|move|copy|copy2|copyfile|copytree)\s*\(""",
    r"""O_WRONLY|O_RDWR|O_CREAT|O_TRUNC""",
    r"""\.(?:to_csv|to_parquet|to_excel|to_feather|to_pickle|to_json|savefig)\s*\(""",
    r"""(?:np|numpy)\.(?:save|savez|savetxt)\s*\(""",
    r"""(?:write\.table|write\.csv|write\.delim|writeLines|saveRDS|file\.remove|file\.rename|unlink)\s*\(""",
    r"""fs\.(?:writeFile|writeFileSync|appendFile|appendFileSync|unlink|unlinkSync|rm|rmSync|rename|renameSync|truncate)\s*\(""",
]
INLINE_WRITE_RE = re.compile("|".join(INLINE_WRITE_PATTERNS), re.IGNORECASE)

COLAB_NEW_FALLBACK_RE = re.compile(
    r"""(?:^|[;&|(\n]\s*)(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*(?:/\S*/)?colab\b"""
    r"""(?:\s+--?[A-Za-z0-9_-]+(?:=[^\s;&|()]+|\s+[^\s;&|()]+)?)*\s+new\b"""
)


def emit(decision: str, reason: Optional[str] = None) -> None:
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    sys.exit(0)


def strip_yaml_scalar(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""
    if s[0] in ("'", '"'):
        quote = s[0]
        end = s.find(quote, 1)
        if end != -1:
            return s[1:end].strip()
        return s.strip(quote).strip()
    # Strip inline comment for unquoted scalar
    if " #" in s:
        s = s.split(" #", 1)[0].strip()
    elif s.startswith("#"):
        return ""
    return s.strip()


def parse_raw_data_dirs(factory_yml: Path) -> List[str]:
    """Minimal stdlib parser for `raw_data_dirs` in .agents/factory.yml."""
    try:
        lines = factory_yml.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []

    dirs: List[str] = []
    in_section = False
    section_indent = -1

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))

        if not in_section:
            if re.match(r"^raw_data_dirs\s*:", stripped):
                rest = stripped.split(":", 1)[1].strip()
                if rest.startswith("["):
                    # Inline flow sequence: ["data/raw", "data/input"]
                    inner = rest.split("]", 1)[0].lstrip("[")
                    for item in inner.split(","):
                        val = strip_yaml_scalar(item)
                        if val:
                            dirs.append(val)
                    return dirs
                in_section = True
                section_indent = indent
            continue

        # Inside raw_data_dirs block
        if stripped.startswith("-"):
            val = strip_yaml_scalar(stripped[1:])
            if val:
                dirs.append(val)
        elif indent <= section_indent:
            break

    return dirs


def find_project_roots(seed_paths: Iterable[str]) -> List[Path]:
    roots: List[Path] = []
    seen: Set[str] = set()

    for raw in seed_paths:
        if not raw:
            continue
        p = Path(os.path.expanduser(raw))
        try:
            cur = p if p.is_dir() else p.parent
        except OSError:
            cur = p.parent
        # Walk upwards up to filesystem root looking for markers
        for candidate in [cur, *cur.parents]:
            key = str(candidate)
            if (candidate / ".agents" / "factory.yml").is_file() or (
                candidate / ".workflun"
            ).is_dir() or (candidate / ".git").exists():
                if key not in seen:
                    seen.add(key)
                    roots.append(candidate)
                break
        cur_key = str(cur)
        if cur_key not in seen:
            seen.add(cur_key)
            roots.append(cur)

    return roots


def load_protected_specs(seed_paths: Iterable[str]) -> Tuple[List[str], Set[Path]]:
    """Return (configured relative/raw dir strings, resolved absolute protected Paths)."""
    roots = find_project_roots(seed_paths)
    rel_dirs: List[str] = list(DEFAULT_RAW_DIRS)
    seen_rel: Set[str] = set(DEFAULT_RAW_DIRS)

    for root in roots:
        fy = root / ".agents" / "factory.yml"
        if fy.is_file():
            for d in parse_raw_data_dirs(fy):
                norm = d.strip().rstrip("/")
                if norm and norm not in seen_rel:
                    seen_rel.add(norm)
                    rel_dirs.append(norm)

    abs_dirs: Set[Path] = set()
    for d in rel_dirs:
        expanded = os.path.expanduser(d)
        if os.path.isabs(expanded):
            p_norm = Path(os.path.normpath(expanded))
            abs_dirs.add(p_norm)
            try:
                abs_dirs.add(p_norm.resolve())
            except OSError:
                pass
        else:
            for root in roots:
                p_norm = Path(os.path.normpath(str(root / expanded)))
                abs_dirs.add(p_norm)
                try:
                    abs_dirs.add(p_norm.resolve())
                except OSError:
                    pass

    return rel_dirs, abs_dirs


def resolve_candidate_paths(raw_path: str, cwd: str) -> List[Path]:
    """Return both normpath and symlink-resolved representations of raw_path."""
    cleaned = os.path.expanduser(raw_path.strip())
    if not cleaned:
        return []
    if not os.path.isabs(cleaned):
        joined = os.path.join(cwd, cleaned)
    else:
        joined = cleaned

    results: List[Path] = []
    norm_p = Path(os.path.normpath(joined))
    results.append(norm_p)

    # Resolve symlinks even when the leaf file does not exist yet
    try:
        resolved = Path(os.path.realpath(joined))
        if resolved != norm_p:
            results.append(resolved)
    except OSError:
        pass

    return results


def path_contains_subsequence(path: Path, sub_parts: Tuple[str, ...]) -> bool:
    if not sub_parts:
        return False
    parts = path.parts
    n = len(sub_parts)
    if len(parts) < n:
        return False
    for i in range(len(parts) - n + 1):
        if parts[i : i + n] == sub_parts:
            return True
    return False


def match_protected_dir(
    raw_path: str,
    cwd: str,
    rel_dirs: Sequence[str],
    abs_dirs: Set[Path],
) -> Optional[str]:
    """Return matched protected directory label if raw_path targets one, else None."""
    if not raw_path or raw_path in ("-", "/dev/null", "/dev/stdout", "/dev/stderr"):
        return None

    candidates = resolve_candidate_paths(raw_path, cwd)
    if not candidates:
        return None

    # Also check if target itself lives inside a project with .agents/factory.yml
    extra_rel: List[str] = []
    extra_abs: Set[Path] = set()
    for c in candidates:
        for ancestor in [c.parent, *c.parent.parents]:
            fy = ancestor / ".agents" / "factory.yml"
            if fy.is_file():
                for d in parse_raw_data_dirs(fy):
                    norm = d.strip().rstrip("/")
                    if norm:
                        extra_rel.append(norm)
                        ep = Path(os.path.normpath(str(ancestor / norm)))
                        extra_abs.add(ep)
                        try:
                            extra_abs.add(ep.resolve())
                        except OSError:
                            pass
                break

    all_abs = abs_dirs | extra_abs
    all_rel = list(dict.fromkeys([*rel_dirs, *extra_rel]))

    for cand in candidates:
        for pdir in all_abs:
            if cand == pdir or pdir in cand.parents:
                return str(pdir)
        for rel in all_rel:
            if os.path.isabs(rel):
                p = Path(os.path.normpath(rel))
                if cand == p or p in cand.parents:
                    return rel
            else:
                sub = tuple(part for part in Path(rel).parts if part not in ("", "."))
                if path_contains_subsequence(cand, sub):
                    return rel

    return None


def tokenize_shell(cmd: str) -> Optional[List[str]]:
    """POSIX shell tokenizer preserving quoted spaces and separating shell operators."""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|<>()")
        lex.whitespace_split = True
        lex.commenters = "#"
        return list(lex)
    except ValueError:
        return None


def split_segments(tokens: Sequence[str]) -> List[List[str]]:
    segments: List[List[str]] = []
    current: List[str] = []
    for tok in tokens:
        if tok in SEGMENT_SEPARATORS:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(tok)
    if current:
        segments.append(current)
    return segments


def strip_env_and_wrappers(tokens: Sequence[str]) -> List[str]:
    """Strip leading VAR=val assignments and wrapper commands (env, sudo, nohup, etc.)."""
    idx = 0
    n = len(tokens)
    while idx < n:
        tok = tokens[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            idx += 1
            continue
        base = os.path.basename(tok)
        if base in SHELL_WRAPPERS:
            idx += 1
            # Skip options on wrappers (e.g. env -u FOO, nice -n 10, sudo -u root)
            while idx < n and tokens[idx].startswith("-"):
                opt = tokens[idx]
                idx += 1
                if opt in ("-u", "-n", "-C", "-g", "-p") and idx < n:
                    idx += 1
            continue
        if base == "timeout":
            idx += 1
            while idx < n and tokens[idx].startswith("-"):
                opt = tokens[idx]
                idx += 1
                if opt in ("-s", "-k") and idx < n:
                    idx += 1
            if idx < n:
                idx += 1  # duration argument
            continue
        break
    return list(tokens[idx:])


def is_colab_new_segment(cmd_tokens: Sequence[str]) -> bool:
    if not cmd_tokens:
        return False
    exe = os.path.basename(cmd_tokens[0])
    if exe != "colab":
        return False
    # Scan past global flags to find subcommand
    flags_with_value = {"--auth", "--config", "-c", "--profile", "--account", "--project"}
    i = 1
    while i < len(cmd_tokens):
        tok = cmd_tokens[i]
        if tok.startswith("-"):
            if "=" not in tok and tok in flags_with_value:
                i += 2
            else:
                i += 1
            continue
        return tok == "new"
    return False


def is_readonly_chmod_mode(mode: str) -> bool:
    """Return True only if chmod mode strictly removes write permissions or sets read-only bits."""
    m = mode.strip()
    if not m:
        return False
    # Octal mode: e.g. 444, 0444, 555, 0555, 400, 500, 440, 550
    if re.fullmatch(r"0?[0-7]{3,4}", m):
        digits = m[-3:]
        # Each digit must not have write bit (2) set -> allowed digits: 0, 1, 4, 5
        return all(int(d) & 2 == 0 for d in digits)
    # Symbolic mode clauses separated by commas: every clause must NOT grant write
    clauses = m.split(",")
    for clause in clauses:
        if not clause:
            return False
        if re.fullmatch(r"[ugoa]*-[rwxXst]+", clause):
            if "w" in clause.split("-", 1)[1]:
                continue
            # Removing non-w bits doesn't grant write
            continue
        if re.fullmatch(r"[ugoa]*=[rxX]*", clause):
            continue
        return False
    return True


def has_inplace_flag(exe: str, args: Sequence[str]) -> bool:
    if exe in ("sed", "gsed"):
        for a in args:
            if a == "--":
                break
            if a == "--in-place" or a.startswith("--in-place="):
                return True
            if a.startswith("-") and not a.startswith("--"):
                if a.startswith("-i") or "i" in a[1:]:
                    # Exclude `-e` expression or `-f` script arg, `-i` can be combined like `-Ei`
                    if not a.startswith(("-e", "-f")):
                        return True
        return False
    if exe in ("perl", "ruby"):
        for a in args:
            if a == "--":
                break
            if a.startswith("-") and not a.startswith("--"):
                if "i" in a[1:] and not a.startswith("-e"):
                    return True
        return False
    if exe in ("awk", "gawk"):
        for idx, a in enumerate(args):
            if a == "-i" and idx + 1 < len(args) and args[idx + 1] == "inplace":
                return True
            if a == "-iinplace":
                return True
        return False
    return False


def extract_redirections(tokens: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Separate shell redirection targets from command tokens.

    Returns (remaining_tokens, output_redirection_targets).
    """
    remaining: List[str] = []
    targets: List[str] = []
    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        # Handle fd-prefixed redirections like `1` followed by `>` or `2>`
        if tok in REDIR_OPERATORS:
            if i + 1 < n:
                targets.append(tokens[i + 1])
                i += 2
                continue
            i += 1
            continue
        if tok in ("<", "<<", "<<<", "<&", ">&"):
            if tok == ">&" and i + 1 < n and not tokens[i + 1].isdigit() and tokens[i + 1] != "-":
                targets.append(tokens[i + 1])
            i += 2 if i + 1 < n else 1
            continue
        # Handle tokens like `1>` or `2>>` or `>file` if fallback didn't split
        m = re.match(r"^(?:\d+|&)?(>>|>\|?|<>)(.*)$", tok)
        if m:
            if m.group(2):
                targets.append(m.group(2))
                i += 1
            elif i + 1 < n:
                targets.append(tokens[i + 1])
                i += 2
            else:
                i += 1
            continue
        # Drop standalone fd number directly preceding a redirection operator
        if tok.isdigit() and i + 1 < n and tokens[i + 1] in (REDIR_OPERATORS | {"<", ">&", "<&"}):
            i += 1
            continue
        remaining.append(tok)
        i += 1
    return remaining, targets


def extract_subshell_scripts(cmd: str) -> List[str]:
    """Extract simple $(...) and `...` subshell snippets for recursive checking."""
    found: List[str] = []
    # Backticks
    for m in re.finditer(r"`([^`]+)`", cmd):
        found.append(m.group(1))
    # $(...) balanced scan
    i = 0
    while i < len(cmd) - 1:
        if cmd[i : i + 2] == "$(":
            depth = 1
            j = i + 2
            while j < len(cmd) and depth > 0:
                if cmd[j] == "(":
                    depth += 1
                elif cmd[j] == ")":
                    depth -= 1
                j += 1
            if depth == 0:
                found.append(cmd[i + 2 : j - 1])
                i = j
                continue
        i += 1
    return found


def check_inline_script_writes(
    code: str,
    rel_dirs: Sequence[str],
    abs_dirs: Set[Path],
) -> Optional[str]:
    """Detect inline python/R/perl/node scripts writing to protected directories."""
    if not code:
        return None
    targets_raw = False
    for d in rel_dirs:
        if d and d in code:
            targets_raw = True
            break
    if not targets_raw:
        for p in abs_dirs:
            if str(p) in code:
                targets_raw = True
                break
    if not targets_raw:
        return None
    if INLINE_WRITE_RE.search(code):
        return "Inline script attempts write/delete operation targeting protected raw data directory."
    return None


def check_skeptic_command(cmd: str) -> Optional[str]:
    """In RF_AGENT_ROLE=research-skeptic mode, deny any potentially mutating shell command."""
    tokens = tokenize_shell(cmd)
    if tokens is None:
        return "RF_AGENT_ROLE=research-skeptic: unparseable shell command denied in read-only audit mode."
    for seg in split_segments(tokens):
        rem, redir_targets = extract_redirections(seg)
        if redir_targets:
            return (
                "RF_AGENT_ROLE=research-skeptic is strictly read-only; "
                f"shell output redirection ({', '.join(redir_targets)}) is denied."
            )
        clean = strip_env_and_wrappers(rem)
        if not clean:
            continue
        exe = os.path.basename(clean[0])
        args = clean[1:]
        if exe in ALWAYS_MUTATING_CMDS or exe in COPY_DEST_CMDS or exe == "chmod":
            return f"RF_AGENT_ROLE=research-skeptic is strictly read-only; `{exe}` is denied."
        if exe in INPLACE_EDIT_CMDS and has_inplace_flag(exe, args):
            return f"RF_AGENT_ROLE=research-skeptic is strictly read-only; in-place `{exe}` is denied."
        if exe == "workflun":
            sub = next((a for a in args if not a.startswith("-")), "")
            if sub in SKEPTIC_MUTATING_WORKFLUN:
                return f"RF_AGENT_ROLE=research-skeptic is strictly read-only; `workflun {sub}` is denied."
            if sub == "provenance" and "record" in args:
                return "RF_AGENT_ROLE=research-skeptic is strictly read-only; `workflun provenance record` is denied."
            if sub in ("research", "plan") and any(x in args for x in ("new", "set")):
                return f"RF_AGENT_ROLE=research-skeptic is strictly read-only; mutating `workflun {sub}` is denied."
            if sub == "data" and "link" in args:
                return "RF_AGENT_ROLE=research-skeptic is strictly read-only; `workflun data link` is denied."
        if exe == "git":
            sub = next((a for a in args if not a.startswith("-")), "")
            if sub in SKEPTIC_MUTATING_GIT:
                return f"RF_AGENT_ROLE=research-skeptic is strictly read-only; `git {sub}` is denied."
        if exe in SHELL_INTERPRETERS and "-c" in args:
            ci = args.index("-c")
            if ci + 1 < len(args):
                nested = check_skeptic_command(args[ci + 1])
                if nested:
                    return nested
        if exe.lower() in SCRIPT_INTERPRETERS:
            if INLINE_WRITE_RE.search(" ".join(args)):
                return "RF_AGENT_ROLE=research-skeptic is strictly read-only; mutating inline script is denied."
    return None


def inspect_command(
    cmd: str,
    cwd: str,
    rel_dirs: Sequence[str],
    abs_dirs: Set[Path],
    depth: int = 0,
) -> Optional[str]:
    """Return a denial reason if cmd violates policy, else None."""
    if depth > 4:
        return None

    # Check subshells $(...) and `...` recursively
    for sub in extract_subshell_scripts(cmd):
        reason = inspect_command(sub, cwd, rel_dirs, abs_dirs, depth + 1)
        if reason:
            return reason

    tokens = tokenize_shell(cmd)
    if tokens is None:
        # Fallback checks if quotes are unbalanced so malformed quoting cannot bypass
        if COLAB_NEW_FALLBACK_RE.search(cmd):
            return (
                "Raw `colab new` is prohibited; use `colab-grab` or `colab-attach` "
                "to prevent double-billing and silent CPU fallback."
            )
        for d in rel_dirs:
            if d in cmd and re.search(
                r"(>>?|\brm\b|\bmv\b|\btee\b|\btouch\b|\btruncate\b|\bchmod\b|\bsed\s+-i)", cmd
            ):
                return f"Protected raw data directory ({d}) cannot be modified via run_command."
        return None

    segments = split_segments(tokens)
    seg_cwd = cwd
    prev_mentions_protected = False

    for seg in segments:
        rem, redir_targets = extract_redirections(seg)

        # 1. Check all redirection targets against protected dirs
        for target in redir_targets:
            matched = match_protected_dir(target, seg_cwd, rel_dirs, abs_dirs)
            if matched:
                return (
                    f"Write redirection to protected raw data path `{target}` "
                    f"(matches `{matched}`) is prohibited. Raw data is strictly read-only."
                )

        clean = strip_env_and_wrappers(rem)
        if not clean:
            continue

        exe = os.path.basename(clean[0])
        args = clean[1:]

        # 2. Track `cd` across sequential segments so `cd data/raw && rm x` is caught
        if exe == "cd":
            dest = next((a for a in args if not a.startswith("-")), None)
            if dest:
                dest_exp = os.path.expanduser(dest)
                seg_cwd = (
                    os.path.normpath(dest_exp)
                    if os.path.isabs(dest_exp)
                    else os.path.normpath(os.path.join(seg_cwd, dest_exp))
                )
            continue

        # 3. Unconditional raw `colab new` block
        if is_colab_new_segment(clean):
            return (
                "Raw `colab new` is prohibited; use `colab-grab` or `colab-attach` "
                "to prevent double-billing and silent CPU fallback."
            )

        # 4. Recursive shell -c inspection
        if exe in SHELL_INTERPRETERS:
            for idx, a in enumerate(args):
                if a == "-c" or (a.startswith("-") and not a.startswith("--") and "c" in a[1:]):
                    if idx + 1 < len(args):
                        nested = inspect_command(args[idx + 1], seg_cwd, rel_dirs, abs_dirs, depth + 1)
                        if nested:
                            return nested

        # 5. Inline script interpreter write inspection (python3 -c, Rscript -e, perl -e, node -e)
        if exe.lower() in SCRIPT_INTERPRETERS:
            for idx, a in enumerate(args):
                if a in ("-c", "-e") and idx + 1 < len(args):
                    reason = check_inline_script_writes(args[idx + 1], rel_dirs, abs_dirs)
                    if reason:
                        return reason
            # Also check heredoc body in raw cmd if interpreter reads stdin
            if "<<" in cmd:
                reason = check_inline_script_writes(cmd, rel_dirs, abs_dirs)
                if reason:
                    return reason

        # 6. Always-mutating commands (rm, mv, tee, touch, truncate, mkdir, chflags, etc.)
        if exe in ALWAYS_MUTATING_CMDS:
            for a in args:
                if a.startswith("-") and a != "-":
                    # Check --target-directory=... or -t...
                    if a.startswith("--target-directory="):
                        val = a.split("=", 1)[1]
                        matched = match_protected_dir(val, seg_cwd, rel_dirs, abs_dirs)
                        if matched:
                            return (
                                f"Command `{exe}` targeting protected raw data path `{val}` "
                                f"(matches `{matched}`) is prohibited."
                            )
                    continue
                matched = match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs)
                if matched:
                    return (
                        f"Command `{exe}` targeting protected raw data path `{a}` "
                        f"(matches `{matched}`) is prohibited. Raw data is strictly read-only."
                    )

        # 7. chmod: block any write-granting or non-lockdown chmod on protected dirs
        elif exe == "chmod":
            mode: Optional[str] = None
            paths: List[str] = []
            parsing_opts = True
            for a in args:
                if parsing_opts and a == "--":
                    parsing_opts = False
                    continue
                if parsing_opts and a.startswith("--reference="):
                    mode = a
                    continue
                if parsing_opts and re.fullmatch(r"-[RfvHLP]+", a):
                    continue
                if mode is None:
                    mode = a
                    parsing_opts = False
                else:
                    paths.append(a)
            if mode is not None and not is_readonly_chmod_mode(mode):
                for p in paths:
                    matched = match_protected_dir(p, seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return (
                            f"Command `chmod {mode}` on protected raw data path `{p}` "
                            f"(matches `{matched}`) is prohibited. Raw data must remain read-only."
                        )

        # 8. Copy / link / rsync / install: block if destination is in protected dirs
        elif exe in COPY_DEST_CMDS:
            target_dir: Optional[str] = None
            positionals: List[str] = []
            i = 0
            while i < len(args):
                a = args[i]
                if a in ("-t", "--target-directory") and i + 1 < len(args):
                    target_dir = args[i + 1]
                    i += 2
                    continue
                if a.startswith("--target-directory="):
                    target_dir = a.split("=", 1)[1]
                    i += 1
                    continue
                if a == "--":
                    positionals.extend(args[i + 1 :])
                    break
                if a.startswith("-"):
                    i += 1
                    continue
                positionals.append(a)
                i += 1
            dest_candidates: List[str] = []
            if target_dir:
                dest_candidates.append(target_dir)
            elif len(positionals) >= 2:
                dest_candidates.append(positionals[-1])
            for dest in dest_candidates:
                matched = match_protected_dir(dest, seg_cwd, rel_dirs, abs_dirs)
                if matched:
                    return (
                        f"Command `{exe}` writing into protected raw data path `{dest}` "
                        f"(matches `{matched}`) is prohibited."
                    )

        # 9. In-place editors (sed -i, perl -i, ruby -i, awk -i inplace)
        elif exe in INPLACE_EDIT_CMDS and has_inplace_flag(exe, args):
            for a in args:
                if a.startswith("-"):
                    continue
                matched = match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs)
                if matched:
                    return (
                        f"In-place edit (`{exe}`) on protected raw data path `{a}` "
                        f"(matches `{matched}`) is prohibited."
                    )

        # 10. dd of=<path>
        elif exe == "dd":
            for a in args:
                if a.startswith("of="):
                    dest = a[3:]
                    matched = match_protected_dir(dest, seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return (
                            f"Command `dd` writing to protected raw data path `{dest}` "
                            f"(matches `{matched}`) is prohibited."
                        )

        # 11. Download / archive extraction / in-place compression into protected dirs
        elif exe == "curl":
            for i, a in enumerate(args):
                if a in ("-o", "--output") and i + 1 < len(args):
                    matched = match_protected_dir(args[i + 1], seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return f"`curl` output to protected raw data path `{args[i + 1]}` is prohibited."
                elif a.startswith("--output="):
                    val = a.split("=", 1)[1]
                    matched = match_protected_dir(val, seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return f"`curl` output to protected raw data path `{val}` is prohibited."
        elif exe == "wget":
            for i, a in enumerate(args):
                if a in ("-O", "--output-document", "-P", "--directory-prefix") and i + 1 < len(args):
                    matched = match_protected_dir(args[i + 1], seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return f"`wget` output to protected raw data path `{args[i + 1]}` is prohibited."
        elif exe == "tar":
            extracting = any(
                a == "--extract" or (a.startswith("-") and not a.startswith("--") and "x" in a)
                for a in args
            )
            if extracting:
                for i, a in enumerate(args):
                    if a in ("-C", "--directory") and i + 1 < len(args):
                        matched = match_protected_dir(args[i + 1], seg_cwd, rel_dirs, abs_dirs)
                        if matched:
                            return f"`tar` extraction into protected raw data path `{args[i + 1]}` is prohibited."
        elif exe == "unzip":
            for i, a in enumerate(args):
                if a == "-d" and i + 1 < len(args):
                    matched = match_protected_dir(args[i + 1], seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return f"`unzip` into protected raw data path `{args[i + 1]}` is prohibited."
        elif exe in INPLACE_COMPRESS_CMDS:
            to_stdout = any(a in ("-c", "--stdout", "--to-stdout", "-t", "--test", "-l", "--list") for a in args)
            if not to_stdout:
                for a in args:
                    if not a.startswith("-"):
                        matched = match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs)
                        if matched:
                            return f"In-place `{exe}` on protected raw data path `{a}` is prohibited."

        # 12. find with -delete / -exec mutating commands
        elif exe == "find":
            targets_protected = any(
                match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs)
                for a in args
                if not a.startswith("-")
            )
            if targets_protected and (
                "-delete" in args
                or any(
                    a in ("-exec", "-execdir")
                    and i + 1 < len(args)
                    and os.path.basename(args[i + 1]) in (ALWAYS_MUTATING_CMDS | {"chmod"})
                    for i, a in enumerate(args)
                )
            ):
                return "Mutating `find` operation on protected raw data directory is prohibited."

        # 13. git mutating commands targeting protected dirs
        elif exe == "git":
            sub = next((a for a in args if not a.startswith("-")), "")
            if sub in ("rm", "mv", "clean", "checkout", "restore"):
                for a in args:
                    if a == sub or a.startswith("-"):
                        continue
                    matched = match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs)
                    if matched:
                        return f"`git {sub}` targeting protected raw data path `{a}` is prohibited."

        # 14. xargs piped from a segment referencing protected dirs
        elif exe == "xargs":
            xargs_cmd = next((os.path.basename(a) for a in args if not a.startswith("-")), "")
            if prev_mentions_protected and xargs_cmd in (ALWAYS_MUTATING_CMDS | {"chmod", "sed"}):
                return f"Piped `xargs {xargs_cmd}` targeting protected raw data is prohibited."

        # Track whether this segment mentioned any protected dir (for downstream xargs)
        prev_mentions_protected = any(
            match_protected_dir(a, seg_cwd, rel_dirs, abs_dirs) is not None
            for a in args
            if not a.startswith("-")
        )

    return None


def main() -> None:
    raw_stdin = sys.stdin.read()
    if not raw_stdin.strip():
        emit("allow")

    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        emit("allow")

    if not isinstance(payload, dict):
        emit("allow")

    tool_call = payload.get("toolCall") or {}
    if not isinstance(tool_call, dict):
        emit("allow")

    tool_name = str(tool_call.get("name") or "").strip()
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    workspace_paths = payload.get("workspacePaths") or []
    if not isinstance(workspace_paths, list):
        workspace_paths = []

    cwd = (
        args.get("Cwd")
        or args.get("cwd")
        or payload.get("cwd")
        or (workspace_paths[0] if workspace_paths else None)
        or os.getcwd()
    )
    cwd = str(cwd)

    role = os.environ.get("RF_AGENT_ROLE", "").strip()

    # Role guard for independent read-only skeptic
    if role == "research-skeptic":
        if tool_name in WRITE_TOOLS:
            emit(
                "deny",
                f"RF_AGENT_ROLE=research-skeptic is strictly read-only; tool `{tool_name}` is prohibited.",
            )
        if tool_name == "run_command":
            cmd = str(
                args.get("CommandLine")
                or args.get("command")
                or args.get("command_line")
                or args.get("cmd")
                or ""
            )
            skeptic_reason = check_skeptic_command(cmd)
            if skeptic_reason:
                emit("deny", skeptic_reason)

    seed_paths = [cwd, *[str(w) for w in workspace_paths if w]]
    rel_dirs, abs_dirs = load_protected_specs(seed_paths)

    # Guard write/edit tools against protected raw data directories
    if tool_name in WRITE_TOOLS:
        target = ""
        for key in ("Path", "path", "TargetFile", "target_file", "FilePath", "file_path"):
            val = args.get(key)
            if isinstance(val, str) and val.strip():
                target = val.strip()
                break
        if target:
            matched = match_protected_dir(target, cwd, rel_dirs, abs_dirs)
            if matched:
                emit(
                    "deny",
                    f"Tool `{tool_name}` targeting `{target}` is denied: `{matched}` is a "
                    "protected read-only raw data directory.",
                )
        emit("allow")

    # Guard run_command against raw `colab new` and writes to protected raw data directories
    if tool_name == "run_command":
        cmd = str(
            args.get("CommandLine")
            or args.get("command")
            or args.get("command_line")
            or args.get("cmd")
            or ""
        )
        if cmd.strip():
            reason = inspect_command(cmd, cwd, rel_dirs, abs_dirs)
            if reason:
                emit("deny", reason)
        emit("allow")

    emit("allow")


if __name__ == "__main__":
    main()
