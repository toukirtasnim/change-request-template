#!/bin/sh
# One-command demo: a clean log passes, a broken log names every problem.
set -u
cd "$(dirname "$0")/.." || exit 2
echo "== Clean log (expect READY, exit 0) =="
python3 change_request_check.py examples/clean-change-request.csv --today 2026-12-12 --budget 500000 --contingency 50000 || exit 1
echo
echo "== Broken log (expect NOT READY, exit 1) =="
python3 change_request_check.py examples/broken-change-request.csv --today 2026-12-12
code=$?
echo "exit=$code (1 means problems found, as expected)"
[ "$code" -eq 1 ]
