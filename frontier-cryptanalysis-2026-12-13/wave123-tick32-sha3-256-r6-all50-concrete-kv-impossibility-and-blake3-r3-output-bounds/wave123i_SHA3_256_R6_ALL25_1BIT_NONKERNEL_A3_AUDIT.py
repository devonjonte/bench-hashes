import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64
from wave123d_SHA3_256_R6_BACKWARD_FROM_KER45_W16_AND_FAST_3R_CHAIN import L_fwd

def solve_1bit_a3_to_r6(args):
    # Test EVERY ONE of the 25 single-bit ΔA_3 = {(x, y, 0)} (hw(A3)=1 -> hw(B3)=11, W3=22!!):
    # Can ΔB_3 = L_3(e_{x,y,0}) reach ΔA_6[0..3] == 0 via chi_3 -> L_4 -> chi_4 -> L_5 -> chi_5 with W4+W5 <= max_w45 (or ker(theta) A4)?
    x0, y0, ker_a4, max_w45, tmax = args
    tag = f"b1_{x0}_{y0}_{'k4' if ker_a4 else 'free'}_{'Winf' if max_w45 is None else f'W{max_w45}'}"
    c = KCNF()
    A3_val = [[0]*5 for _ in range(5)]; A3_val[x0][y0] = 1
    B3_val = L_fwd(A3_val)
    w3 = sum(W_DX[sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    zero_var = c.new(); c.add(-zero_var)
    A4 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            dx = sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))
            if dx == 0: continue
            dyv = [c.new() for _ in range(5)]
            for x in range(5): A4[x][y][z] = dyv[x]
            for dy in range(32):
                if DDT[dx][dy] == 0:
                    c.add(*[(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
    def xor_const(xs):
        nz = [v for v in xs if v != zero_var]
        if not nz: return zero_var
        return c.xor_list(nz)
    C4 = [[xor_const([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    if ker_a4:
        for x in range(5):
            for z in range(64):
                if C4[x][z] != zero_var: c.add(-C4[x][z])
        B4 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
                for z in range(64): B4[nx][ny][(z + sh) % 64] = A4[x][y][z]
    else:
        D4 = [[xor_const([C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
        B4 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
                for z in range(64): B4[nx][ny][(z + sh) % 64] = xor_const([A4[x][y][z], D4[x][z]])
    A5 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    wlits = []
    for y in range(5):
        for z in range(64):
            dxv = [B4[x][y][z] for x in range(5)]
            if all(v == zero_var for v in dxv): continue
            dyv = [c.new() for _ in range(5)]
            for x in range(5): A5[x][y][z] = dyv[x]
            wlits.extend(c.chi5_ddt_and_weight(dxv, dyv))
    C5 = [[xor_const([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D5 = [[xor_const([C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
    B5_row0 = [[zero_var]*64 for _ in range(5)]
    for x in range(5):
        sh = RHO[x][x]
        for z in range(64): B5_row0[x][(z + sh) % 64] = xor_const([A5[x][x][z], D5[x][z]])
    for z in range(64):
        dxv = [B5_row0[x][z] for x in range(5)]
        if all(v == zero_var for v in dxv): continue
        wlits.extend(c.row0_digest_zero_and_weight(dxv))
    if max_w45 is not None:
        c.at_most_k(wlits, max_w45)
    fn = f"/tmp/w123i_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a4, b4, a5 = rd(A4), rd(B4), rd(A5)
        b5r0 = [sum(((1 if B5_row0[x][z] in vals else 0)<<z) for z in range(64)) for x in range(5)]
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5r0[x]>>z)&1)<<x) for x in range(5))] for z in range(64))
        return (tag, "SAT!!", dt, w3, w4, w5, sum(b4[x][y].bit_count() for x in range(5) for y in range(5)))
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, w3, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 123I: EXHAUSTIVE ALL 25/25 1-BIT ΔA_3 (hw(A3)=1 -> hw(B3)=11, W3=22) FOR 6-ROUND SHA3-256 FULL COLLISION ===", flush=True)
    # Test BOTH: (a) ker_a4=True (can 1-bit A3 collapse to ker(theta) A4 -> R5?!), AND (b) free A4 with W4+W5 <= 84 (tot <= 106 < 107!!)!
    tasks = [(x, y, True, None, 10) for x in range(5) for y in range(5)] + \
            [(x, y, False, 84, 15) for x in range(5) for y in range(5)]
    n_k4_u = n_k4_s = n_f_u = n_f_s = n_f_to = 0
    with ProcessPoolExecutor(max_workers=50) as ex:
        for res in ex.map(solve_1bit_a3_to_r6, tasks):
            tag, st, dt, w3, w4, w5, hb4 = res
            if "_k4_" in tag:
                if st == "UNSAT": n_k4_u += 1
                elif st == "SAT!!": n_k4_s += 1; print(f"  [K4 SAT!!] {tag} ({dt:.2f}s) W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4}", flush=True)
                else: print(f"  [K4 TO] {tag}", flush=True)
            else:
                if st == "UNSAT": n_f_u += 1
                elif st == "SAT!!": n_f_s += 1; print(f"  [FREE SAT!!] {tag} ({dt:.2f}s) W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4}", flush=True)
                else: n_f_to += 1; print(f"  [FREE TO] {tag} ({dt:.2f}s)", flush=True)
    print(f"  SUMMARY: ker(theta) A4: {n_k4_u}/25 UNSAT, {n_k4_s}/25 SAT | free A4 (W3+W4+W5<=106): {n_f_u}/25 UNSAT, {n_f_s}/25 SAT, {n_f_to}/25 TO!!", flush=True)
