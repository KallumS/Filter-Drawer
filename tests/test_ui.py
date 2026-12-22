"""The window, against the mocked gfx: Apple's HIG rules checked on every
state, then every tool, menu item, key, the library, the sliders, the
keyboard and the text size.

    python3 tests/test_ui.py
"""

import math

import check as C
from check import call, curve, set_curve
from gfx_mock import contrast, hexc, pick, menu_items
from eel import char_value


def ord(c):
    """A key as gfx_getchar gives it: 'a', or several characters as 'del'."""
    return int(char_value(c))


PALETTE = {
    "#FFF200", "#FFF42E", "#D1C600",          # accent, hover, held
    "#A9AFBA", "#C0C6CF", "#8F96A2",          # controls
    "#23272E", "#1A1D23", "#3A404A", "#14171C",
    "#DDE1E7", "#B0B6C0", "#8A919C",
    "#111419", "#1E2228", "#2A2F37", "#1B1F25", "#F2F4F7",
    "#FF9E96", "#6D7581",
}
DISABLED = (0x8A, 0x91, 0x9C)
CMD, SHIFT, ALT = 4, 8, 16
SR = 24000.0


def fresh(w=1040, h=640, mac=False):
    files = {}
    if mac:
        files["/System/Library/CoreServices/SystemVersion.plist"] = dict(nch=0, srate=0, data=[])
    fx = C.load(srate=SR, host={"files": files, "track": 3})
    g = fx.gfx
    g.w, g.h = w, h
    fx.vm["slider9"] = 1     # the fades have a suite of their own (test_look.py)
    g.frame(mouse=(0, 0), cap=0)
    return fx, fx.vm, g


def controls(vm):
    base = int(vm["CTL"])
    out = []
    for i in range(int(vm["ctl_n"])):
        e = [vm.mem[base + 6 * i + k] for k in range(6)]
        out.append(dict(id=int(e[0]), x=e[1], y=e[2], w=e[3], h=e[4], kind=int(e[5])))
    return out


def ctl(vm, cid):
    for c in controls(vm):
        if c["id"] == cid:
            return c
    raise AssertionError(f"control {cid} is not on screen")


def press(g, vm, cid):
    c = ctl(vm, cid)
    g.click((c["x"] + c["w"] / 2, c["y"] + c["h"] / 2))


def hig(fx, what):
    """Apple's HIG, as the family's windows keep it, on the frame just drawn."""
    vm, g = fx.vm, fx.gfx
    S = vm["S"]
    bad = []
    for op in g.ops:
        col = op[-1][:3]
        if hexc(col) not in PALETTE:
            bad.append(hexc(col))
    C.ok(not bad, f"{what}: every colour is the house scheme's {sorted(set(bad))[:5]}")
    low = []
    disabled = [c for c in controls(vm) if c["kind"] == 0]
    for t in g.texts:
        if not t["text"].strip():
            continue
        if t["bg"] is None:
            low.append((t["text"], "off screen"))
            continue
        # Apple exempts disabled text - only a disabled control's label
        if tuple(t["color"]) == DISABLED and any(
                c["x"] - 0.5 <= t["x"] and t["x"] + t["w"] <= c["x"] + c["w"] + 0.5 and
                c["y"] - 0.5 <= t["y"] and t["y"] + t["h"] <= c["y"] + c["h"] + 0.5 for c in disabled):
            continue
        r = contrast(t["color"], t["bg"])
        if r < 7:
            low.append((t["text"][:30], round(r, 2), hexc(t["color"]), hexc(t["bg"])))
    C.ok(not low, f"{what}: every line of text 7:1 on its ground {low[:3]}")
    out = [t["text"][:30] for t in g.texts
           if t["x"] < -0.5 or t["y"] < -0.5 or t["x"] + t["w"] > g.w + 0.5 or t["y"] + t["h"] > g.h + 0.5]
    C.ok(not out, f"{what}: no text runs off the window {out[:3]}")
    cs = controls(vm)
    tall = round(28 * S)
    short = [c["id"] for c in cs if c["h"] < tall - 0.5]
    C.ok(not short, f"{what}: every control {tall} px tall (28 points) {short[:5]}")
    off = [c["id"] for c in cs if c["x"] < 0 or c["y"] < 0 or c["x"] + c["w"] > g.w + 0.5 or c["y"] + c["h"] > g.h + 0.5]
    C.ok(not off, f"{what}: every control inside the window {off[:5]}")
    over = []
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            if a["x"] < b["x"] + b["w"] - 0.5 and b["x"] < a["x"] + a["w"] - 0.5 and \
               a["y"] < b["y"] + b["h"] - 0.5 and b["y"] < a["y"] + a["h"] - 0.5:
                over.append((a["id"], b["id"]))
    C.ok(not over, f"{what}: no control overlaps another {over[:3]}")
    # a button's label fits inside it
    narrow = []
    for c in cs:
        if c["kind"] in (1, 2, 0) and c["id"] < 1000:
            inside = [t for t in g.texts if c["x"] - 0.5 <= t["x"] and t["x"] + t["w"] <= c["x"] + c["w"] + 0.5
                      and c["y"] - 0.5 <= t["y"] and t["y"] + t["h"] <= c["y"] + c["h"] + 0.5]
            if not inside:
                narrow.append(c["id"])
    C.ok(not narrow, f"{what}: every button wide enough for its label {narrow[:5]}")
    # no line under a chosen button: the accent says it
    lined = []
    for c in cs:
        if c["kind"] == 2 and c["id"] < 400:
            bars = [op for op in g.ops if op[0] == "rect" and op[-1][:3] == (0x14, 0x17, 0x1C) and op[5]
                    and c["x"] <= op[1] and op[1] + op[3] <= c["x"] + c["w"] and c["y"] + c["h"] / 2 < op[2] < c["y"] + c["h"]]
            if bars:
                lined.append(c["id"])
    C.ok(not lined, f"{what}: no line under a chosen button {lined[:5]}")


