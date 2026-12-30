"""Film: the radix-8 butterfly first as a closed block, then opened into the three levels of radix 2^3.

A card is one word. Its eight fields stand for the eight inputs of the butterfly; a hand shows
that the input is part of the word, and the angle with which it enters.
"""
import cmath
import math

import numpy as np

from models.flowgraph import bitrev, twiddle

from .film import Film, Soft, W, smooth
from .svgkit import num
from .theme import mix

LANE, TOP = 43, 150
Y = [TOP + LANE * m for m in range(8)]
CW, CH, F = 126, 31, 14.8                 # card and field
X = (95, 315, 535, 755)                  # centres of the cards: input, after level I, II, III
PAIR = (4, 2, 1)
TURNS = {1: {6: 2, 7: 2}, 2: {3: 2, 5: 1, 7: 3}}            # exponents of W8 after the levels I and II
# time in steps
IN, OUT = 0.6, 3.2                       # closed: the words enter and leave the block
OPEN = 5.0                               # the block opens, the words are back at the input
GO = (7.0, 9.5, 12.0)                    # the words start for level I, II, III
END = 16.0


def contents():
    """How the eight inputs enter each word: 8 x 8 matrices before level I and after every level."""
    M = np.eye(8, dtype=complex)
    out = [M.copy()]
    for level, d in enumerate(PAIR, start=1):
        for m in range(8):
            if not m & d:
                a, b = M[m].copy(), M[m + d].copy()
                M[m], M[m + d] = a + b, a - b
        for m, e in TURNS.get(level, {}).items():
            M[m] *= twiddle(e, 8)
        out.append(M.copy())
    return out


def look(S, level, m):
    """Fill and outline: the colour of n0 = 3, deeper after every level; the results have the colour of their k0."""
    if level == 3:
        return S.full[bitrev(m, 3)], S.line[bitrev(m, 3)]
    return mix(S.pale[3], S.full[3], (0, 0.35, 0.7)[level]), S.line[3]


def card(f, S, T, row, fill, line):
    """One word with its eight fields."""
    c = f.c
    key = ("card", fill, tuple((round(cmath.phase(v) / (math.pi / 4)) % 8 if abs(v) > 1e-9 else None) for v in row))

    def draw():
        c.rect(-CW / 2, -CH / 2, CW, CH, fill, line, 1.2, 7)
        for i, v in enumerate(row):
            x = (i - 3.5) * F
            if abs(v) < 1e-9:
                c.circle(x, 0, 1.3, mix(T.ink3, fill, 0.35))
                continue
            a = cmath.phase(v)
            c.circle(x, 0, 6.6, "#ffffff", None, opacity=0.78)
            c.line(x - 1.4 * math.cos(a), 1.4 * math.sin(a), x + 5.6 * math.cos(a), -5.6 * math.sin(a), T.ink, 1.9, cap="round")
    f.symbol(key, draw)


