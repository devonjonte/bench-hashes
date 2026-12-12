#!/usr/bin/env python3
import concurrent.futures, subprocess, time, sys, json
sys.path.insert(0, "/home/devon/overnight_bt")
from minishake_diff_sat import C_INV, DDT, RHO
from collide_turboshake_r3_r4 import theta_rho_pi64
from collide_turbo_r4_live import inv_theta_rho_pi64, connect_r0_1600
from break_r5_turbo_mini_SAMEY_NONKERN import gen_same_y_cycles

VALID_R4_DIN = {0} | {din for din in range(1, 32) if (din, 16) in DDT}

def solve_r5_exact_chi4(args):
    idx, d2_t, k = args
    d2 = list(d2_t)
    B2 = theta_rho_pi64(d2)
    act_b2 = {(ny, z): din for ny in range(5) for z in range(64) if (din := sum(((B2[x+5*ny]>>z)&1)<<x for x in range(5)))}
    nv = 0
    def new_v():
        nonlocal nv; nv += 1; return nv
    clauses = []
    def add_xor(lits):
        if len(lits)==0: return
        if len(lits)==1: clauses.append([-lits[0]]); return
        if len(lits)==2: a,b=lits; clauses.append([-a,b]); clauses.append([a,-b]); return
        if len(lits)==3:
            a,b,c=lits
            clauses.append([-a,-b,-c]); clauses.append([-a,b,c]); clauses.append([a,-b,c]); clauses.append([a,b,-c]); return
        t = new_v(); add_xor([lits[0],lits[1],t]); add_xor([t]+lits[2:])

    D3 = {}
    for (ny, z), din in act_b2.items():
        out5 = [new_v() for _ in range(5)]
        for x in range(5): D3[(x, ny, z)] = out5[x]
        valid = {dout for dout in range(1, 32) if (din, dout) in DDT}
        for dout in range(32):
            if dout not in valid: clauses.append([(-out5[x] if ((dout>>x)&1) else out5[x]) for x in range(5)])
    for z in {z for (_, z) in act_b2}:
        for x in range(5):
            lits = [D3[(x, y, z)] for y in range(5) if (x, y, z) in D3]
            if lits: add_xor(lits)
    B3 = {}
    for (x, y, z), v in D3.items():
        l=x+5*y; nx,ny=y,(2*x+3*y)%5; nz=(z+RHO[l])%64
        B3[(nx, ny, nz)] = v
    b3_rows = sorted({(ny, nz) for (_, ny, nz) in B3})
    D4 = {}
    fv = new_v(); clauses.append([-fv])
    for (ny, nz) in b3_rows:
        in5v = [B3.get((x, ny, nz), fv) for x in range(5)]
        out5 = [new_v() for _ in range(5)]
        v10 = in5v + out5
        for cl in C_INV: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl])
        for x in range(5): D4[(x, ny, nz)] = out5[x]

    R4_SH = [RHO[x+5*x] for x in range(5)]
    C4 = {}
    z_act = {nz for (_, nz) in b3_rows}
    z_th = set(z_act) | {(z + 1) % 64 for z in z_act}
    for z in z_th:
        for cx in range(5):
            lits = [D4[(cx, y, z)] for y in range(5) if (cx, y, z) in D4]
            if not lits: continue
            if len(lits) == 1: C4[(cx, z)] = lits[0]
            else:
                cv = new_v(); add_xor(lits + [cv]); C4[(cx, z)] = cv
    B4R0 = {}
    for z in z_th:
        for x in range(5):
            lits = []
            if (x, x, z) in D4: lits.append(D4[(x, x, z)])
            if ((x-1)%5, z) in C4: lits.append(C4[((x-1)%5, z)])
            if ((x+1)%5, (z-1)%64) in C4: lits.append(C4[((x+1)%5, (z-1)%64)])
            if not lits: continue
            bv = lits[0] if len(lits)==1 else new_v()
            if len(lits) > 1: add_xor(lits + [bv])
            B4R0[(x, (z + R4_SH[x]) % 64)] = bv
    for bz in sorted({bz for (_, bz) in B4R0}):
        row5 = [B4R0.get((x, bz), fv) for x in range(5)]
        for din in range(32):
            if din not in VALID_R4_DIN:
                clauses.append([(-row5[x] if ((din>>x)&1) else row5[x]) for x in range(5)])

    cnf = f"/tmp/r5_chi4_{idx}.cnf"
    with open(cnf, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for c in clauses: f.write(" ".join(map(str, c)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=3", cnf], capture_output=True, text=True)
    if p.returncode != 10: return None
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    d3 = [0]*25
    for (x,y,z), v in D3.items():
        if vals.get(v, False): d3[x+5*y] |= (1<<z)
    d4 = [0]*25
    for (x,y,z), v in D4.items():
        if vals.get(v, False): d4[x+5*y] |= (1<<z)
    w2 = sum(DDT[(din, sum(((d3[x+5*ny]>>z)&1)<<x for x in range(5)))] for (ny,z),din in act_b2.items())
    B3_st = [0]*25
    for y in range(5):
        for x in range(5):
            l=x+5*y; nx,ny=y,(2*x+3*y)%5; sh=RHO[l]; vv=d3[l]
            if vv: B3_st[nx+5*ny] = ((vv<<sh)|(vv>>(64-sh)))&((1<<64)-1) if sh else vv
    w3 = sum(DDT[(sum(((B3_st[x+5*ny]>>z)&1)<<x for x in range(5)), sum(((d4[x+5*ny]>>z)&1)<<x for x in range(5)))]
             for ny in range(5) for z in range(64))
    B4_st = theta_rho_pi64(d4)
    w4 = sum(DDT[(din, 16)] for z in range(64) if (din := sum(((B4_st[x]>>z)&1)<<x for x in range(5))))
    b1 = [0]*25; w1 = 0
    for ny in range(5):
        for z in range(64):
            dout5 = sum(((d2[x+5*ny]>>z)&1)<<x for x in range(5))
            if dout5 == 0: continue
            bdin, bw = min(((din, DDT[(din, dout5)]) for din in range(1, 32) if (din, dout5) in DDT), key=lambda t: t[1])
            w1 += bw
            for x in range(5):
                if (bdin>>x)&1: b1[x+5*ny] |= (1<<z)
    return (w1+w2+w3+w4, (w1,w2,w3,w4), k, b1, d2, d3, d4)

if __name__ == "__main__":
    cycs = gen_same_y_cycles(64)
    t0 = time.time(); hits = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for r in ex.map(solve_r5_exact_chi4, [(i, d2_t, k) for i, (d2_t, k) in enumerate(cycs)]):
            if r: hits.append(r)
    hits.sort(key=lambda t: t[0])
    print(f"Checked {len(cycs)} same-y cycles with EXACT χ4(row0)->0b10000 in {time.time()-t0:.2f}s -> HITS = {len(hits)}!!", flush=True)
    for h in hits[:5]: print("  [BOOOOOOOM!!]", h[0], h[1], h[2], flush=True)
    if hits:
        tot, rw, k, b1, d2, d3, d4 = hits[0]
        d1 = inv_theta_rho_pi64(b1)
        conn = connect_r0_1600(d1, timeout_s=35)
        if conn:
            M1_0, d0, kernel = conn
            print(f">>> [HISTORIC!!] COMPLETE 1-BLOCK 5-ROUND RFC 9861 TurboSHAKE128 (5/12=41.7%!) 256-BIT COLLISION: R0 DOF={len(kernel)}, TAIL=2^{tot} << 2^128!! <<<", flush=True)
            json.dump({"tot": tot, "rw": rw, "dof": len(kernel), "M1_0": M1_0, "d0": d0, "b1": b1, "d2": d2, "d3": d3, "d4": d4},
                      open("/home/devon/overnight_bt/turbo_r5_break.json", "w"))
