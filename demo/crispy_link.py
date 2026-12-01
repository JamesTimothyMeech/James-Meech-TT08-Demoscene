# Crispy VGA board-to-board test, TT08 side.
#
# Another TT board's VGA output drives this board's ui_in, so this board's RP2040 must NOT drive ui_in.
# Copy to the board:   mpremote cp crispy_link.py :
# In the board's REPL:
#     import crispy_link as c
#     c.setup(tt)              # RP2040 leaves ui_in alone, Crispy VGA selected, noise off
#     c.noise(tt, "B")         # noise on the blue LSB; also "G", "R", "RGB", "RGB+" (+ = MSBs too), "" = off
#     c.clock(tt, 1_000_000)   # noise clock: slower gives longer horizontal streaks
#
# uio_in bits: [0] hsync noise, [1] B, [2] G, [3] R (LSBs), [4] vsync noise, [5] noise level (adds the MSBs)

from ttboard.mode import RPMode

BITS = {"B": 0b000010, "G": 0b000100, "R": 0b001000, "+": 0b100000, "H": 0b000001, "V": 0b010000}


def setup(tt, hz=25_000_000):
    tt.clock_project_stop()
    tt.mode = RPMode.ASIC_MANUAL_INPUTS     # ui_in pins become RP2040 inputs
    tt.shuttle.tt_um_crispy_vga.enable()
    tt.uio_oe_pico.value = 0b0011_1111      # the RP2040 drives the noise selects uio[5:0]; uio[7] is the chip's audio out
    tt.uio_in.value = 0                     # noise off: clean pass-through
    tt.reset_project(True)
    tt.clock_project_PWM(hz)
    tt.reset_project(False)
    print("Crispy VGA ready: mode", tt.mode_str, "| noise off | clock", tt.auto_clocking_freq)


def noise(tt, which=""):
    v = 0
    for ch in which.upper():
        v |= BITS[ch]
    tt.uio_in.value = v
    print("uio_in =", bin(v), "| noise on:", which or "nothing")


def clock(tt, hz):
    tt.clock_project_PWM(hz)
    print("noise clock", tt.auto_clocking_freq)


# Audio: Crispy VGA's uio_out[7] = uio_in[6] XOR the selected noise bits. Put the Audio PMOD in the BIDIR (uio) header.
# tone() plays a square wave from the RP2040 into uio_in[6] (GPIO27); the chip drives uio[7] (GPIO28), so the RP2040
# leaves that pin as an input. Call tone() again after noise(), because noise() rewrites the uio pins.

def tone(tt, hz=440):
    from machine import Pin, PWM
    tt.uio_oe_pico.value = 0b0111_1111      # RP2040 also drives uio[6]; uio[7] stays an input (the chip's audio out)
    if hz:
        p = PWM(Pin(27))
        p.freq(hz)
        p.duty_u16(32768)
        print("tone", hz, "Hz into uio[6]")
    else:
        Pin(27, Pin.OUT, value=0)
        print("tone off")
