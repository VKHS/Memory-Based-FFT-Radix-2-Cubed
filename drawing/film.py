"""Moving graphics: words that glide from place to place, one step per clock.

A film is an ordinary SVG image. All motion is written as CSS keyframes, so it plays
without a script. Times are given in clocks; one clock lasts Film.seconds.
"""
import math

from .svgkit import Canvas, num
from .theme import mix

W = 960
R = 11                                   # radius of a word


def ease(t, k=0.86):
    """Position between two registers: slow at the clock edge, never at a full stop."""
    return t - k * math.sin(2 * math.pi * t) / (2 * math.pi)


def smooth(t):
    return t * t * (3 - 2 * t)


def simplify(points, tol=0.12):
    """Drop samples (time, value, …) that linear motion between their neighbours reproduces."""
    keep, i = [0], 0
    while i < len(points) - 1:
        j = i + 1
        while j + 1 < len(points):
            a, b = points[i], points[j + 1]
            span = b[0] - a[0] or 1
            if any(abs(a[q] + (b[q] - a[q]) * (p[0] - a[0]) / span - p[q]) > tol
                   for p in points[i + 1:j + 1] for q in range(1, len(a))):
                break
            j += 1
        keep.append(j)
        i = j
    return [points[i] for i in keep]


class Film:
    def __init__(self, T, height, title, desc, clocks, seconds, start=0.0, unit="clock", early=0, active=None):
        # early: clocks before clock 0; active: number of clocks before a pause at the end
        self.T, self.clocks, self.seconds, self.start = T, clocks, seconds, start
        self.unit, self.early, self.active = unit, early, active or clocks
        self.c = Canvas(W, height, title, desc)
        self.c.rect(0.5, 0.5, W - 1, height - 1, T.bg, "#e4e9f2", 1, 16)
        self.rules, self.names, self.classes, self.symbols = [], {}, {}, {}

    # -- timing
    def shift(self, clock, period=None):
        """Delay in seconds of something whose own time starts at this clock."""
        period = period or self.clocks
        return ((clock - self.start) % period - period) * self.seconds

    def at(self, clock):
        """Attribute for a group whose animations start at this clock."""
        return f'style="--d:{num(self.shift(clock))}s"'

    # -- keyframes
    def _keys(self, frames):
        body = "".join(f"{num(p)}%{{{d}}}" for p, d in frames)
        if body not in self.names:
            self.names[body] = f"k{len(self.names)}"
            self.rules.append(f"@keyframes {self.names[body]}{{{body}}}")
        return self.names[body]

    def cls(self, *tracks):
        """Class for one or more tracks (frames, period in clocks, timing, own start or None)."""
        parts, delays = [], []
        for frames, period, timing, own in tracks:
            parts.append(f"{self._keys(frames)} {num(period * self.seconds)}s {timing} infinite")
            delays.append(f"var(--d,{num(self.shift(0))}s)" if own is None else f"{num(self.shift(own, period))}s")
        rule = f"animation:{','.join(parts)};animation-delay:{','.join(delays)}"
        if rule not in self.classes:
            self.classes[rule] = f"c{len(self.classes)}"
            self.rules.append(f".{self.classes[rule]}{{{rule}}}")
        return self.classes[rule]

    def track(self, points, css, period=None, own=None, timing="linear", tol=0.12):
        """points = [(clock, value, …), …] inside one period; css turns the values into a declaration."""
        period = period or self.clocks
        pts = simplify(points, tol) if tol else points
        if pts[0][0] > 0:
            pts = [(0, *pts[0][1:])] + pts
        if pts[-1][0] < period:
            pts = pts + [(period, *pts[-1][1:])]
        return ([(100 * p[0] / period, css(*p[1:])) for p in pts], period, timing, own)

    def move(self, points, **kw):
        return self.track(points, lambda x, y: f"transform:translate({num1(x)}px,{num1(y)}px)", **kw)

    def fade(self, points, **kw):
        kw.setdefault("tol", 0.004)
        return self.track(points, lambda o: f"opacity:{num(o)}", **kw)

    def show(self, on, off, period=None, soft=0.12, own=None):
        """Visible from clock on to clock off, with soft edges. The interval may wrap around."""
        period = period or self.clocks
        on, off = on % period, off % period
        if on < off:
            pts = [(max(0, on - soft), 0), (on + soft, 1), (off - soft, 1), (min(period, off + soft), 0)]
            if on - soft < 0:
                pts = [(0, 0.5 if on < soft else 0)] + pts[1:]
            if off + soft > period:
                pts[-1] = (period, 0.5)
        else:
            pts = [(max(0, off - soft), 1), (off + soft, 0), (on - soft, 0), (min(period, on + soft), 1)]
        return self.fade(pts, period=period, own=own)

    # -- parts
    def open(self, cls="", attrs=""):
        self.c.open((f'class="{cls}" ' if cls else "") + attrs)

    def close(self):
        self.c.close()

    def symbol(self, key, draw):
        """Draw a part that occurs many times: once in the definitions, then by reference."""
        if key not in self.symbols:
            body, self.c.body = self.c.body, []
            draw()
            ident = self.symbols[key] = f"s{len(self.symbols)}"
            self.c.extra_defs.append(f'<g id="{ident}">{"".join(self.c.body)}</g>')
            self.c.body = body
        self.c.add(f'<use href="#{self.symbols[key]}"/>')

    def pearl(self, look, kind, digit=0, strength=0):
        """A word: pale before the first stage, full after it, grey when it is finished."""
        fill, line, r = {"pale": (look.pale[digit], look.line[digit], R), "full": (look.full[digit], None, R + 0.4),
                         "deep": (mix(look.pale[digit], look.full[digit], strength), look.line[digit], R),
                         "done": (look.done, look.done_line, R + 0.4), "other": ("#f1f4f9", "#b9c4d6", R - 0.6), "ring": ("#ffffff", self.T.ink, R + 4.5)}[kind]
        self.symbol((kind, digit, strength), lambda: self.c.circle(0, 0, r, fill, line, 2 if kind == "ring" else 1.1))

    def number(self, v):
        self.symbol(("number", v), lambda: self.c.ctext(0, 0, str(v), 11, self.T.ink, 600))

    def counter(self, x, y, labels, size, color, period=None, anchor="middle", weight=600, roll=0.16, every=None):
        """A number that rolls to the next label at every clock edge."""
        period = period or len(labels)
        h, n = size * 1.35, len(labels)
        ident = f"w{len(self.c.extra_defs)}"
        left = {"middle": x - size * 1.6, "end": x - size * 3.2, "start": x - 2}[anchor]
        self.c.extra_defs.append(f'<clipPath id="{ident}"><rect x="{num(left)}" y="{num(y - size * 0.92)}" '
                                 f'width="{num(size * 3.2 + 2)}" height="{num(h * 0.96)}"/></clipPath>')
        step = every or period / n
        pts = [(0, 0.0, 0.0)]
        for i in range(1, n):
            pts += [(i * step - roll / 2, 0.0, -(i - 1) * h), (i * step + roll / 2, 0.0, -i * h)]
        self.c.open(f'clip-path="url(#{ident})"')
        self.open(self.cls(self.move(pts, period=period, tol=0, own=0)))
        for i, lab in enumerate(labels):
            self.c.text(x, y + i * h, lab, size, color, anchor, weight)
        self.close()
        self.close()

    def svg(self):
        style = ("<style>" + "".join(self.rules)
                 + "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>")
        self.c.extra_defs.insert(0, style)
        out = self.c.svg()
        self.c.extra_defs.pop(0)
        data = f'data-clocks="{num(self.clocks)}" data-seconds="{num(self.seconds)}" data-start="{num(self.start)}" data-unit="{self.unit}" ' \
               f'data-early="{self.early}" data-active="{num(self.active)}"'
        return out.replace("<svg ", f"<svg {data} ", 1)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.svg())


