"""The few lines every suite shares: counting checks and failures, and
saying how it went. Imported by each test, so each still runs on its own:

    python3 tests/test_curve.py

FILTER_DRAWER_SAY=1 prints passing checks too, with their numbers.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSFX_PATH = os.path.join(ROOT, "effects", "Filter Drawer.jsfx")
sys.path.insert(0, HERE)

SAY = os.environ.get("FILTER_DRAWER_SAY")
failures = 0
checks = 0


def ok(cond, what):
    global failures, checks
    checks += 1
    if not cond:
        failures += 1
        print("FAIL  " + what)
    elif SAY:
        print("ok    " + what)
    return bool(cond)


def eq(got, want, what):
    global failures, checks
    checks += 1
    if got != want:
        failures += 1
        print(f"FAIL  {what}\n        got  {got!r}\n        want {want!r}")
        return False
    if SAY:
        print(f"ok    {what}: {got!r}")
    return True


def near(got, want, tol, what):
    global failures, checks
    checks += 1
    if not abs(got - want) <= tol:  # so a NaN fails
        failures += 1
        print(f"FAIL  {what}\n        got  {got!r}\n        want {want!r} (within {tol})")
        return False
    if SAY:
        print(f"ok    {what}: {got!r}")
    return True


def done():
    if failures:
        print(f"{failures} of {checks} checks failed")
        sys.exit(1)
    print(f"{checks} checks passed")


def load(**kw):
    from eel import JSFX
    fx = JSFX(JSFX_PATH, **kw)
    fx.init()
    return fx


def curve(fx):
    vm = fx.vm
    a = int(vm["CURVE"])
    return list(vm.mem[a:a + int(vm["NPTS"])])


def set_curve(fx, values):
    """The curve, from NPTS values or a function of the frequency in Hz."""
    vm = fx.vm
    a, n = int(vm["CURVE"]), int(vm["NPTS"])
    if callable(values):
        values = [values(20 * 1000 ** (i / (n - 1))) for i in range(n)]
    for i, v in enumerate(values):
        vm.mem[a + i] = v
    vm["design_req"] = 1


def call(fx, name, *args):
    """Calls one of the scripts' functions by name."""
    from eel import Parser, lex
    src = f"{name}({', '.join(repr(float(a)) if not isinstance(a, str) else a for a in args)})"
    f = fx.vm.run_src(src, "call")
    fx.section = "gfx"
    try:
        return f()
    finally:
        fx.section = None
