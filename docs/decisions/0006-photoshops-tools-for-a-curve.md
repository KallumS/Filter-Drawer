# 0006. Photoshop's tools, translated to a curve

Taken 2026-12-02. Stands.

## Context

Audio Drawer translated Photoshop's tools, names and keys to a waveform
([its 0004](https://github.com/KallumS/Audio-Drawer/blob/main/docs/decisions/0004-photoshops-tools-for-sound.md)).
The user asked for "something similar", drawn "with a pencil".

## Decision

Ten tools, Photoshop's keys, Audio Drawer's names where they mean the same:
Move (V), Select (M), **Pencil (N, the default)**, Brush (B), Line (U),
Eraser (E - toward 0 dB, where the sound is unchanged), Smooth (R), Smudge
(Shift+R), **Boost** (O, Photoshop's Dodge) and **Cut** (Shift+O, Burn) -
named for what they do to a frequency. Select's right handle spreads or
squeezes the selection across octaves; its top handle makes it deeper or
shallower.

Menus: Edit, Transform (Upside Down - boosts become cuts; Reverse - lows
become highs; up or down an octave; deeper, shallower, ±3 dB, center) and
**Shape** in place of Photoshop's Filter, which would be a confusing word in
a filter (Smooth, Roughen, Steps in thirds of an octave as a graphic EQ,
Ripple, Only Cuts, Only Boosts).

Left out: **Hand and Zoom** (the canvas is fixed, 0005), **Clone** (a curve
has little to copy from elsewhere in itself; Copy and Paste into a
selection do it), **Sharpen** (exaggerating a curve's detail is rarely
wanted; Deeper does it for a selection). Space is **Bypass**, to compare, as
Space plays in Audio Drawer.
