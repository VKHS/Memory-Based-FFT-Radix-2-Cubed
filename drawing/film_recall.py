"""Film: the interim results between stage 1 and stage 2 of the memory-based processor.

The one butterfly of the machine is drawn twice: on the left as it stores its results in the
clocks 0 to 7, on the right as it recalls them in the clocks 8 to 15.
"""
import numpy as np

from models.memory_based import bank_of, run_memory_fft

from .film import Film, Soft, W, smooth
from .svgkit import num
from .theme import mix

N, FOLLOW, PAUSE = 64, 19, 3
LANE, TOP, Q, XS, R = 34, 156, 38, 268, 13
Y = [TOP + LANE * m for m in range(8)]
LEFT, WRITE, READ, RIGHT = (62, 104), (146, 212), (596, 662), (704, 746)
FULL = 16                                # clocks for a full circle around a word


def life():
    """Interim result -> (clock in which it is stored, clock in which it is recalled), from the simulated processor."""
    _, trace, _ = run_memory_fft(np.ones(N), 8, "radix8")
    store = {a: r["clock"] for r in trace if r["write"]["pass"] == 0 for a in r["write"]["addr"]}
    recall = {a: r["clock"] for r in trace if r["read"]["pass"] == 1 for a in r["read"]["addr"]}
    return {a: (store[a], recall[a]) for a in range(N)}


