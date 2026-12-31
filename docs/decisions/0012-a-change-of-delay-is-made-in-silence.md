# 0012. A change of delay is made in silence, not crossfaded

Taken 2026-12-30. Stands.

## Context

Any change of filter was crossfaded. Between Natural and Linear, or two
Qualities in Linear, the two filters have different delays, so for a moment
everything was heard twice (85 ms apart at 48 kHz), and REAPER was told the
new delay while the old filter still played.

## Decision

When the delay changes, the sound fades out over 5 ms, the new filter goes
in with empty buffers and REAPER is told its delay (`lat_on`) in the same
block, and the sound fades back in once the first of it has come through.
Waveshape Drawer changes its oversampling much the same way. Changes that
keep the delay - drawing, Shift, Quality in Natural - crossfade as before.
Before anything has played, the filter asked for goes straight in, so a
project saved in Linear is right from its first sample.

## Consequences

The sound drops out for about as long as the new delay: 11 ms to Natural,
96 to 383 to Linear. The README says to choose before playing.

## Alternatives

- **Keep the buffers and fade straight back in**: a shorter gap, but going
  to Linear would play the last tenth of a second again, and the jump when
  REAPER moves the track to suit the new delay would come through as a
  click.
- **Always delay Natural as long as Linear**: no gap, but it takes away
  Natural's reason to exist.
