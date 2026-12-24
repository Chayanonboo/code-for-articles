#!/usr/bin/env bash
# Full pipeline: clean -> analyse -> monthly report (latest month)
set -euo pipefail
cd "$(dirname "$0")"
python src/clean.py
python src/analyze.py
python src/monthly_report.py "$@"
