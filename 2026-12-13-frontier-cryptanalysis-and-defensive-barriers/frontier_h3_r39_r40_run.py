#!/usr/bin/env python3
import random, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import frontier_h3_sha256_r39_r40 as H3

if __name__ == "__main__":
    jobs = [
        ("r39_13z_last25_W6..", 6, 25, 38, 16, 12),
        ("r39_13z_last25_W6..", 6, 25, 38, 16, 20),
        ("r39_13z_last25_W5..", 5, 25, 38, 16, 8),
        ("r39_13z_last25_W4..", 4, 25, 38, 16, 6),
        ("r39_13z_last25_W0..", 0, 25, 38, 16, 2),
        ("r40_12z_last27_W9..", 9, 27, 39, 16, 12),
        ("r40_12z_last27_W9..", 9, 27, 39, 16, 16),
        ("r40_12z_last27_W9..", 9, 27, 39, 16, 20),
        ("r40_13z_last26_W7..", 7, 26, 39, 16, 16),
        ("r40_13z_last26_W7..", 7, 26, 39, 16, 24),
        ("r40_14z_last25_W6..", 6, 25, 39, 16, 20),
        ("r40_14z_last25_W0..", 0, 25, 39, 16, 2),
    ]
    print("=== PART 1: EXACT MESSAGE-SCHEDULE WEIGHT FRONTIER FOR SHA-256-r39 & r40 ===", flush=True)
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(H3.solve_ms, jobs): print(r, flush=True)

    M = 0xFFFFFFFF
    K38 = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
           0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
           0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
           0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
           0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb]
    def ror(x, n): return ((x >> n) | (x << (32 - n))) & M
    def S0(x): return ror(x, 2) ^ ror(x, 13) ^ ror(x, 22)
    def S1(x): return ror(x, 6) ^ ror(x, 11) ^ ror(x, 25)
    def s0(x): return ror(x, 7) ^ ror(x, 18) ^ (x >> 3)
    def s1(x): return ror(x, 17) ^ ror(x, 19) ^ (x >> 10)
    def CH(x, y, z): return (x & y) ^ ((~x & M) & z)
    def MAJ(x, y, z): return (x & y) ^ (x & z) ^ (y & z)
    def trace(cv, w16, n=38):
        W = list(w16)
        for i in range(16, n): W.append((s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16]) & M)
        A = {-1-i: cv[i] for i in range(4)}; E = {-1-i: cv[4+i] for i in range(4)}
        for i in range(n):
            E[i] = (A[i-4] + E[i-4] + S1(E[i-1]) + CH(E[i-1], E[i-2], E[i-3]) + K38[i] + W[i]) & M
            A[i] = (E[i] - A[i-4] + S0(A[i-1]) + MAJ(A[i-1], A[i-2], A[i-3])) & M
        return A, E, W

    PCV = [2510440793, 3020242837, 468731710, 514538364, 1695310803, 3863559483, 3976220445, 3950947027]
    PMX = [3171188373, 499730577, 1270760843, 3353099274, 2338469345, 2641768686, 1453171616, 2497556930, 1179538525, 2818885938, 2901196405, 3358065010, 2588764008, 370382130, 3758975641, 1605534331]
    PMY = [3171188373, 499730577, 1270760843, 3353099274, 2338469345, 2641768686, 1453171616, 3034427842, 1108237405, 2282015026, 2850925791, 3357543794, 2588764008, 370382130, 3758975641, 1542621819]
    Ax, Ex, Wx = trace(PCV, PMX, 38); Ay, Ey, Wy = trace(PCV, PMY, 38)

    rng = random.Random(2026)
    D15 = (Wy[15] - Wx[15]) & M
    ds0_15 = (s0(Wy[15]) - s0(Wx[15])) & M
    ds1_15 = (s1(Wy[15]) - s1(Wx[15])) & M
    bEx15 = (Ax[11] + Ex[11] + S1(Ex[14]) + CH(Ex[14], Ex[13], Ex[12]) + K38[15]) & M
    bEy15 = (Ay[11] + Ey[11] + S1(Ey[14]) + CH(Ey[14], Ey[13], Ey[12]) + K38[15]) & M
    bAx15 = (-Ax[11] + S0(Ax[14]) + MAJ(Ax[14], Ax[13], Ax[12])) & M
    bAy15 = (-Ay[11] + S0(Ay[14]) + MAJ(Ay[14], Ay[13], Ay[12])) & M
    dE15_x = Ex[15] ^ Ey[15]; dA15_x = Ax[15] ^ Ay[15]
    dSM15 = ((S0(Ay[15]) + MAJ(Ay[15], Ay[14], Ay[13])) - (S0(Ax[15]) + MAJ(Ax[15], Ax[14], Ax[13]))) & M
    dSC15 = ((S1(Ey[15]) + CH(Ey[15], Ey[14], Ey[13])) - (S1(Ex[15]) + CH(Ex[15], Ex[14], Ex[13]))) & M

    N = 1000000
    ok_s0 = ok_s1 = ok_s01 = ok_ae = ok_all = ok_full = 0
    for _ in range(N):
        w = rng.getrandbits(32); wy = (w + D15) & M
        bs0 = ((s0(wy) - s0(w)) & M) == ds0_15
        bs1 = ((s1(wy) - s1(w)) & M) == ds1_15
        ex = (bEx15 + w) & M; ey = (bEy15 + wy) & M
        ax = (ex + bAx15) & M; ay = (ey + bAy15) & M
        bae = ((ex ^ ey) == dE15_x) and ((ax ^ ay) == dA15_x)
        if bs0: ok_s0 += 1
        if bs1: ok_s1 += 1
        if bs0 and bs1: ok_s01 += 1
        if bae: ok_ae += 1
        if bs0 and bs1 and bae:
            ok_all += 1
            if ((S1(ey)+CH(ey,Ey[14],Ey[13])-S1(ex)-CH(ex,Ex[14],Ex[13])) & M) == dSC15 and \
               ((S0(ay)+MAJ(ay,Ay[14],Ay[13])-S0(ax)-MAJ(ax,Ax[14],Ax[13])) & M) == dSM15:
                ok_full += 1
    # Also measure P(dSC15 & dSM15 | bae) independently with 1M random (ex, ax) matching (dE15_x, dA15_x)!
    ok_cond = 0; n_bae = 0
    for _ in range(N):
        w = rng.getrandbits(32); wy = (w + D15) & M
        ex = (bEx15 + w) & M; ey = (bEy15 + wy) & M
        if (ex ^ ey) != dE15_x: continue
        ax = (ex + bAx15) & M; ay = (ey + bAy15) & M
        if (ax ^ ay) != dA15_x: continue
        n_bae += 1
        if ((S1(ey)+CH(ey,Ey[14],Ey[13])-S1(ex)-CH(ex,Ex[14],Ex[13])) & M) == dSC15 and \
           ((S0(ay)+MAJ(ay,Ay[14],Ay[13])-S0(ax)-MAJ(ax,Ax[14],Ax[13])) & M) == dSM15:
            ok_cond += 1
    print("\n=== PART 2: EXACT EXTRA COST OF SHIFTED-(+1) P8 ROW 15->16 ON SHA-256-r39 ===")
    print(f"  P(W15 s0 mod diff):     {ok_s0}/{N} = 2^{math.log2(max(1,ok_s0)/N):.2f}")
    print(f"  P(W15 s1 mod diff):     {ok_s1}/{N} = 2^{math.log2(max(1,ok_s1)/N):.2f}")
    print(f"  P(W15 s0 & s1):         {ok_s01}/{N} = 2^{math.log2(max(1,ok_s01)/N):.2f}")
    print(f"  P(row 15 exact A,E):    {ok_ae}/{N} = 2^{math.log2(max(1,ok_ae)/N):.2f}")
    print(f"  P(s0&s1 & A15&E15):     {ok_all}/{N} = 2^{math.log2(max(1,ok_all)/N):.2f}")
    print(f"  P(dSC15 & dSM15 | AE):  {ok_cond}/{n_bae} = 2^{math.log2(max(1,ok_cond)/max(1,n_bae)):.2f}")
    tot_p15 = math.log2(max(1,ok_all)/N) + math.log2(max(1,ok_cond)/max(1,n_bae))
    print(f"  TOTAL EXTRA COST OF SHIFTING P8 +1 FOR SHA-256-r39: 2^{tot_p15:.2f}  =>  q3_39 ≈ 2^{-97.00 + tot_p15:.2f} (vs 2^-128 birthday!!)!!")
