# TT07 standalone midnight loop: the VGA clock counts 23:59:20 -> 00:00:00, then a ~20 s midnight show, and repeats (~1 min).
# Started from the end of main.py at power-up. Ctrl-C stops it. Create /no_midnight on the board to disable it.
#
# Each cycle starts with a 0.3 s gap in the video (the project clock stops). The TT08 board watches vsync on its
# ui_in[3] and uses the gap as its start marker, so the two boards stay in step without any extra wires.
import time
from ttboard.mode import RPMode

CLK = 31_500_000          # tt_um_vga_clock pixel clock (640x480 at 72 Hz)
TO_MIDNIGHT = 40          # seconds from the marker to 00:00:00
SHOW = 20                 # seconds of midnight show before the next cycle


def _press(tt, bit, n):
    # One 50 ms pulse on an adjust input (driven by the RP2040) = one step: the clock samples them once per video frame.
    for _ in range(n):
        tt.ui_in.value = 1 << bit
        time.sleep_ms(50)
        tt.ui_in.value = 0
        time.sleep_ms(50)


def run(tt):
    import os
    if 'no_midnight' in os.listdir('/'):      # opt-out: create /no_midnight on the board
        print("midnight07: /no_midnight found, not starting")
        return
    tt.mode = RPMode.ASIC_RP_CONTROL
    tt.shuttle.tt_um_vga_clock.enable()
    tt.uio_oe_pico.value = 0
    tt.ui_in.value = 0                    # ui_in[3] = 0 selects the Tiny VGA pinout
    print("midnight07: running (Ctrl-C to stop)")
    while True:
        tt.clock_project_stop()           # marker: the video stops for 0.3 s
        time.sleep_ms(300)
        tt.reset_project(True)            # the clock goes to 00:00:00
        tt.clock_project_PWM(CLK)
        time.sleep_ms(20)
        tt.reset_project(False)
        t0 = time.ticks_ms()
        _press(tt, 0, 23)                 # 23 hours
        _press(tt, 1, 59)                 # 59 minutes
        _press(tt, 2, 60 - TO_MIDNIGHT)   # 20 seconds, so midnight is TO_MIDNIGHT s after t0
        while time.ticks_diff(time.ticks_ms(), t0) < (TO_MIDNIGHT + SHOW) * 1000:
            time.sleep_ms(100)
