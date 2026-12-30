"""Films of the memory-based processors: the closed radix-8 butterfly and the open radix-2^3 butterfly.

The words rest in eight banks. In every clock eight of them leave, pass the read rotator, the
butterfly, the multipliers and the write rotator, and return to their addresses. Addresses,
slots and exponents come from the trace of models.memory_based.
"""
import cmath
import math

import numpy as np

from models.flowgraph import bitrev
from models.memory_based import bank_of, run_memory_fft

from .film import R, Film, Soft, W, smooth
from .svgkit import num
from .theme import mix

N, FOLLOW = 64, 19
WAIT = 3                                 # clocks between two transforms
LANE, TOP = 32, 150
Y = [TOP + LANE * m for m in range(8)]
CELL = 30
XM = 84                                  # left edge of the memory
TONES = ((11, 1.0, 0.0), (38, 0.6, 1.0))  # two tones for the dials: k, amplitude, phase


def signal():
    n = np.arange(N)
    return sum(a * np.exp(2j * np.pi * k * n / N + 1j * p) for k, a, p in TONES)


class Plan:
    """Where everything stands, and at which part of a clock a word gets there."""

    def __init__(self, open_element):
        self.open = open_element
        if open_element:
            self.read, self.write, self.times, self.end = (340, 400), (648, 708), 614, 728
            self.levels = (448, 508, 568)
            self.stops = [(0.10, "cell"), (0.22, "port"), (0.35, "slot"), (0.40, 448), (0.47, 448), (0.51, 508), (0.58, 508),
                          (0.62, 568), (0.69, 568), (0.72, "mul"), (0.75, "mul"), (0.79, "wr"), (0.88, "bank"), (0.92, "end")]
            self.turn = 0.65
            self.busy = ((0.39, 0.48), (0.50, 0.59), (0.61, 0.70))
        else:
            self.read, self.write, self.times, self.end = (348, 424), (616, 692), 578, 716
            self.levels = ()
            self.stops = [(0.10, "cell"), (0.24, "port"), (0.39, "slot"), (0.52, "out"), (0.58, "mul"), (0.64, "mul"), (0.69, "wr"),
                          (0.83, "bank"), (0.89, "end")]
            self.turn = 0.455
            self.busy = ((0.40, 0.53),)
        self.block = (458, 516)


