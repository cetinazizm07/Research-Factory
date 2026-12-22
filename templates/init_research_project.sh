#!/usr/bin/env bash
# Bootstrap a Local Scientific Research Factory project backed by Workflun v0.0.9.
# Space-safe POSIX/bash script implementing SPEC-SRF-001 Section 5.1 & 5.4.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_FACTORY_YML="${SCRIPT_DIR}/factory.yml"

TARGET_DIR="."
PROFILE="solo-local"
ENGINE="local"
RUNTIME="host"
ENGINE_EXPLICIT=0
RUNTIME_EXPLICIT=0
LOCK_RAW=0

usage() {
  cat <<'EOF'
Usage: init_research_project.sh [TARGET_DIR] [OPTIONS]

Initialize a Workflun-backed Scientific Research Factory project with read-only
data/raw governance, macOS/local defaults, and .agents/factory.yml.

Options:
  --profile <solo-local|company-hpc>   Factory deployment profile (default: solo-local)
  --engine <local|slurm>               Workflun workflow.engine (default: local)
  --runtime <host|mamba|guix>          Workflun workflow.runtime.type (default: host)
  --lock-raw                           Apply `chmod -R a-w data/raw` immediately
  -h, --help                           Show this help message

Examples:
  ./init_research_project.sh "/path/with spaces/my-study"
  ./init_research_project.sh "/path/with spaces/my-study" --lock-raw
  ./init_research_project.sh ./hpc-study --profile company-hpc --engine slurm --runtime mamba
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      [[ $# -ge 2 ]] || { echo "Error: --profile requires a value" >&2; exit 2; }
      PROFILE="$2"
      shift 2
      ;;
    --engine)
      [[ $# -ge 2 ]] || { echo "Error: --engine requires a value" >&2; exit 2; }
      ENGINE="$2"
      ENGINE_EXPLICIT=1
      shift 2
      ;;
    --runtime)
      [[ $# -ge 2 ]] || { echo "Error: --runtime requires a value" >&2; exit 2; }
      RUNTIME="$2"
      RUNTIME_EXPLICIT=1
      shift 2
      ;;
    --lock-raw)
      LOCK_RAW=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "Error: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      TARGET_DIR="$1"
      shift
      ;;
  esac
done

case "$PROFILE" in
  solo-local|company-hpc) ;;
  *) echo "Error: --profile must be 'solo-local' or 'company-hpc' (got: $PROFILE)" >&2; exit 2 ;;
esac

case "$ENGINE" in
  local|slurm) ;;
  *) echo "Error: --engine must be 'local' or 'slurm' (got: $ENGINE)" >&2; exit 2 ;;
esac

case "$RUNTIME" in
  host|mamba|guix) ;;
  *) echo "Error: --runtime must be 'host', 'mamba', or 'guix' (got: $RUNTIME)" >&2; exit 2 ;;
esac

# Locate workflun binary (support ~/.local/bin even in non-login shells)
WORKFLUN_BIN="$(command -v workflun || true)"
if [[ -z "$WORKFLUN_BIN" && -x "${HOME}/.local/bin/workflun" ]]; then
  WORKFLUN_BIN="${HOME}/.local/bin/workflun"
fi
if [[ -z "$WORKFLUN_BIN" ]]; then
  echo "Error: workflun binary not found on PATH or at ${HOME}/.local/bin/workflun" >&2
  exit 1
fi

mkdir -p "$TARGET_DIR"
TARGET_ABS="$(cd "$TARGET_DIR" && pwd)"

echo "Initializing Scientific Research Factory project at: ${TARGET_ABS}"

# 1. Initialize Git repository if not already present
if [[ ! -d "${TARGET_ABS}/.git" ]]; then
  git -C "$TARGET_ABS" init -q
fi

# 2. Initialize Workflun project structure (track fresh init to avoid clobbering existing config.yml)
FRESH_INIT=0
if [[ ! -d "${TARGET_ABS}/.workflun" ]]; then
  FRESH_INIT=1
  "$WORKFLUN_BIN" -r "$TARGET_ABS" init
