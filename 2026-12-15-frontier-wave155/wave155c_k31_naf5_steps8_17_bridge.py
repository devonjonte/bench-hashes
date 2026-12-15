import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha2_naf_schedule_sat import _sha2_consts, sigma_lin

_, K256 = _sha2_consts(32)
M32 = 0xFFFFFFFF

def run_bridge(task):
    """Concrete-pair SHA-256 Steps [t_start..17] connecting ΔS[t_start-1]==0 to K_31-NAF5 or K_31-MAX ΔS[17]!
       With exact b=31 schedule differences on W[8..17]:
         dW[8]=0x80000000, dW[9]=s0(W_8^H)-s0(W_8) (or free!), dW[10]=0x80000000,
         dW[11]=FREE (or s0(W_11) sign class), dW[12]=FREE, dW[13..15]=0,
         dW[16]=0xf0ffe000 (forced by b=31 W[16]=s1(W14)+W9+s0(W1)+W0!), dW[17]=0x80000000."""
    tag, target_name, t_start, lock_dw9, lock_dw11_12, tlim = task
    c = CNF()
    W1 = {t: c.vec(32) for t in range(t_start, 18)}
    W2 = {t: c.vec(32) for t in range(t_start, 18)}
    s0v = lambda x: sigma_lin(c, x, 7, 18, 3)
    # Fixed schedule differences from b=31 K_31-NAF5:
    if 8 >= t_start:
        c.eq_vec(W2[8], c.add_const(W1[8], 0x80000000))
    if 9 >= t_start:
        if lock_dw9 == "exact_s0_w8":
            # Exact SHA-256 schedule coupling ΔW[9] = s0(W2[8]) - s0(W1[8])? No, W[9] is FREE in 1-block (W[0..15] are input message words!),
            # Wait: W[0..15] ARE independent message words!! Only W[16..38] are expanded!!
            # For b=31 K_31-NAF5, ΔW[16] = ΔW[9] (since ΔW[14]=ΔW[1]=ΔW[0]=0!), so ΔW[9] MUST equal 0xf0ffe000!
            c.eq_vec(W2[9], c.add_const(W1[9], 0xf0ffe000))
        elif lock_dw9 == "free":
            pass
    if 10 >= t_start:
        c.eq_vec(W2[10], c.add_const(W1[10], 0x80000000))
    if 11 >= t_start and lock_dw11_12 == "k31_exact":
        # From K_31-NAF5: ΔW[11] = 0xebfc3958, ΔW[12] = 0x00205000 (or leave ΔW[11..12] constrained ONLY by ΔW[24..27]!)
        c.eq_vec(W2[11], c.add_const(W1[11], 0xebfc3958))
        c.eq_vec(W2[12], c.add_const(W1[12], 0x00205000))
    elif 11 >= t_start and lock_dw11_12 == "s0_w11_exact":
        # Even more general: W[11] & W[12] FREE except W[11]^H - W[11] = -s0(W_11)? Wait:
        # In b=31 schedule: W[16..38] ONLY fixes:
        #   ΔW[13]=ΔW[14]=ΔW[15]=0, ΔW[9]=ΔW[16]=0xf0ffe000, ΔW[10]=ΔW[17]=0x80000000,
        #   ΔW[11] = ΔW[24] - Δs0(W[11])? Wait: W[26] = s1(W[24])+W[19]+s0(W[11])+W[10] -> Δs0(W[11]) + ΔW[10] = ΔW[26] = 0x80000000 -> Δs0(W[11]) = 0?!
        #   NO: ΔW[10]=0x80000000, ΔW[26]=0x80000000 -> Δs1(W[24]) + Δs0(W[11]) = 0 -> ΔW[11] is ONLY constrained by Δs0(W[11]) = -Δs1(W[24])!
        #   Keeping ΔW[11], ΔW[12] FREE tests the NECESSARY condition first!
        pass
    for t in (13, 14, 15):
        if t >= t_start: c.eq_vec(W1[t], W2[t])
    c.eq_vec(W2[16], c.add_const(W1[16], 0xf0ffe000))
    c.eq_vec(W2[17], c.add_const(W1[17], 0x80000000))

    # State diffs at t_start - 1 == 0!
    Ax = {t: c.vec(32) for t in range(t_start - 4, 18)}
    Ex = {t: c.vec(32) for t in range(t_start - 4, 18)}
    Ay = {t: (Ax[t] if t < t_start else c.vec(32)) for t in range(t_start - 4, 18)}
    Ey = {t: (Ex[t] if t < t_start else c.vec(32)) for t in range(t_start - 4, 18)}
    # Target ΔS[17] (A14..A17, E14..E17):
    if target_name == "K31_NAF5":
        dA_tgt = {14: 0, 15: 0, 16: 0, 17: 0x80000000}
        dE_tgt = {14: 0, 15: 0, 16: 0x01000000, 17: 0x00084801}
    elif target_name == "K31_MAX":
        dA_tgt = {14: 0, 15: 0, 16: 0x80000000, 17: 0}
        dE_tgt = {14: 0, 15: 0, 16: 0x01000000, 17: 0x00084801}
    for t in (14, 15, 16, 17):
        if dA_tgt[t] == 0: c.eq_vec(Ay[t], Ax[t])
        else: c.eq_vec(Ay[t], c.add_const(Ax[t], dA_tgt[t]))
        if dE_tgt[t] == 0: c.eq_vec(Ey[t], Ex[t])
        else: c.eq_vec(Ey[t], c.add_const(Ex[t], dE_tgt[t]))

    for t in range(t_start, 18):
        kt = K256[t]
        for Vx, Vy, Wt in [(Ax, Ex, W1[t]), (Ay, Ey, W2[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, kt)))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    t0 = time.time()
    st = solve_and_certify(c, f"SHA256-r39 {tag}", tlim=tlim)
    dt = time.time() - t0
    return {"tag": tag, "target": target_name, "t_start": t_start, "status": st, "sec": round(dt, 2)}

