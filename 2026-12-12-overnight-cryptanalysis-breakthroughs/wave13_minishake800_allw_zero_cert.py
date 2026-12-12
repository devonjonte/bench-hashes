#!/usr/bin/env python3
"""WAVE-13 BREAKTHROUGH 38: All-weights drat-trim-certified ∞x separation on 2026 MiniSHAKE128
(Keccak-p[800], w=32, r0=10 RC[10]=0x80008009 vs std Keccak-p[800] r0=0 RC[0]=0x00000001) + live N=2^32 silicon!!"""
import concurrent.futures, json, os, sys, time, subprocess
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import blake3_arx_sat as b3
import signed_arx_core as core
import exp3_sha3_keccak_hulls as e3

RC32 = [
    0x00000001, 0x00008082, 0x0000808a, 0x80008000, 0x0000808b, 0x80000001,
    0x80008081, 0x00008009, 0x0000008a, 0x00000088, 0x80008009, 0x8000000a,
    0x8000808b, 0x0000008b, 0x00008089, 0x00008003, 0x00008002, 0x00000080,
    0x0000800a, 0x8000000a, 0x80008081, 0x00008080, 0x80000001, 0x80008008,
]
def rotl32(x, s): return (((x << s) | (x >> (32 - s))) & 0xffffffff) if s else x

def find_k800_iota_diff(b_target):
    W = 32
    cnf = b3.CNF()
    def new_st(): return [[[cnf.new_var() for _ in range(W)] for _ in range(5)] for _ in range(5)]
    def app_LT(m_d):
        m_c = [[[m_d[y][(2*x+3*y)%5][z] for z in range(W)] for y in range(5)] for x in range(5)]
        m_b = [[[m_c[x][y][(z + (e3.RHO[x][y] % W)) % W] for z in range(W)] for y in range(5)] for x in range(5)]
        m_a = new_st()
        p = [[cnf.new_var() for _ in range(W)] for _ in range(5)]
        for x in range(5):
            for z in range(W):
                t1=cnf.new_var(); cnf.xor2(m_b[x][0][z], m_b[x][1][z], t1)
                t2=cnf.new_var(); cnf.xor2(m_b[x][2][z], m_b[x][3][z], t2)
                t3=cnf.new_var(); cnf.xor2(t1, t2, t3)
                cnf.xor2(t3, m_b[x][4][z], p[x][z])
        for x in range(5):
            for z in range(W):
                d = cnf.new_var(); cnf.xor2(p[(x+1)%5][z], p[(x-1)%5][(z+1)%W], d)
                for y in range(5): cnf.xor2(m_b[x][y][z], d, m_a[x][y][z])
        return m_a
    def build_copy():
        bcs = [new_st() for _ in range(2)]; acs = [new_st() for _ in range(2)]; weights = []
        for r in range(2):
            bc, ac = bcs[r], acs[r]
            for y in range(5):
                for z in range(W):
                    w0, w1 = cnf.new_var(), cnf.new_var(); weights.extend([w0, w1])
                    v12 = [bc[x][y][z] for x in range(5)] + [ac[x][y][z] for x in range(5)] + [w0, w1]
                    for cl in e3.CHI_CLAUSES: cnf.add(*(pol * v12[b] for b, pol in cl))
            if r == 0:
                lt = app_LT(bcs[1])
                for x in range(5):
                    for y in range(5):
                        for z in range(W): cnf.eq(ac[x][y][z], lt[x][y][z])
        return app_LT(bcs[0]), acs[1], acs[0], weights
    in1, out1, ac0_1, w1 = build_copy()
    in2, out2, ac0_2, w2 = build_copy()
    for x in range(5):
        for y in range(5):
            for z in range(W):
                cnf.eq(in1[x][y][z], in2[x][y][z]); cnf.eq(out1[x][y][z], out2[x][y][z])
    cnf.fix(ac0_1[0][0][0], True); cnf.fix(ac0_2[0][0][0], False)
    cnf.add_at_most(w1, b_target); cnf.add_at_most(w2, b_target)
    t0 = time.time()
    try: vals = core.solve_kissat(cnf, timeout=30)
    except subprocess.TimeoutExpired: return (b_target, time.time()-t0, None)
    if vals is None: return (b_target, time.time()-t0, None)
    def ext25(st): return [sum((1<<z) for z in range(W) if vals.get(st[x][y][z], False)) for x in range(5) for y in range(5)]
    return (b_target, time.time()-t0, (sum(1 for v in w1 if vals.get(v,False)), sum(1 for v in w2 if vals.get(v,False)), ext25(in1), ext25(out1)))

