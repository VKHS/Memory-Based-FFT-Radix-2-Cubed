"""The memory-based radix-2^3 processor in three dimensions, with the values of the data.

The words are pillars on a memory of eight banks. In every clock eight of them pass the read rotator, the three
levels of the open butterfly, the twiddle factors and the write rotator and fly back to the places they came from.
All values and addresses come from models.values.memory_path.
"""
import math

from models.flowgraph import bitrev
from models.memory_based import bank_of
from models.values import memory_path, signal

from .film import Film, Soft, smooth
from .iso import Carrier, Scene, unwind
from .svgkit import num, text_width
from .theme import mix

N, CLOCKS, HOLD, LOAD = 64, 16, 1.7, 2.3
SECONDS = 3.2
FALL = 0.24                              # a sample falls for so many clocks
DROP = CLOCKS + HOLD                     # the first sample falls
READ, LEVELS, TIMES, WRITE, END = (8.95, 11.0), (12.45, 14.45, 16.45), 18.05, (18.95, 21.0), 21.45
OUT, PORT, SLOT = 0.05, 0.19, 0.31       # a word leaves its place, enters the read rotator, leaves it
AT = ((0.36, 0.43), (0.49, 0.56), (0.62, 0.69))      # it stands at level I, II, III
TURN = (0.735, 0.765)                    # it stands at its twiddle factor
BACK, HOME = (0.785, 0.875), 0.995       # it passes the write rotator, it is home
DONE = "#aebbd0"


def digit(b):
    return bitrev(b, 3)


def cell(a):
    """Middle of the place of address a on the floor: row and bank."""
    return a // 8 + 0.5, bank_of(a, 6, 8) + 0.5


