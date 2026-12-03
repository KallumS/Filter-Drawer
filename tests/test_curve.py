"""The curve: every edit and brush by what it promises, the history, every
library entry, thumbnails.

    python3 tests/test_curve.py
"""

import math

import check as C
from check import call, curve, set_curve

fx = C.load(srate=24000.0)
vm = fx.vm
N = int(vm["NPTS"])
PO = (N - 1) / math.log2(1000)       # points an octave


def pt(f):
    """The point for f Hz."""
    return math.log(f / 20) / math.log(1000) * (N - 1)


def at(f):
    """The curve at f Hz."""
    u = pt(f)
    i = int(u)
    c = curve(fx)
    return c[i] if i >= N - 1 else c[i] + (c[i + 1] - c[i]) * (u - i)


def ramp():
    """-30 dB at the bottom to +18 at the top: every point different."""
    set_curve(fx, [-30 + 48 * i / (N - 1) for i in range(N)])


# --------------------------------------------------------------------------
# Points and frequencies

C.eq(int(vm["NPTS"]), 1024, "1024 points")
C.near(call(fx, "pt_freq", 0), 20, 1e-9, "The first point is 20 Hz")
C.near(call(fx, "pt_freq", N - 1), 20000, 1e-6, "The last is 20 kHz")
C.near(call(fx, "pt_freq", call(fx, "freq_pt", 440)), 440, 1e-9, "freq_pt and pt_freq undo each other")
C.near(call(fx, "per_oct"), PO, 1e-9, "About 102.65 points an octave")
C.near(call(fx, "pt_freq", call(fx, "freq_pt", 1000) + call(fx, "per_oct")), 2000, 1e-6, "An octave of points doubles the frequency")
ramp()
C.near(call(fx, "curve_at", -5), -30, 1e-9, "Below 20 Hz the curve holds its first value")
C.near(call(fx, "curve_at", N + 5), 18, 1e-9, "Above 20 kHz its last")
C.near(call(fx, "curve_at", 10.5), (curve(fx)[10] + curve(fx)[11]) / 2, 1e-9, "Between points it is a straight line")

# --------------------------------------------------------------------------
# Edits

vm["design_req"] = 0
call(fx, "op_flat", 0, N)
C.ok(all(v == 0 for v in curve(fx)), "Flatten: 0 dB everywhere")
C.eq(vm["design_req"], 1.0, "Every edit asks for the filter to be made again")

ramp()
call(fx, "op_set", 0, N, 99)
C.eq(max(curve(fx)), 24.0, "Nothing goes above +24 dB")
call(fx, "op_set", 0, N, -99)
C.eq(min(curve(fx)), -60.0, "Nothing below -60 dB")

ramp()
before = curve(fx)
call(fx, "op_invert", 100, 200)
c = curve(fx)
C.ok(c[150] == -before[150] and c[50] == before[50], "Upside Down: boosts become cuts, only in the range")

ramp()
call(fx, "op_reverse", 0, N)
c = curve(fx)
C.ok(abs(c[0] - 18) < 1e-9 and abs(c[N - 1] + 30) < 1e-9, "Reverse: lows become highs")

set_curve(fx, [6.0] * N)
call(fx, "op_scale", 0, N, 2)
C.ok(all(v == 12 for v in curve(fx)), "Deeper: twice as many dB")
call(fx, "op_scale", 0, N, 0.25)
C.ok(all(v == 3 for v in curve(fx)), "Shallower")
call(fx, "op_offset", 0, N, -3)
C.ok(all(v == 0 for v in curve(fx)), "Down 3 dB")

ramp()
call(fx, "op_center", 0, N)
C.near(sum(curve(fx)) / N, 0, 1e-9, "Center on 0 dB: the average is 0")
C.near(curve(fx)[N - 1] - curve(fx)[0], 48, 1e-9, "and the shape is kept")

set_curve(fx, [6.0 if i % 2 else -6.0 for i in range(N)])
call(fx, "op_only_cuts", 0, N)
C.ok(max(curve(fx)) == 0 and min(curve(fx)) == -6, "Only Cuts: the boosts go, the cuts stay")
set_curve(fx, [6.0 if i % 2 else -6.0 for i in range(N)])
call(fx, "op_only_boosts", 0, N)
C.ok(min(curve(fx)) == 0 and max(curve(fx)) == 6, "Only Boosts")

