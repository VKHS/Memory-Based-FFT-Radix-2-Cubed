"""Film of the R8MDC pipeline: eight lanes, eight words per clock, one transform in a running stream.

A word that enters at clock n0 and leaves butterfly 1 on lane k0 waits k0 clocks, changes to
lane n0 in the switch, waits 7 - n0 clocks and reaches butterfly 2 at clock k0 + 7.
"""
from models.pipelines import rotation_r8

from .film import R, Film, Soft, W, ease, smooth
from .svgkit import num
from .theme import mix

N, FOLLOW = 64, 19
PERIOD, EARLY = 24, 3                    # three transforms of eight clocks; the film starts 3 clocks before the coloured one
LANE, TOP = 33, 152
Y = [TOP + LANE * m for m in range(8)]
STEP = 27
QUEUE = [104 - 26 * j for j in range(4)]
BF1, BF2 = (124, 166), (700, 742)
TIMES = 198
PRE = [None] + [234 + STEP * r for r in range(7)]                  # PRE[r], r = 1..7 clocks after butterfly 1
SWITCH = (416, 492)
POST = [None] + [516 + STEP * (7 - d) for d in range(1, 8)]        # POST[d], d clocks before butterfly 2
OUT = [None, 768, 794, 820, 846]


def places(k0, n0):
    """Place of the word at the start of every clock, counted from its entry: (x, lane)."""
    seq = [(QUEUE[0], k0)]
    seq += [(PRE[r], k0) for r in range(1, k0 + 1)]
    seq += [(POST[d], n0) for d in range(7 - n0, 0, -1)]
    return seq + [(OUT[j], n0) for j in (1, 2, 3, 4)]


def way(k0, n0):
    """Samples (clock from entry, x, y). Words cross the switch and the butterflies together."""
    pts = [(-3 + i / 6, QUEUE[3] + (QUEUE[2] - QUEUE[3]) * ease(i / 6), Y[k0]) for i in range(7)]
    for q in (2, 1):
        pts += [(-q + i / 6, QUEUE[q] + (QUEUE[q - 1] - QUEUE[q]) * ease(i / 6), Y[k0]) for i in range(1, 7)]
    seq = places(k0, n0)
    for t, ((x0, l0), (x1, l1)) in enumerate(zip(seq, seq[1:])):
        first, last = t == 0, x1 == OUT[1]
        turn = t == k0
        if not (first or last or turn):
            pts += [(t + i / 6, x0 + (x1 - x0) * ease(i / 6), Y[l0]) for i in range(1, 7)]
            continue
        marks = [(0.03, x0, l0)]
        if first:
            marks += [(0.12, BF1[0], l0), (0.27, BF1[1], l0), (0.35, TIMES, l0), (0.41, TIMES, l0)]
        if turn:
            marks += [(0.50 if first else 0.48, SWITCH[0], l0), (0.68, SWITCH[1], l1)]
        if last:
            marks += [(0.76, BF2[0], l1), (0.89, BF2[1], l1)]
        marks += [(0.97, x1, l1)]
        for (ta, xa, la), (tb, xb, lb) in zip(marks, marks[1:]):
            n = 6 if la != lb else 1
            pts += [(t + ta + (tb - ta) * i / n, xa + (xb - xa) * i / n, Y[la] + (Y[lb] - Y[la]) * smooth(i / n)) for i in range(0 if ta == 0.03 else 1, n + 1)]
    return pts, len(seq) - 1


