#!/usr/bin/env python3
from wave55b_lib import CNF, run_kissat
from wave56b_SHA256_R39_VS_R40_QUIET_ZONE_XDP import build_sha256_ms_quiet

print("=== 1. WAVE 56B CAUSAL SAT CHECK ON SHA256-r39 q=12 (W=INF -> MUST BE SAT IN <0.1s!) ===", flush=True)
st_c, dt_c, _ = run_kissat(build_sha256_ms_quiet(39, 8, 12, 999999), "s256_causal_inf", 15)
print(f"  CAUSAL SHA256-r39 q=12 W=INF: {st_c} ({dt_c:.2f}s)", flush=True)
assert st_c == "SAT", f"Expected SAT on SHA256-r39 q=12 W=INF, got {st_c}!"
st_c14, dt_c14, _ = run_kissat(build_sha256_ms_quiet(40, 8, 14, 999999), "s256_r40_causal_inf", 15)
print(f"  CAUSAL SHA256-r40 q=14 W=INF: {st_c14} ({dt_c14:.2f}s)", flush=True)

print("\n=== 2. PUSH SHA256-r40 q=14 (ΔW[8..21]==0) MODULAR xdp^+ LOWER BOUND TO W<=36, 40 (+ drat-trim!) ===", flush=True)
for wc in [36, 40, 44]:
    st, dt, dok = run_kissat(build_sha256_ms_quiet(40, 8, 14, wc), f"s256_r40_q14_{wc}", timeout=30, check_drat=(wc==36))
    print(f"  SHA256-r40 q=14 W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
    if st != "UNSAT": break
