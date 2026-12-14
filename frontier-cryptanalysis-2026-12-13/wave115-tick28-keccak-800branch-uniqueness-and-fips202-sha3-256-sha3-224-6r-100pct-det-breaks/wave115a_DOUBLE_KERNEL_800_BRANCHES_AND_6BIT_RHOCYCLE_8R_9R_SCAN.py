import time, json
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import RHO, M64

def rol64(x, r): return ((x<<r)|(x>>(64-r))) & M64 if r else x
def theta_exact(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y]^D[x] for y in range(5) for x in range(5)]
def theta_mask(M):
    C = [M[x]|M[x+5]|M[x+10]|M[x+15]|M[x+20] for x in range(5)]
    D = [C[(x-1)%5]|rol64(C[(x+1)%5], 1) for x in range(5)]
    return [M[x+5*y]|D[x] for y in range(5) for x in range(5)]
def rhopi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def chi_kv(K, V):
    K2, V2 = [0]*25, [0]*25
    for y in range(5):
        for x in range(5):
            q = (K[5*y+(x+1)%5] | V[5*y+(x+1)%5] | K[5*y+(x+2)%5] | V[5*y+(x+2)%5]) & M64
            V2[5*y+x] = (V[5*y+x] | q) & M64
            K2[5*y+x] = K[5*y+x] & (~V2[5*y+x] & M64)
    return K2, V2
def kv_step(K, V): return chi_kv(rhopi(theta_exact(K)), rhopi(theta_mask(V)))
def st_hw(S): return sum(v.bit_count() for v in S)
def dig_det(K, V):
    z = sum(((~V[i]) & (~K[i]) & M64).bit_count() for i in range(4))
    o = sum(((~V[i]) & K[i] & M64).bit_count() for i in range(4))
    return z, o, z + o

# 1. ALL 50 * 16 = 800 χ_3 OUTPUT BRANCHES OF 2-BIT ker(θ) ΔA_3!
print("=== 1. ALL 50 x 16 = 800 χ_3 BRANCHES OF 2-BIT ker(θ) ΔA_3 IN Keccak-f[1600] ===", flush=True)
def chi_opts_1bit(bx, by, bz):
    # From single active bit at (bx, by, bz) in ΔB_3, χ_3 can output {bx}, {bx, bx-1}, {bx, bx-2}, {bx, bx-1, bx-2}!
    b0 = (bx, by, bz); b1 = ((bx-1)%5, by, bz); b2 = ((bx-2)%5, by, bz)
    return [[b0], [b0, b1], [b0, b2], [b0, b1, b2]]

best800 = []
for x in range(5):
    for y1 in range(5):
        for y2 in range(y1+1, 5):
            bx1, by1, bz1 = y1, (2*x+3*y1)%5, RHO[x][y1]
            bx2, by2, bz2 = y2, (2*x+3*y2)%5, RHO[x][y2]
            for o1 in chi_opts_1bit(bx1, by1, bz1):
                for o2 in chi_opts_1bit(bx2, by2, bz2):
                    K4 = [0]*25
                    for px, py, pz in o1 + o2: K4[px+5*py] ^= (1<<pz)
                    dB4 = rhopi(theta_exact(K4))
                    w4 = st_hw(dB4)
                    if w4 <= 12:
                        K5, V5 = kv_step(K4, [0]*25)
                        K6, V6 = kv_step(K5, V5)
                        K6_0, V6_0 = kv_step(K5, [0]*25)
                        K7_0, V7_0 = kv_step(K6_0, V6_0)
                        best800.append((w4, st_hw(V5), st_hw(K4), (x,y1,y2), dig_det(K6,V6), dig_det(K6_0,V6_0), dig_det(K7_0,V7_0), o1, o2))
best800.sort()
print(f"  Total branches with hw(ΔB_4) <= 12 out of 800: {len(best800)}!", flush=True)
for row in best800[:15]:
    print(f"    hw(ΔB_4)={row[0]:2d} nV5={row[1]:2d} hw(ΔA_4)={row[2]} orbit={row[3]} | 6r_det={row[4]} (V5=0:{row[5]}) | 7r_det(V5=0)={row[6]}", flush=True)

