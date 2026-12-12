#!/usr/bin/env python3
import subprocess, time, json, sys
sys.path.insert(0, "/home/devon/overnight_bt")
from minishake_diff_sat import C_INV, C_GE3, C_EQ4, RHO
from minishake_r3_exact_sat import add_sinz, chi5
from collide_turboshake_r3_r4 import kp1600, theta_rho_pi64, M64, rotl64

def fast_r0_subspace_1600(d0, d1):
    B0_d = theta_rho_pi64(d0)
    row_specs = []
    for ny in range(5):
        for z in range(64):
            din  = sum(((B0_d[x+5*ny]>>z)&1)<<x for x in range(5))
            dout = sum(((d1[x+5*ny]>>z)&1)<<x for x in range(5))
            if din == 0: continue
            sols = [x for x in range(32) if (chi5(x) ^ chi5(x ^ din)) == dout]
            piv5 = {}
            for m5 in range(1, 32):
                vs = {bin(m5 & x).count('1') & 1 for x in sols}
                if len(vs) == 1:
                    mm = m5
                    while mm:
                        b = mm.bit_length()-1
                        if b in piv5: mm ^= piv5[b]
                        else: piv5[b] = mm; row_specs.append((ny, z, m5)); break
    t0 = time.time()
    eq_by_bit = {}
    for ei, (ny, z, m5) in enumerate(row_specs):
        for x in range(5):
            if (m5 >> x) & 1: eq_by_bit.setdefault((x, ny, z), []).append(ei)
    pivs = {}; kernel = []
    for j in range(1336):
        col_lane = j // 64; bit_z = j % 64; cx = col_lane % 5; cy = col_lane // 5
        eq_m = 0
        def hit(x, y, z):
            nonlocal eq_m
            idx = x + 5*y; nx, ny = y, (2*x+3*y)%5; nz = (z + RHO[idx]) & 63
            for ei in eq_by_bit.get((nx, ny, nz), ()): eq_m ^= (1 << ei)
        hit(cx, cy, bit_z)
        for y in range(5):
            hit((cx+1)%5, y, bit_z); hit((cx+4)%5, y, (bit_z+1)&63)
        vm = 1 << j
        while eq_m:
            b = eq_m.bit_length() - 1
            if b in pivs: pm, pv = pivs[b]; eq_m ^= pm; vm ^= pv
            else: pivs[b] = (eq_m, vm); break
        else:
            kernel.append(vm)
    print(f"  [FAST 1336-BIT R0 KERNEL in {time.time()-t0:.2f}s!!] eqs={len(row_specs)}, rank={len(pivs)}/1336 => TOTAL FREE DOF = {len(kernel)}!!", flush=True)
    return kernel

