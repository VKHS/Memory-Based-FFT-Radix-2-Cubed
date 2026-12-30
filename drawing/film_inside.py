"""One clock of the memory-based radix-2^3 processor in slow motion: the eight words inside the open butterfly.

Every word is an arrow, and every arrow is the sum of its two tones, drawn in two colours. At each level the arrows of
two words are put tip to tail, for the sum and for the difference. The values are those of clock 3 of film_land.
"""
import cmath
import math

from models.flowgraph import bitrev, rotation_map
from models.values import TONES, memory_path, signal, tone

from .film import Film, Soft, smooth
from .svgkit import num, text_width
from .theme import mix

CLOCK, RAD = 3, 29                       # the clock that is shown, radius of a dial
UNITS = (17.0, 18.4, 13.0, 9.2)          # pixels for the size 1 in the four columns: the longest arrow fills its dial
X = (136, 378, 620, 838)                 # recalled, behind level I, II, III
TOP, LANE = 200, 62
Y = [TOP + LANE * m for m in range(8)]
STEPS, SECONDS = 13, 2.5
FLY = (1.0, 4.0, 7.0)                    # the arrows leave for level I, II, III
ADD = (1.85, 4.85, 7.85)                 # they stand tip to tail
SUM = (2.45, 5.45, 8.45)                 # the results are drawn
TURN = (3.1, 6.1, 9.1)                   # -j, W8, twiddle
END = 10.6                               # the next clock edge
HALF = math.sqrt(0.5)
STATE = (("recalled", None), ("I", "-j"), ("II", "W8"), ("III", "twiddle"))
INK = ("#1f86c1", "#9634b1")             # tone 11 and tone 38


def angle(v):
    """Angle on the screen in degrees."""
    return -math.degrees(cmath.phase(v)) if abs(v) > 1e-9 else 0.0


def step(v, unit):
    """The arrow of a value as a step on the screen."""
    return v.real * unit, -v.imag * unit


def arrow(c, L, color, sw=3.0):
    """An arrow of L pixels along the x axis."""
    h = min(9.5, 0.6 * L + 1.0)
    c.path(f"M0 0H{num(max(0.1, L - h * 0.7))}", None, color, sw, cap="round")
    c.path(f"M{num(L)} 0L{num(L - h)} {num(-h * 0.46)}L{num(L - h * 0.72)} 0L{num(L - h)} {num(h * 0.46)}Z", color)


def bend(x0, y0, x1, y1, n=8):
    """The way from one dial to the next."""
    return [(i / n, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * smooth(min(1, max(0, (i / n - 0.2) / 0.6)))) for i in range(n + 1)]


def draw(T):
    row = memory_path(signal())[CLOCK]
    parts = [{q: [complex(z) for z in u] for q, u in memory_path(tone(*t))[CLOCK]["values"].items()} for t in TONES]
    whole = {q: [complex(z) for z in u] for q, u in row["values"].items()}
    f = Film(T, 756, "One clock in slow motion",
             "Film. Eight words pass the three levels of the open butterfly. Every word is drawn as a blue arrow for the tone at k = 11 and a purple "
             "arrow for the tone at k = 38, tip to tail. Level I separates the colours, level II leaves four arrows, level III two.",
             STEPS, SECONDS, start=11.95, unit="step", active=11)
    f.digits = 3
    c, S = f.c, Soft(T)
    c.text(28, 40, "One clock in slow motion", 18, T.ink, weight=600)
    legend(c, T, row)
    story(f, T, row)
    edge(f, T, S)
    wires(f, T, S)
    dials(f, T, S, whole, parts, row)
    flying(f, T, parts)
    turns(f, T, S, row)
    energy(f, T, S, whole, parts)
    return f


def legend(c, T, row):
    x = 932
    for (k, *_), color in reversed(list(zip(TONES, INK))):
        x -= c.text(x, 40, f"tone $k={k}$", 13.5, T.ink2, "end") + 34
        c.open(f'transform="translate({num(x)} 35.5)"')
        arrow(c, 26, color)
        c.close()
        x -= 18
    c.text(x, 40, f"clock {CLOCK} of the transform", 13.5, T.ink2, "end")