def film(T, element):
    is_open = element != "radix8"
    P, S = Plan(is_open), Soft(T)
    x = signal()
    X, trace, info = run_memory_fft(x, 8, element)
    clocks = len(trace)
    f = Film(T, 560, "The memory-based processor, clock by clock",
             "Film. 64 words rest in eight memory banks. In every clock eight words leave eight different banks, pass a rotator, the "
             "butterfly, the multipliers and a second rotator, and return to the same eight places with new values.",
             clocks + WAIT, 3.4 if is_open else 3.0, start=clocks + WAIT - 0.6, active=clocks, still=3.44)
    c = f.c
    order = (lambda a: bitrev(a, 6)) if is_open else (lambda a: a // 8 + 8 * (a % 8))
    digit = (lambda b: bitrev(b, 3)) if is_open else (lambda b: b)
    c.text(28, 40, "Memory-based radix 2³, clock by clock" if is_open else "Memory-based radix 8, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The same machine with an open butterfly: the words meet in pairs, three times in every clock." if is_open else
           "The words rest at their addresses. In every clock eight of them go through the butterfly and come back.", 13.5, T.ink2)
    story(f, T, S, is_open, digit, order)
    # clock
    f.counter(932, 47, [str(t) for t in range(clocks)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    for t, row in enumerate(trace):
        rd = row["read"]
        lab = f"stage 1, butterfly $n_0={rd['group']}$" if rd["pass"] == 0 else f"stage 2, butterfly $k_0={digit(rd['group'])}$"
        f.open(f.cls(f.show(t + 0.02, t + 0.98, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 74, lab, 13.5, T.ink2, "end")
        f.close()

    bus(f, T, S, P, clocks)
    rotators(f, T, S, P, trace)
    # memory
    c.ctext(XM + 4 * CELL, TOP - 32, "eight banks, eight words each", 13, T.ink2)
    for j in range(8):
        c.ctext(XM - 14, Y[j], str(j), 12, T.ink2, 600)
        c.line(XM + 8 * CELL - 4, Y[j], P.read[0] + 2, Y[j], S.track, 1.4)
        for r in range(8):
            c.circle(XM + (r + 0.5) * CELL, Y[j], R, S.place, S.place_line, 1)
    element_open(f, T, S, P, clocks) if is_open else None
    multipliers(f, T, S, P, trace)
    under(f, T, S, P, trace, digit)
    # words, those that fly over others last
    for a in sorted(range(N), key=lambda q: (q == FOLLOW, -(q // 8))):
        word(f, T, S, P, a, trace, digit, order(a), clocks)
    if not is_open:
        element_closed(f, T, S, P, clocks)
    done = {}
    for t, row in enumerate(trace):
        for a in row["write"]["addr"]:
            done.setdefault(a, []).append(t + 0.96)
    dials(f, T, S, info["images"], digit, done, clocks)
    ruler(f, T, S, trace, digit, clocks)
    return f


def cell(a):
    return XM + (a // 8 + 0.5) * CELL, Y[bank_of(a, 6, 8)]


def flight(P, a, m):
    """Samples (part of the clock, x, y) of one visit to the butterfly in slot m."""
    x0, y0 = cell(a)
    ys = Y[m]
    spot = {"cell": (x0, y0), "port": (P.read[0], y0), "slot": (P.read[1], ys), "out": (P.block[1] + 10, ys),
            "mul": (P.times - 2, ys), "wr": (P.write[0], ys), "bank": (P.write[1], y0), "end": (P.end, y0)}
    pts = []
    for (t0, s0), (t1, s1) in zip(P.stops, P.stops[1:]):
        (xa, ya), (xb, yb) = (spot[s] if s in spot else (s, ys) for s in (s0, s1))
        curve = ya != yb
        for i in range(0, 7 if curve else 2):
            u = i / (6 if curve else 1)
            pts.append((t0 + (t1 - t0) * u, xa + (xb - xa) * u, ya + (yb - ya) * smooth(u)))
    return pts


def word(f, T, S, P, a, trace, digit, k, clocks):
    c = f.c
    visits = []
    for t, row in enumerate(trace):
        if a in row["read"]["addr"]:
            visits.append((t, row["read"]["slots"][row["read"]["addr"].index(a)]))
    (t1, m1), (t2, m2) = visits
    x0, y0 = cell(a)
    pos, seen = [(0, x0, y0)], [(0, 1)]
    for t, m in visits:
        pts = flight(P, a, m)
        pos += [(t + u, x, y) for u, x, y in pts] + [(t + pts[-1][0] + 0.001, x0, y0)]
        end = pts[-1][0]
        seen += [(t + end - 0.06, 1), (t + end - 0.005, 0), (t + end + 0.02, 0), (t + 0.995, 1)]
    pos.append((f.clocks, x0, y0))
    big = []
    for t, _ in visits:
        big += [(t + 0.02, 1.0), (t + 0.09, 1.12), (t + P.stops[-1][0], 1.12), (t + P.stops[-1][0] + 0.02, 1.0)]
    c.open(f'class="{f.cls(f.move(pos, own=0, tol=0.4), f.fade(seen, own=0))}" transform="translate({num(x0)} {num(y0)})"')
    f.open(f.cls(f.track(big, lambda s: f"transform:scale({s:.3f})", tol=0, own=0)))
    n0, k0 = a % 8, digit(a // 8)
    if a == FOLLOW:
        f.pearl(S, "ring")
    f.pearl(S, "pale", n0)
    load = clocks + WAIT - 1.0
    f.open(f.cls(f.fade([(t1 + P.turn - 0.04, 0), (t1 + P.turn + 0.03, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
    f.pearl(S, "full", k0)
    f.close()
    f.open(f.cls(f.fade([(t2 + P.turn - 0.04, 1), (t2 + P.turn + 0.03, 0), (load - 0.2, 0), (load + 0.2, 1)], own=0)))
    f.number(a)
    f.close()
    f.open(f.cls(f.fade([(t2 + P.turn - 0.04, 0), (t2 + P.turn + 0.03, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
    f.pearl(S, "done")
    f.number(k)
    f.close()
    f.close()
    c.close()


def story(f, T, S, is_open, digit, order):
    c, a = f.c, FOLLOW
    n0, b = a % 8, a // 8
    k0, e = digit(b), digit(b) * n0
    lines = [(0, n0 + 0.1, f"$x[{a}]$ rests at address {a}, that is, in bank {bank_of(a, 6, 8)}"),
             (n0 + 0.1, n0 + 0.9, f"clock {n0}: it goes through the butterfly with $x[{a % 8}],\\,x[{a % 8 + 8}],\\,\\dots,\\,x[{a % 8 + 56}]$"),
             (n0 + 0.9, 8 + b + 0.1, f"back at address {a} it is $A[{k0},{n0}]$, times $W_{{64}}^{{{e}}}$; it rests again"),
             (8 + b + 0.1, 8 + b + 0.9, f"clock {8 + b}: now its partners are the addresses {8 * b} to {8 * b + 7}"),
             (8 + b + 0.9, f.clocks - 1.0, f"address {a} holds the result $X[{order(a)}]$"),
             (f.clocks - 1.0, f.clocks, "the next 64 samples are loaded")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def bus(f, T, S, P, clocks):
    """The way back: from the write rotator around the machine to the banks."""
    c = f.c
    xl, xr, yb = 36, P.end + 4, Y[7] + 46
    for y in Y:
        c.line(P.write[1] - 2, y, xr, y, S.track, 1.4)
        c.line(xl, y, XM - 26, y, S.track, 1.4)
        c.line(P.read[1] - 2, y, P.write[0] + 2, y, S.track, 1.4)
    d = f"M{xr} {Y[0]}V{yb - 14}Q{xr} {yb} {xr - 14} {yb}H{xl + 14}Q{xl} {yb} {xl} {yb - 14}V{Y[0]}"
    c.path(d, None, S.track, 3.4, cap="round", join="round")
    length = 2 * (yb - Y[0]) + xr - xl
    dash = 150
    t0 = P.stops[-1][0] - 0.03
    pts = [(t0, dash), (min(0.999, t0 + 0.10), -length)]
    run = f.track(pts, lambda v: f"stroke-dashoffset:{num(v)}px", period=1.0, own=0, tol=0)
    keep = f.fade([(0, 0), (t0 - 0.01, 0), (t0, 1), (0.998, 1), (1.0, 0)], period=1.0, own=0)
    c.open(f'class="{f.cls(f.fade([(0, 1), (clocks, 1), (clocks + 0.02, 0), (f.clocks - 0.01, 0)], own=0))}"')
    c.path(d, None, S.busy, 3.4, cap="round", join="round", extra=f' class="{f.cls(run, keep)}" stroke-dasharray="{dash} {num(length + dash)}" opacity="0"')
    c.close()
    c.ctext((P.read[0] + P.write[1]) / 2, yb + 17, "write-back: every result returns to the address it came from", 12.5, T.ink2)


def rotators(f, T, S, P, trace):
    c = f.c
    for (x0, x1), name in ((P.read, "read rotator"), (P.write, "write rotator")):
        c.rect(x0, Y[0] - 18, x1 - x0, 7 * LANE + 36, "#ffffff", "#dbe2ee", 1.2, 9)
        c.ctext((x0 + x1) / 2, TOP - 32, name, 13, T.ink2)
    for s in range(8):
        f.open(f.cls(f.fade(_twice(s, 0.05, 0.93, f.clocks), own=0)), 'opacity="0"')
        for (x0, x1), pairs in ((P.read, [((m + s) % 8, m) for m in range(8)]), (P.write, [(m, (m + s) % 8) for m in range(8)])):
            xc = (x0 + x1) / 2
            c.path("".join(f"M{x0} {Y[i]}C{xc} {Y[i]} {xc} {Y[j]} {x1} {Y[j]}" for i, j in pairs), None, "#b9c5d9", 1.8, cap="round")
        f.close()


def _twice(s, a, b, clocks):
    """On in clock s and in clock 8 + s."""
    pts = [(0, 0)]
    for t in (s, 8 + s):
        pts += [(t + a - 0.05, 0), (t + a + 0.03, 1), (t + b, 1), (t + b + 0.06, 0)]
    return pts


def flash(f, clocks, a, b):
    """Frames of a part that works from a to b in every clock of the transform."""
    pts = [(0, 0)]
    for t in range(clocks):
        pts += [(t + a - 0.03, 0), (t + a + 0.03, 1), (t + b - 0.03, 1), (t + b + 0.05, 0)]
    return f.cls(f.fade(pts, own=0))


def element_closed(f, T, S, P, clocks):
    c = f.c
    x0, x1 = P.block
    y, h = Y[0] - 20, 7 * LANE + 40
    c.rect(x0, y, x1 - x0, h, S.unit, "#cfd8e6", 1.2, 10, opacity=0.93)
    c.text((x0 + x1) / 2 + 4.5, Y[0] + 3.5 * LANE, "radix-8 butterfly", 14, S.unit_ink, "middle", 600, rotate=-90)
    f.open(flash(f, clocks, *P.busy[0]), 'opacity="0"')
    c.rect(x0, y, x1 - x0, h, S.busy, None, 0, 10)
    c.text((x0 + x1) / 2 + 4.5, Y[0] + 3.5 * LANE, "radix-8 butterfly", 14, S.busy_ink, "middle", 600, rotate=-90)
    f.close()


def element_open(f, T, S, P, clocks):
    """Three levels of radix-2 butterflies with -j and W8 between them."""
    c = f.c
    c.rect(P.levels[0] - 34, Y[0] - 18, P.levels[2] - P.levels[0] + 54, 7 * LANE + 36, "#ffffff", "#dbe2ee", 1.2, 9)
    for level, x in enumerate(P.levels):
        d = 4 >> level
        c.ctext(x, TOP - 32, ("I", "II", "III")[level], 13, T.ink, 600)
        # a pair is joined by a bow on the left of its two words
        bows = "".join(f"M{x - 9} {Y[m]}C{x - 9 - 11 * (3 - level)} {Y[m]} {x - 9 - 11 * (3 - level)} {Y[m + d]} {x - 9} {Y[m + d]}"
                       for m in range(8) if not m & d)
        c.path(bows, None, S.track, 1.6, cap="round")
        f.open(flash(f, clocks, *P.busy[level]), 'opacity="0"')
        c.path(bows, None, S.busy, 2.8, cap="round")
        f.close()
    marks = [(0, 6, "$-j$", "mj"), (0, 7, "$-j$", "mj"), (1, 3, "$-j$", "mj"), (1, 5, "$W_8$", "w8"), (1, 7, "$W_8^3$", "w8")]
    for level, m, lab, kind in marks:
        x = P.levels[level] + 25
        c.rect(x - 11, Y[m] - 8, 23, 16, T.bg if kind == "mj" else mix(T.w8, "#ffffff", 0.2), T.mj if kind == "mj" else None, 1.1, 7)
        c.ctext(x + 0.5, Y[m], lab, 10.5, T.ink, 600)


def multipliers(f, T, S, P, trace):
    c = f.c
    x = P.times
    c.ctext(x + 6, TOP - 32, "$\\times W_{64}^{e}$", 13, T.gen_d)
    for m in range(1, 8):
        y = Y[m]
        c.circle(x, y, 9, T.bg, mix(T.gen, "#ffffff", 0.45), 1.5)
        k = 3.2
        c.path(f"M{x - k:g} {y - k:g}l{2 * k:g} {2 * k:g}M{x - k:g} {y + k:g}l{2 * k:g} {-2 * k:g}", None, mix(T.gen, "#ffffff", 0.35), 1.5, cap="round")
        for t in range(1, 8):
            e = trace[t]["write"]["exp"][m]
            kind = "general" if e % 8 else "w8" if e % 16 else "mj"
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[kind]
            f.open(f.cls(f.show(t + 0.1, t + 0.86, soft=0.06, own=0)), 'opacity="0"')
            c.rect(x - 14, y - 9.5, 28, 19, fill, line, 1.3, 9.5)
            c.ctext(x, y, "$-j$" if kind == "mj" else str(e), 12, ink, 600)
            f.close()


def under(f, T, S, P, trace, digit):
    """What the address generator says in this clock, below each part."""
    c = f.c
    y = Y[7] + 34
    for t, row in enumerate(trace):
        b, stage = row["read"]["group"], row["read"]["pass"]
        f.open(f.cls(f.show(t + 0.04, t + 0.96, soft=0.04, own=0)), 'opacity="0"')
        c.ctext(XM + 4 * CELL, y, f"addresses $8m+{b}$" if stage == 0 else f"addresses $8\\cdot {b}+m$", 13, T.ink, 600)
        c.ctext(sum(P.read) / 2, y, f"turn by {b}", 13, T.ink, 600)
        c.ctext(sum(P.write) / 2, y, f"turn by {b}", 13, T.ink, 600)
        c.ctext(P.times, y, (f"$e={b}\\,k_0$" if b else "$e=0$") if stage == 0 else "$e=0$", 13, T.gen_d, 600)
        f.close()


def dials(f, T, S, images, digit, done, clocks, middle=8):
    """The values of the 64 words: a hand shows size and angle of the complex number."""
    c = f.c
    x0, y0, q, r = 752, 146, 23.5, 10.2
    c.text(x0 - 12, TOP - 28, "the values, for two tones", 13, T.ink2)
    peak = [abs(im).max() for im in images]
    load = clocks + WAIT - 1.0
    for a in range(N):
        x, y = x0 + (a % 8) * q, y0 + (a // 8) * q
        n0, k0 = a % 8, digit(a // 8)
        c.circle(x, y, r, S.pale[n0])
        t1, t2 = done[a]
        f.open(f.cls(f.fade([(t1 - 0.05, 0), (t1 + 0.04, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
        c.circle(x, y, r, mix(S.full[k0], "#ffffff", 0.35))
        f.close()
        f.open(f.cls(f.fade([(t2 - 0.05, 0), (t2 + 0.04, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
        c.circle(x, y, r, S.done)
        f.close()
        states = []
        for im, pk in zip(images, peak):
            v = complex(im[a])
            states.append((abs(v) / pk * (r - 1.2), -math.degrees(cmath.phase(v)) if abs(v) > 1e-9 else 0.0))
        ang = [states[0][1]]
        for _, d in states[1:]:          # turn the short way
            ang.append(ang[-1] + (d - ang[-1] + 180) % 360 - 180)
        s = [max(0.09, u / (r - 1.2)) for u, _ in states]
        keys = [(0, ang[0], s[0]), (t1 - 0.06, ang[0], s[0]), (t1 + 0.04, ang[1], s[1]), (t2 - 0.06, ang[1], s[1]), (t2 + 0.04, ang[2], s[2]),
                (load - 0.2, ang[2], s[2]), (load + 0.2, ang[0], s[0])]
        hand = f.cls(f.track(keys, lambda d, z: f"transform:rotate({d:.1f}deg) scale({z:.3f})", tol=0, own=0))
        c.open(f'transform="translate({num(x)} {num(y)})"')
        c.open(f'class="{hand}" transform="rotate({ang[0]:.1f}) scale({s[0]:.3f})"')
        c.path(f"M0 0H{num(r - 1.2)}", None, T.ink, 2, cap="round", extra=' vector-effect="non-scaling-stroke"')
        c.close()
        c.circle(0, 0, 1.4, T.ink)
        c.close()
    yy = y0 + 8 * q + 4
    texts = [(0, middle - 0.04, "at first every word", "holds a mix of both"), (middle - 0.04, clocks - 0.04, "after stage 1: two", "rows, $k_0=3$ and $6$"),
             (clocks - 0.04, load, "after stage 2: two", "words, $X[11]$ and $X[38]$")]
    for on, off, l1, l2 in texts:
        f.open(f.cls(f.show(on + 0.04, off - 0.04, soft=0.04, own=0)), 'opacity="0"')
        c.text(x0 - 12, yy, l1, 13, T.ink)
        c.text(x0 - 12, yy + 18, l2, 13, T.ink)
        f.close()


def ruler(f, T, S, trace, digit, clocks):
    """The sixteen clocks, coloured like the butterflies that run in them."""
    c = f.c
    x0, y, w = 84, 482, 48
    c.line(28, y - 22, W - 28, y - 22, T.hair, 1)
    for t, row in enumerate(trace):
        b, stage = row["read"]["group"], row["read"]["pass"]
        x = x0 + t * w + (18 if stage else 0)
        c.rect(x + 1.5, y, w - 3, 26, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 7)
        c.ctext(x + w / 2, y + 13, str(t), 13, T.ink, 600)
        f.open(f.cls(f.show(t, t + 1, soft=0.04, own=0)), 'opacity="0"')
        c.rect(x - 0.5, y - 2, w + 1, 30, None, T.ink, 2, 8.5)
        f.close()
    c.ctext(x0 + 4 * w, y + 45, "stage 1: one column of the values after the other", 13, T.ink2)
    c.ctext(x0 + 12 * w + 18, y + 45, "stage 2: one row after the other", 13, T.ink2)


def draw_r8(T):
    return film(T, "radix8")


def draw_r2(T):
    return film(T, "radix2^3")
