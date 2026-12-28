"""The memory-based radix-2^3 processor, and the passes it needs for any power of two."""
import numpy as np

from models.flowgraph import bitrev, rotation_map
from models.memory_based import pass_radices, run_memory_fft

from .machine import CW, LANE, banks, exponents, rotator, states
from .parts import H1, MICRO, SMALL, TXT, W, comb, new, rotation_mark

B = 3


def element(c, T, x, top, lane=LANE, titles=True):
    """The opened butterfly: three levels of four radix-2 butterflies. Returns the right end."""
    w = 212
    c.rect(x, top - 16, w, 7 * lane + 32, T.bf2, T.bf, 2, 8)
    Y = [top + m * lane for m in range(8)]
    for y in Y:
        c.line(x, y, x + w, y, T.edge, 1.4)
    cols = [(x + 16, 13), (x + 101, 13), (x + 180, 0)]
    for (x0, step), d in zip(cols, (4, 2, 1)):
        for p in range(8):
            if not p & d:
                comb(c, x0 + (p % d) * step, [Y[p], Y[p + d]], T.bf, 2.6, 3.7)
    maps = rotation_map(8, 3)
    for s, xm in enumerate((x + 78, x + 146)):
        for p in range(8):
            e = maps[s][p]
            lab = {1: "$W_8$", 2: "$-j$", 3: "$W_8^3$"}.get(int(e))
            rotation_mark(c, T, xm, Y[p], int(e), 8, h=17, size=SMALL, w=27, label=lab)
    if titles:
        for xc, nm in ((x + 35, "I"), (x + 107, "II"), (x + 180, "III")):
            c.ctext(xc, top - 27, nm, TXT, T.ink, 600)
    return x + w


def draw(T):
    st = states(64, "radix2^3")
    done, row = st[B]
    rd = row["read"]
    c = new(T, 640, "The memory-based radix-2^3 processor",
            "The same banks, rotators and multipliers as in radix 8. The butterfly is opened into three levels of four "
            "radix-2 butterflies with -j and W8 rotations between them. Below, the passes for N = 64 to 4096.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "The same machine with an open butterfly, $N=64$, clock 3: stage 1, group $b=3$", H1, T.ink, weight=600)
    top = 110
    Y = [top + m * LANE for m in range(8)]
    bottom = Y[-1] + 44
    xb, xr, xp, xm, xw, xe = 78, 290, 368, 608, 646, 734
    c.wire([(xe, top), (xe, bottom), (36, bottom), (36, top)], T.ink, 4, r=12)
    c.circle(xe, top, 2, T.ink)
    c.circle(36, top, 2, T.ink)
    for y in Y:
        c.line(xb + 8 * CW, y, xe, y, T.edge, 1.4)
        c.wire([(36, y), (xb - 22, y)], T.ink, 1.5, head=T.ink, size=6)
    c.ctext((36 + xe) / 2, bottom + 17, "write-back to the same eight addresses", TXT, T.ink2)
    banks(c, T, xb, top, done, rd["addr"], element="radix2^3")
    c.ctext(xb + 4 * CW, top - 27, "eight banks, as before", TXT, T.ink)
    rotator(c, T, xr, 60, top, [(m + B) % 8 for m in range(8)], [T.data[B]] * 8, "read rotator")
    element(c, T, xp, top)
    k = [bitrev(p, 3) for p in range(8)]
    wr = row["write"]
    assert wr["exp"] == [B * v for v in k] and wr["bank"] == [(m + B) % 8 for m in range(8)]
    exponents(c, T, xm, top, wr["exp"])
    c.ctext(xm - 4, top - 27, "$\\times W_{64}^{bk_0}$", TXT, T.gen_d)
    rotator(c, T, xw, 60, top, [(j - B) % 8 for j in range(8)], [T.data[k[(j - B) % 8]] for j in range(8)], "write rotator")
    x = 762
    for y, t, lines in (
        (100, "Unchanged", ["memory, addresses, rotators,", "multipliers, clocks"]),
        (164, "Opened", ["the butterfly: every level can", "be switched off, registered", "or shared"]),
        (245, "Different order", ["slot $m$ now holds $k_0$ = $m$ with", "its three bits reversed: 0, 4,", "2, 6, 1, 5, 3, 7"]),
    ):
        c.text(x, y, t, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 17 + 16 * i, ln, TXT, T.ink2)

    # b: passes
    yb = bottom + 48
    c.line(24, yb - 14, W - 24, yb - 14, T.hair, 1)
    c.text(24, yb + 12, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 12, "Any power of two: the last pass stops after level I or level II", H1, T.ink, weight=600)
    y0 = yb + 40
    x_n, x_p, x_c, x_8 = 44, 150, 700, 850
    for xh, hd in ((x_n, "$N$"), (x_p, "passes"), (x_c, "clocks, 8 words each"), (x_8, "radix 8 alone")):
        c.text(xh, y0, hd, SMALL, T.ink3)
    for i, n in enumerate(range(6, 13)):
        N = 1 << n
        y = y0 + 20 + 25 * i
        c.text(x_n, y + 4.5, f"{N:,}" if N > 9999 else str(N), TXT, T.ink, weight=600)
        radices = pass_radices(n)
        _, _, info = run_memory_fft(np.ones(N), 8)
        for q, R in enumerate(radices):
            xq = x_p + 128 * q
            c.rect(xq, y - 10, 114, 20, T.bf2, None, 0, 5)
            for lv in range(3):
                on = R >= 2 << lv
                xl = xq + 3 + 36.5 * lv
                c.rect(xl, y - 7.5, 35, 15, T.bf if on else T.bg, None if on else T.row, 1.1, 3.5)
                c.ctext(xl + 17.5, y, ["I", "II", "III"][lv], SMALL, T.on_bf if on else T.ink3, 600 if on else 400)
        c.text(x_c, y + 4.5, f"{N // 8} × {len(radices)} = {info['clocks']}", TXT, T.ink)
        assert info["clocks"] == N // 8 * len(radices)
        ok = n % 3 == 0
        c.text(x_8, y + 4.5, "possible" if ok else "–", TXT, T.ink if ok else T.ink3)
    return c
