#!/usr/bin/env python3
"""
WAVE 25C — `SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`):
AUTOMATED `64`-CORE BACKBONE EXTRACTION ON THE FORCED CARRY CHAIN `v450..481` & `v1090..1121`
TO PIN ALL FORCED LITERALS AT ONCE AND COLLAPSE `p0` & `p1`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

# We ALREADY proved in Waves 21-24 that inside `p0` and `p1`, these 16 literals are 100% forced:
#   cube=3: [450, 1090, -451]
#   sub=14: [-1091, 452, 1092, 453]
#   leaf=1: [1093, -454, -1094, -455]
#   subleaf=6 (0b00110 on [1095, 456, 1096, 457, 1097]): [-1095, 456, 1096, -457, -1097]
KNOWN16 = [450, 1090, -451, -1091, 452, 1092, 453, 1093, -454, -1094, -455, -1095, 456, 1096, -457, -1097]

def probe_lit(job):
    path, base_lits, lit, tlim = job
    lines = open(path).read().splitlines()
    hdr = lines[0].split()
    nv, nc = int(hdr[2]), int(hdr[3]) + len(base_lits) + 1
    extra = [f"{x} 0" for x in base_lits] + [f"{lit} 0"]
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(extra) + "\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn], capture_output=True, text=True)
    os.unlink(fn)
    return lit, ("SAT" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO"))

if __name__ == "__main__":
    p0 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p0.cnf"
    p1 = "/home/devon/overnight_bt/wave7a_k37_analytic_neq3_p1.cnf"
    for name, path in [("p0", p0), ("p1", p1)]:
        # Probe ALL remaining bits `458..481` and `1098..1121` (`48` vars -> `96` +/- probes in 2 batches of 64, 1s each = 2s!)
        lits = [s * v for v in list(range(458, 482)) + list(range(1098, 1122)) for s in (1, -1)]
        forced = list(KNOWN16); sat_hit = None
        t0 = time.time()
        with ProcessPoolExecutor(max_workers=64) as ex:
            res = dict(ex.map(probe_lit, [(path, KNOWN16, l, 2) for l in lits]))
        for v in list(range(458, 482)) + list(range(1098, 1122)):
            sp, sm = res[v], res[-v]
            if sp == "SAT" or sm == "SAT": sat_hit = v
            if sp == "UNSAT" and sm == "UNSAT":
                print(f"  *** {name}: BOTH +{v} AND -{v} UNSAT -> 100.000% PROVEN UNSAT IN {time.time()-t0:.2f}s!! ***", flush=True)
                forced = None; break
            elif sp == "UNSAT": forced.append(-v)
            elif sm == "UNSAT": forced.append(v)
        if forced is None: continue
        print(f"  {name}: backbone extracted {len(forced)} forced literals in {time.time()-t0:.2f}s (sat_hit={sat_hit})!", flush=True)
        # Reconstruct the two 32-bit forced words `v450..481` and `v1090..1121`!
        fmap = {abs(x): (1 if x > 0 else 0) for x in forced}
        wA = sum((fmap.get(450+b, 0) << b) for b in range(32))
        wB = sum((fmap.get(1090+b, 0) << b) for b in range(32))
        known_A = sum(1 for b in range(32) if (450+b) in fmap)
        known_B = sum(1 for b in range(32) if (1090+b) in fmap)
        print(f"    v450..481 ({known_A}/32 forced) = 0x{wA:08x} | v1090..1121 ({known_B}/32 forced) = 0x{wB:08x} | XOR=0x{wA^wB:08x}", flush=True)
        # Now run kissat + cadical for 15s on the backbone-collapsed CNF!
        lines = open(path).read().splitlines(); hdr = lines[0].split()
        nv, nc = int(hdr[2]), int(hdr[3]) + len(forced)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {nv} {nc}\n" + "\n".join(lines[1:]) + "\n" + "\n".join(f"{x} 0" for x in forced) + "\n")
        t1 = time.time()
        pk = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=15", fn], capture_output=True, text=True)
        os.unlink(fn)
        st = "SAT" if pk.returncode==10 else ("UNSAT" if pk.returncode==20 else "TO")
        print(f"    BACKBONE-COLLAPSED {name} kissat(15s): {st} ({time.time()-t1:.2f}s)!!", flush=True)
        if st == "SAT": open(f"/home/devon/overnight_bt/wave25c_WINNER_{name}.out", "w").write(pk.stdout)