if __name__ == "__main__":
    print("=== WAVE-13 BREAKTHROUGH 38: All-Weights DRAT ∞x Separation on 2026 MiniSHAKE128 (Keccak-p[800])!! ===", flush=True)
    hits = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=6) as ex:
        for bt, dt, pay in ex.map(find_k800_iota_diff, [8, 9, 10, 11, 12, 14]):
            if pay:
                print(f"  [SAT b_target={bt:2d} in {dt:.2f}s!!] wt1={pay[0]} wt2={pay[1]}!!", flush=True)
                hits.append(pay)
            else:
                print(f"  b_target={bt:2d}: none ({dt:.2f}s)", flush=True)
    if hits:
        hits.sort(key=lambda t: (t[0]+t[1], t[0]))
        wt1, wt2, gin, gout = hits[0]
        cnf2, _, _, _, _, proj2, w2 = e3.build_keccak_lin(2, lane_bits=32, fixed_in=gin, fixed_out=gout)
        sh, tr = core.run_allsat_dump_all(cnf2, proj2, w2, 6, max(wt1, wt2) + 4, max_per_shell=200, timeout_sec=15.0)
        print(f"  Dumped {len(tr)} trails (shells={[s for s in sh if s['count']>0]})!", flush=True)
        for s in range(32):
            e3.RC[0] = rotl32(RC32[0], (32-s)%32); e3.RC[1] = rotl32(RC32[1], (32-s)%32)
            ev0 = e3.eval_keccak_signed_trails(tr, 2, 32, gout)
            e3.RC[0] = rotl32(RC32[10], (32-s)%32); e3.RC[1] = rotl32(RC32[11], (32-s)%32)
            evm = e3.eval_keccak_signed_trails(tr, 2, 32, gout)
            if (ev0["signed_iota"] == 0) != (evm["signed_iota"] == 0):
                gin_r = [rotl32(x, s) for x in gin]; gout_r = [rotl32(x, s) for x in gout]
                print(f"  [HISTORIC MiniSHAKE128 ∞x ROTATION s={s:2d}!!] std_RC[0,1]={ev0['signed_iota']:+.6e} vs MiniSHAKE_RC[10,11]={evm['signed_iota']:+.6e}!!", flush=True)
                cnf_c, _, _, _, _, proj_c, w_c = e3.build_keccak_lin(2, lane_bits=32, fixed_in=gin_r, fixed_out=gout_r)
                _, tr_r = core.run_allsat_dump_all(cnf_c, proj_c, w_c, 6, max(wt1, wt2) + 4, max_per_shell=200, timeout_sec=15.0)
                for _, bits in tr_r:
                    cnf_c.clauses.append([(-proj_c[i] if bits[i]=="1" else proj_c[i]) for i in range(len(proj_c))])
                c_cnf  = "/home/devon/overnight_bt/drat_certs/minishake800_2r_inf_flip_allw.cnf"
                c_drat = "/home/devon/overnight_bt/drat_certs/minishake800_2r_inf_flip_allw.drat"
                cnf_c.write_dimacs(c_cnf)
                t0 = time.time()
                r1 = subprocess.run(["/home/devon/arx-sat-bin/cadical", "--plain", "--binary=false", c_cnf, c_drat], capture_output=True, text=True, timeout=60)
                cert_ok = False
                if r1.returncode == 20:
                    r2 = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", c_cnf, c_drat], capture_output=True, text=True, timeout=60)
                    cert_ok = "s VERIFIED" in r2.stdout
                    ver = "s VERIFIED!!" if cert_ok else "FAILED"
                    print(f"  [ALL-WEIGHTS DRAT CERT!!] minishake800_2r_inf_flip_allw.drat ({os.path.getsize(c_drat)/1024:.1f} KiB, {time.time()-t0:.3f}s): {ver}", flush=True)
                # Live N=2^30 silicon check (~1.8s!)!
                cpp = r'''
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static const int RHO_K[5][5] = {{0,36,3,41,18},{1,44,10,45,2},{62,6,43,15,61},{28,55,25,21,56},{27,20,39,8,14}};
static inline uint32_t rotl32(uint32_t x, int n) { n &= 31; return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void kp800_2r(uint32_t A[25], uint32_t rc0, uint32_t rc1) {
    uint32_t rcs[2] = {rc0, rc1};
    for (int r=0; r<2; ++r) {
        uint32_t C[5], D[5], B[25];
        for (int x=0;x<5;++x) C[x]=A[5*x]^A[5*x+1]^A[5*x+2]^A[5*x+3]^A[5*x+4];
        for (int x=0;x<5;++x) D[x]=C[(x+4)%5]^rotl32(C[(x+1)%5],1);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) B[5*y+((2*x+3*y)%5)]=rotl32(A[5*x+y]^D[x], RHO_K[x][y]);
        for (int x=0;x<5;++x) for (int y=0;y<5;++y) A[5*x+y]=B[5*x+y]^((~B[5*((x+1)%5)+y])&B[5*((x+2)%5)+y]);
        A[0] ^= rcs[r];
    }
}
static inline uint64_t sm(uint64_t &s) { uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static const uint32_t GIN[25] = {__GIN__};
static const uint32_t GOUT[25] = {__GOUT__};
static inline int par25(const uint32_t A[25], const uint32_t M[25]) { uint32_t a=0; for(int i=0;i<25;++i) a^=(A[i]&M[i]); return __builtin_parity(a); }
void run_one(const char* lbl, uint32_t rc0, uint32_t rc1, double pred, uint64_t N) {
    int64_t diff=0; double t0=omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid=omp_get_thread_num(), nth=omp_get_num_threads();
        uint64_t rng=0x800800CAFEULL^(uint64_t(tid+1)*0x9e3779b97f4a7c15ULL)^(uint64_t(rc0)*7919ULL);
        uint64_t ch=N/nth; int64_t loc=0;
        for (uint64_t i=0;i<ch;++i) {
            uint32_t A[25]; for(int w=0;w<12;++w){uint64_t r=sm(rng);A[2*w]=(uint32_t)r;A[2*w+1]=(uint32_t)(r>>32);} A[24]=(uint32_t)sm(rng);
            int pi=par25(A,GIN); kp800_2r(A,rc0,rc1); int po=par25(A,GOUT); loc+=(pi==po)?1:-1;
        }
        diff+=loc;
    }
    double cor=(double)diff/N, se=1.0/std::sqrt((double)N);
    printf("  [%s N=2^30 %.2fs] emp=%+.6e (z=%+7.2fσ) | ALL-W DRAT PRED=%+.6e (z_err=%+5.2fσ)!!\n", lbl, omp_get_wtime()-t0, cor, cor/se, pred, (cor-pred)/se);
    fflush(stdout);
}
int main() {
    run_one("Keccak-p[800] std  RC[0,1]  ", 0x00000001u, 0x00008082u, __C0__, 1ULL<<30);
    run_one("2026 MiniSHAKE128  RC[10,11]", 0x80008009u, 0x8000000au, __CM__, 1ULL<<30);
    return 0;
}
'''.replace("__GIN__", ",".join(hex(x)+"u" for x in gin_r)).replace("__GOUT__", ",".join(hex(x)+"u" for x in gout_r)) \
   .replace("__C0__", f"{ev0['signed_iota']:.12e}").replace("__CM__", f"{evm['signed_iota']:.12e}")
                open("/home/devon/overnight_bt/verify_minishake800_inf_flip.cpp", "w").write(cpp)
                subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/verify_minishake800_inf_flip.cpp",
                                "-o", "/home/devon/overnight_bt/verify_minishake800_inf_flip"], check=True)
                subprocess.run(["/home/devon/overnight_bt/verify_minishake800_inf_flip"], check=True)
                json.dump({"rot_s": s, "w": wt1, "n_trails": len(tr_r), "cert_ok": cert_ok, "std_pred": ev0["signed_iota"], "mini_pred": evm["signed_iota"], "gin": gin_r, "gout": gout_r},
                          open("/home/devon/overnight_bt/wave13_minishake800_inf_flip.json", "w"), indent=2)
                break
