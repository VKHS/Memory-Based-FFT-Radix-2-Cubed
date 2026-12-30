"""Film of the radix-8 FFT itself: 64 numbers as hands of small dials, step by step.

The input is the sum of two tones. Each step computes one butterfly. On the right stand the
eight sums of this butterfly: every sum puts the eight hands end to end after turning them.
"""
import cmath
import math

import numpy as np

from models.flowgraph import twiddle

from .film import Film, Soft, W
from .film_memory import TONES, signal
from .theme import mix

N = 64
Q, X0, Y0, RR = 47, 84, 146, 19.5        # pitch, first centre and radius of the dials
HOLD, TURN, END = 2, 3, 4                # steps of rest at the start, for the twiddles and at the end


def stages():
    """The 64 words before stage 1, after it, after the twiddles and after stage 2, as 8 x 8 tables."""
    x = signal().reshape(8, 8)                                    # x[8 n1 + n0]
    k = np.arange(8)
    F = np.exp(-2j * np.pi * np.outer(k, k) / 8)
    A = F @ x                                                     # row k0, column n0
    B = A * np.array([[twiddle(k0 * n0, N) for n0 in range(8)] for k0 in range(8)])
    return x, A, B, B @ F.T                                       # X[k0 + 8 k1] in row k0, column k1


class Times:
    """When things happen, in steps."""
    first = [HOLD + i for i in range(8)]                          # start of the butterflies of stage 1
    twiddle = HOLD + 8 + 0.5
    second = [HOLD + 8 + TURN + i for i in range(8)]
    done = HOLD + 16 + TURN
    total = done + END


