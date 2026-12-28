"""When the adders of both pipelines work."""
import numpy as np

from models.pipelines import run_r23sdf, run_r8sdf

from .parts import H1, MICRO, SMALL, TXT, W, new


def runs(flags):
    out, start = [], None
    for t, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = t
        if not f and start is not None:
            out.append((start, t))
            start = None
    return out


def draw(T):
    x = np.ones(64 * 3)
    t8, t2 = run_r8sdf(x, 64)[1], run_r23sdf(x, 64)[1]
    c = new(T, 534, "When the adders work",
            "Sixty-four clocks of a running stream. Rows are as high as the number of complex adders they contain, "
            "24 for a radix-8 butterfly and 2 for a radix-2 butterfly; solid areas are clocks in which the adders work.")
    x0, dx, u = 150, 10.3, 4.4
    X = lambda t: x0 + t * dx
    c.text(24, 34, "Height of a bar = its complex adders, width = clocks. Solid = the adders work", H1, T.ink, weight=600)
    y = 84
    c.text(x0 - 12, y - 14, "clock", SMALL, T.ink3, "end")
    for t in range(0, 65, 8):
        c.ctext(X(t), y - 18, str(t), SMALL, T.ink2)
        c.line(X(t), y - 8, X(t), 494, T.hair, 1)
    xr = X(64) + 22
    c.text(xr, y - 14, "adders", SMALL, T.ink3)
    c.text(xr + 58, y - 14, "work in", SMALL, T.ink3)

    def bar(y, flags, adders, name, sub=None, r=3):
        h = adders * u
        c.rect(X(0), y, 64 * dx, h, T.bf2, None, 0, r)
        for a, b in runs(flags):
            c.rect(X(a), y, (b - a) * dx, h, T.bf, None, 0, min(r, 3))
        c.text(x0 - 12, y + h / 2 + (4.5 if not sub else -3), name, TXT, T.ink, "end", 600)
        if sub:
            c.text(x0 - 12, y + h / 2 + 14, sub, SMALL, T.ink2, "end")
        busy = sum(flags)
        c.text(xr, y + h / 2 + 4.5, str(adders), TXT, T.ink, weight=600)
        c.text(xr + 58, y + h / 2 + 4.5, f"{busy} of 64", TXT, T.ink)
        return y + h, busy * adders
    work8 = work2 = 0
    c.text(24, y + 12, "Radix 8", 14, T.ink, weight=600)
    for s in (0, 1):
        flags = [t8[64 + t]["mode"][s] == "compute" for t in range(64)]
        y, w = bar(y, flags, 24, f"stage {s + 1}", ("clock = $(7\\ast)_8$", "clock = $(\\ast 7)_8$")[s])
        work8 += w
        y += 10
    c.rect(x0 - 2, y - 6, 64 * dx + 4, 34, T.bg)
    c.text(x0, y + 11, f"48 adders × 64 clocks: {work8} of {48 * 64:,} possible additions are used, 12.5 %", TXT, T.ink2)
    y += 46
    c.text(24, y + 9, "Radix 2³", 14, T.ink, weight=600)
    for s in range(6):
        flags = [t2[64 + t]["mode"][s] == "compute" for t in range(64)]
        y, w = bar(y, flags, 2, ["I", "II", "III"][s % 3], r=2)
        work2 += w
        y += 9 if s != 2 else 17
    c.rect(x0 - 2, y - 5, 64 * dx + 4, 60, T.bg)
    c.text(x0, y + 14, f"12 adders × 64 clocks: {work2} of {12 * 64} possible additions are used, 50 %", TXT, T.ink2)
    assert work8 == work2 == 384
    c.text(24, y + 40, "The solid areas are equal: 384 complex additions per transform.", TXT, T.ink, weight=600)
    return c
