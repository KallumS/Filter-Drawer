# 0008. Apple's HIG and writing guidelines, as the family keeps them

Taken 2026-12-02. Stands.

## Context

"Please check the house colour scheme and HIG guidelines from my Good Idea
repo." Good Idea's
[0030](https://github.com/KallumS/Good-Idea/blob/main/docs/decisions/0030-the-windows-text-follows-apples-writing-guidelines.md)
and [0031](https://github.com/KallumS/Good-Idea/blob/main/docs/decisions/0031-apples-hig-foundations.md)
are the family's reading; Audio Drawer's
[0007](https://github.com/KallumS/Audio-Drawer/blob/main/docs/decisions/0007-apples-hig-in-a-jsfx-window.md)
built them into a window JSFX draws itself.

## Decision

Audio Drawer's widgets and rules, unchanged
([`docs/apple-hig-review.md`](../apple-hig-review.md)): every line of text
7:1 on what is under it; View > Text Size 100-200% and Cmd/Ctrl+=, - and
0; 13 points; controls 28 points tall and 12 apart, never narrower than
their label, drawn only where they fit whole; Tab round every control with
a near-white ring, Return or Space to press, arrows for a slider; a chosen
button carries an ink bar as well as the yellow; the message at the top
until Dismiss, saying what happened and what to do; Esc lets go of the
focus, then a drag, then the selection, then the message; the system's
menus with shortcuts after a tab, Cmd on a Mac; a narrow window stacks the
canvas over the tools; title-style capitals on buttons and menu items,
sentence case and full stops in hints, curly quotes, em dashes.

One addition: a slider double-clicked goes back to where it started
(Amount 100%, Shift 0, Mix 100%, Output 0 dB), as REAPER's own do.

## Consequences

- `tests/test_ui.py` checks all of it on every state it draws.
- Not met, because a JSFX cannot: VoiceOver, Dynamic Type, Increase
  Contrast, the system font; REAPER owns the window's size and title.
