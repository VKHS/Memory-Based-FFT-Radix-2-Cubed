"""Animation: the registers of both delay-feedback pipelines over 64 clocks of a running stream."""
from .fig_r23sdf import trace as trace2
from .fig_r8sdf import trace as trace8
from .parts import H1, SMALL, TXT, W, new, times
from .registers import CELL, H, S1, S2, X_IN, X_IN2, X_MUL, X_OUT1, X_OUT2, X_S1, X_S2, cells_r2, cells_r8, word_style
from .svgkit import steps

CLOCKS, DUR = 64, 25.6
FROM = 128                               # third transform: every register is in use


def draw(T):
    t8, t2 = trace8(5), trace2(5)
    r8 = [t8[FROM + t] for t in range(CLOCKS)]
    r2 = [t2[FROM + t] for t in range(CLOCKS)]
    c = new(T, 452, "Both pipelines at work, 64 clocks",
            "Animation. The 63 registers of the radix-8 and of the radix-2^3 delay-feedback pipeline while a continuous "
            "stream runs through them. The butterflies are solid in the clocks in which they compute.")

    def flag(x, y, w, h, on, label, size=TXT, r=7):
        """A butterfly that is solid while it computes."""
        fills = [T.bf if f else T.bf2 for f in on]
        inks = [T.on_bf if f else T.ink3 for f in on]
        c.rect(x, y, w, h, fills[0], None, 0, r, inner=steps("fill", fills, DUR))
        c.text(x + w / 2, y + h / 2 + size * 0.35, label, size, inks[0], "middle", 600, inner=steps("fill", inks, DUR))

    def cell(x, y, tags, radix):
        fills = [word_style(T, tag, radix, 99)[0] for tag in tags]
        c.rect(x + 0.6, y, CELL - 1.2, H, fills[0], None, 0, 2, inner=steps("fill", fills, DUR))

    def multiplier(x, y, rows, s, kind, r):
        full = {"general": T.gen, "w8": T.w8, "mj": T.mj}[kind]
        fills = [full if row["exp"][s] else T.bg for row in rows]
        c.circle(x, y, r, fills[0], full, 1.8, inner=steps("fill", fills, DUR))

    # the clock
    c.text(24, 34, "One clock drives both pipelines", H1, T.ink, weight=600)
    x = 300
    c.text(x, 34, "octal", SMALL, T.ink2)
    for d in range(2):
        xd = x + 38 + 25 * d
        digit = [(t // 8) % 8 if d == 0 else t % 8 for t in range(CLOCKS)]
        c.rect(xd, 18, 22, 22, T.bf2, None, 0, 4, inner=steps("fill", [T.bf if v == 7 else T.bf2 for v in digit], DUR))
        for v in range(8):
            on = [int(q == v) for q in digit]
            c.text(xd + 11, 34, str(v), 14, T.ink if v < 7 else T.on_bf, "middle", 600, opacity=on[0], inner=steps("opacity", on, DUR))
    x = 420
    c.text(x, 34, "binary", SMALL, T.ink2)
    for b in range(6):
        xd = x + 44 + 25 * b + (8 if b > 2 else 0)
        bits = [(t >> (5 - b)) & 1 for t in range(CLOCKS)]
        c.rect(xd, 18, 22, 22, T.bf2, None, 0, 4, inner=steps("fill", [T.bf if v else T.bf2 for v in bits], DUR))
        for v in (0, 1):
            on = [int(q == v) for q in bits]
            c.text(xd + 11, 34, str(v), 14, T.on_bf if v else T.ink, "middle", 600, opacity=on[0], inner=steps("opacity", on, DUR))
    # radix 8
    y = 96
    ym = y + H / 2
    c.text(24, y - 22, "Radix 8: a butterfly computes when its octal digit is 7", TXT, T.ink, weight=600)
    c.line(X_IN - 8, ym, X_OUT2 + 14, ym, T.edge, 1.6)
    for boxes, s, rows in ((cells_r8(8, X_S1, S1), 0, r8), (cells_r8(1, X_S2, S2), 1, r8)):
        for i, box in enumerate(boxes):
            for q, xi in enumerate(box):
                cell(xi, y, [row["before"][s][6 - i][len(box) - 1 - q] for row in rows], 8)
    multiplier(X_MUL, ym, r8, 0, "general", 10)
    flag(X_IN - 6, y + H + 20, X_OUT1 - X_IN + 12, 30, [row["mode"][0] == "compute" for row in r8], "radix-8 butterfly 1, 24 adders")
    flag(X_IN2 - 6, y + H + 20, X_OUT2 - X_IN2 + 12, 30, [row["mode"][1] == "compute" for row in r8], "butterfly 2, 24")
    # radix 2^3
    y = 252
    ym = y + H / 2
    c.text(24, y - 22, "Radix 2³: a butterfly computes when its bit is 1", TXT, T.ink, weight=600)
    c.line(X_IN - 8, ym, X_OUT2 + 14, ym, T.edge, 1.6)
    boxes = cells_r2([32, 16, 8], X_S1, S1) + cells_r2([4, 2, 1], X_S2, S2)
    for s, box in enumerate(boxes):
        for q, xi in enumerate(box):
            cell(xi, y, [row["before"][s][0][len(box) - 1 - q] for row in r2], 2)
        L = len(box)
        x0, x1 = box[0], box[-1] + CELL
        pad = 12 if s < 3 else 8
        flag(x0 - pad, y + H + 20, x1 - x0 + 2 * pad, 30, [row["mode"][s] == "compute" for row in r2],
             ["I, 2 adders", "II, 2", "III, 2", "I", "II", "III"][s], TXT if s < 4 else SMALL, 6)
        if s in (0, 1, 3, 4):
            multiplier((x1 + boxes[s + 1][0]) / 2, ym, r2, s, "mj" if s % 3 == 0 else "w8", 7)
    multiplier(X_MUL, ym, r2, 2, "general", 10)
    # key
    yk = 366
    c.line(24, yk - 14, W - 24, yk - 14, T.hair, 1)
    c.text(24, yk + 8, "Every word has the colour of the radix-8 butterfly it waits for: pale in the first stage, full in the second, grey when it is finished.",
           TXT, T.ink2)
    c.text(24, yk + 27, "The registers are the same in number, 56 + 7, and always full. A filled circle multiplies in this clock; an empty one passes the word.",
           TXT, T.ink2)
    x = 24
    for v in range(8):
        c.rect(x, yk + 44, 20, 16, T.tint[v], None, 0, 3)
        c.rect(x + 22, yk + 44, 20, 16, T.data[v], None, 0, 3)
        c.ctext(x + 55, yk + 52, str(v), SMALL, T.ink2, 600)
        x += 76
    return c