def cell(a):
    return XS + (a // 8) * Q, Y[bank_of(a, 6, 8)]


def bend(pts, t0, t1, x0, y0, x1, y1, n=6):
    """Samples of a smooth change of lane."""
    for i in range(1, n + 1):
        u = i / n
        pts.append((t0 + (t1 - t0) * u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * smooth(u)))


def film(T):
    S = Soft(T)
    times = life()
    f = Film(T, 560, "Interim results: stored and recalled",
             "Film. In the clocks 0 to 7 the butterfly stores eight results per clock in eight different banks. In the clocks 8 to 15 it recalls "
             "them in another order: the eight words of one row. A circle around each word grows while it waits.",
             16 + PAUSE, 2.8, start=16 + PAUSE - 0.5, active=16, still=10.45)
    c = f.c
    c.text(28, 40, "Interim results: stored in one order, recalled in another", 18, T.ink, weight=600)
    c.text(28, 62, "Both blocks are the same butterfly at two times. A word shows $k_0$, $n_0$ and a circle that grows while it waits.",
           13.5, T.ink2)
    story(f, T, S, times)
    f.counter(932, 47, [str(t) for t in range(16)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    machine(f, T, S)
    order = sorted(range(N), key=lambda a: (a == FOLLOW, a // 8))
    for a in order:
        stored(f, T, S, a, *times[a])
    for a in sorted(range(N), key=lambda a: (a == FOLLOW, -(a // 8))):
        recalled(f, T, S, a, *times[a])
    blocks(f, T, S)
    waits(f, T, S, times)
    ruler(f, T, S)
    return f


def story(f, T, S, times):
    c, a = f.c, FOLLOW
    k0, n0 = a // 8, a % 8
    t1, t2 = times[a]
    lines = [(0, t1 + 0.1, "the shelf is empty; the first results come in"),
             (t1 + 0.1, t1 + 0.95, f"clock {t1}: butterfly $n_0={n0}$ makes $A[{k0},{n0}]$; it goes to bank $({k0}+{n0})\\,\\mathrm{{mod}}\\,8={bank_of(a, 6, 8)}$, row {k0}"),
             (t1 + 0.95, t2 + 0.05, f"it rests at address $8\\cdot {k0}+{n0}={a}$ while the others are stored and recalled"),
             (t2 + 0.05, t2 + 0.95, f"clock {t2}: butterfly $k_0={k0}$ recalls it after {t2 - t1} clocks, together with $A[{k0},0]$ to $A[{k0},7]$"),
             (t2 + 0.95, 16, "every other result is recalled in the same way, one row per clock"),
             (16, f.clocks, "all 64 interim results were stored once and recalled once")]
    c.circle(38, 87, 8, S.full[k0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def machine(f, T, S):
    c = f.c
    for y in Y:
        c.line(LEFT[1], y, XS - 18, y, S.track, 1.4)
        c.line(XS + 7 * Q + 18, y, RIGHT[0], y, S.track, 1.4)
    c.rect(XS - 20, TOP - 20, 7 * Q + 40, 7 * LANE + 40, "#ffffff", "#dbe2ee", 1.3, 14)
    for (x0, x1), name in ((WRITE, "rotator"), (READ, "rotator")):
        c.rect(x0, TOP - 18, x1 - x0, 7 * LANE + 36, "#ffffff", "#dbe2ee", 1.2, 9)
        c.ctext((x0 + x1) / 2, TOP - 34, name, 13, T.ink2)
    for r in range(8):
        c.ctext(XS + r * Q, TOP - 34, str(r), 12, T.ink2, 600)
        for j in range(8):
            c.circle(XS + r * Q, Y[j], R, S.place, S.place_line, 1)
    c.text(XS + 7 * Q + 14, TOP - 30, "row", 13, T.ink2)
    c.ctext(231, TOP - 34, "bank", 13, T.ink2)
    for j in range(8):
        c.ctext(230, Y[j] - 9, str(j), 11.5, T.ink3)
    for m in range(8):
        c.ctext((LEFT[1] + WRITE[0]) / 2, Y[m] - 9, str(m), 11.5, T.ink3)
        c.ctext((READ[1] + RIGHT[0]) / 2, Y[m] - 9, str(m), 11.5, T.ink3)
    c.ctext((LEFT[1] + WRITE[0]) / 2, TOP - 34, "$k_0$", 13, T.ink2)
    c.ctext((READ[1] + RIGHT[0]) / 2, TOP - 34, "$n_0$", 13, T.ink2)
    for s in range(8):
        for (x0, x1), t, pairs in ((WRITE, s, [(m, (m + s) % 8) for m in range(8)]), (READ, 8 + s, [((m + s) % 8, m) for m in range(8)])):
            xc = (x0 + x1) / 2
            f.open(f.cls(f.show(t + 0.04, t + 0.96, soft=0.04, own=0)), 'opacity="0"')
            c.path("".join(f"M{x0} {Y[i]}C{xc} {Y[i]} {xc} {Y[j]} {x1} {Y[j]}" for i, j in pairs), None, "#b9c5d9", 1.8, cap="round")
            f.close()
        # the addresses of the clock
        f.open(f.cls(f.show(s + 0.06, s + 0.98, soft=0.04, own=0)), 'opacity="0"')
        for k0 in range(8):
            x, y = cell(8 * k0 + s)
            c.rect(x - R - 4, y - R - 3, 2 * R + 8, 2 * R + 6, mix(T.gen, "#ffffff", 0.93), T.gen, 1.8, 8)
        f.close()
        f.open(f.cls(f.show(8 + s + 0.02, 8 + s + 0.6, soft=0.04, own=0)), 'opacity="0"')
        c.rect(XS + s * Q - R - 4, TOP - R - 4, 2 * R + 8, 7 * LANE + 2 * R + 8, mix(T.gen, "#ffffff", 0.93), T.gen, 1.8, 10)
        f.close()
        for t, text in ((s, f"stores at the addresses $8k_0+{s}$: {s}, {8 + s}, {16 + s}, … {56 + s}"), (8 + s, f"recalls the addresses $8\\cdot {s}+n_0$: {8 * s} to {8 * s + 7}")):
            f.open(f.cls(f.show(t + 0.03, t + 0.97, soft=0.03, own=0)), 'opacity="0"')
            c.ctext(XS + 3.5 * Q, Y[7] + 44, text, 13.5, T.ink)
            f.close()


def face(f, S, T, a):
    """An interim result with its two indices."""
    if a == FOLLOW:
        f.symbol("ring", lambda: f.c.circle(0, 0, R + 6.5, "#ffffff", T.ink, 2))
    f.symbol(("word", a // 8), lambda: f.c.circle(0, 0, R, S.full[a // 8]))
    f.symbol(("index", a), lambda: f.c.ctext(0, 0, f"{a // 8},{a % 8}", 11, T.ink, 600))


def stored(f, T, S, a, t1, t2):
    """From the left block into the shelf; it stays there until it is recalled."""
    c = f.c
    k0 = a // 8
    x, y = cell(a)
    pts = [(0, LEFT[1] - 20, Y[k0]), (t1 + 0.14, LEFT[1] - 20, Y[k0]), (t1 + 0.34, WRITE[0], Y[k0])]
    bend(pts, t1 + 0.34, t1 + 0.56, WRITE[0], Y[k0], WRITE[1], y)
    pts += [(t1 + 0.56 + 0.32 * i / 4, WRITE[1] + (x - WRITE[1]) * smooth(i / 4), y) for i in range(1, 5)]
    seen = f.fade([(0, 0), (t1 + 0.14, 0), (t1 + 0.2, 1), (t2 + 0.07, 1), (t2 + 0.075, 0)], own=0)
    c.open(f'class="{f.cls(f.move(pts, own=0, tol=0.3), seen)}" transform="translate({num(x)} {num(y)})" opacity="0"')
    face(f, S, T, a)
    r = R + 3.2
    length = 6.2832 * r
    end = t2 + 0.07
    grow = f.track([(t1 + 0.95, length), (end, length * (1 - (t2 - t1) / FULL))], lambda v: f"stroke-dashoffset:{num(v)}px", own=0, tol=0)
    c.path(f"M0 {num(-r)}A{num(r)} {num(r)} 0 1 1 0 {num(r)}A{num(r)} {num(r)} 0 1 1 0 {num(-r)}", None, S.busy, 2.2,
           extra=f' class="{f.cls(grow)}" stroke-dasharray="{num(length)} {num(length)}" stroke-dashoffset="{num(length)}"')
    c.close()


def recalled(f, T, S, a, t1, t2):
    """From the shelf to the right block."""
    c = f.c
    n0 = a % 8
    x, y = cell(a)
    out = XS + 7 * Q + 20
    pts = [(0, x, y), (t2 + 0.10, x, y)]
    pts += [(t2 + 0.10 + 0.26 * i / 4, x + (READ[0] - x) * smooth(i / 4), y) for i in range(1, 5)]
    bend(pts, t2 + 0.36, t2 + 0.58, READ[0], y, READ[1], Y[n0])
    pts += [(t2 + 0.70, RIGHT[0], Y[n0]), (t2 + 0.78, RIGHT[0] + 20, Y[n0])]
    seen = f.fade([(0, 0), (t2 + 0.065, 0), (t2 + 0.07, 1), (t2 + 0.74, 1), (t2 + 0.78, 0)], own=0)
    c.open(f'class="{f.cls(f.move(pts, own=0, tol=0.3), seen)}" transform="translate({num(x)} {num(y)})" opacity="0"')
    face(f, S, T, a)
    c.close()


def blocks(f, T, S):
    c = f.c
    for (x0, x1), name, first, (a, b) in ((LEFT, "stage 1 stores", 0, (0.04, 0.24)), (RIGHT, "stage 2 recalls", 8, (0.68, 0.92))):
        y, h, xm, ym = TOP - 20, 7 * LANE + 40, (x0 + x1) / 2 + 4.5, TOP + 3.5 * LANE
        c.rect(x0, y, x1 - x0, h, S.unit, "#cfd8e6", 1.2, 10)
        c.text(xm, ym, name, 14, S.unit_ink, "middle", 600, rotate=-90)
        pts = [(0, 0)]
        for t in range(first, first + 8):
            pts += [(max(0.001, t + a - 0.04), 0), (t + a + 0.03, 1), (t + b - 0.03, 1), (t + b + 0.05, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.rect(x0, y, x1 - x0, h, S.busy, None, 0, 10)
        c.text(xm, ym, name, 14, S.busy_ink, "middle", 600, rotate=-90)
        f.close()


def waits(f, T, S, times):
    """Next to the right block: when each word was stored and how long it waited."""
    c = f.c
    x1, x2 = 806, 884
    c.ctext(x1, TOP - 42, "stored in", 13, T.ink2)
    c.ctext(x1, TOP - 26, "clock", 13, T.ink2)
    c.ctext(x2, TOP - 42, "waited", 13, T.ink2)
    c.ctext(x2, TOP - 26, "clocks", 13, T.ink2)
    for k0 in range(8):
        t = 8 + k0
        f.open(f.cls(f.show(t + 0.3, t + 1.02, soft=0.06, own=0)), 'opacity="0"')
        for n0 in range(8):
            a = 8 * k0 + n0
            c.ctext(x1, Y[n0], str(times[a][0]), 14, T.ink, 500)
            c.ctext(x2, Y[n0], str(times[a][1] - times[a][0]), 14, T.ink, 600)
            if a == FOLLOW:
                c.rect(x1 - 24, Y[n0] - 14, x2 - x1 + 48, 28, None, T.ink, 2, 9)
        f.close()


def ruler(f, T, S):
    c = f.c
    x0, y, w = 84, 482, 48
    c.line(28, y - 22, W - 28, y - 22, T.hair, 1)
    for t in range(16):
        b, late = t % 8, t > 7
        x = x0 + t * w + (18 if late else 0)
        c.rect(x + 1.5, y, w - 3, 26, S.full[b] if late else S.pale[b], None if late else S.line[b], 1, 7)
        c.ctext(x + w / 2, y + 13, str(t), 13, T.ink, 600)
        f.open(f.cls(f.show(t, t + 1, soft=0.04, own=0)), 'opacity="0"')
        c.rect(x - 0.5, y - 2, w + 1, 30, None, T.ink, 2, 8.5)
        f.close()
    c.ctext(x0 + 4 * w, y + 45, "stored: eight colours per clock, one for each $k_0$", 13, T.ink2)
    c.ctext(x0 + 12 * w + 18, y + 45, "recalled: one colour per clock", 13, T.ink2)


def draw(T):
    return film(T)
