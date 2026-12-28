"""The 8 x 8 index map of the radix-8 FFT and what it does to a single tone."""
import numpy as np

from models.flowgraph import classify, octrev, radix8_twiddles, run_radix8

from .parts import H1, MICRO, SMALL, TXT, W, new, rotation_key

CELL = 29
X0 = (46, 362, 678)
TONE = 11


def axes(c, T, x, y, cell, down, across, size=SMALL):
    for i in range(8):
        c.ctext(x + (i + 0.5) * cell, y - 9, str(i), size, T.ink2)
        c.ctext(x - 11, y + (i + 0.5) * cell, str(i), size, T.ink2)
    c.text(x + 8 * cell + 6, y - 5, f"${across}$", TXT, T.ink)
    c.ctext(x - 11, y + 8 * cell + 11, f"${down}$", TXT, T.ink)


def grid(c, T, x, y, cell, label, fill, color=None, size=TXT, weight=500):
    for a1 in range(8):
        for a0 in range(8):
            f = fill(a1, a0)
            c.rect(x + a0 * cell + 0.75, y + a1 * cell + 0.75, cell - 1.5, cell - 1.5, f, None, 0, 3)
            s = label(a1, a0)
            if s:
                c.ctext(x + (a0 + 0.5) * cell, y + (a1 + 0.5) * cell, s, size,
                        color(a1, a0) if color else T.ink, weight)


def draw(T):
    c = new(T, 664, "The 8 by 8 index map",
            "Three 8 by 8 tables: the input index n = 8 n1 + n0, the twiddle exponents n0 k0 and the output "
            "index k = k0 + 8 k1. Below, the magnitudes of a tone at k = 11 in the same three tables.")
    y0 = 104
    e = radix8_twiddles(64)[0]
    titles = [
        ("a", "Input", "$n = 8n_1+n_0$"),
        ("b", "After stage 1", "twiddle exponents $n_0k_0$"),
        ("c", "After stage 2", "$k = k_0+8k_1$"),
    ]
    for x, (letter, t, sub) in zip(X0, titles):
        c.text(x, 34, letter, H1, T.ink3, weight=600)
        c.text(x + 20, 34, t, H1, T.ink, weight=600)
        c.text(x + 20, 55, sub, TXT, T.ink2)
    # a: input index, one butterfly of stage 1 per column
    axes(c, T, X0[0], y0, CELL, "n_1", "n_0")
    grid(c, T, X0[0], y0, CELL, lambda a, b: str(8 * a + b), lambda a, b: T.tint[b])
    # b: twiddle exponents
    axes(c, T, X0[1], y0, CELL, "k_0", "n_0")
    kind = lambda a, b: classify(int(e[8 * a + b]), 64)
    fill = {"one": T.panel, "mj": T.panel, "w8": T.w8, "general": T.gen}
    ink = {"one": T.ink3, "mj": T.ink, "w8": T.on_w8, "general": T.on_gen}
    grid(c, T, X0[1], y0, CELL, lambda a, b: str(int(e[8 * a + b])), lambda a, b: fill[kind(a, b)],
         lambda a, b: ink[kind(a, b)])
    c.rect(X0[1] + 4 * CELL + 1.4, y0 + 4 * CELL + 1.4, CELL - 2.8, CELL - 2.8, None, T.mj, 1.4, 3)
    # c: output index, one butterfly of stage 2 per row
    axes(c, T, X0[2], y0, CELL, "k_0", "k_1")
    grid(c, T, X0[2], y0, CELL, lambda a, b: str(octrev(8 * a + b, 2)), lambda a, b: T.tint[a])
    # butterfly 3 in both stages
    b = 3
    for x in X0[:2]:
        c.rect(x + b * CELL - 1, y0 - 1, CELL + 2, 8 * CELL + 2, None, T.ink, 1.8, 5)
    for x in X0[1:]:
        c.rect(x - 1, y0 + b * CELL - 1, 8 * CELL + 2, CELL + 2, None, T.ink, 1.8, 5, dash="5 3")
    for x in X0[1:]:
        xa = x - 58
        c.wire([(xa, y0 + 4 * CELL), (xa + 30, y0 + 4 * CELL)], T.ink, 2, head=T.ink, size=9)
    yc = y0 + 8 * CELL + 36
    c.text(X0[0] + 20, yc, "Stage 1 works down the columns:", TXT, T.ink2)
    c.text(X0[0] + 20, yc + 17, "one 8-point DFT for each $n_0$", TXT, T.ink2)
    c.text(X0[1] + 20, yc, "then every word is multiplied", TXT, T.ink2)
    c.text(X0[1] + 20, yc + 17, "by $W_{64}^{e}$; the table shows $e$", TXT, T.ink2)
    c.text(X0[2] + 20, yc, "Stage 2 works along the rows:", TXT, T.ink2)
    c.text(X0[2] + 20, yc + 17, "one 8-point DFT for each $k_0$", TXT, T.ink2)
    rotation_key(c, T, 228, yc + 47)
    # the tone
    yt, s = 482, 18
    c.line(X0[0] - 20, yt - 38, W - 20, yt - 38, T.hair, 1)
    c.text(X0[0], yt - 12, "d", H1, T.ink3, weight=600)
    c.text(X0[0] + 20, yt - 12, "The same tables for one tone, $x[n]=e^{j2\\pi\\cdot 11n/64}$: magnitude of every word",
           H1, T.ink, weight=600)
    x = np.exp(2j * np.pi * TONE * np.arange(64) / 64)
    _, shots = run_radix8(x, snapshots=True)
    words = ["64 words of", "8 words of", "1 word of"]
    notes = [["magnitude 1", "", "Nothing is known", "about $k$ yet."],
             ["magnitude 8", "", "Row 3: the low digit", "of $k$ is 3."],
             ["magnitude 64", "", "Column 1: the high", "digit is 1.", "$k=3+8\\cdot 1=11$"]]
    for gx, shot, w0, note in zip(X0, shots, words, notes):
        mag = np.abs(shot).round(6)
        level = {0: T.panel, 1: T.tint[4], 8: T.data[4], 64: T.bf}
        inkm = {0: T.ink3, 1: T.ink, 8: T.on_data[4], 64: T.on_bf}
        grid(c, T, gx, yt + 8, s, lambda a, b: "" if mag[8 * a + b] < 0.5 else str(int(round(mag[8 * a + b]))),
             lambda a, b: level[int(round(mag[8 * a + b]))], lambda a, b: inkm[int(round(mag[8 * a + b]))],
             MICRO + 0.5, 600)
        tx = gx + 8 * s + 14
        c.text(tx, yt + 24, w0, TXT, T.ink, weight=600)
        for i, ln in enumerate(note):
            c.text(tx, yt + 41 + 17 * i, ln, TXT, T.ink if i == 0 or "=" in ln else T.ink2, weight=600 if i == 0 else 400)
    return c
