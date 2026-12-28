"""Films of the two delay-feedback pipelines, R8SDF and R2^3SDF.

A delay is drawn as a loop of registers that starts and ends at its butterfly. Every word
moves one register per clock, from the input to the output in 64 clocks; tests/ compares
the places with the registers of the simulated pipelines.
"""
import math
from dataclasses import dataclass

from models.flowgraph import bit, bitrev, classify
from models.pipelines import octal_reversal, rotation_r8, rotation_r23

from .film import R, Film, Soft, Track, W, ease, smooth
from .theme import mix

N, FOLLOW = 64, 19                       # the word on line 19 of the flow graph wears a ring
SECONDS = 0.85
AT_GATE, FIRST, SECOND = 0.5, 0.33, 0.70  # when a word stands at a gate, as a part of its clock


@dataclass
class Stage:
    """One butterfly with radix - 1 loops of `length` registers; ports are the x positions of its gates."""
    radix: int
    length: int
    ports: list
    size: float                          # height of an arch, radius of a round loop
    label: str
    first: int = 0                       # register places before this stage


def arch(x0, x1, y0, h, e=12.5):
    """Up from one gate, over the top and down to the next gate."""
    r = (x1 - x0) / 2 - e
    pts = [(x0 + e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(21)]
    pts += [(x0 + e + r * (1 - math.cos(math.pi * u / 40)), y0 - h + r - r * math.sin(math.pi * u / 40)) for u in range(41)]
    pts += [(x1 - e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(20, -1, -1)]
    return fine(pts)


def balloon(x0, x1, y0, r, neck=30):
    """The same way for a long delay: a circle that is open at the gates."""
    xc, yc = (x0 + x1) / 2, y0 - neck - r
    a = math.asin(min(0.95, ((x1 - x0) / 2 + 16) / r))
    left = (xc - r * math.sin(a), yc + r * math.cos(a))
    k = neck * 0.75
    c1, c2 = (x0, y0 - k), (left[0] + k * math.cos(a), left[1] + k * math.sin(a))
    pts = [tuple((1 - u) ** 3 * p + 3 * u * (1 - u) ** 2 * q + 3 * u * u * (1 - u) * s + u ** 3 * w
                 for p, q, s, w in zip((x0, y0), c1, c2, left)) for u in [i / 24 for i in range(25)]]
    turn = [a + (2 * math.pi - 2 * a) * i / 160 for i in range(161)]
    ring = [(xc - r * math.sin(u), yc + r * math.cos(u)) for u in turn]
    return fine(pts + ring + [(2 * xc - x, y) for x, y in reversed(pts)])


def hop(x0, x1, y0, h):
    return fine([((x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / 40), y0 - h * math.sin(math.pi * i / 40)) for i in range(41)])


def fine(pts, d=2.5):
    """The same curve with a point every few pixels."""
    tr = Track()
    tr.add(pts)
    n = max(2, round(tr.len[-1] / d))
    return [tr.at(tr.len[-1] * i / n) for i in range(n + 1)]


def layout_r8():
    a = [80 + 79 * j for j in range(8)]
    b = [712 + 28 * j for j in range(7)] + [712 + 28 * 7]
    return [Stage(8, 8, a, 100, "radix-8 butterfly 1"), Stage(8, 1, b, 21, "butterfly 2")], 214


def layout_r2():
    ports = [(152, 206), (362, 412), (478, 553), (640, 696), (744, 796), (846, 874)]
    size = [122, 60, 100, 62, 40, 21]
    return [Stage(2, 32 >> s, list(ports[s]), size[s], "level " + ("I", "II", "III", "IV", "V", "VI")[s]) for s in range(6)], 390


def curve(st, x0, x1, y0):
    if st.length == 1:
        return hop(x0, x1, y0, st.size)
    return balloon(x0, x1, y0, st.size) if st.length > 8 else arch(x0, x1, y0, st.size)


def path(stages, y0, x_in=46, x_out=936):
    """The whole way of a word, its 65 places (input, 63 registers, output) and the gates."""
    tr = Track()
    tr.add([(x_in, y0)])
    places, gates, before = [0.0], [], 0
    for st in stages:
        st.first = before
        gates.append(tr.add([(st.ports[0], y0)]))
        for x0, x1 in zip(st.ports, st.ports[1:]):
            a = gates[-1]
            b = tr.add(curve(st, x0, x1, y0))
            gates.append(b)
            places += [a + (b - a) * (q + 0.5) / st.length for q in range(st.length)]
        before += (st.radix - 1) * st.length
    places.append(tr.add([(x_out, y0)]))
    return tr, places, gates


def glide(tr, places, gates, steps=6):
    """Samples (clock, x, y) of the way. Between registers a word moves evenly; at a gate it stands still for a moment."""
    pts = [(0, *tr.at(places[0]))]
    for p in range(len(places) - 1):
        a, b = places[p], places[p + 1]
        inside = [g for g in gates if a < g < b]
        if not inside:
            pts += [(p + i / steps, *tr.at(a + ease(i / steps) * (b - a))) for i in range(1, steps + 1)]
            continue
        if len(inside) == 1:
            legs = [(0.02, 0.36, a, inside[0]), (0.64, 0.98, inside[0], b)]
        else:
            legs = [(0.02, 0.27, a, inside[0]), (0.38, 0.64, inside[0], inside[1]), (0.75, 0.98, inside[1], b)]
        for t0, t1, s0, s1 in legs:
            pts += [(p + t0 + (t1 - t0) * i / 4, *tr.at(s0 + smooth(i / 4) * (s1 - s0))) for i in range(5)]
    return pts


def crossings(stages, a):
    """For each stage: the clock, counted from the entry of word a, at which its butterfly transforms the word."""
    out = []
    for q, st in enumerate(stages):
        digit = (a // st.length) % st.radix      # leg on which the word meets its partners
        part = AT_GATE
        if digit == st.radix - 1 and q > 0:
            part = SECOND                        # it comes straight from the stage before
        elif digit == 0 and q < len(stages) - 1:
            part = FIRST                         # it leaves and passes the rotator in the same clock
        out.append(st.first + (st.radix - 1 - digit) * st.length + part)
    return out


def film(T, radix):
    stages, y0 = layout_r8() if radix == 8 else layout_r2()
    S = Soft(T)
    tall = radix == 2
    height = 664 if tall else 432
    name = "R8SDF" if radix == 8 else "R2³SDF"
    f = Film(T, height, f"{name}, clock by clock",
             "Film. 64 words glide through the 63 registers of the pipeline, one register per clock. Each delay is an arch of "
             "registers that starts and ends at its butterfly. A butterfly lights up in the clocks in which it computes.",
             N, SECONDS, start=46.25 if radix == 8 else 28.25)
    c = f.c
    tr, places, gates = path(stages, y0)
    order = octal_reversal(N) if radix == 8 else (lambda a: bitrev(a, 6))

    # heading and clock
    c.text(28, 40, f"{name}, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "Every arch is a delay. A word waits in it until its seven partners stand at the other gates." if radix == 8 else
           "Every arch is a delay. At its end a word meets the partner that is just coming in.", 13.5, T.ink2)
    story(f, T, S, stages, radix)
    clock(f, T, S, radix)

    # the way and the registers
    c.path(tr.d(), None, S.track, 1.6, join="round")
    for s in places[1:-1]:
        x, y = tr.at(s)
        c.circle(x, y, R, S.place, S.place_line, 1)
    units(f, T, S, stages, y0, radix)
    rotations(f, T, S, stages, y0, radix)

    # words
    way = f.cls(f.move(glide(tr, places, gates), tol=0.15), f.fade([(0, 1), (63.7, 1), (63.98, 0)]))
    x, y = tr.at(places[0])
    wait = f.cls(f.fade([(0, 0), (0.25, 1), (0.98, 1), (1.0, 0)]))
    for a in range(N):                   # the next sample stands at the input for one clock
        c.open(f'class="{wait}" {f.at(a - 1)} transform="translate({x:g} {y:g})" opacity="0"')
        f.pearl(S, "pale", a % 8)
        f.number(a)
        c.close()
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        word(f, T, S, stages, a, order(a), way, radix, tr, places)
    c.text(x, y0 + 28, "$x[n]$", 13.5, T.ink2, "middle")
    c.text(930, y0 - 20, "$X[k]$", 13.5, T.ink2, "middle")
    waves(f, T, S, stages, radix, y0 + 106)
    return f


def story(f, T, S, stages, radix):
    """One line about the word with the ring."""
    c = f.c
    a, k0 = FOLLOW, FOLLOW // 8 if radix == 8 else bitrev(FOLLOW // 8, 3)
    w = crossings(stages, a)
    k = octal_reversal(N)(a) if radix == 8 else bitrev(a, 6)
    e = (a % 8) * k0
    if radix == 8:
        lines = [(0, w[0], f"$x[{a}]$ waits for $x[3],\\,x[11],\\,x[27],\\,\\dots,\\,x[59]$"),
                 (w[0], 56.4, f"butterfly 1 has turned it into $A[{k0},{a % 8}]$"),
                 (56.4, w[1], f"$A[{k0},{a % 8}]$ was multiplied by $W_{{64}}^{{{e}}}$ and waits for its row"),
                 (w[1], 64, f"butterfly 2 has turned it into the result $X[{k}]$")]
    else:                                # line 19 = 010011: levels I and II, and IV and V, fall into one clock
        lines = [(0, w[0], f"$x[{a}]$ goes around for 32 clocks and waits for $x[{a + 32}]$"),
                 (w[1], w[2], f"levels I and II took one clock; now it waits 8 clocks for line {a + 8}"),
                 (w[2], w[3], f"it is $A[{k0},{a % 8}]$, as in radix 8, times $W_{{64}}^{{{e}}}$; 4 clocks until line {a + 4}"),
                 (w[4], w[5], "levels IV and V took one clock; one partner is left"),
                 (w[5], 64, f"it leaves as the result $X[{k}]$")]
    y = 92
    c.circle(38, y - 5, 8, S.pale[a % 8], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.2, off - 0.2, own=a, soft=0.18)), 'opacity="0"')
        c.text(56, y, text, 13.5, T.ink)
        f.close()


def units(f, T, S, stages, y0, radix):
    """The butterflies under the gates."""
    c = f.c
    yb = y0 + 20
    for q, st in enumerate(stages):
        x0, x1 = st.ports[0], st.ports[-1]
        period = st.radix * st.length
        busy = f.cls(f.show(period - st.length + 0.2, period - 0.12, period=period, own=0))
        pad = 13 if st.length == 1 and radix == 8 else 15
        legs = "".join(f"M{x:g} {y0 + 5}V{yb}" for x in st.ports)
        c.path(legs, None, S.track, 1.6)
        c.rect(x0 - pad, yb, x1 - x0 + 2 * pad, 24, S.unit, None, 0, 8)
        c.ctext((x0 + x1) / 2, yb + 41, st.label, 13, S.unit_ink, 500)
        f.open(busy)
        c.path(legs, None, S.busy, 2.4, cap="round")
        c.rect(x0 - pad, yb, x1 - x0 + 2 * pad, 24, S.busy, None, 0, 8)
        for i, x in enumerate(st.ports):     # what leaves through each gate
            mark = str(st.radix - 1 - i) if st.radix == 8 else "−+"[i]
            c.ctext(x, yb + 12, mark, 12 if st.radix == 8 else 15, "#ffffff", 600)
        f.close()
        for x in st.ports:
            c.circle(x, y0, 2.6, "#9aa7bd")
        if st.length > 1:                # size of the delay in the middle of its arch
            for a, b in zip(st.ports, st.ports[1:]):
                big = {32: 40, 16: 30, 8: 24, 4: 17, 2: 0}[st.length]
                yc = y0 - 30 - st.size if st.length > 8 else y0 - st.size * 0.52
                if big:
                    c.ctext((a + b) / 2, yc, str(st.length), big, "#ccd5e3", 600)


def word(f, T, S, stages, a, k, way, radix, tr, places):
    c = f.c
    when = crossings(stages, a)
    group = 1 if radix == 8 else 3
    n0, k0 = a % 8, a // 8 if radix == 8 else bitrev(a // 8, 3)
    turn, end = when[group - 1], when[2 * group - 1]
    p = (f.start - a) % N                # where it stands when the film is paused
    x, y = tr.at(places[int(p)])
    c.open(f'class="{way}" {f.at(a)} transform="translate({x:.1f} {y:.1f})"')
    pulse = []
    for w in when:
        pulse += [(w - 0.2, 1.0), (w, 1.18), (w + 0.3, 1.0)]
    f.open(f.cls(f.track(pulse, lambda s: f"transform:scale({s:.3f})", tol=0)))
    if a == FOLLOW:
        f.pearl(S, "ring")
    f.pearl(S, "pale", n0)
    if group == 3:                       # the colour deepens with every level
        for w, strength in zip(when[:2], (0.25, 0.5)):
            f.open(f.cls(f.fade([(w - 0.1, 0), (w + 0.1, 1)])))
            f.pearl(S, "deep", n0, strength)
            f.close()
    f.open(f.cls(f.fade([(turn - 0.1, 0), (turn + 0.1, 1)])))
    f.pearl(S, "full", k0)
    f.close()
    f.open(f.cls(f.fade([(end - 0.1, 1), (end + 0.1, 0)])))
    f.number(a)
    f.close()
    f.open(f.cls(f.fade([(end - 0.1, 0), (end + 0.1, 1)])))
    f.pearl(S, "done")
    f.number(k)
    f.close()
    f.close()
    f.close()


def rotations(f, T, S, stages, y0, radix):
    """Rotators between the stages; the label shows the factor of the word that passes."""
    c = f.c
    for s, (st, nx) in enumerate(zip(stages, stages[1:]), start=1):
        x = (st.ports[-1] + nx.ports[0]) / 2
        if radix == 8:
            exps = [rotation_r8(1, N, a) for a in range(N)]
            kind = "general"
        else:
            exps = [rotation_r23(s, 6, a) for a in range(N)]
            kind = ("mj", "w8", "general")[(s - 1) % 3]
        rim = {"general": T.gen, "w8": T.w8, "mj": T.mj}[kind]
        c.circle(x, y0, 9, T.bg, mix(rim, "#ffffff", 0.35), 1.6)
        k = 3.4
        c.path(f"M{x - k:g} {y0 - k:g}l{2 * k:g} {2 * k:g}M{x - k:g} {y0 + k:g}l{2 * k:g} {-2 * k:g}", None, mix(rim, "#ffffff", 0.2), 1.6, cap="round")
        leave = st.first + (st.radix - 1) * st.length
        on = f.cls(f.show(0.1, 0.92))
        for a, e in enumerate(exps):
            cl = classify(e, N)
            if cl == "one":
                continue
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[cl]
            label = "$-j$" if cl == "mj" else f"$W_8$" if (cl == "w8" and e == 8) else "$W_8^3$" if cl == "w8" else str(e)
            c.open(f'class="{on}" {f.at(a + leave)} opacity="0"')
            c.rect(x - 15, y0 - 42, 30, 19, fill, line, 1.3, 9.5)
            c.ctext(x, y0 - 32.5, label, 12, ink, 600)
            c.close()


def clock(f, T, S, radix):
    """Clock counter: decimal, and the digits that control the stages."""
    c = f.c
    f.counter(932, 47, [str(t) for t in range(N)], 28, T.ink, anchor="end")
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    base = 8 if radix == 8 else 2
    digits = 2 if radix == 8 else 6
    w = 21
    x0 = 932 - digits * (w + 3) + 3
    c.text(x0 - 10, 75, "octal" if radix == 8 else "binary", 13.5, T.ink2, "end")
    for d in range(digits):
        x = x0 + d * (w + 3)
        weight = base ** (digits - 1 - d)
        period = base * weight
        c.rect(x, 59, w, 22, S.unit, None, 0, 5)
        f.open(f.cls(f.show(period - weight, period, period=period, own=0)))
        c.rect(x, 59, w, 22, S.busy, None, 0, 5)
        f.close()
        show_digit(f, T, S, x + w / 2, 75.5, base, period)


def show_digit(f, T, S, x, y, base, period):
    for v in range(base):
        f.open(f.cls(f.show(v * period / base, (v + 1) * period / base, period=period, own=0, soft=0.08)))
        f.c.text(x, y, str(v), 14.5, "#ffffff" if v == base - 1 else T.ink, "middle", 600)
        f.close()


def waves(f, T, S, stages, radix, y):
    """When each butterfly computes, and a line that shows the present clock."""
    c = f.c
    x0, step = 150, 12.2
    x1 = x0 + 64 * step
    h, gap = (18, 28) if radix == 8 else (13, 19)
    c.line(28, y - 16, W - 28, y - 16, T.hair, 1)
    c.text(28, y + 6, "when it computes", 13, T.ink2)
    top = y + 22
    for q, st in enumerate(stages):
        yy = top + q * gap
        c.text(x0 - 14, yy + h / 2 + 4.5, ("butterfly 1", "butterfly 2")[q] if radix == 8 else st.label, 13, T.ink, "end", 500)
        c.rect(x0, yy, 64 * step, h, S.unit, None, 0, 4)
        period = st.radix * st.length
        for t in range(period - st.length, 64, period):
            c.rect(x0 + t * step + 0.6, yy, st.length * step - 1.2, h, S.busy, None, 0, 4)
    bottom = top + (len(stages) - 1) * gap + h
    for t in range(0, 65, 8):
        c.line(x0 + t * step, bottom + 3, x0 + t * step, bottom + 7, T.edge, 1)
        if t < 64:
            c.text(x0 + (t + 0.5) * step, bottom + 20, str(t), 12, T.ink2, "middle")
    f.open(f.cls(f.move([(0, x0, 0), (64, x1, 0)], tol=0, own=0)))
    c.line(0, top - 7, 0, bottom + 5, T.gen, 2, cap="round")
    c.circle(0, top - 7, 4, T.gen)
    f.close()


def draw_r8(T):
    return film(T, 8)


def draw_r2(T):
    return film(T, 2)
