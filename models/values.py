"""The value of every word on its way through the radix-2^3 machines, for the films that show the data themselves.

Every radix-2 level is scaled by 1/sqrt(2). No part of the machine then changes the energy, that is, the sum of
all squared sizes, and a size of 1 means the same everywhere.
"""
import numpy as np

from .flowgraph import bit, bitrev, rotation_map, twiddle
from .pipelines import rotation_r23

TONES = ((11, 1.0, 0.0), (38, 0.6, 1.0))              # two tones: k, amplitude, phase
STATIONS = ("recalled", "I", "-j", "II", "W8", "III", "twiddle")
HALF = np.sqrt(0.5)


def tone(k, a, p, N=64):
    return a * np.exp(2j * np.pi * k * np.arange(N) / N + 1j * p)


def signal(N=64):
    return sum(tone(*t, N) for t in TONES)


def level(v, d):
    """One level of radix-2 butterflies whose legs are d words apart."""
    v = np.array(v, dtype=complex)
    out = v.copy()
    for m in range(len(v)):
        if not m & d:
            out[m], out[m + d] = (v[m] + v[m + d]) * HALF, (v[m] - v[m + d]) * HALF
    return out


def open_butterfly(v):
    """The eight words of one clock behind every part of the open butterfly, in the order of the slots."""
    turn = rotation_map(8, 3)
    a = np.array(v, dtype=complex)
    out = [a]
    for d, e in ((4, turn[0]), (2, turn[1]), (1, None)):
        out.append(level(out[-1], d))
        if e is not None:
            out.append(out[-1] * twiddle(e, 8))
    return out


def memory_path(x):
    """The memory-based processor with eight words per clock, N = 64.

    One dictionary per clock: stage, group, the addresses in the order of the slots, the exponents of the twiddle
    factors, and for every station the eight values. The memory is updated in place.
    """
    mem = np.array(x, dtype=complex)
    assert len(mem) == 64
    out = []
    for t in range(16):
        stage, b = divmod(t, 8)
        addr = [8 * m + b if stage == 0 else 8 * b + m for m in range(8)]
        exp = [bitrev(m, 3) * b if stage == 0 else 0 for m in range(8)]
        values = open_butterfly(mem[addr])
        values.append(values[-1] * twiddle(np.array(exp), 64))
        mem[addr] = values[-1]
        out.append({"stage": stage, "group": b, "addr": addr, "exp": exp, "values": dict(zip(STATIONS, values)), "memory": mem.copy()})
    return out


def pipeline_path(x):
    """The R2^3SDF pipeline, N = 64: for level s = 1..6 the values of all words behind the butterfly and behind the
    rotation that follows it. Entry 0 is the input."""
    a = np.array(x, dtype=complex)
    N, n = len(a), len(a).bit_length() - 1
    added, turned = [a], [a]
    for s in range(1, n + 1):
        d, v = N >> s, turned[-1]
        w = v.copy()
        for p in range(N):
            if not bit(p, n - s):
                w[p], w[p + d] = (v[p] + v[p + d]) * HALF, (v[p] - v[p + d]) * HALF
        e = np.array([rotation_r23(s, n, p) if s < n else 0 for p in range(N)])
        added.append(w)
        turned.append(w * twiddle(e, N))
    return added, turned
