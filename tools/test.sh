#!/bin/sh
# Runs every suite against the real JSFX, in the EEL2 interpreter in
# tests/eel.py (Python 3 with numpy and Pillow).
set -e
cd "$(dirname "$0")/.."

fail=0
for suite in tests/test_curve.py tests/test_dsp.py tests/test_ui.py tests/test_look.py tests/test_runner.py; do
  printf '%-16s ' "$(basename "$suite")"
  # (not piped into tail: a pipe's status is tail's, and hides a failure)
  if out=$(python3 "$suite" 2>&1); then
    printf '%s\n' "$out" | tail -1
  else
    fail=1
    printf 'FAILED\n%s\n' "$out"
  fi
done

exit $fail
