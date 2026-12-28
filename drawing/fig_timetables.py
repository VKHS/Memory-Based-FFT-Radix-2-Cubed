"""The flow graph on the clock: when every machine computes every butterfly of the same graph."""
import numpy as np

from models.flowgraph import bitrev
from models.memory_based import run_memory_fft, slot_address

from .film import Soft
from .parts import H1, TXT, W, new
from .theme import mix

N, FOLLOW = 64, 19
X0, STEP, PITCH = 92, 6.18, 2.35         # clock 0, width of a clock, distance of two lines
SMALL = 12


def r8sdf():
    combs = [(56 + b, 1, [b + 8 * i for i in range(8)], b) for b in range(8)]
    combs += [(63 + 8 * b, 2, [8 * b + i for i in range(8)], b) for b in range(8)]
    return dict(come=list(range(N)), go=[a + 63 for a in range(N)], combs=combs, end=127, radix=8)


def r8mdc():
    combs = [(b, 1, [b + 8 * i for i in range(8)], b) for b in range(8)]
    combs += [(7 + b, 2, [8 * b + i for i in range(8)], b) for b in range(8)]
    return dict(come=[a % 8 for a in range(N)], go=[7 + a // 8 for a in range(N)], combs=combs, end=15, radix=8)


def r23sdf():
    combs, before = [], 0
    for s in range(6):
        L = 32 >> s
        for a in range(N):
            if a & L:
                combs.append((a + before, s + 1, [a - L, a], a % 8 if s < 3 else bitrev(a // 8, 3)))
        before += L
    return dict(come=list(range(N)), go=[a + 63 for a in range(N)], combs=combs, end=127, radix=2)


def memory(P, element):
    _, trace, info = run_memory_fft(np.ones(N), P, element)
    if element == "radix8":
        combs = [(r["clock"], r["read"]["pass"] + 1, r["read"]["addr"], r["read"]["group"]) for r in trace]
    else:
        combs = []
        for t, level, m0, m1, (q, b) in info["pairs"]:
            combs.append((t, 3 * q + level + 1, [slot_address(6, q, b, m) for m in (m0, m1)], b if q == 0 else bitrev(b, 3)))
    return dict(come=[None] * N, go=[None] * N, combs=combs, end=info["clocks"], radix=8 if element == "radix8" else 2)


def panel(c, T, S, x0, y0, m, title, sub):
    """64 lines; a line starts when its word arrives, changes colour with every butterfly and ends when its result leaves."""
    first = 1 if m["radix"] == 8 else 3
    c.text(x0, y0 - 27, title, H1, T.ink, weight=600)
    c.text(x0, y0 - 9, sub, TXT, T.ink2)
    h = 63 * PITCH
    c.rect(x0 - 3, y0 - 3, m["end"] * STEP + 6, h + 6, "#ffffff", None, 0, 4)
    X = lambda t: x0 + (t + 0.5) * STEP
    seen = {a: [] for a in range(N)}
    for t, s, lines, col in m["combs"]:
        for a in lines:
            seen[a].append((t, s))
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        y = y0 + a * PITCH
        n0, k0 = a % 8, a // 8 if m["radix"] == 8 else bitrev(a // 8, 3)
        ev = sorted(seen[a])
        start = X(m["come"][a]) if m["come"][a] is not None else x0
        stop = X(m["go"][a]) if m["go"][a] is not None else x0 + m["end"] * STEP
        turn = [t for t, s in ev if s == first][0]
        last = ev[-1][0]
        if a == FOLLOW:
            c.line(start, y, stop, y, T.ink, 3.8, cap="round")
        for xa, xb, color in ((start, X(turn), mix(T.data[n0], "#ffffff", 0.55)), (X(turn), X(last), mix(T.data[k0], "#ffffff", 0.12)), (X(last), stop, T.row)):
            if xb > xa:
                c.line(xa, y, xb, y, color, 1.25)
    for t, s, lines, col in m["combs"]:
        color = T.data[col]
        ys = [y0 + a * PITCH for a in lines]
        c.line(X(t), ys[0], X(t), ys[-1], color, 1.7, cap="round")
        for y in ys:
            c.circle(X(t), y, 1.45, color)


def axis(c, T, x0, y, end, step=8, labels=True):
    c.line(x0, y, x0 + end * STEP, y, T.edge, 1)
    for t in range(0, end + 1, step):
        x = x0 + (t + 0.5) * STEP
        c.line(x, y, x, y + 4, T.edge, 1)
        if labels:
            c.text(x, y + 16, str(t), SMALL, T.ink2, "middle")


def draw(T):
    S = Soft(T)
    h = 63 * PITCH
    c = new(T, 806, "One flow graph, five timetables",
            "The 64 lines of the flow graph with time as the horizontal axis, for the pipelines and the memory-based processors. All machines "
            "compute the same butterflies on the same lines; only the clocks differ.")
    y1, y2, y3 = 66, 308, 566
    c.text(28, y1 + 4, "line 0", SMALL, T.ink2)
    c.text(28, y1 + h + 4, "line 63", SMALL, T.ink2)
    panel(c, T, S, X0, y1, r8sdf(), "R8SDF", "one word per clock, 48 adders")
    axis(c, T, X0, y1 + h + 8, 128)
    panel(c, T, S, X0, y2, r23sdf(), "R2³SDF", "one word per clock, 12 adders")
    axis(c, T, X0, y2 + h + 8, 128)
    x = X0
    for m, title, sub in ((r8mdc(), "R8MDC", "8 words, 48 adders"), (memory(8, "radix8"), "Memory, radix 8", "8 words, 24 adders"),
                          (memory(8, "radix2^3"), "Memory, radix 2³", "8 words, 24 adders"), (memory(4, "radix2^3"), "Memory, radix 2³", "4 words per clock, 12 adders")):
        panel(c, T, S, x, y3, m, title, sub)
        axis(c, T, x, y3 + h + 8, m["end"])
        x += m["end"] * STEP + (62 if m["end"] < 30 else 0)
    for i, line in enumerate(("Every picture is the", "same flow graph.", "", "Its width is the time", "for one transform,", "its height the storage.")):
        c.text(800, y3 + 14 + 20 * i, line, TXT, T.ink if i < 2 else T.ink2)
    y = y3 + h + 52
    c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
    items = [("pale", "input word, waits for stage 1"), ("full", "result of stage 1, waits for stage 2"), ("done", "finished"), ("comb", "butterfly"), ("ring", "line 19, the ringed word")]
    x = 28
    for kind, text in items:
        yy = y + 12
        if kind == "comb":
            c.line(x + 12, yy - 9, x + 12, yy + 9, T.data[4], 2, cap="round")
            for q in (-9, 0, 9):
                c.circle(x + 12, yy + q, 2.2, T.data[4])
        else:
            if kind == "ring":
                c.line(x, yy, x + 24, yy, T.ink, 5, cap="round")
            c.line(x, yy, x + 24, yy, {"pale": mix(T.data[4], "#ffffff", 0.55), "full": mix(T.data[4], "#ffffff", 0.12), "done": T.row, "ring": mix(T.data[3], "#ffffff", 0.55)}[kind],
                   2.4 if kind != "ring" else 2)
        x += 32 + c.text(x + 32, yy + 4.5, text, TXT, T.ink2) + 24
    return c
