# Test the real TT08 Crispy VGA chip on the Tiny Tapeout demoboard, against a bit-exact model of src/project.v.
#
# 1. Unplug anything from the ui_in, uo_out and uio headers (including any board-to-board link) and turn the
#    ui_in DIP switches OFF. This test drives ui_in from the RP2040.
# 2. Copy this file to the board:   mpremote cp test/chip/test_on_chip.py :
# 3. In the board's REPL, where `tt` already exists, run:
#        import test_on_chip
#        test_on_chip.run(tt)
#
# For 3000 clock cycles it sets random VGA inputs (ui_in) and noise selects (uio_in[6:0]), then checks uo_out and
# the audio output uio_out[7] against the model. It prints PASS or FAIL, then a summary.

from ttboard.mode import RPMode

MACRO = "tt_um_crispy_vga"


class CrispyModel:
    """The design's 16-bit noise generator and its output mixing, bit for bit."""

    def __init__(self):
        self.state = 4356                     # value loaded while rst_n is low
        self.pcg = 0

    def clock(self):
        s = self.state
        self.pcg = ((((s >> ((s >> 13) + 3)) ^ s) * 62169) >> 8) & 0xFF
        self.state = (s * 12829 + 47989) & 0xFFFF

    def outputs(self, ui, uio):
        p = [(self.pcg >> i) & 1 for i in range(8)]
        u = [(uio >> i) & 1 for i in range(8)]
        level = u[5]                          # noise level: also adds noise to the MSBs
        # noise added to uo_out[0..7]: R1 G1 B1 vsync R0 G0 B0 hsync
        add = [p[7] & u[3] & level, p[6] & u[2] & level, p[5] & u[1] & level, p[4] & u[4],
               p[3] & u[3], p[2] & u[2], p[1] & u[1], p[0] & u[0]]
        uo = ui
        for i in range(8):
            uo ^= add[i] << i
        audio = u[6] ^ (p[0] & u[0]) ^ (p[1] & u[1]) ^ (p[2] & u[2]) ^ (p[3] & u[3]) \
            ^ (p[4] & u[4]) ^ (p[5] & u[4]) ^ (p[6] & u[5]) ^ (p[7] & u[5])
        return uo, audio


class _Rng:
    """Small xorshift so every run uses the same input sequence."""

    def __init__(self, seed):
        self.s = seed

    def byte(self):
        x = self.s
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        self.s = x
        return x & 0xFF


def run(tt, cycles=3000):
    tt.clock_project_stop()
    tt.mode = RPMode.ASIC_RP_CONTROL          # the RP2040 drives ui_in for this test
    getattr(tt.shuttle, MACRO).enable()
    tt.clock_project_stop()
    tt.uio_oe_pico.value = 0b0111_1111        # the RP2040 drives uio[6:0]; uio[7] is the chip's audio output
    tt.ui_in.value = 0
    tt.uio_in.value = 0

    model = CrispyModel()
    tt.reset_project(True)
    for _ in range(3):
        tt.clock_project_once()
    tt.reset_project(False)

    rng = _Rng(7)
    wrong = 0
    first = None
    for i in range(cycles):
        tt.clock_project_once()
        model.clock()
        ui = rng.byte()
        uio = 0b0011_1111 if i % 3 == 0 else rng.byte() & 0b0111_1111   # every third cycle: all noise on
        tt.ui_in.value = ui
        tt.uio_in.value = uio
        want_uo, want_audio = model.outputs(ui, uio)
        got_uo = int(tt.uo_out.value)
        got_audio = (int(tt.uio_out.value) >> 7) & 1
        if got_uo != want_uo or got_audio != want_audio:
            wrong += 1
            if first is None:
                first = "cycle {}: ui {:08b} uio {:08b} -> uo {:08b} (want {:08b}), audio {} (want {})".format(
                    i, ui, uio, got_uo, want_uo, got_audio, want_audio)

    tt.uio_oe_pico.value = 0
    if wrong:
        print("FAIL  {} of {} cycles wrong; first: {}".format(wrong, cycles, first))
    else:
        print("PASS  {} cycles: pass-through, noise and audio all match the model".format(cycles))
    return wrong == 0
