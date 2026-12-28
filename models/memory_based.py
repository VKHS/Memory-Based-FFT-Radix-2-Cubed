"""Clock-by-clock models of the memory-based FFTs.

The N-word memory is split into P banks with one read and one write port each. A pass
works on groups of eight words, the slots m = 0..7. The processing element takes P words
per clock, so a group needs 8/P clocks.

    element "radix8"     one closed radix-8 butterfly: P = 8, N a power of 8
    element "radix2^3"   the open butterfly, three radix-2 levels: P = 8, or folded to
                         P = 4, 2 or 1; N may be any power of two

If log2(N) is not a multiple of three, the last pass of radix 2^3 stops after level I (one
address bit is left) or after level II (two bits are left).
"""
import numpy as np

from .flowgraph import bit, bitrev, butterfly8, twiddle
from .pipelines import Delay, octal_reversal


# ---------------------------------------------------------------- addresses

def pass_radices(n):
    return [8] * (n // 3) + ([1 << (n % 3)] if n % 3 else [])


def digits(a, n):
    """Octal digits of the address from the highest one; a short last digit is moved up to
    the top of its three bits, because its butterflies use level I first."""
    out, left = [], n
    while left >= 3:
        left -= 3
        out.append((a >> left) & 7)
    if left:
        out.append((a & ((1 << left) - 1)) << (3 - left))
    return out


def bank_of(a, n, P):
    """Bank that holds address a."""
    d = digits(a, n)
    if P == 8:
        return sum(d) % 8                              # digit sum
    if P == 4:
        x = 0
        for v in d:
            x ^= v
        return 2 * (bit(x, 2) ^ bit(x, 0)) + bit(x, 1)
    if P == 2:
        return bin(a).count("1") % 2                   # parity
    return 0


def slot_address(n, q, b, m):
    """Address of slot m of group b in pass q."""
    left = n - 3 * (q + 1)
    if left >= 0:
        return ((b >> left) << (left + 3)) | (m << left) | (b & ((1 << left) - 1))
    r = n % 3                                          # short last pass: eight neighbouring words
    digit, free = m >> (3 - r), m & ((1 << (3 - r)) - 1)
    return (b << 3) | (free << r) | digit


# ---------------------------------------------------------------- the open butterfly

class Element:
    """The radix-2^3 butterfly folded to P words per clock (P = 1, 2, 4, 8).

    A word is (value, slot, radix of its pass). step() takes the P words of one clock and
    returns the P words that leave. A level that the pass does not use lets the words pass.
    """

    def __init__(self, P):
        self.P = P
        self.levels = {1: [4, 2, 1], 2: [0, 2, 1], 4: [0, 0, 1], 8: [0, 0, 0]}[P]
        self.latency = sum(self.levels)
        self.adders = 6 if P == 1 else 3 * P
        lanes = 1 if P == 1 else P // 2
        self.first = [[Delay(d) if d else None for _ in range(lanes)] for d in self.levels]
        self.second = [[Delay(d) if d and P > 1 else None for _ in range(lanes)] for d in self.levels]
        self.fixed_lanes, self.busy, self.t = set(), [0, 0, 0], 0
        self.pairs = []                                # (clock, level, slot, slot, (pass, group)) of every radix-2 butterfly

    @property
    def words(self):
        """Registers inside the element."""
        return sum(len(d.q) for bank in (self.first, self.second) for lv in bank for d in lv if d)

    def rotate(self, level, words):
        """-j after level I, a power of W8 after level II."""
        out = []
        for lane, w in enumerate(words):
            if w is not None:
                v, m, R, tag = w
                e = 0
                if level == 0 and R >= 4:
                    e = 2 * bit(m, 1) * bit(m, 2)
                elif level == 1 and R == 8:
                    e = bit(m, 0) * (bit(m, 2) + 2 * bit(m, 1))
                if e % 2:
                    self.fixed_lanes.add(lane)
                w = (v * twiddle(e, 8), m, R, tag)
            out.append(w)
        return out

    def add_sub(self, level, a, b):
        if a is None or b is None or a[2] < 2 << level:
            return a, b
        assert b[1] - a[1] == 4 >> level
        self.busy[level] += 1
        self.pairs.append((self.t - 1, level, a[1], b[1], a[3]))
        return (a[0] + b[0], *a[1:]), (a[0] - b[0], *b[1:])

    def step(self, words):
        return self.step_serial(words[0]) if self.P == 1 else self.step_parallel(words)

    def step_serial(self, w):
        """Three delay-feedback stages with 4, 2 and 1 registers."""
        t = self.t
        self.t += 1
        for level, L in enumerate(self.levels):
            f, i = self.first[level][0], t - sum(self.levels[:level])
            old = f.q[0]
            if i >= 0 and (i // L) % 2 and w is not None and old is not None and w[2] >= 2 << level:
                w, diff = self.add_sub(level, old, w)
                f.shift(diff)
            else:
                w = f.shift(w)
            if level < 2:
                w = self.rotate(level, [w])[0]
        return [w]

    def step_parallel(self, words):
        """Radix-2 butterflies side by side; delay-switch-delay units where a level needs them."""
        t, P, w, seen = self.t, self.P, list(words), 0
        self.t += 1
        pairs = {2: [[(0, 1)]] * 3,
                 4: [[(0, 2), (1, 3)], [(0, 1), (2, 3)], [(0, 2), (1, 3)]],
                 8: [[(m, m + d) for m in range(8) if not m & d] for d in (4, 2, 1)]}[P]
        for level, D in enumerate(self.levels):
            if D:
                for u, (i, j) in enumerate(pairs[level]):
                    early, late = w[i], self.first[level][u].shift(w[j])
                    probe = early or late
                    if ((t - seen) // D) % 2 and probe is not None and probe[2] >= 2 << level:
                        early, late = late, early
                    w[i], w[j] = self.second[level][u].shift(early), late
                seen += D
            for i, j in pairs[level]:
                w[i], w[j] = self.add_sub(level, w[i], w[j])
            if level < 2:
                w = self.rotate(level, w)
        return w


READ_ORDER = {                                         # slots read in the 8/P clocks of a group
    8: [[0, 1, 2, 3, 4, 5, 6, 7]],
    4: [[0, 2, 4, 6], [1, 3, 5, 7]],
    2: [[0, 4], [1, 5], [2, 6], [3, 7]],
    1: [[0], [1], [2], [3], [4], [5], [6], [7]],
}


def write_order(P, R):
    """Slots written in the 8/P clocks of a group, for a pass of radix R."""
    if P == 2:
        d = 8 // R
        return [[m, m + d] for m in range(8) if not m & d]
    if P == 4 and R == 8:
        return [[0, 1, 2, 3], [4, 5, 6, 7]]
    return READ_ORDER[P]


def groups_to_wait(n, P):
    """Empty groups needed between two passes so that no word is read before it is written.

    It is zero as long as the datapath has no extra pipeline registers.
    """
    N, T, radices, late = 1 << n, 8 // P, pass_radices(n), 0
    latency = Element(P).latency
    for q in range(len(radices) - 1):
        done = {}
        for b in range(N // 8):
            for c, slots in enumerate(write_order(P, radices[q])):
                for m in slots:
                    done[slot_address(n, q, b, m)] = b * T + c + latency
        for b in range(N // 8):
            for c, slots in enumerate(READ_ORDER[P]):
                for m in slots:
                    late = max(late, done[slot_address(n, q + 1, b, m)] + 1 - (N // P + b * T + c))
    return -(-late // T)


# ---------------------------------------------------------------- the processor

def run_memory_fft(x, P=8, element="radix2^3"):
    """Transform x in a memory of P banks. Returns (X, trace, info).

    trace has one dictionary per clock with the addresses and banks read and written.
    """
    mem = [complex(v) for v in x]
    N = len(mem)
    n = N.bit_length() - 1
    radices = pass_radices(n)
    closed = element == "radix8"
    assert not closed or (P == 8 and set(radices) == {8})
    pe = Element(P)
    T, wait = 8 // P, groups_to_wait(n, P)
    reads = []
    for q in range(len(radices)):
        reads += [None] * (wait * T if q else 0)
        reads += [(q, b, c) for b in range(N // 8) for c in range(T)]
    trace, images, lanes_used = [], [list(mem)], set()
    written = nontrivial = t = 0
    while written < len(radices) * N:
        row = {"clock": t, "read": None, "write": None}
        words = [None] * P
        if t < len(reads) and reads[t] is not None:
            q, b, c = reads[t]
            slots = READ_ORDER[P][c]
            addr = [slot_address(n, q, b, m) for m in slots]
            banks = [bank_of(a, n, P) for a in addr]
            assert sorted(banks) == list(range(P)), f"read conflict at clock {t}: {banks}"
            words = [(mem[a], m, radices[q], (q, b)) for a, m in zip(addr, slots)]
            row["read"] = {"pass": q, "group": b, "slots": slots, "addr": addr, "bank": banks}
        if closed:
            y = butterfly8([w[0] for w in words])
            out = [(y[k], k, 8, words[0][3]) for k in range(8)]
        else:
            out = pe.step(words)
        if out[0] is not None:
            _, _, R, (q, b) = out[0]
            left = n - 3 * (q + 1)
            slots, addr, exps, store = [], [], [], []
            for lane, (v, m, *_rest) in enumerate(out):
                a = slot_address(n, q, b, m)
                e = 0
                if q < len(radices) - 1:               # full twiddle factor, none after the last pass
                    k0 = m if closed else bitrev(m, 3)
                    e = 8 ** q * (a & ((1 << left) - 1)) * k0
                    if k0:
                        lanes_used.add(lane)
                nontrivial += e % (N // 4) != 0
                slots.append(m); addr.append(a); exps.append(e)
                store.append((a, v * twiddle(e, N)))
            banks = [bank_of(a, n, P) for a in addr]
            assert sorted(banks) == list(range(P)), f"write conflict at clock {t}: {banks}"
            row["write"] = {"pass": q, "group": b, "slots": slots, "addr": addr, "bank": banks, "exp": exps}
            for a, v in store:                         # writes land at the end of the clock
                mem[a] = v
            written += P
            if written % N == 0:
                images.append(list(mem))
        trace.append(row)
        t += 1
    order = octal_reversal(N) if closed else (lambda a: bitrev(a, n))
    X = np.empty(N, dtype=complex)
    for a in range(N):
        X[order(a)] = mem[a]
    info = {
        "clocks": t, "radices": radices, "banks": P, "wait": wait * T,
        "words": 0 if closed else pe.words, "adders": 24 if closed else pe.adders,
        "multipliers": len(lanes_used), "w8_rotators": 2 if closed else len(pe.fixed_lanes),
        "busy": [N // 8 * len(radices) * 4] * 3 if closed else pe.busy, "nontrivial": nontrivial,
        "images": [np.array(im) for im in images], "pairs": pe.pairs,
    }
    return X, trace, info