# Up an Octave: what was at 1 kHz is now at 2 kHz
set_curve(fx, lambda f: 12 * math.exp(-(math.log2(f / 1000) / 0.1) ** 2))
call(fx, "op_shift", 0, N, PO)
C.near(at(2000), 12, 0.3, "Up an Octave: the bump at 1 kHz is at 2 kHz")
C.near(at(1000), 0, 0.1, "and has left 1 kHz")
call(fx, "op_shift", 0, N, -2 * PO)
C.near(at(500), 12, 0.3, "Down an Octave twice from there: at 500 Hz")
ramp()
call(fx, "op_shift", 0, N, 50)
C.ok(all(abs(v + 30) < 1e-9 for v in curve(fx)[:50]), "The open edge holds the nearest value")

set_curve(fx, [12.0 if i % 2 else -12.0 for i in range(N)])
call(fx, "op_smooth", 200, 400)
c = curve(fx)
C.ok(max(abs(v) for v in c[220:380]) < 1.5, "Smooth calms a jagged curve")
C.eq(c[100], -12.0, "only in the range")
set_curve(fx, [12.0 if i == 500 else 0.0 for i in range(N)])
call(fx, "op_smooth", 0, N)
r = int(PO / 6)
C.ok(curve(fx)[500 + r + 5] > 0, "Smooth runs twice: a spike spreads twice the third of an octave")
C.eq(curve(fx)[500 + 2 * r + 1], 0.0, "and no further")

set_curve(fx, [0.0] * N)
call(fx, "op_roughen", 0, N)
c = curve(fx)
C.ok(max(abs(v) for v in c) <= 3.0001 and max(abs(v) for v in c) > 1.5, "Roughen: up to 3 dB either way")
cell = max(1, int(PO / 20))
C.ok(all(c[i] == c[i - (i % cell)] for i in range(N)), "in steps of a twentieth of an octave")

ramp()
call(fx, "op_steps", 0, N)
c = curve(fx)
third = PO / 3
C.ok(all(c[i] == c[i + 1] for i in range(N - 1) if math.floor(i / third) == math.floor((i + 1) / third)),
     "Steps: one level in each third of an octave")
C.eq(len(set(round(v, 6) for v in c)), math.floor((N - 1) / third) + 1, "a step for every third")
C.near(sum(c) / N, sum(-30 + 48 * i / (N - 1) for i in range(N)) / N, 0.5, "each at the average of its third")

set_curve(fx, [0.0] * N)
call(fx, "op_ripple", 0, N)
c = curve(fx)
C.near(max(c), 4, 0.01, "Ripple: 4 dB up")
C.near(min(c), -4, 0.01, "and down")
C.near(c[int(round(PO / 8))], 4, 0.05, "twice an octave: the first top an eighth of an octave in")

# The right handle: spread wider, squeeze narrower
set_curve(fx, lambda f: 12 if 400 <= f < 800 else 0)
a, b = round(pt(400)), round(pt(800))
e = call(fx, "op_resize", a, b, 2 * (b - a))
C.eq(int(e), a + 2 * (b - a), "Spread twice as wide: it ends twice as far up")
C.near(at(1500), 12, 1e-9, "the boost now reaches to 1.6 kHz")
C.near(at(1700), 0, 1e-9, "and stops there")
call(fx, "op_resize", a, int(e), (b - a) / 2)
C.near(at(500), 12, 1e-9, "Squeezed to half: 400 to 566 Hz")
C.near(at(600), 0, 1e-9, "and flat above it")
C.eq(curve(fx)[N - 1], 0.0, "what was above follows on, the top holding its last value")
ramp()
old = curve(fx)
e = call(fx, "op_resize", 200, 300, 50)
C.eq(curve(fx)[int(e) + 10], old[310], "everything above the selection follows it exactly")

# Move: a selection, and everything
set_curve(fx, lambda f: 12 if 400 <= f < 800 else 0)
call(fx, "snap_begin")
na = call(fx, "op_move_from", a, b, PO, -3)
C.eq(int(na), a + round(PO), "Move: the selection starts an octave up")
C.near(at(1000), 9, 1e-9, "moved up an octave and down 3 dB")
C.near(at(500), 0, 1e-9, "leaving flat behind")
call(fx, "op_move_from", a, b, 5000, 0)
C.eq(curve(fx)[N - 1], 12.0, "A move stops at the top")
set_curve(fx, lambda f: 12 if 400 <= f < 800 else 0)
call(fx, "snap_begin")
call(fx, "op_move_all", -PO, 6)
C.near(at(300), 18, 1e-9, "Move everything: down an octave and up 6 dB")
C.near(at(20), 6, 1e-9, "the ends hold")

# Copy and Paste: stretched to fit
set_curve(fx, lambda f: 12 if 400 <= f < 800 else 0)
call(fx, "op_copy", a, b)
C.eq(int(vm["clen"]), b - a, "Copy keeps the selection")
call(fx, "op_flat", 0, N)
call(fx, "op_paste_into", round(pt(2000)), round(pt(8000)))
C.near(at(4000), 12, 1e-9, "Paste Into: stretched over two octaves")
C.near(at(1000), 0, 1e-9, "nowhere else")

