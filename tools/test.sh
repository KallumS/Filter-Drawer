#!/bin/sh
# Runs every suite against the real JSFX, in the EEL2 interpreter in
# tests/eel.py (Python 3 with numpy and Pillow).
set -e
cd "$(dirname "$0")/.."

fail=0
for suite in tests/test_curve.py tests/test_dsp.py tests/test_ui.py tests/test_look.py; do
  [ -f "$suite" ] || continue
  printf '%-16s ' "$(basename "$suite")"
  if ! python3 "$suite" | tail -1; then fail=1; fi
done

exit $fail
