"""From radix 2 to radix 2^3: the rotations move to the right."""
from models.flowgraph import classify, count_rotations, rotation_map

from .parts import H1, MICRO, SMALL, TXT, W, comb, new, rotation_key
from .svgkit import text_width


def chip(c, T, x, y, label, kind, w=None):
    w = w or text_width(label, 14) + 22
    fill, line, ink = {
        "general": (T.gen, None, T.on_gen), "w8": (T.w8, None, T.on_w8), "mj": (T.bg, T.mj, T.on_mj)}[kind]
    c.rect(x - w / 2, y - 14, w, 28, fill, line, 1.6, 14)
    c.ctext(x, y, label, 14, ink)
    return w


def pill(c, T, x, y, label):
    c.rect(x - 13, y - 9, 26, 18, T.gen, None, 0, 9)
    c.ctext(x, y, label, TXT, T.on_gen)


def draw(T):
    c = new(T, 744, "From radix 2 to radix 2^3",
            "A rotation with the same angle on both legs of a butterfly may move behind it. Applied to the radix-2 "
            "graph this leaves only -j after level I, only multiples of 45 degrees after level II and one full "
            "twiddle after level III. Below, the rotations on all 64 lines of both graphs.")
    # a: the rule
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "The rule", H1, T.ink, weight=600)
    y1, y2 = 82, 122
    for x0, first in ((44, True), (232, False)):
        for y in (y1, y2):
            c.line(x0, y, x0 + 140, y, T.edge, 1.4)
            pill(c, T, x0 + (34 if first else 106), y, "$\\theta$")
        comb(c, x0 + (94 if first else 44), [y1, y2], T.bf, 3, 5)
    c.ctext(208, 102, "=", 20, T.ink, 600)
    c.text(404, 76, "If both legs of a butterfly are turned by the same angle $\\theta$, the angle can be applied", TXT, T.ink2)
    c.text(404, 94, "after it instead: $e^{j\\theta}a\\pm e^{j\\theta}b=e^{j\\theta}(a\\pm b)$. An angle may therefore cross a", TXT, T.ink2)
    c.text(404, 112, "level as long as it does not contain the bit that this level combines. Level II", TXT, T.ink2)
    c.text(404, 130, "combines $p_2$, level III combines $p_3$.", TXT, T.ink2)

    # b: moving the terms
    yb = 178
    c.line(24, yb - 16, W - 24, yb - 16, T.hair, 1)
    c.text(24, yb + 12, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 12, "The exponents $e$ of $W_{64}^{e}$ in the first three levels", H1, T.ink, weight=600)
    c.text(W - 24, yb + 12, "$n_1=4p_1+2p_2+p_3$,   $k_0=q_1+2q_2+4q_3$", TXT, T.ink2, "end")
    cols = [(150, 430), (460, 690), (720, 936)]
    ya, yz = yb + 74, yb + 168
    for (x0, x1), nm in zip(cols, ("after level I", "after level II", "after level III")):
        c.rect(x0, yb + 28, x1 - x0, 176, T.panel, None, 0, 9)
        c.ctext((x0 + x1) / 2, yb + 43, nm, TXT, T.ink2)
    c.text(44, ya + 5, "radix 2", 14, T.ink, weight=600)
    c.text(44, yz + 5, "radix 2³", 14, T.ink, weight=600)
    tops = {
        "a": (196, "$16p_2q_1$", "mj"), "b": (291, "$8p_3q_1$", "w8"), "c": (381, "$n_0q_1$", "general"),
        "d": (524, "$16p_3q_2$", "mj"), "e": (628, "$2n_0q_2$", "general"), "f": (828, "$4n_0q_3$", "general"),
    }
    goal = {"a": 290, "b": 548, "c": 760, "d": 602, "e": 828, "f": 896}
    for key, (x, lab, kind) in tops.items():
        col = {"mj": T.mj, "w8": T.w8, "general": T.gen}[kind]
        gx = {"a": 290, "b": 542, "c": 772, "d": 608, "e": 826, "f": 880}[key]
        c.path(f"M{x} {ya + 15}C{x} {ya + 55} {gx} {yz - 62} {gx} {yz - 24}", None, col, 1.8)
        c.head((gx, yz - 17), (gx, yz - 28), col, 8)
    for x, lab, kind in tops.values():
        chip(c, T, x, ya, lab, kind)
    for i, x in enumerate((243, 336)):
        c.ctext(x, ya, "+", 14, T.ink2)
    c.ctext(576, ya, "+", 14, T.ink2)
    chip(c, T, 290, yz, "$16p_2q_1$", "mj", 120)
    chip(c, T, 575, yz, "$8p_3(q_1+2q_2)$", "w8", 150)
    chip(c, T, 828, yz, "$n_0(q_1+2q_2+4q_3)=n_0k_0$", "general", 206)
    c.ctext(290, yz + 28, "$1$ or $-j$", TXT, T.ink2)
    c.ctext(575, yz + 28, "$1,\\,W_8,\\,-j$ or $W_8^3$", TXT, T.ink2)
    c.ctext(828, yz + 28, "the radix-8 twiddle", TXT, T.ink2)

    # c: maps
    yc = 424
    c.line(24, yc - 18, W - 24, yc - 18, T.hair, 1)
    c.text(24, yc + 10, "c", H1, T.ink3, weight=600)
    c.text(44, yc + 10, "Where the rotations sit: every column is one of the 64 lines", H1, T.ink, weight=600)
    x0, dx, h = 126, 9.6, 17
    levels = ["I", "II", "III", "IV", "V"]
    xr = x0 + 64 * dx + 22
    heads = [("full", T.gen), ("$W_8$", T.w8), ("$-j$", T.mj)]
    for i, (hd, col) in enumerate(heads):
        c.ctext(xr + 22 + 58 * i, yc + 33, hd, TXT, T.ink, 600)
    y = yc + 46
    for k, nm in ((1, "Radix 2"), (3, "Radix 2³")):
        maps = rotation_map(64, k)
        c.text(24, y + 13, nm, 14, T.ink, weight=600)
        tot = [0, 0, 0]
        for s, row in enumerate(maps):
            yy = y + s * h
            c.text(x0 - 10, yy + 12.5, levels[s] if k == 1 else ["I", "II", "III", "I", "II"][s], SMALL, T.ink2, "end")
            cnt = count_rotations([row], 64)
            for p, e in enumerate(row):
                kind = classify(int(e), 64)
                x = x0 + p * dx + (p // 8) * 0.0
                if kind == "one":
                    c.rect(x + 0.6, yy + 1, dx - 1.2, h - 2, T.panel, None, 0, 1.5)
                elif kind == "mj":
                    c.rect(x + 1.2, yy + 1.6, dx - 2.4, h - 3.2, T.bg, T.mj, 1.2, 1.5)
                else:
                    c.rect(x + 0.6, yy + 1, dx - 1.2, h - 2, T.gen if kind == "general" else T.w8, None, 0, 1.5)
            for i, kd in enumerate(("general", "w8", "mj")):
                n = cnt[kd]
                tot[i] += n
                c.ctext(xr + 22 + 58 * i, yy + h / 2, str(n) if n else "–", TXT, T.ink if n else T.ink3)
        yy = y + 5 * h + 13
        c.line(xr, yy - 10, xr + 160, yy - 10, T.row, 1)
        for i, n in enumerate(tot):
            c.ctext(xr + 22 + 58 * i, yy + 1, str(n), TXT, T.ink, 600)
        full = sum(count_rotations([r], 64)["general"] > 0 for r in maps)
        c.text(x0, yy + 5, {1: "Three of the five rows contain general angles: three full multipliers in a pipeline.",
                            3: "One of the five rows contains general angles: one full multiplier in a pipeline."}[k], TXT, T.ink2)
        assert full == {1: 3, 3: 1}[k]
        y += 5 * h + 40
    rotation_key(c, T, x0, y + 8)
    return c
