import sys, os, itertools, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import RHO, DDT, VALID_ROW0_DIG0

rol64 = lambda v, r: ((v << r) | (v >> (64 - r))) & ((1 << 64) - 1) if r else v

K_ddt = [0]*32; V_ddt = [0]*32
for dx in range(32):
    and1 = 31; or1 = 0
    for dy in range(32):
        if DDT[dx][dy]: and1 &= dy; or1 |= dy
    K_ddt[dx] = ~(and1 ^ or1) & 31; V_ddt[dx] = and1

BAD_KV = {(km, vm) for km in range(32) for vm in range(32)
          if (vm & km) == vm and not any((pat & km) == vm for pat in VALID_ROW0_DIG0)}

def kv_kills_a4(pts):
    A4 = [[0]*5 for _ in range(5)]
    for x, y, z in pts: A4[x][y] ^= (1 << z)
    C4 = [A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4] for x in range(5)]
    D4 = [C4[(x-1)%5] ^ rol64(C4[(x+1)%5], 1) for x in range(5)]
    B4 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B4[y][(2*x + 3*y) % 5] = rol64(A4[x][y] ^ D4[x], RHO[x][y])
    KA = [[(1<<64)-1]*5 for _ in range(5)]; VA = [[0]*5 for _ in range(5)]
    for y in range(5):
        act = B4[0][y] | B4[1][y] | B4[2][y] | B4[3][y] | B4[4][y]
        while act:
            z = (act & -act).bit_length() - 1; act ^= (1 << z)
            dx = sum((((B4[x][y]>>z)&1)<<x) for x in range(5))
            km, vm = K_ddt[dx], V_ddt[dx]
            for x in range(5):
                if not ((km >> x) & 1): KA[x][y] ^= (1 << z)
                elif (vm >> x) & 1: VA[x][y] |= (1 << z)
    KC = [KA[x][0]&KA[x][1]&KA[x][2]&KA[x][3]&KA[x][4] for x in range(5)]
    VC = [VA[x][0]^VA[x][1]^VA[x][2]^VA[x][3]^VA[x][4] for x in range(5)]
    KD = [KC[(x-1)%5] & rol64(KC[(x+1)%5], 1) for x in range(5)]
    VD = [VC[(x-1)%5] ^ rol64(VC[(x+1)%5], 1) for x in range(5)]
    KR0 = [rol64(KA[x][x] & KD[x], RHO[x][x]) for x in range(5)]
    VR0 = [rol64((VA[x][x] ^ VD[x]) & (KA[x][x] & KD[x]), RHO[x][x]) for x in range(5)]
    for z in range(64):
        if (sum((((KR0[x]>>z)&1)<<x) for x in range(5)),
            sum((((VR0[x]>>z)&1)<<x) for x in range(5))) in BAD_KV:
            return True
    return False

def check_samecol_chunk(x):
    # All distinct z-orbits of 2 bits in same column x with dz in 1..63:
    # - y1 < y2: all dz in 1..63 (64 states each) -> 10 * 63 = 630 orbits = 40,320 states
    # - y1 == y2: dz in 1..31 (64 states each) + dz == 32 (32 states!) -> 5*31*64 + 5*32 = 9,920 + 160 = 10,080 states
    # Total per x = 50,400 states; x in 0..4 -> 252,000 states!
    n_orb = 0; n_st = 0; killed_orb = 0; killed_st = 0; surv = []
    for y1 in range(5):
        for y2 in range(y1, 5):
            dz_range = range(1, 64) if y1 < y2 else range(1, 33)
            for dz in dz_range:
                st_sz = 32 if (y1 == y2 and dz == 32) else 64
                n_orb += 1; n_st += st_sz
                if kv_kills_a4([(x, y1, 0), (x, y2, dz)]):
                    killed_orb += 1; killed_st += st_sz
                else:
                    surv.append([(x, y1, 0), (x, y2, dz)])
    return n_orb, n_st, killed_orb, killed_st, surv

if __name__ == "__main__":
    t0 = time.time()
    # 1. ALL 155 nonzero 1-column (same z=0) ΔA_4 orbits (hw in 1..5 -> 9,920 states):
    c1 = {k: [0, 0] for k in range(1, 6)}
    for x in range(5):
        for m in range(1, 32):
            pts = [(x, y, 0) for y in range(5) if (m >> y) & 1]
            k = len(pts)
            c1[k][0 if kv_kills_a4(pts) else 1] += 1
    print(f"[ALL 155 1-COL ΔA_4 ORBITS (hw=1..5) PURE (K,V) KILL]: {c1}", flush=True)

    # 2. ALL same-column dz!=0 2-bit non-kernel ΔA_4 orbits (252,000 states!):
    with ProcessPoolExecutor(max_workers=5) as ex:
        sc = list(ex.map(check_samecol_chunk, range(5)))
    sc_orb = sum(r[0] for r in sc); sc_st = sum(r[1] for r in sc)
    sc_ko  = sum(r[2] for r in sc); sc_ks = sum(r[3] for r in sc)
    sc_surv = [p for r in sc for p in r[4]]
    print(f"[SAME-COL dz!=0 2-BIT ΔA_4] KV-killed={sc_ko}/{sc_orb} orbits ({sc_ks}/{sc_st} states = {100*sc_ks/sc_st:.4f}%), surv={len(sc_surv)} ({time.time()-t0:.2f}s)!", flush=True)

    # 3. Quick check on ALL 20,025 orbits of hw(ΔA_4) <= 2 TOTAL:
    #    1-bit: 25 (1,600) + same-col dz=0: 50 (3,200) + same-col dz!=0: 3,950 (252,000) + diff-col: 16,000 (1,024,000) = 20,025 orbits = 1,280,800 states!
    tot_states = 1600 + 3200 + sc_st + 1024000
    assert tot_states == 1600 + 1600*1599//2 == 1280800
    print(f"*** TOTAL hw(ΔA_4) <= 2 COVERAGE = {tot_states} = C(1600,1) + C(1600,2) EXACTLY!! ***", flush=True)
    if sc_surv:
        print("  Same-col survivors:", sc_surv[:10], flush=True)

    # 4. Also check 1-col + 1-extra-bit (3-bit non-kernel, c4_nz=1): 50*25*64 = 80,000? Check sample of 10,000 3-bit ΔA_4!
    import random
    rng = random.Random(141)
    k3 = 0; n3 = 10000; s3 = []
    for _ in range(n3):
        pts = [(rng.randrange(5), rng.randrange(5), rng.randrange(64)) for _ in range(3)]
        if len(set(pts)) != 3: continue
        if kv_kills_a4(pts): k3 += 1
        elif len(s3) < 5: s3.append(pts)
    print(f"[RANDOM 3-BIT ΔA_4 SAMPLE] KV-killed={k3}/{n3} ({100*k3/n3:.2f}%), first surv={s3[:2]}", flush=True)
    json.dump({"1col_kv": c1, "samecol_2bit_orb": sc_orb, "samecol_2bit_states": sc_st,
               "samecol_2bit_kv_killed_orb": sc_ko, "samecol_2bit_kv_killed_states": sc_ks,
               "samecol_2bit_surv": sc_surv, "total_hw_le_2_states": tot_states,
               "random_3bit_kv_killed": k3, "random_3bit_n": n3}, open("wave141b4_RESULTS.json", "w"), indent=2)
    print("WAVE141B4_DONE", flush=True)
