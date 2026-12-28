"""The five crucial parts of the Verilog code in the three radix-8 machines: where they are in the hardware and how they read."""
import re

from models.flowgraph import classify, radix8_twiddles

from .film import Soft
from .parts import H1, SMALL, TXT, W, new, times
from .theme import mix

COLS, CW = (28, 338, 648), 284
SIZE, LEAD = 10.4, 14.2
FILES = {"flow": "radix8/fft64_r8_flow_graph.v", "pipe": "radix8/fft64_r8_pipeline.v", "stage": "radix8/r8_stage.v",
         "memory": "radix8/fft64_r8_memory.v", "delay": "parts/delay.v", "bank": "parts/bank.v"}

# part: (title, three cells), a cell: (file, in words, code). «...» marks what decides. "..." stands for code that is left out.
PARTS = {
    1: ("Where an interim result waits", (
        ("flow", "on a wire", ["wire [CW-1:0] «C [0:63]»;"]),
        ("delay", "in a belt: every word moves", ["place[0] <= in;", "for (i = 1; i < D; i = i + 1)", "    «place[i] <= place[i-1]»;"]),
        ("bank", "at an address: the word rests", ["assign q = word[ra];", "always @(posedge clk)", "    if (we) «word[wa] <= d»;"]))),
    2: ("How the eight words of a butterfly meet", (
        ("flow", "by the wiring: 8 lines apart", ["butterfly8 #(.WL(WL)) stage_1 (", "    .x0(«x[b]»),    .x1(«x[8+b]»),", "    .x2(«x[16+b]»), .x3(«x[24+b]»), ..."]),
        ("stage", "by waiting: seven old words and a new one", ["butterfly8 #(.WL(WL)) bf (", "    .x0(«old[1]»), .x1(«old[2]»), ...", "    .x6(«old[7]»), .x7(«in»),"]),
        ("memory", "by addresses: one word from each bank", ["wire [2:0] leg = «j[2:0] - b»;", "wire [2:0] row = !run ? n[5:3] :", "                 «stage ? b : leg»;"]))),
    3: ("How many butterflies there are", (
        ("flow", "16, all in the same clock", ["«for (b = 0; b < 8; b = b + 1)» ...", "    butterfly8 #(.WL(WL)) «stage_1» ( ...", "    butterfly8 #(.WL(WL)) «stage_2» ( ..."]),
        ("stage", "2, each works in one of eight clocks", ["wire work = «(digit == 3'd7)»;", "assign out = work ? y[0] : old[1];"]),
        ("memory", "1, it works in every clock", ["butterfly8 #(.WL(WL)) «the_only_one» (", "    .x0(x[0]), .x1(x[1]), .x2(x[2]), ..."]))),
    4: ("Where the twiddle factor comes from", (
        ("flow", "48 multipliers, constant exponents", ["localparam integer K0 = «a / 8»;", "localparam integer N0 = «a % 8»;", "localparam integer E  = K0 * N0;"]),
        ("pipe", "1 multiplier, the clock gives the exponent", ["wire [5:0] a  = «t - 6'd56»;", "wire [2:0] k0 = a[5:3];", "wire [2:0] n0 = a[2:0];", "wire [5:0] e  = k0 * n0;"]),
        ("memory", "7 multipliers, the butterfly number gives it", ["wire [2:0] k0 = m[2:0];", "wire [5:0] e  = «stage ? 6'd0 : b * k0»;"]))),
    5: ("What one more register changes", (
        ("flow", "nothing else", ["delay #(.W(CW), .D(«PIPE»)) pipe ( ...", "    .in(B[a]), .out(C[a]));"]),
        ("pipe", "the clock of stage 2 runs behind", ["wire [5:0] t2 = «t - LATE»;", "... .digit(t2[2:0]), .in(C), ..."]),
        ("memory", "stage 2 starts later", ["localparam [3:0] LAST = «4'd7 + PIPE[3:0]»;", "... else if («c != LAST») begin", "    c <= c + 4'd1;"]))),
}
WORDS = re.compile(r"\b(wire|reg|assign|always|posedge|for|if|else|begin|end|localparam|integer|generate)\b|(\.\.\.)")


