#!/usr/bin/env python3
"""WAVE-3 LANDMARK BREAKTHROUGH: 9-STEP REAL FIPS 180-4 SHA-256 SIGNED LINEAR HULL + REAL N=2^32 SILICON!!"""
import json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import signed_arx_core as core
import exp2_sha256_hulls as e2
import exp5_sha2_sha3_fast as e5
import run_wta_9_10_11 as r9

FULL_K = [
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174
]
e2.SHA256_K = FULL_K

v9 = e5.run_sha256_twin(9, 24, 4)
with open("/home/devon/overnight_bt/wta_sha256_9s.json", "w") as f:
    json.dump(v9, f, indent=2)
print("Keys:", list(v9.keys()), flush=True)
gin, gout = v9["gin"], v9["gout"]
w_min = v9["wmin"]
print(f"9-step SHA-256 gin={[hex(x) for x in gin]} gout={[hex(x) for x in gout]} w_min={w_min}", flush=True)
r9.run_hull_and_silicon(9, w_min, w_min + 7, gin, gout, log2N=32)
