"""Hardware and clocks of every architecture, taken from the simulated machines."""
import numpy as np

from .memory_based import run_memory_fft
from .pipelines import run_r23mdc, run_r23sdf, run_r8mdc, run_r8sdf


def designs(N):
    """One dictionary per design for an N-point transform, N a power of 8."""
    nu = round(np.log(N) / np.log(8))
    x = np.ones(2 * N)
    one = x[:N]
    r8, r2 = run_r8sdf(x, N)[2], run_r23sdf(x, N)[2]
    mdc = run_r8mdc(one)[2]
    out = [
        dict(name="R8SDF", kind="pipeline", radix="8", P=1, adders=24 * nu, fixed=2 * nu, full=nu - 1,
             words=r8["words"], clocks=N, busy=sum(r8["busy"]) / (nu * r8["clocks"])),
        dict(name="R8MDC", kind="pipeline", radix="8", P=8, adders=24 * nu, fixed=2 * nu, full=7 * (nu - 1),
             words=mdc["words"], clocks=N // 8, busy=1.0),
        dict(name="R2^3SDF", kind="pipeline", radix="2^3", P=1, adders=2 * len(r2["lengths"]), fixed=nu, full=nu - 1,
             words=r2["words"], clocks=N, busy=sum(r2["busy"]) / (len(r2["lengths"]) * r2["clocks"])),
    ]
    for P in (2, 4):
        m = run_r23mdc(one, P)[1]
        out.append(dict(name="R2^3MDC", kind="pipeline", radix="2^3", P=P, adders=m["adders"], fixed=m["w8_rotators"],
                        full=m["multipliers"], words=m["words"], clocks=m["clocks"], busy=1.0))
    i8 = run_memory_fft(one, 8, "radix8")[2]
    out.append(dict(name="memory radix 8", kind="memory", radix="8", P=8, adders=24, fixed=2, full=i8["multipliers"],
                    words=N, clocks=i8["clocks"], busy=1.0))
    for P in (8, 4, 2, 1):
        i = run_memory_fft(one, P)[2]
        used = 2 * sum(i["busy"]) / (i["adders"] * nu * N / P)
        out.append(dict(name="memory radix 2^3", kind="memory", radix="2^3", P=P, adders=i["adders"], fixed=i["w8_rotators"],
                        full=i["multipliers"], words=N + i["words"], clocks=i["clocks"], busy=used))
    return out


if __name__ == "__main__":
    for size in (64, 512, 4096):
        print(f"\nN = {size}")
        for d in designs(size):
            print("{name:18s} P={P}  adders {adders:3d}  W8 {fixed:2d}  full {full:2d}  words {words:5d}  "
                  "clocks {clocks:6d}  adders busy {busy:6.1%}".format(**d))
