# Filter Drawer

Draw a filter, for REAPER. A filter is a curve - how loud each frequency
comes through, from the lowest bass to the highest treble - and a curve can
be drawn: pencil it in, paint it, smooth it, smudge it, stretch it, flip
it, with tools like Photoshop's. Whatever you draw is what you hear, as you
draw it.

![Filter Drawer: tools on the left, the curve over the spectrum in the middle, the library on the right](docs/images/filter-drawer-brush.png)

Higher on the canvas lets a frequency through louder; lower turns it down.
The middle line, 0 dB, leaves it as it was; the bottom, −60 dB, is as good
as silent; the top is 24 dB louder. Frequencies run from 20 Hz on the left
to 20 kHz on the right, an octave the same width all the way across, and
the status line names the note under the pointer: "440 Hz (A4), −6.0 dB."

Behind the curve, the **spectrum**: what comes in as a grey mountain, what
goes out as a line over it. A thin grey line under the yellow curve shows
what the filter really does - you'll only see it where it can't follow your
drawing, in very steep detail in the lowest notes.

## The tools

Photoshop's tools, with Photoshop's keys, for a curve:

| | Key | What it does to the curve |
| --- | --- | --- |
| **Move** | V | Drags the selection to other frequencies and up or down, leaving it flat behind. With nothing selected, moves the whole curve. |
| **Select** | M | Drag across to choose a range of frequencies. Drag the selection's right edge to **spread it wider or squeeze it**; its top edge to make it **deeper or shallower**. |
| **Pencil** | N | Draws exactly where you drag. |
| **Brush** | B | Paints toward the pointer with a soft edge. |
| **Line** | U | A straight line from where you start to where you let go: a steady slope, in dB an octave. |
| **Eraser** | E | Paints back toward 0 dB, where the sound is unchanged. |
| **Smooth** | R | Rounds off the curve under the brush. |
| **Smudge** | Shift+R | Pushes the curve along with the pointer, to other frequencies and up or down. |
| **Boost** | O | Raises the curve under the brush (Photoshop's Dodge). |
| **Cut** | Shift+O | Lowers it (Burn). |

`[` and `]` change the brush's size, the number keys its strength (1 for
10%, 0 for 100%). **Space** switches between the filtered and the plain
sound.

## The menus

