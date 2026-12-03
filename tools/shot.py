"""Screenshots of the window, drawn by the test mock (Liberation Sans for
Arial), for the README and for looking at a change.

    python3 tools/shot.py docs/images
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tests"))
import numpy as np  # noqa: E402
import check as C  # noqa: E402
from check import call  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(out, exist_ok=True)
SR = 48000.0


def music(fx, n=16384):
    """Something to see in the spectrum: a bass note, a chord and a hiss."""
    rng = np.random.default_rng(3)
    t = np.arange(n) / SR
    x = 0.25 * np.sin(2 * np.pi * 55 * t)
    for f in (220, 277.2, 329.6, 440):
        for h in range(1, 12):
            x += 0.05 / h * np.sin(2 * np.pi * f * h * t)
    noise = np.cumsum(rng.normal(0, 1, n))
    noise = np.diff(noise, prepend=0) * 0.02 + 0.002 * noise / max(1, np.max(np.abs(noise)))
    x += noise
    x = list(x)
    fx.block(n, [x, x])


def shot(name, setup, w=1040, h=640, scale=2):
    fx = C.load(srate=SR, host={"files": {}, "track": 0})
    g = fx.gfx
    g.w, g.h = w * scale, h * scale
    fx.vm["ui_text"] = scale
    g.frame(mouse=(0, 0), cap=0)
    setup(fx, fx.vm, g)
    g.save(os.path.join(out, name))
    print(os.path.join(out, name))


def settle(fx):
    vm = fx.vm
    for _ in range(100):
        fx.block(64)
        if not vm["design_req"] and not vm["xf_on"]:
            break


def welcome(fx, vm, g):
    call(fx, "lib_load", 8)
    vm["lib_last"] = 8
    settle(fx)
    music(fx)
    g.frame(); g.frame()


def drawing(fx, vm, g):
    g.click("Dismiss")
    g.frame()
    call(fx, "lib_load", 11)
    vm["lib_last"] = 11
    g.click("Brush")
    settle(fx)
    music(fx)
    g.frame()
    S = vm["S"]
    x = vm["cvx"] + math.log(3000 / 20) / math.log(1000) * (vm["cvw"] - 1)
    y = vm["cvy"] + 6 * S + (24 - 6) / 84 * (vm["cvh"] - 12 * S)
    g.frame(mouse=(x, y), cap=0)
    g.frame(mouse=(x, y), cap=0)


def select(fx, vm, g):
    g.click("Dismiss")
    g.frame()
    call(fx, "lib_load", 14)
    vm["lib_last"] = 14
    g.click("Select")
    vm["sel_a"], vm["sel_b"], vm["has_sel"] = 103, 470, 1
    settle(fx)
    music(fx)
    g.frame(mouse=(0, 0), cap=0)
    g.frame(mouse=(0, 0), cap=0)


shot("filter-drawer.png", welcome)
shot("filter-drawer-brush.png", drawing)
shot("filter-drawer-select.png", select)
