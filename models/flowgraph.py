"""Flow graphs of the N-point DFT, computed in place.

Every graph here is decimation in frequency: the input is in natural order and
row p of the graph is one memory word. A rotation is stored as an integer e and
means a multiplication by W_N^e = exp(-2j*pi*e/N).
"""
import numpy as np


def bit(p, i):
    return (p >> i) & 1


def bitrev(p, n):
    """Reverse the n bits of p."""
    r = 0
    for _ in range(n):
        r = (r << 1) | (p & 1)
        p >>= 1
    return r


def twiddle(e, N):
    return np.exp(-2j * np.pi * (e % N) / N)


# ---------------------------------------------------------------- radix 2, 2^2, 2^3

def rotation_map(N, k):
    """Rotations of the radix-2^k graph (k = 1, 2 or 3).

    Returns e with e[s - 1][p] = exponent on row p after radix-2 level s,
    for s = 1 .. log2(N) - 1. The last level has no rotation.
    """
    n = N.bit_length() - 1
    maps = []
    for s in range(1, n):
        level = (s - 1) % k            # position inside the group of k levels
        top = n - 1 - (s - 1 - level)  # address bit that the first level of the group combines
        size = 2 << top                # length of the transforms this group works on
        row = np.zeros(N, dtype=int)
        for p in range(N):
            freq = [bit(p, top - i) << i for i in range(level + 1)]   # k1, 2 k2, 4 k3
            kappa = sum(freq)
            if level == k - 1:         # last level of the group: the full twiddle factor
                n0 = p % (1 << (top - level))
                row[p] = (N // size) * n0 * kappa
            else:                      # inside the group: only the next address bit matters
                nxt = bit(p, top - level - 1)
                row[p] = (N >> (level + 2)) * nxt * kappa
        maps.append(row % N)
    return maps


def run_radix2k(x, k, snapshots=False):
    """Run the radix-2^k graph. Row p of the result holds X[bitrev(p)]."""
    a = np.array(x, dtype=complex)
    N = len(a)
    n = N.bit_length() - 1
    maps = rotation_map(N, k)
    shots = [a.copy()]
    for s in range(1, n + 1):
        d = N >> s
        for p in range(N):
            if not p & d:
                a[p], a[p + d] = a[p] + a[p + d], a[p] - a[p + d]
        if s < n:
            a = a * twiddle(maps[s - 1], N)
        shots.append(a.copy())
    return (a, shots) if snapshots else a


# ---------------------------------------------------------------- radix 8

def butterfly8(a, ops=None):
    """8-point DFT of a[0..7] in natural output order, built from three radix-2 levels.

    ops, when given, counts complex additions, W8 rotations and -j rotations.
    """
    a = [complex(v) for v in a]
    maps = rotation_map(8, 3)
    for s, d in enumerate((4, 2, 1), start=1):
        for p in range(8):
            if not p & d:
                a[p], a[p + d] = a[p] + a[p + d], a[p] - a[p + d]
                if ops is not None:
                    ops["add"] = ops.get("add", 0) + 2
        if s < 3:
            for p in range(8):
                e = maps[s - 1][p]
                a[p] *= twiddle(e, 8)
                if ops is not None and e:
                    key = "w8" if e % 2 else "mj"
                    ops[key] = ops.get(key, 0) + 1
    return np.array([a[bitrev(k, 3)] for k in range(8)])


def radix8_twiddles(N):
    """e[s - 1][p]: exponent on row p after radix-8 stage s, s = 1 .. log8(N) - 1."""
    maps, L, scale = [], N // 8, 1
    while L > 1:
        maps.append(np.array([scale * (p % L) * ((p // L) % 8) for p in range(N)]))
        L, scale = L // 8, scale * 8
    return maps


def run_radix8(x, snapshots=False):
    """Run the radix-8 graph (N a power of 8). Row p of the result holds X[octrev(p)]."""
    a = np.array(x, dtype=complex)
    N = len(a)
    maps = radix8_twiddles(N)
    shots = [a.copy()]
    L, s = N // 8, 0
    while L >= 1:
        for p in range(N):
            if (p // L) % 8 == 0:
                rows = [p + m * L for m in range(8)]
                a[rows] = butterfly8(a[rows])
        if L > 1:
            a = a * twiddle(maps[s], N)
        shots.append(a.copy())
        L, s = L // 8, s + 1
    return (a, shots) if snapshots else a


def octrev(p, nu):
    """Reverse the nu octal digits of p."""
    r = 0
    for _ in range(nu):
        r = 8 * r + p % 8
        p //= 8
    return r


# ---------------------------------------------------------------- counting

def classify(e, N):
    """'one', 'mj' (a multiple of 90 degrees), 'w8' (an odd multiple of 45) or 'general'."""
    e %= N
    if e == 0:
        return "one"
    if e % (N // 4) == 0:
        return "mj"
    if N >= 8 and e % (N // 8) == 0:
        return "w8"
    return "general"


def count_rotations(maps, N):
    total = {"one": 0, "mj": 0, "w8": 0, "general": 0}
    for row in maps:
        for e in row:
            total[classify(int(e), N)] += 1
    return total
