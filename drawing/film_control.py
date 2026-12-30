"""The control of the memory-based radix-2^3 processor: a counter of four bits.

The four bits stand above the parts that they control. The first one is the stage. The other three are the number b
of the butterfly; each of them switches one layer of the read rotator, which turns the lanes by 4, 2 or 1.
Addresses, slots and exponents come from models.values.memory_path.
"""
import math

from models.values import memory_path, signal

from .film import Film, Soft, smooth
from .film_land import CLOCKS, DONE, N, cell, digit, pill, ruler
from .iso import Scene
from .svgkit import num
from .theme import mix

WAIT, SECONDS = 2.0, 3.3
LAYERS = ((9.0, 11.1, 4), (11.5, 13.2, 2), (13.6, 14.9, 1))        # begin and end on the floor, lanes to turn
WHEN = ((0.19, 0.30), (0.34, 0.43), (0.47, 0.55))                  # the words pass the layers
OUT, PORT = 0.09, 0.18                   # a word leaves its place and reaches the first layer
SLOTS, BOX, TIMES, END = 15.55, (16.6, 18.6), 19.5, 20.4
IN, WORK, AWAY, FACTOR, BACK, HOME = 0.63, (0.64, 0.74), 0.745, 0.80, 0.84, 0.985
LAMPS = ((4.0, "stage"), (10.05, "$b_2$"), (12.35, "$b_1$"), (14.25, "$b_0$"))


def draw(T):
    path = memory_path(signal())
    f = Film(T, 690, "Four bits control the processor",
             "Film. A counter of four bits runs from 0 to 15. The first bit is the stage. Each of the other three bits switches one layer of the "
             "read rotator. In every clock eight words leave eight banks and arrive in the order of the butterfly's legs.",
             CLOCKS + WAIT, SECONDS, start=CLOCKS + WAIT - 0.5, active=CLOCKS, still=5.40)
    f.digits = 3
    c, S = f.c, Soft(T)
    s = Scene(c, T, 284, 210, 29.6, radius=0.42)
    c.text(28, 40, "Four bits control the processor", 18, T.ink, weight=600)
    c.text(28, 62, "One counter makes all addresses, all switch positions and all twiddle exponents.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(CLOCKS)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    for on, off, text in ((0, 8, "Stage 1: every bank opens a different row, so the eight places lie on a diagonal."), (8, 16, "Stage 2: all banks open the same row."),
                          (16, f.clocks, "The next 64 samples are loaded.")):
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        c.text(28, 88, text, 13.5, T.ink, weight=500)
        f.close()
    panel(f, T, S)
    floor(f, T, S, s, path)
    lamps(f, T, S, s)
    standing(f, T, S, s, path)
    words(f, T, S, s, path, 0)
    box(f, T, S, s)
    factors(f, T, S, s, path)
    words(f, T, S, s, path, 1)
    ruler(f, T, S)
    return f


def lanes(j, b):
    """The lane of the word from bank j in front of the rotator and behind each of its layers."""
    out = [j]
    for q, (_, _, turn) in zip((2, 1, 0), LAYERS):
        out.append((out[-1] - turn) % 8 if b >> q & 1 else out[-1])
    return out


def ribbon(s, x0, x1, j, m):
    (a, b), (p, q) = s.at(x0, j + 0.5), s.at(x1, m + 0.5)
    xc = (x0 + x1) / 2
    (a1, b1), (a2, b2) = s.at(xc, j + 0.5), s.at(xc, m + 0.5)
    return f"M{num(a)} {num(b)}C{num(a1)} {num(b1)} {num(a2)} {num(b2)} {num(p)} {num(q)}"


def bit_track(q, soft=0.03):
    """Visibility of something that is there when bit q of the counter is 1 (q = 3 is the stage)."""
    pts = [(0, 0)]
    for t in range(CLOCKS):
        a, b = (t >> q) & 1, ((t + 1) >> q) & 1 if t < CLOCKS - 1 else 0
        if a != b:
            pts += [(t + 1 - soft, a), (t + 1 + soft, b)]
    return pts


