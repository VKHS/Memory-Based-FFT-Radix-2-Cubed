"""The R2^3SDF pipeline in three dimensions, with the values of the data.

The words are pillars that move through 63 registers, one register per clock. The delay of every level is a loop of
places on the floor; an arch joins the two gates at which two words are added and subtracted. The values come from
models.values.pipeline_path; the clocks are those of the simulated pipeline.
"""
import math

from models.flowgraph import bit, bitrev, classify
from models.pipelines import rotation_r23
from models.values import pipeline_path, signal

from .film import Film, Soft, ease, smooth
from .iso import Carrier, Scene, unwind
from .svgkit import num
from .theme import mix

N, SECONDS = 64, 0.95
FOLLOW = (19, 52)                        # one word that ends as zero and one that ends as a tower
NAMES = ("I", "II", "III", "IV", "V", "VI")
# level: number of registers, x of its columns, places in one column
LOOPS = ((32, (0.6, 1.7, 2.8, 3.9), 8), (16, (6.1, 7.2), 8), (8, (9.4, 10.5), 4), (4, (12.7, 13.8), 2), (2, (16.0, 17.1), 1), (1, (19.3, 20.4), 0))
FIRST = (0, 32, 48, 56, 60, 62)          # registers in front of every level
QUEUE, TAIL = 3, 2                       # places in front of the first gate and behind the last one
STEP = 1.1
DONE = "#aebbd0"
JUMP = 0.0004


def tau(s):
    """The part of the clock in which level s works. The signal runs through all levels within one clock."""
    return 0.16 + 0.135 * s


def places():
    """Floor positions of the 63 registers in the order of the way."""
    out = []
    for L, cols, deep in LOOPS:
        if L == 1:
            out.append((sum(cols) / 2, 1.05))
        for q, x in enumerate(cols if deep else ()):
            rows = range(deep) if q % 2 == 0 else range(deep - 1, -1, -1)
            out += [(x, 1.05 + r) for r in rows]
    return out


def gates():
    """The two gates of every level on the main road."""
    return [((cols[0], 0.0), (cols[-1], 0.0)) for _, cols, _ in LOOPS]


def way(p, spots, doors):
    """Samples (part of the clock, x, y) from place p to place p + 1. Place 0 is the input, place 64 the output."""
    road = lambda i: (doors[0][0][0] - STEP * i, 0.0)
    out = lambda i: (doors[-1][1][0] + STEP * i, 0.0)
    def spot(q):
        return road(1 - q) if q <= 0 else spots[q - 1] if q < N else out(q - N + 1)
    a, b = spot(p), spot(p + 1)
    stops = [(0.0, a)]
    if 0 <= p < N:
        for s in range(6):
            if p == FIRST[s] + LOOPS[s][0]:
                stops += [(tau(s) - 0.03, doors[s][1]), (tau(s) + 0.03, doors[s][1])]
        for s in range(6):
            if p == FIRST[s]:
                stops += [(tau(s) - 0.03, doors[s][0]), (tau(s) + 0.03, doors[s][0])]
    stops.append((1.0, b))
    pts = []
    for (t0, (xa, ya)), (t1, (xb, yb)) in zip(stops, stops[1:]):
        for i in range(7):
            u = i / 6
            g = ease(u, 0.8) if len(stops) == 2 else smooth(u)
            pts.append((t0 + (t1 - t0) * u, xa + (xb - xa) * g, ya + (yb - ya) * g))
    return pts


def second(s, a):
    """True for the word that comes last into the butterfly of level s; it meets its partner at the first gate."""
    return bool(bit(a, 5 - s))


def held(p, a, added, turned):
    """What register p holds of word a: the value and the number of levels that the word has passed."""
    q = next(q for q in range(6) if FIRST[q] < p <= FIRST[q] + LOOPS[q][0])
    return (added[q + 1][a], q + 1) if second(q, a) else (turned[q][a], q)


