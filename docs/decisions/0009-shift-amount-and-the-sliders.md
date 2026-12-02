# 0009. Amount, Shift, Mix, Output, Phase and Bypass are REAPER's sliders

Taken 2026-12-02. Stands.

## Decision

Six REAPER sliders, shown in the window too (the bar over the canvas and
the Sound section), so each can be automated, modulated and saved by
REAPER:

| | | |
| --- | --- | --- |
| Amount | 0-200% | the curve's dB times this: 50% half as deep, 0% no filter |
| Shift | ±48 semitones | the whole curve moved in pitch - automate it to sweep any drawing (a vowel becomes a talking wah) |
| Mix | 0-100% | filtered against plain, in line (0004) |
| Output | ±24 dB | the level of what comes out |
| Phase | Natural, Linear | 0004 |
| Bypass | Off, On | the plain sound with the same delay, so switching never jumps; Space |

A slider moved in the window calls `slider_automate`, so REAPER records it
while automation is being written. Every change makes the filter again,
crossfaded (0003).

The curve itself is not automatable: it is 1024 numbers. Shift and Amount
are the two that make one curve move.
