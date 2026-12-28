"""The arithmetic of the Verilog machines in rtl/, bit by bit, and the test vectors for them.

    python -m models.fixed_point        writes tb/samples.hex and tb/results.hex

A complex word is a pair of integers. All machines use the same three operations in the same order,
so all of them must give exactly these results.
"""
import math
import os

import numpy as np

from .flowgraph import bitrev

DW, WL = 16, 23                          # word length of the samples and inside the machines
N, TRANSFORMS = 64, 8
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tb")


def fits(z, bits=WL):
    assert all(-(1 << bits - 1) <= v < 1 << bits - 1 for v in z), f"{z} does not fit into {bits} bits"
    return z


def add_sub(a, b):
    """radix2.v"""
    return fits((a[0] + b[0], a[1] + b[1])), fits((a[0] - b[0], a[1] - b[1]))


def rot8(z, e):
    """rot8.v: z W8^e, with 181/256 for 1/sqrt(2)."""
    by_sqrt_half = lambda v: (181 * v + 128) >> 8
    p, q = by_sqrt_half(z[0] + z[1]), by_sqrt_half(z[1] - z[0])
    return fits([z, (p, q), (z[1], -z[0]), (q, -p)][e])


def table(e):
    """The table of twiddle64.v: cos and sin, 1.0 = 2^16."""
    angle = 2 * math.pi * e / N
    return round(65536 * math.cos(angle)), round(65536 * math.sin(angle))


def twiddle(z, e):
    """twiddle64.v: z W64^e."""
    c, s = table(e)
    return fits(((z[0] * c + z[1] * s + 32768) >> 16, (z[1] * c - z[0] * s + 32768) >> 16))


def butterfly8(x):
    """Three levels of radix-2 butterflies; the results come in the order of the lines, k = bitrev(m)."""
    x = list(x)
    for D in (4, 2, 1):
        for m in range(8):
            if not m & D:
                x[m], x[m + D] = add_sub(x[m], x[m + D])
        for m in range(8):
            e = {4: 2 * (m >> 2 & m >> 1 & 1), 2: (m & 1) * ((m >> 2 & 1) + 2 * (m >> 1 & 1)), 1: 0}[D]
            x[m] = rot8(x[m], e)
    return x


def stage_1(x):
    """A[k0, n0] at index 8 k0 + n0, before the twiddle factors."""
    A = [None] * N
    for b in range(8):
        for m, v in enumerate(butterfly8([x[8 * m + b] for m in range(8)])):
            A[8 * bitrev(m, 3) + b] = v
    return A


def after_twiddle(A):
    return [twiddle(v, a // 8 * (a % 8)) for a, v in enumerate(A)]


def stage_2(B):
    y = [None] * N
    for b in range(8):
        for m, v in enumerate(butterfly8(B[8 * b:8 * b + 8])):
            y[8 * b + bitrev(m, 3)] = v
    return y


def fft64(x):
    """Results in the order of the lines of the radix-8 graph: line 8 a1 + a0 holds X[a1 + 8 a0]."""
    return stage_2(after_twiddle(stage_1(x)))


def samples():
    """Eight transforms: noise, two tones, and the largest inputs that 16 bits can hold."""
    rng = np.random.default_rng(2026)
    top, low = (1 << DW - 1) - 1, -(1 << DW - 1)
    n = np.arange(N)
    pack = lambda z: [(int(a), int(b)) for a, b in zip(np.rint(z.real), np.rint(z.imag))]
    tones = 20000 * np.exp(2j * np.pi * 11 * n / N) + 12000 * np.exp(2j * np.pi * (38 * n / N + 0.15))
    noise = [[(int(a), int(b)) for a, b in rng.integers(low, top + 1, (N, 2))] for _ in range(3)]
    corner = [(top if math.cos(a) >= 0 else low, top if math.sin(a) >= 0 else low) for a in 2 * np.pi * (8 * n / N) + 0.785]
    return [noise[0], noise[1], pack(tones), noise[2],
            [(low, low)] * N,                                  # everything in X[0]
            corner,                                            # largest words that can meet in one result
            [(top, low) if k % 2 else (low, top) for k in n],  # everything in X[32]
            [(top, 0) if k == 19 else (0, 0) for k in n]]      # one sample, word 19


def hex_word(z, bits):
    mask = (1 << bits) - 1
    return f"{(z[0] & mask) << bits | (z[1] & mask):0{-(-2 * bits // 4)}x}"


def main():
    os.makedirs(OUT, exist_ok=True)
    data = samples()
    for name, bits, blocks in (("samples", DW, data), ("results", WL, [fft64(x) for x in data])):
        with open(os.path.join(OUT, name + ".hex"), "w", encoding="ascii") as fh:
            fh.write("\n".join(hex_word(z, bits) for block in blocks for z in block) + "\n")
        print(name + ".hex", sum(map(len, blocks)), "words")


if __name__ == "__main__":
    main()
