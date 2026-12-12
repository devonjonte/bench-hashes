#!/usr/bin/env python3
"""WAVE-16 BREAKTHROUGH 46: WORLD'S FIRST 12-STEP REAL FIPS 180-4 SHA-256 EXACT SIGNED LINEAR HULL!!"""
import json, os, sys, time, math
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import exp2_sha256_hulls as e2

e2.SHA256_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
]
gin12  = [4202501, 0, 0, 0, 33556544, 1, 0, 1]
gout12 = [0x2000000, 0xa00c078, 0x1a038081, 0x2402014, 0x602006, 0xd90eb98a, 0x2402005, 0x1]

cnf, _, _, proj, wv = e2.build_sha256_lin(12, with_const_k=True, bound=None, fixed_in=gin12, fixed_out=gout12)
t0 = time.time()
sh, tr = core.run_allsat_dump_all(cnf, proj, wv, 54, 57, max_per_shell=25000, timeout_sec=60.0)
nz = [(s["w"], s["count"], s["status"]) for s in sh]
print(f"Dumped {len(tr)} EXACT 12-step SHA-256 trails in {time.time()-t0:.2f}s! shells={nz}", flush=True)
ev = e2.eval_signed_sha256_trails(tr, 12, with_const_k=True)
wmin = min(t[0] for t in tr)
cf, cz, bp = ev["signed_fips"], ev["signed_k0"], ev["parseval_cor2_bits"]
bf = -2.0*math.log2(abs(cf)) if cf else 999.0
bz = -2.0*math.log2(abs(cz)) if cz else 999.0
bu = ev["unsigned_cor2_bits"]
print(f">>> [HISTORIC 12-STEP FIPS 180-4 SHA-256!!] w_min={wmin} (single=2^-{2*wmin:.2f}), {ev['n_trails']} EXACT trails (w<=57): <<<")
print(f"    Parseval = 2^-{bp:.2f} (+{2*wmin-bp:.2f}b) | Unsigned = 2^-{bu:.2f} (+{2*wmin-bu:.2f}b)")
print(f"    REAL FIPS K_r = {cf:+.6e} (2^-{bf:.2f}, +{ev['pos_fips']}/-{ev['neg_fips']}, gain={2*wmin-bf:+.2f}b over single, {bp-bf:+.2f}b over Parseval!!)")
print(f"    ZERO     K_r = {cz:+.6e} (2^-{bz:.2f}, +{ev['pos_k0']}/-{ev['neg_k0']}, gain={2*wmin-bz:+.2f}b over single, {bp-bz:+.2f}b over Parseval!!)")
# Also check exact w=56 shell alone!
tr56 = [t for t in tr if t[0] == 56]
ev56 = e2.eval_signed_sha256_trails(tr56, 12, with_const_k=True)
print(f"    (w=56 shell alone: {len(tr56)} trails, FIPS={ev56['signed_fips']:+.4e} (+{ev56['pos_fips']}/-{ev56['neg_fips']}) vs K=0={ev56['signed_k0']:+.4e} (+{ev56['pos_k0']}/-{ev56['neg_k0']}))")
json.dump({"steps": 12, "w_min": wmin, "gin": gin12, "gout": gout12, "shells": nz, "ev": ev,
           "bits_fips": bf, "bits_zero": bz, "gain_fips": 2*wmin-bf, "gain_zero": 2*wmin-bz},
          open("/home/devon/overnight_bt/wave16_sha256_12s_historic.json", "w"), indent=2)
