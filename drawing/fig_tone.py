"""One tone through both flow graphs: three bits at once, or one bit at a time."""
import numpy as np

from models.flowgraph import run_radix2k, run_radix8

from .parts import H1, MICRO, SMALL, TXT, W, new

TONE = 11


def draw(T):
    x = np.exp(2j * np.pi * TONE * np.arange(64) / 64)
    s8 = run_radix8(x, snapshots=True)[1]
    s2 = run_radix2k(x, 3, snapshots=True)[1]
    c = new(T, 432, "One tone through radix 8 and radix 2^3",
            "Magnitudes of the 64 memory words for a tone at k = 11. Radix 8 goes from 64 to 8 to 1 word; radix 2^3 "
            "goes from 64 to 32, 16, 8, 4, 2 and 1 word.")
    cell = 13
    xs = [34 + 132 * i for i in range(7)]
    fills = [T.tint[4], None, None, None, None, None, T.bf]
    from .theme import mix
    ramp = [T.tint[4]] + [mix(T.tint[4], T.data[4], i / 3) for i in (1, 2, 3)] + [mix(T.data[4], T.bf, i / 3) for i in (1, 2, 3)]

    def table(x0, y0, shot, step):
        mag = np.abs(shot).round(6)
        n = 0
        for a in range(64):
            on = mag[a] > 0.5
            n += on
            c.rect(x0 + (a % 8) * cell + 0.6, y0 + (a // 8) * cell + 0.6, cell - 1.2, cell - 1.2,
                   ramp[step] if on else T.panel, None, 0, 2)
        assert n == 64 >> step and abs(mag.max() - 2 ** step) < 1e-6
        return n
    c.text(24, 34, "Radix 8 finds three bits of $k$ in one stage", H1, T.ink, weight=600)
    c.text(24, 232, "Radix 2³ finds one bit of $k$ in every level", H1, T.ink, weight=600)
    c.text(W - 24, 34, "tone at $k=11=(13)_8=(001\\,011)_2$", TXT, T.ink2, "end")
    y8, y2 = 54, 252
    h = 8 * cell
    for i, st in enumerate((0, 3, 6)):
        n = table(xs[st], y8, s8[i], st)
        c.ctext(xs[st] + h / 2, y8 + h + 15, "1 word" if n == 1 else f"{n} words", TXT, T.ink, 600)
        c.ctext(xs[st] + h / 2, y8 + h + 32, ["nothing known", "low digit of $k$ is 3", "$k=3+8\\cdot 1$"][i], SMALL, T.ink2)
        if i < 2:
            xa, xb = xs[st] + h + 12, xs[st + 3] - 12
            ym = y8 + h / 2
            c.wire([(xa, ym), (xb, ym)], T.ink, 1.8, head=T.ink, size=8)
            c.rect((xa + xb) / 2 - 78, ym - 15, 156, 30, T.bf, None, 0, 7)
            c.ctext((xa + xb) / 2, ym, f"stage {i + 1}: 8-point DFTs", TXT, T.on_bf, 600)
    bits = ["", "bit 0 is 1", "bit 1 is 1", "bit 2 is 0", "bit 3 is 1", "bit 4 is 0", "bit 5 is 0"]
    for st in range(7):
        n = table(xs[st], y2, s2[st], st)
        c.ctext(xs[st] + h / 2, y2 + h + 15, "1 word" if n == 1 else f"{n} words", TXT, T.ink, 600)
        c.ctext(xs[st] + h / 2, y2 + h + 32, bits[st] or "nothing known", SMALL, T.ink2)
        if st < 6:
            xa = xs[st] + h + 3
            c.wire([(xa, y2 + h / 2), (xa + 22, y2 + h / 2)], T.ink, 1.6, head=T.ink, size=6)
            c.ctext(xa + 11, y2 + h / 2 - 12, ["I", "II", "III"][st % 3], SMALL, T.ink, 600)
    c.text(24, y2 + h + 62, "Rows are $a_1$, columns are $a_0$. The last word sits at address 25 in radix 8 (octal digits of 11 reversed) and at address 52 in radix 2³ (bits of 11 reversed).",
           TXT, T.ink2)
    assert abs(s8[2][25]) > 63 and abs(s2[6][52]) > 63
    return c
