"""One butterfly of the memory-based radix-2^3 processor between recalling and storing, for 8, 4, 2 and 1 words per clock."""
import numpy as np

from models.flowgraph import bitrev
from models.memory_based import run_memory_fft

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

B = 3                                    # butterfly 3: the addresses 3, 11, ..., 59
STEP, PITCH, STUB = 52, 20, 24           # width of a clock, distance of the lines, memory left and right of a panel
AT = ((9, 5.6), (33, 5.6), (44.6, 0))    # place of the levels I, II, III inside a clock, distance of crossing pairs


def life(P):
    """Clocks of butterfly B in stage 1, counted from its first word: recalled, stored, and (clock, level, slot, slot) of its twelve pairs."""
    _, trace, info = run_memory_fft(np.ones(64), P)
    recall, store = {}, {}
    for t, row in enumerate(trace):
        for kind, book in (("read", recall), ("write", store)):
            r = row[kind]
            if r and (r["pass"], r["group"]) == (0, B):
                book.update({m: t for m in r["slots"]})
    t0 = min(recall.values())
    pairs = sorted((t - t0, level, a, b) for t, level, a, b, tag in info["pairs"] if tag == (0, B))
    return {m: t - t0 for m, t in recall.items()}, {m: t - t0 for m, t in store.items()}, pairs, info


def place(level, m):
    off, d = AT[level]
    return off + (m % (4 >> level)) * d


def free_spot(x0, x1, crossing):
    """Middle of the widest piece of a bar that no butterfly crosses."""
    cuts = [x0] + sorted(x for x in crossing if x0 < x < x1) + [x1]
    a, b = max(zip(cuts, cuts[1:]), key=lambda q: q[1] - q[0])
    return (a + b) / 2


def panel(c, T, S, x0, y0, P, letter, last=False):
    """One version; x0 is the left edge of the memory stub, y0 the first line."""
    recall, store, pairs, info = life(P)
    end = max(store.values()) + 1
    X = lambda t: x0 + STUB + t * STEP
    ys = [y0 + m * PITCH for m in range(8)]
    c.text(x0, y0 - 52, letter, H1, T.ink3, weight=600)
    c.text(x0 + 20, y0 - 52, f"{P} word{'s' if P > 1 else ''} per clock", H1, T.ink, weight=600)
    c.text(x0 + 20, y0 - 33, f"{info['adders']} adders, {info['words'] or 'no'} registers", TXT, T.ink2)
    for t in range(end):                 # the clocks as quiet columns
        c.rect(X(t) + 1, y0 - 13, STEP - 2, 7 * PITCH + 26, "#f1f4fa", None, 0, 7)
        c.ctext(X(t) + STEP / 2, ys[7] + 25, str(t), SMALL, T.ink2)
    tone = [mix(S.pale[B], S.full[B], v) for v in (0.0, 0.42, 0.95)]
    at = {m: [] for m in range(8)}
    for t, level, a, b in pairs:
        for m in (a, b):
            at[m].append((t, X(t) + place(level, a)))
    for m, y in enumerate(ys):
        k0 = bitrev(m, 3)
        c.line(x0, y, X(recall[m]) + 1, y, tone[1], 3, cap="round")
        c.line(X(store[m] + 1) - 1, y, X(end) + STUB, y, S.full[k0], 3, cap="round")
        edges = [X(recall[m]) + 1] + [x for _, x in at[m]] + [X(store[m] + 1) - 1]
        for i, fill in enumerate(tone + [S.full[k0]]):
            c.rect(edges[i], y - 6.5, edges[i + 1] - edges[i], 13, fill, None)
        for i in (0, 1):                 # interim results that wait for later clocks
            wait = at[m][i + 1][0] - at[m][i][0]
            if wait:
                crossing = [X(t) + place(level, a) for t, level, a, b in pairs if a <= m <= b]
                c.ctext(free_spot(edges[i + 1], edges[i + 2], crossing), y, str(wait), SMALL, T.ink, 600)
        for x in (edges[0], edges[-1]):  # an access to the memory
            c.circle(x, y, 4.2, T.bg, T.gen, 2)
        if last:
            c.circle(X(end) + STUB + 14, y, 9, S.full[k0])
            c.ctext(X(end) + STUB + 14, y, str(k0), SMALL, T.ink, 600)
    for t, level, a, b in pairs:
        x = X(t) + place(level, a)
        c.line(x, ys[a], x, ys[b], LEVEL(S)[level], 2.3, cap="round")
        c.circle(x, ys[a], 3.1, LEVEL(S)[level])
        c.circle(x, ys[b], 3.1, LEVEL(S)[level])
    return X(end) + STUB


def LEVEL(S):
    return S.busy, "#5a78b8", "#8d62b5"


def addresses(c, T, x, y0):
    for m in range(8):
        c.text(x, y0 + m * PITCH + 4.2, str(8 * m + B), 12, T.ink2, "end")
    c.text(x, y0 - 15, "address", SMALL, T.ink2, "end")
    c.text(x, y0 + 7 * PITCH + 29, "clock", SMALL, T.ink2, "end")


def draw(T):
    S = Soft(T)
    c = new(T, 600, "One butterfly between recalling and storing",
            "The eight words at the addresses 3, 11, ..., 59 in the memory-based radix-2^3 processor. With eight words per clock the three levels work in "
            "one clock. With four, two and one word per clock the twelve small butterflies spread over 3, 7 and 15 clocks, and the interim "
            "results wait between the levels in 4, 6 or 7 registers.")
    x0, y1, y2 = 74, 86, 344
    addresses(c, T, x0 - 10, y1)
    addresses(c, T, x0 - 10, y2)
    x = panel(c, T, S, x0, y1, 8, "a")
    x = panel(c, T, S, x + 70, y1, 4, "b")
    x = panel(c, T, S, x + 26, y1, 2, "c", True)
    c.ctext(x + 14, y1 - 24, "$k_0$", TXT, T.ink2)
    x = panel(c, T, S, x0, y2, 1, "d", True)
    c.ctext(x + 14, y2 - 24, "$k_0$", TXT, T.ink2)
    y, x = 554, 28
    c.line(x, y, x + 26, y, mix(S.pale[B], S.full[B], 0.42), 3, cap="round")
    x += 34 + c.text(x + 34, y + 4.5, "rests in the memory", TXT, T.ink2) + 20
    c.circle(x + 5, y, 4.2, T.bg, T.gen, 2)
    x += 17 + c.text(x + 17, y + 4.5, "recalled or stored", TXT, T.ink2) + 20
    for level, text in enumerate(("level I", "II", "III")):
        c.line(x + 4, y - 7, x + 4, y + 7, LEVEL(S)[level], 2.3, cap="round")
        c.circle(x + 4, y - 7, 3.1, LEVEL(S)[level])
        c.circle(x + 4, y + 7, 3.1, LEVEL(S)[level])
        x += 14 + c.text(x + 14, y + 4.5, text, TXT, T.ink2) + 14
    x += 6
    for v, text in ((0.42, "after level I"), (0.95, "after level II")):
        c.rect(x, y - 6.5, 24, 13, mix(S.pale[B], S.full[B], v), None)
        x += 31 + c.text(x + 31, y + 4.5, text, TXT, T.ink2) + 16
    c.text(28, y + 29, "Broad bars: the word is inside the butterfly. The numbers are the clocks that an interim result waits there in registers.", TXT, T.ink2)
    return c