def inv_theta_rho_pi64(B):
    A2 = [0]*25
    for y in range(5):
        for x in range(5):
            idx = x + 5*y; nx, ny = y, (2*x + 3*y) % 5; sh = RHO[idx]
            A2[idx] = rotl64(B[nx + 5*ny], (64 - sh) & 63)
    C_out = [A2[x]^A2[x+5]^A2[x+10]^A2[x+15]^A2[x+20] for x in range(5)]
    if not hasattr(inv_theta_rho_pi64, "inv_rows"):
        cols = []
        for j in range(320):
            ci = [0]*5; ci[j//64] = 1 << (j%64)
            co = [ci[x] ^ ci[(x+4)%5] ^ rotl64(ci[(x+1)%5], 1) for x in range(5)]
            cols.append(sum(co[x] << (64*x) for x in range(5)))
        pivs = {}
        rows = [(sum((1<<c) for c in range(320) if (cols[c]>>r)&1), 1<<r) for r in range(320)]
        for m, rhs in rows:
            while m:
                b = m.bit_length()-1
                if b in pivs: pm, pr = pivs[b]; m ^= pm; rhs ^= pr
                else: pivs[b] = (m, rhs); break
        for b in sorted(pivs.keys()):
            pm, pr = pivs[b]
            for b2 in list(pivs.keys()):
                if b2 > b and ((pivs[b2][0]>>b)&1): pivs[b2] = (pivs[b2][0]^pm, pivs[b2][1]^pr)
        inv_theta_rho_pi64.inv_rows = [pivs[i][1] for i in range(320)]
    co_int = sum(C_out[x] << (64*x) for x in range(5))
    ci_int = sum((1<<i) for i in range(320) if bin(inv_theta_rho_pi64.inv_rows[i] & co_int).count('1') & 1)
    C_in = [(ci_int >> (64*x)) & M64 for x in range(5)]
    D = [C_in[(x+4)%5] ^ rotl64(C_in[(x+1)%5], 1) for x in range(5)]
    A1 = [A2[i] ^ D[i%5] for i in range(25)]
    assert theta_rho_pi64(A1) == B
    return A1

def find_3r_tail_1600(max_w, timeout_s=30):
    w_bits = 64; nv = 0
    def new_v():
        nonlocal nv; nv += 1; return nv
    clauses = []
    def add_xor(lits):
        if len(lits) == 2: a,b=lits; clauses.append([-a,b]); clauses.append([a,-b]); return
        if len(lits) == 3:
            a,b,c=lits
            clauses.append([-a,-b,-c]); clauses.append([-a,b,c]); clauses.append([a,-b,c]); clauses.append([a,b,-c])
            return
        t = new_v(); add_xor([lits[0], lits[1], t]); add_xor([t] + lits[2:])

    B1 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    A2 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    B2 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    A3 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    clauses.append([B1[x][y][0] for x in range(5) for y in range(5)])
    for A in (A2, A3):
        for x in range(5):
            for z in range(w_bits): add_xor([A[x][0][z],A[x][1][z],A[x][2][z],A[x][3][z],A[x][4][z]])
    for y in range(5):
        for x in range(5):
            if (2*x + 3*y) % 5 == 0:
                for z in range(w_bits): clauses.append([-A3[x][y][z]])
    for y in range(5):
        for x in range(5):
            idx = x + 5*y; nx, ny = y, (2*x+3*y)%5; sh = RHO[idx]
            for z in range(w_bits): add_xor([A2[x][y][z], B2[nx][ny][(z+sh)&63]])
    w_lits = []
    for Br, Ar1 in [(B1, A2), (B2, A3)]:
        for ny in range(5):
            for z in range(w_bits):
                in5=[Br[x][ny][z] for x in range(5)]; out5=[Ar1[x][ny][z] for x in range(5)]; v10=in5+out5
                for cl in C_INV: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl])
                a0=new_v(); a1=new_v(); a2=new_v()
                for v in in5: clauses.append([-v, a0])
                for cl in C_GE3: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl]+[a1])
                for cl in C_EQ4: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl]+[a2])
                w_lits.extend([a0, a0, a1, a2])
    add_sinz(clauses, new_v, w_lits, max_w)
    cnf = f"/tmp/turbo_r4_2rcore_w{max_w}.cnf"
    with open(cnf, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for cl in clauses: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={timeout_s}", cnf], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10:
        print(f"  TurboSHAKE128 4R tail w<={max_w}: rc={p.returncode} ({dt:.2f}s)", flush=True)
        return None
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    def get_st(arr): return [sum((1<<z) for z in range(64) if vals[arr[i%5][i//5][z]]) for i in range(25)]
    b1 = get_st(B1); d2 = get_st(A2); d3 = get_st(A3)
    d1 = inv_theta_rho_pi64(b1)
    print(f"  [BOOOOM!! SAT TurboSHAKE128 4R TAIL!!] w<={max_w} in {dt:.2f}s! B1={sum(bin(w).count('1') for w in b1)}b, Δ2={sum(bin(w).count('1') for w in d2)}b, Δ3={sum(bin(w).count('1') for w in d3)}b (R3 cost=0 -> 320-bit match!)", flush=True)
    return d1

def connect_r0_1600(d1, timeout_s=30):
    w_bits = 64; nv = 0
    def new_v():
        nonlocal nv; nv += 1; return nv
    clauses = []
    def add_xor(lits):
        if len(lits) == 2: a,b=lits; clauses.append([-a,b]); clauses.append([a,-b]); return
        if len(lits) == 3:
            a,b,c=lits
            clauses.append([-a,-b,-c]); clauses.append([-a,b,c]); clauses.append([a,-b,c]); clauses.append([a,b,-c])
            return
        t = new_v(); add_xor([lits[0], lits[1], t]); add_xor([t] + lits[2:])
    def add_and(a, b, out): clauses.append([-out, a]); clauses.append([-out, b]); clauses.append([-a, -b, out])
    vA0 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    vB0 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    dA0 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    dB0 = [[[new_v() for z in range(w_bits)] for y in range(5)] for x in range(5)]
    for y in range(5):
        for x in range(5):
            idx = x + 5*y
            for z in range(w_bits):
                if idx >= 21: clauses.append([-vA0[x][y][z]]); clauses.append([-dA0[x][y][z]])
                elif idx == 20 and z >= 56:
                    bit = (0x9F >> (z - 56)) & 1
                    clauses.append([vA0[x][y][z] if bit else -vA0[x][y][z]]); clauses.append([-dA0[x][y][z]])
    for A_arr, B_arr in [(vA0, vB0), (dA0, dB0)]:
        C = [[new_v() for z in range(w_bits)] for x in range(5)]
        D = [[new_v() for z in range(w_bits)] for x in range(5)]
        for x in range(5):
            for z in range(w_bits): add_xor([A_arr[x][0][z],A_arr[x][1][z],A_arr[x][2][z],A_arr[x][3][z],A_arr[x][4][z],C[x][z]])
        for x in range(5):
            for z in range(w_bits): add_xor([C[(x+4)%5][z],C[(x+1)%5][(z-1)%w_bits],D[x][z]])
        for y in range(5):
            for x in range(5):
                idx=x+5*y; nx, ny = y, (2*x+3*y)%5; sh = RHO[idx]
                for z in range(w_bits): add_xor([A_arr[x][y][z], D[x][z], B_arr[nx][ny][(z+sh)&63]])
    for ny in range(5):
        for z in range(w_bits):
            for x in range(5):
                x1=(x+1)%5; x2=(x+2)%5; t1=new_v(); t2=new_v(); t3=new_v()
                add_and(-vB0[x1][ny][z], dB0[x2][ny][z], t1)
                add_and( dB0[x1][ny][z], vB0[x2][ny][z], t2)
                add_and( dB0[x1][ny][z], dB0[x2][ny][z], t3)
                target = (d1[x+5*ny] >> z) & 1
                add_xor([(-dB0[x][ny][z] if target else dB0[x][ny][z]), t1, t2, t3])
    cnf = "/tmp/turbo_r4_r0conn.cnf"
    with open(cnf, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for cl in clauses: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={timeout_s}", cnf], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10:
        print(f"  R0 connector 1600: rc={p.returncode} ({dt:.2f}s)"); return None
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    def get_st(arr): return [sum((1<<z) for z in range(64) if vals[arr[i%5][i//5][z]]) for i in range(25)]
    M1 = get_st(vA0); d0 = get_st(dA0)
    o1 = kp1600(M1, 1, 12); o2 = kp1600([M1[i]^d0[i] for i in range(25)], 1, 12)
    assert [o1[i]^o2[i] for i in range(25)] == d1
    print(f"  [100% EXACT R0 CONNECTOR 1600 SOLVED in {dt:.2f}s!!]", flush=True)
    kernel = fast_r0_subspace_1600(d0, d1)
    return M1, d0, kernel

if __name__=="__main__":
  d1 = None
  for w in [24, 20, 16]:
      res = find_3r_tail_1600(w, timeout_s=30)
      if res is not None: d1 = res; break
  if d1 is not None:
      M1_0, d0, kernel = connect_r0_1600(d1, timeout_s=30)
      basis = kernel[:min(64, len(kernel))]
      def to21(v): return [(v >> (64*i)) & M64 for i in range(21)]
      with open("/home/devon/overnight_bt/turbo_r4_subspace.h", "w") as f:
          f.write(f"static const int DOF = {len(basis)};\n")
          f.write("static const uint64_t M1_0[21] = {" + ",".join(f"{x}ULL" for x in M1_0[:21]) + "};\n")
          f.write("static const uint64_t D0[21] = {" + ",".join(f"{x}ULL" for x in d0[:21]) + "};\n")
          f.write(f"static const uint64_t BASIS[{len(basis)}][21] = {{\n")
          for b in basis: f.write("  {" + ",".join(f"{x}ULL" for x in to21(b)) + "},\n")
          f.write("};\n")
      print(f"Wrote /home/devon/overnight_bt/turbo_r4_subspace.h (DOF={len(kernel)} total, 64 exported)!", flush=True)
