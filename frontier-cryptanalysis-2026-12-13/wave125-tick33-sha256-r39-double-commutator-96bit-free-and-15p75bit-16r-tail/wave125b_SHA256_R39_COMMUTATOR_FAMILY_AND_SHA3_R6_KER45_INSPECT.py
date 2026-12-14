import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w

# === PART 1: EXACT CLOSED-FORM s1(s0(2^b)) == s0(s1(2^b)) COMMUTATOR CENSUS FOR SHA256-r39 (L=8, s=27, q=12)!! ===
print("=== [1] EXACT SHA-256 COMMUTATOR CENSUS: hw(s1(s0(2^b)) ^ s0(s1(2^b))) FOR ALL b IN [0..31] ===", flush=True)
comm_exact = []
comm_near = []
for b in range(32):
    x = 1 << b
    a = s1(s0(x)); c = s0(s1(x))
    diff = a ^ c
    hw_d = diff.bit_count()
    # Also compute total GF(2) Hamming weight of the 9-word R=39 schedule if diff == 0!
    w_s0 = s0(x).bit_count(); w_s1 = s1(x).bit_count(); w_s00 = s0(s0(x)).bit_count(); w_s10 = a.bit_count()
    tot = 4*1 + 2*w_s0 + w_s1 + w_s10 + w_s00
    print(f"  b={b:2d}: s1(s0)^s0(s1)=0x{diff:08x} (hw={hw_d}) | s0_hw={w_s0} s1_hw={w_s1} s1s0_hw={w_s10} s0s0_hw={w_s00} | 9-word_hw={tot:2d}", flush=True)
    if hw_d == 0: comm_exact.append((b, tot))
    elif hw_d <= 2: comm_near.append((b, hw_d, tot))
print(f"  EXACT GF(2) COMMUTING BITS (diff==0): {comm_exact}")
print(f"  NEAR-COMMUTING BITS (hw(diff)<=2):    {comm_near}")

# Lift EVERY exact-commuting AND near-commuting bit b (with modular carries allowed!) to a CONCRETE modular SHA256-r39 schedule!
def lift_r39_b_exact_or_modular(args):
    b, strict_xor, tmax = args
    R = 39; c = CNF()
    W1 = [c.vec() for _ in range(R)]; W2 = [c.vec() for _ in range(R)]
    for i in range(16, R):
        c.eqv(W1[i], c.add32(c.add32(c.s1v(W1[i-2]), W1[i-7]), c.add32(c.s0v(W1[i-15]), W1[i-16])))
        c.eqv(W2[i], c.add32(c.add32(c.s1v(W2[i-2]), W2[i-7]), c.add32(c.s0v(W2[i-15]), W2[i-16])))
    x = 1 << b
    # Fix exact 1-bit modular diffs on W[8], W[10], W[17], W[26], and ZERO outside {8,9,10,11,12,16,17,24,26}!
    # Notice: in modular arithmetic, W[16]=W[9], W[17]=W[10], W[33]=W[26]+W[17]==0 => ΔW[26] = -ΔW[10]!
    # And W[23]=W[16]+s0(W[8])==0, W[25]=s0(W[10])+W[9]==0 => Δs0(W[10]) = Δs0(W[8]) => ΔW[10] = ±2^b!
    # Try BOTH ΔW[8]=+2^b, ΔW[10]=-2^b, ΔW[26]=+2^b (P8-style signs!) AND exact GF(2) XOR mask if strict_xor!
    active = {8, 9, 10, 11, 12, 16, 17, 24, 26}
    for i in range(R):
        if i not in active: c.eqv(W1[i], W2[i])
    def fix_mod(idx, delta):
        dv = c.vec()
        for j in range(32): c.fix(dv[j], (delta >> j) & 1)
        c.eqv(W2[idx], c.add32(W1[idx], dv))
    if strict_xor:
        xm = {8: x, 9: s0(x), 10: x, 11: s1(s0(x)), 12: s1(x), 16: s0(x), 17: x, 24: s0(s0(x)), 26: x}
        for i, m in xm.items():
            for j in range(32):
                if (m >> j) & 1: c.add(W1[i][j], W2[i][j]); c.add(-W1[i][j], -W2[i][j])
                else: c.add(-W1[i][j], W2[i][j]); c.add(W1[i][j], -W2[i][j])
    else:
        # Modular signs (like P8: W[8]=+2^b, W[10]=-2^b, W[17]=-2^b, W[26]=+2^b; let W[9,11,12,16,24] use modular carries!)
        fix_mod(8, x); fix_mod(10, (-x)&M32); fix_mod(17, (-x)&M32); fix_mod(26, x)
        # Also constrain W[9] and W[12] to have small NAF (<= 4) so Kissat focuses on sparse modular lifts!
        c.at_most(c.signed_diff_bits(W1[9], W2[9]), 4)
        c.at_most(c.signed_diff_bits(W1[12], W2[12]), 4)
    fn = f"/tmp/w125b_r39_{b}_{'x' if strict_xor else 'm'}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        w1 = [rd(W1[i]) for i in range(R)]; w2 = [rd(W2[i]) for i in range(R)]
        for i in range(16, R):
            assert w1[i] == (s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32
            assert w2[i] == (s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32
        nz = [(i, naf_w((w2[i]-w1[i])&M32), f"0x{(w2[i]-w1[i])&M32:08x}") for i in range(R) if w1[i]!=w2[i]]
        return (b, strict_xor, "SAT!!", dt, sum(t[1] for t in nz), sum(t[1] for t in nz if t[0]>=16), nz, w1[:16], w2[:16])
    return (b, strict_xor, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None)

if __name__ == "__main__":
    print("\n=== [2] CONCRETE MODULAR LIFTS OF ALL 32 BIT POSITIONS b IN [0..31] FOR SHA256-r39 (L=8, s=27, q=12) ===", flush=True)
    tasks = [(b, True, 8) for b, _ in comm_exact] + [(b, False, 12) for b in range(32)]
    hits = []
    with ProcessPoolExecutor(max_workers=36) as ex:
        for res in ex.map(lift_r39_b_exact_or_modular, tasks):
            b, sx, st, dt, tnaf, enaf, nz, m1, m2 = res
            mode = "XOR" if sx else "MOD"
            if st == "SAT!!":
                print(f"  [b={b:2d} {mode}] SAT!! ({dt:5.2f}s) tot_naf={tnaf:2d} exp_naf={enaf:2d} | {[(i,n,h) for i,n,h in nz if i in (9,11,12,16,24,26)]}", flush=True)
                hits.append({"b": b, "mode": mode, "tot_naf": tnaf, "exp_naf": enaf, "nz": nz, "m1": m1, "m2": m2})
            elif st == "UNSAT":
                print(f"  [b={b:2d} {mode}] UNSAT ({dt:5.2f}s)", flush=True)
    print(f"  TOTAL CONCRETE SHA256-r39 9-WORD SPARSE SCHEDULES FOUND: {len(hits)}!!", flush=True)
    if hits:
        hits.sort(key=lambda h: (h["tot_naf"], h["exp_naf"]))
        print(f"  GLOBAL LOWEST-NAF SHA256-r39 SCHEDULE: b={hits[0]['b']} ({hits[0]['mode']}), tot_naf={hits[0]['tot_naf']}, exp_naf={hits[0]['exp_naf']} -> {hits[0]['nz']}", flush=True)
    json.dump(hits, open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json", "w"), indent=2)
