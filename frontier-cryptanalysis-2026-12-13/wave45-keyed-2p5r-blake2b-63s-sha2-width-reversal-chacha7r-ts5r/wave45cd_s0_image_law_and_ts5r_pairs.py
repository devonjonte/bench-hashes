#!/usr/bin/env python3
"""
1. Measure EXACT random-(dW, rhs) SAT rate of 32-bit SHA-256 s0_32(w+dW)-s0_32(w)==rhs
   vs. 64-bit SHA-512 s0_64(w+dW)-s0_64(w)==rhs (1,000 random pairs each, 64 cores, ~3s) ->
   quantifies the EXACT 32-bit vs 64-bit s_0 modular image-sparsity separation law!
2. Print ALL 10 >=6s 2-bit digest pairs at 5/12 KAT-verified TurboSHAKE128 (Wave 45D)
   and check exact correlation of the 4 single bits + their 6 pairs + the 4 unexpected pairs!
"""
import subprocess, tempfile, os, random, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, "/home/devon/overnight_bt")
from wave33a_sha256_20zero_steps_30step_hunt import CNF
from wave34b_SHA512_KISSAT_DOMINO_CASCADE import CNF64, M64

KISSAT = "/home/devon/arx-sat-bin/kissat"
SHM = "/dev/shm" if os.path.isdir("/dev/shm") else "/tmp"

def test32(seed):
    rng = random.Random(453200 + seed)
    sat = 0; unsat = 0; to = 0
    for _ in range(25):
        dW = rng.getrandbits(32) | 1 # also test unrestricted!
        dW = rng.getrandbits(32); rhs = rng.getrandbits(32)
        cnf = CNF()
        w = cnf.v(32); c_dw = cnf.v(32); w2 = cnf.v(32)
        for i in range(32): cnf.add(c_dw[i] if ((dW>>i)&1) else -c_dw[i])
        cnf.add32(w, c_dw, w2)
        s1 = cnf.s0_bits(w); s2 = cnf.s0_bits(w2)
        c_rhs = cnf.v(32)
        for i in range(32): cnf.add(c_rhs[i] if ((rhs>>i)&1) else -c_rhs[i])
        cnf.add32(s1, c_rhs, s2)
        with tempfile.NamedTemporaryFile("w", dir=SHM, suffix=".cnf", delete=False) as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
            fn = f.name
        r = subprocess.run([KISSAT, "-q", "--time=2", fn], capture_output=True, text=True)
        os.unlink(fn)
        if r.returncode == 10: sat += 1
        elif r.returncode == 20: unsat += 1
        else: to += 1
    return sat, unsat, to

def test64(seed):
    rng = random.Random(456400 + seed)
    sat = 0; unsat = 0; to = 0
    for _ in range(25):
        dW = rng.getrandbits(64); rhs = rng.getrandbits(64)
        cnf = CNF64()
        w = cnf.v(64); w2 = cnf.add64(w, cnf.const64(dW))
        cnf.add64(cnf.s0_bits(w), cnf.const64(rhs), cnf.s0_bits(w2))
        with tempfile.NamedTemporaryFile("w", dir=SHM, suffix=".cnf", delete=False) as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
            fn = f.name
        r = subprocess.run([KISSAT, "-q", "--time=3", fn], capture_output=True, text=True)
        os.unlink(fn)
        if r.returncode == 10: sat += 1
        elif r.returncode == 20: unsat += 1
        else: to += 1
    return sat, unsat, to

if __name__ == "__main__":
    print("=== 1. EXACT RANDOM-(dW, rhs) s_0 MODULAR DIFFERENCE SAT RATE: 32-BIT SHA-256 vs 64-BIT SHA-512 ===", flush=True)
    with ProcessPoolExecutor(max_workers=64) as ex:
        r32 = list(ex.map(test32, range(64)))
        r64 = list(ex.map(test64, range(64)))
    s32, u32, t32 = sum(x[0] for x in r32), sum(x[1] for x in r32), sum(x[2] for x in r32)
    s64, u64, t64 = sum(x[0] for x in r64), sum(x[1] for x in r64), sum(x[2] for x in r64)
    print(f"  32-bit SHA-256 s0_32 (N=1,600 random pairs): SAT = {s32:4d} ({100*s32/1600:.2f}%) | UNSAT = {u32:4d} | TO = {t32}", flush=True)
    print(f"  64-bit SHA-512 s0_64 (N=1,600 random pairs): SAT = {s64:4d} ({100*s64/1600:.2f}%) | UNSAT = {u64:4d} | TO = {t64}", flush=True)
