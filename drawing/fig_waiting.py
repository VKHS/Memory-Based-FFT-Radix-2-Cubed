"""One interim result and three ways to wait: moving registers, a commutator, an address."""
from .film import Soft, Track
from .film_sdf import arch, hop
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

K0, N0 = 2, 3                            # the example: A[2,3], word 19
R = 11


def waits():
    """Clocks from the butterfly of stage 1 that makes A[k0,n0] to the butterfly of stage 2 that uses it."""
    grid = [(k0, n0) for k0 in range(8) for n0 in range(8)]
    return {
        "R8SDF": {(k0, n0): (63 + 8 * k0) - (56 + n0) for k0, n0 in grid},
        "R8MDC": {(k0, n0): (7 + k0) - n0 for k0, n0 in grid},
        "memory": {(k0, n0): (8 + k0) - n0 for k0, n0 in grid},
    }


def spot(c, T, S, x, y, label, strength=1.0):
    """The word at one moment; earlier moments are paler."""
    fill = mix(S.full[K0], "#ffffff", 0.72 * (1 - strength))
    c.circle(x, y, R, fill, mix(S.full[K0], "#ffffff", 0.25), 1)
    c.ctext(x, y, str(label), 11, T.ink, 600)


def place(c, S, x, y, r=R):
    c.circle(x, y, r, S.place, S.place_line, 1)


def bar(c, T, x0, x1, y, label, marks, h=22):
    """A piece of a butterfly with the numbers of its gates."""
    c.rect(x0, y, x1 - x0, h, mix(T.bf, "#ffffff", 0.22), None, 0, 7)
    for x, m in marks:
        c.line(x, y - 13, x, y, mix(T.bf, "#ffffff", 0.22), 2)
        c.ctext(x, y + h / 2, m, SMALL, "#ffffff", 600)
    c.ctext((x0 + x1) / 2, y + h + 13, label, TXT, T.ink2)


def table(c, T, x0, y0, values, title, mean):
    """Waiting time of all 64 interim results; the example is framed."""
    cw, ch = 27, 17.5
    c.text(x0, y0 - 34, title, TXT, T.ink, weight=600)
    c.text(x0 + 8 * cw, y0 - 34, f"mean {mean:g}", TXT, T.ink2, "end")
    for i in range(8):
        c.ctext(x0 + (i + 0.5) * cw, y0 - 10, str(i), SMALL - 1, T.ink3)
        c.ctext(x0 - 11, y0 + (i + 0.5) * ch, str(i), SMALL - 1, T.ink3)
    c.ctext(x0 + 8 * cw + 13, y0 - 10, "$n_0$", 12.5, T.ink2)
    c.ctext(x0 - 12, y0 + 8 * ch + 9, "$k_0$", 12.5, T.ink2)
    for (k0, n0), v in values.items():
        c.rect(x0 + n0 * cw + 0.8, y0 + k0 * ch + 0.8, cw - 1.6, ch - 1.6, mix("#eaf1fb", "#6f8fc4", v / 63), None, 0, 3)
        c.ctext(x0 + (n0 + 0.5) * cw, y0 + (k0 + 0.5) * ch, str(v), SMALL, T.ink, 600 if (k0, n0) == (K0, N0) else 400)
    c.rect(x0 + N0 * cw - 0.5, y0 + K0 * ch - 0.5, cw + 1, ch + 1, None, T.ink, 2, 4)


def factor(c, T, x, y):
    """The twiddle factor of the example, W64^6."""
    c.rect(x - 13, y - 9, 26, 18, mix(T.gen, "#ffffff", 0.12), None, 0, 9)
    c.ctext(x, y, str(K0 * N0), 12, "#ffffff", 600)


def head(c, T, y, letter, title, text):
    c.text(28, y, letter, H1, T.ink3, weight=600)
    w = c.text(48, y, title, H1, T.ink, weight=600)
    c.text(48 + w + 14, y, text, TXT, T.ink2)