N = 1024


def pt(f):
    return math.log(f / 20) / math.log(1000) * (N - 1)


def at(vm, f, db):
    """The screen point for f Hz at db dB."""
    S = vm["S"]
    x = vm["cvx"] + pt(f) * (vm["cvw"] - 1) / (N - 1)
    y = vm["cvy"] + round(6 * S) + (24 - db) / 84 * (vm["cvh"] - round(12 * S))
    return (x, y)


def cat(fx, f):
    """The curve at f Hz."""
    u = pt(f)
    i = int(u)
    c = curve(fx)
    return c[i] + (c[min(i + 1, N - 1)] - c[i]) * (u - i)


def msg(vm):
    return vm.getstr(vm.named_id("#msg"))


# --------------------------------------------------------------------------
# HIG on every state

fx, vm, g = fresh()
hig(fx, "First open, with the welcome")
C.ok(g.has("Dismiss"), "The welcome sits at the top with Dismiss")
C.ok([t for t in g.texts if t["text"].startswith("Draw the filter")][0]["y"] < 80, "The message is at the top")
g.click("Dismiss")
g.frame()
g.frame()
C.ok(not any(t["text"].startswith("Draw the filter") for t in g.texts), "Dismiss hides it")
hig(fx, "No message")

for tab in ("Mine", "Curves"):
    g.click(tab)
    g.frame()
    hig(fx, f"Library: {tab}")

names = [vm.getstr(int(vm["S_TOOL"]) + k) for k in range(10)]
for k, name in enumerate(names):
    g.click(name)
    g.frame(mouse=at(vm, 1000, 0))
    C.eq(int(vm["tool"]), k, f"Clicking {name} chooses it")
    hig(fx, f"Tool {name}")

g.click("Select")
vm["sel_a"], vm["sel_b"], vm["has_sel"] = 300, 500, 1
g.frame(mouse=at(vm, 1000, 0))
hig(fx, "A selection with handles")

g.click("Linear")
g.frame()
hig(fx, "Linear phase")
g.click("Bypass")
g.frame()
hig(fx, "Bypassed")
C.ok(any("Bypassed" in t["text"] for t in g.texts), "Bypassed: the status line says so")

fx, vm, g = fresh()
tone = [0.3 * math.sin(2 * math.pi * 300 * i / SR) + 0.1 * math.sin(2 * math.pi * 3000 * i / SR) for i in range(8192)]
fx.block(8192, [tone, tone])
g.frame(); g.frame()
C.eq(vm["spec_live"], 1.0, "Sound in: the spectrum shows")
hig(fx, "With the spectrum")
C.ok(any(op[0] == "rect" and op[-1][:3] == (0x2A, 0x2F, 0x37) for op in g.ops), "What comes in, filled in #2A2F37")
C.ok(any(op[0] == "line" and op[-1][:3] == (0x6D, 0x75, 0x81) for op in g.ops), "What goes out, a line in #6D7581")
g.click("Spectrum")
g.frame()
C.ok(not any(op[0] == "line" and op[-1][:3] == (0x6D, 0x75, 0x81) for op in g.ops), "Spectrum off hides both")

