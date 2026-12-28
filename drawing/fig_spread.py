"""The eight words of one radix-8 butterfly in both pipelines: one clock or eight clocks, 24 additions in both."""
from models.flowgraph import bitrev

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

N0 = 3                                   # the butterfly of the samples 3, 11, ..., 59
LINES = [8 * m + N0 for m in range(8)]
X0, STEP = 98, 6.72


def level_clocks(a):
    """Clocks at which the levels I, II and III of R2^3SDF transform the word on line a."""
    out, before = [], 0
    for L in (32, 16, 8):
        out.append((a | L) + before)     # the partner with the higher line number is the second to arrive
        before += L
    return out


def additions():
    """Clock -> number of complex additions and subtractions for this butterfly in R2^3SDF."""
    count = {}
    for a in LINES:
        for t in level_clocks(a):
            count[t] = count.get(t, 0) + 1
    return count


def X(t):
    return X0 + (t + 0.5) * STEP


def band(c, y, t0, t1, fill, text=None, T=None, h=15):
    if t1 <= t0:
        return
    c.rect(X(t0) + 0.8, y - h / 2, (t1 - t0) * STEP - 1.6, h, fill, None, 0, 4)
    if text:
        c.ctext(X(t0) + 23, y, text, SMALL, T.ink, 500)


def comb(c, t, ys, color, shift=0.0):
    x = X(t) + shift
    c.line(x, ys[0], x, ys[-1], color, 2.6, cap="round")
    for y in ys:
        c.circle(x, y, 4, color)


def flag(c, S, t, y, to):
    """The clock above the picture, with a thin line down to its first butterfly."""
    w = 24 if t < 100 else 30
    c.line(X(t), y + 8, X(t), to, "#b9c4d6", 1, dash="2 3")
    c.rect(X(t) - w / 2, y - 8, w, 16, S.busy, None, 0, 5)
    c.ctext(X(t), y, str(t), 11, "#ffffff", 600)


def axis(c, T, y, end=120):
    c.line(X(0), y, X(end), y, T.edge, 1)
    for t in range(0, end + 1, 8):
        c.line(X(t), y, X(t), y + 4, T.edge, 1)
        c.text(X(t), y + 17, str(t), SMALL, T.ink2, "middle")


def draw(T):
    S = Soft(T)
    c = new(T, 812, "One butterfly in both pipelines",
            "The eight words with n0 = 3. In R8SDF they meet in one clock, 59, and one block of 24 adders computes all results. In R2^3SDF they meet in "
            "pairs in twelve small butterflies between the clocks 35 and 107. The interim results between the levels wait in the delays.")
    dark = S.busy
    tone = [mix(S.pale[N0], S.full[N0], v) for v in (0.0, 0.42, 0.95)]
    # a: radix 8
    y0, pitch = 84, 21
    c.text(28, 34, "a", H1, T.ink3, weight=600)
    c.text(48, 34, "R8SDF: all eight words meet in one clock", H1, T.ink, weight=600)
    ys = [y0 + i * pitch for i in range(8)]
    for a, y in zip(LINES, ys):
        c.text(X0 - 14, y + 4.5, f"$x[{a}]$", 12.5, T.ink, "end")
        band(c, y, a, 59, tone[0])
        band(c, y, 59, a + 56, S.full[a // 8])
        c.text(X(max(59, a + 56)) + 8, y + 4.5, f"$A[{a // 8},3]$", 12.5, T.ink)
    flag(c, S, 59, ys[0] - 20, ys[0])
    comb(c, 59, ys, dark)
    # b: radix 2^3
    y0, pitch = 332, 25
    c.text(28, 276, "b", H1, T.ink3, weight=600)
    c.text(48, 276, "R2³SDF: they meet in pairs, in twelve small butterflies", H1, T.ink, weight=600)
    c.text(48, 296, "The numbers in the bars are the clocks that an interim result waits between two levels.", TXT, T.ink2)
    ys = {a: y0 + i * pitch for i, a in enumerate(LINES)}
    for a, y in ys.items():
        t1, t2, t3 = level_clocks(a)
        k0 = bitrev(a // 8, 3)
        c.text(X0 - 14, y + 4.5, f"$x[{a}]$", 12.5, T.ink, "end")
        band(c, y, a, t1, tone[0])
        band(c, y, t1, t2, tone[1], str(t2 - t1), T)
        band(c, y, t2, t3, tone[2], str(t3 - t2), T)
        band(c, y, t3, a + 56, S.full[k0])
        c.text(X(max(t3, a + 56)) + (14 if t3 >= a + 56 else 8), y + 4.5, f"$A[{k0},3]$", 12.5, T.ink)
    small = [(level_clocks(a)[level], level, a, a + L) for a in LINES for level, L in enumerate((32, 16, 8)) if not a & L]
    for t in sorted({q[0] for q in small}):
        flag(c, S, t, y0 - 22, min(ys[a] for u, _, a, _ in small if u == t))
    color = (dark, "#5a78b8", "#8d62b5")
    for t, level, a, b in small:
        comb(c, t, [ys[a], ys[b]], color[level], (level - 1) * 4.6)
    y = y0 + 8 * pitch + 4
    x = X0
    for fill, text in ((tone[0], "input"), (tone[1], "after level I"), (tone[2], "after level II"), (S.full[2], "result")):
        c.rect(x, y - 7, 24, 14, fill, None, 0, 4)
        x += 32 + c.text(x + 32, y + 4.5, text, TXT, T.ink2) + 18
    for level, name in enumerate(("I", "II", "III")):
        c.line(x + 6, y - 7, x + 6, y + 7, color[level], 2.6, cap="round")
        c.circle(x + 6, y - 7, 3.2, color[level])
        c.circle(x + 6, y + 7, 3.2, color[level])
        x += 18 + c.text(x + 16, y + 4.5, name, TXT, T.ink2) + 14
    # c: the additions
    base, s = 760, 7.4
    c.line(28, 572, W - 28, 572, T.hair, 1)
    c.text(28, 600, "c", H1, T.ink3, weight=600)
    c.text(48, 600, "The same 24 additions: a tower or steps", H1, T.ink, weight=600)
    c.text(48, 620, "One square is one complex addition or subtraction.", TXT, T.ink2)
    red = mix(T.data[4], "#ffffff", 0.35)
    for i in range(24):                  # radix 8: a tower four squares wide would not be true to the clock, so it is one clock wide
        c.rect(X(59) - 11.5, base - (i + 1) * (s - 1.2), 10, s - 2.2, S.unit, "#b9c4d6", 0.8, 1.5)
    for t, n in additions().items():
        for i in range(n):
            c.rect(X(t) + 1.5, base - (i + 1) * (s - 1.2), 10, s - 2.2, red, None, 0, 1.5)
        c.ctext(X(t) + 6.5, base - (n + 1) * (s - 1.2) - 5, str(n), 11, T.ink, 600)
    c.ctext(X(59) - 6.5, base - 25 * (s - 1.2) - 5, "24", 11, T.ink, 600)
    c.rect(X(66), 640, 12, 12, S.unit, "#b9c4d6", 0.8, 2)
    c.text(X(66) + 18, 650.5, "radix 8: 24 adders, all in clock 59", TXT, T.ink2)
    c.rect(X(66), 662, 12, 12, red, None, 0, 2)
    c.text(X(66) + 18, 672.5, "radix 2³: 2 + 2 + 2 adders, spread over eight clocks", TXT, T.ink2)
    axis(c, T, base + 6)
    c.text(X0 - 14, base + 23, "clock", SMALL, T.ink2, "end")
    return c
