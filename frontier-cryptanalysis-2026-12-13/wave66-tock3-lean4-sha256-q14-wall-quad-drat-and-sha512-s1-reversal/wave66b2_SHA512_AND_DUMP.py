#!/usr/bin/env python3
import subprocess
from concurrent.futures import ProcessPoolExecutor
from wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE import build_sha256_pair_naf, expand_py, naf_weight_py
from wave66b_DRAT_OPTIMALITY_AND_SHA512_S1_QUENCH import verify_sha512_kat, run_sha512_job, build_sha512_pair_naf, run_kissat

if __name__ == "__main__":
    verify_sha512_kat()
    # Dump sha256_r40_s16_q15_t7 (new record at s=16 max-15 quiet zone!)
    cnf, W, Wp, _, _ = build_sha256_pair_naf(40, 16, 15, 7, None)
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "/tmp/w55bf_w66b_sha256_r40_s16_q15_t7.cnf"], capture_output=True, text=True)
    vs = {}
    for ln in res.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                v = int(tok)
                if v != 0: vs[abs(v)] = 1 if v > 0 else 0
    val = lambda vec: sum((vs[vec[i]] << i) for i in range(32))
    We = expand_py([val(W[t]) for t in range(16)], 40)
    Wpe = expand_py([val(Wp[t]) for t in range(16)], 40)
    tl = [(t, f"0x{(Wpe[t]-We[t])&0xffffffff:08x}", naf_weight_py(Wpe[t]-We[t])) for t in range(31, 40) if We[t] != Wpe[t]]
    print(f"\n=== SHA256-r40 s=16 q=15 NEW RECORD: NAF_tail={sum(x[2] for x in tl)} | {tl} ===", flush=True)

    # Also test sha256_r40_s16_q15_t6 for drat-trim global optimality!
    print("\n=== PART 2: 64-BIT SHA-512 CROSS-TARGET GENERALIZATION (r39 q=13 & r40 max-15 quiet zone!) ===", flush=True)
    s512_jobs = [
        ("sha512_r39_s16_q13_t2",  39, 16, 13,  2, 60),
        ("sha512_r39_s16_q13_t3",  39, 16, 13,  3, 60),
        ("sha512_r39_s16_q13_t4",  39, 16, 13,  4, 60),
        ("sha512_r40_s17_q15_t5",  40, 17, 15,  5, 60),
        ("sha512_r40_s17_q15_t6",  40, 17, 15,  6, 60),
        ("sha512_r40_s17_q15_t7",  40, 17, 15,  7, 60),
        ("sha512_r40_s17_q15_t8",  40, 17, 15,  8, 60),
        ("sha512_r40_s17_q15_t10", 40, 17, 15, 10, 60),
        ("sha512_r40_s18_q14_t6",  40, 18, 14,  6, 60),
        ("sha512_r40_s18_q14_t8",  40, 18, 14,  8, 60),
    ]
    with ProcessPoolExecutor(max_workers=10) as ex:
        for name, nr, s, ql, tc, st, dt, info in ex.map(run_sha512_job, s512_jobs):
            print(f"  [{name:22s}] r{nr} s={s} q={ql} t<={tc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
            if info:
                tw, tl = info
                print(f"    *** 64-BIT SHA-512 HIT!! NAF_tail={tw:2d} ({len(tl)} nz) | {tl} ***", flush=True)
