"""The sound: the filter measured against the curve (Natural and Linear),
its delay against what REAPER is told, left and right, Amount, Shift, Mix,
Output, Bypass, the crossfade when the curve changes, how often the filter
is made, the sample rate, what a project keeps, the spectrum.

    python3 tests/test_dsp.py
"""

import math

import numpy as np

import check as C
from check import call, curve, set_curve

SR = 24000.0


def fresh(sr=SR):
    fx = C.load(srate=sr)
    settle(fx)
    return fx, fx.vm


def settle(fx):
    """Runs blocks until the filter asked for is the one playing."""
    vm = fx.vm
    for _ in range(600):
        fx.block(64)
        if not vm["design_req"] and not vm["xf_on"] and not vm["sw_state"]:
            break
    fx.block(int(vm["PART"]))


def run(fx, left, right=None):
    right = right if right is not None else [0.0] * len(left)
    L, R = [], []
    pos = 0
    while pos < len(left):
        b = min(1024, len(left) - pos)
        l, r = fx.block(b, [left[pos:pos + b], right[pos:pos + b]])
        L += l
        R += r
        pos += b
    return np.array(L), np.array(R)


def impulse(fx, right=False):
    vm = fx.vm
    n = int(vm["FIRLEN"]) * 3 // 2 + 4 * int(vm["PART"])
    x = [0.0] * n
    x[0] = 1.0
    z = [0.0] * n
    return run(fx, z, x) if right else run(fx, x, z)


def db_at(h, f, sr=SR):
    n = 1 << 17
    H = np.fft.rfft(h, n)
    k = f / (sr / n)
    i = int(k)
    m = abs(H[i]) * (1 - (k - i)) + abs(H[i + 1]) * (k - i)
    return 20 * math.log10(max(m, 1e-12))


def want(fx, f):
    return call(fx, "want_db", f)


def lib(fx, name):
    vm = fx.vm
    names = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
    call(fx, "lib_load", names.index(name))
    settle(fx)


# --------------------------------------------------------------------------
# Sizes and delay

