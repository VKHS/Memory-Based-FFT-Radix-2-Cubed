"""The Verilog machines in rtl/ against the bit-exact reference, the simulated models and the text of the README."""
import csv
import glob
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tb")]

import waves
from models import fixed_point as fx
from models.costs import designs
from models.flowgraph import bitrev
from models.memory_based import run_memory_fft
from models.pipelines import run_r8mdc, run_r8sdf, run_r23sdf

N = 64
icarus = pytest.mark.skipif(shutil.which("iverilog") is None, reason="needs Icarus Verilog")
verilator = pytest.mark.skipif(shutil.which("verilator") is None, reason="needs Verilator")


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as fh:
        return fh.read()


def sources():
    return [os.path.join(ROOT, f) for f in read("tb", "files.f").split()]


def simulate(tmp_path, top, files, *options, **params):
    """Compile with Icarus Verilog, run in a folder of its own and return what the testbench prints."""
    os.makedirs(tmp_path / "tb", exist_ok=True)
    for name in ("samples.hex", "results.hex"):
        shutil.copy(os.path.join(ROOT, "tb", name), tmp_path / "tb" / name)
    done = subprocess.run(["iverilog", "-g2005", "-Wall", *options, *[f"-P{top}.{k}={v}" for k, v in params.items()], "-s", top, "-o", "sim.vvp", *files],
                          cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0 and not done.stderr, done.stderr
    return subprocess.run(["vvp", "-n", "sim.vvp"], cwd=tmp_path, capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------- the reference

def test_vectors_are_the_ones_of_the_reference():
    x = fx.samples()
    assert read("tb", "samples.hex").split() == [fx.hex_word(z, fx.DW) for block in x for z in block]
    assert read("tb", "results.hex").split() == [fx.hex_word(z, fx.WL) for block in x for z in fx.fft64(block)]


def test_reference_is_an_fft():
    """79 to 82 dB between the signal and the rounding noise; without rounding the results are exact."""
    noise = []
    for x in fx.samples():
        X, y = np.fft.fft([complex(*z) for z in x]), fx.fft64(x)
        error = np.array([complex(*y[8 * (k % 8) + k // 8]) for k in range(N)]) - X
        if abs(error).max() > 1e-6:
            noise.append(10 * np.log10((abs(X) ** 2).sum() / (abs(error) ** 2).sum()))
    assert len(noise) == 6 and 78.5 < min(noise) and max(noise) < 82.5


def test_word_length():
    """The largest inputs need 6 bits of growth and one bit more."""
    largest = max(abs(v) for x in fx.samples() for z in fx.fft64(x) for v in z)
    assert 1 << fx.DW + 5 < largest < 1 << fx.DW + 6 and fx.WL == fx.DW + 7


def test_twiddle_table():
    """twiddle64.v holds cos and sin for the first quarter of the circle, the reference computes them."""
    rows = re.findall(r"4'd(\d+)\s*: begin c0 = 18'sd(\d+);\s+s0 = 18'sd(\d+);", read("rtl", "parts", "twiddle64.v"))
    assert [(int(c), int(s)) for _, c, s in rows] == [fx.table(int(e)) for e, _, _ in rows] and len(rows) == 16
    for e in range(N):                                         # the other quarters
        c, s = fx.table(e % 16)
        assert fx.table(e) == [(c, s), (-s, c), (-c, -s), (s, -c)][e // 16]


# ---------------------------------------------------------------- simulation

@icarus
@pytest.mark.parametrize("PIPE,SHELF,GAPS", [(0, 0, 0), (1, 1, 0), (3, 0, 1), (7, 1, 1)])
def test_all_machines_give_the_same_bits(tmp_path, PIPE, SHELF, GAPS):
    out = simulate(tmp_path, "tb_fft64", sources(), PIPE=PIPE, SHELF=SHELF, GAPS=GAPS)
    lines = dict(re.findall(r"^(radix.{23}) +(512 results.*)$", out, re.M))
    assert len(lines) == 8 and "ALL MACHINES GIVE THE SAME BITS" in out
    if not GAPS:                                               # clock of the first result, clocks per transform
        clocks = {"flow graph": (PIPE, 1), "R8SDF": (63 + PIPE, 64), "R2^3SDF": (63 + PIPE, 64), "R8MDC": (7 + PIPE, 8),
                  "8 words": (80 + 2 * PIPE,) * 2, "1 word ": (199 + PIPE,) * 2}
        for name, text in lines.items():
            first, period = next(v for k, v in clocks.items() if k in name)
            assert text == f"512 results, 0 errors, first result at clock {first}, {period} clocks per transform"


@verilator
@pytest.mark.parametrize("PIPE", [0, 3])
def test_lint(PIPE):
    rtl = [f for f in sources() if f"{os.sep}rtl{os.sep}" in f]
    for path in glob.glob(os.path.join(ROOT, "rtl", "radix*", "fft64_*.v")):
        top = os.path.basename(path)[:-2]
        done = subprocess.run(["verilator", "--lint-only", "-Wall", "-Wno-UNUSEDSIGNAL", f"-GPIPE={PIPE}", "--top-module", top, *rtl],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr


# ---------------------------------------------------------------- register by register

def words(text, count):
    """The words of one line of registers.txt; a word that was never written is None."""
    out = []
    for i in range(count):
        digits = text[len(text) - 12 * (i + 1):len(text) - 12 * i].lower()
        if "x" in digits:
            out.append(None)
            continue
        v = int(digits, 16)
        out.append(tuple(p - (1 << fx.WL) if p >> fx.WL - 1 else p for p in (v >> fx.WL, v & (1 << fx.WL) - 1)))
    return out


def levels(x):
    """The words on the 64 lines of the radix-2^3 graph: (before, behind the rotations) of each level."""
    w, out = list(x), [(None, list(x))]
    for s, L in enumerate((32, 16, 8, 4, 2, 1)):
        for a in range(N):
            if not a & L:
                w[a], w[a + L] = fx.add_sub(w[a], w[a + L])
        before = list(w)
        for a in range(N):
            digit = a >> 3 & 7 if s < 3 else a & 7
            q1, q2, q3 = digit >> 2, digit >> 1 & 1, digit & 1
            if s % 3 == 0:
                w[a] = fx.rot8(w[a], 2 * (q1 & q2))
            elif s % 3 == 1:
                w[a] = fx.rot8(w[a], q3 * (q1 + 2 * q2))
            elif s == 2:
                w[a] = fx.twiddle(w[a], a % 8 * (q1 + 2 * q2 + 4 * q3))
        out.append((before, list(w)))
    return out


@pytest.fixture(scope="module")
def log(tmp_path_factory):
    path = tmp_path_factory.mktemp("registers")
    simulate(path, "tb_registers", [f for f in sources() if "tb_fft64" not in f] + [os.path.join(ROOT, "tb", "tb_registers.v")])
    rows = {}
    with open(path / "registers.txt", encoding="ascii") as fh:
        for line in fh:
            name, *rest = line.split()
            rows.setdefault(name, []).append(rest)
    return rows


T = 3                                                          # transforms in tb_registers.v
X = fx.samples()[:T]
A = [fx.stage_1(x) for x in X]
B = [fx.after_twiddle(a) for a in A]
Y = [fx.stage_2(b) for b in B]
LEVELS = [levels(x) for x in X]


@icarus
@pytest.mark.parametrize("name", ["r8sdf", "r23sdf"])
def test_registers_of_the_pipelines(log, name):
    """Figures 6 and 18, Films 3 and 9: every register holds the word that the model says, at every clock."""
    trace = (run_r8sdf if name == "r8sdf" else run_r23sdf)(np.ones(T * N), N)[1]
    level = [s for s, L in enumerate((32, 16, 8, 4, 2, 1)) for _ in range(L)]
    seen = 0
    for t in range(T * N):
        tags = [tag for stage in trace[t]["before"] for box in stage for tag in box]
        for p, (word, tag) in enumerate(zip(words(log[name][t][1], 63), tags)):
            if tag is None:
                continue
            block, s, a = tag
            if name == "r8sdf":
                want = ((X, A) if p < 56 else (None, B, Y))[s][block][a]
            else:
                want = LEVELS[block][s][1 if s == level[p] else 0][a]
            assert word == want, (t, p, tag)
            seen += 1
    assert seen == 63 * T * N - 63 * 64 // 2                   # full from clock 63 on


@icarus
def test_registers_of_the_commutator(log):
    """Figure 8 and Film 4."""
    trace = run_r8mdc(np.ones(T * N), N)[1]
    for t in range(T * 8):
        before, behind = trace[t]["state"][0]
        tags = [tag for lane in before[1:] for tag in lane] + [tag for lane in behind[:7] for tag in lane]
        assert len(tags) == 56
        for word, tag in zip(words(log["r8mdc"][t][1], 56), tags):
            assert tag is None or word == B[tag[0]][tag[2]]


@icarus
@pytest.mark.parametrize("name,element,P", [("memory8", "radix8", 8), ("memory23", "radix2^3", 8), ("memory1", "radix2^3", 1)])
def test_memory_words(log, name, element, P):
    """Films 7, 11 and 12: every address holds the word that the model says, at every clock."""
    after, final = (B, Y) if element == "radix8" else ([v[3][1] for v in LEVELS], [v[6][1] for v in LEVELS])
    trace = run_memory_fft(np.ones(N), P, element)[1]
    block, k, memory, seen = -1, 0, [None] * N, 0
    for row in log[name]:
        found = words(row[1], N)
        if P == 8:                                             # word a1 of bank (a1 + a0) mod 8
            found = [found[8 * ((a // 8 + a % 8) % 8) + a // 8] for a in range(N)]
        for a in range(N):
            assert memory[a] is None or found[a] == memory[a], (block, k, a)
            seen += memory[a] is not None
        if row[2] == "0":                                      # sample n is stored at the end of this clock
            block, k = block + (int(row[-1]) == 0), 0
            if block == T:
                break
            memory[int(row[-1])] = X[block][int(row[-1])]
        else:
            assert int(row[0]) == k
            if trace[k]["write"]:
                for a in trace[k]["write"]["addr"]:
                    memory[a] = (final if trace[k]["write"]["pass"] else after)[block][a]
            k += 1
    assert block == T and seen > 10000


@icarus
def test_waveforms(tmp_path):
    """Figure 29 and the files for GTKWave come from the simulation. Word 19 is a column, a staircase and a bar."""
    os.makedirs(tmp_path / "build")
    simulate(tmp_path, "tb_fft64", sources(), "-DWAVE")
    vcd = waves.read_vcd(tmp_path / "build" / "fft64.vcd")
    table = waves.table(vcd)
    assert read("tb", "word-19.csv").splitlines() == [",".join(map(str, row)) for row in table]
    assert read("tb", "word-19.gtkw").splitlines() == waves.viewer(vcd)
    assert read("tb", "words.txt").splitlines() == waves.names()

    held = lambda machine, *kinds: [(signal, first, last, word) for m, signal, first, last, transform, word, line in table[1:]
                                    if (m, transform, line) == (machine, 0, 19) and word in kinds]
    assert [(first, last) for _, first, last, _ in held("flow graph", *"xACX")] == [(0, 0)] * 5
    steps = [row for row in held("pipeline", "A", "C") if "place" in row[0]]
    assert [(first, last) for _, first, last, _ in steps] == [(t, t) for t in range(60, 80)]
    assert "gate[4]" in steps[-1][0] and held("pipeline", "A")[0][:2] == ("stage_1.y[2]", 59) and held("pipeline", "X")[-1][:2] == ("out", 82)
    bar = [row[1:] for row in held("memory-based", *"xACX") if row[0] == "memory[5].ram.word[2]"]
    assert bar == [(20, 67, "x"), (68, 74, "C"), (75, 99, "X")]
    assert vcd["r8_memory.run"].index("1") == 64                # clock t ends at 45 + 10 t ns


@icarus
def test_word_19(log):
    """The same word in the registers of tb_registers.v."""
    block = 0
    r8 = [words(row[1], 63) for row in log["r8sdf"][:2 * N]]
    for t in range(60, 68):                                    # gate[2], then gate[1] of stage 1, oldest word first
        assert r8[t][8 + 67 - t] == A[block][19]
    for t in range(68, 76):
        assert r8[t][75 - t] == A[block][19]
    for t, gate in zip(range(76, 80), (7, 6, 5, 4)):
        assert r8[t][56 + gate - 1] == B[block][19]
    held = [words(row[1], N)[8 * 5 + 2] for row in log["memory8"][:100]]
    assert [t for t in range(64, 80) if held[t] == B[block][19]] == list(range(68, 75))
    assert held[20:68] == [X[block][19]] * 48 and held[75:100] == [Y[block][19]] * 25


# ---------------------------------------------------------------- the text

def squeeze(text):
    return re.sub(r"\s+", "", text)


def inside(code, file):
    """Every line of the code is in the file, apart from blanks; "..." stands for code that is left out."""
    whole = squeeze(re.sub(r"//.*", "", file))
    for line in code.splitlines():
        for piece in line.split("..."):
            assert squeeze(piece) in whole, piece


def test_code_in_the_figures():
    from drawing import fig_code, fig_code23
    for _, cells in fig_code.PARTS.values():
        for name, _, code in cells:
            inside(re.sub("[«»]", "", "\n".join(code)), read("rtl", *fig_code.FILES[name].split("/")))
    for _, cells in fig_code23.CHANGES.values():
        for cell in filter(None, cells):
            _, old_file, old, new_file, new = cell
            old_text, new_text = (read("rtl", *fig_code.FILES[f].split("/")) for f in (old_file, new_file))
            for line in old + new:
                inside(re.sub("[«»]", "", line), old_text if line in old else new_text)
            for line in old + new:                             # what decides is really gone and really new
                marked = [p for p in re.findall("«(.*?)»", line)]
                assert marked
            assert squeeze(re.sub("[«»]", "", old[0]).split("...")[0]) not in squeeze(new_text)


def test_code_in_the_readme():
    """The text below Figure 27 and the four lines below Film 13 are the code of the files."""
    text = read("README.md").split("<summary>The five parts as text</summary>")[1].split("</details>")[0]
    pieces = re.findall(r"^// (?:flow graph|pipeline|memory-based), (\S+\.v): .*?\n(.*?)(?=^\n|^```)", text, re.M | re.S)
    assert len(pieces) == 15
    for name, code in pieces:
        inside(code, read("rtl", *name.split("/")))
    control = read("README.md").split("<!-- control -->")[1].split("<!-- end of control -->")[0].split("```verilog")[1].split("```")[0]
    assert len(control.strip().splitlines()) == 4              # the four lines of section 4.6
    inside(re.sub(r"//.*", "", control), read("rtl", "radix2_3", "fft64_r23_memory.v"))


def test_every_file_compares_the_three_scenarios():
    """The five boxes are in every machine, each once, with one arrow, and say the same in all files of one radix."""
    machines = {"radix8": ["fft64_r8_flow_graph", "fft64_r8_pipeline+r8_stage", "fft64_r8_memory"],
                "radix2_3": ["fft64_r23_flow_graph", "fft64_r23_pipeline+r23_stage", "fft64_r23_memory"]}
    for folder, names in machines.items():
        boxes = []
        for scenario, name in zip(("flow graph", "pipeline", "memory-based"), names):
            text = "\n".join(read("rtl", folder, f"{f}.v") for f in name.split("+"))
            found = {}
            for n, title, body in re.findall(r"// \[(\d)\] ([A-Z][^\n]*)\n(.*?)// ---", text, re.S):
                lines = [re.sub(r"\s+", " ", line.strip(" /")) for line in body.strip().splitlines()]
                assert [line for line in lines if line.startswith("=>")] == [line for line in lines if line.startswith(f"=> {scenario}")]
                assert sum(line.startswith("=>") for line in lines) == 1 and n not in found
                found[n] = (title, [line.replace("=> ", "") for line in lines])
            assert sorted(found) == list("12345")
            boxes.append(found)
        assert boxes[0] == boxes[1] == boxes[2]


def test_synthesis_table():
    """The table in section 6.4 shows tb/synthesis.csv; the multipliers are those of the models."""
    with open(os.path.join(ROOT, "tb", "synthesis.csv"), encoding="ascii") as fh:
        data = {row["module"]: row for row in csv.DictReader(fh)}
    table = read("README.md").split("<!-- synthesis -->")[1].split("<!-- end of synthesis -->")[0]
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in table.strip().splitlines()][2:]
    order = ["fft64_r8_flow_graph", "fft64_r23_flow_graph", "fft64_r8_pipeline", "fft64_r23_pipeline", "fft64_r8_pipeline_mdc",
             "fft64_r8_memory", "fft64_r23_memory", "fft64_r23_memory_1"]
    assert len(rows) == len(data) == len(order)
    for row, module in zip(rows, order):
        d = data[module]
        assert [int(v) for v in row[1:6]] == [int(d["DSP48E1"]), int(d["LUT_logic"]) + int(d["LUT_memory"]), int(d["LUT_memory"]),
                                              int(d["flip_flops"]), int(d["CARRY4"])], module
    full = {(d["name"], d["P"]): d["full"] for d in designs(64)}
    for module, multipliers in (("fft64_r8_flow_graph", 48), ("fft64_r8_pipeline", full["R8SDF", 1]), ("fft64_r8_pipeline_mdc", full["R8MDC", 8]),
                                ("fft64_r8_memory", full["memory radix 8", 8]), ("fft64_r23_pipeline", full["R2^3SDF", 1]),
                                ("fft64_r23_memory", full["memory radix 2^3", 8]), ("fft64_r23_memory_1", full["memory radix 2^3", 1])):
        assert int(data[module]["DSP48E1"]) == 4 * multipliers
    a, b = (dict(data[m], module="") for m in order[:2])
    assert a == b                                              # the two flow graphs are the same hardware
