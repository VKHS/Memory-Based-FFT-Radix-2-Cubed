"""The memory-based machine: banks, rotators, processing element, write-back loop."""
from models.flowgraph import bitrev
from models.memory_based import bank_of, run_memory_fft

from .parts import H1, MICRO, SMALL, TXT
from .theme import mix

LANE = 27
CW = 23                                    # width of one memory word


def states(x_len=64, element="radix8", P=8):
    """For every clock: how many stages each address has seen when the clock starts."""
    import numpy as np
    _, trace, _ = run_memory_fft(np.ones(x_len), P, element)
    done = [0] * x_len
    out = []
    for row in trace:
        out.append((list(done), row))
        if row["write"]:
            for a in row["write"]["addr"]:
                done[a] += 1
    out.append((list(done), None))
    return out


def word_color(T, a, stage, element="radix8"):
    """Colour of the word at address a: the butterfly it waits for."""
    if stage == 0:
        return T.tint[a % 8], T.ink
    if stage == 1:
        k0 = a // 8 if element == "radix8" else bitrev(a // 8, 3)
        return T.data[k0], T.on_data[k0]
    return T.row, T.ink


def banks(c, T, x, top, done, addr=(), label=True, cw=CW, lane=LANE, h=19, element="radix8"):
    """Eight banks as eight rows of eight words, with the address in every word."""
    where = {(bank_of(a, 6, 8), a >> 3): a for a in range(64)}
    for j in range(8):
        y = top + j * lane
        for r in range(8):
            a = where[j, r]
            fill, ink = word_color(T, a, done[a], element)
            c.rect(x + r * cw + 0.8, y - h / 2, cw - 1.6, h, fill, None, 0, 3)
            c.ctext(x + (r + 0.5) * cw, y, str(a), MICRO + 0.5, ink, 500)
            if a in addr:
                c.rect(x + r * cw - 0.4, y - h / 2 - 1.2, cw + 0.8, h + 2.4, None, T.ink, 2, 4.5)
        if label:
            c.ctext(x - 12, y, str(j), SMALL, T.ink, 600)


def rotator(c, T, x, w, top, source, colors, label, lane=LANE):
    """source[m] = lane at the left that is connected to lane m at the right."""
    c.rect(x, top - 14, w, 7 * lane + 28, T.panel, T.edge, 1.2, 7)
    for m in range(8):
        y0, y1 = top + source[m] * lane, top + m * lane
        xm = x + w / 2
        c.path(f"M{x + 5:.1f} {y0:.1f}C{xm:.1f} {y0:.1f} {xm:.1f} {y1:.1f} {x + w - 5:.1f} {y1:.1f}", None, colors[m], 2.2, cap="round")
    c.ctext(x + w / 2, top - 27, label, TXT, T.ink)


def exponents(c, T, x, top, e, lane=LANE, general=range(1, 8)):
    """The seven full multipliers with the exponent they apply now."""
    for m in range(8):
        if m in general:
            y = top + m * lane
            active = e is not None
            c.rect(x - 14, y - 8.5, 28, 17, T.gen if active else T.gen_t, None, 0, 8.5)
            c.ctext(x, y, str(e[m]) if active else "1", SMALL, T.on_gen if active else T.gen_d, 600)
