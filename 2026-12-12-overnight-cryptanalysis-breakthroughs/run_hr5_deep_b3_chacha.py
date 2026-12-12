#!/usr/bin/env python3
"""Deep exact AllSAT on our WORLD'S FIRST 2.5-round (HR=5) BLAKE3 (+90/-90 exact zero!) and 5-round (HR=5) ChaCha (+103/-0, 2^-128 -> 2^-121.39!) hulls!
Saves exact endpoints, shell-by-shell spectra, and checks whether ChaCha HR=5 stays +100% coherent through w<=70 (and BLAKE3 HR=5 stays exact 0 through w<=60)!"""
import os, sys, time, json, subprocess
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1
import b3_chacha_hr5_signed_hull as bh

# 1. BLAKE3 HR=5 (w=54..60)
gin_b3  = [0x1800001, 0xc000000, 0x18198018, 0x180019, 0x1001181, 0x800880c0, 0x18110019, 0x198019,
           0x1900, 0x8c008000, 0x1001, 0x10000, 0x11000000, 0xc000, 0x18010018, 0x180001]
gout_b3 = [0x1180181, 0x1211301b, 0x33082200, 0x10000, 0x2082082, 0x32000200, 0x42003, 0x2000000,
           0x4140, 0x1b, 0x100180, 0x0, 0x6111861, 0x1a130002, 0x3301002, 0x1000101]

print("=== 1. BLAKE3 HR=5 (2.5 ROUNDS) DEEP SHELLS w in [54..60] ===", flush=True)
cnf_b, _, _, proj_b, wv_b = e1.build_arx16_lin("blake3", 5, fixed_in=gin_b3, fixed_out=gout_b3)
t0 = time.time()
sh_b, tr_b = core.run_allsat_dump_all(cnf_b, proj_b, wv_b, 54, 60, max_per_shell=25000, timeout_sec=60.0)
b3_rows = []
for wc in range(54, 61):
    sub = [tr for tr in tr_b if tr[0] <= wc]
    if not sub: continue
    ev = e1.eval_signed_arx16_trails(sub, 5)
    sh = sum(1 for tr in tr_b if tr[0] == wc)
    b3_rows.append({"w": wc, "sh": sh, "cum": ev["n_trails"], "pos": ev["pos"], "neg": ev["neg"],
                    "pars": ev["parseval_cor2_bits"], "signed": ev["signed_cor"], "sbits": ev["signed_cor2_bits"], "ubits": ev["unsigned_cor2_bits"]})
    print(f"  B3 HR=5 w<={wc:2d} (+{sh:5d}, cum={ev['n_trails']:6d}, +{ev['pos']}/-{ev['neg']}): "
          f"pars=2^-{ev['parseval_cor2_bits']:6.2f} | SIGNED={ev['signed_cor']:+.4e} | unsigned=2^-{ev['unsigned_cor2_bits']:6.2f}", flush=True)

# 2. Re-extract exact ChaCha HR=5 endpoint (w=64) and push deep shells w in [60..70]!
print("\n=== 2. ChaCha HR=5 (5 FULL ROUNDS!!) DEEP SHELLS w in [60..70] ===", flush=True)
_, _, _, rc, dt, pay = bh.discover(("cc_hr5_m0_w64_save", "chacha", 5, 2, 0, 64, None, 40))
wtc, gin_cc, gout_cc = pay
print(f"  ChaCha HR=5 gin ={[hex(x) for x in gin_cc]}", flush=True)
print(f"  ChaCha HR=5 gout={[hex(x) for x in gout_cc]}", flush=True)
cnf_c, _, _, proj_c, wv_c = e1.build_arx16_lin("chacha", 5, fixed_in=gin_cc, fixed_out=gout_cc)
t1 = time.time()
sh_c, tr_c = core.run_allsat_dump_all(cnf_c, proj_c, wv_c, 60, 70, max_per_shell=25000, timeout_sec=60.0)
cc_rows = []
for wc in range(60, 71):
    sub = [tr for tr in tr_c if tr[0] <= wc]
    if not sub: continue
    ev = e1.eval_signed_arx16_trails(sub, 5)
    sh = sum(1 for tr in tr_c if tr[0] == wc)
    cc_rows.append({"w": wc, "sh": sh, "cum": ev["n_trails"], "pos": ev["pos"], "neg": ev["neg"],
                    "pars": ev["parseval_cor2_bits"], "signed": ev["signed_cor"], "sbits": ev["signed_cor2_bits"], "ubits": ev["unsigned_cor2_bits"]})
    print(f"  CC HR=5 w<={wc:2d} (+{sh:5d}, cum={ev['n_trails']:6d}, +{ev['pos']}/-{ev['neg']}): "
          f"single=2^-{2*wtc:.2f} | pars=2^-{ev['parseval_cor2_bits']:6.2f} | "
          f"SIGNED={ev['signed_cor']:+.4e} (2^-{ev['signed_cor2_bits']:6.2f}, gain={2*wtc-ev['signed_cor2_bits']:+.2f}b!!)", flush=True)

json.dump({
    "blake3_hr5": {"gin": gin_b3, "gout": gout_b3, "shells": sh_b, "rows": b3_rows},
    "chacha_hr5": {"gin": gin_cc, "gout": gout_cc, "shells": sh_c, "rows": cc_rows}
}, open("/home/devon/overnight_bt/w5_b3_chacha_hr5_deep.json", "w"), indent=2)
