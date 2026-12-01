# Testing Crispy VGA with a real VGA source

Crispy VGA takes a VGA signal on `ui_in`, in the Tiny VGA PMOD order, and puts it back out on `uo_out` with pseudo-random
noise XORed into the bits you select. A VGA project on a second Tiny Tapeout board can drive it directly.

Tested on 2026-12-01: a TT07 board running `tt_um_rejunity_vga` (VGA Checkers) and then `tt_um_vga_clock` drove a TT08
board running `tt_um_crispy_vga`, with an 8" VGA screen and the Audio PMOD.

```
[TT07 board: VGA project] uo_out ──(8 signals + GND, NOT 3V3)──> ui_in [TT08 board: Crispy VGA] uo_out ──> Tiny VGA PMOD ──> screen
                                                                         uio[7] ──> Audio PMOD
```

## Wiring

Connect each signal pin of the source's OUTPUT header to the same signal pin of the Crispy board's INPUT header
(`o0`→`i0` … `o7`→`i7`), plus GND. **Do not connect the 3V3 pins**, because each board has its own regulator.

With the Digilent 2x6 Pmod cable and gender changers between two demoboards, the two rows come out **swapped**
(`o0-o3` lands on `i4-i7`). Use the kit's 2x6-to-dual-6-pin splitter at the Crispy end, and put each 6-pin plug into the
row with the matching labels.

## The Crispy board must never drive `ui_in`

At boot the demoboard SDK normally drives `ui_in` and reads the chip ROM through it, which fights the source board's
outputs and fails to identify the chip. Either:

- boot the Crispy board with the link unplugged, switch to `RPMode.ASIC_MANUAL_INPUTS` (the SDK mode in which the RP2040 leaves `ui_in` alone), and then connect the link; or
- set its `config.ini` `[DEFAULT]` to `mode = ASIC_MANUAL_INPUTS` and `force_shuttle = tt08`. It then boots safely with
  the link attached.

Don't use `mpremote cp`/`run` on a linked board running the normal config: it soft-resets the board and runs the boot code again.

## Checking the link before any video

Run `tt_um_factory_test` on the source board and hold it in reset. Its `uo_out` then copies its `ui_in`, so the source's
RP2040 can put any byte on the link. Read the Crispy board's `ui_in` GPIOs (9, 10, 11, 12, 17, 18, 19, 20) and send a walking 1
plus `00`, `FF`, `A5`, `5A`. All 12 patterns must match.

## Running it

On the Crispy board (`crispy_link.py` in this folder):

```python
import crispy_link as c
c.setup(tt)                # RP2040 leaves ui_in alone, Crispy VGA selected, noise off: clean pass-through
c.noise(tt, "R+")          # noise on: any of "R", "G", "B"; "+" also noises the MSBs; "" = off
c.clock(tt, 1_000)         # noise clock: 25 MHz averages into a colour shift, 1 kHz gives bands, 100 Hz flashes the screen
c.tone(tt, 440)            # a tone into uio[6]; the audio output uio[7] = tone XOR the noise (call again after noise())
```

What we saw:
- With noise off, the picture is identical to the source's.
- At a 25 MHz noise clock, per-pixel noise averages out visually into a colour shift.
- At 1 kHz there are horizontal bands, and at 100 Hz the whole screen flashes.
- The audio is a clean tone with noise off, and random hissing with noise on.

The noise is pseudo-random. It comes from the chip's 16-bit LCG, and `test/chip/test_on_chip.py` checks it bit-exact
against a model of the RTL.

`battery_midnight/` runs a two-board demo (the VGA clock counting to midnight through Crispy VGA, with a chime) without a PC.