def num1(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------------------------------------------------------------- the look of a word

class Soft:
    """Quiet versions of the data colours for the films."""

    def __init__(self, T):
        self.pale = [mix(c, "#ffffff", 0.76) for c in T.data]
        self.line = [mix(c, "#ffffff", 0.30) for c in T.data]
        self.full = [mix(c, "#ffffff", 0.30) for c in T.data]
        self.done, self.done_line = "#e3e8f1", "#a9b4c7"
        self.place, self.place_line = "#ffffff", "#dde4ef"
        self.track = "#d3dbe8"
        self.unit, self.unit_ink = "#e9edf6", "#5d6a83"
        self.busy, self.busy_ink = mix(T.bf, "#ffffff", 0.22), "#ffffff"


class Track:
    """A curve through all places of a machine, measured by its length."""

    def __init__(self):
        self.pts, self.len = [], [0.0]

    def add(self, pts):
        for p in pts:
            if self.pts:
                d = math.dist(p, self.pts[-1])
                if d < 1e-9:
                    continue
                self.len.append(self.len[-1] + d)
            self.pts.append(p)
        return self.len[-1]

    def at(self, s):
        lo, hi = 0, len(self.len) - 1
        s = min(max(s, 0.0), self.len[-1])
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.len[m] <= s else (lo, m)
        a, b = self.pts[lo], self.pts[hi]
        f = (s - self.len[lo]) / ((self.len[hi] - self.len[lo]) or 1)
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def d(self):
        pts = self.pts[::2] + [self.pts[-1]]
        return "M" + "L".join(f"{num1(x)} {num1(y)}" for x, y in pts)
