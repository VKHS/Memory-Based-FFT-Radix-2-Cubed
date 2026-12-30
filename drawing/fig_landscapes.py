"""The memory of the radix-2^3 processor after every one of the sixteen clocks: seventeen small landscapes."""
from models.values import memory_path, signal

from .film import Soft
from .film_land import DONE, N, cell, digit
from .iso import Scene
from .parts import TXT, W, heading, new
from .svgkit import text_width
from .theme import mix

U, UNIT = 10.9, 10.2                     # half a place, height of the size 1


def draw(T):
    path = memory_path(signal())
    c = new(T, 852, "The memory after every clock",
            "Seventeen small landscapes of the 64 words in eight banks. At first 64 low hills. During stage 1 two rows grow and the others become "
            "flat. During stage 2 each row is gathered into one word. After clock 15 two towers are left, X[38] and X[11].")
    S, shades = Soft(T), {}
    states, done = [(signal(), {})], {a: 0 for a in range(N)}
    for row in path:
        for a in row["addr"]:
            done[a] += 1
        states.append((row["memory"], dict(done)))
    heading(c, T, 28, 42, "a", "Loaded: 64 samples of two tones")
    board(c, T, S, 176, 112, states[0], (), 1.55, shades)
    lines = ["Every pillar is one word at its place in the memory: eight banks with eight rows.",
             "Its height is the size of the number. A dark rim marks the eight words of the clock.",
             "Pale words are samples. Words in full colour are interim results, one colour for each $k_0$.",
             "Grey words are results.",
             "",
             "*The energy, the sum of all squared heights, is the same in all seventeen pictures.*",
             "The transform does not change it. It gathers it: first in two rows, then in two words."]
    for i, text in enumerate(lines):
        if text:
            c.text(356, 96 + 21 * i, text, TXT, T.ink2 if text[0] != "*" else T.ink)
    for stage, (letter, title, sub) in enumerate((("b", "Stage 1", "In every clock eight words on a diagonal are replaced, one in each bank. The two tones gather in two rows."),
                                                  ("c", "Stage 2", "In every clock one row is replaced. Each tone is gathered into one word."))):
        top = (296, 562)[stage]
        c.line(28, top - 26, W - 28, top - 26, T.hair, 1)
        heading(c, T, 28, top, letter, title, sub)
        for i in (0, 2, 4, 6, 1, 3, 5, 7):       # the front row last
            t, front = 8 * stage + i, i % 2
            x, y = 28 + 90 + i * 100.5, top + (60, 90)[stage] + (68, 82)[stage] * front
            c.ctext(x - 64, y + (84 if front else 4), str(t), 15, T.ink, 600)
            s = board(c, T, S, x, y, states[t + 1], path[t]["addr"], 1.0, shades)
            if t == 7:
                for a, name in ((25, "$k_0=6$"), (49, "$k_0=3$")):       # above the last word of each row
                    a = next(q for q in range(N) if cell(q) == (cell(a)[0], 0.5))
                    X, Y = s.at(*cell(a), s.height(states[t + 1][0][a]))
                    c.text(X - 24, Y - 11, name, 12, T.ink) if name.endswith("6$") else c.text(X + 11, Y + 1, name, 12, T.ink)
            if t == 15:
                for a, name in ((25, "$X[38]$"), (52, "$X[11]$")):
                    X, Y = s.at(*cell(a), s.height(states[-1][0][a]))
                    w = text_width(name, 12) + 10
                    c.rect(X - w / 2, Y - 24, w, 17, T.bg, T.edge, 0.9, 8.5)
                    c.ctext(X, Y - 15.5, name, 12, T.ink)
    return c


def board(c, T, S, x, y, state, new_words, k, shades):
    """One landscape: a floor of 8 by 8 places and a pillar on each."""
    memory, done = state
    s = Scene(c, T, x, y, U * k, UNIT * k, 0.42, shades)
    s.slab(-0.15, -0.15, 8.15, 8.15, h=4 * k, top="#f3f6fb", left="#d6deea", right="#c6d0df", line="#dbe2ee")
    for a in sorted(range(N), key=lambda q: (sum(cell(q)), cell(q)[1])):
        n = done.get(a, 0)
        color = S.pale[a % 8] if n == 0 else S.full[digit(a // 8)] if n == 1 else DONE
        X, Y = s.at(*cell(a))
        h, rx, ry = 1.6 * k + s.unit * abs(memory[a]), s.rx, s.ry
        c.path(f"M{X - rx:.1f} {Y - h:.1f}V{Y:.1f}A{rx:.1f} {ry:.1f} 0 0 0 {X + rx:.1f} {Y:.1f}V{Y - h:.1f}Z", f"url(#{s.shade(color)})")
        hot = a in new_words
        c.add(f'<ellipse cx="{X:.1f}" cy="{Y - h:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{mix(color, "#ffffff", 0.42)}" '
              f'stroke="{T.ink if hot else mix(color, T.bf, 0.22)}" stroke-width="{1.1 if hot else 0.6}"/>')
    return s
