#!/usr/bin/env python3
import json
from wave69a_SLINCS_SHA3_NON_COCOL_CHI0_INDEP_SET import build_conflict_graph
from wave69b_EXACT_ALPHA_AND_LIVE_5R_6R_SHA3_BREAK import solve_mis_k
from wave69c2_VERIFIED_EXACT_CENSUS import causal_check_deg1

# (a) 58-bit lane (2,0): α = 29
c58 = [(2,0,z) for z in range(58)]
st, dt, w58i = solve_mis_k(58, build_conflict_graph(c58, 64), 29, "ex58", 10)
assert st == "SAT"
w58 = [c58[i] for i in w58i]
causal_check_deg1(w58, 64)
print(f"58b lane (2,0): α=29 bits={sorted(z for _,_,z in w58)}", flush=True)

# (b) 16B (1,0)+(4,0): push upward from 41 to see exact max α!
c14 = [(1,0,z) for z in range(64)] + [(4,0,z) for z in range(64)]
e14 = build_conflict_graph(c14, 64)
best_14 = (0, [])
for k in (41, 44, 48, 52, 56, 60, 64):
    st, dt, wi = solve_mis_k(128, e14, k, f"ex14_k{k}", 8)
    print(f"  [(1,0),(4,0)] k={k}: {st} ({dt:.2f}s)", flush=True)
    if st == "SAT": best_14 = (k, [c14[i] for i in wi])
    else: break
causal_check_deg1(best_14[1], 64)
print(f"16B (1,0)+(4,0): verified α>={best_14[0]}! l1={sorted(z for x,_,z in best_14[1] if x==1)[:20]} l4={sorted(z for x,_,z in best_14[1] if x==4)[:20]}", flush=True)

# (c) MiniSHAKE128 (w=32) 16B 4-lane [1,2,3,4]: α>=18
cf8 = [(x,0,z) for x in (1,2,3,4) for z in range(32)]
st, dt, wf8i = solve_mis_k(128, build_conflict_graph(cf8, 32), 18, "exf8", 10)
assert st == "SAT"
wf8 = [cf8[i] for i in wf8i]
causal_check_deg1(wf8, 32)
print(f"MiniSHAKE128 16B [1,2,3,4]: verified α>=18! coords={wf8}", flush=True)

# Print C++ arrays directly!
with open("/tmp/wave69d_wits.h", "w") as f:
    def emit(name, arr):
        f.write(f"static const int {name}_N = {len(arr)};\n")
        f.write(f"static const int {name}_X[] = {{" + ",".join(str(x) for x,_,_ in arr) + "};\n")
        f.write(f"static const int {name}_Y[] = {{" + ",".join(str(y) for _,y,_ in arr) + "};\n")
        f.write(f"static const int {name}_Z[] = {{" + ",".join(str(z) for _,_,z in arr) + "};\n")
    emit("W58", w58)
    emit("W14", best_14[1])
    emit("WF8", wf8)
print("Wrote /tmp/wave69d_wits.h!", flush=True)
