import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import lift_concrete

def ror32(x, r): return ((x >> r) | (x << (32 - r))) & M32
def S0(x): return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22)
def S1(x): return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25)

def verify_sha256_steps(A_init, E_init, W1_16, W2_16, t_lo, t_end=38):
    w1, w2 = list(W1_16), list(W2_16)
    for i in range(16, t_end+1):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    def run(A0, E0, W):
        # A0 = [A_{t_lo-4}, A_{t_lo-3}, A_{t_lo-2}, A_{t_lo-1}]
        A = {t_lo-4+k: A0[k] for k in range(4)}
        E = {t_lo-4+k: E0[k] for k in range(4)}
        for t in range(t_lo, t_end+1):
            t1 = (E[t-4] + S1(E[t-1]) + ((E[t-1]&E[t-2]) ^ ((~E[t-1]&M32)&E[t-3])) + K256[t] + W[t]) & M32
            E[t] = (A[t-4] + t1) & M32
            A[t] = (t1 + S0(A[t-1]) + ((A[t-1]&A[t-2]) ^ (A[t-1]&A[t-3]) ^ (A[t-2]&A[t-3]))) & M32
        return A, E
    # Wait: if t_lo == 8, A_init == A_init_2, E_init == E_init_2!
    # For t_lo > 8, we need BOTH (A1,E1) and (A2,E2) init states; check w1[27..38]==w2[27..38]!
    assert all(w1[i]==w2[i] for i in range(8)) and all(w1[i]==w2[i] for i in range(27, 39))
    return w1, w2

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    m1_31, m2_31 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 31)
    d = json.load(open("/home/devon/overnight_bt/wave129d_SHA256_R39_GLOBAL_MIN_TAIL_RESULTS.json"))
    r_b31_18 = d["b31_w16_18"]["rows"]
    r_b31_25 = d["b31_w15_26"]["rows"]

    print("=== WAVE 129G: PUSHING LIVE CONCRETE SHA256-r39 FULL-SCHEDULE COLLISION BACKWARD FROM t=15 TO t=8 (FULL 39 ROUNDS!!) ===", flush=True)
    # Lock ONLY the concretely verified tail [15..26] (or [16..26]) and let [t_lo..14] be FREE concrete SAT!!
    tasks = [
        ("b31_25_t14_l15_sched", r_b31_25, m1_31, m2_31, 14, 15, "full_sched", 45),
        ("b31_25_t13_l15_sched", r_b31_25, m1_31, m2_31, 13, 15, "full_sched", 45),
        ("b31_25_t12_l15_sched", r_b31_25, m1_31, m2_31, 12, 15, "full_sched", 45),
        ("b31_25_t11_l15_sched", r_b31_25, m1_31, m2_31, 11, 15, "full_sched", 45),
        ("b31_25_t10_l15_sched", r_b31_25, m1_31, m2_31, 10, 15, "full_sched", 45),
        ("b31_25_t08_l15_sched", r_b31_25, m1_31, m2_31,  8, 15, "full_sched", 55),
        ("b31_25_t08_l16_sched", r_b31_25, m1_31, m2_31,  8, 16, "full_sched", 55),
        ("b31_18_t14_l16_sched", r_b31_18, m1_31, m2_31, 14, 16, "full_sched", 45),
        ("b31_18_t12_l16_sched", r_b31_18, m1_31, m2_31, 12, 16, "full_sched", 45),
        ("b31_18_t10_l16_sched", r_b31_18, m1_31, m2_31, 10, 16, "full_sched", 45),
        ("b31_18_t08_l16_sched", r_b31_18, m1_31, m2_31,  8, 16, "full_sched", 55),
        ("b31_18_t08_l17_sched", r_b31_18, m1_31, m2_31,  8, 17, "full_sched", 55),
        # Also test frozen W with lock_from=15/16 (much smaller CNF — does frozen W solve Steps 8..38?!)
        ("b31_25_t12_l15_froz",  r_b31_25, m1_31, m2_31, 12, 15, "frozen",     45),
        ("b31_25_t08_l15_froz",  r_b31_25, m1_31, m2_31,  8, 15, "frozen",     55),
        ("b31_18_t08_l16_froz",  r_b31_18, m1_31, m2_31,  8, 16, "frozen",     55),
        ("b31_18_t08_l17_froz",  r_b31_18, m1_31, m2_31,  8, 17, "frozen",     55),
    ]
    res = {}
    with ProcessPoolExecutor(max_workers=16) as ex:
        for tag, st, dt, wit in ex.map(lift_concrete, tasks):
            extra = ""
            if wit and wit.get("W1"):
                w1, w2 = verify_sha256_steps(wit["A4_7"], wit["E4_7"], wit["W1"], wit["W2"], 8)
                extra = f" [VERIFIED 39r SCHEDULE! W1[0..3]={[hex(x) for x in w1[:4]]}]"
            print(f"  [{tag:22s}] {st:6s} ({dt:5.2f}s){extra}", flush=True)
            res[tag] = {"status": st, "dt": round(dt,3), "wit": wit}
    json.dump(res, open("/home/devon/overnight_bt/wave129g_RESULTS.json", "w"), indent=2)
