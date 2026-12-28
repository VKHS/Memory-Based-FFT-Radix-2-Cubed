"""All sixteen clocks of the memory-based radix-8 processor."""
from models.flowgraph import classify

from .machine import states, word_color
from .parts import H1, MICRO, SMALL, TXT, W, new, rotation_mark


def draw(T):
    st = states()
    c = new(T, 764, "The sixteen clocks of the memory-based radix-8 processor",
            "For every clock and every bank the address that is read, coloured by butterfly slot; the rotation; the seven "
            "twiddle exponents; and the content of the 64 addresses after 0, 4, 8, 12 and 16 clocks.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "Which address every bank delivers. The result returns to the same place", H1, T.ink, weight=600)
    x0, cw = 118, 50.5
    top, rh = 96, 25
    gap = 8
    X = lambda t: x0 + t * cw + (gap if t >= 8 else 0)
    for s in (0, 1):
        c.rect(X(8 * s) + 1, top - 45, 8 * cw - 2, 20, T.bf, None, 0, 5)
        c.ctext(X(8 * s) + 4 * cw, top - 35, f"stage {s + 1}", TXT, T.on_bf, 600)
    c.text(x0 - 12, top - 9, "clock", SMALL, T.ink3, "end")
    for j in range(8):
        c.text(x0 - 12, top + (j + 0.5) * rh + 4.5, f"bank {j}", TXT, T.ink, "end")
    for t in range(16):
        rd = st[t][1]["read"]
        c.ctext(X(t) + cw / 2, top - 13, str(t), SMALL, T.ink2)
        for m, (a, j) in enumerate(zip(rd["addr"], rd["bank"])):
            c.rect(X(t) + 1, top + j * rh + 1, cw - 2, rh - 2, T.data[m], None, 0, 4)
            c.ctext(X(t) + cw / 2, top + (j + 0.5) * rh, str(a), TXT, T.on_data[m], 600)
    y = top + 8 * rh + 16
    c.text(x0 - 12, y + 4.5, "rotation $s$", TXT, T.ink, "end")
    for t in range(16):
        c.ctext(X(t) + cw / 2, y, str(t % 8), TXT, T.ink, 500)
    yk = y + 24
    c.text(x0, yk + 4, "colour = slot $m$ of the butterfly", SMALL, T.ink2)
    for m in range(8):
        c.rect(x0 + 184 + 22 * m, yk - 8, 19, 16, T.data[m], None, 0, 3)
        c.ctext(x0 + 193.5 + 22 * m, yk, str(m), SMALL, T.on_data[m], 600)
    # twiddles
    yt = yk + 44
    c.line(24, yt - 22, W - 24, yt - 22, T.hair, 1)
    c.text(24, yt + 6, "b", H1, T.ink3, weight=600)
    c.text(44, yt + 6, "What the seven multipliers apply: exponents $b\\,m$ in stage 1, nothing in stage 2", H1, T.ink, weight=600)
    ty, th = yt + 24, 18
    for m in range(1, 8):
        yy = ty + (m - 0.5) * th
        c.text(x0 - 12, yy + 4.5, f"slot {m}", TXT, T.ink, "end")
        for t in range(16):
            e = st[t][1]["write"]["exp"][m]
            if classify(e, 64) == "one":
                c.ctext(X(t) + cw / 2, yy, "1", SMALL, T.ink3)
            else:
                rotation_mark(c, T, X(t) + cw / 2, yy, e, 64, h=15, size=SMALL, w=30)
    # snapshots
    ys = ty + 7 * th + 42
    c.line(24, ys - 22, W - 24, ys - 22, T.hair, 1)
    c.text(24, ys + 6, "c", H1, T.ink3, weight=600)
    c.text(44, ys + 6, "The 64 addresses, $a=8a_1+a_0$, while the stages run", H1, T.ink, weight=600)
    cell = 14
    pos = [44, 232, 420, 608, 796]
    caps = ["before clock 0", "after 4 clocks", "after 8 clocks", "after 12 clocks", "after 16 clocks"]
    subs = ["inputs", "stage 1 fills columns", "stage 1 is finished", "stage 2 fills rows", "$X[a_1+8a_0]$"]
    for x, t, cap, sub in zip(pos, (0, 4, 8, 12, 16), caps, subs):
        done = st[t][0]
        for a in range(64):
            fill, _ = word_color(T, a, done[a])
            c.rect(x + (a % 8) * cell + 0.6, ys + 24 + (a // 8) * cell + 0.6, cell - 1.2, cell - 1.2, fill, None, 0, 2)
        c.ctext(x + 4 * cell, ys + 24 + 8 * cell + 14, cap, TXT, T.ink, 600)
        c.ctext(x + 4 * cell, ys + 24 + 8 * cell + 31, sub, SMALL, T.ink2)
        if t < 16:
            xa = x + 8 * cell + 24
            c.wire([(xa, ys + 24 + 4 * cell), (xa + 28, ys + 24 + 4 * cell)], T.ink, 1.8, head=T.ink, size=7)
    return c