def panel(f, T, S):
    """The control word of the present clock, written as formulas."""
    c = f.c
    x, y = 640, 92
    c.rect(x, y, 292, 96, "#ffffff", "#dbe2ee", 1.1, 10)
    for i, text in enumerate(("row in bank $j$", "turn of the lanes", "twiddle exponent")):
        c.text(x + 16, y + 26 + 26 * i, text, 13, T.ink2)
    for t in range(CLOCKS):
        stage, b = divmod(t, 8)
        f.open(f.cls(f.show(t + 0.01, t + 0.99, soft=0.02, own=0)), 'opacity="0"')
        right = [f"$(j-{b})\\,\\mathrm{{mod}}\\,8$" if stage == 0 else f"${b}$",
                 f"$4\\cdot {b >> 2 & 1}+2\\cdot {b >> 1 & 1}+{b & 1}={b}$",
                 (f"${b}\\cdot k_0$" if b else "$0$") if stage == 0 else "$0$, last stage"]
        for i, text in enumerate(right):
            c.text(x + 276, y + 26 + 26 * i, text, 13.5, T.gen_d if i == 2 and stage == 0 else T.ink, "end", 600)
        f.close()


def floor(f, T, S, s, path):
    c = f.c
    s.shadow(0, 0.05, 8, 7.95, 8)
    s.shadow(8.6, -0.05, END + 0.3, 8.05, 24)
    for j in range(8):
        s.slab(0, j + 0.05, 8, j + 0.95, h=8)
        for r in range(8):
            a = 8 * r + (j - r) % 8
            s.ring(r + 0.5, j + 0.5, "#f3f6fb", S.place_line, 1)
            c.ctext(*s.at(r + 0.5, j + 0.5), str(a), 9.5, T.ink3)
        c.ctext(*s.at(-0.7, j + 0.5), str(j), 12, T.ink2, 600)
        c.ctext(*s.at(j + 0.5, 8.55), str(j), 12, T.ink2, 600)
    x, y = s.at(-1.5, 4)
    c.ctext(x - 8, y - 6, "bank", 13, T.ink2)
    x, y = s.at(4, 9.2)
    c.ctext(x - 6, y + 4, "row", 13, T.ink2)
    for t, row in enumerate(path):       # the rows that the addresses open
        f.open(f.cls(f.show(t + 0.02, t + HOME, soft=0.03, own=0)), 'opacity="0"')
        pts = sorted((cell(a) for a in row["addr"]), key=lambda p: p[1])
        d = ""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if abs(x1 - x0) <= 1:
                (p, q), (u, v) = s.at(x0, y0), s.at(x1, y1)
                d += f"M{num(p)} {num(q)}L{num(u)} {num(v)}"
        c.path(d, None, mix(S.busy, "#ffffff", 0.55), 9, cap="round")
        for a in row["addr"]:
            s.ring(*cell(a), mix(S.busy, "#ffffff", 0.82), S.busy, 1.8)
            c.ctext(*s.at(*cell(a)), str(a), 9.5, T.ink, 600)
        f.close()
    s.slab(8.6, -0.05, END + 0.3, 8.05, h=24, top="#f6f8fc", left="#dfe6f1", right="#cdd6e4")
    for m in range(8):
        for x0, x1 in ((8.6, LAYERS[0][0]), (LAYERS[0][1], LAYERS[1][0]), (LAYERS[1][1], LAYERS[2][0]), (LAYERS[2][1], END + 0.2)):
            c.line(*s.at(x0, m + 0.5), *s.at(x1, m + 0.5), S.track, 1.6)
    for q, (x0, x1, turn) in enumerate(LAYERS):
        s.poly([(x0, 0.05, 0), (x1, 0.05, 0), (x1, 7.95, 0), (x0, 7.95, 0)], "#ffffff", "#dbe2ee", 1.1)
        straight = "".join(ribbon(s, x0, x1, j, j) for j in range(8))
        turned = "".join(ribbon(s, x0, x1, j, (j - turn) % 8) for j in range(8))
        c.path(straight + turned, None, "#e3e9f3", 1.6, cap="round")
        on = bit_track(2 - q)
        f.open(f.cls(f.fade([(t, 1 - v) for t, v in on], own=0)))
        c.path(straight, None, "#93a5c4", 2.4, cap="round")
        f.close()
        f.open(f.cls(f.fade(on, own=0)), 'opacity="0"')
        c.path(turned, None, S.busy, 2.6, cap="round")
        f.close()
        s.on_side((x0 + x1) / 2, 8.05, -16.5, f"turn by {turn}", 12.5, T.ink, "middle", 500)
    s.on_side(TIMES + 0.2, 8.05, -16.5, "twiddle", 12.5, T.ink, "middle", 500)
    for m in range(8):                   # the legs of the butterfly
        s.ring(SLOTS, m + 0.5, "#ffffff", S.busy, 1.2, 0.7)
        c.ctext(*s.at(SLOTS, m + 0.5), str(m), 9.5, T.ink2, 600)