def film(T):
    S = Soft(T)
    f = Film(T, 568, "Opening the radix-8 butterfly",
             "Film. Eight words enter a closed radix-8 butterfly and leave it as eight results. Then the block opens: three levels of "
             "radix-2 butterflies. After level I every word contains two inputs, after level II four, after level III all eight.",
             END, 1.75, start=END - 0.3, unit="step", still=14.2)
    c = f.c
    M = contents()
    c.text(28, 40, "From radix 8 to radix 2³: the butterfly opens", 18, T.ink, weight=600)
    c.text(28, 62, "A card is one word. Its eight fields are the eight inputs; a hand means that this input is in the word, the angle is its factor.", 13.5, T.ink2)
    lines = [(END - 0.45, IN, "Eight words wait at the input. Each contains one sample."),
             (IN, OUT + 1.2, "Radix 8: the block is closed. Eight words go in, eight finished results come out, and nothing is seen in between."),
             (OUT + 1.2, GO[0], "Radix 2³ opens the block. Inside are three levels of small butterflies, each with one addition and one subtraction."),
             (GO[0], GO[1], "Level I joins words 4 lines apart. These are the first new interim results: two samples in every word."),
             (GO[1], GO[2], "Level II joins words 2 lines apart. The second new interim results contain four samples."),
             (GO[2], END - 0.45, "Level III joins neighbours. Now all eight samples are in every word: the same results as before.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.06, off - 0.06, soft=0.06, own=0)), 'opacity="0"')
        c.text(28, 92, text, 13.5, T.ink)
        f.close()
    inside(f, T, S)
    for level in range(3):               # every column keeps a copy of its words
        gone = (GO[0] + 0.02, END - 0.36) if level == 0 else (GO[level - 1] + 1.5, END - 0.36)
        f.open(f.cls(f.show(*gone, soft=0.06, own=0)), 'opacity="0"')
        for m in range(8):
            c.open(f'transform="translate({X[level]} {Y[m]})"')
            card(f, S, T, M[level][m], *look(S, level, m))
            c.close()
        f.close()
    for m in range(8):
        words(f, T, S, M, m)
    for level in range(3):               # the small butterflies light up on top of the cards
        t = GO[level]
        f.open(f.cls(f.show(t + 0.50, t + 1.02, soft=0.10, own=0)), 'opacity="0"')
        pairs(c, level, S.busy, 3, 4.2)
        f.close()
    lid(f, T, S)
    c.line(28, 492, W - 28, 492, T.hair, 1)
    shown = f.fade([(0, 0), (OPEN + 0.2, 0), (OPEN + 0.8, 1), (END - 0.6, 1), (END - 0.3, 0)], own=0)
    f.open(f.cls(shown), 'opacity="0"')
    for x, l1, l2 in ((X[0], "input", "1 sample per word"), (X[1], "after level I", "2 samples"), (X[2], "after level II", "4 samples"), (X[3], "after level III", "all 8 samples")):
        c.ctext(x, 514, l1, 14, T.ink, 600)
        c.ctext(x, 534, l2, 13, T.ink2)
    f.close()
    f.open(f.cls(f.fade([(0, 1), (OPEN + 0.1, 1), (OPEN + 0.3, 0), (END - 0.3, 0), (END - 0.1, 1)], own=0)))
    for x, l1, l2 in ((X[0], "input", "1 sample per word"), (X[3], "results", "all 8 samples")):
        c.ctext(x, 514, l1, 14, T.ink, 600)
        c.ctext(x, 534, l2, 13, T.ink2)
    f.close()
    return f


def inside(f, T, S):
    """What the closed block hides: the pairs of the three levels and the rotations between them."""
    c = f.c
    for m, y in enumerate(Y):
        c.line(28, y, X[3] + CW / 2 + 14, y, S.track, 1.5)
        c.text(X[3] + CW / 2 + 24, y + 5, f"$k_0={bitrev(m, 3)}$", 14, T.ink)
    for level, d in enumerate(PAIR):
        x = comb(level)
        c.ctext(x, TOP - 32, "level " + ("I", "II", "III")[level], 14, T.ink, 600)
        pairs(c, level, "#c4cedf", 2, 3.2)
        for m, e in TURNS.get(level + 1, {}).items():
            xx = X[level + 1] - CW / 2 - 16
            fill, line, lab = (T.bg, T.mj, "$-j$") if e == 2 else (mix(T.w8, "#ffffff", 0.2), None, "$W_8$" if e == 1 else "$W_8^3$")
            c.rect(xx - 13, Y[m] - 9, 26, 18, fill, line, 1.2, 8)
            c.ctext(xx, Y[m], lab, 11.5, T.ink, 600)


def comb(level):
    return X[level] + CW / 2 + 33


def pairs(c, level, color, wd, r):
    d = PAIR[level]
    for m in range(8):
        if not m & d:
            xx = comb(level) + (m % d - (d - 1) / 2) * 11
            c.line(xx, Y[m], xx, Y[m + d], color, wd, cap="round")
            c.circle(xx, Y[m], r, color)
            c.circle(xx, Y[m + d], r, color)


def lid(f, T, S):
    """The closed block; it lights up once and then becomes transparent."""
    c = f.c
    x0, x1 = X[0] + CW / 2 + 9, X[3] - CW / 2 - 9
    y, h = TOP - 46, 7 * LANE + 78
    f.open(f.cls(f.fade([(0, 1), (OPEN - 0.2, 1), (OPEN + 0.7, 0), (END - 0.6, 0), (END - 0.2, 1)], own=0)))
    c.rect(x0, y, x1 - x0, h, "#e9edf6", "#cfd8e6", 1.4, 16)
    c.ctext((x0 + x1) / 2, TOP + 3.5 * LANE, "radix-8 butterfly", 22, S.unit_ink, 600)
    f.open(f.cls(f.show(IN + 0.9, OUT + 0.25, soft=0.2, own=0)), 'opacity="0"')
    c.rect(x0, y, x1 - x0, h, "#7685a6", None, 0, 16)
    c.ctext((x0 + x1) / 2, TOP + 3.5 * LANE, "radix-8 butterfly", 22, "#ffffff", 600)
    f.close()
    f.close()


def words(f, T, S, M, m):
    """The word on line m in both rounds: through the closed block, then level by level."""
    c = f.c
    y = Y[m]
    hide, back = X[0] + CW / 2 + 90, X[3] - CW / 2 - 90

    def slide(t0, t1, a, b):
        return [(t0 + (t1 - t0) * i / 6, a + (b - a) * smooth(i / 6), y) for i in range(7)]
    # round 1: in, hidden, out
    pts = [(0, X[0], y)] + slide(IN, IN + 1.1, X[0], hide) + slide(OUT - 0.4, OUT + 0.6, back, X[3]) + [(OPEN + 0.25, X[3], y), (OPEN + 0.3, X[0], y)]
    for level in range(3):
        mid = comb(level)
        t = GO[level]
        pts += slide(t, t + 0.55, X[level], mid) + [(t + 0.95, mid, y)] + slide(t + 0.95, t + 1.5, mid, X[level + 1])
    pts += [(END - 0.35, X[3], y), (END - 0.3, X[0], y)]
    seen = f.fade([(0, 1), (IN + 0.9, 1), (IN + 1.1, 0), (OUT - 0.4, 0), (OUT - 0.2, 1), (OPEN - 0.1, 1), (OPEN + 0.2, 0), (OPEN + 0.35, 0), (OPEN + 0.7, 1),
                   (END - 0.65, 1), (END - 0.4, 0), (END - 0.28, 0), (END - 0.02, 1)], own=0)
    c.open(f'class="{f.cls(f.move(pts, own=0, tol=0.3), seen)}" transform="translate({num(X[0])} {num(y)})"')
    card(f, S, T, M[0][m], *look(S, 0, m))
    for level in (1, 2, 3):
        on = GO[level - 1] + 0.75
        keys = [(0, 0), (on - 0.12, 0), (on + 0.12, 1), (OPEN + 0.28 if level == 3 else END - 0.36, 1)]
        if level == 3:                   # also the result of the closed block
            keys = [(0, 0), (OUT - 0.5, 0), (OUT - 0.45, 1), (OPEN + 0.22, 1), (OPEN + 0.27, 0), (on - 0.12, 0), (on + 0.12, 1), (END - 0.36, 1), (END - 0.32, 0)]
        else:
            keys = [(0, 0), (on - 0.12, 0), (on + 0.12, 1), (END - 0.36, 1), (END - 0.32, 0)]
        f.open(f.cls(f.fade(keys, own=0)), 'opacity="0"')
        card(f, S, T, M[level][m], *look(S, level, m))
        f.close()
    c.close()


def draw(T):
    return film(T)