# --------------------------------------------------------------------------
# Brushes

set_curve(fx, [0.0] * N)
call(fx, "brush_pencil", 100, -12, 300, 12)
c = curve(fx)
C.near(c[200], 0, 1e-9, "Pencil: a straight line between two points")
C.eq(c[100], -12.0, "from the first")
C.eq(c[300], 12.0, "to the last")
C.eq(c[99], 0.0, "and nothing outside")
call(fx, "brush_pencil", 400, 6, 400, 6)
C.eq(curve(fx)[400], 6.0, "Pencil: a single point")

set_curve(fx, [0.0] * N)
call(fx, "brush_toward", 500, 20, 12, 1)
c = curve(fx)
C.near(c[500], 12, 1e-9, "Brush at full strength reaches the pointer's level in the middle")
C.ok(0 < c[510] < 12, "softer toward its edge")
C.eq(c[520], 0.0, "and nothing from its edge on")
call(fx, "brush_toward", 500, 20, 0, 0.5)
C.near(curve(fx)[500], 6, 1e-9, "At half strength, half way")

set_curve(fx, [0.0] * N)
call(fx, "brush_gain", 500, 20, 1, 1)
C.near(curve(fx)[500], 1.5, 1e-9, "Boost: 1.5 dB a dab at full strength")
call(fx, "brush_gain", 500, 20, 1, 0)
call(fx, "brush_gain", 500, 20, 1, 0)
C.near(curve(fx)[500], -1.5, 1e-9, "Cut")

set_curve(fx, [12.0 if i % 2 else -12.0 for i in range(N)])
call(fx, "brush_blur", 500, 40, 1)
C.ok(abs(curve(fx)[500]) < 2, "Smooth under the brush")
C.eq(abs(curve(fx)[300]), 12.0, "not elsewhere")

set_curve(fx, lambda f: 12 * math.exp(-(math.log2(f / 1000) / 0.1) ** 2))
p = pt(1000)
call(fx, "brush_smudge", round(p) + 20, 40, 20, 0, 1)
C.near(curve(fx)[round(p) + 20], 12 * math.exp(-(math.log2(call(fx, "pt_freq", round(p)) / 1000) / 0.1) ** 2), 1e-6,
       "Smudge pushes the bump along with the pointer: what was under it is now where it went")
b4 = curve(fx)[round(p)]
call(fx, "brush_smudge", round(p), 40, 0, 6, 1)
C.near(curve(fx)[round(p)], b4 + 6, 1e-6, "and up, as far as the pointer went")

# --------------------------------------------------------------------------
# History

set_curve(fx, [0.0] * N)
call(fx, "hist_reset", '"New"')
C.eq((int(vm["hist_n"]), int(call(fx, "can_undo"))), (1, 0), "A new history: nothing to undo")
call(fx, "op_set", 0, N, 3)
call(fx, "hist_push", '"Up 3 dB"')
call(fx, "op_set", 0, N, 6)
call(fx, "hist_push", '"Brush"')
C.eq(vm.getstr(call(fx, "undo_name")), "Brush", "Undo names the last step")
call(fx, "hist_undo")
C.eq(curve(fx)[0], 3.0, "Undo puts the curve back")
C.eq(vm.getstr(call(fx, "redo_name")), "Brush", "Redo names the step undone")
C.eq(vm.getstr(call(fx, "undo_name")), "Up 3 dB", "and the next to undo")
call(fx, "hist_redo")
C.eq(curve(fx)[0], 6.0, "Redo")
call(fx, "hist_undo")
call(fx, "op_set", 0, N, -6)
call(fx, "hist_push", '"Cut"')
C.eq(int(call(fx, "can_redo")), 0, "A new step after an undo drops the redo")
call(fx, "hist_undo"); call(fx, "hist_undo")
C.eq(curve(fx)[0], 0.0, "Undo all the way to the start")
C.eq(int(call(fx, "hist_undo")), 0, "and no further")
call(fx, "op_set", 0, N, 9)
call(fx, "hist_restore")
C.eq(curve(fx)[0], 0.0, "hist_restore puts back the current step (Esc during a drag)")

for k in range(100):
    call(fx, "op_set", 0, N, k / 10)
    call(fx, "hist_push", f'"Step {k}"')
C.eq(int(vm["hist_n"]), 64, "The history keeps 64 steps")
C.eq(vm.getstr(call(fx, "undo_name")), "Step 99", "the newest")
n = 0
while call(fx, "hist_undo"):
    n += 1
