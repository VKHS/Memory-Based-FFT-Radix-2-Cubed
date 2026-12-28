"""The radix-8 butterfly: symbol, inside, and the eight roots of unity."""
import math

from models.flowgraph import bitrev, rotation_map

from .parts import H1, MICRO, SMALL, TXT, W, comb, heading, new, rotation_mark


def signal_graph(c, T, x_in, x_out, ys, cols, label=True, rot=True, node=7.5):
    """The three radix-2 levels of an 8-point DFT. cols = [(x0, x1), ...] of the crossings."""
    maps = rotation_map(8, 3)
    for y in ys:
        c.line(x_in, y, x_out, y, T.edge, 1.4)
    for (x0, x1), d in zip(cols, (4, 2, 1)):
        for p in range(8):
            if not p & d:
                c.line(x0, ys[p], x1, ys[p + d], T.edge, 1.4)
                c.line(x0, ys[p + d], x1, ys[p], T.edge, 1.4)
        for p in range(8):
            minus = bool(p & d)
            c.circle(x0, ys[p], 2.2, T.edge)
            c.circle(x1, ys[p], node, T.bf if minus else T.bg, T.bf, 1.5)
            col = T.on_bf if minus else T.bf
            c.line(x1 - node * 0.45, ys[p], x1 + node * 0.45, ys[p], col, 1.6, cap="round")
            if not minus:
                c.line(x1, ys[p] - node * 0.45, x1, ys[p] + node * 0.45, col, 1.6, cap="round")
    if rot:
        for s in (0, 1):
            xm = (cols[s][1] + cols[s + 1][0]) / 2
            for p in range(8):
                e = maps[s][p]
                lab = {0: None, 1: "$W_8$", 2: "$-j$", 3: "$W_8^3$"}[e]
                rotation_mark(c, T, xm, ys[p], e, 8, h=19, size=SMALL, w=32, label=lab)


def draw(T):
    c = new(T, 452, "The radix-8 butterfly",
            "The comb symbol of an 8-point DFT, its signal flow graph with three radix-2 levels, one rotation by W8, "
            "one by W8 cubed and three by -j, and the eight roots of unity on the unit circle.")
    ys = [122 + 34 * p for p in range(8)]
    # a: the symbol
    heading(c, T, 24, 34, "a", "Symbol", "one 8-point DFT")
    for p, y in enumerate(ys):
        c.line(62, y, 176, y, T.row, 1)
        c.text(54, y + 4.4, f"$a[{p}]$", TXT, T.ink, "end")
        c.text(184, y + 4.4, f"$A[{p}]$", TXT, T.ink)
    comb(c, 119, ys, T.data[4], 3, 4.6)
    c.text(24, 412, "$A[k]=\\sum_{m=0}^{7}a[m]\\,W_8^{mk}$", 15, T.ink)
    # b: inside
    xb = 268
    heading(c, T, xb, 34, "b", "Inside: three radix-2 levels")
    cols = [(326, 392), (454, 520), (582, 634)]
    for (x0, x1), name, legs in zip(cols, ("Level I", "Level II", "Level III"), (4, 2, 1)):
        c.ctext((x0 + x1) / 2, 70, name, TXT, T.ink, 600)
        c.ctext((x0 + x1) / 2, 88, f"legs {legs} apart", SMALL, T.ink2)
    signal_graph(c, T, 304, 662, ys, cols)
    for p, y in enumerate(ys):
        c.text(297, y + 4.4, f"$a[{p}]$", TXT, T.ink, "end")
        c.text(669, y + 4.4, f"$A[{bitrev(p, 3)}]$", TXT, T.ink)
    c.text(xb + 20, 404, "*24 complex adders*, 8 per level; *2 fixed 45° rotations*,", TXT, T.ink2)
    c.text(xb + 20, 421, "$W_8$ and $W_8^3$; three times $-j$, which costs nothing", TXT, T.ink2)
    # c: roots of unity
    xc, yc, R = 838, 200, 62
    heading(c, T, 738, 34, "c", "The eight factors", "powers of $W_8=e^{-j\\pi/4}$")
    c.line(xc - R - 14, yc, xc + R + 14, yc, T.hair, 1)
    c.line(xc, yc - R - 14, xc, yc + R + 14, T.hair, 1)
    c.circle(xc, yc, R, None, T.row, 1.2)
    names = ["$1$", "$W_8$", "$-j$", "$W_8^3$", "$-1$", "$-W_8$", "$j$", "$-W_8^3$"]
    for m in range(8):
        a = -m * math.pi / 4
        px, py = xc + R * math.cos(a), yc - R * math.sin(a)
        if m % 2:
            c.line(xc, yc, px, py, T.w8, 1.6)
            c.circle(px, py, 6, T.w8)
        else:
            c.circle(px, py, 6, T.bg, T.mj, 1.6)
        lx, ly = xc + (R + 23) * math.cos(a), yc - (R + 19) * math.sin(a)
        c.ctext(lx, ly, names[m], TXT, T.ink)
    y = 324
    c.circle(746, y - 4, 5, T.bg, T.mj, 1.5)
    c.text(758, y, "free: swap and sign", TXT, T.ink2)
    c.circle(746, y + 18, 5, T.w8)
    c.text(758, y + 22, "fixed: two real adders,", TXT, T.ink2)
    c.text(758, y + 39, "then two constants $1/\\sqrt 2$", TXT, T.ink2)
    c.text(738, 404, "$(a+jb)W_8=$", 14, T.ink)
    c.text(738, 424, "$[(a+b)+j(b-a)]/\\sqrt 2$", 14, T.ink)
    return c
