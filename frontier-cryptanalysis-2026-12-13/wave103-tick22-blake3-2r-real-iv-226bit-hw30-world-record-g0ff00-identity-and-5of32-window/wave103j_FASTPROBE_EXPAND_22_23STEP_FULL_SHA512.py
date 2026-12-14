import time, json, subprocess

M64 = (1<<64)-1
def is_prime(n): return n>=2 and all(n%d!=0 for d in range(2,int(n**0.5)+1))
primes = [p for p in range(2, 500) if is_prime(p)]
def frac_root_64(p, k):
    lo, hi, t = 0, p << (64*k), p << (64*k)
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        if mid**k <= t: lo = mid
        else: hi = mid - 1
    return lo & M64
IV512 = [frac_root_64(p, 2) for p in primes[:8]]
K512 = [frac_root_64(p, 3) for p in primes[:80]]

# Edit wave103i C source in place: fast 4000-node probe on D1/D2, full 2M-node expansion whenever hit!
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

new_blk = '''            int n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 1, 3500);
            if (!n4) continue;
            n4 = solve_s0_64_maj(dW4, -DELTA, base_a5, tgt_a5, mask4, w4s, 16384, 1500000);
            tot_d1 += n4;
            for (int i4 = 0; i4 < n4; i4++) {
                if ((i4 & 63) == 0 && (omp_get_wtime() - t0 >= tlim || pr_d5 >= 4)) break;
                uint64_t w4 = w4s[i4];
                St s5A = step(s4A, w4, K[4]), s5B = step(s4B, w4 + dW4, K[4]);
                uint64_t dW5 = need_dW_cancel_da(s5A, s5B);
                uint64_t base_a6 = s5A.h + S1(s5A.e) + Ch(s5A.e,s5A.f,s5A.g) + K[5] + S0(s5A.a) + Maj(s5A.a,s5A.b,s5A.c);
                uint64_t tgt_a6  = s5A.a;
                int n5 = solve_s0_64_maj(dW5, -dW4, base_a6, tgt_a6, mask4, w5s, 1, 5000);
                if (!n5) continue;
                n5 = solve_s0_64_maj(dW5, -dW4, base_a6, tgt_a6, mask4, w5s, 16384, 2000000);
                tot_d2 += n5;
                for (int i5 = 0; i5 < n5; i5++) {
                    if ((i5 & 63) == 0 && (omp_get_wtime() - t0 >= tlim || pr_d5 >= 4)) break;
                    uint64_t w5 = w5s[i5];
                    St s6A = step(s5A, w5, K[5]), s6B = step(s5B, w5 + dW5, K[5]);
                    uint64_t dW6 = need_dW_cancel_da(s6A, s6B);
                    int n6 = solve_s0_64_maj(dW6, -dW5, 0, 0, 0, w6s, 1, 15000);
                    if (!n6) continue;
                    n6 = solve_s0_64_maj(dW6, -dW5, 0, 0, 0, w6s, 16384, 3000000);'''

assert old_blk in src
src = src.replace(old_blk, new_blk).replace("0x1039512beef00000ULL", "0x103aa512cafe0000ULL")
src = src.replace("wave103i_VERIFIED_22_23_24STEP_SHA512.txt", "wave103j_VERIFIED_22_23_24STEP_SHA512.txt")
open("/tmp/w103j_sha512.c", "w").write(src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w103j_sha512.c", "-o", "/tmp/w103j_sha512"], check=True)
subprocess.run(["/tmp/w103j_sha512", "1fc0fe07f01f9bcf", "0080040020008102", "55.0"], check=True)