fi
if [[ ! -f "${TARGET_ABS}/config.yml" ]]; then
  FRESH_INIT=1
  "$WORKFLUN_BIN" -r "$TARGET_ABS" add root
fi

# 3. Configure Workflun root config.yml only on fresh init, missing file, or explicit --engine/--runtime
if [[ "$FRESH_INIT" -eq 1 || ! -f "${TARGET_ABS}/config.yml" || "$ENGINE_EXPLICIT" -eq 1 || "$RUNTIME_EXPLICIT" -eq 1 ]]; then
  cat > "${TARGET_ABS}/config.yml" <<EOF
workflow:
  engine: ${ENGINE}
  runtime:
    type: ${RUNTIME}
EOF
else
  echo "Preserving existing config.yml (pass --engine or --runtime to overwrite)"
fi

# 4. Create standard Scientific Research Factory directory layout
mkdir -p \
  "${TARGET_ABS}/data/raw" \
  "${TARGET_ABS}/data/input" \
  "${TARGET_ABS}/data/smoke" \
  "${TARGET_ABS}/src" \
  "${TARGET_ABS}/.agents"

# 5. Install .agents/factory.yml from sibling template (or embedded default)
DEST_FACTORY_YML="${TARGET_ABS}/.agents/factory.yml"
if [[ ! -f "$DEST_FACTORY_YML" ]]; then
  if [[ -f "$TEMPLATE_FACTORY_YML" ]]; then
    cp "$TEMPLATE_FACTORY_YML" "$DEST_FACTORY_YML"
  else
    cat > "$DEST_FACTORY_YML" <<'EOF'
factory_version: 1
profile: "solo-local"
lab_memory_path: "~/lab-memory"
raw_data_dirs:
  - "data/raw"
  - "data/input"
smoke_policy:
  required_before_tier2: true
  max_smoke_seconds: 120
compute_targets:
  default_tier2: "local"
  colab:
    stage1_gpu: "L4"
    stage2_gpu: "A100"
    auto_stop_on_exit: true
    allow_cpu_fallback: false
audit_policy:
  explore_skeptic_model: "flash"
  confirm_skeptic_model: "pro"
  require_repro_checkout_for_confirm: true
  zero_uncited_numbers: true
EOF
  fi

  # Align profile and default_tier2 if non-default flags were passed
  if [[ "$PROFILE" != "solo-local" || "$ENGINE" != "local" ]]; then
    python3 - "$DEST_FACTORY_YML" "$PROFILE" "$ENGINE" <<'PY'
import re, sys
from pathlib import Path

path = Path(sys.argv[1])
profile = sys.argv[2]
engine = sys.argv[3]
text = path.read_text(encoding="utf-8")
text = re.sub(r'^profile:\s*"[^"]*"', f'profile: "{profile}"', text, flags=re.MULTILINE)
text = re.sub(r'^(\s*default_tier2:\s*)"[^"]*"', rf'\1"{engine}"', text, flags=re.MULTILINE)
path.write_text(text, encoding="utf-8")
PY
  fi
fi

# 6. Optionally lock data/raw read-only at the OS layer (Layer 1 fail-closed floor)
if [[ "$LOCK_RAW" -eq 1 ]]; then
  chmod -R a-w "${TARGET_ABS}/data/raw"
  echo "Locked raw data directory read-only: chmod -R a-w \"${TARGET_ABS}/data/raw\""
else
  echo ""
  echo "Next steps:"
  echo "  1. Copy immutable raw source files into: \"${TARGET_ABS}/data/raw/\""
  echo "  2. Lock raw data fail-closed at OS level:"
  echo "       chmod -R a-w \"${TARGET_ABS}/data/raw\""
  echo "     (or re-run this script with --lock-raw after placing raw files)"
fi

echo "  3. Confirm pre-registration and run budget in your interactive terminal (TTY):"
echo "       cd \"${TARGET_ABS}\" && workflun confirm settings registration=human budget=20"
echo "  4. Check project status:"
echo "       workflun -r \"${TARGET_ABS}\" status"
