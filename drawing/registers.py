"""Delay-feedback pipelines drawn register by register."""
from models.flowgraph import bitrev

from .parts import MICRO, SMALL, TXT, times
from .theme import mix

CELL, H = 10, 28              # one register
X_IN, X_S1, X_OUT1, X_MUL, X_IN2, X_S2, X_OUT2 = 58, 68, 702, 724, 746, 756, 894
S1, S2 = 624, 128             # width of the first and the second octal stage
GAP2 = 32                     # space between two radix-2 levels


def word_style(T, tag, radix, now=0):
    """Fill and outline of a register: the colour names the radix-8 butterfly the word waits for."""
    if tag is None:
        return T.bg, T.row
    tr, s, j = tag
    group = 3 if radix == 2 else 1
    if s < group:                          # still inside the first octal stage
        col, depth = T.data[j % 8], s / group
        fill = mix(T.tint[j % 8], col, 0.5 * depth)
    elif s < 2 * group:
        k0 = j // 8 if radix == 8 else bitrev(j // 8, 3)
        fill = mix(T.data[k0], T.bf, 0.32 * (s - group) / group)
        col = T.data[k0]
    else:
        return T.row, None                 # finished: only waits to leave
    if tr > now:
        return T.bg, col
    return fill, None


def cells_r8(L, x, width):
    """Left edges of the 7 L registers, box 7 (next to the input) first, newest word first."""
    gap = (width - 7 * L * CELL) / 6
    return [[x + b * (L * CELL + gap) + i * CELL for i in range(L)] for b in range(7)]


def cells_r2(lengths, x, width):
    gap = (width - sum(lengths) * CELL) / (len(lengths) - 1)
    boxes = []
    for L in lengths:
        boxes.append([x + i * CELL for i in range(L)])
        x += L * CELL + gap
    return boxes


def register(c, T, x, y, tag, radix, extra="", now=0, w=CELL, h=H):
    fill, line = word_style(T, tag, radix, now)
    c.rect(x + 0.6, y, w - 1.2, h, fill, line, 1.2, 2, extra=extra)


def link(c, T, pts, active, head=True, r=5):
    col = T.ink if active else T.row
    c.wire(pts, col, 1.6 if active else 1, r=r, head=col if head else None, size=6)


def ports(c, T, ym, yb, x_in, x_first, x_last, x_out, comp):
    """Input and output of a stage: through the butterfly when it computes, along the delay when it fills."""
    for active, pts, head in sorted((
        (comp, [(x_in, ym), (x_in, yb - 1)], True),
        (comp, [(x_out, yb), (x_out, ym + 4)], True),
        (not comp, [(x_in, ym), (x_first, ym)], False),
        (not comp, [(x_last, ym), (x_out, ym)], False),
    ), key=lambda u: u[0]):
        link(c, T, pts, active, head)
    c.circle(x_in, ym, 2.6, T.ink)
    c.circle(x_out, ym, 2.6, T.ink)


def stage_r8(c, T, x, y, width, L, tags, mode, x_in, x_out, labels=("computes", "idle"), now=0):
    """One radix-8 stage: seven boxes of L registers above a wide butterfly block."""
    boxes = cells_r8(L, x, width)
    comp = mode == "compute"
    yb = y + H + 34
    ports(c, T, y + H / 2, yb, x_in, x, x + width, x_out, comp)
    for box, tg in zip(boxes, reversed(tags)):      # tags[0] is the box next to the output
        for xi, tag in zip(box, reversed(tg)):      # tags run from the oldest to the newest
            register(c, T, xi, y, tag, 8, now=now)
    for i, box in enumerate(boxes):
        xl, xr = box[0] + CELL / 2, box[-1] + CELL / 2
        if L > 1:
            link(c, T, [(xr, y + H + 2), (xr, yb - 1)], comp)
            link(c, T, [(xl, yb), (xl, y + H + 3)], comp)
        else:
            col = T.ink if comp else T.row
            c.wire([(xl, yb - 1), (xl, y + H + 3)], col, 1.5 if comp else 1, head=col, tail=col, size=5)
        if i < 6:                                   # chain between two boxes
            c.line(box[-1] + CELL + 0.5, y + H / 2, boxes[i + 1][0] - 0.5, y + H / 2, T.row if comp else T.ink,
                   1 if comp else 1.8)
    c.rect(x_in - 6, yb, x_out - x_in + 12, 30, T.bf if comp else T.bf2, None, 0, 7)
    c.ctext((x_in + x_out) / 2, yb + 15, labels[0] if comp else labels[1], TXT, T.on_bf if comp else T.ink3, 600)
    return yb


def stage_r2(c, T, box, y, tags, mode, x_in, x_out, label, now=0):
    """One radix-2 level: L registers above its butterfly."""
    comp = mode == "compute"
    yb = y + H + 34
    x, width = box[0], len(box) * CELL
    ports(c, T, y + H / 2, yb, x_in, x, x + width, x_out, comp)
    for xi, tag in zip(box, reversed(tags[0])):
        register(c, T, xi, y, tag, 2, now=now)
    xl, xr = box[0] + CELL / 2, box[-1] + CELL / 2
    if len(box) > 1:
        link(c, T, [(xr, y + H + 2), (xr, yb - 1)], comp)
        link(c, T, [(xl, yb), (xl, y + H + 3)], comp)
    else:
        col = T.ink if comp else T.row
        c.wire([(xl, yb - 1), (xl, y + H + 3)], col, 1.5 if comp else 1, head=col, tail=col, size=5)
    c.rect(x_in - 5, yb, x_out - x_in + 10, 30, T.bf if comp else T.bf2, None, 0, 6)
    c.ctext((x_in + x_out) / 2, yb + 15, label, TXT, T.on_bf if comp else T.ink3, 600)
    return yb
