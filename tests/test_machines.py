"""Every machine against a reference FFT, and every property that the README states."""
import itertools
import os
import re
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.costs import designs
from models.flowgraph import (bitrev, butterfly8, count_rotations, octrev, radix8_twiddles, rotation_map, run_radix2k,
                              run_radix8, twiddle)
from models.memory_based import bank_of, digits, pass_radices, run_memory_fft, slot_address
from models.pipelines import run_r23mdc, run_r23sdf, run_r8mdc, run_r8sdf
from models.values import STATIONS, memory_path, pipeline_path, signal, tone

POWERS_OF_8 = [64, 512, 4096]
POWERS_OF_2 = [1 << n for n in range(3, 13)]


def noise(n, seed=7):
    rng = np.random.default_rng(seed)
    return rng.normal(size=n) + 1j * rng.normal(size=n)


def close(a, b):
    return np.max(np.abs(np.asarray(a) - np.asarray(b))) < 1e-9


# ---------------------------------------------------------------- section 1

@pytest.mark.parametrize("N", [8] + POWERS_OF_8)
def test_radix8_flow_graph(N):
    x, nu = noise(N), round(np.log(N) / np.log(8))
    y, X = run_radix8(x), np.fft.fft(x)
    assert close(y, [X[octrev(p, nu)] for p in range(N)])


def test_split_of_the_exponent():
    for n1, n0, k0, k1 in itertools.product(range(8), repeat=4):
        n, k = 8 * n1 + n0, k0 + 8 * k1
        assert (n * k - (8 * n1 * k0 + n0 * k0 + 8 * n0 * k1)) % 64 == 0


def test_radix8_butterfly_costs():
    ops, a = {}, noise(8)
    assert close(butterfly8(a, ops), np.fft.fft(a))
    assert ops == {"add": 24, "w8": 2, "mj": 3}


def test_twiddle_column():
    assert count_rotations(radix8_twiddles(64), 64) == {"one": 15, "mj": 1, "w8": 4, "general": 44}


def test_constant_of_w8():
    five = lambda v: v + 4 * v
    assert five(1) + 32 * five(1) + 16 == 181          # three adders
    assert abs(181 / 256 - 2 ** -0.5) < 1e-4
    a, b = 0.3, -1.7
    assert abs((a + 1j * b) * twiddle(1, 8) - ((a + b) + 1j * (b - a)) / np.sqrt(2)) < 1e-12


# ---------------------------------------------------------------- section 2

