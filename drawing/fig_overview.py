"""The six machines on one page."""
from models.flowgraph import bitrev, classify, radix8_twiddles, rotation_map

from .fig_memory23 import element
from .machine import states, word_color
from .parts import H1, SMALL, TXT, W, comb, new, times
from .registers import word_style
from .theme import mix
from .fig_r8sdf import trace as trace8
from .fig_r23sdf import trace as trace2

CARD_W, CARD_H = 262, 214
XS = (130, 406, 682)
YS = (84, 352)


def lines(c, T, x0, x1, y0, pitch):
    for p in range(64):
        c.line(x0, y0 + p * pitch, x1, y0 + p * pitch, T.row, 0.45)


def flow8(c, T, x, y):
    pitch = 2.55
    lines(c, T, x + 14, x + CARD_W - 14, y, pitch)
    e = radix8_twiddles(64)[0]
    for b in range(8):
        xs = x + 30 + 9 * b
        c.line(xs, y + b * pitch, xs, y + (56 + b) * pitch, T.data[b], 1.7)
        for m in range(8):
            c.circle(xs, y + (b + 8 * m) * pitch, 1.5, T.data[b])
    for p in range(64):
        kind = classify(int(e[p]), 64)
        if kind != "one":
            c.rect(x + 128, y + p * pitch - 1, 15, 2, T.gen if kind != "w8" else T.w8, None, 0, 1)
    for b in range(8):
        xs = x + 196
        c.line(xs, y + 8 * b * pitch, xs, y + (8 * b + 7) * pitch, T.data[b], 3)
        for m in range(8):
            c.circle(xs, y + (8 * b + m) * pitch, 1.7, T.data[b])