def lamps(f, T, S, s):
    """The four bits of the counter, each above the part that it controls."""
    c = f.c
    for q, (x, name) in enumerate(LAMPS):
        foot, top = s.at(x, -0.05), s.at(x, -0.05, 62)
        c.line(*foot, *top, S.busy, 2.4)
        c.circle(*foot, 3.2, S.busy)
        px, py = top
        c.rect(px - 19, py - 44, 38, 46, "#ffffff", S.busy, 2, 9)
        c.ctext(px, py - 21, "0", 27, T.ink3, 600)
        f.open(f.cls(f.fade(bit_track(3 - q), own=0)), 'opacity="0"')
        c.rect(px - 19, py - 44, 38, 46, S.busy, S.busy, 2, 9)
        c.ctext(px, py - 21, "1", 27, "#ffffff", 600)
        f.close()
        c.ctext(px, py - 56, name, 13.5, T.ink)


def coin(f, s, a, color, line=None):
    def shape():
        s.pillar(0.12, color, line, hand=False)
        f.c.ctext(0, -s.height(0.12), str(a), 10.5, f.T.ink, 600)
    f.symbol(("coin", a, color), shape)


def standing(f, T, S, s, path):
    c = f.c
    visits = {}
    for t, row in enumerate(path):
        for a in row["addr"]:
            visits.setdefault(a, []).append(t)
    load = CLOCKS + 1.0
    for a in sorted(range(N), key=lambda q: (sum(cell(q)), cell(q)[1])):
        t1, t2 = visits[a]
        X, Y = s.at(*cell(a))
        c.open(f'transform="translate({num(X)} {num(Y)})"')
        spans = [([(0, 1), (t1 + OUT, 1), (t1 + OUT + 0.004, 0), (load, 0), (load + 0.5, 1)], S.pale[a % 8], S.line[a % 8]),
                 ([(0, 0), (t1 + HOME - 0.004, 0), (t1 + HOME, 1), (t2 + OUT, 1), (t2 + OUT + 0.004, 0)], S.full[digit(a // 8)], None),
                 ([(0, 0), (t2 + HOME - 0.004, 0), (t2 + HOME, 1), (load, 1), (load + 0.5, 0)], DONE, None)]
        for pts, color, line in spans:
            f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
            coin(f, s, a, color, line)
            f.close()
        c.close()


def words(f, T, S, s, path, part):
    """The eight words of every clock: part 0 on the way into the butterfly, part 1 on the way back."""
    c = f.c
    for t, row in enumerate(path):
        b = row["group"]
        for m in range(8):
            a, j = row["addr"][m], (m + b) % 8
            x0, y0 = cell(a)
            if part == 0:
                pts = [(OUT, x0, y0, 0), (OUT + 0.03, x0, y0, 20)]
                pts += [(OUT + 0.03 + (PORT - OUT - 0.03) * i / 5, x0 + (LAYERS[0][0] - x0) * smooth(i / 5), y0, 20 * (1 - (i / 5) ** 3)) for i in range(1, 6)]
                way = lanes(j, b)
                for (xa, xb, _), (ta, tb), lane, to in zip(LAYERS, WHEN, way, way[1:]):
                    hump = 9 * min(5, abs(to - lane))
                    pts += [(ta + (tb - ta) * i / 8, xa + (xb - xa) * i / 8, 0.5 + lane + (to - lane) * smooth(i / 8), hump * math.sin(math.pi * i / 8)) for i in range(9)]
                pts += [(0.58, SLOTS, m + 0.5, 0), (0.60, SLOTS, m + 0.5, 0), (IN, BOX[0] + 0.5, m + 0.5, 0)]
                color, line = (S.pale[a % 8], S.line[a % 8]) if row["stage"] == 0 else (S.full[digit(a // 8)], None)
            else:
                pts = [(AWAY, BOX[1] + 0.35, m + 0.5, 0), (FACTOR - 0.015, TIMES, m + 0.5, 0), (FACTOR + 0.015, TIMES, m + 0.5, 0), (BACK, END, m + 0.5, 0)]
                pts += [(BACK + (HOME - BACK) * i / 12, END + (x0 - END) * smooth(i / 12), m + 0.5 + (y0 - m - 0.5) * smooth(i / 12), 104 * math.sin(math.pi * i / 12) ** 0.8) for i in range(1, 13)]
                color, line = (S.full[digit(a // 8)], None) if row["stage"] == 0 else (DONE, None)
            flat = [(t + u, *s.at(x, y, z)) for u, x, y, z in pts]
            on, off = flat[0][0], flat[-1][0]
            soft = 0.004 if part == 0 else 0.02
            seen = [(on - 0.004, 0), (on + (0 if part == 0 else 0.015), 1), (off, 1), (off + 0.004, 0)] if part else [(on - soft, 0), (on, 1), (off - 0.01, 1), (off, 0)]
            c.open(f'class="{f.cls(f.flight(flat, seen, own=0))}" transform="translate({num(flat[0][1])} {num(flat[0][2])})" opacity="0"')
            coin(f, s, a, color, line)
            c.close()


def box(f, T, S, s):
    """The butterfly as a closed block; its three levels are drawn on the lid."""
    c = f.c
    x0, x1 = BOX
    h = 14
    arcs = ""
    for q in range(3):
        x = x0 + 0.52 + 0.62 * q
        d = 4 >> q
        for m in range(8):
            if not m & d:
                (p, r), (u, v) = s.at(x, m + 0.5, h), s.at(x, m + d + 0.5, h)
                (g, w) = s.at(x - 0.12 * d, m + d / 2 + 0.5, h)
                arcs += f"M{num(p)} {num(r)}Q{num(g)} {num(w)} {num(u)} {num(v)}"
    s.slab(x0, 0.0, x1, 8.0, h=h, z=h, top="#e9edf6", left="#c9d3e3", right="#b7c3d7", line="#cfd8e6")
    c.path(arcs, None, "#aebbd0", 1.6, cap="round")
    pts = [(0, 0)]
    for t in range(CLOCKS):
        a, b = WORK
        pts += [(t + a - 0.02, 0), (t + a + 0.01, 1), (t + b, 1), (t + b + 0.04, 0)]
    f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
    s.slab(x0, 0.0, x1, 8.0, h=h, z=h, top=mix(S.busy, "#ffffff", 0.12), left=S.busy, right=mix(S.busy, T.bf, 0.4), line=S.busy)
    c.path(arcs, None, "#ffffff", 1.8, cap="round")
    f.close()
    s.on_side((x0 + x1) / 2, 8.05, -16.5, "butterfly", 12.5, T.ink, "middle", 500)


def factors(f, T, S, s, path):
    c = f.c
    for m in range(1, 8):
        (x0, y0), (x1, y1) = s.at(TIMES, m + 0.12), s.at(TIMES, m + 0.12, 40)
        c.line(x0, y0, x1, y1, mix(T.gen, "#ffffff", 0.35), 1.8)
        c.circle(x1, y1, 8, T.bg, mix(T.gen, "#ffffff", 0.4), 1.5)
        k = 2.9
        c.path(f"M{num(x1 - k)} {num(y1 - k)}l{2 * k:g} {2 * k:g}M{num(x1 - k)} {num(y1 + k)}l{2 * k:g} {-2 * k:g}", None, mix(T.gen, "#ffffff", 0.3), 1.5, cap="round")
        for t, row in enumerate(path[:8]):
            e = row["exp"][m]
            if e:
                f.open(f.cls(f.show(t + 0.03, t + 0.97, soft=0.03, own=0)), 'opacity="0"')
                pill(c, T, x1, y1, "$-j$" if e == 16 else str(e), "mj" if e == 16 else "w8" if e % 8 == 0 else "general")
                f.close()