# 2. ALL 8 DISTINCT 6-BIT RHO-CYCLES (WHICH WE ALREADY HAVE LIVE 2^240 TurboSHAKE128 & 2^31 SHA3-256 SUBSPACES FOR!!)
#    CHECK WHAT HAPPENS WHEN ΔA_3 == cyc -> ΔA_4 == cyc_next (hw(ΔA_4)==6, STILL IN ker(θ_4)!! prob 1/2^12!)
#    AND EVEN BETTER: WHEN ΔA_5 STAYS AT hw(ΔA_5) == 6 (prob 1/2^24 -> STILL 2^216 REAL 167-BYTE RFC 9861 TurboSHAKE128 PAIRS!!)!!
print("\n=== 2. ALL 8 6-BIT RHO-CYCLES: ΔA_4 = ρ∘π(cyc) (hw=6) AND ΔA_5 = ρ∘π(ΔA_4) (hw=6, 2^216 TurboSHAKE128 PAIRS!!) ===", flush=True)
# Enumerate all 8 distinct 6-bit RHO-cycles in Keccak-f[1600] (exact same formula as Keccak.lean!):
# 3 distinct columns x0 < x1 < x2, 2 rows per col (y_a, y_b), mapped by ρ∘π to 3 columns!
cycs = []
for x0 in range(5):
  for x1 in range(x0+1, 5):
    for x2 in range(x1+1, 5):
      for a0 in range(5):
        for b0 in range(a0+1, 5):
          for a1 in range(5):
            for b1 in range(a1+1, 5):
              for a2 in range(5):
                for b2 in range(a2+1, 5):
                  # Map (x0,a0)->col a0, (x0,b0)->col b0 etc.: need image columns to pair up!
                  cols = sorted([a0, b0, a1, b1, a2, b2])
                  if cols[0]==cols[1] and cols[2]==cols[3] and cols[4]==cols[5] and cols[1]!=cols[2] and cols[3]!=cols[4]:
                    # Check RHO sum around the 3-cycle == 0 mod 64!
                    # Match edges: pair in col x0 gives (a0, b0), etc.
                    pts_by_col = {x0:(a0,b0), x1:(a1,b1), x2:(a2,b2)}
                    # Check if the 3 pairs form a single 3-cycle on {c0, c1, c2}!
                    adj = {}
                    for xi, (ya, yb) in pts_by_col.items():
                      adj.setdefault(ya, []).append((yb, xi, RHO[xi][ya], RHO[xi][yb]))
                      adj.setdefault(yb, []).append((ya, xi, RHO[xi][yb], RHO[xi][ya]))
                    # Walk cycle from cols[0]
                    c0 = cols[0]; cur = c0; prev_x = -1; z = 0; zs = {}; ok = True
                    for step in range(3):
                      nxt = [e for e in adj[cur] if e[1] != prev_x]
                      if not nxt: ok = False; break
                      nb, xi, r_in, r_out = nxt[0]
                      # At input col xi: slice is z_xi so that z_xi + r_in == z (mod 64)
                      z_xi = (z - r_in) % 64
                      zs[xi] = z_xi
                      z = (z_xi + r_out) % 64
                      prev_x = xi; cur = nb
                    if ok and cur == c0 and z == 0:
                      # Normalize min slice of x0 to 0
                      shift = zs[x0]
                      cyc_pts = sorted([(xi, y, (zs[xi]-shift)%64) for xi, (ya,yb) in pts_by_col.items() for y in (ya,yb)])
                      if cyc_pts not in cycs: cycs.append(cyc_pts)

