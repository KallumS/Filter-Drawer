# 0002. Tested outside REAPER, in Audio Drawer's EEL2 interpreter

Taken 2026-12-02. Stands.

## Context

Nothing outside REAPER runs a JSFX but ysfx, which could not be built in
Audio Drawer's container. Audio Drawer wrote a strict EEL2 interpreter and
a `gfx_` mock for its tests
([its 0002](https://github.com/KallumS/Audio-Drawer/blob/main/docs/decisions/0002-tested-in-an-eel2-interpreter.md)).

## Decision

Copy them unchanged (`tests/eel.py`, `tests/gfx_mock.py`), with
`tests/check.py` pointed at this effect. The DSP is tested by putting a
click through the real code and measuring what comes out with numpy.

## Consequences

- The interpreter's `fft` keeps natural order and its `fft_permute` does
  nothing, so the code must call the permutes exactly where REAPER needs
  them; `CLAUDE.md` says where. The convolution needs none: both spectra are
  in REAPER's order and `ifft` takes that order.
- The interpreter runs about a thousand times slower than REAPER, so the
  sound suite runs at 24 kHz (a 4096-sample filter) except for one check at
  48 kHz; it takes about a minute.
- Not checked here: REAPER's compiler, LICE's drawing, the audio thread's
  timing, and the CPU a design takes.
