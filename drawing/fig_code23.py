"""What changes in the Verilog code when radix 8 becomes radix 2^3: the lines that go and the lines that come."""
from .fig_code import COLS, CW, FILES, LEAD, badge, cells, code_line, heads
from .film import Soft
from .parts import SMALL, W, comb, new, times
from .theme import mix

FILES.update({"flow23": "radix2_3/fft64_r23_flow_graph.v", "pipe23": "radix2_3/fft64_r23_pipeline.v", "stage23": "radix2_3/r23_stage.v",
              "memory23": "radix2_3/fft64_r23_memory.v"})

# part: (title, three cells), a cell: (in words, radix-8 file, lines that go, radix-2^3 file, lines that come); None: nothing changes
CHANGES = {
    3: ("The butterfly opens", (
        ("three levels in place of one block",
         "flow", ["«butterfly8» #(.WL(WL)) stage_1 ("],
         "flow23", ["«level8» #(.WL(WL), «.D(4)») level_1 (", "«level8» #(.WL(WL), «.D(2)») level_2 (", "«level8» #(.WL(WL), «.D(1)») level_3 ("]),
        ("each level works when its bit is 1",
         "stage", ["wire work = «(digit == 3'd7)»;"],
         "stage23", ["... .work(«digit[2]»), .in(in), ...", "... .work(«digit[1]»), .in(u_turned), ...", "... .work(«digit[0]»), .in(v_turned), ..."]),
        ("three levels in place of one block",
         "memory", ["«butterfly8» #(.WL(WL)) the_only_one ("],
         "memory23", ["«level8» #(.WL(WL), «.D(4)») level_1 (", "«level8» #(.WL(WL), «.D(2)») level_2 (", "«level8» #(.WL(WL), «.D(1)») level_3 ("]))),
    1: ("Where an interim result waits", (
        None,
        ("56 registers as before, in three delays",
         "stage", ["for (j = 1; «j <= 7»; j = j + 1) ...", "    delay #(.W(CW), «.D(D)», ... hold ("],
         "stage23", ["r2_level #(.WL(WL), «.D(4*D)», ... level_1 (", "r2_level #(.WL(WL), «.D(2*D)», ... level_2 (", "r2_level #(.WL(WL), «.D(D)», ... level_3 ("]),
        None)),
    4: ("Where the twiddle factor comes from", (
        ("the bits of the line number change places",
         "flow", ["localparam integer K0 = «a / 8»;"],
         "flow23", ["localparam integer K0 = «4*((a>>3)&1)»", "         «+ 2*((a>>4)&1) + ((a>>5)&1)»;"]),
        ("the bits of the line number change places",
         "pipe", ["wire [2:0] k0 = «a[5:3]»;"], "pipe23", ["wire [2:0] k0 = «{a[3], a[4], a[5]}»;"]),
        ("the bits of the leg number change places",
         "memory", ["wire [2:0] k0 = «m[2:0]»;"], "memory23", ["wire [2:0] k0 = «{m[0], m[1], m[2]}»;"]))),
}
GONE, COME = "#c2415a", "#1f8a5b"


def flow(c, T, S, x, y):
    pitch = 2.55
    for a in range(64):
        c.line(x + 4, y + a * pitch, x + CW - 8, y + a * pitch, S.track, 0.5)
        c.line(x + 186, y + a * pitch, x + 226, y + a * pitch, S.full[int(f"{a // 8:03b}"[::-1], 2)], 1.5)
    step = {32: 1.5, 16: 1.5, 8: 1.7, 4: 3, 2: 3, 1: 0}
    for d, xs in ((32, x + 16), (16, x + 72), (8, x + 104), (4, x + 230), (2, x + 246), (1, x + 258)):
        for a in range(64):
            if not a & d:
                xx = xs + (a % d) * step[d]
                c.line(xx, y + a * pitch, xx, y + (a + d) * pitch, S.busy, 0.8 if d > 4 else 1.4)
    for a in range(64):
        e = a % 8 * int(f"{a // 8:03b}"[::-1], 2)
        if e:
            c.rect(x + 144, y + a * pitch - 1, 15, 2, T.gen if e != 16 else T.mj, None, 0, 1)
        c.rect(x + 176, y + a * pitch - 1, 5, 2, T.edge)
    for n, xx, yy in ((3, x + 68, y - 13), (4, x + 151, y - 13), (1, x + 206, y + 84)):
        badge(c, S, xx, yy, n)