def story(f, T, row):
    e = row["exp"]
    lines = [(12.55, 14.0, "Eight words leave eight banks. Every word is a sum of two tones, here two arrows tip to tail."),
             (1.0, 3.0, "Level I adds and subtracts words that are 4 lines apart. In the upper half the blue arrows cancel, in the lower half the purple ones."),
             (3.0, 4.0, "$-j$ turns two words by a quarter of a circle. It is only a swap and a sign."),
             (4.0, 6.0, "Level II, words that are 2 lines apart: arrows in the same direction add up, opposite arrows cancel."),
             (6.0, 7.0, "$W_8$ turns by 45°, $-j$ by 90°, $W_8^3$ by 135°."),
             (7.0, 9.0, "Level III, neighbours: only two words are left, one for each tone."),
             (9.0, 10.0, f"The twiddle factors turn them by {e[3]}/64 and by {e[6]}/64 of a circle."),
             (10.0, 12.55, "The next clock edge: all eight words are back at the addresses they came from.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.02, off - 0.02, soft=0.03, own=0)), 'opacity="0"')
        f.c.text(28, 66, text, 13.5, T.ink)
        f.close()


def edge(f, T, S):
    """The clock signal from one rising edge to the next, with the present moment."""
    c = f.c
    y0, y1 = 124, 98
    x0, x1 = X[0] - 60, X[3] + 72
    mid = (x0 + x1) / 2
    c.path(f"M{x0 - 24} {y0}H{x0}V{y1}H{mid}V{y0}H{x1}V{y1}H{x1 + 22}", None, S.busy, 1.8, join="round")
    c.text(x0 - 30, y0 + 1, "clk", 13, T.ink2, "end")
    for x in (x0, x1):
        c.path(f"M{x} {y1 + 7}l-4.5 8h9Z", S.busy)
    names = [("recall", X[0]), ("level I", X[1] - 84), ("$-j$", X[1]), ("level II", X[2] - 84), ("$W_8$", X[2]), ("level III", X[3] - 84), ("twiddle", X[3])]
    for text, x in names:
        c.ctext(x, y0 + 16, text, 12.5, T.ink2)
    pts = [(0, x0, 0), (0.3, X[0], 0)]
    for q in range(3):
        pts += [(FLY[q] + 0.1, X[q], 0), (ADD[q], X[q + 1] - 84, 0), (SUM[q] + 0.1, X[q + 1] - 84, 0), (TURN[q], X[q + 1], 0)]
    pts += [(TURN[2] + 0.8, X[3], 0), (END, x1, 0), (12.4, x1, 0)]
    f.open(f.cls(f.flight(pts, [(0, 1), (12.2, 1), (12.4, 0), (12.8, 0), (13, 1)], tol=0.1, own=0)))
    c.line(0, y1 - 8, 0, y0 + 5, T.gen, 2.2, cap="round")
    c.circle(0, y1 - 8, 4.5, T.gen)
    f.close()


def wires(f, T, S):
    """The butterflies of the three levels."""
    c = f.c
    for q in range(3):
        d = 4 >> q
        x0, x1 = X[q] + RAD, X[q + 1] - RAD
        lines = ""
        for m in range(8):
            if not m & d:
                for a, b in ((m, m), (m, m + d), (m + d, m), (m + d, m + d)):
                    lines += "M" + "L".join(f"{num(x)} {num(y)}" for _, x, y in bend(x0, Y[a], x1, Y[b], 1 if a == b else 40))
        c.path(lines, None, S.track, 1.5, join="round")
        f.open(f.cls(f.show(FLY[q], SUM[q] + 0.3, soft=0.12, own=0)), 'opacity="0"')
        c.path(lines, None, "#9fb0cb", 2.2, join="round")
        f.close()
        for m in range(8):               # the sign with which the lower word enters
            plus = not m & d
            c.circle(x1 - 12, Y[m], 8, S.busy if plus else "#ffffff", S.busy, 1.4)
            c.ctext(x1 - 12, Y[m] - 0.3, "+" if plus else "−", 14, "#ffffff" if plus else S.busy, 600)


def chain(values, unit, x=0.0, y=0.0):
    """Start points of arrows that are put tip to tail."""
    out = []
    for z in values:
        out.append((x, y))
        dx, dy = step(z, unit)
        x, y = x + dx, y + dy
    return out


def dials(f, T, S, whole, parts, row):
    c = f.c
    for q, (name, turned) in enumerate(STATE):
        for m in range(8):
            x, y = X[q], Y[m]
            on = 0.05 if q == 0 else SUM[q - 1]
            k0 = bitrev(m, 3)
            z = whole[name][m]
            live = abs(z) > 1e-9
            rim = S.line[CLOCK] if q < 3 else mix(S.full[k0], T.bf, 0.15)
            c.circle(x, y, RAD, "#ffffff", S.place_line, 1.2)
            f.open(f.cls(f.fade([(0, 0), (on, 0), (on + 0.25, 1), (12.3, 1), (12.7, 0)], own=0)), 'opacity="0"')
            c.circle(x, y, RAD, mix(S.pale[CLOCK], "#ffffff", 0.45 if live else 0.8) if q < 3 else mix(S.full[k0], "#ffffff", 0.55 if live else 0.86), rim, 1.6)
            c.circle(x, y, 2.4, T.ink3 if not live else T.ink)
            f.close()
            turn = 0.0
            if q and live:
                w = whole[turned][m]
                turn = (angle(w) - angle(z)) % 360
                turn = 0.0 if turn > 359.9 else turn
            pts = [(0, 0.0, 0.0), (on, 0.0, 0.0), (on + 0.3, 0.0, 1.0)]
            if q:
                pts += [(TURN[q - 1], 0.0, 1.0), (TURN[q - 1] + 0.65, turn, 1.0)]
            pts += [(12.3, turn, 1.0), (12.7, turn, 0.0)]
            if not live:
                continue
            c.open(f'transform="translate({num(x)} {num(y)})"')
            f.open(f.cls(f.track(pts, lambda a, o: f"transform:rotate({a:.1f}deg);opacity:{num(o)}", tol=0, own=0)), 'opacity="0"')
            values = [p[name][m] for p in parts]
            for z, color, (dx, dy) in zip(values, INK, chain(values, UNITS[q])):
                if abs(z) > 1e-9:
                    c.open(f'transform="translate({num(dx)} {num(dy)}) rotate({angle(z):.1f})"')
                    arrow(c, abs(z) * UNITS[q], color)
                    c.close()
            f.close()
            c.close()
    for m, a in enumerate(row["addr"]):
        c.text(X[0] - RAD - 10, Y[m] + 4.6, f"$x[{a}]$", 13.5, T.ink, "end")
        strong = abs(whole["III"][m]) > 1e-9
        c.text(X[3] + RAD + 9, Y[m] + (12 if m else 4.6), f"$A[{bitrev(m, 3)},{CLOCK}]$", 13.5, T.ink if strong else T.ink3)


def flying(f, T, parts):
    """Copies of the arrows on their way into the sum and into the difference, where they stand tip to tail."""
    c = f.c
    for q in range(3):
        src = STATE[q][1] or STATE[q][0]
        d, u0, u1 = 4 >> q, UNITS[q], UNITS[q + 1] * HALF
        for out in range(8):
            a, b = out & ~d, out | d
            sign = 1 if out == a else -1
            order = sorted(range(2), key=lambda p: abs(parts[p][src][a] + sign * parts[p][src][b]))   # the arrows that cancel come first
            x, y = X[q + 1], Y[out]
            for p in order:
                total = abs(parts[p][src][a] + sign * parts[p][src][b])
                for m, s in ((a, 1), (b, sign)):
                    z = parts[p][src][m]
                    if abs(z) < 1e-9:
                        continue
                    x0, y0 = chain([part[src][m] for part in parts], u0, X[q], Y[m])[p]
                    t0, t1 = FLY[q] + 0.1, ADD[q]
                    pts = []
                    for u, px, py in bend(x0, y0, x, y, 10):
                        flip = 180 * smooth(min(1, max(0, (u - 0.55) / 0.35))) if s < 0 else 0
                        pts.append((t0 + (t1 - t0) * u, px, py, angle(z) + flip, 1 - (1 - u1 / u0) * u))
                    way = f.track(pts, lambda X_, Y_, r, k: f"transform:translate({X_:.1f}px,{Y_:.1f}px) rotate({r:.1f}deg) scale({k:.3f})", tol=0.05, own=0)
                    gone = SUM[q] - 0.1 if total < 1e-9 else SUM[q] + 0.2
                    fade = f.fade([(0, 0), (t0, 0), (t0 + 0.05, 1), (gone, 1), (gone + 0.2, 0)], own=0)
                    f.open(f.cls(way, fade), 'opacity="0"')
                    arrow(c, abs(z) * u0, INK[p], 3.0)
                    f.close()
                    dx, dy = step(s * z, u1)
                    x, y = x + dx, y + dy


def turns(f, T, S, row):
    """The rotations behind the levels."""
    c = f.c
    maps = rotation_map(8, 3)
    for q in range(3):
        for m in range(8):
            e = int(maps[q][m]) * 8 if q < 2 else row["exp"][m]
            if not e:
                continue
            kind = "mj" if e % 16 == 0 else "w8" if e % 8 == 0 else "general"
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None), "mj": (T.bg, T.ink, T.mj)}[kind]
            label = {16: "$-j$", 8: "$W_8$", 24: "$W_8^3$"}[e] if q < 2 else str(e)
            w = max(26, text_width(label, 12, 600) + 12)
            x, y = X[q + 1] + RAD + 8 + w / 2, Y[m] - (18 if q < 2 else 11)
            c.rect(x - w / 2, y - 9, w, 18, fill, line, 1.3, 9, opacity=0.5)
            c.ctext(x, y, label, 12, ink, 600)
            f.open(f.cls(f.show(TURN[q] - 0.1, TURN[q] + 0.9, soft=0.12, own=0)), 'opacity="0"')
            c.rect(x - w / 2 - 2, y - 11, w + 4, 22, fill, line, 1.8, 11)
            c.ctext(x, y, label, 12.5, ink, 600)
            f.close()


