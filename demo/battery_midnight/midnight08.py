# TT08 standalone midnight show for Crispy VGA, started from the end of main.py at power-up. Ctrl-C stops it.
# Create /no_midnight on the board to disable it.
#
# It watches vsync on ui_in[3] (GPIO12). The TT07 board stops its video for 0.3 s at the start of each cycle, and
# midnight comes TO_MIDNIGHT seconds after the video returns. Minimal crisp until then; at midnight, full crisp and the
# Westminster chime with 12 strikes into uio_in[6] (Crispy's audio input), out to the Audio PMOD on uio[7].
#
# This board must boot in ASIC_MANUAL_INPUTS mode with force_shuttle = tt08 (see config.ini), so its RP2040 never
# drives ui_in, which the TT07 board drives through the link.
import time
import machine
from machine import Pin, PWM, Timer
from ttboard.mode import RPMode

TO_MIDNIGHT = 40
SHOW = 20
MINIMAL = ("B", 20_000)        # noise bits and noise clock before midnight ("" = clean)
MIDNIGHT = ("RGB+", 100)       # at midnight: every colour at full strength, slow enough to flash the whole screen
BITS = {"B": 0b000010, "G": 0b000100, "R": 0b001000, "+": 0b100000}

_m = machine.mem32
_B3, _E4, _FS4, _GS4, _E3 = 247, 330, 370, 415, 165
_SETS = ((_E4, _GS4, _FS4, _B3), (_E4, _FS4, _GS4, _E4), (_GS4, _E4, _FS4, _B3), (_B3, _FS4, _GS4, _E4))


def _tune(strikes):
    seq = []
    for a, b, c, d in _SETS:                  # the full-hour chime, a little faster than real time
        seq += [(a, 330), (b, 330), (c, 330), (d, 700), (0, 200)]
    seq += [(0, 500)]
    for _ in range(strikes):
        seq += [(_E3, 500), (0, 300)]
    return seq


class _Chime:
    def __init__(self):
        self.t = Timer()
        self.pwm = PWM(Pin(27))               # uio[6], Crispy's audio input
        self.pwm.duty_u16(0)
        self.on = False

    def _step(self, t=None):
        if not self.on or self.i >= len(self.seq):
            self.pwm.duty_u16(0)
            return
        f, d = self.seq[self.i]
        self.i += 1
        a = 0x40014004 + 8 * 27               # keep GPIO27 on PWM even after uio_in writes
        _m[a] = (_m[a] & ~0x1F) | 4
        if f:
            self.pwm.freq(f)
            self.pwm.duty_u16(32768)
        else:
            self.pwm.duty_u16(0)
        self.t.init(mode=Timer.ONE_SHOT, period=d, callback=self._step)

    def play(self, strikes=12):
        self.seq = _tune(strikes)
        self.i = 0
        self.on = True
        self._step()

    def stop(self):
        self.on = False
        self.t.deinit()
        self.pwm.duty_u16(0)


def _noise(tt, setting):
    bits, hz = setting
    v = 0
    for ch in bits:
        v |= BITS[ch]
    tt.uio_in.value = v
    tt.clock_project_PWM(hz)


def run(tt):
    import os
    if 'no_midnight' in os.listdir('/'):      # opt-out: create /no_midnight on the board
        print("midnight08: /no_midnight found, not starting")
        return
    tt.mode = RPMode.ASIC_MANUAL_INPUTS        # never drive ui_in
    tt.shuttle.tt_um_crispy_vga.enable()
    tt.uio_oe_pico.value = 0b0111_1111         # noise selects uio[5:0] + audio in uio[6]; uio[7] is the chip's audio out
    tt.uio_in.value = 0
    tt.reset_project(True)
    tt.clock_project_PWM(MINIMAL[1])
    tt.reset_project(False)
    chime = _Chime()
    last = [time.ticks_ms()]
    vs = Pin(12, Pin.IN)                       # ui_in[3] = vsync from the TT07 board
    def _edge(p):
        last[0] = time.ticks_ms()             # time of the latest vsync edge
    vs.irq(trigger=Pin.IRQ_RISING, handler=_edge)
    gap = lambda: time.ticks_diff(time.ticks_ms(), last[0]) > 150
    print("midnight08: waiting for the TT07 marker (Ctrl-C to stop)")
    try:
        while True:
            _noise(tt, MINIMAL)
            while not gap():                    # video running: wait for the marker gap
                time.sleep_ms(10)
            while gap():                        # wait for the video to come back
                time.sleep_ms(5)
            t0 = time.ticks_ms()
            print("midnight08: cycle start")
            while time.ticks_diff(time.ticks_ms(), t0) < TO_MIDNIGHT * 1000:
                time.sleep_ms(20)
            _noise(tt, MIDNIGHT)
            chime.play(12)
            print("midnight08: MIDNIGHT")
            while time.ticks_diff(time.ticks_ms(), t0) < (TO_MIDNIGHT + SHOW - 1) * 1000:
                time.sleep_ms(50)
            chime.stop()
    finally:
        chime.stop()
        tt.uio_in.value = 0
        vs.irq(handler=None)