C.eq(n, 63, "63 undos from the newest")
C.near(curve(fx)[0], 3.6, 1e-9, "back to step 36, the oldest kept")
for k in range(63):
    call(fx, "hist_redo")
C.near(curve(fx)[0], 9.9, 1e-9, "and redo all the way forward")

# --------------------------------------------------------------------------
# The library

C.eq(int(vm["LIBN"]), 16, "16 curves in the library")
names = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
C.eq(len(set(names)), 16, "each with its own name")
C.ok(all(vm.getstr(int(vm["S_LIBHINT"]) + k).endswith(".") for k in range(16)), "each with a hint, a full sentence")


def load(name):
    call(fx, "lib_load", names.index(name))


load("Flat")
C.ok(all(v == 0 for v in curve(fx)), "Flat is 0 dB")
load("Low Cut")
C.near(at(100), -3, 0.05, "Low Cut: 3 dB down at 100 Hz")
C.near(at(50), -24.1, 0.1, "24 dB an octave below it")
C.near(at(1000), 0, 0.01, "untouched above")
load("High Cut")
C.near(at(5000), -3, 0.05, "High Cut: 3 dB down at 5 kHz")
C.near(at(10000), -24.1, 0.1, "24 dB an octave above")
C.near(at(500), 0, 0.01, "untouched below")
load("Band Pass")
C.ok(at(1000) > -1 and at(100) < -25 and at(10000) < -25, "Band Pass: the middle through, the ends down")
load("Notch")
C.near(at(1000), -40, 0.3, "Notch: 40 dB down at 1 kHz")
C.ok(at(1100) > -1 and at(900) > -1, "and narrow")
load("Bass Boost")
C.ok(at(30) > 5.5 and abs(at(2000)) < 0.1, "Bass Boost: 6 dB under 120 Hz")
load("Air")
C.ok(at(19000) > 5 and at(3000) > 1 and abs(at(500)) < 0.1, "Air: rising from 3 kHz to 6 dB at the top")
load("Tilt")
C.ok(abs(at(20) + 6) < 0.01 and abs(at(20000) - 6) < 0.01, "Tilt: -6 to +6 dB")
C.near(at(632), 0, 0.01, "0 dB half way, at 632 Hz")
load("Smile")
C.ok(at(30) > 4 and at(18000) > 4 and at(600) < -3, "Smile: lows and highs up, the middle down")
load("Telephone")
C.ok(at(1800) > 3 and at(100) < -40 and at(10000) < -30, "Telephone: 400 Hz to 3.4 kHz")
load("Next Door")
C.ok(at(120) > 0 and at(3000) < -40, "Next Door: only the low end")
for vowel, formants in (("Vowel Ah", (800, 1150, 2900)), ("Vowel Ee", (270, 2300, 3000)), ("Vowel Oo", (300, 870, 2240))):
    load(vowel)
    C.ok(all(at(f) > at(f * 0.8) and at(f) > at(f * 1.25) and at(f) > -3 for f in formants),
         f"{vowel}: peaks at its formants {formants}")
load("Rings on A")
peaks = [110 * n for n in range(1, 21)]
C.ok(all(at(f) > 9 for f in peaks), "Rings on A: a peak on every harmonic of A2 up to 2.2 kHz")
C.ok(all(at(f + 55) < -15 for f in peaks), "and down between them")
C.near(at(5000), -18, 0.01, "nothing higher up")
load("Stairs")
c = curve(fx)
C.ok(all(c[i + 1] >= c[i] for i in range(N - 1)), "Stairs: always up")
C.eq(sorted(set(c)), [-12.0 + 3 * k for k in range(9)], "in nine steps of 3 dB, -12 to +12")

for k in range(16):
    call(fx, "lib_load", k)
    a1 = curve(fx)
    call(fx, "lib_load", k)
    C.ok(curve(fx) == a1 and all(-60 <= v <= 24 for v in a1), f"{names[k]}: the same every time, inside the canvas")

# thumbnails: 64 values across each curve
call(fx, "thumb_build", names.index("Low Cut"))
base = int(vm["THUMBS"]) + 64 * names.index("Low Cut")
th = [vm.mem[base + p] for p in range(64)]
C.ok(th[0] < -50, "Low Cut's thumbnail starts far down")
C.near(th[63], 0, 0.01, "and ends at 0 dB")
set_curve(fx, [5.0] * N)
call(fx, "memcpy", int(vm["USER"]) + 2 * N, int(vm["CURVE"]), N)
call(fx, "thumb_build", int(vm["LIBN"]) + 2)
base = int(vm["THUMBS"]) + 64 * (16 + 2)
C.ok(all(vm.mem[base + p] == 5 for p in range(64)), "A kept curve's thumbnail is made from it")

C.done()
