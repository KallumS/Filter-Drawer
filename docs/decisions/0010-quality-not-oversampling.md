# 0010. A Quality choice, not oversampling

Taken 2026-12-02. Stands.

## Context

"Please add up to 8 times oversampling." Oversampling helps processing
that adds new frequencies (saturation, clipping), whose harmonics above
the top of the sample rate fold back down, and analogue-style EQs, whose
curves are squashed near the top. Filter Drawer does neither: a filter only
turns frequencies up or down, and the FIR is made from the curve at the
session's own rate (within 0.25 dB at 15 kHz at 48 kHz). Oversampling would
have cost up to eight times the CPU and added delay for no change in sound.
Told this, the user chose a Quality choice instead: where Filter Drawer can
be finer is the bass.

## Decision

**Quality** - Normal, High, Highest - is REAPER's slider 7, and a labelled
group of three on the bar over the canvas. It makes the filter twice
(High) or four times (Highest) as long. The pieces stay the same size and
there are more of them (16, 32, 64), so:

- **Natural's delay does not change** (11 ms at 44.1/48 kHz);
- **Linear's grows** by half the filter: 96, 181 and 352 ms at 48 kHz;
- the blocks' spectra are kept in a ring long enough for the longest
  filter, and each set of pieces remembers its own count, so changing
  Quality while the song plays **crossfades** like any other change
  (tested: Flat comes through bit-exact through Normal → Highest → High →
  Normal);
- a longer filter takes longer to make, so while you draw it is made at
  most every 2, 4 or 8 pieces (21, 43, 85 ms at 48 kHz).

**Natural stops at 16384 samples.** It is made through an FFT twice the
filter's length, and REAPER's largest FFT is 32768. Tried at 32768 with a
single-length FFT, Natural came out worse than High (a 50 Hz notch −28 dB
against −34, with half-dB ripples around it), so at 44.1 kHz and above
Natural's Highest is the same as High. Linear has no such need and goes to
32768.

## What it buys (measured, 24 kHz)

| | Normal | High | Highest |
| --- | --- | --- | --- |
| Linear, Low Cut, worst error 30-70 Hz | 1.5 dB | 0.4 dB | 0.1 dB |
| Linear, a notch a 25th of an octave wide at 50 Hz (−40 asked) | −2 dB | −6 dB | −14 dB |
| Natural, the same notch | −19 dB | −35 dB | −35 dB |

## Consequences

- Highest uses about four times the CPU of Normal while filtering (64
  pieces), and more while drawing. Not measured in REAPER.
- `options:maxmem` is unchanged; the ring, the pieces and the design
  buffer moved up (CLAUDE.md's memory map).
