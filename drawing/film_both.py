"""Film: stage 1 of R8SDF and of R2^3SDF on the same clock, with the eight words of one butterfly in colour.

Both have 56 registers. The closed butterfly works for the eight words in one clock, the three
levels work for them in eight clocks.
"""
from models.flowgraph import bitrev

from .fig_spread import LINES, N0, additions, level_clocks
from .film import R, Film, Soft, W
from .film_sdf import Stage, crossings, curve, glide, path
from .svgkit import num
from .theme import mix

N, LOOP, SECONDS = 64, 128, 0.55         # two transforms of a running stream
Y8, Y2, XIN = 208, 546, 40
SMALL_R = 8


def stages():
    r8 = [Stage(8, 8, [76 + 74 * j for j in range(8)], 98, "one butterfly, 24 adders")]
    r2 = [Stage(2, 32, [140, 192], 106, "level I, 2 adders"), Stage(2, 16, [336, 386], 54, "level II, 2"), Stage(2, 8, [480, 554], 96, "level III, 2")]
    return r8, r2


def film(T):
    S = Soft(T)
    f = Film(T, 684, "Radix 8 and radix 2^3 on the same clock",
             "Film. Stage 1 of both pipelines in the same stream. Eight words of one butterfly are coloured. In R8SDF they meet in clock 59; in "
             "R2^3SDF they meet in pairs in twelve small butterflies. A bar counts the 24 additions.",
             LOOP, SECONDS, start=30.4, still=67.5)
    c = f.c
    c.text(28, 40, "Radix 8 and radix 2³ on the same clock", 18, T.ink, weight=600)
    c.text(28, 62, "Coloured: the eight words $x[3],\\,x[11],\\,\\dots,\\,x[59]$ of one butterfly. All other words of the stream are empty circles.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(LOOP)], 28, T.ink, anchor="end")
    c.text(870, 47, "clock", 13.5, T.ink2, "end")
    r8, r2 = stages()
    row(f, T, S, r8, Y8, 8, {t: 24 for t in (59,)}, "Radix 8")
    c.line(28, 286, W - 28, 286, T.hair, 1)
    row(f, T, S, r2, Y2, 2, additions(), "Radix 2³")
    marks(f, T, S)
    return f


def clocks_of(q, radix):
    """Clocks in which butterfly q works for the coloured words."""
    return {59} if radix == 8 else {level_clocks(a)[q] for a in LINES}


def row(f, T, S, stage, y0, radix, adds, name):
    c = f.c
    tr, places, gates = path(stage, y0, XIN, 622)
    c.path(tr.d(), None, S.track, 1.5, join="round")
    for s in places[1:-1]:
        x, y = tr.at(s)
        c.circle(x, y, SMALL_R, S.place, S.place_line, 0.9)
    yb = y0 + 18
    for q, st in enumerate(stage):
        x0, x1 = st.ports[0] - 14, st.ports[-1] + 14
        legs = "".join(f"M{x:g} {y0 + 5}V{yb}" for x in st.ports)
        mine = clocks_of(q, radix)
        period = st.radix * st.length
        first = st.first + period - st.length          # first clock with work for this transform
        c.path(legs, None, S.track, 1.5)
        c.rect(x0, yb, x1 - x0, 24, S.unit, None, 0, 8)
        f.open(f.cls(f.show(first % period + 0.2, first % period + st.length - 0.12, period=period, own=0)), 'opacity="0"')
        c.path(legs, None, "#b4bfd5", 2, cap="round")
        c.rect(x0, yb, x1 - x0, 24, "#b4bfd5", None, 0, 8)
        f.close()
        pts = [(0, 0)]
        for t in sorted(mine):
            pts += [(t + 0.15, 0), (t + 0.3, 1), (t + 0.9, 1), (t + 1.25, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.path(legs, None, S.busy, 2.6, cap="round")
        c.rect(x0, yb, x1 - x0, 24, S.busy, None, 0, 8)
        if radix == 2:
            for x, sign in zip(st.ports, "−+"):
                c.ctext(x, yb + 12, sign, 15, "#ffffff", 600)
        f.close()
        c.ctext((x0 + x1) / 2, yb + 40, st.label, 13, S.unit_ink, 500)
        for x in st.ports:
            c.circle(x, y0, 2.4, "#9aa7bd")
        if radix == 2 and st.length > 8:
            c.ctext((st.ports[0] + st.ports[1]) / 2, y0 - 30 - st.size, str(st.length), 34 if st.length == 32 else 24, "#ccd5e3", 600)
    # words: only the eight of one butterfly are coloured
    pts = glide(tr, places, gates, steps=4)
    way = f.cls(f.move(pts, tol=0.35), f.fade([(0, 0), (0.25, 1), (56.6, 1), (56.98, 0)]))
    x, y = tr.at(places[0])
    for t in range(LOOP):
        if t in LINES:
            continue
        c.open(f'class="{way}" {f.at(t)} transform="translate({num(x)} {num(y)})" opacity="0"')
        f.symbol("other", lambda: c.circle(0, 0, SMALL_R, "#f1f4f9", "#b9c4d6", 1))
        c.close()
    for a in LINES:
        when = crossings(stage, a)
        k0 = a // 8 if radix == 8 else bitrev(a // 8, 3)
        c.open(f'class="{way}" {f.at(a)} transform="translate({num(x)} {num(y)})" opacity="0"')
        pulse = []
        for w in when:
            pulse += [(w - 0.2, 1.0), (w, 1.25), (w + 0.35, 1.0)]
        f.open(f.cls(f.track(pulse, lambda s: f"transform:scale({s:.3f})", tol=0)))
        f.pearl(S, "pale", N0)
        for w, strength in zip(when[:-1], (0.35, 0.7)):
            f.open(f.cls(f.fade([(w - 0.1, 0), (w + 0.1, 1)])))
            f.pearl(S, "deep", N0, strength)
            f.close()
        f.open(f.cls(f.fade([(when[-1] - 0.1, 0), (when[-1] + 0.1, 1)])))
        f.pearl(S, "full", k0)
        f.close()
        f.number(a)
        f.close()
        c.close()
    c.ctext(x, y0 + 26, "$x[n]$", 13, T.ink2)
    # the additions for the coloured words
    xb, yc = 690, y0 - 92 if radix == 8 else y0 - 150
    c.text(xb, yc, name, 15.5, T.ink, weight=600)
    c.text(xb, yc + 21, "additions for the coloured words", 13, T.ink2)
    done = 0
    for i in range(24):
        x, y = xb + (i % 12) * 16, yc + 34 + (i // 12) * 16
        c.rect(x, y, 13, 13, S.unit, None, 0, 3)
    for t in sorted(adds):
        f.open(f.cls(f.fade([(0, 0), (t + 0.4, 0), (t + 0.7, 1), (LOOP - 2.6, 1), (LOOP - 2.2, 0)], own=0)), 'opacity="0"')
        for i in range(done, done + adds[t]):
            c.rect(xb + (i % 12) * 16, yc + 34 + (i // 12) * 16, 13, 13, mix(T.data[4], "#ffffff", 0.35), None, 0, 3)
        f.close()
        done += adds[t]
    total, edges = 0, [(0, 0)]
    for t in sorted(adds):
        total += adds[t]
        edges.append((t + 0.5, total))
    for (t0, v), t1 in zip(edges, [e[0] for e in edges[1:]] + [LOOP - 2.4]):
        f.open(f.cls(f.show(t0 if t0 else LOOP - 2.4, t1, own=0, soft=0.05)), 'opacity="0"')
        c.text(932, yc + 60, str(v), 26, T.ink, "end", 600)
        f.close()
    lines = [(0, 59, "the first words wait"), (59, 64, "all 24 in one clock"), (64, LOOP - 2.4, "done since clock 59")] if radix == 8 else \
            [(0, 35, "the first words wait"), (35, 107, "two for each small butterfly"), (107, LOOP - 2.4, "done since clock 107")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.3, off + 0.1, own=0, soft=0.2)), 'opacity="0"')
        c.text(xb, yc + 86, text, 13, T.ink)
        f.close()


def marks(f, T, S):
    """Clocks 0 to 127 with the work for the coloured words."""
    c = f.c
    x0, step, y = 112, 6.32, 641
    c.line(28, 615, W - 28, 615, T.hair, 1)
    for yy, name, work in ((y, "radix 8", {59: 24}), (y + 18, "radix 2³", additions())):
        c.text(x0 - 12, yy + 4.5, name, 13, T.ink2, "end")
        c.rect(x0, yy - 6, LOOP * step, 12, S.unit, None, 0, 4)
        for t in work:
            c.rect(x0 + t * step - 0.6, yy - 6, step + 1.2, 12, S.busy, None, 0, 2.5)
    f.open(f.cls(f.move([(0, x0, 0), (LOOP, x0 + LOOP * step, 0)], tol=0, own=0)))
    c.line(0, y - 12, 0, y + 27, T.gen, 2, cap="round")
    c.circle(0, y - 12, 4, T.gen)
    f.close()


def draw(T):
    return film(T)
