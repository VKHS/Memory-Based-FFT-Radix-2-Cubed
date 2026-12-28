"""The open butterfly folded to 8, 4, 2 and 1 words per clock."""
import numpy as np

from models.memory_based import run_memory_fft

from .parts import H1, SMALL, TXT, W, comb, new, times


def regs(c, T, x, y, n, w=9, h=15):
    for i in range(n):
        c.rect(x + i * w + 0.5, y - h / 2, w - 1, h, T.card, T.edge, 1.3, 2)


def switch(c, T, x, ya, yb):
    c.line(x, ya, x, yb, T.ink2, 1.8)
    for y in (ya, yb):
        c.rect(x - 4, y - 4, 8, 8, T.bg, T.ink2, 1.8, 1)


def draw(T):
    x = np.ones(64)
    info = {P: run_memory_fft(x, P)[2] for P in (8, 4, 2, 1)}
    c = new(T, 560, "The open butterfly folded",
            "Four processing elements of the memory-based radix-2^3 processor: eight, four, two and one word per clock, "
            "with their adders, multipliers, registers, banks and clocks.")
    xs = {8: 178, 4: 366, 2: 556, 1: 752}
    mid = 152
    for P, x0 in xs.items():
        c.text(x0, 34, f"{P} word{'s' if P > 1 else ''} per clock", H1, T.ink, weight=600)
        c.text(x0, 53, {8: "a group in 1 clock", 4: "a group in 2 clocks", 2: "a group in 4 clocks",
                        1: "a group in 8 clocks"}[P], TXT, T.ink2)

    def lanes(x0, w, ys):
        for y in ys:
            c.line(x0, y, x0 + w, y, T.edge, 1.4)
    # P = 8
    x0, ys = xs[8], [mid + (i - 3.5) * 20 for i in range(8)]
    lanes(x0, 158, ys)
    for (off, step), d in zip(((8, 9), (69, 9), (118, 0)), (4, 2, 1)):
        for p in range(8):
            if not p & d:
                comb(c, x0 + off + (p % d) * step, [ys[p], ys[p + d]], T.bf, 2.4, 3.3)
    for p in (6, 7):
        times(c, T, x0 + 52, ys[p], "mj", 7)
    times(c, T, x0 + 98, ys[3], "mj", 7)
    for p in (5, 7):
        times(c, T, x0 + 98, ys[p], "w8", 7)
    for p in range(1, 8):
        times(c, T, x0 + 140, ys[p], "general", 7.5)
    # P = 4
    x0, ys = xs[4], [mid + (i - 1.5) * 34 for i in range(4)]
    lanes(x0, 168, ys)
    for i, off in ((0, 8), (1, 17)):
        comb(c, x0 + off, [ys[i], ys[i + 2]], T.bf, 2.4, 3.6)
    times(c, T, x0 + 35, ys[3], "mj", 7)
    for i in (0, 2):
        comb(c, x0 + 53, [ys[i], ys[i + 1]], T.bf, 2.4, 3.6)
    times(c, T, x0 + 71, ys[1], "mj", 7)
    for i in (2, 3):
        times(c, T, x0 + 71, ys[i], "w8", 7)
        regs(c, T, x0 + 82, ys[i], 1)
    for i, off in ((0, 100), (1, 110)):
        switch(c, T, x0 + off, ys[i], ys[i + 2])
        regs(c, T, x0 + 119, ys[i], 1)
        comb(c, x0 + 135 + 7 * i, [ys[i], ys[i + 2]], T.bf, 2.4, 3.6)
    for y in ys:
        times(c, T, x0 + 156, y, "general", 7.5)
    # P = 2
    x0, ys = xs[2], [mid - 26, mid + 26]
    lanes(x0, 178, ys)
    comb(c, x0 + 7, ys, T.bf, 2.4, 3.6)
    times(c, T, x0 + 22, ys[1], "mj", 7)
    regs(c, T, x0 + 33, ys[1], 2)
    switch(c, T, x0 + 58, *ys)
    regs(c, T, x0 + 66, ys[0], 2)
    comb(c, x0 + 91, ys, T.bf, 2.4, 3.6)
    for y in ys:
        times(c, T, x0 + 106, y, "w8", 7)
    regs(c, T, x0 + 117, ys[1], 1)
    switch(c, T, x0 + 133, *ys)
    regs(c, T, x0 + 140, ys[0], 1)
    comb(c, x0 + 155, ys, T.bf, 2.4, 3.6)
    for y in ys:
        times(c, T, x0 + 169, y, "general", 7.5)
    # P = 1
    x0, y = xs[1], mid + 14
    lanes(x0, 184, [y])
    for off, L, nm in ((4, 4, "I"), (72, 2, "II"), (124, 1, "III")):
        w = 26
        c.rect(x0 + off, y - 13, w, 26, T.bf, None, 0, 5)
        c.ctext(x0 + off + w / 2, y, nm, SMALL, T.on_bf, 600)
        yr = y - 46
        half = L * 9 / 2
        xc = x0 + off + w / 2
        c.wire([(xc + 8, y - 13), (xc + max(half + 5, 8), yr + 15), (xc + max(half + 5, 8), yr), (xc + half, yr)], T.ink2, 1.3, r=4)
        c.wire([(xc - half, yr), (xc - max(half + 5, 8), yr), (xc - max(half + 5, 8), yr + 15), (xc - 8, y - 13)], T.ink2, 1.3, r=4, head=T.ink2, size=5)
        regs(c, T, xc - half, yr, L)
    times(c, T, x0 + 48, y, "mj", 7)
    times(c, T, x0 + 111, y, "w8", 7)
    times(c, T, x0 + 166, y, "general", 7.5)
    # table
    rows = [
        ("Complex adders", lambda P: str(info[P]["adders"])),
        ("Adders at work", lambda P: "50 %" if P == 1 else "100 %"),
        ("Full multipliers", lambda P: str(info[P]["multipliers"])),
        ("$W_8$ rotators", lambda P: str(info[P]["w8_rotators"])),
        ("Registers inside", lambda P: str(info[P]["words"])),
        ("Memory banks", lambda P: str(info[P]["banks"])),
        ("Clocks, $N=64$", lambda P: str(info[P]["clocks"])),
    ]
    for P in info:                                    # check the utilisation printed below
        used = sum(info[P]["busy"]) * 2 / (info[P]["adders"] * (info[P]["clocks"] - info[P]["words"] * (P == 1) - (P == 4) - 3 * (P == 2)))
        assert abs(used - (0.5 if P == 1 else 1)) < 1e-9, (P, used)
    y = 268
    for i, (nm, f) in enumerate(rows):
        yy = y + 30 * i
        c.line(24, yy - 15, W - 24, yy - 15, T.hair, 1)
        c.text(24, yy + 5, nm, TXT, T.ink2)
        for P, x0 in xs.items():
            c.text(x0, yy + 5, f(P), 14, T.ink, weight=600)
    yy = y + 30 * 7
    c.line(24, yy - 15, W - 24, yy - 15, T.hair, 1)
    c.text(24, yy + 5, "Bank, $a=(b_5\\dots b_0)_2$", TXT, T.ink2)
    for P, x0 in xs.items():
        c.text(x0, yy + 5, {8: "$(a_1+a_0)\\,\\mathrm{mod}\\,8$", 4: "$(b_5\\oplus b_3\\oplus b_2\\oplus b_0,$",
                            2: "parity of $b_5\\dots b_0$", 1: "one memory"}[P], TXT, T.ink)
    c.text(xs[4], yy + 23, "$\\;b_4\\oplus b_1)$", TXT, T.ink)
    # key
    yk = 536
    x = 24
    comb(c, x + 5, [yk - 8, yk + 8], T.bf, 2.4, 3.3)
    x += 16 + c.text(x + 16, yk + 4, "radix-2 butterfly", SMALL, T.ink2) + 22
    switch(c, T, x + 5, yk - 7, yk + 7)
    x += 16 + c.text(x + 16, yk + 4, "switch: exchanges two lanes", SMALL, T.ink2) + 22
    regs(c, T, x, yk, 1)
    x += 15 + c.text(x + 15, yk + 4, "register", SMALL, T.ink2) + 22
    for kind, tx in (("mj", "$-j$"), ("w8", "$W_8$ rotator"), ("general", "full multiplier")):
        times(c, T, x + 7, yk, kind, 7)
        x += 20 + c.text(x + 20, yk + 4, tx, SMALL, T.ink2) + 22
    return c