def tint(S, a, done):
    """Colour of word a after a number of levels."""
    if done < 3:
        return mix(S.pale[a % 8], S.full[a % 8], 0.3 * done)
    return S.full[bitrev(a // 8, 3)] if done < 6 else DONE


def draw(T):
    added, turned = pipeline_path(signal())
    f = Film(T, 668, "The R2³SDF pipeline in three dimensions",
             "Film. The samples of a signal with two tones come in as pillars at the upper left and move through loops of 32, 16, 8, 4, 2 and 1 "
             "registers. At every arch two words meet. Behind the last arch only two of 64 words are high, X[38] and X[11].",
             N, SECONDS, start=30.0, still=30.45)
    f.digits = 5
    c, S = f.c, Soft(T)
    s = Scene(c, T, 268, 214, 28.6, radius=0.40)
    c.text(28, 40, "R2³SDF in 3D, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The same signal in the pipeline: every word moves by one place in every clock.", 13.5, T.ink2)
    c.text(28, 86, "Follow the two flags. Word 19 ends as zero, word 52 ends as the tower $X[11]$.", 13.5, T.ink, weight=500)
    clock(f, T, S)
    spots, doors = places(), gates()
    floor(f, T, S, s, spots, doors)
    arches(f, T, S, s, doors)
    flags(f, T, S, s, doors)
    words(f, T, S, s, spots, doors, added, turned)
    lamps(f, T, S, s, doors)
    for a in FOLLOW:
        marker(f, T, S, s, spots, doors, added, turned, a)
    chart(f, T, S, added)
    fates(f, T, S, added)
    return f


def clock(f, T, S):
    c = f.c
    f.counter(932, 47, [str(t) for t in range(N)], 28, T.ink, anchor="end")
    c.text(892, 47, "clock", 13.5, T.ink2, "end")


def floor(f, T, S, s, spots, doors):
    c = f.c
    y0, y1 = -0.5, 0.5
    x0, x1 = doors[0][0][0] - STEP * (QUEUE + 0.6), doors[-1][1][0] + STEP * (TAIL + 0.45)
    s.shadow(x0, y0, x1, y1, 8)
    for L, cols, deep in LOOPS:
        s.shadow(cols[0] - 0.5, 0.5, cols[-1] + 0.5, max(deep, 1) + 0.6, 8)
    s.slab(x0, y0, x1, y1, h=8, top="#f6f8fc")
    for L, cols, deep in LOOPS:
        far = max(deep, 1) + 0.6
        s.slab(cols[0] - 0.52, 0.5, cols[-1] + 0.52, far, h=8)
        s.on_side((cols[0] + cols[-1]) / 2, far, -21, f"{L} register" + ("s" if L > 1 else ""), 12.5, T.ink2, "middle")
    way_line = [s.at(*p) for p in [(x0, 0)] + [q for (a, b), (L, cols, deep) in zip(doors, LOOPS) for q in corners(a, b, L, cols, deep)] + [(x1, 0)]]
    c.path("M" + "L".join(f"{num(x)} {num(y)}" for x, y in way_line), None, S.track, 1.5, join="round")
    for x, y in spots:
        s.ring(x, y, "#f3f6fb", S.place_line, 1)
    for a, b in doors:
        for p in (a, b):
            s.ring(*p, "#ffffff", S.busy, 1.3, 0.55)


def corners(a, b, L, cols, deep):
    if L == 1:
        return [a, (a[0], 0.55), (sum(cols) / 2 - 0.2, 1.05), (sum(cols) / 2 + 0.2, 1.05), (b[0], 0.55), b]
    pts = [a]
    for q, x in enumerate(cols):
        ys = (1.05, deep + 0.05) if q % 2 == 0 else (deep + 0.05, 1.05)
        pts += [(x, y) for y in ys]
    return pts + [b]


def arc(s, a, b, high, n=26):
    pts = [s.at(a[0] + (b[0] - a[0]) * (1 - math.cos(math.pi * i / n)) / 2, 0.0, high * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in pts)


HIGH = (96, 66, 66, 66, 66, 66)


def arches(f, T, S, s, doors):
    """An arch from the gate of the new word to the gate of the old one; it is dark while the level adds and subtracts."""
    c = f.c
    for q, (a, b) in enumerate(doors):
        d = arc(s, a, b, HIGH[q])
        c.path(d, None, "#ffffff", 7.5, cap="round")
        c.path(d, None, "#c3cee0", 4.6, cap="round")
        L = LOOPS[q][0]
        f.open(f.cls(f.show(L, 2 * L, period=2 * L, own=0, soft=0.06)), 'opacity="0"')
        c.path(d, None, S.busy, 5.6, cap="round")
        f.close()


def lamps(f, T, S, s, doors):
    """The keystone of every arch shows the bit of the clock that controls the level."""
    c = f.c
    for q, (a, b) in enumerate(doors):
        x, y = s.at((a[0] + b[0]) / 2, 0, HIGH[q])
        L = LOOPS[q][0]
        c.rect(x - 12, y - 9.5, 24, 19, S.unit, "#ffffff", 1.6, 6)
        c.ctext(x, y, "0", 13, S.unit_ink, 600)
        f.open(f.cls(f.show(L, 2 * L, period=2 * L, own=0, soft=0.06)), 'opacity="0"')
        c.rect(x - 12, y - 9.5, 24, 19, S.busy, "#ffffff", 1.6, 6)
        c.ctext(x, y, "1", 13, "#ffffff", 600)
        f.close()
        c.ctext(x, y - 21, f"level {NAMES[q]}", 12.5, T.ink, 500)


def flags(f, T, S, s, doors):
    """The rotation between two levels: the flag shows the factor of the word that passes."""
    c = f.c
    on = f.cls(f.show(0.08, 0.92, soft=0.05))
    for q in range(5):
        x = (doors[q][1][0] + doors[q + 1][0][0]) / 2
        (x0, y0), (x1, y1) = s.at(x, -0.42), s.at(x, -0.42, 40)
        kind = ("mj", "w8", "general")[q % 3]
        rim = {"general": T.gen, "w8": T.w8, "mj": T.mj}[kind]
        c.line(x0, y0, x1, y1, mix(rim, "#ffffff", 0.25), 1.8)
        c.circle(x1, y1, 8, T.bg, mix(rim, "#ffffff", 0.35), 1.5)
        k = 2.9
        c.path(f"M{num(x1 - k)} {num(y1 - k)}l{2 * k:g} {2 * k:g}M{num(x1 - k)} {num(y1 + k)}l{2 * k:g} {-2 * k:g}", None, mix(rim, "#ffffff", 0.25), 1.5, cap="round")
        leave = FIRST[q] + LOOPS[q][0]
        for a in range(N):
            e = rotation_r23(q + 1, 6, a)
            what = classify(e, N)
            if what == "one":
                continue
            label = "$-j$" if what == "mj" else "$W_8$" if e == 8 else "$W_8^3$" if what == "w8" else str(e)
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[what]
            c.open(f'class="{on}" {f.at(a + leave)} opacity="0"')
            c.rect(x1 - 13, y1 - 8.5, 26, 17, fill, line, 1.3, 8.5)
            c.ctext(x1, y1, label, 11.5, ink, 600)
            c.close()


def words(f, T, S, s, spots, doors, added, turned):
    """One carrier for every step of the way: it moves again and again from one place to the next, with the word of the clock."""
    c = f.c
    keep = Carrier(f, s)
    order = []
    for p in range(-QUEUE, N + TAIL):
        pts = way(p, spots, doors)
        order.append((sum(pts[len(pts) // 2][1:]) + 0.001 * p, p, pts))
    for _, p, pts in sorted(order):
        flat = [(t, *s.at(x, y)) for t, x, y in pts]
        gate_in = next((q for q in range(6) if p == FIRST[q]), None)
        gate_out = next((q for q in range(6) if p == FIRST[q] + LOOPS[q][0]), None)
        x, y = flat[0][1:]
        seen = [(0, 1)] if 0 <= p + QUEUE - 1 and p < N + TAIL - 1 else [(0, 0), (0.9, 1)] if p < 0 else [(0, 1), (0.9, 0)]
        c.open(f'class="{f.cls(f.flight(flat, seen, tol=0.15, period=1, own=0))}" transform="translate({num(x)} {num(y)})"')
        c.open(f.at(p))
        if gate_in is None and gate_out is None:     # no gate on the way: the value stays
            see = [(turned[0][a], 0) if p < 0 else (added[6][a], 6) if p >= N else held(p, a, added, turned) for a in range(N)]
            keep.body([(a, abs(v)) for a, (v, _) in enumerate(see)], unwind([(a, v) for a, (v, _) in enumerate(see)]),
                      [(a, tint(S, a, d)) for a, (_, d) in enumerate(see)], jump=True, own=None)
        else:
            heights, angles, paint = [], [], []
            for a in range(N):
                steps = crossing(p, a, gate_in, gate_out, added, turned)
                heights += [(a + t, abs(v)) for t, v, _ in steps]
                angles += [(a + t, v) for t, v, _ in steps]
                paint += [(a + t, tint(S, a, d)) for t, _, d in steps]
            keep.body(heights, unwind(angles), paint, own=None)
        c.close()
        c.close()


def crossing(p, a, gate_in, gate_out, added, turned):
    """Steps (part of the clock, value, levels done) of word a on its way from place p, with gates on this way."""
    v, d = held(p, a, added, turned) if p else (turned[0][a], 0)
    out = [(JUMP, v, d)]
    if gate_out is not None:
        q, t = gate_out, tau(gate_out)
        out.append((t - 0.025, v, d))
        v, d = added[q + 1][a], q + 1
        out.append((t + 0.025, v, d))
        if q < 5:
            mid = (tau(q) + tau(q + 1)) / 2
            out.append((mid - 0.02, v, d))
            v = turned[q + 1][a]
            out.append((mid + 0.02, v, d))
    if gate_in is not None:
        q, t = gate_in, tau(gate_in)
        out.append((t - 0.025, v, d))
        if second(q, a):
            v, d = added[q + 1][a], q + 1
        out.append((t + 0.025, v, d))
    out.append((1.0, v, d))
    return out


def marker(f, T, S, s, spots, doors, added, turned, a):
    """A word that carries a flag through the whole machine."""
    c = f.c
    pts = []
    for p in range(N):
        gate_in = next((q for q in range(6) if p == FIRST[q]), None)
        gate_out = next((q for q in range(6) if p == FIRST[q] + LOOPS[q][0]), None)
        if gate_in is None and gate_out is None:
            steps = [(0, s.height(abs(held(p, a, added, turned)[0])))]
        else:
            steps = [(t, s.height(abs(v))) for t, v, _ in crossing(p, a, gate_in, gate_out, added, turned)]
        for t, x, y in way(p, spots, doors):
            h = steps[0][1] if t <= steps[0][0] else next((h0 + (h1 - h0) * (t - t0) / (t1 - t0) for (t0, h0), (t1, h1) in zip(steps, steps[1:]) if t0 <= t <= t1), steps[-1][1])
            X, Y = s.at(x, y, h)
            pts.append((p + t, X, Y))
    c.open(f'class="{f.cls(f.flight(pts, [(0, 0), (0.3, 1), (63.6, 1), (64, 0)], tol=0.4))}" {f.at(a)}')
    c.path("M0 -4L-5 -11H5Z", T.ink)
    c.rect(-15, -29, 30, 19, T.ink, "#ffffff", 1.4, 9.5)
    c.ctext(0, -19.5, str(a), 12.5, "#ffffff", 600)
    c.close()


def chart(f, T, S, added):
    """The spectrum, and a pointer to the word that leaves in this clock."""
    c = f.c
    x0, step, y0 = 604, 5.1, 196
    c.text(x0 - 4, 96, "the spectrum $|X[k]|$", 13, T.ink2)
    c.line(x0 - 4, y0, x0 + 64 * step, y0, T.edge, 1)
    for a in range(N):
        k, h = bitrev(a, 6), 9 * abs(added[6][a])
        X = x0 + (k + 0.5) * step
        if h > 0.1:
            c.rect(X - 1.9, y0 - h, 3.8, h, S.busy, None, 0, 1.2)
            c.ctext(X, y0 + 24, str(k), 11.5, T.ink, 600)
        else:
            c.circle(X, y0, 1.4, T.edge)
    points = [(a, x0 + (bitrev(a, 6) + 0.5) * step, y0 + 5) for a in range(N)]
    c.open(f'class="{f.cls(f.track(points, lambda x, y: f"transform:translate({x:.1f}px,{y:.1f}px)", tol=0, own=63, timing="step-end"))}"')
    c.path("M0 0L-4.5 8H4.5Z", T.gen)
    c.close()
    c.text(x0 - 4, y0 + 44, "the word that leaves now", 13, T.gen_d)


def fates(f, T, S, added):
    """The size of the two words with a flag after every level."""
    c = f.c
    x0, step, unit = 108, 48, 7.4
    for row, a in enumerate(FOLLOW):
        base = 536 + 86 * row
        c.rect(46, base - 18, 30, 19, T.ink, None, 0, 9.5)
        c.ctext(61, base - 8.5, str(a), 12.5, "#ffffff", 600)
        c.line(x0 - 14, base, x0 + 6 * step + 34, base, T.edge, 1)
        # the levels change the word at the first gate if its bit is 1, else at the second gate
        when = [0.02] + [FIRST[q] + (0 if second(q, a) else LOOPS[q][0]) + tau(q) for q in range(6)] + [N]
        for q in range(7):
            v = abs(added[q][a])
            x, h = x0 + q * step, 2 + unit * v
            color = tint(S, a, q)
            c.rect(x, base - h, 24, h, color, mix(color, T.bf, 0.2), 0.8, 2)
            c.ctext(x + 12, base + 12, f"{v:.1f}" if v > 1e-6 else "0", 11.5, T.ink2)
            f.open(f.cls(f.show(when[q] + 0.02, when[q + 1] - 0.02, soft=0.03)), f'{f.at(a)} opacity="0"')
            c.rect(x - 4, base - h - 4, 32, h + 24, None, T.ink, 1.8, 6)
            f.close()
            if row == 1:
                c.ctext(x + 12, base + 29, "x[n]" if q == 0 else NAMES[q - 1], 12, T.ink2, 500) if q else c.ctext(x + 12, base + 29, "$x[n]$", 12, T.ink2)
    c.text(46, 498, "the size of the two words after every level", 13, T.ink2)
