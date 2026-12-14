import time, subprocess

# Quick check: how did wave95 do D1 fast? (Check if wave95*.c exists)
import glob
print("wave95 C files:", glob.glob("/home/devon/overnight_bt/wave95*"), flush=True)

# Fix wave103j:
# 1) Keep fast D1 probe (max_nodes=8000 on D1+Maj5) AND check s0_64 parity / bottom-bit fast reject,
#    AND expand ALL w4 (up to 16384, max_nodes=3000000) when n4>0!
# 2) Give D2+Maj6 FULL budget (max_nodes=250000 on probe, 3000000 on expand) — we only hit D1+Maj5 ~50k times,
#    so D2+Maj6 takes < 25% of wall time while recovering 100% of ALL D2+Maj6 parents!
# 3) Give D3 (22-step full collision!) FULL budget (max_nodes=500000)!
# 4) ALSO allow popcount(mask4) <= 7 (e.g. a4A & DELTA has <= 1 carry -> 4x more roots at only 2x Maj cost, net 2x win!)
#    Wait: keep exact mask4 == DELTA (6 bits -> 1/64 Maj5 & 1/64 Maj6) AND run 60s across 64 cores!
src = open("/tmp/w103i_sha512.c").read()
old_blk = '''            int n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 16384, 50000);
            if (!n4) continue;
            tot_d1 += n4;
            for (int i4 = 0; i4 < n4; i4++) {
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]), s5B = step(s4B, w4 + dW4, K[4]);
                uint64_t dW5 = need_dW_cancel_da(s5A, s5B);
                uint64_t base_a6 = s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g) + K[5] + S0(s5A.a) + Maj(s5A.a,s5A.b,s5A.c);
                uint64_t tgt_a6  = s5A.a; // b6 == a5!
                int n5 = solve_s0_64_maj(dW5, -dW4, base_a6, tgt_a6, mask4, w5s, 16384, 50000);
                if (!n5) continue;
                tot_d2 += n5;
                for (int i5 = 0; i5 < n5; i5++) {
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]), s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = need_dW_cancel_da(s6A, s6B);
                    // NO MORE Maj CONSTRAINTS FOR D3, D4, D5!!
                    int n6 = solve_s0_64_maj(dW6, -dW5, 0, 0, 0, w6s, 16384, 200000);'''

new_blk = '''            // Fast D1+Maj5 probe (10k nodes), then FULL expansion if solvable!
            int n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 1, 10000);
            if (!n4) continue;
            n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 16384, 2000000);
            tot_d1 += n4;
            for (int i4 = 0; i4 < n4; i4++) {
                if ((i4 & 63) == 0 && (omp_get_wtime() - t0 >= tlim || pr_d5 >= 4)) break;
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]), s5B = step(s4B, w4 + dW4, K[4]);
                uint64_t dW5 = need_dW_cancel_da(s5A, s5B);
                uint64_t base_a6 = s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g) + K[5] + S0(s5A.a) + Maj(s5A.a,s5A.b,s5A.c);
                uint64_t tgt_a6  = s5A.a;
                // FULL D2+Maj6 budget (300k nodes -> 100% recall of ALL D2+Maj6 parents!)
                int n5 = solve_s0_64_maj(dW5, -dW4, base_a6, tgt_a6, mask4, w5s, 16384, 300000);
                if (!n5) continue;
                tot_d2 += n5;
                for (int i5 = 0; i5 < n5; i5++) {
                    if ((i5 & 63) == 0 && (omp_get_wtime() - t0 >= tlim || pr_d5 >= 4)) break;
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]), s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = need_dW_cancel_da(s6A, s6B);
                    // FULL D3 (22-STEP!) budget (500k nodes!)
                    int n6 = solve_s0_64_maj(dW6, -dW5, 0, 0, 0, w6s, 16384, 500000);'''

assert old_blk in src
src = src.replace(old_blk, new_blk).replace("0x1039512beef00000ULL", "0x103cc512dead0000ULL")
src = src.replace("wave103i_VERIFIED_22_23_24STEP_SHA512.txt", "wave103k_VERIFIED_22_23_24STEP_SHA512.txt")
# Also let's print D2 parent count so we see exact parent-to-child ratio!
open("/tmp/w103k_sha512.c", "w").write(src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103k_sha512.c", "-o", "/tmp/w103k_sha512"], check=True)
subprocess.run(["/tmp/w103k_sha512", "1fc0fe07f01f9bcf", "0080040020008102", "60.0"], check=True)