def film(T):
    S = Soft(T)
    f = Film(T, 560, "R8MDC, clock by clock",
             "Film. Eight lanes carry eight words per clock through two radix-8 butterflies. Between them the words of one butterfly wait "
             "on different lanes, change lanes in a rotating switch and gather in one column for the second butterfly.",
             PERIOD, 2.2, start=PERIOD - EARLY - 0.4, early=EARLY, still=6.5)
    c = f.c
    c.text(28, 40, "R8MDC, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "Eight words enter in every clock. The columns dissolve before the switch and gather anew behind it.", 13.5, T.ink2)
    story(f, T, S)
    f.counter(932, 47, [str(t) if t < PERIOD - EARLY else f"−{PERIOD - t}" for t in range(PERIOD)], 28, T.ink, anchor="end")
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    for t in range(8):
        f.open(f.cls(f.show(t + 0.02, t + 0.98, period=8, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 74, f"column $n_0={t}$ enters", 13.5, T.ink2, "end")
        f.close()
    machine(f, T, S)
    for a in range(N):
        for turn in (1, 2):
            word(f, T, S, a, turn)
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        word(f, T, S, a, 0)
    blocks(f, T, S)
    ruler(f, T, S)
    return f


def story(f, T, S):
    c, a = f.c, FOLLOW
    k0, n0 = a // 8, a % 8
    lines = [(-EARLY, 0, "the coloured words are one transform; they come after the words of the one before"),
             (0, n0, f"$x[{a}]$ waits in lane {k0} for its turn"),
             (n0, n0 + 1, f"clock {n0}: butterfly 1 turns it into $A[{k0},{n0}]$, times $W_{{64}}^{{{k0 * n0}}}$"),
             (n0 + 1, n0 + k0, f"lane $k_0={k0}$ has {k0} registers before the switch"),
             (n0 + k0, n0 + k0 + 1, f"clock {n0 + k0}: the switch puts it on lane $n_0={n0}$"),
             (n0 + k0 + 1, k0 + 7, f"{7 - n0} registers: its column of eight words fills up"),
             (k0 + 7, k0 + 8, f"clock {k0 + 7}: butterfly 2 turns the whole column $k_0={k0}$ into results"),
             (k0 + 8, 15, f"it leaves as $X[{a // 8 + 8 * (a % 8)}]$"),
             (15, PERIOD - EARLY, "all 64 results have left, 15 clocks after the first sample came in")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.04, off - 0.04, soft=0.04, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def machine(f, T, S):
    c = f.c
    top = TOP - 30
    c.ctext(62, top, "next in", 13, T.ink2)
    c.ctext(TIMES, top, "$\\times W_{64}^{e}$", 13, T.gen_d)
    c.ctext((PRE[1] + PRE[7]) / 2, top, "lane $k_0$ waits $k_0$ clocks", 13, T.ink2)
    c.ctext(sum(SWITCH) / 2, top, "switch", 13, T.ink2)
    c.ctext((POST[7] + POST[1]) / 2, top, "lane $n_0$ waits $7-n_0$ clocks", 13, T.ink2)
    c.ctext(796, top, "results", 13, T.ink2)
    for y in Y:
        c.line(28, y, SWITCH[0], y, S.track, 1.4)
        c.line(SWITCH[1], y, 862, y, S.track, 1.4)
    for lane in range(8):
        for r in range(1, lane + 1):
            c.circle(PRE[r], Y[lane], R, S.place, S.place_line, 1)
        for d in range(1, 8 - lane):
            c.circle(POST[d], Y[lane], R, S.place, S.place_line, 1)
    c.rect(SWITCH[0], Y[0] - 18, SWITCH[1] - SWITCH[0], 7 * LANE + 36, "#ffffff", "#dbe2ee", 1.2, 9)
    xc = sum(SWITCH) / 2
    for r in range(8):
        f.open(f.cls(f.show(r + 0.04, r + 0.97, period=8, soft=0.04, own=0)), 'opacity="0"')
        for k0 in range(8):
            y0, y1 = Y[k0], Y[(r - k0) % 8]
            c.path(f"M{SWITCH[0]} {y0}C{xc} {y0} {xc} {y1} {SWITCH[1]} {y1}", None, mix(T.data[k0], "#ffffff", 0.45), 2, cap="round")
        f.close()
    for lane in range(1, 8):
        y = Y[lane]
        c.circle(TIMES, y, 9, T.bg, mix(T.gen, "#ffffff", 0.45), 1.5)
        k = 3.2
        c.path(f"M{TIMES - k:g} {y - k:g}l{2 * k:g} {2 * k:g}M{TIMES - k:g} {y + k:g}l{2 * k:g} {-2 * k:g}", None, mix(T.gen, "#ffffff", 0.35), 1.5, cap="round")
        for t in range(1, 8):
            e = rotation_r8(1, N, 8 * lane + t)
            kind = "general" if e % 8 else "w8" if e % 16 else "mj"
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[kind]
            f.open(f.cls(f.show(t + 0.05, t + 0.95, period=8, soft=0.05, own=0)), 'opacity="0"')
            c.rect(TIMES - 14, y - 9.5, 28, 19, fill, line, 1.3, 9.5)
            c.ctext(TIMES, y, "$-j$" if kind == "mj" else str(e), 12, ink, 600)
            f.close()


def blocks(f, T, S):
    """The two closed butterflies; both work in every clock."""
    c = f.c
    for (x0, x1), name, (a, b) in ((BF1, "radix-8 butterfly 1", (0.13, 0.28)), (BF2, "radix-8 butterfly 2", (0.77, 0.90))):
        y, h = Y[0] - 20, 7 * LANE + 40
        c.rect(x0, y, x1 - x0, h, S.unit, "#cfd8e6", 1.2, 10, opacity=0.95)
        c.text((x0 + x1) / 2 + 4.5, Y[0] + 3.5 * LANE, name, 13.5, S.unit_ink, "middle", 600, rotate=-90)
        f.open(f.cls(f.show(a, b, period=1, soft=0.03, own=0)), 'opacity="0"')
        c.rect(x0, y, x1 - x0, h, S.busy, None, 0, 10)
        c.text((x0 + x1) / 2 + 4.5, Y[0] + 3.5 * LANE, name, 13.5, S.busy_ink, "middle", 600, rotate=-90)
        f.close()


def word(f, T, S, a, turn):
    """turn = 0 is the coloured transform; the words of its neighbours are empty circles."""
    c = f.c
    k0, n0 = a // 8, a % 8
    pts, last = way(k0, n0)
    shifted = [(t + 3, x, y) for t, x, y in pts]
    t_in, t_out = 3 + 0.2, 3 + 7 - n0 + k0 + 0.82
    life = f.fade([(0, 0), (0.7, 1), (last + 3 - 0.8, 1), (last + 3 - 0.1, 0)])
    now = int((f.start - n0 - 8 * turn) % PERIOD)
    seq = places(k0, n0)
    x0, lane = seq[now] if now < len(seq) else (QUEUE[min(3, PERIOD - now)], k0)
    look = f'class="{f.cls(f.move(shifted, tol=0.3), life)}" {f.at(n0 + 8 * turn - 3)} transform="translate({num(x0)} {num(Y[lane])})"'
    c.open(look + ('' if now < len(seq) - 1 or PERIOD - now <= 3 else ' opacity="0"'))
    if turn:
        f.pearl(S, "other")
        c.close()
        return
    if a == FOLLOW:
        f.pearl(S, "ring")
    f.pearl(S, "pale", n0)
    f.open(f.cls(f.fade([(t_in - 0.03, 0), (t_in + 0.03, 1)])))
    f.pearl(S, "full", k0)
    f.close()
    f.open(f.cls(f.fade([(t_out - 0.02, 1), (t_out + 0.02, 0)])))
    f.number(a)
    f.close()
    f.open(f.cls(f.fade([(t_out - 0.02, 0), (t_out + 0.02, 1)])))
    f.pearl(S, "done")
    f.number(k0 + 8 * n0)
    f.close()
    c.close()


def ruler(f, T, S):
    """Which column each butterfly works on, clock by clock."""
    c = f.c
    x0, w, h = 130, 33, 24
    ys = (446, 480)
    c.line(28, 418, W - 28, 418, T.hair, 1)
    for y, name in zip(ys, ("butterfly 1", "butterfly 2")):
        c.text(x0 - 14, y + h / 2 + 4.5, name, 13, T.ink, "end", 500)
    for i in range(PERIOD):
        t = i - EARLY
        n0, k0 = t % 8, (t - 7) % 8
        x = x0 + i * w
        for y, mine, fill, line, v in ((ys[0], 0 <= t < 8, S.pale[n0], S.line[n0], n0), (ys[1], 7 <= t < 15, S.full[k0], None, k0)):
            c.rect(x + 1.5, y, w - 3, h, fill if mine else "#f1f4f9", line if mine else "#d5dce8", 1, 6)
            c.ctext(x + w / 2, y + h / 2, str(v), 12.5, T.ink if mine else "#66728a", 600 if mine else 400)
        c.ctext(x + w / 2, ys[1] + h + 14, str(t).replace("-", "−"), 12, T.ink2)
    c.text(x0, 546, "Butterfly 1 takes the columns $n_0=0\\,\\dots\\,7$, butterfly 2 the columns $k_0=0\\,\\dots\\,7$. Empty circles belong to the transforms before and after.",
           13, T.ink2)
    f.open(f.cls(f.move([(0, x0, 0), (PERIOD, x0 + PERIOD * w, 0)], tol=0, own=PERIOD - EARLY)))
    c.line(0, ys[0] - 7, 0, ys[1] + h + 5, T.gen, 2, cap="round")
    c.circle(0, ys[0] - 7, 4, T.gen)
    f.close()


def draw(T):
    return film(T)
