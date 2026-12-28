"""The radix-2^3 delay-feedback pipeline, drawn on the same scale as the radix-8 one."""
import numpy as np

from models.flowgraph import bitrev, classify
from models.pipelines import run_r23sdf

from .fig_r8sdf import legend
from .parts import H1, SMALL, TXT, W, new, times
from .registers import CELL, H, S1, S2, X_IN, X_IN2, X_MUL, X_OUT1, X_OUT2, X_S1, X_S2, cells_r2, stage_r2

NAMES = ["I", "II", "III"]


def trace(count=2):
    return run_r23sdf(np.ones(64 * count), 64)[1]


def rotator(c, T, x, y, kind, e, yr):
    times(c, T, x, y, kind, 8)
    on = classify(e, 64) != "one"
    lab = {0: "1", 8: "$W_8$", 16: "$-j$", 24: "$W_8^3$"}[e]
    c.ctext(x, yr - 9, lab, SMALL, T.ink if on else T.ink3, 600 if on else 400)


def snapshot(c, T, y, row, title, sub, letter, now=1):
    c.text(24, y, letter, H1, T.ink3, weight=600)
    c.text(44, y, title, H1, T.ink, weight=600)
    c.text(44, y + 20, sub, TXT, T.ink2)
    yr = y + 66
    ym = yr + H / 2
    boxes = cells_r2([32, 16, 8], X_S1, S1) + cells_r2([4, 2, 1], X_S2, S2)
    x_ins, x_outs = [], []
    for g, (x_in, x_out) in enumerate(((X_IN, X_OUT1), (X_IN2, X_OUT2))):
        b = boxes[3 * g:3 * g + 3]
        gap = b[1][0] - (b[0][-1] + CELL)
        ends = [q[-1] + CELL for q in b]
        off = 6 if g == 0 else 4.5
        x_ins += [x_in, b[1][0] - off, b[2][0] - off]
        x_outs += [ends[0] + off, ends[1] + off, x_out]
        for i in (0, 1):
            xm = ends[i] + gap / 2
            c.line(ends[i] + off, ym, b[i + 1][0] - off, ym, T.ink, 1.8)
            rotator(c, T, xm, ym, ("mj", "w8")[i], row["exp"][3 * g + i], yr)
    c.line(X_IN - 6, ym, X_IN, ym, T.ink, 1.8)
    c.line(X_OUT1, ym, X_IN2, ym, T.ink, 1.8)
    c.line(X_OUT2, ym, X_OUT2 + 8, ym, T.ink, 1.8)
    for s in range(6):
        yb = stage_r2(c, T, boxes[s], yr, row["before"][s], row["mode"][s], x_ins[s], x_outs[s], NAMES[s % 3], now)
        L = len(boxes[s])
        c.ctext((boxes[s][0] + boxes[s][-1] + CELL) / 2, yb + 44, str(L) if L < 8 else f"{L} words", SMALL, T.ink2)
    times(c, T, X_MUL, ym, "general", 11)
    c.ctext(X_MUL, yr - 9, f"$\\times W_{{64}}^{{{row['exp'][2]}}}$", SMALL, T.gen_d)
    c.text(X_IN - 9, ym + 4.5, f"$x[{row['in'][2]}]$", TXT, T.ink, "end", 600)
    c.text(X_OUT2 + 11, ym + 4.5, f"$X[{row['X'][1]}]$", TXT, T.ink, weight=600)
    return yr, yb


def draw(T):
    tr = trace(3)
    c = new(T, 494, "The radix-2^3 single-path delay-feedback pipeline",
            "Six radix-2 levels with delays of 32, 16, 8, 4, 2 and 1 words, a -j or W8 rotation inside each group of "
            "three and one full multiplier between the groups, at two clocks of a running stream.")
    snapshot(c, T, 34, tr[64 + 59], "Clock 59 of a running stream",
             "$59=(111\\,011)_2$. One bit controls one level: 1 = the butterfly computes, 0 = the delay fills.", "a")
    y2 = 256
    c.line(24, y2 - 24, W - 24, y2 - 24, T.hair, 1)
    snapshot(c, T, y2 + 4, tr[64 + 35], "Clock 35 of a running stream",
             "$35=(100\\,011)_2$. Level I already computes; the radix-8 pipeline is idle at this clock.", "b")
    legend(c, T, 472, [
        ((0, 0, 4), "input"), ((0, 1, 4), "after I"), ((0, 2, 4), "after II"),
        ((0, 3, 8), "after group 1"), ((0, 4, 8), "after I"), ((0, 5, 8), "after II"),
        ((0, 6, 0), "finished"),
    ], 2)
    return c