def colors(S):
    """Colours of a word before the first stage, between the stages and at the end."""
    return (lambda a: S.pale[a % 8]), (lambda a: S.full[digit(a // 8)]), (lambda a: DONE)


def draw(T):
    path = memory_path(signal())
    f = Film(T, 700, "The memory-based radix-2³ processor in three dimensions",
             "Film. 64 samples of two tones fall into eight memory banks and stand there as pillars. The height of a pillar is the size of "
             "the word. In every clock eight pillars pass the read rotator, three rows of arches, the twiddle factors and the write rotator "
             "and return to their places. After sixteen clocks two towers are left, X[11] and X[38].",
             CLOCKS + HOLD + LOAD, SECONDS, start=DROP - 0.45, active=CLOCKS, still=5.53)
    f.digits = 3
    c, S = f.c, Soft(T)
    s = Scene(c, T, 284, 196, 29, radius=0.40)
    c.text(28, 40, "Memory-based radix 2³ in 3D, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The height of a pillar is the size of the number, the hand on its top is the angle.", 13.5, T.ink2)
    story(f, T)
    clock(f, T, path)
    floor(f, T, S, s, path)
    machine(f, T, S, s, path)
    standing(f, T, S, s, path)
    arches(f, T, S, s)
    flags(f, T, S, s, path)
    carriers(f, T, S, s, path)
    flights(f, T, S, s, path)
    names(f, T, s, path)
    chart(f, T, S, path)
    ruler(f, T, S)
    return f


def story(f, T):
    lines = [(DROP - 0.1, 20, "64 samples of a signal with two tones fall into eight memory banks."),
             (0.0, 8.0, "Stage 1: eight words from eight banks meet in pairs, three times in every clock."),
             (8.0, 16.0, "Stage 2: the two tones stand in two rows, and every row is gathered into one word."),
             (16.0, DROP - 0.1, "Two towers are left, the two tones of the signal.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        f.c.text(28, 88, text, 13.5, T.ink, weight=500)
        f.close()


def clock(f, T, path):
    c = f.c
    f.counter(932, 47, [str(t) for t in range(CLOCKS)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    f.open(f.cls(f.show(0.02, CLOCKS - 0.02, soft=0.05, own=0)), 'opacity="0"')
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    f.close()
    f.open(f.cls(f.show(DROP, f.clocks - 0.02, soft=0.05, own=0)), 'opacity="0"')
    c.text(932, 72, "loading, one sample per clock", 13.5, T.ink2, "end")
    f.close()
    for t, row in enumerate(path):
        lab = f"stage 1, butterfly $n_0={row['group']}$" if row["stage"] == 0 else f"stage 2, butterfly $k_0={digit(row['group'])}$"
        f.open(f.cls(f.show(t + 0.02, t + 0.98, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 72, lab, 13.5, T.ink2, "end")
        f.close()


def floor(f, T, S, s, path):
    """Eight banks as eight long trays with eight places each."""
    c = f.c
    s.shadow(0, 0.05, 8, 7.95, 8)
    s.shadow(8.6, -0.05, 22.0, 8.05, 24)
    for j in range(8):
        s.slab(0, j + 0.05, 8, j + 0.95, h=8)
        for r in range(8):
            a = 8 * r + (j - r) % 8
            s.ring(r + 0.5, j + 0.5, "#f3f6fb", S.place_line, 1)
            c.ctext(*s.at(r + 0.5, j + 0.5), str(a), 9.5, T.ink3)
        c.ctext(*s.at(-1.15, j + 0.5), str(j), 12, T.ink2, 600)
        c.ctext(*s.at(j + 0.5, 8.55), str(j), 12, T.ink2, 600)
    x, y = s.at(-2.0, 4)
    c.ctext(x - 8, y - 6, "bank", 13, T.ink2)
    x, y = s.at(4, 9.2)
    c.ctext(x - 6, y + 4, "row", 13, T.ink2)
    for t, row in enumerate(path):       # the places that are open in this clock
        f.open(f.cls(f.show(t + OUT - 0.03, t + HOME, soft=0.03, own=0)), 'opacity="0"')
        for a in row["addr"]:
            s.ring(*cell(a), mix(S.busy, "#ffffff", 0.82), S.busy, 1.6)
            c.ctext(*s.at(*cell(a)), str(a), 9.5, T.ink, 600)
        f.close()


def machine(f, T, S, s, path):
    """The floor of the processor with its lanes, rotators and signs."""
    c = f.c
    s.slab(8.6, -0.05, 22.0, 8.05, h=24, top="#f6f8fc", left="#dfe6f1", right="#cdd6e4")
    for m in range(8):
        for x0, x1 in ((8.6, READ[0]), (READ[1], WRITE[0]), (WRITE[1], 21.9)):
            c.line(*s.at(x0, m + 0.5), *s.at(x1, m + 0.5), S.track, 1.6)
    for x0, x1 in (READ, WRITE):
        s.poly([(x0, 0.05, 0), (x1, 0.05, 0), (x1, 7.95, 0), (x0, 7.95, 0)], "#ffffff", "#dbe2ee", 1.1)
    for r in range(8):                   # the turn of this clock
        f.open(f.cls(f.fade(twice(r, 0.02, 0.93), own=0)), 'opacity="0"')
        c.path("".join(ribbon(s, READ, (m + r) % 8, m) + ribbon(s, WRITE, m, (m + r) % 8) for m in range(8)), None, "#a9b8d0", 2, cap="round")
        f.close()
    signs = [(sum(READ) / 2, "read rotator"), (LEVELS[0], "level I"), (LEVELS[1], "II"), (LEVELS[2], "III"), (TIMES, "twiddle"), (sum(WRITE) / 2 + 0.1, "write rotator")]
    for x, text in signs:
        s.on_side(x, 8.05, -16.5, text, 12.5, T.ink, "middle", 500)


def ribbon(s, span, j, m):
    (x0, y0), (x1, y1) = s.at(span[0], j + 0.5), s.at(span[1], m + 0.5)
    xc = sum(span) / 2
    (x2, y2), (x3, y3) = s.at(xc, j + 0.5), s.at(xc, m + 0.5)
    return f"M{num(x0)} {num(y0)}C{num(x2)} {num(y2)} {num(x3)} {num(y3)} {num(x1)} {num(y1)}"


def twice(r, a, b):
    """On in clock r and in clock 8 + r."""
    pts = [(0, 0)]
    for t in (r, 8 + r):
        pts += [(t + a - 0.015, 0), (t + a + 0.03, 1), (t + b, 1), (t + b + 0.04, 0)]
    return pts


def standing(f, T, S, s, path):
    """The words that rest: the sample, the interim result and the result of every address."""
    c = f.c
    before, between, after = colors(S)
    x = signal()
    visits = {}
    for t, row in enumerate(path):
        for a in row["addr"]:
            visits.setdefault(a, []).append(t)
    far = f.cls(f.flight([(0, 0, -112), (FALL * 0.62, 0, 0), (FALL * 0.8, 0, -6), (FALL, 0, 0)], [(0, 0), (FALL * 0.4, 1), (f.clocks - 0.02, 1)], tol=0))
    leave = f.cls(f.flight([(0, 0, 0), (FALL * 0.55, 0, -46), (FALL + 0.1, 0, -46), (FALL + 0.12, 0, 0)],
                           [(0, 1), (FALL * 0.5, 0), (FALL + 0.12, 0), (FALL + 0.14, 1)], tol=0))
    for a in sorted(range(N), key=lambda q: (sum(cell(q)), cell(q)[1])):
        X, Y = s.at(*cell(a))
        t1, t2 = visits[a]
        land = DROP + a * (LOAD - FALL) / (N - 1)
        c.open(f'transform="translate({num(X)} {num(Y)})"')
        f.open(f.cls(f.fade([(0, 1), (t1 + OUT, 1), (t1 + OUT + 0.004, 0), (land - 0.01, 0), (land, 1)], own=0)), 'opacity="0"')
        f.open(far, f.at(land))
        f.symbol(("pillar", a, 0), lambda: s.pillar(x[a], before(a), S.line[a % 8]))
        f.close()
        f.close()
        f.open(f.cls(f.fade([(t1 + HOME - 0.004, 0), (t1 + HOME, 1), (t2 + OUT, 1), (t2 + OUT + 0.004, 0)], own=0)), 'opacity="0"')
        f.symbol(("pillar", a, 1), lambda: s.pillar(path[t1]["memory"][a], between(a)))
        f.close()
        f.open(f.cls(f.fade([(0, 0), (t2 + HOME - 0.004, 0), (t2 + HOME, 1), (land + FALL, 1), (land + FALL + 0.01, 0)], own=0)), 'opacity="0"')
        f.open(leave, f.at(land))
        f.symbol(("pillar", a, 2), lambda: s.pillar(path[t2]["memory"][a], after(a)))
        f.close()
        f.close()
        c.close()


def bow(s, x, m, d, high, n=26):
    """An arch from lane m to lane m + d."""
    pts = [s.at(x, m + 0.5 + d * (1 - math.cos(math.pi * i / n)) / 2, high * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return "M" + "L".join(f"{num(px)} {num(py)}" for px, py in pts)


def arches(f, T, S, s):
    """The three levels of the butterfly: an arch joins the two words that are added and subtracted."""
    c = f.c
    for q, (x, high) in enumerate(zip(LEVELS, (104, 74, 50))):
        d = 4 >> q
        arcs = "".join(bow(s, x, m, d, high) for m in range(8) if not m & d)
        c.path(arcs, None, "#ffffff", 6.5, cap="round")
        c.path(arcs, None, "#c3cee0", 4, cap="round")
        pts = [(0, 0)]
        for t in range(CLOCKS):
            a, b = AT[q]
            pts += [(t + a - 0.02, 0), (t + a + 0.02, 1), (t + b, 1), (t + b + 0.05, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.path(arcs, None, S.busy, 5.5, cap="round")
        f.close()


def pill(c, T, x, y, label, kind, size=11.5):
    fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None),
                       "mj": (T.bg, T.ink, T.mj)}[kind]
    w = max(24, text_width(label, size, 600) + 10)
    c.rect(x - w / 2, y - 8.5, w, 17, fill, line, 1.3, 8.5)
    c.ctext(x, y, label, size, ink, 600)


def flags(f, T, S, s, path):
    """The rotations stand beside the lanes as flags on poles."""
    c = f.c
    fixed = [((LEVELS[0] + LEVELS[1]) / 2, 6, "$-j$", "mj"), ((LEVELS[0] + LEVELS[1]) / 2, 7, "$-j$", "mj"), ((LEVELS[1] + LEVELS[2]) / 2, 3, "$-j$", "mj"),
             ((LEVELS[1] + LEVELS[2]) / 2, 5, "$W_8$", "w8"), ((LEVELS[1] + LEVELS[2]) / 2, 7, "$W_8^3$", "w8")]
    for x, m, label, kind in fixed:
        (x0, y0), (x1, y1) = s.at(x, m + 0.12), s.at(x, m + 0.12, 46)
        c.line(x0, y0, x1, y1, {"mj": T.mj, "w8": T.w8}[kind], 1.8)
        pill(c, T, x1, y1, label, kind)
    for m in range(1, 8):
        (x0, y0), (x1, y1) = s.at(TIMES, m + 0.12), s.at(TIMES, m + 0.12, 46)
        c.line(x0, y0, x1, y1, mix(T.gen, "#ffffff", 0.35), 1.8)
        c.circle(x1, y1, 8, T.bg, mix(T.gen, "#ffffff", 0.4), 1.5)
        k = 2.9
        c.path(f"M{num(x1 - k)} {num(y1 - k)}l{2 * k:g} {2 * k:g}M{num(x1 - k)} {num(y1 + k)}l{2 * k:g} {-2 * k:g}", None, mix(T.gen, "#ffffff", 0.3), 1.5, cap="round")
        for t, row in enumerate(path[:8]):
            e = row["exp"][m]
            if e:
                f.open(f.cls(f.show(t + 0.06, t + 0.9, soft=0.05, own=0)), 'opacity="0"')
                pill(c, T, x1, y1, "$-j$" if e == 16 else str(e), "mj" if e == 16 else "w8" if e % 8 == 0 else "general")
                f.close()


def carriers(f, T, S, s, path):
    """The eight words between the two rotators, one carrier for each slot."""
    before, between, after = colors(S)
    keep = Carrier(f, s)
    for m in range(8):
        place, heights, angles, paint, seen = [], [], [], [], [(0, 0)]
        for t, row in enumerate(path):
            a, r = row["addr"][m], row["group"]
            j, v = (m + r) % 8, {q: complex(u[m]) for q, u in row["values"].items()}
            for (t0, t1), (x0, x1), (y0, y1) in (((PORT, SLOT), READ, (j, m)), (BACK, WRITE, (m, j))):
                hump = 12 * min(4, abs(j - m))
                pts = [(t + t0 + (t1 - t0) * i / 8, *s.at(x0 + (x1 - x0) * i / 8, 0.5 + y0 + (y1 - y0) * smooth(i / 8), hump * math.sin(math.pi * i / 8))) for i in range(9)]
                if t0 == BACK[0]:
                    pts = [(t + q, *s.at(x, m + 0.5)) for q, x in ((AT[0][0], LEVELS[0]), (AT[0][1], LEVELS[0]), (AT[1][0], LEVELS[1]), (AT[1][1], LEVELS[1]),
                                                                    (AT[2][0], LEVELS[2]), (AT[2][1], LEVELS[2]), (TURN[0], TIMES), (TURN[1], TIMES))] + pts
                place += pts
            place.append((t + 0.9, *s.at(WRITE[1] + 0.02, j + 0.5)))
            sizes = [abs(v[q]) for q in ("recalled", "I", "II", "III")]
            heights.append((t + PORT - 0.05, sizes[0]))
            for (a0, a1), h0, h1 in zip(AT, sizes, sizes[1:]):
                heights += [(t + a0 + 0.012, h0), (t + a1 - 0.012, h1)]
            heights.append((t + 0.92, sizes[3]))
            half = ((AT[0][1] + AT[1][0]) / 2, (AT[1][1] + AT[2][0]) / 2, sum(TURN) / 2)
            steps = [(PORT - 0.05, "recalled"), (AT[0][0] + 0.012, "recalled"), (AT[0][1] - 0.012, "I"), (half[0] - 0.015, "I"), (half[0] + 0.015, "-j"),
                     (AT[1][0] + 0.012, "-j"), (AT[1][1] - 0.012, "II"), (half[1] - 0.015, "II"), (half[1] + 0.015, "W8"), (AT[2][0] + 0.012, "W8"),
                     (AT[2][1] - 0.012, "III"), (half[2] - 0.02, "III"), (half[2] + 0.02, "twiddle"), (0.92, "twiddle")]
            angles += [(t + q, v[name]) for q, name in steps]
            old, new = (before, between) if row["stage"] == 0 else (between, after)
            paint += [(t + PORT - 0.05, old(a)), (t + AT[2][0] + 0.015, old(a)), (t + AT[2][1] - 0.015, new(a)), (t + 0.92, new(a))]
            seen += [(t + PORT - 0.004, 0), (t + PORT, 1), (t + BACK[1], 1), (t + BACK[1] + 0.004, 0)]
        labels = [str(row["addr"][m]) for row in path] + [""]

        def tag():
            f.c.rect(-11, -30, 22, 15, "#ffffff", "#c3cee0", 0.9, 7.5, opacity=0.94)
            f.counter(0, -18.6, labels, 11, T.ink, period=f.clocks, every=1.0, roll=0.02)
        keep.draw(place, seen, heights, unwind(angles), paint, extra=tag, own=0)


def flights(f, T, S, s, path):
    """From the memory to the read rotator, and from the write rotator back home."""
    c = f.c
    for t, row in enumerate(path):
        r = row["group"]
        for m in sorted(range(8), key=lambda q: (q + r) % 8):
            a = row["addr"][m]
            x0, y0 = cell(a)
            go = [(t + OUT, *s.at(x0, y0)), (t + OUT + 0.045, *s.at(x0, y0, 34))]
            go += [(t + OUT + 0.045 + (PORT - OUT - 0.045) * i / 6, *s.at(x0 + (READ[0] - x0) * smooth(i / 6), y0, 34 * (1 - (i / 6) ** 3))) for i in range(1, 7)]
            x2 = WRITE[1]
            home = [(t + BACK[1] + (HOME - BACK[1]) * i / 12, *s.at(x2 + (x0 - x2) * smooth(i / 12), y0, 96 * math.sin(math.pi * i / 12) ** 0.8)) for i in range(13)]
            for pts, value, look in ((go, row["values"]["recalled"][m], row["stage"]), (home, row["values"]["twiddle"][m], row["stage"] + 1)):
                on, off = pts[0][0], pts[-1][0]
                seen = [(on - 0.004, 0), (on, 1), (off, 1), (off + 0.004, 0)]
                x, y = pts[0][1:]
                c.open(f'class="{f.cls(f.flight(pts, seen, own=0))}" transform="translate({num(x)} {num(y)})" opacity="0"')
                c.add(f'<use href="#{f.symbols["pillar", a, look]}"/>')
                h = s.height(value)
                c.rect(-11, -h - 30, 22, 15, "#ffffff", "#c3cee0", 0.9, 7.5, opacity=0.94)
                c.ctext(0, -h - 22.5, str(a), 11, T.ink, 600)
                c.close()


def names(f, T, s, path):
    """The two results that are not zero get their names at the end."""
    c = f.c
    last = path[-1]["memory"]
    for a in range(N):
        if abs(last[a]) < 1e-6:
            continue
        t = next(q for q, row in enumerate(path) if row["stage"] == 1 and a in row["addr"])
        x, y = s.at(*cell(a), s.height(last[a]))
        f.open(f.cls(f.show(t + 1.02, DROP - 0.05, soft=0.05, own=0)), 'opacity="0"')
        label = f"$X[{bitrev(a, 6)}]$"
        w = text_width(label, 13.5) + 16
        c.line(x, y - 9, x, y - 21, T.edge, 1.2)
        c.rect(x - w / 2, y - 43, w, 22, "#ffffff", T.edge, 1.1, 11)
        c.ctext(x, y - 32, label, 13.5, T.ink)
        f.close()


def chart(f, T, S, path):
    """At first the samples that come in, then the spectrum that comes out."""
    c = f.c
    x0, step, y0 = 604, 5.1, 176
    x = signal()
    swap = 8.0
    f.open(f.cls(f.fade([(0, 1), (swap - 0.1, 1), (swap + 0.05, 0), (DROP - 0.3, 0), (DROP - 0.12, 1)], own=0)))
    c.text(x0 - 4, 112, "the signal $x[n]$, real part", 13, T.ink2)
    c.line(x0 - 4, y0, x0 + 64 * step, y0, T.hair, 1)
    c.path("M" + "L".join(f"{num(x0 + n * step)} {num(y0 - 26 * x[n].real)}" for n in range(N)), None, "#cdd7e6", 1.2, join="round")
    for n in range(N):
        X, Y = x0 + n * step, y0 - 26 * x[n].real
        c.circle(X, Y, 2.5, S.full[n % 8])
    seen = [(0, 0), (DROP, 0), (DROP + 0.03, 1), (f.clocks - FALL, 1), (f.clocks - FALL + 0.1, 0)]
    f.open(f.cls(f.flight([(0, x0, 0), (DROP, x0, 0), (DROP + LOAD - FALL, x0 + 63 * step, 0)], seen, own=0)), 'opacity="0"')
    c.line(0, y0 - 44, 0, y0 + 44, S.busy, 1.4)
    f.close()
    f.close()
    f.open(f.cls(f.show(swap + 0.1, DROP - 0.3, soft=0.05, own=0)), 'opacity="0"')
    c.text(x0 - 4, 112, "the spectrum $|X[k]|$", 13, T.ink2)
    c.line(x0 - 4, y0 + 34, x0 + 64 * step, y0 + 34, T.edge, 1)
    last = path[-1]["memory"]
    for t in range(8, 16):
        f.open(f.cls(f.show(t + HOME, DROP - 0.3, soft=0.03, own=0)), 'opacity="0"')
        for a in path[t]["addr"]:
            k = bitrev(a, 6)
            h = 8.6 * abs(last[a])
            X = x0 + (k + 0.5) * step - 1
            if h > 0.1:
                c.rect(X - 1.9, y0 + 34 - h, 3.8, h, S.busy, None, 0, 1.2)
                c.ctext(X, y0 + 46, str(k), 11.5, T.ink, 600)
            else:
                c.circle(X, y0 + 34, 1.5, T.edge)
        f.close()
    f.close()


def ruler(f, T, S):
    """The sixteen clocks in the colours of their butterflies."""
    c = f.c
    x0, y0, w, h = 92, 604, 38, 26
    for t in range(CLOCKS):
        stage, b = divmod(t, 8)
        x, y = x0 + b * w, y0 + stage * (h + 6)
        c.rect(x + 1.5, y, w - 3, h, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 7)
        c.ctext(x + w / 2, y + h / 2, str(t), 13, T.ink, 600)
        f.open(f.cls(f.show(t, t + 1, soft=0.04, own=0)), 'opacity="0"')
        c.rect(x - 0.5, y - 2, w + 1, h + 4, None, T.ink, 2, 8.5)
        f.close()
    c.text(x0 - 10, y0 + h / 2 + 4.5, "stage 1", 13, T.ink2, "end")
    c.text(x0 - 10, y0 + h + 6 + h / 2 + 4.5, "stage 2", 13, T.ink2, "end")
