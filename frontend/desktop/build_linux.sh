#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" -m pip install -r requirements-build.txt
"$PYTHON_BIN" -m PyInstaller --noconfirm --clean --windowed --onefile --name SIGPCU --add-data "theme.qss:." main.py

printf 'Application générée : %s\n' "$SCRIPT_DIR/dist/SIGPCU"
