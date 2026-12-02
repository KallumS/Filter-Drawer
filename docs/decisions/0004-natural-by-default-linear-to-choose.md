# 0004. Natural phase by default, Linear to choose

Taken 2026-12-02. Stands.

## Context

An FIR made straight from a curve (zero phase, centred) keeps every
frequency's timing, but is delayed by half its length - 85 ms at 48 kHz -
and rings before sharp sounds. A minimum-phase FIR with the same response
(made through the cepstrum) behaves as an analogue filter does: no
pre-echo, the least delay possible.

Convolving with an 8192-sample filter in one go would add another 8192
samples (170 ms) of delay.

## Decision

- **Natural** (minimum phase) is the default; **Linear** is the other
  choice, on the bar over the canvas and as REAPER's Phase slider.
- The filter is cut into **16 pieces** (uniformly partitioned
  overlap-save), so the delay is one piece: 512 samples, **10.7 ms at
  44.1/48 kHz**. Linear adds half the filter: 96 ms. REAPER is told
  (`pdc_delay`) and lines everything up; the status line says how long.
- Left and right travel together as one complex signal (the filter is
  real), so stereo costs one FFT a block, not two.
- **Mix** and **Bypass** are made inside the filter (a click at the right
  delay added to it), so the plain sound is always exactly in line with the
  filtered, and switching never jumps in time.

## Consequences

- Natural follows the curve more closely than Linear in the lowest octave
  (tested: 0.25 dB against 1 dB), because Linear's FIR is shaped by a
  Blackman window.
- Monitoring live through the effect is 11 ms late in Natural.
