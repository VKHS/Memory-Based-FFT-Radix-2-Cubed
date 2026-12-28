"""Clock diagram of the radix-8 delay-feedback pipeline."""
from models.flowgraph import classify

from .fig_r8sdf import name, trace
from .parts import H1, MICRO, SMALL, TXT, W, new, rotation_mark
from .theme import mix


def draw(T):
    tr = trace(3)
    c = new(T, 560, "Clock diagram of the radix-8 pipeline",
            "Top: 128 clocks of the pipeline: input, occupied registers, butterfly activity, twiddles and output. "
            "Bottom: the 18 clocks from 60 to 77 with every word written out.")
    x0, dx = 128, 6.35
    X = lambda t: x0 + t * dx
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "Two transform lengths, clock by clock", H1, T.ink, weight=600)
    y = 74
    for t in range(0, 129, 8):
        c.line(X(t), y - 6, X(t), 316, T.hair, 1)
        c.ctext(X(t), y - 16, str(t), SMALL, T.ink2)
    c.text(X(0) - 12, y - 12, "clock", SMALL, T.ink3, "end")

    def label(yc, a, b=None):
        c.text(X(0) - 12, yc + (4 if b is None else -3), a, TXT, T.ink, "end", 600)
        if b:
            c.text(X(0) - 12, yc + 13, b, SMALL, T.ink2, "end")

    # input stream
    h = 20
    label(y + h / 2, "input")
    for t in range(128):
        tag = tr[t]["in"]
        n0 = tag[2] % 8
        if tag[0] == 0:
            c.rect(X(t), y, dx + 0.15, h, T.tint[n0])
        else:
            c.rect(X(t), y + h - 4, dx + 0.15, 4, T.tint[n0])
    c.ctext(X(32), y + h / 2, "$x[0]\\dots x[63]$, coloured by $n_0$", SMALL, T.ink, 500)
    c.ctext(X(96), y + 7, "next transform", SMALL, T.ink2)
    # registers of stage 1
    y += 34
    hh = 56
    label(y + hh / 2, "56 registers", "of stage 1")
    c.rect(X(0), y, 128 * dx, hh, T.panel)
    for t in range(128):
        words = [w for box in tr[t]["before"][0] for w in box]
        a = sum(w is not None and w[:2] == (0, 0) for w in words)
        b = sum(w is not None and w[:2] == (0, 1) for w in words)
        n = sum(w is not None and w[0] == 1 for w in words)
        yb = y + hh
        c.rect(X(t), yb - n, dx + 0.15, n, T.hair)
        c.rect(X(t), yb - n - b, dx + 0.15, b, mix(T.data[4], T.bg, 0.05))
        c.rect(X(t), yb - n - b - a, dx + 0.15, a, T.tint[4])
    c.ctext(X(43), y + 38, "inputs", SMALL, T.ink, 500)
    c.ctext(X(76), y + 16, "results", SMALL, T.on_data[4], 600)
    c.ctext(X(104), y + 42, "next inputs", SMALL, T.ink2)
    # butterfly 1
    y += hh + 14
    label(y + 10, "butterfly 1")
    c.rect(X(0), y, 128 * dx, 20, T.bf2, None, 0, 3)
    c.rect(X(56), y, 8 * dx, 20, T.bf, None, 0, 3)
    c.rect(X(120), y, 8 * dx, 20, T.edge, None, 0, 3)
    c.ctext(X(60), y + 10, "56–63", SMALL, T.on_bf, 600)
    # what leaves stage 1 and its twiddles
    y += 34
    label(y + 10, "leaves stage 1")
    for k0 in range(8):
        c.rect(X(56 + 8 * k0) + 0.6, y, 8 * dx - 1.2, 20, T.data[k0], None, 0, 3)
        c.ctext(X(60 + 8 * k0), y + 10, f"$k_0={k0}$", SMALL, T.on_data[k0], 600)
    y += 24
    label(y + 6, "twiddle")
    for t in range(56, 120):
        e = tr[t]["exp"][0]
        kind = classify(e, 64)
        if kind == "one":
            c.rect(X(t) + 0.6, y + 5, dx - 1.2, 2, T.row)
        else:
            c.rect(X(t) + 0.6, y, dx - 1.2, 12, {"general": T.gen, "w8": T.w8, "mj": T.mj}[kind], None, 0, 1.5)
    # butterfly 2
    y += 24
    label(y + 10, "butterfly 2")
    c.rect(X(0), y, 128 * dx, 20, T.bf2, None, 0, 3)
    for t in range(128):
        if tr[t]["mode"][1] == "compute" and tr[t]["out"][1] and tr[t]["out"][1][0] == 0:
            c.rect(X(t), y, dx, 20, T.bf, None, 0, 1.5)
        elif tr[t]["mode"][1] == "compute":
            c.rect(X(t), y, dx, 20, T.edge, None, 0, 1.5)
    # output
    y += 30
    label(y + 10, "output")
    c.rect(X(63), y, 64 * dx, 20, T.row, None, 0, 3)
    c.ctext(X(95), y + 10, "$X[0]$ leaves at clock 63, $X[63]$ at clock 126", SMALL, T.ink, 500)

    # zoom
    yz = 352
    c.line(24, yz - 20, W - 24, yz - 20, T.hair, 1)
    c.text(24, yz + 8, "b", H1, T.ink3, weight=600)
    c.text(44, yz + 8, "Clocks 60 to 77, word by word", H1, T.ink, weight=600)
    first, n = 60, 18
    cw = 128 * 6.35 / n
    top = yz + 26
    rows = ["clock", "mod 64, octal", "input", "leaves stage 1", "twiddle $e$", "output"]
    rh = [20, 20, 25, 25, 25, 25]
    ys = [top + sum(rh[:i]) for i in range(len(rh))]
    for i, r in enumerate(rows):
        c.text(x0 - 12, ys[i] + rh[i] / 2 + 4.5, r, TXT, T.ink if i > 1 else T.ink2, "end", 600 if i > 1 else 400)
    small = 11
    for u in range(n):
        t = first + u
        r = tr[t]
        x = x0 + u * cw
        xc = x + cw / 2
        c1, c2 = r["mode"][0] == "compute", r["mode"][1] == "compute"
        c.ctext(xc, ys[0] + 10, str(t), SMALL, T.ink, 600)
        d1, d0 = (t // 8) % 8, t % 8
        for ch, dxx, on in ((d1, -5, d1 == 7), (d0, 5, d0 == 7)):
            if on:
                c.rect(xc + dxx - 5, ys[1] + 2.5, 10, 15, T.bf, None, 0, 2.5)
            c.ctext(xc + dxx, ys[1] + 10, str(ch), SMALL, T.on_bf if on else T.ink2, 600 if on else 400)
        tag = r["in"]
        fill = T.tint[tag[2] % 8] if tag[0] == 0 else T.bg
        c.rect(x + 1, ys[2] + 1.5, cw - 2, 22, fill, None if tag[0] == 0 else T.data[tag[2] % 8], 1.1, 4)
        c.ctext(xc, ys[2] + 12.5, name(tag), small, T.ink)
        j = r["out"][0][2]
        c.rect(x + 1, ys[3] + 1.5, cw - 2, 22, T.data[j // 8], T.bf if c1 else None, 2, 4)
        c.ctext(xc, ys[3] + 12.5, name(r["out"][0]), small, T.on_data[j // 8])
        e = r["exp"][0]
        if e:
            rotation_mark(c, T, xc, ys[4] + 12.5, e, 64, h=17, size=small, w=28, label=str(e))
        else:
            c.ctext(xc, ys[4] + 12.5, "0", small, T.ink3)
        if "X" in r:
            c.rect(x + 1, ys[5] + 1.5, cw - 2, 22, T.row, T.bf if c2 else None, 2, 4)
            c.ctext(xc, ys[5] + 12.5, name(r["out"][1]), small, T.ink)
    yk = ys[5] + rh[5] + 20
    c.rect(x0, yk - 10, 26, 16, T.bg, T.bf, 2, 4)
    c.text(x0 + 33, yk + 2, "straight from the butterfly", SMALL, T.ink2)
    c.rect(x0 + 206, yk - 9, 11, 14, T.bf, None, 0, 2.5)
    c.ctext(x0 + 211.5, yk - 2, "7", SMALL, T.on_bf, 600)
    c.text(x0 + 224, yk + 2, "first digit 7: butterfly 1 computes; second digit 7: butterfly 2 computes", SMALL, T.ink2)
    return c
