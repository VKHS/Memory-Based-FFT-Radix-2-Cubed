"""The complete 64-point radix-8 flow graph."""
from models.flowgraph import octrev, radix8_twiddles

from .parts import MICRO, SMALL, TXT, W, comb, heading, new, rotation_key, rotation_mark

PITCH, GAP = 13, 5


def row_y(p, top):
    return top + p * PITCH + (p // 8) * GAP


def draw(T):
    N = 64
    e = radix8_twiddles(N)[0]
    top = 104
    c = new(T, 990, "The 64-point radix-8 flow graph",
            "Sixty-four horizontal lines, eight radix-8 butterflies with legs eight lines apart, "
            "a column of twiddle factors, and eight radix-8 butterflies on neighbouring lines.")
    xl, xr = 74, 560
    x1 = [112 + 24 * b for b in range(8)]
    xt, x2 = 352, 462
    # stage bands
    c.rect(96, 62, 200, 912, T.panel, None, 0, 10)
    c.rect(430, 62, 64, 912, T.panel, None, 0, 10)
    c.ctext(196, 28, "Stage 1", 15.5, T.ink, 600)
    c.ctext(196, 48, "legs 8 lines apart", SMALL, T.ink2)
    c.ctext(xt, 28, "Twiddles", 15.5, T.ink, 600)
    c.ctext(xt, 48, "$W_{64}^{n_0k_0}$", TXT, T.ink2)
    c.ctext(x2, 28, "Stage 2", 15.5, T.ink, 600)
    c.ctext(x2, 48, "legs 1 line apart", SMALL, T.ink2)
    for p in range(N):
        y = row_y(p, top)
        c.line(xl, y, xr, y, T.row, 1)
        c.text(xl - 8, y + 3.6, f"$x$[{p}]", MICRO, T.ink, "end")
        c.text(xr + 8, y + 3.6, f"$X$[{octrev(p, 2)}]", MICRO, T.ink)
    for b in range(8):
        comb(c, x1[b], [row_y(b + 8 * m, top) for m in range(8)], T.data[b])
        c.circle(x1[b], 80, 8.5, T.data[b])
        c.ctext(x1[b], 80, str(b), MICRO + 0.5, T.on_data[b], 600)
    for p in range(N):
        rotation_mark(c, T, xt, row_y(p, top), int(e[p]), N, w=22)
    for b in range(8):
        ys = [row_y(8 * b + m, top) for m in range(8)]
        comb(c, x2, ys, T.data[b], 3)
        ym = (ys[3] + ys[4]) / 2
        c.circle(x2 + 17, ym, 8.5, T.data[b])
        c.ctext(x2 + 17, ym, str(b), MICRO + 0.5, T.on_data[b], 600)
    # reading guide
    x = 660
    def note(y, title, lines):
        c.text(x, y, title, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 19 + 17 * i, ln, TXT, T.ink2)
    note(118, "One line is one memory word", ["The word on line $a$ is replaced again and",
         "again, but it never leaves its line: the", "whole transform is computed in place."])
    note(236, "One comb is one butterfly", ["It takes the eight words under its dots,",
         "forms their 8-point DFT and puts the", "eight results back on the same lines.",
         "The number is the butterfly index $b$."])
    note(371, "Stage 1: $b=n_0$", ["The legs are $n_1=0\\dots7$ before the", "butterfly and $k_0=0\\dots7$ after it."])
    note(472, "Twiddles: exponent $n_0k_0$", ["15 of the 64 factors are 1 and have no", "mark. One is $-j$, four are odd multiples",
         "of 45°, 44 are general angles."])
    rotation_key(c, T, x, 556 + 8, ("general",))
    rotation_key(c, T, x, 580 + 8, ("w8",))
    rotation_key(c, T, x, 604 + 8, ("mj",))
    note(660, "Stage 2: $b=k_0$", ["Eight neighbouring lines, $n_0=0\\dots7$", "before and $k_1=0\\dots7$ after."])
    note(761, "Output order", ["Line $8k_0+k_1$ holds $X[k_0+8k_1]$: the two", "octal digits of the line number change",
         "places. Line 25 = (31)$_8$ holds", "$X$[11], and 11 = (13)$_8$."])
    return c
