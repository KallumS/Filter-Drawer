# Filter Drawer

A JSFX for REAPER that filters by drawing: the user draws the filter's
curve - how loud each frequency comes through, 20 Hz to 20 kHz - with a
pencil and Photoshop's other tools (move, select, brush, line, eraser,
smooth, smudge, dodge and burn as Boost and Cut), its menus (Edit,
Transform, and Shape for Photoshop's Filter) and keys, starting from a
calculated library of curves, over a live spectrum of what comes in and
goes out; the track's audio is filtered by exactly that curve. **The user
is a musician, not a programmer - explain in those terms.**

The sister of Audio Drawer (KallumS/Audio-Drawer), built the same way, in
the house style of Good Idea (KallumS/Good-Idea): the colours, Apple's HIG
as they read it, decision records, session logs, tests that are proved to
bite, a ReaPack index pinned to commits. When in doubt, do what Audio
Drawer does; for the house style, what Good Idea does.

## Shape of it

| | |
| --- | --- |
| `effects/Filter Drawer.jsfx` | The effect: sliders, `@init`, `@slider`, `@block` (making the filter), `@sample` (filtering), `@gfx` (the window), `@serialize` (what a project keeps). Joins the three below. |
| `effects/fd_curve.jsfx-inc` | The curve: the memory map, points and frequencies, every edit (`op_*`), every brush (`brush_*`), the history, the library (`lib_*`), thumbnails. **No `gfx_`, no `spl`.** |
| `effects/fd_dsp.jsfx-inc` | The sound: making the filter from the curve (`design_run`), the partitioned convolution (`dsp_frame`, `dsp_sum`), the spectrum (`ana_update`). **No `gfx_`.** |
| `effects/fd_ui.jsfx-inc` | The window: colours, `px()`, widgets (`button`, `ui_slider`, `card`), menus, keys, the canvas and its tools, the panels, the message, the tooltip. |
| `tests/eel.py` | Audio Drawer's EEL2 interpreter and JSFX loader, unchanged (0002). |
| `tests/gfx_mock.py` | `@gfx` drawn into a Pillow image; mouse, keys and menus driven by the tests. Audio Drawer's, unchanged. |
| `tests/check.py` | `ok`, `eq`, `near`, `done`; `load`, `curve`, `set_curve`, `call` (any script function by name). |
| `tools/test.sh` | Every suite (about three minutes). |
| `tools/check_install.py` | After a release: fetches the README's ReaPack address and compares every file with the commit's. Needs the network, so not in `test.sh`. |
| `tools/bite.sh` | Breaks the code on purpose in a copy and runs a suite: proves a test bites. |
| `tools/shot.py` | Screenshots (the README's, at 200%). |
| `tools/backup.py` | The chat, from the session's transcript, as an `.odt` in `docs/`: the user's messages and Claude's replies only (no tool output, no task or hook notices, no usage-limit notices). |
| `docs/Filter Drawer backup 081226.odt` | The first session's chat (2-8 December 2026: 1.0 and 1.1). |
| `docs/Filter Drawer backup 010127.odt` | The chat of 30 December 2026 to 1 January 2027: the outside review, its fixes, 1.4.1 and its copy in Kalibre. |
| `docs/decisions/` | Why things are the way they are. |
| `docs/sessions/` | What happened in a session. |
| `docs/HANDOVER.md` | The prompt to start a fresh session with. |

An import carries only `@init` (functions and constants): REAPER runs the
imports' `@init` before the main file's, and takes other sections from the
main file. The interpreter refuses anything else in an import.

## EEL2, as REAPER reads it

Audio Drawer's list, all of which holds here. Read it before writing EEL2.

- **Precedence**, highest first: unary `- + !`, `^`, `% << >>`, `/`, `*`,
  `-`, `+`, `& | ~`, comparisons, `&& ||`, `?:`. So `a*b%c` is `a*(b%c)`
  and `-x^2` is `(-x)^2`. Parenthesise.
- `%` works on **absolute** integers: `-1 % 5` is 1. Keep what goes into
  `%` non-negative (`(fslot - p + KPART) % KPART`).
- `==` is within 0.00001; a value is true when `|x| >= 0.00001`.
- **A function must be defined before anything calls it**, with the right
  number of arguments. Imports come first: the curve's, then the sound's,
  then the window's. The interpreter holds both rules.
- **Never define a JSFX built-in**: `slider()` is REAPER's, so the window's
  is `ui_slider`.
- **A function's parameters and locals are its own storage**, kept between
  calls; no recursion. Globals are everything not in `local()`.
- **A nested `?:` inside an assignment inside a `?:` chain**: parenthesise
  the assignment, `c == 'R' ? ( tool = tool == A ? B : A; ) : ...`.
- Strings: literals, `#named` (global), and numbered 0..1023. The library's
  names are 300+, its hints 340+, history names 400..463, tool names 500+,
  tool hints 520+.
- `gfx_getchar`: Ctrl/Cmd+A..Z are 1..26, and Tab is 9, Return 13,
  Backspace 8 - so check `mouse_cap & 4` before reading 1..26 as a
  shortcut (Ctrl+I and Tab are both 9). `mouse_cap`: 1 left, 2 right, 4
  Cmd (Mac) or Ctrl, 8 Shift, 16 Option/Alt.
- `gfx_showmenu` numbers items from 1, **skipping separators and submenu
  titles**: `m_item` keeps `MENUACT` in step.
- `@serialize` reads and writes the same lines: `file_avail(0) >= 0` while
  reading. Values go through **32-bit floats**.
- `ext_noinit = 1`, or `@init` runs at every play. `@init` still runs when
  the sample rate changes: the curve is kept, the filter's sizes and
  buffers are set again and the filter made at once (`design_now`).
- **`fft`** (REAPER's): the output is in REAPER's own order. `fft_permute`
  after `fft` to read bins by frequency, `fft_ipermute` before `ifft` when
  the input is in frequency order; `ifft` is unscaled (divide by the size).
  A spectrum only multiplied by another in the same order needs neither:
  the convolution uses none. A buffer an `fft` runs on must not cross a
  65536 boundary (the map below keeps them inside one).
- A slider set from the window (`set_slider`, sliders 1-7): assign `sliderN`, call
  `slider_automate(mask)` (bit N-1), and set `design_req` - `@slider` does
  not run by itself (`set_slider`).

## The memory map

| | | |
| --- | --- | --- |
| `CURVE` | 0 | the curve, `NPTS` = 1024 points, dB |
| `CLIP`, `SCR` | 1024, 2048 | the clipboard; a drag's start (`snap_begin`) and edits' working copy |
| `RESP`, `SPEC` | 3072, 4096 | what the filter really does, and what comes in, dB per point |
| `THUMBS`, `USERUSED`, `USER` | 5120, 7168, 8192 | thumbnails (64 a curve), the user's eight curves |
| `INL` … `OUTR` | 16384.. | a piece's worth of input, the one before, and output, left and right |
| `FIR` | 24576 | the filter, `FIRLEN` (at most 32768) |
| `HIST` | 65536 | the history ring, 64 curves |
| `RING` | 131072 | the last `ANAN` (8192) samples in, for the spectrum |
| `WORK`, `ACC`, `ACC2` | 196608.. | a block's spectrum; the filtered block, old and new filter |
| `ANA` | 262144 | the spectrum's fft |
| `FDL` | 327680 | the last `FDLN` blocks' spectra: a ring of 131072, long enough for the longest filter |
| `HSET` | 458752 | two sets of the pieces' spectra, 131072 apart (`hset_on` plays; `hk0`, `hk1` their counts) |
| `DES` | 720896 | designing, `2 * ND` (at most 65536) |
| `UIMEM` | 786432 | the window's: `CTL`, `CTLP`, `MENUACT` |

`options:maxmem=1048576`.

## The curve

- Point `i` is `pt_freq(i)` = 20 · 1000^(i/1023) Hz, about 102.65 points
  an octave (`per_oct()`); `freq_pt(f)` back. dB from `DBMIN` −60 to
  `DBMAX` +24 (`clamp_db`). Beyond the ends the curve holds.
- **Every edit calls `curve_touch()`**: it sets `design_req`. A finished
  edit in the window calls `done(name)`: one history step.
- The window's edits work on `rng()`: the selection, or everything.
- **Drags redo from their start**: Move and the handles keep the curve in
  `SCR` (`snap_begin`) and every frame put it back and apply the whole drag
  again, so Esc can undo it. Brushes apply dab by dab, a third of the
  brush apart. A brush's radius is its size in pixels, in points.
- **History** (`hist_*`): each step keeps the whole curve, 64 in a ring;
  `undo_name()` and `redo_name()` for the menu.
- **The library** is formulas (`lib_db`): Butterworth slopes, bells,
  shelves, formants, the harmonics of A2. 16 curves, `LIBN`; the user's
  eight are entries `LIBN + k` for thumbnails.

## The sound

- **Sizes** (`dsp_setup`, `dsp_sizes`, `fir_len`): `FIRBASE` 4096 up to
  25 kHz, 8192 up to 50 kHz, 16384 above; `PART` = `FIRBASE`/16 always.
  **Quality** (slider 7) makes `FIRLEN` = `FIRBASE` × 1, 2 or 4, at most
  16384 in Natural and 32768 in Linear (0010); `KPART` = `FIRLEN`/`PART`
  pieces; designs at `ND` = 2 · `FIRLEN`, at most 32768 (REAPER's largest
  `fft`). `fir_len()` is what the sliders ask for, `FIRLEN` what was last
  made.
- **Making the filter** (`design_run(set)`), in `@block` when `design_req`
  is set, no crossfade is waiting, and 2 · `PART` × `FIRLEN`/`FIRBASE`
  samples have passed since the last (`dsp_sizes` first, and the set
  records its `KPART`): the gain asked for at each of `ND`/2 + 1 frequencies
  (`want_db`: the curve moved by Shift, times Amount), then
  - Natural: log magnitude → `ifft` → the cepstrum folded onto one side
    → `fft` → exp → `ifft`; the last half of the FIR faded out;
  - Linear: magnitude → `ifft`, centred at `FIRLEN`/2, Blackman window;
  then Mix and Output (a click at the right delay added: 0 or
  `FIRLEN`/2), Bypass (the click alone); the pieces' spectra into the set
  not playing; and `RESP` from the FIR's own spectrum. `xf_on` = 1.
- **Filtering** (`dsp_sample`, `dsp_frame`): left in the real part, right
  in the imaginary. Each full piece: the last two pieces of input →
  `fft` → into the `FDL` ring (`FDLN` slots); the sum over the set's
  pieces of `FDL` (that many blocks ago) times the piece's spectrum → `ifft` → the second half is the output,
  played during the next piece. While `xf_on`, both sets are summed and
  crossfaded across the piece, then the new set plays.
- **The delay** (`dsp_latency`): `PART`, plus `fir_len()`/2 in Linear - so
  the status line says the new delay as soon as Quality or Phase is chosen.
  REAPER is told `lat_on`, the delay of the filter playing. When the two
  differ, `dsp_block` and `dsp_switch` change over in silence (0012):
  `sw_state` 1 fading out, 2 out, 3 waiting for the new filter's first
  sound, 4 fading in, 0 done.
- **The spectrum** (`ana_update`, from `@gfx` every other frame once a
  quarter of `ANAN` new samples are in): Hann window, `fft`, the loudest
  bin in each point's range (or between two bins), dB full scale plus 3 dB
  an octave about 1 kHz, falling back 1.5 dB an update.

## The window

Immediate mode: everything is drawn and its input read every frame in
`ui_frame`. Audio Drawer's rules (0008):

- **Every size through `px()`** (text size × retina). Controls 28 tall,
  12 apart. `bw(label)` is a button's least width.
- **Every control through `button`, `ui_slider` or `card`**: they draw,
  take the mouse and the focus, show their tooltip, and list themselves in
  `CTL`. A control is drawn only where it `fits()` whole.
- **Every colour is a `C_` name** from `docs/COLOUR.md`; the test fails on
  any other. Text 7:1 on its ground; `C_DIM` for secondary text,
  `C_WARN_TEXT` for warnings, `C_DISABLED` only for disabled labels.
  **No text on the canvas**: the spectrum would take its contrast.
- **Text in a fixed width through `wrap_text`.** **Messages through
  `say(text, warn)`**: what happened, then what to do.
- **Words**: Apple's (title case on buttons and menu items, sentence case
  and full stops in hints and messages, curly quotes, em dashes, "…" for
  more, − for minus). Shortcuts after a tab, through `key_label` (Cmd on a
  Mac, Ctrl elsewhere).
- **Every action goes through `do_action(A_...)`**.
- Layout: wide - tools, the dB gutter and canvas, library side by side;
  narrower - the library goes; narrow (`stacked`) - canvas across the top,
  tools and library under it; each panel scrolls with the wheel. The
  canvas: `p2x`/`x2p` across, `d2y`/`y2d` for the curve's dB, `s2y` for
  the spectrum's.

## Tests

```
tools/test.sh
FILTER_DRAWER_SAY=1 python3 tests/test_dsp.py    # passing checks too
```

| | |
| --- | --- |
| `test_curve.py` | Points and frequencies; every edit, brush and drag-edit by what it promises; the history (names, undo, redo, the 64-step ring); all 16 library curves by their shape (corners, slopes, depths, formants, harmonics, steps); thumbnails. |
| `test_dsp.py` | Sizes at six sample rates; the delay against `pdc_delay`; Flat is exact; the filter measured against the curve (Low Cut, Notch, Vowel Ah, Rings on A; Natural and Linear; 24 and 48 kHz); minimum phase and linear phase by their shape; a brick wall's depth in Linear; left and right apart; Amount, Shift, Mix (in line in Linear too), Output, Bypass; RESP against what is heard; the crossfade (no click, no burst); designs throttled and only when asked; a Shift sweep; the deepest curve; Quality (lengths at three rates and both phases, the delay, finer bass measured, switching while it plays bit-exact and without a click, throttled); the sample rate changing; what a project keeps; the spectrum. |
| `test_runner.py` | `tools/test.sh` itself, with stand-in suites: one that fails, crashes or is missing makes it fail; `near()` refuses a NaN. |
| `test_ui.py` | Apple's HIG on every state (colours from the scheme, text 7:1 from the pixels under it, nothing off the window, controls 28 tall, none overlapping, labels fitting) at 100-200% and three window sizes; the spectrum's colours; the status line's words; every tool on the canvas; the handles; Move; Esc; every tool key; every shortcut; Tab, the ring, Return, arrows; text size keys; the sliders (REAPER's, double-click to reset); Quality's buttons and the delay they say; every menu item doing what it says, on the selection; the library and Mine; Mac and Windows wording; the writing rules. |

**Prove a test bites** (`tools/bite.sh "what" test_x.py "r(path, old,
new)"`): a sabotage must change behaviour; a MISSED is a gap or a dead
sabotage - find which. 55 sabotages were run on 1.0; seven were missed at
first and the tests strengthened (see the session log). 10 more on 1.1's
Quality; one (a set forgetting its own number of pieces) was missed at
first - the test's noise was shorter than the pieces it should reach -
and now bites. `bite.sh` gives a
suite 15 minutes: a sabotage that makes a test run forever reports
"BIT (timed out)", so keep the tests' loops bounded.

## Releasing

As Audio Drawer: `index.xml` pins every file to a commit. A release is:
tests pass, sabotages bite, bump `version:` in `Filter Drawer.jsfx`, a
decision record where a choice was made, this file, the README, the day's
session log; commit the code; add a `<version>` pinned to that commit with
a changelog in the musician's words; commit; push. Never edit a published
`<version>`. ReaPack keys the package by its name: do not rename `Filter
Drawer.jsfx`.

## What has been learned

Audio Drawer's lessons hold (a test helper can lie; look where the case
lives; the interpreter must be as strict as REAPER). New here:

- **A layout read before Dismiss is stale.** The message goes away in the
  middle of a frame, so the canvas and panels move on the next; a test
  that clicks Dismiss draws a frame before reading positions.
- **The curve's ceiling is a ceiling.** Turning a −32 dB cut upside down
  gives +24, not +32; tests of Upside Down use points inside the range.
- **A flag set at load hides a missing one.** REAPER runs `@slider` once
  at load, which asks for the filter; a window test of "the slider asks
  for the filter" passed with the asking removed until the test cleared
  the flag first.
- **REAPER's largest `fft` is 32768.** A minimum-phase filter needs an
  FFT twice its length; made with one only as long, Natural at 32768 was
  worse than at 16384. Measure before assuming longer is better.
- **A new row in the bar over the canvas costs the stacked layout a row
  of tools**: at 560×420 the tools vanished until the stacked canvas could
  shrink to 110 points.
- **A peak must be wider than the grid.** "Rings on A" first made 12 Hz
  peaks, which the curve's points (15 Hz apart at 2 kHz) half missed; the
  peaks now widen with frequency.

**Not yet run in REAPER.** 1.1 has passed every test here, but no one has
loaded it in REAPER yet. When the user does, what they report comes first:
REAPER's compiler, LICE's drawing, the audio thread and the CPU a design
takes (and Highest's 64 pieces) are only checked there.

**Left open** (none asked for yet): a separate curve for left and right,
or for mid and side; a dynamic curve (moving with the level, as a dynamic
EQ); automating the curve itself, or morphing between two; a sidechain
spectrum; snapping the pencil to notes; zooming the canvas.

## Themes and fades

The window is drawn in one of twenty themes, chosen in View → Theme (0011),
and what a click changes fades. The `kt_…` functions hold both. Colours stay
written in the house scheme and are turned as they're set, so **every new
`gfx_set` or `gfx_r = …` goes through the function that ends with
`kt_turn()`**. `kt_begin()` starts a frame and `kt_end()` ends it; images 126
and 127 are theirs. New sliders go after Theme and Fades. `kt_host` set by the
host (Kalibre) means it does both itself. The code is the same in the whole
family: change it everywhere or nowhere.

## The sample rate

`srate` is watched in `@block` as well as in `@init`: with `ext_noinit`,
REAPER's documentation says not to rely on `@init` running when it changes.
`dsp_block` runs `dsp_setup` and `design_now` again when `srate` isn't
`dsp_rate`.