def energy(f, T, S, whole, parts):
    """The energy of the eight words: always the same length, in fewer and fewer pieces."""
    c = f.c
    y, wide = Y[7] + 60, 172
    c.text(28, y + 4.5, "energy", 13, T.ink2)
    c.text(28, y + 49, "Every column of dials has its own scale. Every energy bar is as long as the first one: the sum never changes.", 12.5, T.ink3)
    for q, (name, _) in enumerate(STATE):
        size = [abs(z) ** 2 for z in whole[name]]
        total = sum(size)
        x0 = x = (X[0] - 52, X[1] - wide / 2, X[2] - wide / 2, 932 - wide)[q]
        c.rect(x - 1, y - 9, wide + 2, 18, "#ffffff", S.place_line, 1, 4)
        on = 0.05 if q == 0 else SUM[q - 1]
        f.open(f.cls(f.fade([(0, 0), (on, 0), (on + 0.35, 1), (12.3, 1), (12.7, 0)], own=0)), 'opacity="0"')
        count = 0
        for m, p in enumerate(size):
            if p / total < 1e-9:
                continue
            count += 1
            w = wide * p / total
            mixed = min(abs(part[name][m]) for part in parts) > 1e-9
            color = "#8f9dbb" if mixed else mix(INK[max((0, 1), key=lambda i: abs(parts[i][name][m]))], "#ffffff", 0.2)
            c.rect(x + 0.6, y - 7.5, max(1, w - 1.2), 15, color, None, 0, 3)
            x += w
        c.ctext(x0 + wide / 2, y + 23, f"in {count} words", 12.5, T.ink2)
        f.close()
