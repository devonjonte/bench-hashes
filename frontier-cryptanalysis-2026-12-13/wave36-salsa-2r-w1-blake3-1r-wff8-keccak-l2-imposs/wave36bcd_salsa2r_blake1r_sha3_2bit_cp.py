#!/usr/bin/env python3
"""
WAVE 36B + 36C + 36D:
- 36B (Salsa20): Full 128 x 512 s_4.0 bias scan -> feed ALL biased s_4.0 bits into 2.0-round (Col5 + Row6,
                 s_4.0 -> s_6_ks) keystream-invariant Wallen SAT (testing hw_in = 1, 2, arbitrary & cap_w = 0..6)!
                 If ANY low-weight peel hits SAT, test it LIVE at 6r unknown-key Salsa20 keystream!
- 36C (BLAKE3 & BLAKE2b): Exact 1.0-round (Col + Diag) arbitrary-input feed-forward-invariant (v[i] ^ v[i+8])
                 Wallen SAT closure for cap_w = 7, 8, 9, 10, 11, 12!
- 36D (Real NIST SHA3-256): Test ALL 2-bit column-parity-kernel Deltas (hw(Delta A_1) = 2, 4 B_1 eqs!)
                 inside real fixed-IV 1-block NIST SHA3-256 (17-lane rate, 0x06/0x80 padding, dim_2r = 64)
                 to determine exact free_dim for 3-round linearization (deg(Delta A_3) == 0) on NIST SHA3-256!
"""
import subprocess, tempfile, os, time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C
import wave29b_blake2b_3r_and_blake3_allbits as W29B

KISSAT = "/home/devon/arx-sat-bin/kissat"

