# Decision records

One file per decision that would otherwise have to be re-argued from scratch.
Numbered in the order they were taken, and **not rewritten afterwards**: a
decision that gets reversed keeps its record and gains a note pointing at the
one that replaced it.

What belongs here: a choice with a real alternative, where picking the other
option would have produced a visibly different codebase. `CLAUDE.md` holds
the standing rules; this holds the decisions behind them.

| | |
| --- | --- |
| [0001](0001-a-jsfx-like-audio-drawer.md) | A JSFX, built like Audio Drawer - the sound has to be filtered live |
| [0002](0002-tested-in-audio-drawers-interpreter.md) | Tested outside REAPER, in Audio Drawer's EEL2 interpreter |
| [0003](0003-the-drawing-is-the-filter.md) | The drawing is the filter: an FIR made from it, not EQ bands fitted to it |
| [0004](0004-natural-by-default-linear-to-choose.md) | Natural (minimum) phase by default, Linear to choose; 16 pieces for a short delay |
| [0005](0005-a-curve-of-1024-points.md) | The curve: 1024 points evenly in pitch, 20 Hz to 20 kHz, +24 to −60 dB |
| [0006](0006-photoshops-tools-for-a-curve.md) | Photoshop's tools, translated to a curve - and which were left out |
| [0007](0007-the-curve-in-the-accent.md) | The curve takes the accent; the spectrum takes the ramp's greys |
| [0008](0008-apples-hig-in-a-jsfx-window.md) | Apple's HIG and writing guidelines, as Good Idea and Audio Drawer keep them |
| [0009](0009-shift-amount-and-the-sliders.md) | Amount, Shift, Mix, Output, Phase and Bypass are REAPER's sliders |
| [0010](0010-quality-not-oversampling.md) | A Quality choice for finer bass, not oversampling, which a filter doesn't need |
| [0011](0011-the-window-in-eleven-themes.md) | The window in eleven themes, what changes fades, and no bar under a chosen button |
| [0012](0012-a-change-of-delay-is-made-in-silence.md) | A change of delay is made in silence, not crossfaded |
