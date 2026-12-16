#!/usr/bin/env bash
# Integration and end-to-end tests, including the ones that call sec.gov.
# Needs a User-Agent: a .env file, or --user-agent "Name name@domain.com".
set -euo pipefail
cd "$(dirname "$0")/.."
exec .venv/bin/python -m pytest tests/integration -m "" "$@"