for size, label in ((1.25, "125%"), (1.5, "150%"), (2, "200%")):
    fx, vm, g = fresh()
    vm["ui_text"] = size
    g.frame()
    hig(fx, f"Text size {label}")
    C.eq(round(ctl(vm, 601)["h"]), round(28 * size), f"At {label} the buttons grow with the text")

for w, h in ((700, 480), (560, 420), (1040, 640)):
    for size in (1, 2):
        fx, vm, g = fresh(w, h)
        vm["ui_text"] = size
        g.frame()
        hig(fx, f"A window {w}x{h} at {int(size * 100)}%")
fx, vm, g = fresh(700, 480)
C.ok(not g.has("Library") and vm["stacked"] == 0, "A narrower window puts the library away")
fx, vm, g = fresh(560, 420)
C.ok(vm["stacked"] == 1 and ctl(vm, 100)["y"] > vm["cvy"] + vm["cvh"], "A narrow one puts the canvas on top, the tools under it")

fx, vm, g = fresh()
call(fx, "say", '"Something went wrong. Try again."', 1)
g.frame()
hig(fx, "A warning")
C.eq(tuple(g.find("Something went wrong. Try again.")[0]["color"]), (0xFF, 0x9E, 0x96), "A warning's text is the light red")

# tooltips: after a moment, wrapped, inside the window
fx, vm, g = fresh()
c = ctl(vm, 100 + 7)
for _ in range(20):
    g.frame(mouse=(c["x"] + 5, c["y"] + 5), cap=0)
C.ok(any(t["text"].startswith("Smudge (Shift+R)") for t in g.texts), "Hovering a tool shows its tooltip")
hig(fx, "A tooltip")
lib = ctl(vm, 400 + 1)
for _ in range(20):
    g.frame(mouse=(lib["x"] + lib["w"] - 2, lib["y"] + 3), cap=0)
C.ok(any(t["text"].startswith("Takes away everything under 100 Hz") for t in g.texts), "Hovering a curve shows what it does")
hig(fx, "A tooltip at the window's right edge")

# --------------------------------------------------------------------------
# The canvas: words under it, the grid, the dB down the side

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
g.frame(mouse=at(vm, 440, -6))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any(s.startswith("440 Hz (A4), −6.0 dB") for s in st), f"Over the canvas, the status line names the frequency, its note and the level {st[:1]}")
g.frame(mouse=at(vm, 2500, 6))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any(s.startswith("2.5 kHz (D#7), +6.0 dB") for s in st), f"in kHz above 1000 {st[:1]}")
g.frame(mouse=(0, 0))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any(s.startswith("Natural phase: 11 ms of delay") for s in st), f"Elsewhere, it says the delay {st[:1]}")
for lab in ("20 Hz", "100", "1k", "10k", "+24", "0", "−60"):
    C.ok(g.has(lab), f"The scales show {lab}")
yellow = [op for op in g.ops if op[0] == "line" and op[-1][:3] == (0xFF, 0xF2, 0x00) and vm["cvx"] <= op[1] < vm["cvx"] + vm["cvw"]]
C.ok(len(yellow) >= vm["cvw"], f"The curve is drawn in the accent, two pixels thick, right across ({len(yellow)} lines)")
y0 = at(vm, 1000, 0)[1]
C.ok(all(abs(op[2] - y0) <= 1.5 for op in yellow), "on the 0 dB line while it is flat")
C.ok(g.find("1k")[0]["y"] < vm["cvy"] and g.find("−60")[0]["x"] < vm["cvx"], "frequencies over the canvas, dB beside it")

# --------------------------------------------------------------------------
# Tools on the canvas

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
g.click("Pencil")
vm["design_req"] = 0
g.drag(at(vm, 100, -12), at(vm, 1000, 12), steps=12)
C.near(cat(fx, 316), 0, 1.0, "Pencil drawn across: the middle of the stroke")
C.near(cat(fx, 150), -12 + 24 * (pt(150) - pt(100)) / (pt(1000) - pt(100)), 1.0, "Pencil: under the pointer's path")
C.eq(cat(fx, 50), 0.0, "Pencil: nothing before the stroke")
C.eq(vm.getstr(call(fx, "undo_name")), "Pencil", "A stroke is one step: Pencil")
C.eq(int(vm["hist_n"]), 2, "one step for the whole stroke")
C.eq(vm["design_req"], 1.0, "and the filter is made again")

g.frame(keys=[26], cap=CMD)
g.frame(cap=0)
C.eq(max(abs(v) for v in curve(fx)), 0.0, "Ctrl+Z undoes the stroke")
g.frame(keys=[26], cap=CMD | SHIFT)
g.frame(cap=0)
C.ok(max(abs(v) for v in curve(fx)) > 10, "Ctrl+Shift+Z redoes it")
g.frame(keys=[26], cap=CMD)
g.frame(keys=[25], cap=CMD)
g.frame(cap=0)
C.ok(max(abs(v) for v in curve(fx)) > 10, "Ctrl+Y redoes too")

