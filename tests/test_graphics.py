"""The films and the timetable figure show what the simulated machines do."""
import os
import re
import sys

import numpy as np
import pytest

for package in ("brotli", "fontTools", "uharfbuzz"):          # needed for the lettering of the graphics
    pytest.importorskip(package)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drawing import build, film_fft, film_folded, film_mdc, film_memory, film_sdf, player
from drawing import fig_timetables as tt
from models.flowgraph import bitrev
from models.memory_based import run_memory_fft
from models.pipelines import run_r23sdf, run_r8mdc, run_r8sdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 64
STREAM = np.random.default_rng(3).normal(size=3 * N)
SDF = {8: run_r8sdf(STREAM, N)[1], 2: run_r23sdf(STREAM, N)[1]}


def registers(row):
    """Tags of all 63 registers of a delay-feedback pipeline, from the input to the output."""
    return [tag for stage in row["before"] for box in reversed(stage) for tag in reversed(box)]


@pytest.mark.parametrize("radix", [8, 2])
def test_words_move_one_register_per_clock(radix):
    """Films 2 and 5: at clock t register p holds the word of line t - p."""
    for t in range(N, 2 * N):
        assert [tag[2] for tag in registers(SDF[radix][t])] == [(t - p) % N for p in range(1, N)]


@pytest.mark.parametrize("radix", [8, 2])
def test_words_change_where_the_film_says(radix):
    """Films 2 and 5: every butterfly transforms a word in the clock given by crossings()."""
    stages, y0 = film_sdf.layout_r8() if radix == 8 else film_sdf.layout_r2()
    _, places, gates = film_sdf.path(stages, y0)
    assert len(places) == N + 1 and len(gates) == (16 if radix == 8 else 12)
    for a in range(N):
        when = film_sdf.crossings(stages, a)
        assert when == sorted(when)
        for s, w in enumerate(when):
            t = N + a + int(w)
            assert SDF[radix][t]["mode"][s] == "compute"
            before = [g for g in registers(SDF[radix][t]) if g[0] == 1 and g[2] == a]
            after = [g for g in registers(SDF[radix][t + 1]) if g[0] == 1 and g[2] == a]
            assert all(g[1] <= s for g in before) and all(g[1] > s for g in after)


def test_places_in_the_commutator():
    """Film 3: the waiting words stand in the registers of the simulated commutator."""
    trace = run_r8mdc(STREAM, N)[1]
    pre = {x: r for r, x in enumerate(film_mdc.PRE) if x}
    post = {x: d for d, x in enumerate(film_mdc.POST) if x}
    seen = 0
    for k0 in range(8):
        for n0 in range(8):
            for u, (x, lane) in enumerate(film_mdc.places(k0, n0)):
                clock = 8 + n0 + u                             # second transform of the stream
                before, after = trace[clock]["state"][0]
                if x in pre:
                    tag = before[lane][len(before[lane]) - pre[x]]
                elif x in post:
                    tag = after[lane][post[x] - 1]
                else:
                    continue
                assert tag == (1, 1, 8 * k0 + n0)
                seen += 1
    assert seen == 8 * (N - 8)                                 # every register in every clock


@pytest.mark.parametrize("element", ["radix8", "radix2^3"])
def test_memory_films_start_and_end_at_the_same_address(element):
    """Films 4 and 6: eight words leave eight banks and return to the same addresses in the same clock."""
    _, trace, _ = run_memory_fft(np.ones(N), 8, element)
    assert len(trace) == 16
    for row in trace:
        assert sorted(row["read"]["addr"]) == sorted(row["write"]["addr"]) and sorted(row["read"]["bank"]) == list(range(8))
    plan = film_memory.Plan(element != "radix8")
    way = film_memory.flight(plan, 19, 2)
    assert way[0][1:] == film_memory.cell(19) and [t for t, _, _ in way] == sorted(t for t, _, _ in way)


def test_smallest_processor():
    """Film 7: a word is written back to its address 7 clocks after it was read; 135 clocks in all."""
    _, trace, info = run_memory_fft(np.ones(N), 1)
    assert len(trace) == 135 and info["adders"] == 6 and info["multipliers"] == 1
    for a, clocks in film_folded.visits(trace).items():
        assert [t for t, row in enumerate(trace) if row["write"] and row["write"]["addr"] == [a]] == [t + 7 for t in clocks]
    _, places, gates = film_folded.element()
    assert len(places) == 9 and len(gates) == 6


