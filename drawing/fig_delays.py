"""From the seven delays of R8SDF to one memory: how often an interim result has to be written."""
import numpy as np

from models.pipelines import run_r8sdf

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

N, CLOCK = 64, 67                        # three clocks after the end of stage 1
Q, H, R = 29.5, 35, 10.5


def contents():
    """What the seven delays hold at the start of the clock: delay -> tags from the oldest word to the newest."""
    trace = run_r8sdf(np.ones(3 * N), N)[1]
    return {d + 1: tags for d, tags in enumerate(trace[N + CLOCK]["before"][0])}


def word(c, T, S, x, y, tag, faint=False):
    """tag = (transform, stage, line). Input words of the next transform are pale."""
    _, stage, a = tag
    if stage == 0:
        c.circle(x, y, R, S.pale[a % 8], S.line[a % 8], 1.1)
    else:
        c.circle(x, y, R, S.full[a // 8])
    c.ctext(x, y, str(a % 8), 11, T.ink, 600)


def title(c, T, x, letter, name, count, line, kind):
    c.text(x, 34, letter, H1, T.ink3, weight=600)
    c.text(x + 20, 34, name, H1, T.ink, weight=600)
    w = c.text(x + 20, 78, count, 34, T.ink, weight=600)
    c.text(x + 28 + w, 65, line[0], TXT, T.ink2)
    c.text(x + 28 + w, 81, line[1], TXT, T.ink2)
    c.text(x + 20, 104, kind, TXT, T.ink2)


def draw(T):
    S = Soft(T)
    c = new(T, 532, "From seven delays to one memory",
            "The interim results of stage 1 three clocks after it has finished. As shift registers the seven delays write 56 words in every clock, "
            "as memories with a common address seven, and in one memory for both stages none: the words stay where they are.")
    held = contents()
    xs, top = (62, 380, 698), 156
    y = lambda d: top + (7 - d) * H      # delay 7 at the top, next to the input

    # a: belts
    x0 = xs[0]
    title(c, T, 28, "a", "Seven belts", "56", ("words written", "in every clock"), "R8SDF, each delay a shift register")
    for d in range(7, 0, -1):
        yy = y(d)
        c.line(x0 - 16, yy, x0 + 7 * Q + 16, yy, S.track, 1.6)
        if d > 1:                        # the way to the next delay
            c.wire([(x0 + 7 * Q + 16, yy), (x0 + 7 * Q + 22, yy), (x0 + 7 * Q + 22, yy + H / 2), (x0 - 22, yy + H / 2), (x0 - 22, yy + H), (x0 - 14, yy + H)], S.track, 1.6, r=6,
                   head=T.edge, size=6)
        for i, tag in enumerate(held[d]):
            word(c, T, S, x0 + (7 - i) * Q, yy, tag)
    c.wire([(x0 + 7 * Q + 16, y(1)), (x0 + 7 * Q + 34, y(1))], T.edge, 1.6, head=T.edge, size=6)
    c.text(x0 + 7 * Q + 32, y(1) + 24, "to stage 2", SMALL, T.ink2, "end")
    c.text(28, y(1) + 34, "pale: samples of the next transform", SMALL, T.ink2)

    # b: shelves
    x0 = xs[1]
    title(c, T, 346, "b", "Seven shelves, one address", "7", ("words written", "in every clock"), "R8SDF, each delay a small memory")
    p = CLOCK % 8
    c.rect(x0 + p * Q - 14.5, y(7) - 17, 29, 6 * H + 34, mix(T.gen, "#ffffff", 0.93), T.gen, 2, 10)
    for d in range(7, 0, -1):
        yy = y(d)
        c.rect(x0 - 17, yy - 14, 7 * Q + 34, 28, None, "#dbe2ee", 1.2, 10)
        for tag in held[d]:
            word(c, T, S, x0 + (tag[2] % 8) * Q, yy, tag)
        if d > 1:
            c.wire([(x0 + p * Q, yy + R), (x0 + p * Q, yy + H - R)], T.gen, 2, head=T.gen, size=6)
    for i in range(8):
        if i != p:
            c.ctext(x0 + i * Q, y(7) - 26, str(i), SMALL, T.ink2)
    c.rect(x0 + p * Q - 9, y(7) - 36, 18, 18, T.gen, None, 0, 6)
    c.ctext(x0 + p * Q, y(7) - 27, str(p), SMALL, "#ffffff", 600)
    c.text(x0 - 22, y(7) - 22, "$n_0$", 12.5, T.ink2, "end")
    c.wire([(x0 + p * Q, y(1) + R), (x0 + p * Q, y(1) + 34)], T.gen, 2, head=T.gen, size=6)
    c.text(x0 + p * Q + 10, y(1) + 34, "to stage 2", SMALL, T.ink2)

    # c: one memory
    x0 = xs[2]
    title(c, T, 664, "c", "One memory", "0", ("interim words", "written again"), "the memory-based processor")
    c.rect(x0 - 17, y(7) - 16, 7 * Q + 34, 7 * H + 32, None, "#dbe2ee", 1.2, 12)
    for k0 in range(8):
        yy = top + k0 * H
        for n0 in range(8):
            if k0 == 0:
                c.circle(x0 + n0 * Q, yy, R, S.done, S.done_line, 1.1)
            else:
                c.circle(x0 + n0 * Q, yy, R, S.full[k0])
            c.ctext(x0 + n0 * Q, yy, str(n0), 11, T.ink, 600)
    c.rect(x0 - 13.5, top + H - 13.5, 7 * Q + 27, 27, None, T.gen, 2, 10)
    c.wire([(x0 + 7 * Q + 14, top + H), (x0 + 7 * Q + 34, top + H)], T.gen, 2, head=T.gen, size=7)
    for k0 in range(8):
        c.ctext(x0 - 28, top + k0 * H, str(k0), SMALL, T.ink if k0 == 1 else T.ink2, 600 if k0 == 1 else 400)
    c.ctext(x0 - 28, top - 26, "$k_0$", 12.5, T.ink2)

    yt = top + 7 * H + 52
    c.line(28, yt - 22, W - 28, yt - 22, T.hair, 1)
    text = (("A result moves until it is needed.", "In these delays it is written", "*up to 56 times*."),
            ("The words rest, but they climb down", "one shelf every 8 clocks. A result", "is written *up to 7 times*."),
            ("A result is written *once*. Stage 2", "finds it at its address and takes", "a whole row in one clock."))
    for x, lines in zip((28, 346, 664), text):
        for i, line in enumerate(lines):
            c.text(x, yt + 4 + 18 * i, line, TXT, T.ink)
    return c