- **File** - Reset to Flat, Keep Curve in Library.
- **Edit** - Undo and Redo (every stroke is one step, named: "Undo
  Brush"), Copy, Paste (into the selection, stretched to fit), Flatten
  (Delete), Select All, Deselect.
- **Transform** - Upside Down (boosts become cuts), Reverse (lows become
  highs), Up an Octave, Down an Octave, Deeper (twice as much), Shallower
  (half as much), Up 3 dB, Down 3 dB, Center on 0 dB.
- **Shape** - Smooth, Roughen, Steps (one level a third of an octave, as a
  graphic EQ), Ripple, Only Cuts, Only Boosts.
- **View** - Show Spectrum, and Text Size, 100% to 200% (Cmd+= and Cmd+-,
  Ctrl on Windows).
- **View → Theme**: the window in any of Kalibre's twenty colour themes:
  Midnight Yellow (as it always was), Violet Lime, Crimson Night, Obsidian,
  Silver Lagoon, Cobalt Flare, Emerald Glow, Ember Gold, Frostbite, Copper
  Tide, Plum Gold, Pebble Lemon, Graphite Tangerine, Gunmetal Blue, Slate
  Mint, Ink Azure, Chalk Apricot, Concrete Green, Steel Turquoise and Linen
  Meadow. Silver Lagoon, Pebble Lemon, Chalk Apricot, Concrete Green and Linen
  Meadow are the light ones.
- What a click changes in the window passes from how it was to how it is,
  instead of jumping. **Fades** in the same menu turns them off.

Everything works on the selection, or on the whole curve when nothing is
selected.

## The sound

| | |
| --- | --- |
| **Amount** | How much of the curve: 100% as drawn, 50% half as deep, 200% twice as deep, 0% no filter. |
| **Shift** | Moves the whole curve up or down in pitch, up to four octaves, in semitones. Automate it to sweep anything you draw - a vowel becomes a talking wah. |
| **Mix** | The filtered sound against the plain sound. |
| **Output** | The level of what comes out. |
| **Natural / Linear** | Natural, as an analogue filter: the least delay. Linear keeps every frequency's timing, with more delay and a little pre-echo before sharp sounds. |
| **Bypass** | The plain sound, to compare (Space). |
| **Quality** | Normal, High or Highest: a filter two or four times as long, for finer detail in the bass - a steep low cut closer to what you drew, a narrow notch at 50 Hz deeper. More work for your computer, and more delay in Linear. |

All seven are REAPER's own sliders, so they can be automated; drag one in
the window while writing automation and REAPER records it. Double-click a
slider to put it back.

How long Filter Drawer delays the sound, and where two qualities are the
same filter, depend on the project's sample rate:

| | 44.1 kHz | 48 kHz | 96 kHz |
| --- | --- | --- | --- |
| **Natural**, any quality | 12 ms | 11 ms | 11 ms |
| **Linear**, Normal | 104 ms | 96 ms | 96 ms |
| **Linear**, High | 197 ms | 181 ms | 181 ms |
| **Linear**, Highest | 383 ms | 352 ms | 181 ms (the same as High) |

In Natural, Highest is the same filter as High at 44.1 and 48 kHz, and at
96 kHz all three are the same: already as long as REAPER allows. REAPER
makes up for the delay, so everything stays in time on playback.

Choosing Natural or Linear, or another Quality in Linear, while the track
plays drops the sound out for about as long as the new delay: the two can't
be heard together without everything sounding twice. So choose them before
you play or record, and don't automate them mid-phrase.

**Why no oversampling?** Oversampling helps effects that add new
frequencies, like saturation, whose highest harmonics would otherwise fold
back down as harsh tones. A filter only turns frequencies up or down, and
Filter Drawer's follows your curve right to the top of the range, so
oversampling would cost CPU and delay and change nothing you'd hear.
Quality is where it can be finer: the bass.

## The library

Each curve is calculated from how such a filter is made: Flat, Low Cut,
High Cut, Band Pass, Notch, Bass Boost, Air, Tilt, Smile, Telephone, Next
Door (heard through a wall), Vowel Ah, Vowel Ee, Vowel Oo, Rings on A (a
peak on every harmonic of A, so whatever goes through rings on that note)
and Stairs.

**Mine** keeps up to eight of your own, with **Keep Current Curve**. They
are saved with the project, and in any preset you save (REAPER's + button
over the FX), which is how to take them to another project.

![Rings on A, with part of it selected](docs/images/filter-drawer-select.png)

## Installing

Needs REAPER 7.

With ReaPack: **Extensions > ReaPack > Import repositories…**, paste

    https://raw.githubusercontent.com/KallumS/Filter-Drawer/main/index.xml

then **Extensions > ReaPack > Browse packages**, find **Filter Drawer**
and install it.

By hand: copy the four files in `effects/` into one folder in REAPER's
`Effects` folder (Options > Show REAPER resource path), then add **JS:
Filter Drawer** to a track's FX.

## How it is made

A JSFX (REAPER's own effect language, EEL2), in four files: the curve and
its edits (`fd_curve.jsfx-inc`), the sound (`fd_dsp.jsfx-inc`), the window
(`fd_ui.jsfx-inc`) and the effect that joins them. The curve is made into
a filter 8192 samples long (at 44.1 or 48 kHz) each time it changes, and
the audio is run through it in 16 pieces, so the delay is short; a change
crossfades in, so drawing never clicks. The window follows Apple's Human
Interface Guidelines, in the house style of Good Idea and Audio Drawer.
`CLAUDE.md` explains the code; `docs/decisions/` why it is the way it is.

The tests run the real effect outside REAPER, in Audio Drawer's EEL2
interpreter: `tools/test.sh` (Python 3 with numpy and Pillow), 769
checks.

## Status

Version 1.4.1. It has passed every check outside REAPER, but has not yet
been run inside REAPER: if anything doesn't load or behave as described
here, that is the first thing to fix. Quality came in 1.1. Kalibre's themes and what a click changes fading came in 1.2 (22 December 2026), and its twenty themes in 1.4 (28 December).
1.4.1 (31 December) changes between Natural and Linear in a short silence, not with everything heard twice, and keeps the curve at its pitch when the sample rate changes.

## Licence

GPL 3.0, as Good Idea and Kalibre.
