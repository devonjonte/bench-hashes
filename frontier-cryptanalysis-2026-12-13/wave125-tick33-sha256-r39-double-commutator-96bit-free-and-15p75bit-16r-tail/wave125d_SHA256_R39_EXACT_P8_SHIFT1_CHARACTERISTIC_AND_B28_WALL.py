import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125a_SHA256_R40_JOINT_TAIL_LC_AND_R39_32SHIFT_SWEEP import add_sha256_steps

def ror32(x, r): return ((x>>r)|(x<<(32-r)))&M32
def S0(x): return ror32(x,2)^ror32(x,13)^ror32(x,22)
def S1(x): return ror32(x,6)^ror32(x,11)^ror32(x,25)
def ch(x,y,z): return (x&y)^((~x&M32)&z)
def maj(x,y,z): return (x&y)^(x&z)^(y&z)

# 1. Print P8's EXACT 38-round differential characteristic (Steps 7..25) by checking its concrete collision!
# Wait: recall P8's M1, M2 from our local archive — let's run the standard IV + CV1? Actually let's solve Steps 17..26
# on our b=29, 30, 31 R=39 schedules allowing ΔE[13..16] & ΔA[13..16] to be SMALL-NAF (free entering Step 17, OR Steps 18..26
# with ΔA[18..26] == 0!!)!
# WAIT A SECOND!! IN P8 (38r), AT STEPS 17..25 (WHICH IS STEPS 18..26 IN 39r!!):
#   ΔA[17..25] == 0 (ALL NINE A's ZERO!!), AND ONLY ΔE[17..21] ARE NONZERO (ΔE[22..25] == 0!!)!
#   CHECK THAT FOR SHA256-r39 (STEPS 18..26, ΔW[18..23]=0, ΔW[24]=d24, ΔW[25]=0, ΔW[26]=d26):
#   Set ΔA[14..26] == 0 (ENTIRE A-REGISTER QUIET FROM STEP 14 TO STEP 26!!),
#   and let ΔE[14..17] be FREE (entering Step 18), and require ΔE[23..26] == 0 (FULL COLLISION AT STEP 26 -> 39 ROUNDS!!)!
def test_r39_a_quiet_18_26(args):
    b, d16, d17, d24, d26, n_a_quiet_start, tmax = args
    c = CNF()
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v
    W1 = {}; W2 = {}
    for t in range(16, 27):
        W1[t] = c.vec()
        dv = d16 if t == 16 else (d17 if t == 17 else (d24 if t == 24 else (d26 if t == 26 else 0)))
        W2[t] = c.add32(W1[t], const32(dv)) if dv else W1[t]
    Ax, Ay, Ex, Ey = add_sha256_steps(c, W1, W2, 16, 26, zero_in=False, zero_out=True)
    # Require ΔA[n_a_quiet_start .. 26] == 0 (A quiet from step n_a_quiet_start through collision at 26!)
    for i in range(n_a_quiet_start, 27): c.eqv(Ax[i], Ay[i])
    # Bound total NAF of ΔE[16..22] to get the SPARSEST (highest-probability!) SHA256-r39 tail!
    e_lits = []
    for i in range(16, 23): e_lits.extend(c.signed_diff_bits(Ex[i], Ey[i]))
    c.at_most(e_lits, 24)
    fn = f"/tmp/w125d_r39_b{b}_aq{n_a_quiet_start}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(12, 27) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(12, 27) if rd(Ex[i])!=rd(Ey[i])]
        return (b, n_a_quiet_start, "SAT!!", dt, sum(x[1] for x in dE if x[0]>=16), dA, dE)
    return (b, n_a_quiet_start, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None)

# 2. Check WHY b=28 XOR was UNSAT in 0.25s — check ALL 4 commuting bits b in {28, 29, 30, 31} with drat-trim on b=28!
def check_b28_reason():
    b = 28; x = 1 << b
    # Check signs in W[23], W[25], W[31], W[32], W[33]!
    # Remember: W[16] = W[9], W[17] = W[10], W[18] = s1(W[16]) + W[11] = 0, W[19] = s1(W[17]) + W[12] = 0!
    # Look at the actual XOR values for b=28 vs b=29:
    for bb in (28, 29, 30, 31):
        xx = 1 << bb
        print(f"  b={bb}: x=0x{xx:08x} s0=0x{s0(xx):08x} s1=0x{s1(xx):08x} s0s0=0x{s0(s0(xx)):08x} s1s0=0x{s1(s0(xx)):08x}", flush=True)
        # Check bit collisions in s0(s0(x)) and s1(s0(x))!
        # Wait: in modular arithmetic with ZERO carry bleed (exact XOR mask), Δ(s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16]) = 0
        # requires EVERY bit position where two summands have XOR=1 to cancel in signed addition!
        # Check W[24] = s1(W[22]) + W[17] + s0(W[9]) + W[8]!!
        #   WAIT A SECOND!! LOOK AT W[24]!!
        #   W[24] HAS *THREE* NONZERO SUMMANDS: W[17] (= x), s0(W[9]) (= s0(s0(x))), AND W[8] (= x)!!
        #   SO W[8] + W[17] MUST CANCEL (= 0, i.e., ΔW[8] = -ΔW[17]!) SO THAT W[24] = s0(s0(x))!!
        #   AND CHECK W[26] = s1(W[24]) + W[19] + s0(W[11]) + W[10]!!
        #   W[26] HAS *THREE* NONZERO SUMMANDS: s1(W[24]), s0(W[11]), W[10]!!
        #   CHECK s1(s0(s0(x))) ^ s0(s1(s0(x))) FOR b = 28, 29, 30, 31!!
        c26 = s1(s0(s0(xx))) ^ s0(s1(s0(xx)))
        print(f"        W[26] commutator s1(s0(s0(2^{bb}))) ^ s0(s1(s0(2^{bb}))) = 0x{c26:08x} (hw={c26.bit_count()})!!", flush=True)

if __name__ == "__main__":
    print("=== [1] WHY b=28 WAS UNSAT & b=29,30,31 WERE SAT: THE DOUBLE-COMMUTATOR LAW AT W[26]!! ===", flush=True)
    check_b28_reason()

    print("\n=== [2] CONCRETE SHA256-r39 STEPS 16..26 A-QUIET CLOSURE ON b=29, 30, 31 ===", flush=True)
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    tasks = []
    for h in r39_fam:
        dm = {i: int(hx, 16) for i, _, hx in h["nz"]}
        for aq in (16, 17, 18, 19):
            tasks.append((h["b"], dm[16], dm[17], dm[24], dm[26], aq, 20))
    hits = []
    with ProcessPoolExecutor(max_workers=12) as ex:
        for res in ex.map(test_r39_a_quiet_18_26, tasks):
            b, aq, st, dt, enaf, dA, dE = res
            print(f"  [r39 b={b} A_quiet>={aq}] {st:6s} ({dt:5.2f}s)" + (f" sum_NAF(E16..22)={enaf}\n    dA={dA}\n    dE={dE}" if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits.append({"b": b, "aq": aq, "e_naf": enaf, "dA": dA, "dE": dE})
    json.dump(hits, open("/home/devon/overnight_bt/wave125d_SHA256_R39_CLOSURE_HITS.json", "w"), indent=2)