set_curve(fx, [0.0] * N)
g.click("Line")
g.drag(at(vm, 100, -24), at(vm, 10000, 24), steps=5)
C.near(cat(fx, 1000), 0, 0.6, "Line: straight through the middle (in octaves)")
C.near(cat(fx, 100), -24, 0.6, "Line: from where it starts")
C.near(cat(fx, 20), 0, 1e-9, "nothing outside it")
C.eq(vm.getstr(call(fx, "undo_name")), "Line", "Line is one step")

set_curve(fx, [0.0] * N)
g.click("Brush")
vm["bstrength"] = 100
g.drag(at(vm, 800, 12), at(vm, 1200, 12), steps=10)
C.ok(cat(fx, 1000) > 10, "Brush paints toward the pointer")
C.eq(cat(fx, 100), 0.0, "Brush: nothing far from it")

set_curve(fx, [-12.0] * N)
g.click("Eraser")
g.drag(at(vm, 800, -30), at(vm, 1200, -30), steps=10)
C.ok(abs(cat(fx, 1000)) < 1 and cat(fx, 100) == -12, "Eraser paints back toward 0 dB where it goes")

for name, test in (("Boost", lambda a, b: a > b), ("Cut", lambda a, b: a < b)):
    set_curve(fx, [-6.0] * N)
    g.click(name)
    g.drag(at(vm, 1000, 0), at(vm, 1050, 0), steps=6)
    C.ok(test(cat(fx, 1020), -6) and cat(fx, 100) == -6, f"{name} under the brush")

set_curve(fx, [12.0 if i % 2 else -12.0 for i in range(N)])
g.click("Smooth")
g.drag(at(vm, 900, 0), at(vm, 1100, 0), steps=8)
C.ok(abs(curve(fx)[round(pt(1000))]) < 4, "Smooth calms the curve under the brush")

set_curve(fx, [0.0] * N)
g.click("Smudge")
g.drag(at(vm, 1000, 0), at(vm, 1000, 12), steps=8)
C.ok(cat(fx, 1000) > 4, "Smudge drags the curve up with the pointer")

# Select, its handles, and Move
fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
set_curve(fx, lambda f: 12 if 400 <= f < 800 else 0)
call(fx, "hist_reset", '"Open"')
g.click("Select")
g.drag(at(vm, 400, -40), at(vm, 800, -40), steps=5)
C.ok(vm["has_sel"] == 1 and abs(vm["sel_a"] - pt(400)) < 3 and abs(vm["sel_b"] - pt(800)) < 3, "Select: drag across to choose a range of frequencies")
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
g.frame(mouse=(0, 0))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any("Selected: 400 Hz to 79" in s for s in st), f"The status line says what is selected {st[:1]}")
g.frame()
hx, hy = vm["h_rx"], vm["h_ry"]
g.drag((hx, hy), at(vm, 1600, 0), steps=6)
C.near(cat(fx, 1500), 12, 1e-6, "The right handle spreads the selection: the boost now reaches 1.6 kHz")
C.near(vm["sel_b"], pt(1600), 3, "and the selection with it")
C.eq(vm.getstr(call(fx, "undo_name")), "Spread", "one step: Spread")
g.frame()
tx, ty = vm["h_tx"], vm["h_ty"]
g.drag((tx, ty), (tx, at(vm, 1000, 6)[1]), steps=4)
C.near(cat(fx, 600), 6, 0.3, "Dragging the top handle down to +6 dB makes it shallower")
C.eq(vm.getstr(call(fx, "undo_name")), "Change Depth", "one step: Change Depth")
g.frame(keys=[26], cap=CMD)
g.frame(keys=[26], cap=CMD)
g.frame(cap=0)
C.near(cat(fx, 1500), 0, 1e-9, "Undo twice: back as it was")
g.click(at(vm, 100, 20))
C.eq(int(vm["has_sel"]), 0, "A click without a drag clears the selection")

g.click("Move")
g.drag(at(vm, 600, 0), at(vm, 1200, -6), steps=5)
C.near(cat(fx, 1200), 6, 0.5, "Move with nothing selected moves the whole curve: up an octave, down 6 dB")
g.frame(keys=[26], cap=CMD)
vm["sel_a"], vm["sel_b"], vm["has_sel"] = pt(400), pt(800), 1
g.drag(at(vm, 560, 0), at(vm, 2240, 0), steps=5)
C.near(vm["sel_a"], pt(1600), 2, "Move drags the selection two octaves up")
C.near(cat(fx, 2000), 12, 1e-6, "with its boost")
C.near(cat(fx, 500), 0, 1e-6, "leaving flat behind")

