"""Adders and multipliers against throughput for every design at N = 512."""
from math import log2

import numpy as np

from models.costs import designs
from models.pipelines import run_r23mdc

from .parts import H1, SMALL, TXT, W, new
from .svgkit import text_width

N = 512


def draw(T):
    ds = designs(N)
    m8 = run_r23mdc(np.ones(N), 8)[1]
    ds.append(dict(name="R2^3MDC", kind="pipeline", radix="2^3", P=8, adders=m8["adders"], full=m8["multipliers"],
                   clocks=m8["clocks"]))
    for d in ds:
        nominal = d["clocks"] if d["kind"] == "pipeline" else 3 * N // d["P"]
        d["rate"] = N / nominal            # words per clock, without the few clocks of latency
    c = new(T, 566, "Adders and multipliers against throughput",
            "Two logarithmic charts for N = 512. All designs lie on three lines of adder utilisation: 100, 50 and "
            "12.5 percent. The number of full multipliers follows two lines, one for pipelines and one for memories.")
    blue = T.data[4]

    def tag(x, y, txt, anchor="start", weight=500, color=None):
        """A label on a small piece of background, so that no line runs through it."""
        w = text_width(txt, SMALL, weight)
        x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
        c.rect(x0 - 3, y - 11, w + 6, 15, T.bg, None, 0, 2)
        c.text(x, y, txt, SMALL, color or T.ink, anchor, weight)

    def chart(x0, y0, w, h, letter, title, sub, key, ymin, ymax, ticks, lines, labels, head):
        c.text(x0 - 46, 34, letter, H1, T.ink3, weight=600)
        c.text(x0 - 26, 34, title, H1, T.ink, weight=600)
        c.text(x0 - 26, 54, sub, TXT, T.ink2)
        xmin, xmax = 0.25, 13
        X = lambda v: x0 + w * (log2(v) - log2(xmin)) / (log2(xmax) - log2(xmin))
        Y = lambda v: y0 + h - h * (log2(v) - log2(ymin)) / (log2(ymax) - log2(ymin))
        for v in ticks:
            c.line(x0, Y(v), x0 + w, Y(v), T.hair, 1)
            c.text(x0 - 8, Y(v) + 4.5, str(v), SMALL, T.ink2, "end")
        for v, s in ((0.25, "¼"), (0.5, "½"), (1, "1"), (2, "2"), (4, "4"), (8, "8")):
            c.line(X(v), y0 + 8, X(v), y0 + h, T.hair, 1)
            c.ctext(X(v), y0 + h + 14, s, SMALL, T.ink2)
        c.ctext(x0 + w / 2, y0 + h + 36, "words per clock", TXT, T.ink)
        if head:
            c.text(x0 - 26, y0 - 2, head, SMALL, T.ink2)
        for k, a, lab, anchor in lines:
            b = ymax / k
            c.line(X(a), Y(k * a), X(b), Y(k * b), T.ink3, 1.4, dash="6 4")
            tag(X(b), y0 - 2, lab, anchor, 600, T.ink2)
        for (rate, val), dx, dy, anchor, txt in labels:
            tag(X(rate) + dx, Y(val) + dy, txt, anchor)
        for d in sorted(ds, key=lambda d: d["radix"] != "8"):
            x, y = X(d["rate"]), Y(d[key])
            r8 = d["radix"] == "8"
            shared = any(o["radix"] == "8" and o["kind"] == d["kind"] and o[key] == d[key] and abs(o["rate"] - d["rate"]) < 1e-9
                         for o in ds) and not r8
            if d["kind"] == "pipeline":
                if r8:
                    c.circle(x, y, 8.5, T.bg, T.ink, 2)
                else:
                    c.circle(x, y, 4.8 if shared else 6.4, blue)
            elif r8:
                c.rect(x - 8.5, y - 8.5, 17, 17, T.bg, T.ink, 2, 2.5)
            else:
                q = 4.6 if shared else 6
                c.rect(x - q, y - q, 2 * q, 2 * q, blue, None, 0, 1.5)

    chart(76, 92, 392, 326, "a", "Complex adders", "$N=512$; both axes are logarithmic", "adders", 4.6, 116, (6, 12, 24, 48, 96),
          [(9, 0.512, "100 %", "middle"), (18, 0.2557, "50 %", "middle"), (72, 0.25, "12.5 %", "middle")],
          [((1, 72), 16, 4, "start", "R8SDF"), ((8, 72), 15, 5, "start", "MDC"),
           ((1, 18), 14, 5, "start", "R2³SDF"), ((4, 36), 13, 5, "start", "R2³MDC"), ((2, 18), 13, 5, "start", "R2³MDC"),
           ((8 / 3, 24), 16, 5, "start", "memory, 8 words"), ((4 / 3, 12), 13, 5, "start", "memory, 4 words"),
           ((2 / 3, 6), 13, 5, "start", "memory, 2 words"), ((1 / 3, 6), 0, -13, "middle", "1 word")], "adders at work:")
    chart(558, 92, 350, 326, "b", "Full complex multipliers", "$W_8$ rotators are not counted", "full", 0.76, 20, (1, 2, 4, 8, 16),
          [(2, 0.38, "pipelines", "start"), (3, 0.2533, "memories", "end")],
          [((1, 2), 16, 5, "start", "both SDF"), ((8, 14), 15, 5, "start", "MDC"),
           ((4, 8), 13, 5, "start", "R2³MDC"), ((2, 4), 13, 5, "start", "R2³MDC"),
           ((8 / 3, 7), -15, 4, "end", "memory, 8 words"), ((4 / 3, 4), -12, 4, "end", "memory, 4 words"),
           ((2 / 3, 2), -12, 4, "end", "2 words"), ((1 / 3, 1), 12, 5, "start", "1 word")], None)
    y = 498
    c.line(24, y - 22, W - 24, y - 22, T.hair, 1)
    x = 24
    items = [("circle", False, "pipeline, radix 8"), ("circle", True, "pipeline, radix 2³"),
             ("rect", False, "memory-based, radix 8"), ("rect", True, "memory-based, radix 2³")]
    for shape, solid, t in items:
        cx = x + 9
        if shape == "circle":
            c.circle(cx, y, 6.4 if solid else 7.5, blue if solid else T.bg, None if solid else T.ink, 2)
        else:
            q = 6 if solid else 7.5
            c.rect(cx - q, y - q, 2 * q, 2 * q, blue if solid else T.bg, None if solid else T.ink, 2, 2)
        x += 24 + c.text(x + 24, y + 4.5, t, TXT, T.ink) + 28
    c.text(24, y + 32, "A blue mark inside an open one: radix 8 and radix 2³ cost the same there. The memory-based multipliers rest during the last pass, which",
           TXT, T.ink2)
    c.text(24, y + 50, "needs no twiddles; that is why their line lies higher.", TXT, T.ink2)
    return c