def pipe(c, T, S, x, y):
    ym, w, h = y + 62, 2.62, 24
    c.line(x + 2, ym, x + CW - 8, ym, T.edge, 1.2)
    xx = x + 12
    for i, (n, kind) in enumerate(((32, "mj"), (16, "w8"), (8, "general"), (4, "mj"), (2, "w8"), (1, None))):
        q = w if n > 4 else 3.4
        start = xx
        for a in range(n):
            c.rect(xx + a * q + 0.35, ym - h / 2, q - 0.7, h, S.full[[2, 6, 1, 5, 3, 7, 4, 0][(a + i) % 8] if n > 4 else 2], None, 0, 1)
        xx += n * q
        mid, half = (start + xx) / 2, max((xx - start) / 2, 5)
        for s in (-1, 1):
            c.line(mid + s * (half - 1.5), ym + h / 2 + 2, mid + s * (half - 1.5), ym + 34, S.busy, 1.2)
        c.rect(mid - half, ym + 34, 2 * half, 26, S.busy, None, 0, 6 if half > 8 else 3)
        if n > 4:
            c.ctext(mid, ym + 47, ("I", "II", "III")[i], SMALL, "#ffffff", 600)
            c.ctext(mid, ym - 21, str(n), SMALL, T.ink2)
        if kind:
            r = 7 if kind == "general" else 4.8 if n > 4 else 4
            times(c, T, xx + r + 2, ym, kind, r)
            if kind == "general":
                c.rect(xx + 2 * r + 8, ym - 10, 5, 20, T.card, T.edge, 1.3, 1)
                xx += 14
                gate = xx - 5 + r
            xx += 2 * r + 4
    badge(c, S, x + 12 + 16 * w, ym - 39, 1)
    badge(c, S, x + 12 + 9 * w, ym + 47, 3)
    badge(c, S, gate - 8, ym - 22, 4)
    c.ctext(x + 100, y + 144, "one word per clock", SMALL, T.ink2)


def memory(c, T, S, x, y):
    q, x0, y0 = 13.2, x + 6, y + 14
    for j in range(8):
        for r in range(8):
            c.rect(x0 + r * q + 0.6, y0 + j * q + 0.6, q - 1.2, q - 1.2, S.full[int(f"{r:03b}"[::-1], 2)], None, 0, 2)
    x1 = x0 + 8 * q
    ys = [y0 + (j + 0.5) * q for j in range(8)]
    for xa, xb, by in ((x1 + 10, x1 + 34, 3), (x1 + 130, x1 + 150, -3)):
        c.rect(xa, y0 - 3, xb - xa, 8 * q + 6, T.card, S.track, 1.2, 5)
        for m in range(8):
            a, b = ys[(m + by) % 8], ys[m]
            c.path(f"M{xa} {a:.1f}C{xa + 12} {a:.1f} {xb - 12} {b:.1f} {xb} {b:.1f}", None, T.edge, 0.9)
    for yy in ys:
        for a, b in ((x1, x1 + 10), (x1 + 34, x1 + 130), (x1 + 150, x1 + 158)):
            c.line(a, yy, b, yy, S.track, 1)
    c.rect(x1 + 42, y0 - 3, 56, 8 * q + 6, S.unit, S.busy, 1.6, 7)
    for d, off, step in ((4, 9, 4.4), (2, 31, 5), (1, 47, 0)):
        for m in range(8):
            if not m & d:
                comb(c, x1 + 42 + off + (m % d) * step, [ys[m], ys[m + d]], S.busy, 1.5, 2)
    for yy in ys[1:]:
        times(c, T, x1 + 107, yy, "general", 4.6)
    for yy in ys:
        c.rect(x1 + 118, yy - 4, 4, 8, T.card, T.edge, 1.1, 1)
    yb = y0 + 8 * q + 18
    c.wire([(x1 + 158, ys[0]), (x1 + 158, yb), (x0, yb), (x0, y0 + 8 * q + 3)], T.ink2, 1.6, r=6, head=T.ink2, size=7)
    for n, bx, by in ((1, x0 + 4 * q, y0 + 4 * q), (3, x1 + 70, y0 - 13), (4, x1 + 107, y0 - 13)):
        badge(c, S, bx, by, n)
    c.ctext((x0 + x1 + 158) / 2, yb + 13, "eight words per clock", SMALL, T.ink2)


def draw(T):
    S = Soft(T)
    top, row = 272, [0]
    for n in CHANGES:
        row.append(row[-1] + 62 + LEAD * max(len(cell[2]) + len(cell[4]) for cell in CHANGES[n][1] if cell))
    c = new(T, round(top + row[-1] + 2), "From radix 8 to radix 2^3 in the Verilog code",
            "Three small drawings of the radix-2^3 machines, flow graph, pipeline and memory-based processor, and below them the Verilog lines "
            "that go and the lines that come when the radix-8 butterfly is opened: the butterfly, the delays of the pipeline, and the order of "
            "the twiddle factors. All other lines stay.")
    heads(c, T, ("flow23", "pipe23", "memory23"))
    flow(c, T, S, COLS[0], 88)
    pipe(c, T, S, COLS[1], 88)
    memory(c, T, S, COLS[2], 88)
    for n, y in zip(CHANGES, row):
        title, parts = CHANGES[n]
        y += top
        c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
        badge(c, S, 38, y + 6, n)
        c.text(56, y + 10.5, title, 14, T.ink, weight=600)
        for x, cell in zip(COLS, parts):
            if cell is None:
                c.text(x, y + 30, "nothing changes", 12.5, T.ink2)
                continue
            words, _, old, _, new_lines = cell
            c.text(x, y + 30, words, 12.5, T.ink2)
            yy = y + 47
            for sign, lines, color in (("−", old, GONE), ("+", new_lines, COME)):
                c.rect(x - 3, yy - 10.6, CW + 4, LEAD * len(lines), mix(color, "#ffffff", 0.92), None, 0, 4)
                for line in lines:
                    c.code(x + 1, yy, sign, 10.4, color, True)
                    code_line(c, T, x + 11, yy, line, mix(color, "#ffffff", 0.78))
                    yy += LEAD
                yy += 2
    return c