def film(T):
    S = Soft(T)
    t = Times
    f = Film(T, 560, "The radix-8 FFT, step by step",
             "Film. 64 complex numbers as hands of small dials, the sum of two tones. Eight butterflies work down the columns, the twiddle "
             "factors turn the hands, eight butterflies work along the rows. At the end two hands are left: X[11] and X[38].",
             t.total, 1.7, start=t.total - 0.25, unit="step", still=3.7)
    c = f.c
    data = stages()
    peak = [abs(d).max() for d in data]
    c.text(28, 40, "The radix-8 FFT, step by step", 18, T.ink, weight=600)
    c.text(28, 62, "A dial is one complex number. The angle of the hand is its phase, the length its size compared with the largest word.", 13.5, T.ink2)
    lines = [(-0.8, t.first[0], "64 samples of two tones, $k=11$ and $k=38$. Nothing can be seen yet."),
             (t.first[0], t.first[7] + 1, "Stage 1 takes one column after the other. Each column holds the samples $n_0,\\,n_0+8,\\,\\dots,\\,n_0+56$."),
             (t.first[7] + 1, t.second[0], "The twiddle factors turn every hand by $n_0k_0/64$ of a circle. Now each row is a tone of its own."),
             (t.second[0], t.done, "Stage 2 takes one row after the other."),
             (t.done, t.total - 0.8, "Two hands are left: the two tones, with their sizes 64 and 38.4 and their phases.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.06, off - 0.06, soft=0.06, own=0)), 'opacity="0"')
        c.text(28, 92, text, 13.5, T.ink)
        f.close()
    labels(f, T)
    grid(f, T, S, data, peak)
    sums(f, T, S, data)
    return f


def labels(f, T):
    c, t = f.c, Times
    for i in range(8):
        c.ctext(X0 + i * Q, Y0 - 31, str(i), 12, T.ink3, 500)
        c.ctext(X0 - 31, Y0 + i * Q, str(i), 12, T.ink3, 500)
    top, left = (X0 + 7 * Q + 34, Y0 - 31), (X0 - 48, Y0 - 31)
    for (x, y), name, on, off in ((top, "$n_0$", t.done + t.total - 0.8 - t.done, t.second[0]), (top, "$k_1$", t.second[0], t.total - 0.8),
                                  (left, "$n_1$", t.total - 0.8, t.first[7] + 1), (left, "$k_0$", t.first[7] + 1, t.total - 0.8)):
        f.open(f.cls(f.show(on, off, soft=0.15, own=0)))
        c.ctext(x, y, name, 14, T.ink)
        f.close()


def grid(f, T, S, data, peak):
    c, t = f.c, Times
    # the column or row that is being computed
    frame = [(0, 0.0, 0.0), (t.first[0], 0.0, 0.0)]
    for i in range(1, 8):
        frame += [(t.first[i] - 0.12, (i - 1) * Q, 0.0), (t.first[i] + 0.12, i * Q, 0.0)]
    f.open(f.cls(f.show(t.first[0], t.first[7] + 1, own=0), f.move(frame, own=0, tol=0)), 'opacity="0"')
    c.rect(X0 - Q / 2, Y0 - Q / 2, Q, 8 * Q, "#ffffff", T.ink, 1.8, 13)
    f.close()
    frame = [(0, 0.0, 0.0), (t.second[0], 0.0, 0.0)]
    for i in range(1, 8):
        frame += [(t.second[i] - 0.12, 0.0, (i - 1) * Q), (t.second[i] + 0.12, 0.0, i * Q)]
    f.open(f.cls(f.show(t.second[0], t.done, own=0), f.move(frame, own=0, tol=0)), 'opacity="0"')
    c.rect(X0 - Q / 2, Y0 - Q / 2, 8 * Q, Q, "#ffffff", T.ink, 1.8, 13)
    f.close()
    load = t.total - 0.8
    for r in range(8):
        for q in range(8):
            x, y = X0 + q * Q, Y0 + r * Q
            t1, t2 = t.first[q] + 0.72, t.second[r] + 0.72
            c.circle(x, y, RR, S.pale[q])
            f.open(f.cls(f.fade([(t1 - 0.12, 0), (t1 + 0.12, 1), (load, 1), (load + 0.4, 0)], own=0)), 'opacity="0"')
            c.circle(x, y, RR, mix(S.full[r], "#ffffff", 0.42))
            f.close()
            f.open(f.cls(f.fade([(t2 - 0.12, 0), (t2 + 0.12, 1), (load, 1), (load + 0.4, 0)], own=0)), 'opacity="0"')
            c.circle(x, y, RR, S.done)
            f.close()
            v = [complex(d[r, q]) for d in data]
            size = [max(0.06, abs(z) / p) if abs(z) > 1e-9 else 0.0 for z, p in zip(v, peak)]
            ang = [-math.degrees(cmath.phase(z)) if abs(z) > 1e-9 else None for z in v]
            seq = [ang[0]]
            for a in ang[1:]:
                seq.append(seq[-1] if a is None else seq[-1] + (a - seq[-1] + 180) % 360 - 180)
            tw = t.twiddle + 0.4
            keys = [(0, seq[0], size[0]), (t1 - 0.2, seq[0], size[0]), (t1 + 0.2, seq[1], size[1]), (tw, seq[1], size[1]), (tw + 1.5, seq[2], size[2]),
                    (t2 - 0.2, seq[2], size[2]), (t2 + 0.2, seq[3], size[3]), (load, seq[3], size[3]), (load + 0.5, seq[0], size[0])]
            L = RR - 3
            turn = f.track([(k, a) for k, a, _ in keys], lambda a: f"transform:rotate({a:.1f}deg)", tol=0.02, own=0)
            grow = f.track([(k, z) for k, _, z in keys], lambda z: f"stroke-dashoffset:{L * (1 - z):.2f}px", tol=0.002, own=0)
            c.path(f"M{x:g} {y:g}h{L:g}", None, T.ink, 2.8, cap="butt",
                   extra=f' class="{f.cls(turn, grow)}" style="transform-origin:{x:g}px {y:g}px" stroke-dasharray="{L:g} {L:g}"')
            c.circle(x, y, 2.3, T.ink)
    show = f.cls(f.show(t.done + 0.2, load, own=0))
    for k, a, _ in TONES:
        x, y = X0 + (k // 8) * Q, Y0 + (k % 8) * Q
        f.open(show, 'opacity="0"')
        c.circle(x, y, RR + 1, None, S.full[k % 8], 3)
        c.rect(x + RR + 5, y - 11, 48, 22, T.bg, S.full[k % 8], 1.4, 8)
        c.ctext(x + RR + 29, y, f"$X[{k}]$", 13, T.ink)
        f.close()


CX, CY, DX, DY = 560, 222, 97, 184       # centres of the eight sums
UNIT = 7.6                               # length of a hand of size 1


def sums(f, T, S, data):
    """Eight chains per butterfly. The last point of a chain is the result."""
    c, t = f.c, Times
    x, A, B, X = data
    c.rect(500, 112, 432, 392, "#ffffff", "#e4e9f2", 1, 14)
    show1 = f.show(t.total - 0.8, t.second[0] - 0.1, own=0)
    show2 = f.show(t.second[0] - 0.1, t.total - 0.8, own=0)
    for show, k in ((show1, "k_0"), (show2, "k_1")):
        f.open(f.cls(show))
        for i in range(8):
            c.ctext(CX + (i % 4) * DX, CY - 86 + (i // 4) * DY, f"${k}={i}$", 13, T.ink2)
        f.close()
    for step in range(16):
        stage, i = divmod(step, 8)
        on = (t.first if stage == 0 else t.second)[i]
        words = x[:, i] if stage == 0 else B[i, :]
        unit = UNIT if stage == 0 else UNIT / 8
        f.open(f.cls(f.show(on + 0.08, on + 1.0, soft=0.08, own=0)), 'opacity="0"')
        for k in range(8):
            cx, cy = CX + (k % 4) * DX, CY + (k // 4) * DY
            z, pts = 0j, [(cx, cy)]
            for n in range(8):
                z += complex(words[n]) * twiddle(n * k, 8)
                pts.append((cx + z.real * unit, cy - z.imag * unit))
            color = S.full[k] if stage == 0 else mix(T.ink, "#ffffff", 0.45)
            if abs(z) > 1e-6:
                c.line(cx, cy, *pts[-1], color, 7, opacity=0.55, cap="round")
            if max(abs(words)) > 1e-6:
                c.path("M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pts), None, T.ink, 1.5, join="round")
            c.circle(cx, cy, 2.4, T.ink)
        f.close()
    f.open(f.cls(f.fade([(0, 1), (t.first[0], 1), (t.first[0] + 0.08, 0), (t.first[7] + 0.9, 0), (t.first[7] + 1.05, 1), (t.second[0], 1), (t.second[0] + 0.08, 0),
                         (t.second[7] + 0.9, 0), (t.second[7] + 1.05, 1)], own=0)), 'opacity="0"')
    for k in range(8):
        c.circle(CX + (k % 4) * DX, CY + (k // 4) * DY, 2.4, T.ink3)
    f.close()
    names = [(t.total - 0.8, t.first[0], "here the sums of each butterfly appear"),
             (t.first[7] + 1, t.second[0], "no additions in this step, only turns"),
             (t.done, t.total - 0.8, "all 16 butterflies are done")]
    names += [(on, on + 1, f"column $n_0={i}$: its eight hands, turned for each $k_0$ and put end to end") for i, on in enumerate(t.first)]
    names += [(on, on + 1, f"row $k_0={i}$: its eight hands, turned for each $k_1$ and put end to end") for i, on in enumerate(t.second)]
    for on, off, text in names:
        f.open(f.cls(f.show(on + 0.05, off - 0.05, soft=0.05, own=0)), 'opacity="0"')
        c.ctext(716, 528, text, 13, T.ink)
        f.close()


def draw(T):
    return film(T)