def test_values_in_the_films():
    """Film 1: two tones, six of eight rows empty after stage 1, two words left at the end."""
    x, A, B, X = film_fft.stages()
    F = np.fft.fft(film_memory.signal())
    assert np.allclose([[X[k0, k1] for k1 in range(8)] for k0 in range(8)], [[F[k0 + 8 * k1] for k1 in range(8)] for k0 in range(8)])
    assert np.allclose(abs(A), abs(B))
    assert [k0 for k0 in range(8) if abs(A[k0]).max() > 1e-9] == [3, 6]
    size = abs(F)
    assert sorted(np.flatnonzero(size > 1e-9)) == [11, 38] and np.allclose([size[11], size[38]], [64, 38.4])
    for element, image in (("radix8", lambda a: a // 8 + 8 * (a % 8)), ("radix2^3", lambda a: bitrev(a, 6))):
        last = run_memory_fft(film_memory.signal(), 8, element)[2]["images"][-1]
        assert np.allclose(last, [F[image(a)] for a in range(N)])


MACHINES = {"R8SDF": (tt.r8sdf, 8), "R8MDC": (tt.r8mdc, 8), "memory 8": (lambda: tt.memory(8, "radix8"), 8), "R23SDF": (tt.r23sdf, 2),
            "memory 2^3, 8 words": (lambda: tt.memory(8, "radix2^3"), 2), "memory 2^3, 4 words": (lambda: tt.memory(4, "radix2^3"), 2)}


@pytest.mark.parametrize("name", MACHINES)
def test_timetables_have_the_same_butterflies(name):
    """Figure 19: all machines of one radix compute the butterflies of one flow graph, each word in the right order."""
    make, radix = MACHINES[name]
    m = make()
    if radix == 8:
        graph = {(1, tuple(b + 8 * i for i in range(8))) for b in range(8)} | {(2, tuple(8 * b + i for i in range(8))) for b in range(8)}
    else:
        graph = {(s + 1, (a, a + (32 >> s))) for s in range(6) for a in range(N) if not a & (32 >> s)}
    assert {(s, tuple(lines)) for _, s, lines, _ in m["combs"]} == graph and len(m["combs"]) == len(graph)
    for a in range(N):
        mine = sorted((s, t) for t, s, lines, _ in m["combs"] if a in lines)
        assert [t for _, t in mine] == sorted(t for _, t in mine)
        if m["come"][a] is not None:
            assert m["come"][a] <= mine[0][1] and mine[-1][1] <= m["go"][a]
    assert max(t for t, *_ in m["combs"]) < m["end"]


@pytest.mark.parametrize("radix,make", [(8, tt.r8sdf), (2, tt.r23sdf)])
def test_timetables_of_the_pipelines(radix, make):
    """Figure 19: the clocks of the combs are the clocks in which the simulated butterflies compute."""
    x = np.random.default_rng(4).normal(size=N)
    trace = (run_r8sdf if radix == 8 else run_r23sdf)(x)[1]
    for s in range(2 if radix == 8 else 6):
        work = [t for t, row in enumerate(trace) if row["mode"][s] == "compute" and row["out"][s] is not None]
        assert sorted(t for t, stage, *_ in make()["combs"] if stage == s + 1) == work


def test_files():
    """Every graphic is in the README, every image of the README exists, and all of them are light."""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    used = re.findall(r'src="figures/([^"]+)\.svg"', text)
    assert sorted(used) == sorted(build.GRAPHICS) and len(set(used)) == len(used)
    assert all(os.path.exists(os.path.join(ROOT, "figures", f"{name}.svg")) for name in used)
    assert not re.search(r"prefers-color-scheme", text)
    with open(os.path.join(ROOT, "clock-by-clock.html"), encoding="utf-8") as fh:
        page = fh.read()
    for name, _, _ in player.FILMS:
        with open(os.path.join(ROOT, "figures", f"{name}.svg"), encoding="utf-8") as fh:
            assert fh.read().strip() in page