# Esc during a stroke puts it back
fx, vm, g = fresh()
call(fx, "hist_reset", '"Open"')
g.frame()
g.click("Pencil")
p0, p1 = at(vm, 200, 12), at(vm, 800, 12)
g.frame(mouse=p0, cap=0)
g.frame(mouse=p0, cap=1)
g.frame(mouse=p1, cap=1)
g.frame(mouse=p1, cap=1, keys=[27])
g.frame(mouse=p1, cap=0)
C.eq(max(abs(v) for v in curve(fx)), 0.0, "Esc during a stroke puts the curve back")

# --------------------------------------------------------------------------
# Keys

fx, vm, g = fresh()
for key, want in (("v", 0), ("m", 1), ("n", 2), ("b", 3), ("u", 4), ("e", 5), ("r", 6), ("o", 8)):
    g.frame(keys=[ord(key)])
    C.eq(int(vm["tool"]), want, f"Key {key.upper()} chooses {names[want]}")
g.frame(keys=[ord("r"), ord("R")])
C.eq(int(vm["tool"]), 7, "Shift+R: Smooth to Smudge")
g.frame(keys=[ord("R")])
C.eq(int(vm["tool"]), 6, "and back to Smooth")
g.frame(keys=[ord("o"), ord("O")])
C.eq(int(vm["tool"]), 9, "Shift+O: Boost to Cut")
g.frame(keys=[ord("b"), ord("B")])
C.eq(int(vm["tool"]), 2, "Shift+B: Brush to Pencil")
vm["bsize"] = 40
g.frame(keys=[ord("]")])
C.eq(vm["bsize"], 50.0, "] makes the brush bigger")
g.frame(keys=[ord("["), ord("[")])
C.eq(vm["bsize"], 32.0, "[ smaller")
g.frame(keys=[ord("3")])
C.eq(vm["bstrength"], 30.0, "3: strength 30%")
g.frame(keys=[ord("0")])
C.eq(vm["bstrength"], 100.0, "0: strength 100%")

call(fx, "lib_load", 1)
before = curve(fx)
g.frame(keys=[9], cap=CMD)
g.frame(cap=0)
C.ok(curve(fx)[200] == -before[200] and before[200] < -5, "Ctrl+I turns it upside down")
C.ok(vm["nav_on"] == 0, "and does not move the focus")
g.frame(keys=[1], cap=CMD)
C.eq((int(vm["has_sel"]), vm["sel_b"]), (1, 1024.0), "Ctrl+A selects everything")
g.frame(keys=[4], cap=CMD)
C.eq(int(vm["has_sel"]), 0, "Ctrl+D deselects")
vm["sel_a"], vm["sel_b"], vm["has_sel"] = 100, 300, 1
g.frame(keys=[3], cap=CMD)
C.eq(int(vm["clen"]), 200, "Ctrl+C copies the selection")
vm["sel_a"], vm["sel_b"] = 600, 800
g.frame(keys=[22], cap=CMD)
C.ok(curve(fx)[700] == curve(fx)[200], "Ctrl+V pastes it into the selection")
g.frame(keys=[ord("del")], cap=0)
C.ok(all(v == 0 for v in curve(fx)[600:800]), "Delete flattens the selection")
vm["has_sel"] = 0
b4 = curve(fx)
g.frame(keys=[ord("del")], cap=0)
C.ok(curve(fx) == b4, "With nothing selected, Delete does nothing")
g.frame(keys=[14], cap=CMD)
C.ok(all(v == 0 for v in curve(fx)), "Ctrl+N resets to flat")
vm["design_req"] = 0
g.frame(keys=[ord(" ")], cap=0)
C.eq(vm["slider6"], 1.0, "Space: Bypass")
C.eq(vm["design_req"], 1.0, "which REAPER hears through the filter, without a jump")
g.frame(keys=[ord(" ")], cap=0)
C.eq(vm["slider6"], 0.0, "Space again: the filter back")

# Esc: the focus, then a drag, then the selection, then the message
fx, vm, g = fresh()
vm["has_sel"], vm["sel_a"], vm["sel_b"] = 1, 100, 200
g.frame(keys=[9])
C.ok(vm["ui_focus"] >= 0 and vm["nav_on"] == 1, "Tab takes the focus")
g.frame(keys=[27])
C.ok(vm["ui_focus"] == -1 and vm["has_sel"] == 1, "Esc lets go of the focus first")
g.frame(keys=[27])
C.ok(vm["has_sel"] == 0 and vm["msg_on"] == 1, "then the selection")
g.frame(keys=[27])
C.eq(vm["msg_on"], 0.0, "then the message")

