# 0003. The drawing is the filter

Taken 2026-12-02. Stands.

## Context

A drawn curve can be any shape: a cliff, a comb of narrow peaks, a vowel,
stairs. Two ways to hear it:

- **Fit EQ bands to it** (many bell filters, as a graphic EQ): no delay and
  little CPU, but a band cannot make a cliff or a −60 dB floor, and fitting
  dozens of bands that interact is slow and approximate.
- **Make an FIR from it**: sample the curve at every frequency, turn that
  into the filter's response to a click (an inverse FFT), and convolve the
  audio with it.

## Decision

The FIR. Whatever is drawn is what is heard, to within a fraction of a dB
above the lowest octave (tested: Low Cut within 0.25 dB from 30 Hz up in
Natural; the Notch 39.8 dB deep against 40 asked). The filter is 8192
samples at 44.1 or 48 kHz (4096 at 22.05 or 24 kHz, 16384 above 50 kHz),
so detail about 6 Hz wide can be followed.

The filter is made again (`design_run`) in `@block` whenever the curve or
a slider changes - at most every other piece (every 1024 samples at
48 kHz) - into the set of pieces not playing, and the next block
crossfades from old to new. Drawing is heard as it happens, and never
clicks (tested: a tone cut by a notch mid-stream, no step bigger than the
tone's own).

**What the filter really does** is measured from the FIR each time and
drawn as a thin grey line under the curve: it shows the few places (steep
detail in the lowest notes) where the filter cannot follow the drawing.

## Consequences

- There is a delay (0004).
- CPU while drawing: one design per 21 ms. Not measured in REAPER.