def draw(T):
    S = Soft(T)
    c = new(T, 842, "One interim result, three ways to wait",
            "The way of the interim result A[2,3] from stage 1 to stage 2. In the R8SDF pipeline it moves through 20 registers in 20 clocks, in the "
            "R8MDC pipeline through 6 registers in 6 clocks, in the memory-based processor it rests at address 19 for 7 clocks. Three tables "
            "give the waiting time of all 64 interim results.")
    w = waits()
    xt = 702
    dark = mix(T.bf, "#ffffff", 0.22)

    # a: the delays of R8SDF
    y0 = 168
    head(c, T, 34, "a", "R8SDF", "the word moves on, one register per clock")
    a = [92 + 96 * j for j in range(3)]
    b = [360 + 34 * j for j in range(8)]
    tr = Track()
    tr.add([(a[0], y0)])
    spots = []
    for x0, x1 in zip(a, a[1:]):
        s0 = tr.len[-1]
        s1 = tr.add(arch(x0, x1, y0, 100, 15))
        spots += [s0 + (s1 - s0) * (q + 0.5) / 8 for q in range(8)]
    tr.add([(b[0], y0)])
    for x0, x1 in zip(b, b[1:]):
        s0 = tr.len[-1]
        s1 = tr.add(hop(x0, x1, y0, 24))
        spots.append((s0 + s1) / 2)
    tr.add([(b[-1] + 26, y0)])
    c.path(tr.d(), None, S.track, 1.6, join="round")
    c.wire([(40, y0 - 44), (40, y0), (a[0], y0)], S.track, 1.6, r=12)
    for i, s in enumerate(spots):
        x, y = tr.at(s)
        spot(c, T, S, x, y, 60 + i, 0.35 + 0.65 * i / 19) if i < 20 else place(c, S, x, y)
    bar(c, T, a[0] - 22, a[2] + 22, y0 + 14, "butterfly 1", [(x, str(2 - i)) for i, x in enumerate(a)])
    bar(c, T, b[0] - 14, b[-1] + 14, y0 + 14, "butterfly 2", [(x, str(7 - i)) for i, x in enumerate(b)])
    xm = (a[2] + b[0]) / 2
    c.circle(xm, y0, 9, T.bg, mix(T.gen, "#ffffff", 0.3), 1.6)
    c.path(f"M{xm - 3.4:g} {y0 - 3.4:g}l6.8 6.8M{xm - 3.4:g} {y0 + 3.4:g}l6.8 -6.8", None, mix(T.gen, "#ffffff", 0.15), 1.6, cap="round")
    factor(c, T, xm, y0 - 32)
    for x, l1, l2 in ((a[0], "clock 59:", "gate 2 gives $A[2,3]$"), (b[4], "clock 79:", "gate 3 takes it")):
        c.ctext(x, y0 + 70, l1, TXT, T.ink, 600)
        c.ctext(x, y0 + 87, l2, TXT, T.ink)
        c.circle(x, y0, 4.2, T.ink)
    table(c, T, xt, 88, w["R8SDF"], "clocks of waiting", 31.5)
    c.line(28, 282, W - 28, 282, T.hair, 1)

    # b: the commutator of R8MDC
    top, lane = 352, 24
    Y = [top + lane * m for m in range(8)]
    head(c, T, 310, "b", "R8MDC", "the word waits on its lane, changes the lane, waits again")
    pre = [None] + [156 + 26 * r for r in range(7)]
    post = [None] + [418 + 26 * (7 - d) for d in range(1, 8)]
    sw = (336, 396)
    for m, y in enumerate(Y):
        c.line(100, y, sw[0], y, S.track, 1.4)
        c.line(sw[1], y, 598, y, S.track, 1.4)
        for r in range(1, m + 1):
            place(c, S, pre[r], y, 10)
        for d in range(1, 8 - m):
            place(c, S, post[d], y, 10)
    c.rect(sw[0], Y[0] - 14, sw[1] - sw[0], 7 * lane + 28, "#ffffff", "#dbe2ee", 1.2, 8)
    way = f"M100 {Y[K0]}H{sw[0]}C{sum(sw) / 2} {Y[K0]} {sum(sw) / 2} {Y[N0]} {sw[1]} {Y[N0]}H598"
    c.path(way, None, mix(S.full[K0], "#ffffff", 0.1), 2.6, cap="round")
    factor(c, T, 122, Y[K0])
    clock = 4
    for x, y in [(pre[1], Y[K0]), (pre[2], Y[K0])] + [(post[d], Y[N0]) for d in (4, 3, 2, 1)]:
        spot(c, T, S, x, y, clock, 0.35 + 0.65 * (clock - 4) / 5)
        clock += 1
    for x, name in ((64, "butterfly 1"), (598, "butterfly 2")):
        c.rect(x, Y[0] - 14, 36, 7 * lane + 28, dark, None, 0, 8)
        c.text(x + 22.5, Y[0] + 3.5 * lane, name, TXT, "#ffffff", "middle", 600, rotate=-90)
    c.ctext(128, Y[0] - 26, "lane $k_0$", TXT, T.ink2)
    c.ctext(570, Y[0] - 26, "lane $n_0$", TXT, T.ink2)
    c.text(64, Y[7] + 32, "*clock 3:* $A[2,3]$ enters lane 2", TXT, T.ink)
    c.text(634, Y[7] + 32, "*clock 9:* it leaves lane 3", TXT, T.ink, "end")
    c.ctext(sum(sw) / 2, Y[7] + 27, "clock 5", TXT, T.ink)
    table(c, T, xt, 364, w["R8MDC"], "clocks of waiting", 7)
    c.line(28, 562, W - 28, 562, T.hair, 1)

    # c: one address in the memory
    top = 628
    Y = [top + 22 * m for m in range(8)]
    head(c, T, 590, "c", "Memory", "the word rests, only the address is remembered")
    q, xs = 24, 238
    c.rect(xs - q / 2 - 7, Y[0] - 18, 8 * q + 14, 7 * 22 + 36, "#ffffff", "#dbe2ee", 1.2, 9)
    for j in range(8):
        for r in range(8):
            place(c, S, xs + r * q, Y[j], 9)
    j = (K0 + N0) % 8
    x = xs + K0 * q
    c.path(f"M100 {Y[K0]}C150 {Y[K0]} 150 {Y[j]} 190 {Y[j]}H{x}", None, mix(S.full[K0], "#ffffff", 0.1), 2.6, cap="round")
    factor(c, T, 122, Y[K0] + 1)
    c.path(f"M{x} {Y[j]}H{xs + 8 * q + 14}C{xs + 8 * q + 80} {Y[j]} {xs + 8 * q + 80} {Y[N0]} 598 {Y[N0]}", None, mix(S.full[K0], "#ffffff", 0.1), 2.6, cap="round")
    for i in range(8):
        c.circle(xs - q / 2 - 18, Y[i], 8, T.bg)
        c.ctext(xs - q / 2 - 18, Y[i], str(i), SMALL, T.ink2, 600)
    c.ctext(xs - q / 2 - 18, Y[0] - 22, "bank", SMALL, T.ink2)
    c.circle(x, Y[j], 14, "#ffffff", T.ink, 2)
    c.circle(x, Y[j], R, S.full[K0])
    c.ctext(x, Y[j], "19", 11, T.ink, 600)
    for xb, name in ((64, "butterfly, now"), (598, "butterfly, later")):
        c.rect(xb, Y[0] - 14, 36, 7 * 22 + 28, dark, None, 0, 8)
        c.text(xb + 22.5, Y[0] + 3.5 * 22, name, TXT, "#ffffff", "middle", 600, rotate=-90)
    c.text(462, Y[5] + 21, "*address 19:* bank 5,", TXT, T.ink)
    c.text(462, Y[5] + 38, "row 2, clocks 4 to 10", TXT, T.ink)
    c.text(64, Y[7] + 34, "*clock 3:* $A[2,3]$ is stored", TXT, T.ink)
    c.text(634, Y[7] + 34, "*clock 10:* it is recalled", TXT, T.ink, "end")
    table(c, T, xt, 638, w["memory"], "clocks of waiting", 8)
    return c
