# Battery-powered midnight show (two boards, no PC)

The TT07 board runs the VGA clock (`tt_um_vga_clock`). Every ~60 s it stops the video for 0.3 s (the marker), resets the
clock and sets it to 23:59:20, so midnight comes 40 s after the marker, followed by a 20 s show.

The TT08 board runs Crispy VGA and watches vsync on its `ui_in[3]`:
- after the marker, minimal crisp (blue LSB noise at 20 kHz) until midnight;
- at midnight, full crisp (`RGB+` at 100 Hz) and the Westminster chime (public domain) with 12 strikes into `uio[6]`.

Wiring is the same as in `../board_to_board.md`: the link from the TT07 OUTPUT header to the TT08 INPUT header, the Tiny VGA
PMOD and screen on the TT08 OUTPUT header, and the Audio PMOD on the TT08 BIDIR header.

## Install
- **TT07:** copy `midnight07.py` to the board and add this to the end of `main.py`:
  `import midnight07; midnight07.run(tt)`
- **TT08:** copy `midnight08.py` to the board, add `import midnight08; midnight08.run(tt)` to the end of `main.py`, and set
  `config.ini` `[DEFAULT]`: `project = tt_um_crispy_vga`, `mode = ASIC_MANUAL_INPUTS`, `force_shuttle = tt08`.
  With that config it never drives `ui_in`, so it is safe to power up with the link attached.

Ctrl-C in either board's REPL stops the loop. To skip it at power-up, create an empty `/no_midnight` file on the board. Power both boards from the same power bank, because some banks switch off at low current.