# Tab round every control, the ring, Return
fx, vm, g = fresh()
ids = [c["id"] for c in controls(vm)]
seen = []
for _ in range(len(ids)):
    g.frame(keys=[9])
    seen.append(int(vm["ui_focus"]))
C.eq(sorted(set(seen)), sorted(set(ids)), "Tab reaches every control")
g.frame(keys=[9], cap=SHIFT)
C.eq(int(vm["ui_focus"]), seen[-2], "Shift+Tab goes back")
for _ in range(300):
    if int(vm["ui_focus"]) == 100 + 9:
        break
    g.frame(keys=[9])
g.frame()
c = ctl(vm, 109)
ring = [op for op in g.ops if op[0] == "rect" and not op[5] and op[-1][:3] == (0xF2, 0xF4, 0xF7) and op[1] < c["x"]]
C.ok(ring, "The focus ring is the near-white, not the accent")
g.frame(keys=[13])
C.eq(int(vm["tool"]), 9, "Return presses the focused button: Cut")
for _ in range(300):
    if int(vm["ui_focus"]) == 210:
        break
    g.frame(keys=[9])
a = vm["slider1"]
vm["design_req"] = 0
g.frame(keys=[ord("left")])
C.ok(vm["slider1"] < a and vm["design_req"] == 1, "Left moves the focused slider down, and the filter follows")

# text size keys
fx, vm, g = fresh()
g.frame(keys=[ord("=")], cap=CMD)
C.eq(vm["ui_text"], 1.25, "Ctrl+= bigger text")
g.frame(keys=[ord("=")], cap=CMD)
g.frame(keys=[ord("=")], cap=CMD)
g.frame(keys=[ord("=")], cap=CMD)
C.eq(vm["ui_text"], 2.0, "up to 200%")
g.frame(keys=[ord("-")], cap=CMD)
C.eq(vm["ui_text"], 1.5, "Ctrl+- smaller")
g.frame(keys=[ord("0")], cap=CMD)
C.eq(vm["ui_text"], 1.0, "Ctrl+0: 100%")

# --------------------------------------------------------------------------
# The sliders in the window are REAPER's

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
c = ctl(vm, 210)
vm["design_req"] = 0
g.drag((c["x"] + c["w"] / 2, c["y"] + 10), (c["x"] + c["w"] * 0.25, c["y"] + 10), steps=3)
C.near(vm["slider1"], 50, 1, "Dragging Amount sets REAPER's slider")
C.eq(vm["design_req"], 1.0, "and the filter follows")
p = (c["x"] + 5, c["y"] + 10)
g.frame(mouse=p, cap=0); g.frame(mouse=p, cap=1); g.frame(mouse=p, cap=0); g.frame(mouse=p, cap=1); g.frame(mouse=p, cap=0)
C.eq(vm["slider1"], 100.0, "A double-click puts it back to 100%")
c = ctl(vm, 211)
g.click((c["x"] + c["w"] * 0.75, c["y"] + 10))
C.near(vm["slider2"], 24, 0.5, "Shift: semitones")
C.ok(g.has("+24.0 st") or any(t["text"].startswith("+2") for t in g.texts), "and says so")
g.click("Linear")
C.eq(vm["slider5"], 1.0, "Linear sets Phase")
g.frame(mouse=(0, 0))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any(s.startswith("Linear phase: 96 ms of delay") for s in st), f"and the status line gives its delay {st[:1]}")
for label, q, ms in (("Highest", 2, 352), ("High", 1, 181)):
    vm["design_req"] = 0
    g.click(label)
    g.frame(mouse=(0, 0))
    C.eq(vm["slider7"], float(q), f"{label} sets REAPER's Quality slider")
    C.eq(vm["design_req"], 1.0, "and the filter is made again")
    C.ok(ctl(vm, 605 + q)["kind"] == 2 and ctl(vm, 605)["kind"] == 1, f"{label} is shown chosen, Normal not")
    st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
    C.ok(any(s.startswith(f"Linear phase: {ms} ms of delay") for s in st), f"Linear at {label}: {ms} ms of delay, said at once {st[:1]}")
    hig(fx, f"Quality {label}")
g.click("Normal")
C.eq(vm["slider7"], 0.0, "Normal")
g.click("Natural")
C.eq(vm["slider5"], 0.0, "Natural")
g.click("Highest")
g.frame(mouse=(0, 0))
st = [t["text"] for t in g.texts if t["y"] > vm["cvy"] + vm["cvh"]]
C.ok(any(s.startswith("Natural phase: 11 ms of delay") for s in st), f"Natural at Highest: still 11 ms {st[:1]}")
c = ctl(vm, 606)
for _ in range(20):
    g.frame(mouse=(c["x"] + 5, c["y"] + 5), cap=0)
