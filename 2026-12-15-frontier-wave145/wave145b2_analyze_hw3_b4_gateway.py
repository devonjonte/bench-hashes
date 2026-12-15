import sys, os, json, time
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha3_w_inf_auditor import RHO, DDT, VALID_ROW0_DIG0, W_DX, ROW0_W, encode_linear_layer, encode_chi5_weight, encode_row0_weight
from sha3_bilinear_connector import theta_inv, pi_rho_inv

pts = [(1, 1, 0), (4, 1, 30), (4, 4, 24)]
B4_val = [[0]*5 for _ in range(5)]
for x, y, z in pts: B4_val[x][y] |= (1 << z)
A3_val = theta_inv(pi_rho_inv(B4_val))
hw_a3 = sum(A3_val[x][y].bit_count() for x in range(5) for y in range(5))
print(f"=== BRAND-NEW hw(ΔB_4)=3 GATEWAY {pts} ===", flush=True)
print(f"  hw(ΔA_3 = L_3^-1(ΔB_4)) = {hw_a3} bits (W_3 = 6 bits!)", flush=True)

# Check ALL 4^3 = 64 exact chi_3(ΔB_4) outputs ΔA_4: which ones are 2r W=inf SAT, and what is min W_3+W_4+W_5?!
opts = []
for (x, y, z) in pts:
    dx = 1 << x
    opts.append([(x, y, z, dy) for dy in range(32) if DDT[dx][dy] > 0])

sat_a4s = []
for o0 in opts[0]:
    for o1 in opts[1]:
        for o2 in opts[2]:
            A4_val = [[0]*5 for _ in range(5)]
            for (_, y, z, dy) in (o0, o1, o2):
                for x in range(5):
                    if (dy >> x) & 1: A4_val[x][y] ^= (1 << z)
            hw_a4 = sum(A4_val[x][y].bit_count() for x in range(5) for y in range(5))
            # Push through L_4 -> B5_val!
            C4 = [A4_val[x][0]^A4_val[x][1]^A4_val[x][2]^A4_val[x][3]^A4_val[x][4] for x in range(5)]
            rol64 = lambda v, r: ((v<<r)|(v>>(64-r))) & ((1<<64)-1) if r else v
            D4 = [C4[(x-1)%5] ^ rol64(C4[(x+1)%5], 1) for x in range(5)]
            B5_val = [[0]*5 for _ in range(5)]
            for x in range(5):
                for y in range(5): B5_val[y][(2*x+3*y)%5] = rol64(A4_val[x][y] ^ D4[x], RHO[x][y])
            hw_b5 = sum(B5_val[x][y].bit_count() for x in range(5) for y in range(5))
            w4 = sum(W_DX[sum((((B5_val[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
            # Check exact W=inf + min W_5 via Kissat!
            c = CNF()
            A5 = [[[c.F]*64 for _ in range(5)] for _ in range(5)]
            for y in range(5):
                for z in range(64):
                    dx = sum((((B5_val[x][y]>>z)&1)<<x) for x in range(5))
                    if dx == 0: continue
                    dyv = [c.new() for _ in range(5)]
                    for x in range(5): A5[x][y][z] = dyv[x]
                    for dy in range(32):
                        if DDT[dx][dy] == 0:
                            c.add([(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
            B6 = encode_linear_layer(c, A5)
            wlits_r5 = []
            for z in range(64):
                row = [B6[x][0][z] for x in range(5)]
                if all(v == c.F for v in row): continue
                wlits_r5.extend(encode_row0_weight(c, row))
            st, vals, _ = solve_and_certify(c, "chk", tlim=10, return_model=True, quiet=True)
            if st == "SAT":
                # Compute exact W_5 of this solution, AND find minimum W_5!
                w5_got = sum(1 for l in wlits_r5 if l in vals)
                # Binary search exact min W_5!
                lo, hi = 0, w5_got
                while lo < hi:
                    mid = (lo + hi) // 2
                    c2 = CNF()
                    A5_2 = [[[c2.F]*64 for _ in range(5)] for _ in range(5)]
                    for y in range(5):
                        for z in range(64):
                            dx = sum((((B5_val[x][y]>>z)&1)<<x) for x in range(5))
                            if dx == 0: continue
                            dyv = [c2.new() for _ in range(5)]
                            for x in range(5): A5_2[x][y][z] = dyv[x]
                            for dy in range(32):
                                if DDT[dx][dy] == 0:
                                    c2.add([(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
                    B6_2 = encode_linear_layer(c2, A5_2)
                    wl2 = []
                    for z in range(64):
                        row = [B6_2[x][0][z] for x in range(5)]
                        if all(v == c2.F for v in row): continue
                        wl2.extend(encode_row0_weight(c2, row))
                    c2.at_most_k(wl2, mid)
                    st2 = solve_and_certify(c2, "minw5", tlim=10, quiet=True)
                    if st2 == "SAT": hi = mid
                    else: lo = mid + 1
                tot_w = 6 + w4 + lo
                rec = {"dy": [o0[3], o1[3], o2[3]], "hw_A4": hw_a4, "hw_B5": hw_b5,
                       "W_3": 6, "W_4": w4, "min_W_5": lo, "min_W_345": tot_w}
                sat_a4s.append(rec)
                print(f"  >>> SAT ΔA_4 branch! dy={rec['dy']} hw(A4)={hw_a4} hw(B5)={hw_b5} | W_3=6 + W_4={w4} + min_W_5={lo} = {tot_w}!!", flush=True)

print(f"\nTOTAL SAT ΔA_4 branches of [(1,1,0),(4,1,30),(4,4,24)]: {len(sat_a4s)} / 64!", flush=True)
if sat_a4s:
    sat_a4s.sort(key=lambda r: r["min_W_345"])
    print(f"BEST 3-ROUND TRAIL WEIGHT: {sat_a4s[0]}", flush=True)
json.dump({"pts": pts, "hw_A3": hw_a3, "sat_branches": sat_a4s}, open("wave145b2_HW3_B4_ANALYSIS.json", "w"), indent=2)
