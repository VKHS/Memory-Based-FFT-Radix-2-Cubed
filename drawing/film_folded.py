"""Film of the smallest memory-based radix-2^3 processor: one word per clock.

The open butterfly is folded to a pipeline with loops of 4, 2 and 1 registers. A word leaves
the memory, runs through the small pipeline in 7 clocks and returns to its address.
"""
from models.flowgraph import bitrev, classify
from models.memory_based import run_memory_fft

from .film import Film, Soft, Track, smooth, R, W
from .film_memory import FOLLOW, N, WAIT, dials, signal
from .film_sdf import arch, glide, hop
from .svgkit import num
from .theme import mix

XM, YM, Q = 84, 150, 30                  # first place of the memory, pitch
YB = 268                                 # height of the gates
PORTS = [(398, 452), (512, 564), (622, 652)]
SIZE = [66, 42, 22]
X_IN, X_MUL, X_END = 372, 686, 712
SECONDS = 0.85


def cell(a):
    return XM + (a % 8) * Q, YM + (a // 8) * Q


def element():
    """The way through the small pipeline: 9 places and 6 gates."""
    tr = Track()
    tr.add([(X_IN, YB)])
    places, gates = [0.0], []
    for (x0, x1), h, L in zip(PORTS, SIZE, (4, 2, 1)):
        gates.append(tr.add([(x0, YB)]))
        b = tr.add(hop(x0, x1, YB, h) if L == 1 else arch(x0, x1, YB, h))
        places += [gates[-1] + (b - gates[-1]) * (q + 0.5) / L for q in range(L)]
        gates.append(b)
    places.append(tr.add([(X_END, YB)]))
    return tr, places, gates


def visits(trace):
    """Clock at which each address is read, for both passes."""
    out = {a: [] for a in range(N)}
    for row in trace:
        if row["read"]:
            out[row["read"]["addr"][0]].append(row["clock"])
    return out


def film(T):
    S = Soft(T)
    X, trace, info = run_memory_fft(signal(), 1, "radix2^3")
    clocks = len(trace)                  # 135
    f = Film(T, 560, "The smallest radix-2^3 processor, clock by clock",
             "Film. One memory of 64 words and a small pipeline with loops of four, two and one registers. In every clock one word leaves the "
             "memory and one result returns to it.", clocks + WAIT, SECONDS, start=clocks + WAIT - 0.6, active=clocks, still=27.5)
    c = f.c
    digit = lambda b: bitrev(b, 3)
    read = visits(trace)
    tr, places, gates = element()
    c.text(28, 40, "The smallest radix-2³ processor, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "One word per clock: a memory outside, a small pipeline inside. Six adders and one full multiplier do the whole FFT.", 13.5, T.ink2)
    story(f, T, S, read, clocks)
    f.counter(932, 47, [str(t) for t in range(clocks)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(888, 47, "clock", 13.5, T.ink2, "end")
    c.ctext(XM + 3.5 * Q, YM - 32, "one bank, 64 addresses", 13, T.ink2)
    for a in range(N):
        x, y = cell(a)
        c.circle(x, y, R, S.place, S.place_line, 1)
    ways(f, T, S, clocks)
    machine(f, T, S, tr, places)
    pointers(f, T, trace, clocks)
    track = glide(tr, places, gates, steps=4)
    for a in sorted(range(N), key=lambda q: q == FOLLOW):
        word(f, T, S, a, read[a], track, digit, clocks)
    exponents(f, T, S, trace)
    done = {a: [t + 7.96 for t in read[a]] for a in range(N)}
    dials(f, T, S, info["images"], digit, done, clocks, middle=71)
    ruler(f, T, S, digit, clocks)
    return f


def flight(a, track):
    """From the address through the pipeline, counted from the clock in which the word is read."""
    x0, y0 = cell(a)
    xg, k = PORTS[0][0], 6
    pts = [(0.02, x0, y0)]
    for i in range(1, k + 1):            # a bow from the address to the first gate
        u = smooth(i / k)
        cx, cy = (x0 + xg) / 2, YB if y0 < YB else YB + 10
        pts.append((0.02 + 0.40 * i / k, (1 - u) ** 2 * x0 + 2 * u * (1 - u) * cx + u * u * xg, (1 - u) ** 2 * y0 + 2 * u * (1 - u) * cy + u * u * YB))
    return pts + [(t, x, y) for t, x, y in track if t > 0.63]


def word(f, T, S, a, reads, track, digit, clocks):
    c = f.c
    x0, y0 = cell(a)
    n0, k0 = a % 8, digit(a // 8)
    pos, seen = [(0, x0, y0)], [(0, 1)]
    way = flight(a, track)
    for t in reads:
        pos += [(t + u, x, y) for u, x, y in way] + [(t + 8 - 0.015, x0, y0)]
        seen += [(t + 7.84, 1), (t + 7.94, 0), (t + 7.985, 0), (t + 8.12, 1)]
    pos.append((f.clocks, x0, y0))
    seen = [(min(t, f.clocks), o) for t, o in seen]
    c.open(f'class="{f.cls(f.move(pos, own=0, tol=0.6), f.fade(seen, own=0))}" transform="translate({num(x0)} {num(y0)})"')
    if a == FOLLOW:
        f.pearl(S, "ring")
    f.pearl(S, "pale", n0)
    t1, t2 = reads
    turn, end = t1 + 7.5 - (a // 8 & 1), t2 + 7.5 - (a & 1)      # level III: at the exit, or one clock earlier at the entry
    load = clocks + WAIT - 1.0
    f.open(f.cls(f.fade([(turn - 0.1, 0), (turn + 0.1, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
    f.pearl(S, "full", k0)
    f.close()
    f.open(f.cls(f.fade([(end - 0.1, 1), (end + 0.1, 0), (load - 0.2, 0), (load + 0.2, 1)], own=0)))
    f.number(a)
    f.close()
    f.open(f.cls(f.fade([(end - 0.1, 0), (end + 0.1, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
    f.pearl(S, "done")
    f.number(bitrev(a, 6))
    f.close()
    c.close()


def story(f, T, S, read, clocks):
    c, a = f.c, FOLLOW
    t1, t2 = read[a]
    k0, n0 = bitrev(a // 8, 3), a % 8
    lines = [(0, t1, f"$x[{a}]$ rests at address {a}"),
             (t1, t1 + 8, f"clocks {t1} to {t1 + 7}: it runs through the small pipeline and meets the other words with $n_0={n0}$"),
             (t1 + 8, t2, f"back at address {a} it is $A[{k0},{n0}]$, times $W_{{64}}^{{{k0 * n0}}}$; it rests for {t2 - t1 - 8} clocks"),
             (t2, t2 + 8, f"clocks {t2} to {t2 + 7}: once more through the same registers, now with the words of its row"),
             (t2 + 8, f.clocks - 1.0, f"address {a} holds the result $X[{bitrev(a, 6)}]$"),
             (f.clocks - 1.0, f.clocks, "the next 64 samples are loaded")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.1, off - 0.1, soft=0.1, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def ways(f, T, S, clocks):
    """Read wire into the pipeline and the way back to the memory."""
    c = f.c
    right = XM + 7 * Q + 16
    c.rect(XM - 18, YM - 18, 7 * Q + 36, 7 * Q + 36, None, "#dbe2ee", 1.2, 12)
    c.line(right + 2, YB, X_IN, YB, S.track, 1.4)
    y = YM + 7 * Q + 40
    d = f"M{X_END} {YB}H{X_END + 6}Q{X_END + 18} {YB} {X_END + 18} {YB + 12}V{y - 14}Q{X_END + 18} {y} {X_END + 4} {y}H50Q36 {y} 36 {y - 14}V{YM + 3.5 * Q + 12:g}Q36 {YM + 3.5 * Q:g} 48 {YM + 3.5 * Q:g}H{XM - 18}"
    c.path(d, None, S.track, 3.4, cap="round", join="round")
    length = 12 + 30 + (y - YB) + X_END + 14 - 50 + 20 + (y - YM - 3.5 * Q) + 36
    dash = 110
    run = f.track([(0.86, dash), (0.995, -length)], lambda v: f"stroke-dashoffset:{num(v)}px", period=1.0, own=0, tol=0)
    keep = f.fade([(0, 0), (0.85, 0), (0.87, 1), (0.998, 1), (1.0, 0)], period=1.0, own=0)
    c.open(f'class="{f.cls(f.fade([(0, 0), (6.98, 0), (7, 1), (clocks, 1), (clocks + 0.02, 0)], own=0))}"')
    c.path(d, None, S.busy, 3.4, cap="round", join="round", extra=f' class="{f.cls(run, keep)}" stroke-dasharray="{dash} {num(length + dash)}" opacity="0"')
    c.close()
    c.ctext(470, y + 17, "write-back to the same address, 7 clocks after it was read", 12.5, T.ink2)


def machine(f, T, S, tr, places):
    c = f.c
    c.path(tr.d(), None, S.track, 1.6, join="round")
    for s in places[1:-1]:
        x, y = tr.at(s)
        c.circle(x, y, R, S.place, S.place_line, 1)
    yb = YB + 20
    for q, ((x0, x1), L) in enumerate(zip(PORTS, (4, 2, 1))):
        busy = f.cls(f.show(L + 0.2, 2 * L - 0.12, period=2 * L, own=0))
        legs = "".join(f"M{x:g} {YB + 5}V{yb}" for x in (x0, x1))
        c.path(legs, None, S.track, 1.6)
        c.rect(x0 - 14, yb, x1 - x0 + 28, 24, S.unit, None, 0, 8)
        c.ctext((x0 + x1) / 2, yb + 41, "level " + ("I", "II", "III")[q], 13, S.unit_ink, 500)
        f.open(f.cls(f.fade([(0, 0), (3.9, 0), (4, 1), (134.9, 1), (135, 0)], own=0)))
        f.open(busy, 'opacity="0"')
        c.path(legs, None, S.busy, 2.4, cap="round")
        c.rect(x0 - 14, yb, x1 - x0 + 28, 24, S.busy, None, 0, 8)
        for x, sign in ((x0, "−"), (x1, "+")):
            c.ctext(x, yb + 12, sign, 15, "#ffffff", 600)
        f.close()
        f.close()
        for x in (x0, x1):
            c.circle(x, YB, 2.6, "#9aa7bd")
        if L == 4:
            c.ctext((x0 + x1) / 2, YB - 34, "4", 17, "#ccd5e3", 600)
    for x, rim in ((482, T.mj), (593, T.w8), (X_MUL, T.gen)):
        c.circle(x, YB, 9, T.bg, mix(rim, "#ffffff", 0.35), 1.6)
        k = 3.4
        c.path(f"M{x - k:g} {YB - k:g}l{2 * k:g} {2 * k:g}M{x - k:g} {YB + k:g}l{2 * k:g} {-2 * k:g}", None, mix(rim, "#ffffff", 0.2), 1.6, cap="round")


def exponents(f, T, S, trace):
    """The factors of the word that passes: -j after level I, a power of W8 after level II, the twiddle factor at the end."""
    c = f.c
    pill = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "w8": (mix(T.w8, "#ffffff", 0.15), T.ink, None), "mj": (T.bg, T.ink, T.mj)}

    def badge(x, label, kind, cls):
        fill, ink, line = pill[kind]
        f.open(cls, 'opacity="0"')
        c.rect(x - 15, YB - 42, 30, 19, fill, line, 1.3, 9.5)
        c.ctext(x, YB - 32.5, label, 12, ink, 600)
        f.close()
    live = f.fade([(0, 0), (4, 0), (4.05, 1), (134, 1), (134.05, 0)], own=0)
    f.open(f.cls(live))
    for m in (6, 7):                     # slot m passes the first rotator 4 clocks after it was read
        badge(482, "$-j$", "mj", f.cls(f.show((m + 4) % 8 + 0.1, (m + 4) % 8 + 0.92, period=8, own=0)))
    for m, lab, kind in ((3, "$-j$", "mj"), (5, "$W_8$", "w8"), (7, "$W_8^3$", "w8")):
        badge(593, lab, kind, f.cls(f.show((m + 6) % 8 + 0.1, (m + 6) % 8 + 0.92, period=8, own=0)))
    f.close()
    for row in trace:
        w = row["write"]
        if w and w["pass"] == 0 and w["exp"][0]:
            e = w["exp"][0]
            kind = classify(e, N)
            badge(X_MUL, "$-j$" if kind == "mj" else str(e), kind, f.cls(f.show(row["clock"] + 0.1, row["clock"] + 0.95, own=0)))


def pointers(f, T, trace, clocks):
    """The two addresses of the clock."""
    c = f.c
    y = YM + 7 * Q + 34
    c.text(XM - 14, y, "reads", 13, T.ink2)
    c.text(XM + 96, y, "writes", 13, T.ink2)
    reads = [str(r["read"]["addr"][0]) if r["read"] else "–" for r in trace]
    writes = [str(r["write"]["addr"][0]) if r["write"] else "–" for r in trace]
    f.counter(XM + 62, y, reads + [""], 15, T.ink, period=f.clocks, anchor="end", every=1.0)
    f.counter(XM + 178, y, writes + [""], 15, T.ink, period=f.clocks, anchor="end", every=1.0)


def ruler(f, T, S, digit, clocks):
    """The same sixteen butterflies as before; each one now takes eight clocks."""
    c = f.c
    x0, y, w = 84, 482, 48.5
    c.line(28, y - 22, W - 28, y - 22, T.hair, 1)
    for i in range(16):
        stage, b = divmod(i, 8)
        x = x0 + i * w
        c.rect(x + 1.5, y, w - 3, 26, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 7)
        c.ctext(x + w / 2, y + 13, f"{8 * i}", 13, T.ink, 500)
    c.ctext(x0 + 4 * w, y + 45, "stage 1: every butterfly starts 8 clocks after the last one", 13, T.ink2)
    c.ctext(x0 + 12 * w, y + 45, "stage 2; the last result returns at clock 134", 13, T.ink2)
    f.open(f.cls(f.move([(0, x0, 0), (clocks, x0 + clocks * w / 8, 0)], tol=0, own=0), f.fade([(0, 1), (clocks, 1), (clocks + 0.3, 0), (f.clocks - 0.3, 0)], own=0)))
    c.line(0, y - 7, 0, y + 30, T.gen, 2, cap="round")
    c.circle(0, y - 7, 4, T.gen)
    f.close()


def draw(T):
    return film(T)
