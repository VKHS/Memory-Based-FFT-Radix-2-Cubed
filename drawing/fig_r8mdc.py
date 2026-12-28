"""The radix-8 multi-path delay commutator and how it transposes an 8 x 8 block."""
import numpy as np

from models.flowgraph import classify
from models.pipelines import run_r8mdc

from .fig_r8sdf import name
from .parts import H1, MICRO, SMALL, TXT, W, new, rotation_mark

NOW = 11                                  # clock of the snapshot


def draw(T):
    _, tr, info = run_r8mdc(np.ones(64 * 3), 64)
    row = tr[NOW]
    c = new(T, 574, "The radix-8 multi-path delay commutator",
            "Two radix-8 butterflies, seven multipliers and a commutator made of 28 registers, an 8 by 8 rotating "
            "switch and 28 registers. Below, the position of the 64 words at four points of the commutator.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "Hardware for $N=64$, eight words per clock, at clock 11 of a running stream", H1, T.ink, weight=600)
    Y = [98 + 26 * m for m in range(8)]
    now = row["bf"][1][0]                 # transform whose stage-2 butterflies run now
    for y in Y:
        c.line(74, y, 604, y, T.edge, 1.4)
    for m, tag in enumerate(row["in"]):
        c.text(68, Y[m] + 4.5, name(tag, now), TXT, T.ink, "end")

    def unit(x, label, sub):
        c.rect(x, Y[0] - 16, 46, Y[-1] - Y[0] + 32, T.bf, None, 0, 7)
        xc, yc = x + 23, (Y[0] + Y[-1]) / 2
        c.ctext(xc, yc, label, TXT, T.on_bf, 600, rotate=-90)
        c.ctext(xc, Y[0] - 28, sub, TXT, T.ink)
    unit(86, "radix-8 butterfly 1", f"$n_0={row['bf'][0][1]}$")
    unit(546, "radix-8 butterfly 2", f"$k_0={row['bf'][1][1]}$")
    n0 = row["bf"][0][1]
    for k in range(8):
        e = n0 * k
        if k:
            c.rect(152, Y[k] - 8.5, 28, 17, T.gen, None, 0, 8.5)
            c.ctext(166, Y[k], str(e), SMALL, T.on_gen, 600)
    c.ctext(166, Y[0] - 28, "$\\times W_{64}^{e}$", TXT, T.gen_d)
    cw, ch = 13, 18

    def cell(x, y, tag):
        k0 = tag[2] // 8
        if tag[0] == now:
            c.rect(x + 0.7, y - ch / 2, cw - 1.4, ch, T.data[k0], None, 0, 2.5)
        else:
            c.rect(x + 1.2, y - ch / 2 + 0.5, cw - 2.4, ch - 1, T.bg, T.data[k0], 1.3, 2.5)
    pre, post = row["state"][0]
    xp, xq = 204, 432
    for m in range(8):
        for i, tag in enumerate(reversed(pre[m])):      # newest word on the left
            cell(xp + i * cw, Y[m], tag)
        for i, tag in enumerate(reversed(post[m])):
            cell(xq + i * cw, Y[m], tag)
    c.ctext(xp + 45, Y[0] - 28, "delays $k_0$", TXT, T.ink)
    c.ctext(xq + 45, Y[0] - 28, "delays $7-n_0$", TXT, T.ink)
    # the switch at this clock
    xs, xe = 324, 402
    c.rect(xs, Y[0] - 14, xe - xs, Y[-1] - Y[0] + 28, T.panel, T.edge, 1.2, 7)
    a, b = row["comm"][0][1], row["comm"][0][2]
    for m in range(8):
        src = a.index(b[m])
        k0 = b[m][2] // 8
        c.path(f"M{xs + 6} {Y[src]}C{(xs + xe) / 2} {Y[src]} {(xs + xe) / 2} {Y[m]} {xe - 6} {Y[m]}", None, T.data[k0], 2.4, cap="round")
    c.ctext((xs + xe) / 2, Y[0] - 28, "switch", TXT, T.ink)
    for m, (g, k) in enumerate(row["X"]):
        c.text(610, Y[m] + 4.5, f"$X[{k}]$", TXT, T.ink)
    x = 692
    notes = [
        ("Both butterflies work at every clock", ["A transform enters every 8 clocks."]),
        ("28 + 28 = 56 registers", ["$N-8$ for any $N=8^{\\nu}$."]),
        ("Seven full multipliers", ["One for each lane $k_0=1\\dots7$."]),
    ]
    y = 104
    for t, lines in notes:
        c.text(x, y, t, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 19 + 17 * i, ln, TXT, T.ink2)
        y += 52
    y += 4
    for col, txt, solid in ((T.data[4], "word for stage-2 butterfly $k_0$", True), (T.data[4], "same, next transform", False)):
        if solid:
            c.rect(x, y - 13, 12, 17, col, None, 0, 2.5)
        else:
            c.rect(x + 0.6, y - 12.4, 10.8, 15.8, T.bg, col, 1.3, 2.5)
        c.text(x + 19, y, txt, SMALL, T.ink2)
        y += 24

    # the four pictures
    yb = 340
    c.line(24, yb - 22, W - 24, yb - 22, T.hair, 1)
    c.text(24, yb + 6, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 6, "The commutator turns rows into columns. Lanes run downwards, clocks to the right", H1, T.ink, weight=600)
    cw, chh = 13.2, 17
    names = ["leaving butterfly 1", "after the delays $k_0$", "after the switch", "entering butterfly 2"]
    xs = [40, 268, 496, 724]
    top = yb + 60
    for p, (x0, nm) in enumerate(zip(xs, names)):
        c.text(x0, yb + 32, f"{p + 1}", TXT, T.ink3, weight=600)
        c.text(x0 + 13, yb + 32, nm, TXT, T.ink, weight=600)
        c.rect(x0, top - 2, 15 * cw, 8 * chh + 4, T.panel, None, 0, 4)
        for t in (0, 7, 14):
            c.ctext(x0 + (t + 0.5) * cw, top - 11, str(t), MICRO, T.ink3)
        for t in range(15):
            words = tr[t]["comm"][0][p]
            for lane, tag in enumerate(words):
                if tag and tag[0] == 0:
                    k0, n = tag[2] // 8, tag[2] % 8
                    c.rect(x0 + t * cw + 0.5, top + lane * chh + 0.5, cw - 1, chh - 1, T.data[k0], None, 0, 2.5)
                    c.ctext(x0 + (t + 0.5) * cw, top + (lane + 0.5) * chh, str(n), MICRO, T.on_data[k0], 600)
        if p < 3:
            xa = x0 + 15 * cw + 4
            c.wire([(xa, top + 4 * chh), (xa + 21, top + 4 * chh)], T.ink, 1.8, head=T.ink, size=7)
    c.text(40, top + 8 * chh + 24, "Colour = $k_0$, number = $n_0$. In 1 every lane holds one $k_0$; in 4 every clock holds one $k_0$: the eight words of one stage-2 butterfly.",
           TXT, T.ink2)
    return c