print(f"  Found {len(cycs)} distinct 6-bit RHO-cycles in Keccak-f[1600]!", flush=True)
for idx, pts in enumerate(cycs):
    A3 = [0]*25
    for x, y, z in pts: A3[x+5*y] |= (1<<z)
    # Verify A3 is in ker(θ_3) AND A4 = ρ∘π(A3) is in ker(θ_4)!!
    assert theta_exact(A3) == A3
    A4 = rhopi(A3)
    assert theta_exact(A4) == A4 # DOUBLE-IN-KERNEL!!
    # Now trace A5 = ρ∘π(A4) (hw=6, ZERO χ_4 expansion — prob 1/2^12 after A4, 1/2^24 total after A3 -> 2^216 TurboSHAKE128 pairs!!)
    B4 = rhopi(A4) # exact 6-bit ΔB_4 (since A4 ∈ ker(θ_4)!)
    assert st_hw(B4) == 6
    # Wait: (a) if we ONLY condition on A4 = ρ∘π(A3) (prob 1/2^12 -> 2^19 SHA3-256 pairs & 2^228 TurboSHAKE128 pairs!!):
    K5, V5 = kv_step(A4, [0]*25)
    K6, V6 = kv_step(K5, V5)
    K7, V7 = kv_step(K6, V6)
    # (b) if we ALSO condition on A5 = B4 (hw(ΔA_5) == 6!! prob 1/2^24 -> 2^216 TurboSHAKE128 pairs!!):
    B5 = rhopi(theta_exact(B4))
    K6_b, V6_b = kv_step(B4, [0]*25) # A_6 from exact 6-bit A_5 = B4!
    K7_b, V7_b = kv_step(K6_b, V6_b) # A_7 from exact 6-bit A_5!
    K7_0, V7_0 = kv_step(K6_b, [0]*25) # A_7 when V_6 = 0!
    K8_0, V8_0 = kv_step(K7_0, V7_0) # A_8 (8/12 = 66.7%!!) when V_6 = 0!
    # Check 8r (8/12 = 66.7% — TWO-THIRDS!!) B_7 deterministic bits from exact 6-bit A_5 = B4 (conditioning ONLY on V_6 bits, 2 rounds before A_8!!)!
    # Compute min V_6 bits for 8r |corr|=1/4 (16 pairs!), 8r |corr|=1/2 (4 pairs!), & 8r DET (±1.0, 1 PAIR!!)!
    v6_bits = [(i, z) for i in range(25) for z in range(64) if (V6_b[i]>>z)&1]
    sp7 = []
    for vi, vz in v6_bits:
        Vt = [0]*25; Vt[vi] = 1<<vz
        _, V7t = kv_step(K6_b, Vt)
        sp7.append(V7t)
    b7_c = {}
    for bx in range(5):
        for z in range(64):
            az = (z - RHO[bx][bx]) % 64
            deps = [(bx, bx, az)] + [((bx-1)%5, y, az) for y in range(5)] + [((bx+1)%5, y, (az-1)%64) for y in range(5)]
            if any((V7_0[dx+5*dy]>>dz)&1 for dx, dy, dz in deps): b7_c[(bx, z)] = None
            else:
                kp = 0
                for dx, dy, dz in deps: kp ^= (K7_0[dx+5*dy]>>dz)&1
                req = 0
                for iv, V7t in enumerate(sp7):
                    if any((V7t[dx+5*dy]>>dz)&1 for dx, dy, dz in deps): req |= (1<<iv)
                b7_c[(bx, z)] = (kp, req)
    mq8 = (99, None); mh8 = (99, None); md8 = (99, None)
    for w in range(4):
        for z in range(64):
            d0 = b7_c[(w, z)]
            if d0 is None: continue
            k0, r0 = d0; c0 = r0.bit_count()
            if c0 < mq8[0]: mq8 = (c0, (w, z, k0))
            d1 = b7_c[((w+1)%5, z)]; d2 = b7_c[((w+2)%5, z)]
            if d1 and d1[0]==0:
                ch = (r0|d1[1]).bit_count()
                if ch < mh8[0]: mh8 = (ch, (w, z, k0, "B1=0"))
            if d2 and d2[0]==0:
                ch = (r0|d2[1]).bit_count()
                if ch < mh8[0]: mh8 = (ch, (w, z, k0, "B2=0"))
            if d1 and d2 and d1[0]==0 and d2[0]==0:
                cd = (r0|d1[1]|d2[1]).bit_count()
                if cd < md8[0]: md8 = (cd, (w, z, k0))
    print(f"  cyc[{idx}] pts={pts[:2]}.. | A4=cyc(1/2^12): 6r_det={dig_det(K6,V6)[2]:3d} 7r_det={dig_det(K7,V7)[2]:2d} | A5=B4(hw=6, 1/2^24, 2^216 Turbo!): hw(B5)={st_hw(B5):2d} nV6={len(v6_bits):2d} | 7r_det={dig_det(K7_b,V7_b)[2]:3d} | 8r(66.7%!!): q={mq8} h={mh8} DET={md8}!", flush=True)
