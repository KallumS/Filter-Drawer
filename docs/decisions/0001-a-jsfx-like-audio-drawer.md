# 0001. A JSFX, built like Audio Drawer

Taken 2026-12-02. Stands.

## Context

"I want something similar [to Audio Drawer] for filtering, where users can
draw their own filter curves with a pencil." Good Idea's
[0001](https://github.com/KallumS/Good-Idea/blob/main/docs/decisions/0001-a-reascript-not-a-jsfx.md)
chose a ReaScript, because it writes MIDI; Audio Drawer's
[0001](https://github.com/KallumS/Audio-Drawer/blob/main/docs/decisions/0001-a-jsfx-not-a-reascript.md)
chose a JSFX, because its sound has to play.

## Decision

A JSFX, for the same reason as Audio Drawer: a filter works on the track's
audio as it plays, and only an effect is in the audio path. Shaped as
Audio Drawer is - four files: the curve (`fd_curve`), the sound (`fd_dsp`),
the window (`fd_ui`) and the effect that joins them - and with its widgets,
menus, keys, layout and docs carried over, so the two feel like one family.

## Consequences

- The window is drawn with `gfx_`, as Audio Drawer's.
- Sliders are REAPER's own, so they can be automated (0009).
- REAPER is told the delay (`pdc_delay`) and makes up for it.
