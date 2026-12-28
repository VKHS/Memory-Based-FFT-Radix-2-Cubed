"""The radix-8 delay-feedback pipeline with the content of all its registers."""
import numpy as np

from models.pipelines import run_r8sdf

from .parts import H1, SMALL, TXT, W, new, times
from .registers import (CELL, H, S1, S2, X_IN, X_IN2, X_MUL, X_OUT1, X_OUT2, X_S1, X_S2, cells_r8, register, stage_r8)


def trace(count=2):
    return run_r8sdf(np.ones(64 * count), 64)[1]


def name(tag, now=0):
    """Text of a word: x[n], A[k0,n0] or X[k]; a prime marks the next transform."""
    tr, s, j = tag
    p = "'" if tr > now else ""
    if s == 0:
        return f"$x{p}[{j}]$"
    if s == 1:
        return f"$A{p}[{j // 8},{j % 8}]$"
    return f"$X{p}[{j // 8 + 8 * (j % 8)}]$"


def snapshot(c, T, y, row, title, sub, letter):
    c.text(24, y, letter, H1, T.ink3, weight=600)
    c.text(44, y, title, H1, T.ink, weight=600)
    c.text(44, y + 20, sub, TXT, T.ink2)
    yr = y + 66
    ym = yr + H / 2
    m1, m2 = row["mode"]
    c.line(X_IN - 6, ym, X_IN, ym, T.ink, 1.8)
    c.line(X_OUT1, ym, X_IN2, ym, T.ink, 1.8)
    c.line(X_OUT2, ym, X_OUT2 + 8, ym, T.ink if "X" in row else T.row, 1.8)
    yb = stage_r8(c, T, X_S1, yr, S1, 8, row["before"][0], m1, X_IN, X_OUT1,
                  ("radix-8 butterfly 1 computes", "radix-8 butterfly 1 is idle"))
    stage_r8(c, T, X_S2, yr, S2, 1, row["before"][1], m2, X_IN2, X_OUT2,
             ("butterfly 2 computes", "butterfly 2 is idle"))
    c.text(X_IN - 9, ym + 4.5, name(row["in"]), TXT, T.ink, "end", 600)
    for box, tg in zip(cells_r8(8, X_S1, S1), reversed(row["before"][0])):
        c.text(box[-1] + CELL, yr - 8, name(tg[0]), SMALL, T.ink, "end")
    times(c, T, X_MUL, ym, "general", 11)
    c.ctext(X_MUL, yr - 26, name(row["out"][0]), SMALL, T.ink)
    c.ctext(X_MUL, yr - 9, f"$\\times W_{{64}}^{{{row['exp'][0]}}}$", SMALL, T.gen_d)
    if "X" in row:
        c.text(X_OUT2 + 11, ym + 4.5, f"$X[{row['X'][1]}]$", TXT, T.ink, weight=600)
    return yr, yb


def legend(c, T, y, items, radix):
    x = 44
    for tag, text in items:
        register(c, T, x, y - 11, tag, radix, h=22)
        x += CELL + 7
        x += c.text(x, y + 4, text, SMALL, T.ink2) + 22


def draw(T):
    tr = trace()
    c = new(T, 486, "The radix-8 single-path delay-feedback pipeline",
            "All 63 registers of the N = 64 pipeline at two clocks. At clock 59 the first butterfly takes the oldest "
            "word of seven 8-word delays and the new sample; at clock 67 all words move one place to the right.")
    yr, yb = snapshot(c, T, 34, tr[59], "Clock 59: stage 1 computes",
                      "$59=(73)_8$. The first octal digit is 7, so butterfly 3 takes the oldest word of every box and the new sample.",
                      "a")
    c.text(X_S1, yb + 50, "Results $k_0=1\\dots7$ go back into the seven places that become free; result $k_0=0$ leaves at once.",
           TXT, T.ink2)
    y2 = 250
    c.line(24, y2 - 24, W - 24, y2 - 24, T.hair, 1)
    snapshot(c, T, y2 + 4, tr[67], "Clock 67: stage 1 fills",
             "$67-64=(03)_8$. The first digit is not 7: every word moves one place, a result leaves, a sample of the next transform enters.",
             "b")
    legend(c, T, 458, [
        ((0, 0, 4), "input word, waits for stage-1 butterfly $n_0$"),
        ((0, 1, 32), "stage-1 result, waits for stage-2 butterfly $k_0$"),
        ((0, 2, 0), "finished"),
        ((1, 0, 4), "next transform"),
        (None, "empty"),
    ], 8)
    return c
