"""Animation: the sixteen clocks of the memory-based radix-2^3 processor."""
from models.flowgraph import bitrev
from models.memory_based import bank_of

from .fig_memory23 import element
from .machine import CW, LANE, states, word_color
from .parts import H1, MICRO, SMALL, TXT, W, new
from .svgkit import steps

EL = "radix2^3"
PAUSE, SEC = 4, 1.0                      # steps between two transforms, seconds per step


def draw(T):
    st = states(64, EL)
    clocks = len(st) - 1
    n = clocks + PAUSE
    dur = n * SEC
    c = new(T, 416, "The memory-based radix-2^3 processor at work",
            "Animation. Sixteen clocks: in each one eight words leave eight different banks, pass the rotator, the open "
            "butterfly and the multipliers, and return to their addresses.")
    show = lambda t: [int(i == t) for i in range(n)]
    c.text(24, 34, "The memory-based radix-2³ processor at work, $N=64$", H1, T.ink, weight=600)
    for t in range(clocks):
        rd = st[t][1]["read"]
        c.text(560, 34, f"clock {t}: stage {rd['pass'] + 1}, group $b={rd['group']}$", 14.5, T.ink, weight=600,
               opacity=int(t == 0), inner=steps("opacity", show(t), dur))
    c.text(560, 34, "finished, the next 64 samples are loaded", 14.5, T.ink2, weight=600, opacity=0,
           inner=steps("opacity", [int(i >= clocks) for i in range(n)], dur))
    top = 106
    Y = [top + m * LANE for m in range(8)]
    bottom = Y[-1] + 44
    xb, xr, xp, xm, xw, xe = 92, 330, 436, 696, 744, 890
    wr_ = 66
    c.wire([(xe, top), (xe, bottom), (40, bottom), (40, top)], T.ink, 4, r=12)
    c.circle(xe, top, 2, T.ink)
    c.circle(40, top, 2, T.ink)
    for y in Y:
        c.line(xb + 8 * CW, y, xe, y, T.edge, 1.4)
        c.wire([(40, y), (xb - 24, y)], T.ink, 1.5, head=T.ink, size=6)
    # banks
    where = {(bank_of(a, 6, 8), a >> 3): a for a in range(64)}
    h = 19
    for j in range(8):
        y = top + j * LANE
        c.ctext(xb - 13, y, str(j), SMALL, T.ink, 600)
        for r in range(8):
            a = where[j, r]
            seq = [word_color(T, a, st[t][0][a], EL) for t in range(clocks)]
            seq += [word_color(T, a, 2, EL)] * (PAUSE - 1) + [word_color(T, a, 0, EL)]
            x = xb + r * CW
            c.rect(x + 0.8, y - h / 2, CW - 1.6, h, seq[0][0], None, 0, 3, inner=steps("fill", [q[0] for q in seq], dur))
            c.text(x + CW / 2, y + (MICRO + 0.5) * 0.35, str(a), MICRO + 0.5, seq[0][1], "middle", 500,
                   inner=steps("fill", [q[1] for q in seq], dur))
            on = [int(t < clocks and a in st[t][1]["read"]["addr"]) for t in range(n)]
            c.rect(x - 0.4, y - h / 2 - 1.2, CW + 0.8, h + 2.4, None, T.ink, 2, 4.5, opacity=on[0], inner=steps("opacity", on, dur))
    c.ctext(xb + 4 * CW, top - 27, "eight banks", TXT, T.ink)
    # rotators, one set of wires per clock
    for x, lab in ((xr, "read rotator"), (xw, "write rotator")):
        c.rect(x, top - 14, wr_, 7 * LANE + 28, T.panel, T.edge, 1.2, 7)
        c.ctext(x + wr_ / 2, top - 27, lab, TXT, T.ink)

    def wires(x, t, source, colors):
        c.open(f'fill="none" stroke-width="2.2" stroke-linecap="round" opacity="{int(t == 0)}"')
        c.add(steps("opacity", show(t), dur))
        for m in range(8):
            y0, y1, xc = top + source[m] * LANE, top + m * LANE, x + wr_ / 2
            c.add(f'<path stroke="{colors[m]}" d="M{x + 5} {y0}C{xc:g} {y0} {xc:g} {y1} {x + wr_ - 5} {y1}"/>')
        c.close()
    for t in range(clocks):
        rd = st[t][1]["read"]
        s, stage = rd["group"], rd["pass"]
        wait = T.data[s if stage == 0 else bitrev(s, 3)]
        wires(xr, t, [(m + s) % 8 for m in range(8)], [wait] * 8)
        wires(xw, t, [(j - s) % 8 for j in range(8)],
              [T.data[bitrev((j - s) % 8, 3)] if stage == 0 else T.ink3 for j in range(8)])
    element(c, T, xp, top)
    # multipliers
    c.ctext(xm - 4, top - 27, "$\\times W_{64}^{bk_0}$", TXT, T.gen_d)
    for m in range(1, 8):
        y = Y[m]
        exps = [st[t][1]["write"]["exp"][m] if t < clocks else 0 for t in range(n)]
        fills = [T.gen if e else T.gen_t for e in exps]
        c.rect(xm - 14, y - 8.5, 28, 17, fills[0], None, 0, 8.5, inner=steps("fill", fills, dur))
        for v in sorted(set(exps)):
            on = [int(e == v) for e in exps]
            c.text(xm, y + SMALL * 0.35, str(v) if v else "1", SMALL, T.on_gen if v else T.gen_d, "middle", 600,
                   opacity=on[0], inner=steps("opacity", on, dur))
    # key
    y = 394
    x = 40
    for draw_key, lab in (("pale", "before stage 1"), ("full", "after stage 1"), ("grey", "finished"), ("ring", "read in this clock")):
        fill = {"pale": T.tint[4], "full": T.data[4], "grey": T.row, "ring": T.bg}[draw_key]
        c.rect(x, y - 9, 22, 18, fill, T.ink if draw_key == "ring" else None, 2, 3.5)
        x += 30 + c.text(x + 30, y + 4.5, lab, TXT, T.ink2) + 26
    c.text(x + 4, y + 4.5, "one step per second", TXT, T.ink3)
    return c