@pytest.mark.parametrize("N", POWERS_OF_8)
def test_r8sdf(N):
    x = noise(3 * N)
    X, trace, info = run_r8sdf(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["words"] == info["latency"] == N - 1
    nu = len(info["lengths"])
    assert all(b * 8 == info["clocks"] for b in info["busy"])
    for row in trace[N:2 * N]:                         # a stage computes when its octal digit is 7
        for s, mode in enumerate(row["mode"]):
            digit = row["clock"] // 8 ** (nu - 1 - s) % 8
            assert (mode == "compute") == (digit == 7)
        words = [w for stage in row["before"] for box in stage for w in box]
        assert len(words) == N - 1 and None not in words


def test_r8sdf_clocks_of_n64():
    _, trace, _ = run_r8sdf(noise(64))
    assert [r["X"][1] for r in trace if "X" in r][:9] == [0, 8, 16, 24, 32, 40, 48, 56, 1]
    assert [r["clock"] for r in trace if "X" in r] == list(range(63, 127))


@pytest.mark.parametrize("N", POWERS_OF_8)
def test_r8mdc(N):
    x = noise(3 * N)
    X, trace, info = run_r8mdc(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["words"] == N - 8 and info["latency"] == N // 8 - 1
    assert all(b is not None for row in trace[N // 8:3 * N // 8] for b in row["bf"])


# ---------------------------------------------------------------- section 3

def test_simple_map_fails_and_digit_sum_works():
    for b in range(8):
        for q in (0, 1):
            a = [slot_address(6, q, b, m) for m in range(8)]
            assert sorted(bank_of(v, 6, 8) for v in a) == list(range(8))
            assert len({v >> 3 for v in a}) == (8 if q == 0 else 1)      # bank = high digit


def test_address_rules_of_figure_9():
    _, trace, _ = run_memory_fft(noise(64), 8, "radix8")
    for t, row in enumerate(trace):
        stage, b = divmod(t, 8)
        for m, a, j in zip(row["read"]["slots"], row["read"]["addr"], row["read"]["bank"]):
            assert j == (m + b) % 8
            assert a >> 3 == ((j - b) % 8 if stage == 0 else b)
            assert row["write"]["exp"][m] == (b * m if stage == 0 else 0)


@pytest.mark.parametrize("N", POWERS_OF_8)
def test_memory_radix8(N):
    x = noise(N)
    X, _, info = run_memory_fft(x, 8, "radix8")        # raises if two words need one bank
    assert close(X, np.fft.fft(x))
    assert info["clocks"] == N // 8 * len(info["radices"])


# ---------------------------------------------------------------- section 4

@pytest.mark.parametrize("N", POWERS_OF_2)
@pytest.mark.parametrize("k", [1, 2, 3])
def test_radix_2k_flow_graph(N, k):
    x, n = noise(N), N.bit_length() - 1
    X = np.fft.fft(x)
    assert close(run_radix2k(x, k), [X[bitrev(p, n)] for p in range(N)])


def test_nested_sum_of_radix_2_3():
    x, X = noise(64), None
    X = np.fft.fft(x)
    for q1, q2, q3, k1 in itertools.product((0, 1), (0, 1), (0, 1), range(8)):
        k0, total = q1 + 2 * q2 + 4 * q3, 0
        for n0 in range(8):
            s3 = 0
            for p3 in (0, 1):
                s2 = 0
                for p2 in (0, 1):
                    s1 = sum((-1) ** (p1 * q1) * x[32 * p1 + 16 * p2 + 8 * p3 + n0] for p1 in (0, 1))
                    s2 += (-1) ** (p2 * q2) * (-1j) ** (p2 * q1) * s1
                s3 += (-1) ** (p3 * q3) * twiddle(p3 * (q1 + 2 * q2), 8) * s2
            total += twiddle(n0 * k0, 64) * s3 * twiddle(n0 * k1, 8)
        assert abs(total - X[k0 + 8 * k1]) < 1e-9


def test_rotation_counts():
    two, three = rotation_map(64, 1), rotation_map(64, 3)
    assert count_rotations(two, 64) == {"one": 191, "mj": 31, "w8": 30, "general": 68}
    assert count_rotations(three, 64) == {"one": 191, "mj": 49, "w8": 36, "general": 44}
    general = lambda maps: [count_rotations([r], 64)["general"] > 0 for r in maps]
    assert general(two) == [True, True, True, False, False]
    assert general(three) == [False, False, True, False, False]
    # the full column is the radix-8 column with its rows in the order 0 4 2 6 1 5 3 7
    r8 = radix8_twiddles(64)[0].reshape(8, 8)
    assert [bitrev(p, 3) for p in range(8)] == [0, 4, 2, 6, 1, 5, 3, 7]
    assert np.array_equal(three[2].reshape(8, 8), r8[[bitrev(p, 3) for p in range(8)]])


@pytest.mark.parametrize("N", [64, 128, 256, 512, 1024, 4096])
def test_r23sdf(N):
    x, n = noise(3 * N), N.bit_length() - 1
    X, trace, info = run_r23sdf(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["lengths"] == [N >> s for s in range(1, n + 1)]
    assert info["words"] == info["latency"] == N - 1
    assert all(2 * b == info["clocks"] for b in info["busy"])
    for row in trace[N:2 * N]:                         # a level computes when its bit is 1
        for s, mode in enumerate(row["mode"]):
            assert (mode == "compute") == bool(row["clock"] >> (n - 1 - s) & 1)


@pytest.mark.parametrize("N", [64, 128, 512, 1024])
@pytest.mark.parametrize("P", [2, 4, 8])
def test_r23mdc(N, P):
    x = noise(N)
    X, info = run_r23mdc(x, P)
    assert close(X, np.fft.fft(x))
    assert info["words"] == N - P and info["clocks"] == N // P


@pytest.mark.parametrize("N", POWERS_OF_2)
@pytest.mark.parametrize("P", [1, 2, 4, 8])
def test_memory_radix_2_3(N, P):
    x, n = noise(N), N.bit_length() - 1
    X, _, info = run_memory_fft(x, P)                  # raises if two words need one bank
    assert close(X, np.fft.fft(x))
    assert info["wait"] == 0
    assert info["clocks"] == N // P * -(-n // 3) + 8 // P - 1
    assert info["words"] == (8 - P if P > 1 else 7) and info["adders"] == {8: 24, 4: 12, 2: 6, 1: 6}[P]
    if N >= 64:
        assert info["multipliers"] == {8: 7, 4: 4, 2: 2, 1: 1}[P]


def test_values_of_every_word():
    """Section 4.6: the values in the films are those of the simulated processor, and nothing changes the energy."""
    for x in (noise(64), signal()):
        F, path = np.fft.fft(x), memory_path(x)
        _, trace, info = run_memory_fft(x, 8)
        for row, seen in zip(path, trace, strict=True):
            assert row["addr"] == seen["read"]["addr"] == seen["write"]["addr"] and row["exp"] == seen["write"]["exp"]
            assert abs((abs(row["memory"]) ** 2).sum() - (abs(x) ** 2).sum()) < 1e-9
        assert close(path[7]["memory"] * 8 ** 0.5, info["images"][1])
        assert close(path[15]["memory"] * 8, info["images"][2]) and close(path[15]["memory"] * 8, [F[bitrev(a, 6)] for a in range(64)])
        added, turned = pipeline_path(x)               # the pipeline makes the same values, level by level
        for t, row in enumerate(path):
            s = 3 * (t // 8)
            line = [turned[s], added[s + 1], turned[s + 1], added[s + 2], turned[s + 2], added[s + 3], turned[s + 3]]
            for station, values in zip(STATIONS, line, strict=True):
                assert close(row["values"][station], values[row["addr"]])


def test_signal_of_section_4_6():
    """Two tones: two rows after stage 1, two words at the end, and what the slow motion of clock 3 shows."""
    x = signal()
    assert np.allclose([abs(x).min(), abs(x).max()], [0.4, 1.6], atol=1e-3)
    path = memory_path(x)
    full = lambda v: [a for a in range(64) if abs(v[a]) > 1e-9]
    assert full(path[7]["memory"]) == list(range(24, 32)) + list(range(48, 56)) and [bitrev(r, 3) for r in (3, 6)] == [6, 3]
    assert full(path[15]["memory"]) == [25, 52] and [bitrev(a, 6) for a in (25, 52)] == [38, 11]
    assert np.allclose(abs(path[15]["memory"][[25, 52]]), [4.8, 8.0])
    for t, row in enumerate(path):                     # which clock fills which place
        new = [a for a in row["addr"] if abs(row["memory"][a]) > 1e-9]
        assert new == ([24 + t, 48 + t] if t < 8 else {11: [25], 14: [52]}.get(t, []))
    assert path[3]["exp"] == [0, 12, 6, 18, 3, 15, 9, 21]
    blue, purple = (memory_path(tone(*q))[3]["values"] for q in ((11, 1.0, 0.0), (38, 0.6, 1.0)))
    words = lambda v: [m for m in range(8) if abs(v[m]) > 1e-9]
    assert [len(words(path[3]["values"][q])) for q in ("recalled", "I", "II", "III")] == [8, 8, 4, 2]
    assert words(purple["I"]) == [0, 1, 2, 3] and words(blue["I"]) == [4, 5, 6, 7]
    assert words(purple["III"]) == [3] and words(blue["III"]) == [6]
    sizes = abs(np.array(pipeline_path(x)[0]))         # the two words with a flag in the pipeline film
    assert np.allclose(sizes[:, 19].round(1), [1.4, 0.8, 1.2, 0, 0, 0, 0]) and np.allclose(sizes[:, 52].round(1), [1.5, 1.4, 2.0, 2.8, 4.0, 5.7, 8.0])
    trace = run_r23sdf(np.ones(192), 64)[1]
    leaves = {row["X"][1]: row["clock"] % 64 for row in trace if "X" in row and row["clock"] >= 128}
    assert leaves[38] == 24 and leaves[11] == 51


def test_bank_rules():
    for a in range(64):
        b = [a >> i & 1 for i in range(6)]
        assert bank_of(a, 6, 8) == (a // 8 + a % 8) % 8
        assert bank_of(a, 6, 4) == 2 * (b[5] ^ b[3] ^ b[2] ^ b[0]) + (b[4] ^ b[1])
        assert bank_of(a, 6, 2) == sum(b) % 2
    assert bank_of(0b1010111, 7, 8) == (0b101 + 0b011 + 4 * 1) % 8       # one bit left: weight 4
    assert bank_of(0b10101110, 8, 8) == (0b101 + 0b011 + 2 * 0b10) % 8   # two bits left: weight 2
    assert digits(0b1010111, 7) == [0b101, 0b011, 0b100]


def test_real_time_rule():
    """A continuous stream of one word per clock needs P >= number of passes."""
    for n in range(6, 13):
        for P in (1, 2, 4, 8):
            passes = len(pass_radices(n))
            assert (passes * (1 << n) // P <= 1 << n) == (P >= passes)


# ---------------------------------------------------------------- sections 3.2 and 3.5: interim results

def waits(n):
    """Clocks between storing and recalling a word, for each pair of neighbouring passes, 8 words per clock."""
    N, out = 1 << n, []
    for q in range(len(pass_radices(n)) - 1):
        stored = {slot_address(n, q, b, m): q * N // 8 + b for b in range(N // 8) for m in range(8)}
        out.append([(q + 1) * N // 8 + b - stored[slot_address(n, q + 1, b, m)] for b in range(N // 8) for m in range(8)])
    return out


@pytest.mark.parametrize("N", POWERS_OF_8)
def test_shortest_wait(N):
    """The shortest wait is N/64 clocks, between the first two passes."""
    w = [min(v) for v in waits(N.bit_length() - 1)]
    assert w[0] == N // 64 == min(w)


def test_shelves_do_the_work_of_the_delays():
    """Stage 1 of R8SDF with seven memories of eight words and one common address gives the same words."""
    x = noise(3 * 64)
    shelves, written, out = np.zeros((7, 8), dtype=complex), 0, []        # shelf 0 is the one next to the input
    for t, new in enumerate(x):
        r = t % 8                                                         # the address of all seven shelves
        old = [shelves[j][r] for j in range(7)]
        if t % 64 >= 56:                                                  # the butterfly computes
            y = butterfly8(old[::-1] + [new])
            leaves, comes = y[0], [y[7 - j] for j in range(7)]
        else:
            leaves, comes = old[6], [new] + old[:6]
        for j in range(7):
            shelves[j][r] = comes[j]
            written += 1
        out.append(leaves)
    assert written == 7 * len(x)
    for transform in range(2):
        block = x[64 * transform:64 * (transform + 1)].reshape(8, 8)
        A = np.fft.fft(block, axis=0)                                     # A[k0, n0]
        assert close(out[64 * transform + 56:64 * transform + 120], A.reshape(-1))


def test_words_written_per_sample():
    """The table in section 3.2."""
    table = readme().split("<!-- writes -->")[1].split("<!-- end of writes -->")[0]
    body = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.strip().splitlines()][2:]
    found = {r[0]: [int(v) for v in r[2:]] for r in body}
    count = {name: [] for name in found}
    for N in POWERS_OF_8:
        x, stages = np.ones(2 * N), len(pass_radices(N.bit_length() - 1))
        registers = sum(len(box) for stage in run_r8sdf(x, N)[1][-1]["before"] for box in stage)
        count["R8SDF with belts"].append(registers)
        lanes = sum(len(lane) for unit in run_r8mdc(x, N)[1][-1]["state"] for side in unit for lane in side)
        count["R8MDC with belts"].append(lanes // 8)
        count["R8SDF with shelves"].append(7 * stages)
        _, trace, _ = run_memory_fft(np.ones(N), 8, "radix8")
        count["memory-based"].append((N + sum(len(r["write"]["addr"]) for r in trace)) // N)
    assert count == found


# ---------------------------------------------------------------- section 5: the table in the README

def readme():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_table_of_all_numbers():
    text = readme()
    table = text.split("<!-- numbers -->")[1].split("<!-- end -->")[0]
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.strip().splitlines()]
    body = [r for r in rows[2:]]
    found = {(r[0], int(r[1])): r for r in body}
    names = {"R8SDF": "R8SDF", "R8MDC": "R8MDC", "R2^3SDF": "R2³SDF", "R2^3MDC": "R2³MDC",
             "memory radix 8": "memory, radix 8", "memory radix 2^3": "memory, radix 2³"}
    checked = 0
    for d in designs(64):
        r = found[names[d["name"]], d["P"]]
        nominal = 64 * 2 // d["P"] if d["kind"] == "memory" else d["clocks"]
        numbers = [int(re.match(r"\d+", c).group()) for c in (r[2], r[4], r[5], r[6], r[7])]
        assert numbers == [d["adders"], d["fixed"], d["full"], d["words"], nominal], (r, d)
        assert float(r[3].replace("%", "").strip()) == round(100 * d["busy"], 1)
        checked += 1
    assert checked == len(body)


def test_choices_of_section_5_4():
    ds = {(d["name"], d["P"]): d for d in designs(4096)}
    r2 = ds["R2^3SDF", 1]
    assert (r2["adders"], r2["full"], r2["words"]) == (24, 3, 4095)
    four = ds["memory radix 2^3", 4]
    assert (four["adders"], four["full"]) == (12, 4)
    mdc = [run_r23mdc(np.ones(4096), P)[1] for P in (2, 4, 8)]
    assert [m["adders"] for m in mdc] == [24, 48, 96]
    assert [m["multipliers"] for m in mdc] == [6, 12, 21]
    assert [m["words"] for m in mdc] == [4094, 4092, 4088]
    assert mdc[2]["adders"] == ds["R8MDC", 8]["adders"] and mdc[2]["multipliers"] == ds["R8MDC", 8]["full"]
    assert [(ds["memory radix 2^3", P]["adders"], ds["memory radix 2^3", P]["full"]) for P in (1, 2)] == [(6, 1), (6, 2)]
    for name in ("memory radix 8", "memory radix 2^3"):
        assert (ds[name, 8]["adders"], ds[name, 8]["full"], ds[name, 8]["clocks"]) == (24, 7, 2048)
