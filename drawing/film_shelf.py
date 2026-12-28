"""Film: one delay of eight words, once as a shift register and once as a memory with a moving address.

The stream is that of the last delay of stage 1 in the R8SDF pipeline: the interim results
A[1,0..7], A[2,0..7], ... Both versions give out the same word in every clock.
"""
from .film import Film, Soft, W, ease, smooth
from .svgkit import num
from .theme import mix

L, GROUPS = 8, 4                         # words in the delay, colours before the film repeats
FOLLOW = (2, 3)                          # A[2,3], word 19
Q, X0, R = 66, 262, 19                   # pitch and first place, radius of a word
Y1, Y2, BUS = 170, 396, 314              # belt, shelf, wire above the shelf
XI, XO = 150, 812                        # input and output


def film(T):
    S = Soft(T)
    n = L * GROUPS
    f = Film(T, 508, "The same delay twice: a belt and a shelf",
             "Film. Above, a shift register: eight words move one place in every clock. Below, a memory: the words rest, and an address moves "
             "from place to place; the old word leaves and the new one takes its place. The same words come out at the same clocks.",
             n, 1.9, start=n - 0.35)
    c = f.c
    c.text(28, 40, "The same delay twice: as a belt and as a shelf", 18, T.ink, weight=600)
    c.text(28, 62, "Eight interim results wait for eight clocks. The number is $n_0$, the colour is $k_0$; the ring is $A[2,3]$.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(n)], 28, T.ink, anchor="end")
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    belt(f, T, S, n)
    c.line(28, 234, W - 28, 234, T.hair, 1)
    shelf(f, T, S, n)
    counts(f, T, S)
    return f


def pearl(f, S, T, i):
    """Word i of the stream."""
    k0, n0 = 1 + i // L, i % L
    if (k0, n0) == FOLLOW:
        f.symbol("ring", lambda: f.c.circle(0, 0, R + 5, "#ffffff", T.ink, 2.2))
    f.symbol(("word", k0), lambda: f.c.circle(0, 0, R, S.full[k0], None))
    f.symbol(("n0", n0), lambda: f.c.ctext(0, 0, str(n0), 15, T.ink, 600))


def places(c, S, y, label=False, T=None):
    for r in range(L):
        c.circle(X0 + r * Q, y, R, S.place, "#d3dbe8", 1.2)
        if label:
            c.ctext(X0 + r * Q, y + R + 17, str(r), 13, T.ink2, 600)


def ends(c, T, y):
    c.ctext(XI - 68, y - 7, "from the", 13, T.ink2)
    c.ctext(XI - 68, y + 10, "delay before", 13, T.ink2)
    c.ctext(XO + 64, y - 7, "to the next", 13, T.ink2)
    c.ctext(XO + 64, y + 10, "stage", 13, T.ink2)


def belt(f, T, S, n):
    c = f.c
    c.text(28, 112, "Belt", 15.5, T.ink, weight=600)
    c.text(68, 112, "a shift register: all words move on by one place in every clock", 13.5, T.ink2)
    c.line(XI, Y1, XO, Y1, S.track, 2)
    places(c, S, Y1)
    ends(c, T, Y1)
    stops = [XI] + [X0 + r * Q for r in range(L)] + [XO]
    pts = [(0, stops[0], Y1)]
    for p in range(L + 1):               # clock p after the arrival: from stop p to stop p + 1
        pts += [(1 + p + i / 6, stops[p] + (stops[p + 1] - stops[p]) * ease(i / 6), Y1) for i in range(1, 7)]
    life = f.fade([(0.45, 0), (0.8, 1), (L + 2.2, 1), (L + 2.5, 0)])
    way = f.cls(f.move(pts, tol=0.3), life)
    for i in [q for q in range(n) if (1 + q // L, q % L) != FOLLOW] + [(FOLLOW[0] - 1) * L + FOLLOW[1]]:
        c.open(f'class="{way}" {f.at(i - 1)} transform="translate({XI} {Y1})" opacity="0"')
        pearl(f, S, T, i)
        c.close()


def shelf(f, T, S, n):
    """Place r always holds the word with n0 = r. In clock i place i mod 8 gives its old word and takes the new one."""
    c = f.c
    c.text(28, 266, "Shelf", 15.5, T.ink, weight=600)
    c.text(72, 266, "a memory: the words rest, the address moves on by one in every clock", 13.5, T.ink2)
    c.path(f"M{XI} {BUS}H{XO}", None, S.track, 2)
    for r in range(L):
        c.line(X0 + r * Q, BUS, X0 + r * Q, Y2 - R, S.track, 1.4)
    c.rect(X0 - R - 14, Y2 - R - 10, 7 * Q + 2 * R + 28, 2 * R + 46, None, "#dbe2ee", 1.4, 14)
    places(c, S, Y2, True, T)
    ends(c, T, BUS)
    c.text(X0 - R - 26, Y2 + R + 22, "address", 13, T.ink2, "end")
    # the address: a frame that glides to the next place
    pts = [(0, X0, Y2)]
    for r in range(1, L + 1):
        pts += [(r - 0.10 + 0.20 * i / 4, X0 + (r - 1) % L * Q + smooth(i / 4) * Q * (1 if r < L else -(L - 1)), Y2) for i in range(5)]
    pts = [p for p in pts if p[0] <= L] + [(L, X0, Y2)]
    f.open(f.cls(f.move(pts, period=L, own=0, tol=0)))
    c.rect(-R - 8, -R - 7, 2 * R + 16, 2 * R + 40, mix(T.gen, "#ffffff", 0.93), T.gen, 2, 11)
    f.close()
    for r in range(L):                   # the number of the place stays readable above the frame
        c.ctext(X0 + r * Q, Y2 + R + 17, str(r), 13, T.ink, 600)
    for i in range(n):
        x = X0 + i % L * Q
        a = 1.0                          # the word arrives one clock after its own time starts
        pts = [(0, XI, BUS)]
        pts += [(a + 0.42 + 0.26 * u / 5, XI + (x - XI) * smooth(u / 5), BUS) for u in range(6)]
        pts += [(a + 0.68 + 0.20 * u / 4, x, BUS + (Y2 - BUS) * smooth(u / 4)) for u in range(1, 5)]
        b = a + L
        pts += [(b + 0.12, x, Y2)] + [(b + 0.12 + 0.18 * u / 4, x, Y2 + (BUS - Y2) * smooth(u / 4)) for u in range(1, 5)]
        pts += [(b + 0.30 + 0.26 * u / 5, x + (XO - x) * smooth(u / 5), BUS) for u in range(1, 6)]
        c.open(f'class="{f.cls(f.move(pts, tol=0.3), f.fade([(0.45, 0), (0.8, 1), (L + 2.2, 1), (L + 2.5, 0)]))}" {f.at(i - 1)} '
               f'transform="translate({num(x)} {Y2})" opacity="0"')
        pearl(f, S, T, i)
        c.close()


def counts(f, T, S):
    c = f.c
    for y, v, text in ((112, "8", "words written in every clock"), (266, "1", "word written in every clock")):
        w = c.text(932, y, text, 13.5, T.ink2, "end")
        c.text(932 - w - 9, y, v, 24, T.ink, "end", 600)
    c.text(28, 484, "Both give out the same word in every clock. The belt remembers by moving, the shelf remembers by the address.", 13.5, T.ink)


def draw(T):
    return film(T)