if __name__ == "__main__":
    tasks = [
        # Control: Steps 10..17 MUST be SAT in <0.2s!
        ("NAF5_s10_17_free1112",  "K31_NAF5", 10, "free",        "free",      30),
        ("NAF5_s10_17_exact1112", "K31_NAF5", 10, "free",        "k31_exact", 30),
        ("MAX_s10_17_free1112",   "K31_MAX",  10, "free",        "free",      30),
        ("MAX_s10_17_exact1112",  "K31_MAX",  10, "free",        "k31_exact", 30),
        # Step 9..17 bridge!
        ("NAF5_s9_17_free9_1112", "K31_NAF5",  9, "free",        "free",      90),
        ("NAF5_s9_17_dw9_free11", "K31_NAF5",  9, "exact_s0_w8", "free",      90),
        ("NAF5_s9_17_dw9_ex1112", "K31_NAF5",  9, "exact_s0_w8", "k31_exact", 90),
        ("MAX_s9_17_free9_1112",  "K31_MAX",   9, "free",        "free",      90),
        ("MAX_s9_17_dw9_free11",  "K31_MAX",   9, "exact_s0_w8", "free",      90),
        # Full Step 8..17 bridge (ΔS[7]==0 -> ΔS[17])!!
        ("NAF5_s8_17_dw9_free11", "K31_NAF5",  8, "exact_s0_w8", "free",     120),
        ("MAX_s8_17_dw9_free11",  "K31_MAX",   8, "exact_s0_w8", "free",     120),
    ]
    with ProcessPoolExecutor(max_workers=11) as ex:
        out = list(ex.map(run_bridge, tasks))
    json.dump(out, open("wave155c_RESULTS.json", "w"), indent=2)
    for r in out: print(" ", r, flush=True)
    print("WAVE155C_DONE", flush=True)
