<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project "Crispy VGA" takes as input the output of a standard tiny tapeout VGA project.
Crispy VGA then adds a programmable amount of random noise to the VGA signal and passes it through to the output. The uio_in[0] input sets the noise on the hsync signal. The uio_in[1] input sets the noise on the B signal. The uio_in[2] input sets the noise on the G signal. The uio_in[3] input sets the noise on the R signal. The uio_in[4] input sets the noise on the vsync. The uio_in[5] signal sets the noise level applied to the R, G, and B wires to high or low. The uio_in[0:5] inputs set the succesively increasing noise levels on the audio signal. Audio goes in on uio_in[6] and comes out on uio_out[7] with the same noise mixed in. The noise is pseudo-random, from a 16-bit generator that steps once per clock.


## How to test

Plug an existing tiny tapeout VGA project into the input of this design: connect the 8 signal pins of its output (uo_out) header to this design's input (ui_in) header, pin for pin, plus GND. Do not connect the 3V3 pins.
Plug the output of this design into a standard VGA input monitor through a Tiny VGA PMOD.
The board running this design must never drive ui_in, including while it boots: the demoboard SDK normally drives ui_in at start-up to read the chip ROM. Either boot it with the link unplugged, switch to ASIC_MANUAL_INPUTS (the SDK mode in which the RP2040 leaves ui_in alone), and only then connect the link; or set `mode = ASIC_MANUAL_INPUTS` and `force_shuttle = tt08` in its `config.ini` first, so it boots safely with the link attached. With the normal config, don't use `mpremote cp`/`run` on a linked board, because they soft-reset it.
Power up both tiny tapeout boards. The noise selects uio_in[5:0] are set in software by the RP2040 on this design's demoboard, for example with [demo/crispy_link.py](https://github.com/JamesTimothyMeech/James-Meech-TT08-Demoscene/blob/main/demo/crispy_link.py). The demoboard's DIP switches are wired to ui_in, which carries the incoming video, so they must stay OFF and cannot select the noise.
The speed of the clock sets the look of the noise: about 25 MHz gives a fine colour shift, 1 kHz gives horizontal bands, and 100 Hz flashes the whole screen.

## Demo

This design has been tested on TT08 silicon, driven by VGA projects on a TT07 board. The full instructions, wiring notes and a link check are in [demo/board_to_board.md](https://github.com/JamesTimothyMeech/James-Meech-TT08-Demoscene/blob/main/demo/board_to_board.md).
A two-board demo runs on battery power without a PC: the TT07 VGA clock counts down to midnight through Crispy VGA, which goes crispy and plays the Westminster chime at midnight. See [demo/battery_midnight](https://github.com/JamesTimothyMeech/James-Meech-TT08-Demoscene/tree/main/demo/battery_midnight).
A test for the real chip on the demoboard is in [test/chip/test_on_chip.py](https://github.com/JamesTimothyMeech/James-Meech-TT08-Demoscene/blob/main/test/chip/test_on_chip.py).

## External hardware

You will need a VGA input monitor and a second tiny tapeout board with a working VGA design that follows the standard Tiny VGA pinout, connected to this design's inputs by a board-to-board link that joins each output pin to the input pin with the matching label (o0 to i0 … o7 to i7) plus GND, with the 3V3 pins left unconnected. Jumper wires work. A Digilent 2x6 Pmod cable with gender changers alone swaps the two rows between two demoboards, so use the 2x6-to-dual-6-pin splitter at this design's end, with each 6-pin plug in the row with the matching labels. You will also need one Tiny VGA PMOD and one VGA cable for the output. An Audio PMOD on the bidirectional pins is optional, to hear the noisy audio.