C.ok(any(t["text"].startswith("High quality: a filter twice as long") for t in g.texts), "High's tooltip says what it does")

# --------------------------------------------------------------------------
# Menus

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()


def menu(name, item):
    g.menu_answer = pick(item)
    g.click(name)
    g.menu_answer = None
    g.frame(cap=0)


def shown(name):
    g.menu_answer = lambda s: 0
    g.click(name)
    g.menu_answer = None
    return menu_items(g.menus[-1][0])


for m in ("File", "Edit", "Transform", "Shape", "View"):
    items = shown(m)
    C.ok(items, f"{m} opens its menu")
    labels = [x[1] for x in items]
    C.ok(all(lab[:1].isupper() or lab[:1].isdigit() for lab in labels), f"{m}: every item starts with a capital {labels[:3]}")

edit = shown("Edit")
C.ok(any(x[1] == "Undo" and x[2] for x in edit), "Edit: Undo greyed with nothing to undo")
C.ok(any(x[1] == "Paste" and x[2] for x in edit), "Paste greyed with nothing copied")
C.ok("\tCtrl+Z" in g.menus[-1][0], "Shortcuts after a tab, Ctrl on Windows")
fxm, vmm, gm = fresh(mac=True)
gm.menu_answer = lambda s: 0
gm.click("Edit")
C.ok("\tCmd+Z" in gm.menus[-1][0], "and Cmd on a Mac")

call(fx, "lib_load", 1)
call(fx, "hist_reset", '"Open"')
lowcut = curve(fx)


def fresh_lowcut():
    set_curve(fx, lowcut)
    vm["has_sel"] = 0


for item, check in (
    ("Upside Down (Boosts Become Cuts)", lambda: cat(fx, 30) == 24 and cat(fx, 60) > 15),
    ("Reverse (Lows Become Highs)", lambda: cat(fx, 15000) < -30 and abs(cat(fx, 30)) < 0.1),
    ("Up an Octave", lambda: abs(cat(fx, 200) + 3) < 0.2),
    ("Down an Octave", lambda: abs(cat(fx, 50) + 3) < 0.2),
    ("Deeper (Twice as Much)", lambda: abs(cat(fx, 100) + 6) < 0.1),
    ("Shallower (Half as Much)", lambda: abs(cat(fx, 100) + 1.5) < 0.1),
    ("Up 3 dB", lambda: abs(cat(fx, 1000) - 3) < 1e-6),
    ("Down 3 dB", lambda: abs(cat(fx, 1000) + 3) < 1e-6),
    ("Center on 0 dB", lambda: abs(sum(curve(fx)) / N) < 1e-6),
):
    fresh_lowcut()
    menu("Transform", item)
    C.ok(check(), f"Transform > {item}")
    C.ok(vm.getstr(call(fx, "undo_name")) in item, f"is one step, named ({vm.getstr(call(fx, 'undo_name'))})")

for item, check in (
    ("Smooth", lambda: cat(fx, 100) < -3.2),
    ("Roughen", lambda: max(abs(v) for v in curve(fx)[700:]) > 0.5),
    ("Steps (Thirds of an Octave)", lambda: len(set(curve(fx))) <= 31),
    ("Ripple", lambda: max(curve(fx)[700:]) > 3.9),
    ("Only Boosts", lambda: min(curve(fx)) == 0),
):
    fresh_lowcut()
    menu("Shape", item)
    C.ok(check(), f"Shape > {item}")
fresh_lowcut()
call(fx, "op_ripple", 0, N)
menu("Shape", "Only Cuts")
C.ok(max(curve(fx)) == 0, "Shape > Only Cuts")

