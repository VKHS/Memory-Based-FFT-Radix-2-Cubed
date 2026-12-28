"""The memory-based radix-8 processor at one clock of stage 1."""
from .machine import CW, LANE, banks, exponents, rotator, states
from .parts import H1, SMALL, TXT, W, new

B = 3


def frame(c, T, top, bottom, x_left, x_right, xs_in):
    """Write-back bus from the right end of the lanes round to the memory."""
    c.wire([(x_right, top), (x_right, bottom), (x_left, bottom), (x_left, top)], T.ink, 4.5, r=12)


def draw(T):
    st = states()
    done, row = st[B]
    rd = row["read"]
    c = new(T, 504, "The memory-based radix-8 processor",
            "Eight memory banks of eight words feed a read rotator, one radix-8 butterfly, seven multipliers and a "
            "write rotator; the results return to the addresses they came from. Shown at clock 3 of stage 1.")
    c.text(24, 34, "The whole machine for $N=64$ at clock 3: stage 1, butterfly $b=3$", H1, T.ink, weight=600)
    top = 110
    Y = [top + m * LANE for m in range(8)]
    bottom = Y[-1] + 48
    xb, xr, xf, xm, xw, xe = 78, 294, 400, 486, 528, 640
    # write-back bus
    c.wire([(xe, top), (xe, bottom), (36, bottom), (36, top)], T.ink, 4, r=12)
    c.circle(xe, top, 2, T.ink)
    c.circle(36, top, 2, T.ink)
    for y in Y:
        c.line(xb + 8 * CW, y, xe, y, T.edge, 1.4)
        c.wire([(36, y), (xb - 22, y)], T.ink, 1.5, head=T.ink, size=6)
    c.ctext((36 + xe) / 2, bottom + 17, "write-back: eight results to the same eight addresses, in place", TXT, T.ink2)
    banks(c, T, xb, top, done, rd["addr"])
    c.ctext(xb + 4 * CW, top - 27, "eight banks, eight rows each", TXT, T.ink)
    s = B
    rotator(c, T, xr, 62, top, [(m + s) % 8 for m in range(8)], [T.data[B]] * 8, "read rotator")
    c.rect(xf, top - 16, 46, 7 * LANE + 32, T.bf, None, 0, 7)
    c.ctext(xf + 23, top + 3.5 * LANE, "radix-8 butterfly", TXT, T.on_bf, 600, rotate=-90)
    e = [B * m for m in range(8)]
    exponents(c, T, xm, top, e)
    c.ctext(xm, top - 27, "$\\times W_{64}^{bm}$", TXT, T.gen_d)
    rotator(c, T, xw, 62, top, [(j - s) % 8 for j in range(8)], [T.data[(j - s) % 8] for j in range(8)], "write rotator")
    # slot numbers
    for m, y in enumerate(Y):
        c.ctext(xf - 21, y - 8, str(m), SMALL, T.ink2)
    c.ctext(xf - 21, top - 27, "$m$", TXT, T.ink)
    # what the colours say
    x = 700
    y = 90
    def item(y, draw_it, a, b):
        draw_it(y)
        c.text(x + 34, y + 4, a, TXT, T.ink, weight=600)
        c.text(x + 34, y + 21, b, TXT, T.ink2)
        return y + 50
    y = item(y, lambda y: c.rect(x, y - 9, 23, 19, T.tint[4], None, 0, 3), "Before stage 1", "colour = $n_0$, its butterfly")
    y = item(y, lambda y: c.rect(x, y - 9, 23, 19, T.data[4], None, 0, 3), "After stage 1", "colour = $k_0$, its next butterfly")
    y = item(y, lambda y: c.rect(x, y - 9, 23, 19, T.tint[3], T.ink, 2, 4), "Read now", "the eight words of butterfly 3")
    # address generator
    yg = bottom + 44
    c.line(24, yg - 8, W - 24, yg - 8, T.hair, 1)
    c.text(24, yg + 18, "Address generator: a counter $(\\text{stage},\\,b)$ and one adder per bank", TXT, T.ink, weight=600)
    cols = [(24, "", ["stage 1", "stage 2"]), (110, "bank $j$ reads row", ["$(j-b)\\,\\mathrm{mod}\\,8$", "$b$"]),
            (270, "slot $m$ takes bank", ["$(m+b)\\,\\mathrm{mod}\\,8$", "$(m+b)\\,\\mathrm{mod}\\,8$"]),
            (440, "twiddle exponent", ["$b\\,m$", "$0$"]),
            (580, "bank $j$ gets result of slot", ["$(j-b)\\,\\mathrm{mod}\\,8$", "$(j-b)\\,\\mathrm{mod}\\,8$"])]
    for xc, h, vals in cols:
        c.text(xc, yg + 44, h, SMALL, T.ink3)
        for i, v in enumerate(vals):
            c.text(xc, yg + 66 + 21 * i, v, TXT, T.ink, weight=600 if xc == 24 else 400)
    x = 700
    c.text(x, 252, "What replaced the pipeline", TXT, T.ink, weight=600)
    for i, ln in enumerate(["The second butterfly is gone: this one", "runs stage 1 and then stage 2.",
                            "The delays are gone: a word waits at its", "address, for any number of clocks.",
                            "The switch became two rotators that", "turn by $b$."]):
        c.text(x, 272 + 17 * i, ln, TXT, T.ink2)
    return c
