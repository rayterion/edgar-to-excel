#!/usr/bin/env bash
# Unit tests: one module at a time, no network. Extra arguments go to pytest.
set -euo pipefail
cd "$(dirname "$0")/.."
exec .venv/bin/python -m pytest tests/unit "$@"