def flow23(c, T, x, y):
    pitch = 2.55
    lines(c, T, x + 14, x + CARD_W - 14, y, pitch)
    maps = rotation_map(64, 3)
    xs = x + 22
    step = {32: 2.2, 16: 2.2, 8: 2.5, 4: 3.2, 2: 3.2, 1: 0}
    for s, d in enumerate((32, 16, 8, 4, 2, 1), start=1):
        for p in range(64):
            if not p & d:
                b = p % 8 if s <= 3 else bitrev(p // 8, 3)
                xx = xs + (p % d) * step[d]
                c.line(xx, y + p * pitch, xx, y + (p + d) * pitch, T.data[b], 1.1)
        xs += step[d] * (d - 1)
        if s < 6:
            for p in range(64):
                kind = classify(int(maps[s - 1][p]), 64)
                if kind == "one":
                    continue
                col = {"general": T.gen, "w8": T.w8, "mj": T.mj}[kind if s == 3 or kind == "mj" else "w8"]
                if s == 3 and kind == "mj":
                    col = T.gen
                c.rect(xs + 4.2, y + p * pitch - 1, 8.6, 2 if kind != "mj" or s == 3 else 1.2, col, None, 0, 1)
            xs += 17


def strip(c, T, x, y, tags, radix, w, h, now):
    for i, tag in enumerate(reversed(tags)):
        fill, line = word_style(T, tag, radix, now)
        c.rect(x + i * w + 0.35, y, w - 0.7, h, fill, line, 0.8, 1)
    return x + len(tags) * w


def pipe8(c, T, x, y):
    row = trace8(3)[64 + 59]
    w, h = 3.2, 26
    x0, x1 = x + 16, x + CARD_W - 16
    ym = y + 66
    c.line(x0 - 8, ym, x1 + 8, ym, T.edge, 1.2)
    xx = x0
    start = xx
    for tg in reversed(row["before"][0]):
        xx = strip(c, T, xx, ym - h / 2, tg, 8, w, h, 1) + 0.9
    end1 = xx - 0.9
    c.rect(start - 2, ym + 28, end1 - start + 4, 28, T.bf, None, 0, 5)
    c.ctext((start + end1) / 2, ym + 42, "radix-8 butterfly", SMALL, T.on_bf, 600)
    times(c, T, end1 + 11, ym, "general", 7)
    xx = start2 = end1 + 22
    for tg in reversed(row["before"][1]):
        xx = strip(c, T, xx, ym - h / 2, tg, 8, w, h, 1)
    c.rect(start2 - 2, ym + 28, xx - start2 + 4, 28, T.bf, None, 0, 5)
    c.ctext((start2 + xx) / 2, ym + 42, "8", SMALL, T.on_bf, 600)
    c.ctext((start + end1) / 2, ym - 27, "7 × 8 registers", SMALL, T.ink2)
    c.ctext((start2 + xx) / 2, ym - 27, "7 × 1", SMALL, T.ink2)


def pipe23(c, T, x, y):
    row = trace2(3)[64 + 59]
    w, h = 2.6, 26
    ym = y + 66
    x0, x1 = x + 16, x + CARD_W - 16
    c.line(x0 - 8, ym, x1 + 8, ym, T.edge, 1.2)
    xx = x0
    for s, tags in enumerate(row["before"]):
        st = xx
        xx = strip(c, T, xx, ym - h / 2, tags[0], 2, w, h, 1)
        cw = max(xx - st, 7)
        c.rect((st + xx) / 2 - cw / 2, ym + 28, cw, 28, T.bf, None, 0, 3 if cw > 8 else 2)
        if s < 2:
            c.ctext((st + xx) / 2, ym + 42, ["I", "II"][s], SMALL, T.on_bf, 600)
            c.ctext((st + xx) / 2, ym - 27, ["32", "16"][s], SMALL, T.ink2)
        if s == 2:
            c.ctext((st + xx) / 2, ym + 42, "III", SMALL, T.on_bf, 600)
            c.ctext((st + xx) / 2, ym - 27, "8", SMALL, T.ink2)
        if s == 4:
            c.ctext((st + xx) / 2 - 2, ym - 27, "4, 2, 1", SMALL, T.ink2)
        if s < 5:
            kind = ("mj", "w8", "general")[s % 3]
            r = 5.5 if s % 3 != 2 else 7
            g = 6.4 if s < 3 else 5.6
            if s == 2:
                g = 9
            times(c, T, xx + g, ym, kind, r if s < 3 else 4.8)
            xx += 2 * g


def memory(c, T, x, y, elem):
    done, _ = states(64, elem)[4]
    cell = 14
    x0, y0 = x + 18, y + 18
    for a in range(64):
        fill, _ = word_color(T, a, done[a], elem)
        c.rect(x0 + (a % 8) * cell + 0.6, y0 + (a // 8) * cell + 0.6, cell - 1.2, cell - 1.2, fill, None, 0, 2)
    x1, ym = x0 + 8 * cell, y0 + 4 * cell
    xb, wb = x + 170, 60
    c.wire([(x1 + 6, ym - 30), (xb - 4, ym - 30)], T.ink, 2.6, head=T.ink, size=8)
    c.wire([(xb - 4, ym + 30), (x1 + 6, ym + 30)], T.ink, 2.6, head=T.ink, size=8)
    if elem == "radix8":
        c.rect(xb, y0, wb, 8 * cell, T.bf, None, 0, 7)
        c.ctext(xb + wb / 2, ym - 9, "radix-8", SMALL, T.on_bf, 600)
        c.ctext(xb + wb / 2, ym + 7, "butterfly", SMALL, T.on_bf, 600)
    else:
        c.rect(xb, y0, wb, 8 * cell, T.bf2, T.bf, 1.8, 7)
        for d, off, step in ((4, 9, 4.6), (2, 32, 5), (1, 49, 0)):
            for p in range(8):
                if not p & d:
                    comb(c, xb + off + (p % d) * step, [y0 + (p + 0.5) * cell, y0 + (p + d + 0.5) * cell], T.bf, 1.5, 2)
    c.ctext(x0 + 4 * cell, y0 - 11, "64 words, 8 banks", SMALL, T.ink2)


def draw(T):
    c = new(T, 596, "One transform, six machines",
            "Two rows, radix 8 and radix 2^3, and three columns: flow graph, pipeline and memory-based processor, each "
            "drawn for N = 64 with its adders, full multipliers and clocks per transform.")
    heads = [("Flow graph", "every butterfly is a unit"), ("Pipeline", "one unit per stage"),
             ("Memory-based", "one unit for all stages")]
    for x, (h, s) in zip(XS, heads):
        c.text(x + 2, 32, h, 17, T.ink, weight=600)
        c.text(x + 2, 52, s, TXT, T.ink2)
    for x, lab in zip(XS[:2], ("fold", "fold")):
        xa = x + CARD_W - 50
        c.wire([(xa, 36), (xa + 46, 36)], T.ink, 1.8, head=T.ink, size=8)
        c.ctext(xa + 20, 24, lab, SMALL, T.ink2)
    rows = [("8", None), ("2", "3")]
    for y, (big, sup) in zip(YS, rows):
        c.text(28, y + 84, "radix", TXT, T.ink2)
        w = c.text(26, y + 134, big, 56, T.ink, weight=600)
        if sup:
            c.text(26 + w + 1, y + 108, sup, 28, T.ink, weight=600)
    c.wire([(52, YS[0] + 160), (52, YS[1] + 58)], T.ink, 1.8, head=T.ink, size=8)
    c.rect(30, YS[0] + 188, 60, 38, T.bg)
    c.text(28, YS[0] + 204, "open the", SMALL, T.ink2)
    c.text(28, YS[0] + 219, "butterfly", SMALL, T.ink2)
    facts = [
        [("384", "adders"), ("48", "multipliers"), ("1", "step")],
        [("48", "adders"), ("1", "multiplier"), ("64", "clocks")],
        [("24", "adders"), ("7", "multipliers"), ("16", "clocks")],
        [("384", "adders"), ("48", "multipliers"), ("1", "step")],
        [("12", "adders"), ("1", "multiplier"), ("64", "clocks")],
        [("24 to 6", "adders"), ("7 to 1", "multipliers"), ("16 to 135", "clocks")],
    ]
    funcs = [flow8, pipe8, lambda *a: memory(*a, "radix8"), flow23, pipe23, lambda *a: memory(*a, "radix2^3")]
    for i, f in enumerate(funcs):
        x, y = XS[i % 3], YS[i // 3]
        c.rect(x, y, CARD_W, CARD_H + 18, T.panel, None, 0, 12)
        f(c, T, x, y + 14)
        yy = y + CARD_H - 4
        xs = [x + 16, x + 96, x + 184] if i != 5 else [x + 16, x + 92, x + 176]
        for xf, (v, u) in zip(xs, facts[i]):
            c.text(xf, yy - 6, v, 15, T.ink, weight=600)
            c.text(xf, yy + 9, u, SMALL, T.ink2)
    return c