fresh_lowcut()
vm["sel_a"], vm["sel_b"], vm["has_sel"] = pt(1000), pt(2000), 1
menu("Transform", "Up 3 dB")
C.ok(abs(cat(fx, 1400) - 3) < 1e-6 and abs(cat(fx, 5000)) < 1e-6, "A menu item works on the selection only")
menu("Edit", "Copy")
vm["sel_a"], vm["sel_b"] = pt(5000), pt(10000)
menu("Edit", "Paste")
C.near(cat(fx, 7000), 3, 1e-6, "Edit > Copy and Paste")
menu("Edit", "Flatten")
C.near(cat(fx, 7000), 0, 1e-6, "Edit > Flatten")
menu("Edit", "Deselect")
C.eq(int(vm["has_sel"]), 0, "Edit > Deselect")
menu("Edit", "Select All")
C.eq(int(vm["has_sel"]), 1, "Edit > Select All")
edit = shown("Edit")
undo = [x for x in edit if x[1].startswith("Undo ")]
C.ok(undo and undo[0][1] == "Undo Flatten" and not undo[0][2], f"Edit > Undo names the last step {undo[:1]}")
menu("Edit", "Undo Flatten")
C.near(cat(fx, 7000), 3, 1e-6, "and undoes it")
menu("Edit", "Redo Flatten")
C.near(cat(fx, 7000), 0, 1e-6, "Redo")
menu("File", "Reset to Flat")
C.ok(all(v == 0 for v in curve(fx)), "File > Reset to Flat")
menu("View", "Show Spectrum")
C.eq(vm["show_spec"], 0.0, "View > Show Spectrum turns it off")
C.ok(any(x[1] == "Show Spectrum" and not x[3] for x in shown("View")), "and its tick goes")
menu("View", "150%")
C.eq(vm["ui_text"], 1.5, "View > Text Size > 150%")
C.ok(any(x[1] == "150%" and x[3] for x in shown("View")), "ticked")
menu("View", "100%")
fresh_lowcut()
vm["sel_a"], vm["sel_b"], vm["has_sel"] = 0, 0, 0
call(fx, "op_copy", 0, 0)
vm["clen"] = 0
call(fx, "do_action", vm["A_PASTE"])
C.ok(msg(vm).startswith("Nothing has been copied yet."), "Paste with nothing copied says what to do")

# --------------------------------------------------------------------------
# The library

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
lnames = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
for k, name in enumerate(lnames):
    c = ctl(vm, 400 + k) if any(x["id"] == 400 + k for x in controls(vm)) else None
    if c is None:
        lib = [x for x in controls(vm) if 400 <= x["id"] < 416][0]
        g.frame(mouse=(lib["x"] + 5, lib["y"] + 5), wheel=-120 * 10)
        g.frame()
        c = ctl(vm, 400 + k)
    g.click((c["x"] + 5, c["y"] + 5))
    call(fx, "lib_load", k)
    want = curve(fx)
    C.eq(vm.getstr(call(fx, "undo_name")), "Load " + name, f"Clicking {name} loads it, one step")
    C.eq(int(vm["lib_last"]), k, f"and marks it chosen")
g.frame()
C.eq(ctl(vm, 415)["kind"], 2, "The chosen curve is marked")

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
call(fx, "lib_load", 9)
g.click("Mine")
C.ok(g.has("Empty") and g.has("Keep Current Curve"), "Mine starts empty, with Keep Current Curve")
g.click("Keep Current Curve")
g.frame()
C.ok(g.has("Curve 1") and msg(vm) == "Kept as Curve 1 in Mine.", "Keep: Curve 1, and it says so")
tel = curve(fx)
call(fx, "lib_load", 0)
g.click("Curve 1")
C.ok(curve(fx) == tel, "Clicking it loads it")
for k in range(7):
    call(fx, "do_action", vm["A_KEEP"])
call(fx, "do_action", vm["A_KEEP"])
g.frame()
C.ok(msg(vm).startswith("Your library is full."), "A ninth: the library is full, and what to do")
C.eq(vm["msg_warn"], 1.0, "as a warning")
g.menu_answer = pick("Remove from Library")
c = ctl(vm, 400 + 16 + 2)
g.click((c["x"] + 5, c["y"] + 5), right=True)
g.menu_answer = None
g.frame()
C.eq(vm.mem[int(vm["USERUSED"]) + 2], 0.0, "Right-click > Remove from Library")
set_curve(fx, [4.0] * N)
g.menu_answer = pick("Replace with Current Curve")
c = ctl(vm, 400 + 16 + 0)
g.click((c["x"] + 5, c["y"] + 5), right=True)
g.menu_answer = None
C.eq(vm.mem[int(vm["USER"]) + 10], 4.0, "Right-click > Replace with Current Curve")

# --------------------------------------------------------------------------
# Words

fx, vm, g = fresh()
texts = [vm.getstr(int(vm["S_TOOLHINT"]) + k) for k in range(10)] + \
        [vm.getstr(int(vm["S_LIBHINT"]) + k) for k in range(16)] + [msg(vm)]
C.ok(all(t.endswith(".") for t in texts), "Hints and messages are sentences, with full stops")
C.ok(not any("'" in t or '"' in t or "..." in t or " - " in t for t in texts),
     "Curly quotes and apostrophes, an em dash, one-character ellipses")

C.done()
