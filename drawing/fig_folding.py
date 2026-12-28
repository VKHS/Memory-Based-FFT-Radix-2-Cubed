"""The same 16 butterflies on 16, 2 and 1 hardware units."""
import numpy as np

from models.memory_based import run_memory_fft
from models.pipelines import run_r8mdc, run_r8sdf

from .parts import H1, MICRO, SMALL, TXT, W, new


def clocks():
    """Clock at which butterfly b of each stage runs, read from the simulated machines."""
    x = np.ones(64)
    sdf = [[], []]
    for row in run_r8sdf(x)[1]:
        for s in (0, 1):
            if row["mode"][s] == "compute" and row["out"][s] is not None and len(sdf[s]) < 8:
                sdf[s].append(row["clock"])
    mdc = [[], []]
    for row in run_r8mdc(x)[1]:
        for s in (0, 1):
            if row["bf"][s] is not None:
                mdc[s].append(row["clock"])
    mem = [[], []]
    for row in run_memory_fft(x, 8, "radix8")[1]:
        mem[row["read"]["pass"]].append(row["clock"])
    return sdf, mdc, mem


def draw(T):
    sdf, mdc, mem = clocks()
    c = new(T, 420, "Folding the flow graph",
            "A 2 by 8 table of the sixteen radix-8 butterflies, four times: with sixteen units, with one unit per "
            "stage at one word per clock, with one unit per stage at eight words per clock, and with one unit for all.")
    cell, y0 = 23, 132
    xs = [48, 282, 516, 750]
    panels = [
        ("a", "Flow graph", "every butterfly is a unit", [[0] * 8, [0] * 8], "all"),
        ("b", "Pipeline, 1 word per clock", "one unit per stage (R8SDF)", sdf, "row"),
        ("c", "Pipeline, 8 words per clock", "one unit per stage (R8MDC)", mdc, "row"),
        ("d", "Memory-based", "one unit for both stages", mem, "one"),
    ]
    for x, (letter, title, sub, table, unit) in zip(xs, panels):
        c.text(x - 28, 34, letter, H1, T.ink3, weight=600)
        c.text(x - 12, 34, title, 14, T.ink, weight=600)
        c.text(x - 12, 54, sub, TXT, T.ink2)
        pad = 5
        w = 8 * cell
        for b in range(8):
            c.ctext(x + (b + 0.5) * cell, y0 - 18, str(b), SMALL, T.ink3)
        for s in (0, 1):
            y = y0 + s * (cell + 26)
            c.ctext(x - 19, y + cell / 2, str(s + 1), TXT, T.ink2, 600)
        if unit == "row":
            for s in (0, 1):
                y = y0 + s * (cell + 26)
                c.rect(x - pad, y - pad, w + 2 * pad, cell + 2 * pad, T.bf, None, 0, 8)
        elif unit == "one":
            c.rect(x - pad, y0 - pad, w + 2 * pad, 2 * cell + 26 + 2 * pad, T.bf, None, 0, 8)
            # the path through the table
            y1, y2 = y0 + cell + 5, y0 + cell + 21
            c.wire([(x + 7.5 * cell, y0 + cell + 1), (x + 7.5 * cell, y0 + cell + 13), (x + 0.5 * cell, y0 + cell + 13),
                    (x + 0.5 * cell, y0 + cell + 25)], T.on_bf, 1.5, r=5, head=T.on_bf, size=6)
        for s in (0, 1):
            y = y0 + s * (cell + 26)
            for b in range(8):
                cx = x + b * cell
                if unit == "all":
                    c.rect(cx - 0.2, y - 1.5, cell - 1.6, cell + 3, T.bf, None, 0, 5)
                    c.rect(cx + 2.3, y + 1, cell - 6.6, cell - 2, T.data[b], None, 0, 3)
                    c.ctext(cx + cell / 2 - 1, y + cell / 2, str(table[s][b]), SMALL, T.on_data[b], 600)
                else:
                    c.rect(cx + 1, y + 1, cell - 2, cell - 2, T.data[b], None, 0, 3)
                    c.ctext(cx + cell / 2, y + cell / 2, str(table[s][b]), MICRO + (0.8 if table[s][b] < 100 else 0),
                            T.on_data[b], 600)
    c.text(24, y0 - 52, "Rows: stage 1 and stage 2. Columns: butterfly $b$. The number in a cell is the clock at which this butterfly runs.",
           TXT, T.ink2)
    # facts
    y = y0 + 2 * cell + 26 + 42
    names = ["Butterfly units", "Each unit computes in", "One transform every", "Between the stages a word waits"]
    facts = [
        ["16", "every clock", "1 clock", "on a line"],
        ["2", "1 of 8 clocks", "64 clocks", "in a delay"],
        ["2", "every clock", "8 clocks", "in a delay"],
        ["1", "every clock", "16 clocks", "at an address"],
    ]
    for r, nm in enumerate(names):
        yr = y + 42 * r
        c.line(24, yr - 14, W - 24, yr - 14, T.hair, 1)
        c.text(24, yr + 2, nm, SMALL, T.ink3)
        for x, col in zip(xs, facts):
            c.text(x - 5, yr + 20, col[r], 14, T.ink, weight=600)
    return c
