"""The complete 64-point radix-2^3 flow graph."""
from models.flowgraph import bitrev, rotation_map

from .fig_flow8 import row_y
from .parts import MICRO, SMALL, TXT, comb, new, rotation_key, rotation_mark


def draw(T):
    N = 64
    maps = rotation_map(N, 3)
    top = 112
    c = new(T, 1000, "The 64-point radix-2^3 flow graph",
            "The same 64 lines as in the radix-8 flow graph. Six levels of 32 radix-2 butterflies with legs 32, 16, 8, "
            "4, 2 and 1 lines apart; -j after level I, multiples of 45 degrees after level II, the full twiddle after "
            "level III, then the same pattern on neighbouring lines.")
    xl = 74
    pitch = {32: 5.3, 16: 5.6, 8: 6.6, 4: 8, 2: 9, 1: 0}
    x = xl + 20
    spans = []
    marks = []
    for s, d in enumerate((32, 16, 8, 4, 2, 1), start=1):
        w = pitch[d] * (d - 1)
        spans.append((x, w, d))
        x += w
        if s < 6:
            gap = 23 if s != 3 else 29
            marks.append(x + gap)
            x += 2 * gap
    xr = x + 18
    bottom = row_y(63, top)
    names = ["I", "II", "III"]
    # frames of the two octal groups
    c.rect(spans[0][0] - 11, 50, spans[2][0] + spans[2][1] - spans[0][0] + 22, bottom - 50 + 16, T.panel, None, 0, 10)
    c.rect(spans[3][0] - 10, 50, spans[5][0] - spans[3][0] + 20, bottom - 50 + 16, T.panel, None, 0, 10)
    c.ctext((spans[0][0] + spans[2][0] + spans[2][1]) / 2, 26, "Group 1 = radix-8 stage 1", 15.5, T.ink, 600)
    c.ctext((spans[3][0] + spans[5][0]) / 2 + 8, 26, "Group 2 = stage 2", 15.5, T.ink, 600)
    for p in range(N):
        y = row_y(p, top)
        c.line(xl, y, xr, y, T.row, 1)
        c.text(xl - 8, y + 3.6, f"$x$[{p}]", MICRO, T.ink, "end")
        c.text(xr + 8, y + 3.6, f"$X$[{bitrev(p, 6)}]", MICRO, T.ink)
    for s, (x0, w, d) in enumerate(spans, start=1):
        c.ctext(x0 + w / 2, 68, names[(s - 1) % 3], TXT, T.ink, 600)
        c.ctext(x0 + w / 2, 84, str(d), SMALL, T.ink2)
        for p in range(N):
            if p & d:
                continue
            b = p % 8 if s <= 3 else bitrev(p // 8, 3)
            comb(c, x0 + (p % d) * pitch[d], [row_y(p, top), row_y(p + d, top)], T.data[b], 1.7 if d > 8 else 2, 2.3 if d > 8 else 2.7)
    for s, xm in enumerate(marks):
        for p in range(N):
            e = int(maps[s][p])
            lab = {8: "$W_8$", 24: "$W_8^3$"}.get(e) if s != 2 else None
            rotation_mark(c, T, xm, row_y(p, top), e, N, w=20 if s != 2 else 21, label=lab, size=MICRO - 0.5 if lab else MICRO)
    c.text(xl - 8, 72, "level", SMALL, T.ink3, "end")
    c.text(xl - 8, 88, "distance", SMALL, T.ink3, "end")
    # guide
    x = 752

    def note(y, title, lines):
        c.text(x, y, title, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 19 + 17 * i, ln, TXT, T.ink2)
    note(126, "The same 64 lines", ["Every comb of the radix-8", "graph is now 12 two-legged", "combs of the same colour:",
         "four in level I, four in II,", "four in III."])
    note(258, "After level I: only $-j$", ["on 16 lines, where $p_2=1$", "and $q_1=1$."])
    note(341, "After level II: $W_8^{\\,p_3(q_1+2q_2)}$", ["on 24 lines: $W_8$, $-j$ or", "$W_8^3$, 8 lines each."])
    note(424, "After level III: $W_{64}^{n_0k_0}$", ["the radix-8 twiddles, but the", "rows come in the order", "$k_0=0,4,2,6,1,5,3,7$."])
    note(524, "Leg distances", ["32, 16, 8, 4, 2, 1. Their sum", "is 63. These are the delays of", "the pipeline."])
    note(624, "Output order", ["Line $a$ holds $X$[$a$ with its six", "bits reversed]. Line 52 =", "(110100)$_2$ holds $X$[11], and", "11 = (001011)$_2$."])
    rotation_key(c, T, x, 742, ("general",))
    rotation_key(c, T, x, 766, ("w8",))
    rotation_key(c, T, x, 790, ("mj",))
    return c