for sr, firlen in ((22050.0, 4096), (24000.0, 4096), (44100.0, 8192), (48000.0, 8192), (96000.0, 16384), (192000.0, 16384)):
    fx = C.load(srate=sr)
    C.eq((int(fx.vm["FIRLEN"]), int(fx.vm["PART"])), (firlen, firlen // 16), f"At {sr / 1000:g} kHz the filter is {firlen} samples, in 16 pieces")
fx, vm = fresh()
C.eq(vm["ext_noinit"], 1.0, "ext_noinit: @init doesn't run again at every play")
C.eq((vm["pdc_delay"], vm["pdc_bot_ch"], vm["pdc_top_ch"]), (256.0, 0.0, 2.0), "Natural: REAPER is told of one piece's delay, on both channels")
C.near(256 / SR * 1000, 10.7, 0.05, "(10.7 ms at 24 kHz; 10.7 ms at 48 kHz too)")
fx.set_slider(5, 1)
settle(fx)
C.eq(vm["pdc_delay"], 256.0 + 2048, "Linear: and half the filter's length more")

# --------------------------------------------------------------------------
# Flat lets everything through, exactly, after the delay

fx, vm = fresh()
L, R = impulse(fx)
d = np.zeros(len(L))
d[256] = 1
C.ok(np.max(np.abs(L - d)) < 1e-9, "Flat, Natural: the sound comes out exactly as it went in, 256 samples later")
C.ok(np.max(np.abs(R)) < 1e-12, "and nothing crosses from left to right")
L, R = impulse(fx, right=True)
C.ok(np.max(np.abs(R - d)) < 1e-9 and np.max(np.abs(L)) < 1e-12, "the same on the right, nothing to the left")
fx.set_slider(5, 1)
settle(fx)
L, _ = impulse(fx)
d = np.zeros(len(L))
d[256 + 2048] = 1
C.ok(np.max(np.abs(L - d)) < 1e-9, "Flat, Linear: exactly as it went in, 2304 samples later")

# --------------------------------------------------------------------------
# The filter does what the curve says

fx, vm = fresh()
lib(fx, "Low Cut")
L, R = impulse(fx)
for f in (30, 50, 70, 100, 150, 300, 1000, 5000, 10000):
    C.near(db_at(L, f), want(fx, f), 0.25, f"Natural, Low Cut at {f} Hz")
Lr, Rr = impulse(fx, right=True)
C.ok(np.max(np.abs(L - Rr)) < 1e-12, "Left and right get the same filter")
e = np.cumsum(L[256:] ** 2)
C.ok(e[512] / e[-1] > 0.99, "Natural: 99% of the filter's energy comes in its first 21 ms (minimum phase)")
C.ok(abs(L[256 + int(vm["FIRLEN"]) - 1]) < 1e-6, "and its end fades to nothing")
k = int(call(fx, "freq_pt", 50) + 0.5)
f50 = call(fx, "pt_freq", k)
C.near(vm.mem[int(vm["RESP"]) + k], db_at(L, f50), 0.05, "What the window shows (RESP) is what is heard, at 50 Hz")

fx.set_slider(5, 1)
settle(fx)
L, _ = impulse(fx)
for f in (50, 70, 100, 150, 300, 1000, 5000, 10000):
    C.near(db_at(L, f), want(fx, f), 1.0, f"Linear, Low Cut at {f} Hz")
c = 256 + 2048
C.ok(max(abs(L[c + i] - L[c - i]) for i in range(1, 2048)) < 1e-9, "Linear: the filter is symmetric about its middle - every frequency keeps its timing")

# a brick wall: Linear's window keeps the far side deep
fx, vm = fresh()
fx.set_slider(5, 1)
set_curve(fx, lambda f: -60 if f < 500 else 0)
settle(fx)
L, _ = impulse(fx)
C.ok(all(db_at(L, f) < -55 for f in (100, 200, 300, 400)),
     f"Linear, a brick wall at 500 Hz: more than 55 dB down below it, the window keeping the far side deep ({max(db_at(L, f) for f in (100, 200, 300, 400)):.1f})")
C.near(db_at(L, 2000), 0, 0.1, "and flat two octaves above")

for phase, tol in ((0, 0.3), (1, 1.0)):
    fx, vm = fresh()
    fx.set_slider(5, phase)
    lib(fx, "Notch")
    L, _ = impulse(fx)
    word = ("Natural", "Linear")[phase]
    C.ok(db_at(L, 1000) < -36, f"{word}, Notch: at least 36 dB down at 1 kHz ({db_at(L, 1000):.1f})")
    for f in (700, 900, 1100, 1400, 100, 10000):
        C.near(db_at(L, f), want(fx, f), tol, f"{word}, Notch at {f} Hz")

fx, vm = fresh()
lib(fx, "Vowel Ah")
L, _ = impulse(fx)
for f in (200, 500, 800, 1150, 2000, 2900, 6000):
    C.near(db_at(L, f), want(fx, f), 0.3, f"Natural, Vowel Ah at {f} Hz")
lib(fx, "Rings on A")
L, _ = impulse(fx)
C.ok(all(db_at(L, 110 * n) > 8 for n in range(1, 20)), "Rings on A: a peak heard on every A harmonic")
end = 256 + int(vm["FIRLEN"])
C.ok(abs(L[end - 1]) < 1e-5 * max(abs(L[end - 1200:end - 1000])), "a filter that rings long is faded to nothing at its end, so it never stops with a click")
C.ok(all(db_at(L, 110 * n + 55) < -14 for n in range(1, 20)), "and the notes between turned down")

fx, vm = fresh(48000.0)
lib(fx, "Low Cut")
L, _ = impulse(fx)
for f in (30, 50, 100, 1000, 15000):
    C.near(db_at(L, f, 48000.0), want(fx, f), 0.25, f"At 48 kHz, Natural, Low Cut at {f} Hz")
C.eq(np.argmax(np.abs(L)) >= 512, True, "and nothing comes out before its delay")

# --------------------------------------------------------------------------
# Amount, Shift, Mix, Output, Bypass

fx, vm = fresh()
lib(fx, "Low Cut")
for amt, mul in ((50, 0.5), (200, 2), (0, 0)):
    fx.set_slider(1, amt)
    settle(fx)
    L, _ = impulse(fx)
    C.near(db_at(L, 50), -24.1 * mul, 0.3, f"Amount {amt}%: Low Cut at 50 Hz is {-24.1 * mul:.1f} dB")
fx.set_slider(1, 100)
for st, f in ((12, 200), (-12, 50), (7, 150)):
    fx.set_slider(2, st)
    settle(fx)
    L, _ = impulse(fx)
    C.near(db_at(L, f), want(fx, f), 0.3, f"Shift {st:+d}: the curve moves with it")
    C.near(db_at(L, 100 * 2 ** (st / 12)), -3, 0.3, f"Shift {st:+d}: Low Cut's corner now at {100 * 2 ** (st / 12):.0f} Hz")
fx.set_slider(2, 0)

fx, vm = fresh()
lib(fx, "Notch")
fx.set_slider(3, 0)
settle(fx)
L, _ = impulse(fx)
C.ok(abs(L[256] - 1) < 1e-9 and np.sum(np.abs(L)) < 1 + 1e-6, "Mix 0%: only the plain sound")
fx.set_slider(3, 50)
settle(fx)
L, _ = impulse(fx)
C.near(db_at(L, 1000), -6, 0.5, "Mix 50%: the notch half filled in (-6 dB)")
C.near(db_at(L, 100), 0, 0.1, "the rest as it was")
fx.set_slider(5, 1)
settle(fx)
L, _ = impulse(fx)
C.near(db_at(L, 1000), -6, 0.5, "Mix 50%, Linear: the plain sound lines up with the filtered")
fx.set_slider(5, 0)
fx.set_slider(3, 100)
fx.set_slider(4, 6)
settle(fx)
L, _ = impulse(fx)
C.near(db_at(L, 100), 6, 0.05, "Output +6 dB")
fx.set_slider(4, -12)
fx.set_slider(3, 0)
settle(fx)
L, _ = impulse(fx)
C.near(L[256], 10 ** (-12 / 20), 1e-9, "Output turns down the plain sound too")

fx, vm = fresh()
lib(fx, "Vowel Ah")
fx.set_slider(4, 9)
fx.set_slider(6, 1)
settle(fx)
rng = np.random.default_rng(1)
x = list(rng.uniform(-0.5, 0.5, 3000))
L, R = run(fx, x, x[::-1])
C.ok(np.max(np.abs(L[256:] - np.array(x[:-256]))) < 1e-9, "Bypass: the plain sound, unchanged, 256 samples later")
C.ok(np.max(np.abs(R[256:] - np.array(x[::-1][:-256]))) < 1e-9, "on both sides, whatever Output says")
fx.set_slider(5, 1)
settle(fx)
L, R = run(fx, x)
C.ok(np.max(np.abs(L[2304:] - np.array(x[:-2304]))) < 1e-9, "and in Linear, with Linear's delay, so nothing jumps")

# --------------------------------------------------------------------------
# A change is heard at once, without a click

fx, vm = fresh()
n = 6000
sine = [0.8 * math.sin(2 * math.pi * 1000 * i / SR) for i in range(n)]
L1, _ = run(fx, sine[:2000])
d0 = vm["designs"]
lib_names = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
call(fx, "lib_load", lib_names.index("Notch"))
L2, _ = run(fx, sine[2000:])
out = np.concatenate([L1, L2])
C.eq(vm["designs"], d0 + 1, "Choosing a curve makes the filter once")
C.ok(np.max(np.abs(out[-1000:])) < 0.8 * 0.02, "and the 1 kHz tone is gone within a quarter second")
steps = np.abs(np.diff(out[300:]))
C.ok(np.max(steps) <= 2 * math.pi * 1000 / SR * 0.8 * 1.05, "with no click: no step bigger than the tone's own")
C.ok(np.max(np.abs(out)) < 0.8 * 1.05, "and no burst")

# --------------------------------------------------------------------------
# Between two delays (Natural and Linear, or Linear's Qualities): out,
# over and back in, never both at once, and REAPER told what is playing

def click_after(change, at=0, before=None):
    """The peaks of one click that comes in `at` samples after a change."""
    fx, vm = fresh()
    if before:
        before(fx)
        settle(fx)
    change(fx)
    x = np.zeros(at + 3500)
    x[at] = 1
    L, _ = run(fx, x)
    return [(int(k) - at, round(float(L[k]), 6)) for k in np.nonzero(np.abs(L) > 1e-6)[0]], int(vm["pdc_delay"])


to_linear, to_natural = (lambda fx: fx.set_slider(5, 1)), (lambda fx: fx.set_slider(5, 0))
for at in (0, 60, 130, 700, 5000):
    heard, told = click_after(to_linear, at)
    C.ok(len(heard) <= 1 and all(k == told for k, _ in heard), f"Natural to Linear, a click {at} samples on: never heard twice, nor early ({heard})")
    heard, told = click_after(to_natural, at, to_linear)
    C.ok(len(heard) <= 1 and all(k == told for k, _ in heard), f"Linear to Natural, a click {at} samples on: the same ({heard})")
C.eq(click_after(to_linear, 5000), ([(2304, 1.0)], 2304), "Once over, exactly as it went in, at the delay REAPER is told")

for name, before, change in (("Natural to Linear", None, to_linear), ("Linear to Natural", to_linear, to_natural),
                             ("Linear, Normal to Highest", to_linear, lambda fx: fx.set_slider(7, 2))):
    fx, vm = fresh()
    if before:
        before(fx)
        settle(fx)
    x = [0.8 * math.sin(2 * math.pi * 300 * i / SR) for i in range(26400 if "Highest" in name else 14400)]
    parts, told, at = [], [], 6000
    for pos in range(0, len(x), 60):
        if pos == at:
            change(fx)
        was = vm["lat_on"]
        l, _ = run(fx, x[pos:pos + 60])
        parts += l.tolist()
        if vm["lat_on"] != was:
            C.ok(max(abs(v) for v in l) < 1e-9, f"{name}: the filters change over in silence")
        told.append(vm["pdc_delay"] == vm["lat_on"])
    out = np.array(parts[4000:])
    C.ok(all(told), f"{name}: REAPER is always told the delay of the filter playing")
    C.ok(np.max(np.abs(np.diff(out))) <= 2 * math.pi * 300 / SR * 0.8 * 1.15, f"{name}: no click under a tone")
    lat = int(vm["pdc_delay"])
    gone = np.nonzero(np.abs(out[at - 4000:]) > 0.4)[0]
    C.ok(np.max(np.diff(gone)) < lat + 3 * vm["sw_len"] + 200, f"{name}: the gap is the new delay and a short fade")
    C.ok(np.max(np.abs(np.array(parts[-2000:]) - np.array(x[-2000 - lat:-lat]))) < 1e-6, f"{name}: then as it went in")

# what came before the change doesn't ring on after it
for change, before in ((to_linear, to_natural), (to_natural, to_linear)):
    fx, vm = fresh()
    lib(fx, "Rings on A")
    before(fx)
    settle(fx)
    run(fx, [0.8 * math.sin(2 * math.pi * 220 * i / SR) for i in range(3000)])
    change(fx)
    was, over, after = vm["lat_on"], False, 0
    for _ in range(80):
        l, _ = run(fx, [0.0] * 60)
        over = over or vm["lat_on"] != was
        after = max(after, np.max(np.abs(l))) if over else 0
    C.ok(over and after == 0, "Silence after a change of delay: nothing of the old sound rings on")

# a project saved in Linear (the sliders come before the first sound)
fx = C.load(srate=SR)
fx.set_slider(5, 1)
L, _ = impulse(fx)
C.ok(fx.vm["pdc_delay"] == 2304 and abs(L[2304] - 1) < 1e-9 and np.sum(np.abs(L)) < 1 + 1e-6, "Opened in Linear: right from the first sample")

# back again before it has faded out, and to and fro all the time
fx, vm = fresh()
x = [0.8 * math.sin(2 * math.pi * 300 * i / SR) for i in range(4000)]
run(fx, x[:1200])
fx.set_slider(5, 1)
run(fx, x[1200:1240])
fx.set_slider(5, 0)
L, _ = run(fx, x[1240:])
C.ok(vm["pdc_delay"] == 256 and vm["sw_state"] == 0 and np.max(np.abs(L[-1000:] - np.array(x[-1256:-256]))) < 1e-9,
     "Changed back at once: it fades back up, nothing lost")
run(fx, [0.5] * 1000)          # (the tone is out of the way)
d0 = vm["designs"]
big = 0
for k in range(120):
    fx.set_slider(5, k % 2)
    L, _ = run(fx, [0.5] * 64)
    big = max(big, np.max(np.abs(L)))
C.ok(big < 0.55 and vm["designs"] - d0 <= 120 * 64 / 512 + 2, "Phase to and fro every block: no burst, and filters no oftener than drawing")
fx.set_slider(5, 1)
settle(fx)
L, _ = impulse(fx)
C.ok(vm["pdc_delay"] == 2304 and abs(L[2304] - 1) < 1e-9, "and it ends where it was left")

# drawing all the time: the filter is made at most every other piece
fx, vm = fresh()
d0 = vm["designs"]
for k in range(40):
    vm["design_req"] = 1
    fx.block(64)
C.ok(vm["designs"] - d0 <= math.ceil(40 * 64 / 512) + 1, f"Drawing: the filter is made at most every 512 samples ({int(vm['designs'] - d0)} in 2560)")
C.ok(vm["designs"] - d0 >= 4, "but it keeps up")
settle(fx)
d0 = vm["designs"]
for k in range(40):
    fx.block(64)
C.eq(vm["designs"], d0, "Nothing changed: the filter isn't made again")

# a sweep with Shift: smooth all the way
fx, vm = fresh()
lib(fx, "Vowel Ah")
saw = [0.3 * (2 * ((110 * i / SR) % 1) - 1) for i in range(8000)]
out = []
for k in range(16):
    fx.set_slider(2, -12 + 24 * k / 15)
    l, _ = run(fx, saw[k * 500:(k + 1) * 500])
    out += list(l)
out = np.array(out)
C.ok(np.all(np.isfinite(out)) and np.max(np.abs(out)) < 4, "Sweeping Shift: nothing runs away")
C.ok(vm["designs"] > 8, "and the filter follows the sweep")

# --------------------------------------------------------------------------
# Quality: a longer filter for finer bass, the same delay in Natural

for sr, nat, lin in ((24000.0, (4096, 8192, 16384), (4096, 8192, 16384)),
                     (48000.0, (8192, 16384, 16384), (8192, 16384, 32768)),
                     (96000.0, (16384, 16384, 16384), (16384, 32768, 32768))):
    fx = C.load(srate=sr)
    vm = fx.vm
    part = int(vm["PART"])
    for phase, want_len in ((0, nat), (1, lin)):
        got, lat = [], []
        for q in range(3):
            fx.set_slider(5, phase)
            fx.set_slider(7, q)
            settle(fx)
            got.append(int(vm["FIRLEN"]))
            lat.append(int(vm["pdc_delay"]))
            C.eq(int(vm["KPART"]) * part, int(vm["FIRLEN"]), f"{sr / 1000:g} kHz: the pieces cover the whole filter")
        word = ("Natural", "Linear")[phase]
        C.eq(tuple(got), want_len, f"{sr / 1000:g} kHz, {word}: Normal, High, Highest are {want_len} samples")
        C.eq(lat, [part + (n // 2 if phase else 0) for n in want_len],
             f"{sr / 1000:g} kHz, {word}: the delay REAPER is told" + (" stays the same" if not phase else " grows by half the filter"))

fx, vm = fresh()
fx.set_slider(5, 1)
for q, most in ((1, 0.5), (2, 0.15)):
    fx.set_slider(7, q)
    lib(fx, "Low Cut")
    L, _ = impulse(fx)
    errs = [abs(db_at(L, f) - want(fx, f)) for f in (30, 40, 50, 70)]
    C.ok(max(errs) < most, f"Linear at {('Normal', 'High', 'Highest')[q]}: Low Cut within {most} dB from 30 Hz up ({max(errs):.2f}; Normal is 1.5)")
narrow = lambda f: -40 * math.exp(-(math.log2(f / 50) / 0.04) ** 2)
depth = []
for q in (0, 1):
    fx, vm = fresh()
    fx.set_slider(7, q)
    set_curve(fx, narrow)
    settle(fx)
    L, _ = impulse(fx)
    depth.append(db_at(L, 50))
C.ok(depth[0] > -25 and depth[1] < -30, f"Natural: a notch a 25th of an octave wide at 50 Hz is {-depth[0]:.0f} dB deep at Normal, {-depth[1]:.0f} at High")

# a change of quality crossfades: the plain sound goes through untouched
fx, vm = fresh()
rng = np.random.default_rng(2)
x = list(rng.uniform(-0.5, 0.5, 6000))
out = []
for k, q in enumerate((0, 2, 1, 0)):
    fx.set_slider(7, q)
    l, _ = run(fx, x[k * 1500:(k + 1) * 1500])
    out += list(l)
out = np.array(out)
C.ok(vm["designs"] >= 4, "Changing Quality makes the filter again each time")
C.ok(np.max(np.abs(out[256:] - np.array(x[:-256]))) < 1e-9,
     "Flat, switching Normal, Highest, High, Normal while it plays: the sound comes through exactly, 256 samples late throughout")
fx, vm = fresh()
lib(fx, "Telephone")
tone = [0.8 * math.sin(2 * math.pi * 1000 * i / SR) for i in range(6000)]
out = []
for k, q in enumerate((0, 2, 0)):
    fx.set_slider(7, q)
    l, _ = run(fx, tone[k * 2000:(k + 1) * 2000])
    out += list(l)
out = np.array(out)
steps = np.abs(np.diff(out[600:]))
g1k = 10 ** (want(fx, 1000) / 20)
C.ok(np.max(steps) <= 2 * math.pi * 1000 / SR * 0.8 * g1k * 1.05, "Telephone, switching quality under a 1 kHz tone: no click")
# Highest to Normal under a curve that rings long (the narrow 50 Hz
# notch, past the 16 pieces Normal has): one piece's crossfade between
# exactly what each quality does on its own
outs = []
x = list(np.random.default_rng(4).uniform(-0.5, 0.5, 8000))
for qs in ((2, 2), (0, 0), (2, 0)):
    fx, vm = fresh()
    set_curve(fx, narrow)
    fx.set_slider(7, qs[0])
    settle(fx)
    a1, _ = run(fx, x[:6000])      # longer than Normal's 16 pieces, so the
    fx.set_slider(7, qs[1])        # old filter's later pieces have sound to work on
    a2, _ = run(fx, x[6000:])
    outs.append(np.concatenate([a1, a2]))
A, B, Cq = outs
part = int(vm["PART"])
diff = np.nonzero(np.abs(Cq - A) > 1e-9)[0]
i0 = int(diff[0]) if len(diff) else -1
C.ok(i0 >= 6000 and i0 % part == 0, f"Highest to Normal: the change starts on a piece's edge, after the switch ({i0})")
if i0 >= 0:
    w = (np.arange(part) + 0.5) / part
    mixed = A[i0:i0 + part] * (1 - w) + B[i0:i0 + part] * w
    C.ok(np.max(np.abs(Cq[i0:i0 + part] - mixed)) < 1e-9, "for one piece, an exact crossfade of what Highest and Normal each do")
    C.ok(np.max(np.abs(Cq[i0 + part:] - B[i0 + part:])) < 1e-9, "then exactly Normal")

fx, vm = fresh()
fx.set_slider(7, 2)
settle(fx)
d0 = vm["designs"]
for k in range(80):
    vm["design_req"] = 1
    fx.block(64)
C.ok(vm["designs"] - d0 <= math.ceil(80 * 64 / (512 * 4)) + 1, f"Highest, drawing: the filter is made at most every 2048 samples ({int(vm['designs'] - d0)} in 5120)")

# --------------------------------------------------------------------------
# The deepest curve stays finite; nonsense doesn't break it

fx, vm = fresh()
set_curve(fx, [-60.0] * int(vm["NPTS"]))
fx.set_slider(1, 200)
settle(fx)
L, _ = impulse(fx)
C.ok(np.all(np.isfinite(L)) and db_at(L, 1000) < -110, "-60 dB at 200%: 120 dB down, and finite")
set_curve(fx, [24.0] * int(vm["NPTS"]))
settle(fx)
L, _ = impulse(fx)
C.near(db_at(L, 1000), 48, 0.05, "+24 dB at 200%: 48 dB up")

# --------------------------------------------------------------------------
# The sample rate changes: the curve is kept, the filter made again

fx, vm = fresh()
lib(fx, "Telephone")
c0 = curve(fx)
vm["srate"] = 48000.0
fx.run("init")
settle(fx)
C.eq((int(vm["FIRLEN"]), vm["pdc_delay"]), (8192, 512.0), "At 48 kHz: the bigger filter, and its delay")
C.ok(curve(fx) == c0, "the curve is kept")
L, _ = impulse(fx)
C.near(db_at(L, 1800, 48000.0), want(fx, 1800), 0.3, "and the filter is right for the new rate")
C.near(db_at(L, 200, 48000.0), want(fx, 200), 0.5, "and below its low corner")

# and with no @init, which REAPER doesn't promise
for lin, word in ((0, "Natural"), (1, "Linear")):
    fx, vm = fresh()
    lib(fx, "Telephone")
    fx.set_slider(5, lin)
    settle(fx)
    c0 = curve(fx)
    vm["srate"] = 48000.0
    settle(fx)
    C.eq((int(vm["FIRLEN"]), int(vm["pdc_delay"])), (8192, 512 + 4096 * lin), f"{word}, a new rate with no @init: its filter and its delay")
    L, _ = impulse(fx)
    for f in (200, 1800, 5000):
        C.near(db_at(L, f, 48000.0), want(fx, f), 0.5, f"{word}: {f} Hz as drawn")
    C.ok(curve(fx) == c0, "the curve kept")

# --------------------------------------------------------------------------
# What a project keeps

fx, vm = fresh()
lib(fx, "Smile")
c0 = curve(fx)
vm["ui_text"], vm["tool"], vm["bsize"], vm["show_spec"] = 1.5, 4, 40, 0
vm.mem[int(vm["USERUSED"]) + 3] = 1
for i in range(1024):
    vm.mem[int(vm["USER"]) + 3 * 1024 + i] = -7.0
saved = fx.save()
fx2 = C.load(srate=SR)
fx2.load(saved)
v2 = fx2.vm
C.ok(curve(fx2) == [float(np.float32(v)) for v in c0], "A project keeps the curve")
C.eq((v2["ui_text"], v2["tool"], v2["bsize"], v2["show_spec"]), (1.5, 4.0, 40.0, 0.0), "the window's choices")
C.ok(v2.mem[int(v2["USERUSED"]) + 3] == 1 and v2.mem[int(v2["USER"]) + 3 * 1024 + 500] == -7, "and your kept curves")
C.eq(v2.getstr(call(fx2, "undo_name")), "Open", "Opening starts the history afresh")
C.eq(v2["design_req"], 1.0, "and makes the filter from the curve")
settle(fx2)
L, _ = impulse(fx2)
C.near(db_at(L, 600), call(fx2, "want_db", 600), 0.3, "which is heard")
bad = list(saved)
bad[1] = 999.0                                        # first curve point
bad[1 + 1024] = 7                                     # text size
bad[2 + 1024] = 99                                    # tool
fx3 = C.load(srate=SR)
fx3.load(bad)
C.eq((curve(fx3)[0], fx3.vm["ui_text"], fx3.vm["tool"]), (24.0, 1.0, 9.0), "Nonsense in a project is clamped")

# --------------------------------------------------------------------------
# The spectrum of what comes in

fx, vm = fresh()
C.eq(vm["spec_live"], 0.0, "No spectrum before any sound")
tone = [0.5 * math.sin(2 * math.pi * 1000 * i / SR) for i in range(8192)]
run(fx, tone, tone)
call(fx, "ana_update")
spec = [vm.mem[int(vm["SPEC"]) + j] for j in range(1024)]
j1k = int(round(call(fx, "freq_pt", 1000)))
C.eq(int(vm["spec_live"]), 1, "Sound in: a spectrum")
C.ok(max(range(1024), key=lambda j: spec[j]) in range(j1k - 2, j1k + 3), "A 1 kHz tone peaks at 1 kHz")
C.near(max(spec), 20 * math.log10(0.5), 1.0, "at its level, -6 dB")
C.ok(spec[int(call(fx, "freq_pt", 200))] < -60, "and nothing at 200 Hz")
run(fx, [0.0] * 8192, [0.0] * 8192)
call(fx, "ana_update")
C.near(vm.mem[int(vm["SPEC"]) + j1k], max(spec) - 1.5, 0.01, "After the tone, it falls back 1.5 dB an update")
n0 = vm["ana_new"]
call(fx, "ana_update")
C.eq(vm["ana_new"], n0, "It waits for a quarter of its length of new sound")

C.done()