def badge(c, S, x, y, n, r=9.5):
    c.circle(x, y, r + 1.6, "#ffffff")
    c.circle(x, y, r, S.busy)
    c.ctext(x, y, str(n), 12 if r > 9 else 10, "#ffffff", 600)


def code_line(c, T, x, y, line, tint=None):
    """One line of code; the part between « and » gets a tint."""
    pos, ch = x, 0.6 * SIZE
    for i, piece in enumerate(re.split("[«»]", line)):
        if i % 2:
            c.rect(pos - 2, y - 9.6, len(piece) * ch + 4, 13.2, tint or mix(T.gen, "#ffffff", 0.86), None, 0, 3)
        at = 0
        for m in WORDS.finditer(piece):
            c.code(pos + at * ch, y, piece[at:m.start()], SIZE, T.ink)
            c.code(pos + m.start() * ch, y, m[0], SIZE, "#3f5fa8" if m[1] else T.ink3, bool(m[1]))
            at = m.end()
        c.code(pos + at * ch, y, piece[at:], SIZE, T.ink)
        pos += len(piece) * ch


# ---------------------------------------------------------------- the three machines in small

def flow(c, T, S, x, y):
    pitch, e = 2.55, radix8_twiddles(64)[0]
    for a in range(64):
        c.line(x + 4, y + a * pitch, x + CW - 8, y + a * pitch, S.track, 0.5)
        c.line(x + 178, y + a * pitch, x + 246, y + a * pitch, S.full[a // 8], 1.5)
    for b in range(8):
        for xs, lines in ((x + 26 + 9 * b, [b + 8 * m for m in range(8)]), (x + 246, [8 * b + m for m in range(8)])):
            c.line(xs, y + lines[0] * pitch, xs, y + lines[-1] * pitch, S.busy, 1.6 if xs < x + 200 else 2.6)
            for a in lines:
                c.circle(xs, y + a * pitch, 1.5, S.busy)
    for a in range(64):
        kind = classify(int(e[a]), 64)
        if kind != "one":
            c.rect(x + 128, y + a * pitch - 1, 15, 2, T.gen if kind != "mj" else T.mj, None, 0, 1)
        c.rect(x + 172, y + a * pitch - 1, 5, 2, T.edge)
    for n, xx, yy in ((2, x + 12, y + 14), (3, x + 106, y + 128), (4, x + 135, y - 13), (5, x + 174, y - 13), (1, x + 210, y + 84)):
        badge(c, S, xx, yy, n)


def cells(c, S, x, y, n, w, h, fill):
    for i in range(n):
        c.rect(x + i * w + 0.4, y, w - 0.8, h, fill, None, 0, 1)


def pipe(c, T, S, x, y):
    ym, w, h = y + 62, 3.05, 24
    c.line(x + 2, ym, x + CW - 8, ym, T.edge, 1.2)
    xx = x + 14
    start = xx
    for j in range(7):
        cells(c, S, xx, ym - h / 2, 8, w, h, S.full[7 - j])
        xx += 8 * w + 1.4
    end = xx - 1.4
    times(c, T, end + 14, ym, "general", 7.5)
    c.rect(end + 28, ym - 10, 5, 20, T.card, T.edge, 1.3, 1)
    s2 = end + 44
    cells(c, S, s2, ym - h / 2, 7, 4.2, h, S.full[2])
    e2 = s2 + 7 * 4.2
    for a, b, text in ((start, end, "butterfly 1"), (s2, e2, "2")):
        for j in range(8):
            xj = a + (b - a) * j / 7
            c.line(xj, ym + h / 2 + 2, xj, ym + 34, S.busy, 1.2)
        c.rect(a - 4, ym + 34, b - a + 8, 26, S.busy, None, 0, 6)
        c.ctext((a + b) / 2, ym + 47, text, SMALL, "#ffffff", 600)
    for n, bx, by in ((1, (start + end) / 2, ym - 27), (2, start + 38, ym + 24), (3, start + 28, ym + 47), (4, end + 14, ym - 22), (5, end + 30.5, ym + 25)):
        badge(c, S, bx, by, n)
    c.ctext((start + end) / 2, y + 144, "one word per clock", SMALL, T.ink2)


def memory(c, T, S, x, y):
    q, x0, y0 = 13.2, x + 6, y + 14
    for j in range(8):
        for r in range(8):
            c.rect(x0 + r * q + 0.6, y0 + j * q + 0.6, q - 1.2, q - 1.2, S.full[r], None, 0, 2)
    x1 = x0 + 8 * q
    ys = [y0 + (j + 0.5) * q for j in range(8)]
    for xa, xb, by in ((x1 + 10, x1 + 34, 3), (x1 + 122, x1 + 146, -3)):
        c.rect(xa, y0 - 3, xb - xa, 8 * q + 6, T.card, S.track, 1.2, 5)
        for m in range(8):
            a, b = ys[(m + by) % 8], ys[m]
            c.path(f"M{xa} {a:.1f}C{xa + 14} {a:.1f} {xb - 14} {b:.1f} {xb} {b:.1f}", None, T.edge, 0.9)
    for yy in ys:
        for a, b in ((x1, x1 + 10), (x1 + 34, x1 + 46), (x1 + 88, x1 + 122), (x1 + 146, x1 + 156)):
            c.line(a, yy, b, yy, S.track, 1)
    c.rect(x1 + 46, y0 - 3, 42, 8 * q + 6, S.busy, None, 0, 7)
    c.text(x1 + 71, y0 + 4 * q, "butterfly", SMALL, "#ffffff", "middle", 600, rotate=-90)
    for yy in ys[1:]:
        times(c, T, x1 + 99, yy, "general", 4.6)
    for yy in ys:
        c.rect(x1 + 110, yy - 4, 4, 8, T.card, T.edge, 1.1, 1)
    yb = y0 + 8 * q + 18
    c.wire([(x1 + 156, ys[0]), (x1 + 156, yb), (x0 - 0, yb), (x0, y0 + 8 * q + 3)], T.ink2, 1.6, r=6, head=T.ink2, size=7)
    for n, bx, by in ((1, x0 + 4 * q, y0 + 4 * q), (2, x1 + 22, y0 - 13), (3, x1 + 56, y0 + 6.6 * q), (4, x1 + 99, y0 - 13), (5, x1 + 121, y0 - 13)):
        badge(c, S, bx, by, n)
    c.ctext((x0 + x1 + 156) / 2, yb + 13, "eight words per clock", SMALL, T.ink2)


def heads(c, T, files):
    for x, name, f in zip(COLS, ("Flow graph", "Pipeline", "Memory-based"), files):
        c.text(x, 34, name, H1, T.ink, weight=600)
        c.code(x, 52, FILES[f].split("/")[1], SIZE, T.ink2)


def draw(T):
    S = Soft(T)
    top, row = 272, [0]
    for n in PARTS:
        row.append(row[-1] + 58 + LEAD * max(len(code) for _, _, code in PARTS[n][1]))
    c = new(T, round(top + row[-1] + 4), "The crucial parts of the Verilog code",
            "Three small drawings of the radix-8 machines, flow graph, pipeline and memory-based processor, with the numbers 1 to 5 at five places, "
            "and below them the Verilog lines for each number: where an interim result waits, how the eight words meet, how many butterflies "
            "there are, where the twiddle factor comes from and what one more register changes.")
    heads(c, T, ("flow", "pipe", "memory"))
    flow(c, T, S, COLS[0], 88)
    pipe(c, T, S, COLS[1], 88)
    memory(c, T, S, COLS[2], 88)
    for n, y in zip(PARTS, row):
        title, parts = PARTS[n]
        y += top
        c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
        badge(c, S, 38, y + 6, n)
        c.text(56, y + 10.5, title, 14, T.ink, weight=600)
        for x, (_, words, code) in zip(COLS, parts):
            c.text(x, y + 30, words, 12.5, T.ink2)
            for i, line in enumerate(code):
                code_line(c, T, x, y + 47 + i * LEAD, line)
    return c
