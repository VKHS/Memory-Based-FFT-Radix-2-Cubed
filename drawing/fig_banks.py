"""Why the digit sum gives a memory without conflicts."""
from models.memory_based import bank_of, slot_address

from .fig_index import CELL, X0, axes, grid
from .parts import H1, SMALL, TXT, W, new


def draw(T):
    c = new(T, 510, "Conflict-free bank map",
            "Left: the bank is the high digit of the address, and the eight words of a stage-2 butterfly lie in one bank. "
            "Middle: the bank is the digit sum modulo 8, and every row and every column holds all eight banks. "
            "Right: the same map seen as eight memories of eight words.")
    y0, b = 104, 3
    maps = [lambda a1, a0: a1, lambda a1, a0: bank_of(8 * a1 + a0, 6, 8)]
    heads = [("a", "Simple map: conflicts", "bank $= a_1$"),
             ("b", "Digit-sum map: no conflicts", "bank $= (a_1+a_0)\\,\\mathrm{mod}\\,8$"),
             ("c", "The eight memories", "row $= a_1$; the table shows the address $a$")]
    for x, (letter, t, sub) in zip(X0, heads):
        c.text(x, 34, letter, H1, T.ink3, weight=600)
        c.text(x + 20, 34, t, H1, T.ink, weight=600)
        c.text(x + 20, 55, sub, TXT, T.ink2)
    for x, f in zip(X0, maps):
        axes(c, T, x, y0, CELL, "a_1", "a_0")
        grid(c, T, x, y0, CELL, lambda a, d, f=f: str(f(a, d)), lambda a, d, f=f: T.data[f(a, d)],
             lambda a, d, f=f: T.on_data[f(a, d)], weight=600)
        c.rect(x + b * CELL - 1.5, y0 - 1.5, CELL + 3, 8 * CELL + 3, None, T.ink, 2, 5)
        c.rect(x - 1.5, y0 + b * CELL - 1.5, 8 * CELL + 3, CELL + 3, None, T.ink, 2, 5, dash="5 3")
    # c: physical view
    x = X0[2]
    where = {}
    for a in range(64):
        where[bank_of(a, 6, 8), a >> 3] = a
    for i in range(8):
        c.rect(x + i * CELL + 0.75, y0 - 22, CELL - 1.5, 17, T.data[i], None, 0, 3)
        c.ctext(x + (i + 0.5) * CELL, y0 - 13.5, str(i), SMALL, T.on_data[i], 600)
        c.ctext(x - 11, y0 + (i + 0.5) * CELL, str(i), SMALL, T.ink2)
    c.text(x + 8 * CELL + 5, y0 - 9, "bank", SMALL, T.ink)
    c.ctext(x - 13, y0 + 8 * CELL + 11, "row", SMALL, T.ink)
    grid(c, T, x, y0, CELL, lambda r, j: str(where[j, r]), lambda r, j: T.tint[j])
    for m in range(8):
        a = slot_address(6, 0, b, m)
        j, r = bank_of(a, 6, 8), a >> 3
        c.rect(x + j * CELL + 1.5, y0 + r * CELL + 1.5, CELL - 3, CELL - 3, None, T.ink, 2, 4)
    c.rect(x - 1.5, y0 + b * CELL - 1.5, 8 * CELL + 3, CELL + 3, None, T.ink, 2, 5, dash="5 3")
    # verdicts
    y = y0 + 8 * CELL + 44
    c.line(24, y - 18, W - 24, y - 18, T.hair, 1)

    def verdict(x, yv, solid, title, banks, text, good):
        c.rect(x, yv - 10, 18, 13, None, T.ink, 1.8, 3, dash=None if solid else "4 2.5")
        c.text(x + 25, yv, title, TXT, T.ink, weight=600)
        if banks:
            for i, j in enumerate(banks):
                c.rect(x + 25 + i * 17, yv + 9, 15, 15, T.data[j], None, 0, 3)
                c.ctext(x + 32.5 + i * 17, yv + 16.5, str(j), SMALL, T.on_data[j], 600)
        c.text(x + 25, yv + 42, text, TXT, T.ink2)
    s1 = [slot_address(6, 0, b, m) for m in range(8)]
    s2 = [slot_address(6, 1, b, m) for m in range(8)]
    for x, f, t2, ok in ((X0[0], maps[0], "eight words in one bank: 8 clocks", False),
                         (X0[1], maps[1], "again one word from every bank", True)):
        verdict(x, y + 4, True, "stage 1, butterfly 3", [f(a >> 3, a & 7) for a in s1], "one word from every bank: 1 clock", True)
        verdict(x, y + 72, False, "stage 2, butterfly 3", [f(a >> 3, a & 7) for a in s2], t2, ok)
    x = X0[2]
    c.rect(x, y - 6, 18, 13, None, T.ink, 1.8, 3)
    c.text(x + 25, y + 4, "stage 1, butterfly 3", TXT, T.ink, weight=600)
    c.text(x + 25, y + 23, "bank $j$ is read at row", TXT, T.ink2)
    c.text(x + 25, y + 42, "$(j-b)\\,\\mathrm{mod}\\,8$", TXT, T.ink)
    c.rect(x, y + 62, 18, 13, None, T.ink, 1.8, 3, dash="4 2.5")
    c.text(x + 25, y + 72, "stage 2, butterfly 3", TXT, T.ink, weight=600)
    c.text(x + 25, y + 91, "all banks are read at row $b$", TXT, T.ink2)
    return c