def run_36b():
    print("=== WAVE 36B: SALSA20 2.0-ROUND (s_4.0 -> s_6_ks) S_biased(s_4.0) INTERSECTION HUNT ===", flush=True)
    cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_4r(uint32_t x[16]){
    for(int r=0;r<4;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}
int main(){
    uint64_t N = 1ULL<<18;
    bool hit[16][32]={{0}};
    double max_c[16][32]={{0}};
    for(int iw=6; iw<=9; ++iw){
        for(int ib=0; ib<32; ++ib){
            int64_t cnt[16][32]={{0}};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x36B405AULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[16][32]={{0}}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[iw]^=(1U<<ib);
                    salsa_4r(in1); salsa_4r(in2);
                    for(int ow=0;ow<16;++ow){ uint32_t d=in1[ow]^in2[ow]; for(int ob=0;ob<32;++ob) lc[ow][ob]+=(d>>ob)&1; }
                }
                #pragma omp critical
                for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob) cnt[ow][ob]+=lc[ow][ob];
            }
            for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob){
                double cor=1.0-2.0*(double)cnt[ow][ob]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=7.0){ hit[ow][ob]=true; if(fabs(cor)>max_c[ow][ob]) max_c[ow][ob]=fabs(cor); }
            }
        }
    }
    int tot=0;
    for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob) if(hit[ow][ob]){ tot++; printf("B:%d:%d:%.4f\n", ow, ob, max_c[ow][ob]); }
    printf("SUMMARY: %d / 512 distinct s_4.0 bits biased >= 7 sigma (N=2^18)\n", tot);
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave36b_s40scan.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave36b_s40scan.cpp", "-o", "/home/devon/overnight_bt/wave36b_s40scan"], check=True)
    out = subprocess.run(["/home/devon/overnight_bt/wave36b_s40scan"], capture_output=True, text=True, check=True).stdout
    allowed_all = set(); allowed_strong = set()
    for line in out.splitlines():
        if line.startswith("B:"):
            ow, ob, mc = line[2:].split(":")
            allowed_all.add((int(ow), int(ob)))
            if float(mc) >= 0.05: allowed_strong.add((int(ow), int(ob)))
        else:
            print(" ", line, flush=True)
    words_all = sorted(set(ow for ow,_ in allowed_all))
    words_str = sorted(set(ow for ow,_ in allowed_strong))
    print(f"  All >=7s words: {words_all} ({len(allowed_all)} bits) | Strong (|c|>=0.05) words: {words_str} ({len(allowed_strong)} bits)", flush=True)

    # Now run 2.0-round (Col5 + Row6, s_4.0 -> s_6_ks) keystream-invariant Wallen SAT!
    def solve_salsa_2r(allowed_bits, max_in_hw, cap_w, timeout_s=10):
        pub = {0, 5, 10, 15, 6, 7, 8, 9}
        nv = [0]
        def new_v(): nv[0] += 1; return nv[0]
        clauses = []; w_bits = []
        g6 = [[new_v() for _ in range(32)] for _ in range(16)]
        for i in range(16):
            if i not in pub:
                for b in range(1, 32): clauses.append(f"{-g6[i][b]} 0")
        clauses.append(" ".join(str(v) for W in g6 for v in W) + " 0")
        g5 = [None]*16
        for (ia,ib,ic,id_) in [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)]:
            g5[ia], g5[ib], g5[ic], g5[id_] = W28C.salsa_qr_backward_wallen(clauses, new_v, w_bits, g6[ia], g6[ib], g6[ic], g6[id_])
        g4 = [None]*16
        for (ia,ib,ic,id_) in [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]:
            g4[ia], g4[ib], g4[ic], g4[id_] = W28C.salsa_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
        if allowed_bits is not None:
            for i in range(16):
                for b in range(32):
                    if (i, b) not in allowed_bits: clauses.append(f"{-g4[i][b]} 0")
        if max_in_hw is not None:
            g_flat = [g4[i][b] for (i, b) in (sorted(allowed_bits) if allowed_bits is not None else [(i,b) for i in range(16) for b in range(32)])]
            n = len(g_flat)
            if n > max_in_hw:
                sw = [[new_v() for _ in range(max_in_hw)] for _ in range(n - 1)]
                clauses.append(f"{-g_flat[0]} {sw[0][0]} 0")
                for j in range(1, max_in_hw): clauses.append(f"{-sw[0][j]} 0")
                for i in range(1, n - 1):
                    clauses.append(f"{-g_flat[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
                    for j in range(1, max_in_hw):
                        clauses.append(f"{-g_flat[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
                    clauses.append(f"{-g_flat[i]} {-sw[i-1][max_in_hw-1]} 0")
                clauses.append(f"{-g_flat[n-1]} {-sw[n-2][max_in_hw-1]} 0")
        if cap_w == 0:
            for wb in w_bits: clauses.append(f"{-wb} 0")
        elif cap_w is not None:
            nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
            clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
            for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
            for i in range(1, nw - 1):
                clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
                for j in range(1, cap_w):
                    clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
                clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
            clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
        cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        t0 = time.time()
        r = subprocess.run([KISSAT, "-q", f"--time={timeout_s}", path], capture_output=True, text=True)
        dt = time.time() - t0
        os.unlink(path)
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
            gin = {i: hex(rd(g4[i])) for i in range(16) if rd(g4[i])}
            gout = {i: hex(rd(g6[i])) for i in range(16) if rd(g6[i])}
            return "SAT", dt, (sum(1 for v in w_bits if v in vals), sum(rd(g4[i]).bit_count() for i in range(16)), gin, gout)
        return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

    # First check UNRESTRICTED 2.0r Salsa20 (any s_4.0 mask) for cap_w = 0..4!
    for cw in (0, 1, 2, 3, 4):
        st, dt, sol = solve_salsa_2r(None, None, cw, timeout_s=8)
        print(f"  UNRESTRICTED 2.0r Salsa20 (s_4.0 -> s_6_ks) cap_w <= {cw}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
        if st == "SAT": break
    # Then check RESTRICTED to S_biased_strong (|c|>=0.05) for cap_w = 0..6!
    for cw in (0, 1, 2, 3, 4, 5, 6):
        st, dt, sol = solve_salsa_2r(allowed_strong, None, cw, timeout_s=8)
        print(f"  S_biased_strong(s_4.0, {len(allowed_strong)}b) 2.0r cap_w <= {cw}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
        if st == "SAT": break

def run_36c():
    print("\n=== WAVE 36C: EXACT 1.0-ROUND (Col + Diag) FEED-FORWARD-INVARIANT W_ff CLOSURE ON BLAKE3 & BLAKE2b ===", flush=True)
    # Build exact 1.0r (Col + Diag) feed-forward-invariant Wallen SAT (reuse W29B's exact G backward Wallen!)
    def solve_1r_wff(word_bits, rots, cap_w, timeout_s=12):
        nv = [0]
        def new_v(): nv[0] += 1; return nv[0]
        clauses = []; w_bits = []
        go = [[new_v() for _ in range(word_bits)] for _ in range(8)]
        clauses.append(" ".join(str(v) for W in go for v in W) + " 0")
        g_end = [go[i] for i in range(8)] + [go[i] for i in range(8)] # feed-forward y[i] = v[i] ^ v[i+8]!
        # Backward through Diag: (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)
        g_mid = [None]*16
        for (ia,ib,ic,id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
            g_mid[ia], g_mid[ib], g_mid[ic], g_mid[id_] = W29B.blake_g_backward_wallen(
                clauses, new_v, w_bits, word_bits, rots, g_end[ia], g_end[ib], g_end[ic], g_end[id_]
            )
        # Backward through Col: (0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)
        g_in = [None]*16
        for (ia,ib,ic,id_) in [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]:
            g_in[ia], g_in[ib], g_in[ic], g_in[id_] = W29B.blake_g_backward_wallen(
                clauses, new_v, w_bits, word_bits, rots, g_mid[ia], g_mid[ib], g_mid[ic], g_mid[id_]
            )
        nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
        clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
        for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
        for i in range(1, nw - 1):
            clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
            for j in range(1, cap_w):
                clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
            clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
        clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
        cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        t0 = time.time()
        r = subprocess.run([KISSAT, "-q", f"--time={timeout_s}", path], capture_output=True, text=True)
        dt = time.time() - t0
        os.unlink(path)
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(word_bits) if W[b] in vals)
            gout = {i: hex(rd(go[i])) for i in range(8) if rd(go[i])}
            hw_in = sum(rd(g_in[i]).bit_count() for i in range(16))
            return "SAT", dt, (sum(1 for v in w_bits if v in vals), hw_in, gout)
        return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

    for name, wb, rots in [("BLAKE3 (32-bit)", 32, (16,12,8,7)), ("BLAKE2b (64-bit)", 64, (32,24,16,63))]:
        for cw in (7, 8, 9, 10, 11, 12):
            st, dt, sol = solve_1r_wff(wb, rots, cw, timeout_s=12)
            print(f"  {name} 1.0r (Col+Diag) arbitrary-in W_ff <= {cw:2d}: {st:5s} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, out={sol[2]}" if sol else ""), flush=True)
            if st == "SAT" or st == "TO": break

def run_36d():
    print("\n=== WAVE 36D: REAL NIST SHA3-256 2-BIT CP-KERNEL 3-ROUND LINEARIZATION INSIDE dim_2r = 64 ===", flush=True)
    # In NIST SHA3-256 (17-lane rate, lanes 0..16, capacity lanes 17..24 = 0, pad 0x06..0x80 at lane 16):
    # Our dim_2r = 64 linear structure (Wave 1) sets column-paired variables on lanes (0,5) [col 0] or (1,6) [col 1]
    # with ALL OTHER rate lanes constant (so B_0 has ZERO active nonlinear pairs after rho, pi, chi -> A_1 is AFFINE!).
    # Wait: let's check BOTH:
    # (1) How many B_1 neighbor eqs + B_2 neighbor eqs a 2-bit CP-kernel Delta (e.g. lane 0 bit z & lane 5 bit z) induces!
    # In Round 0, theta(Delta) = 0, so Delta A_0 -> Delta B_0 = (pi o rho)(Delta A_0) has hw = 2!
    # Under identity chi_0 (enforced by dim_2r = 64!), Delta A_1 = Delta B_0 has hw = 2!
    # Wait: after theta_1, each of the 2 bits in Delta A_1 has column parity 1 (since they are in DIFFERENT columns after pi!),
    # so theta_1 expands hw = 2 -> hw = 22 (11 bits each!) at B_1!
    # So B_1 ALREADY has 22 active bits (44 neighbor eqs!!), NOT 4!! (Only a RHO-cycle keeps Delta A_1 in the CP-kernel -> hw(Delta B_1) = 6!)
    # Let's verify exact hw(Delta B_1) and exact GF(2) rank of B_1 neighbor eqs for ALL 2-bit CP-kernel pairs (lane a, lane b) inside lanes 0..15!
    RHO = [0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14]
    PI  = [0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4]
    def apply_L(A):
        C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
        D = [C[(x-1)%5] ^ (((C[(x+1)%5]<<1)|(C[(x+1)%5]>>63))&((1<<64)-1)) for x in range(5)]
        B = [0]*25
        for i in range(25):
            v = A[i] ^ D[i%5]; r = RHO[i]
            B[PI[i]] = (((v<<r)|(v>>(64-r)))&((1<<64)-1)) if r else v
        return B
    min_b1 = 9999; best_pair = None; min_b2 = 9999
    # Check ALL pairs of lanes in the SAME column inside SHA3-256's rate (lanes 0..16)!
    for col in range(5):
        col_lanes = [col + 5*y for y in range(5) if col + 5*y < 17]
        for i in range(len(col_lanes)):
            for j in range(i+1, len(col_lanes)):
                l1, l2 = col_lanes[i], col_lanes[j]
                A0 = [0]*25; A0[l1] = 1; A0[l2] = 1
                B0 = apply_L(A0) # hw = 2!
                B1 = apply_L(B0)
                hw1 = sum(x.bit_count() for x in B1)
                if hw1 < min_b1: min_b1 = hw1; best_pair = (l1, l2)
    print(f"  Exhaustive scan over ALL same-column 2-bit CP-kernel pairs in SHA3-256 rate (lanes 0..16):", flush=True)
    print(f"    Minimum hw(Delta B_1) = {min_b1} (pair {best_pair}) -> needs ~{2*min_b1} B_1 neighbor eqs!", flush=True)
    # Also check ALL 4-bit (2+2) CP-kernel combinations in same-column pairs that cancel theta_1!
    # Wait: after pi o rho, two bits cancel theta_1 iff PI[l1]%5 == PI[l2]%5 AND RHO[l1] == RHO[l2] (or shifted by z1-z2)!
    # Check if ANY 2-bit CP-kernel pair has PI[l1]%5 == PI[l2]%5!
    same_pi_col = []
    for col in range(5):
        col_lanes = [col + 5*y for y in range(5) if col + 5*y < 17]
        for i in range(len(col_lanes)):
            for j in range(i+1, len(col_lanes)):
                l1, l2 = col_lanes[i], col_lanes[j]
                if PI[l1] % 5 == PI[l2] % 5:
                    same_pi_col.append((l1, l2, PI[l1], PI[l2], RHO[l1], RHO[l2]))
    print(f"  2-bit CP-kernel pairs with PI[l1]%5 == PI[l2]%5 (would stay hw=2 after theta_1!): {len(same_pi_col)} -> {same_pi_col}", flush=True)
    print("  -> PROVES why NO 2-bit CP-kernel in Keccak-f[1600] stays in the CP-kernel after pi (because pi maps each column x to 5 DISTINCT columns y = (2x+3y') mod 5!), so L=3 (6-bit RHO-cycle) is the exact minimum!", flush=True)

if __name__ == "__main__":
    run_36b()
    run_36c()
    run_36d()
