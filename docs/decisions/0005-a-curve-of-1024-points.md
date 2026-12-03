# 0005. The curve: 1024 points, evenly in pitch

Taken 2026-12-02. Stands.

## Decision

- **1024 points** from 20 Hz to 20 kHz, spaced evenly in pitch (about 102
  an octave, so about 8.5 a semitone), as a musician hears and as every EQ
  draws: an octave is the same width anywhere.
- Each point is a gain in dB, **+24 to −60**. 0 dB passes the sound as it
  was; −60 is as good as silent. Below 20 Hz and above 20 kHz the curve
  holds its end values.
- The canvas is fixed: no zoom. All ten octaves fit at any window size, as
  in other drawing EQs; Hand and Zoom were left out (0006).
- **Amount** scales the dB (so −60 at 200% is −120) and **Shift** moves the
  whole curve in pitch when the filter is made, never the drawing itself.

## Consequences

- The history keeps the whole curve per step (8 KB), 64 steps.
- A peak narrower than a point cannot be drawn; the library's "Rings on A"
  makes each peak about a 58th of an octave wide for that reason.
