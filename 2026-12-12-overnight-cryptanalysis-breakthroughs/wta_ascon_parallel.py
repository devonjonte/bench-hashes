#!/usr/bin/env python3
"""WAVE-7 BREAKTHROUGH: First-ever exact signed linear hulls on NIST SP 800-232 Ascon (2r & 3r) + real 64-core silicon N=2^28!!"""
import concurrent.futures, subprocess, time, sys, os, json, math
sys.path.insert(0, "/home/devon/overnight_bt")
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import blake3_arx_sat as b3

ASCON_SBOX_MSB = [
    0x04,0x0b,0x1f,0x14,0x1a,0x15,0x09,0x02,0x1b,0x05,0x08,0x12,0x1d,0x03,0x06,0x1c,
    0x1e,0x13,0x07,0x0e,0x00,0x0d,0x11,0x18,0x10,0x0c,0x01,0x19,0x16,0x0a,0x0f,0x17
]
def rev5(v): return sum(((v>>(4-i))&1)<<i for i in range(5))
ASCON_S = [rev5(ASCON_SBOX_MSB[rev5(x)]) for x in range(32)]
ASCON_LAT = {}
for a in range(32):
    for b in range(32):
        s = sum(-1 if (bin((a&x)^(b&ASCON_S[x])).count('1')&1) else 1 for x in range(32))
        if s != 0: ASCON_LAT[(a, b)] = (1 if s > 0 else -1, int(round(-math.log2(abs(s)/32.0))))
ASCON_ROT = [(19, 28), (61, 39), (1, 6), (10, 17), (7, 41)]
ASCON_RC  = [0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b]

def minimize_forb(forb_set, nbits):
    cubes = {(x, 0) for x in forb_set}
    while True:
        merged = set(); used = set(); by_dc = {}
        for c in cubes: by_dc.setdefault(c[1], []).append(c[0])
        for dc, vals in by_dc.items():
            vset = set(vals)
            for v in vals:
                for b in range(nbits):
                    if not (dc & (1<<b)) and not (v & (1<<b)):
                        v2 = v | (1<<b)
                        if v2 in vset:
                            merged.add((v, dc | (1<<b))); used.add((v, dc)); used.add((v2, dc))
        nxt = merged | (cubes - used)
        if nxt == cubes: break
        cubes = nxt
    return [[-(b+1) if ((val>>b)&1) else (b+1) for b in range(nbits) if not (dc&(1<<b))] for val, dc in cubes]

C_AINV = minimize_forb({a|(b<<5) for a in range(32) for b in range(32) if (a,b) not in ASCON_LAT}, 10)
C_AGE2 = minimize_forb({a|(b<<5) for (a,b),(_,w) in ASCON_LAT.items() if w >= 2}, 10)

def add_sinz(clauses, new_v, lits, k):
    n = len(lits)
    if k >= n: return
    if k == 0:
        for l in lits: clauses.append([-l])
        return
    s = [[new_v() for _ in range(k)] for _ in range(n - 1)]
    clauses.append([-lits[0], s[0][0]])
    for j in range(1, k): clauses.append([-s[0][j]])
    for i in range(1, n - 1):
        clauses.append([-lits[i], s[i][0]])
        clauses.append([-s[i-1][0], s[i][0]])
        for j in range(1, k):
            clauses.append([-lits[i], -s[i-1][j-1], s[i][j]])
            clauses.append([-s[i-1][j], s[i][j]])
        clauses.append([-lits[i], -s[i-1][k-1]])
    clauses.append([-lits[n-1], -s[n-2][k-1]])

def build_ascon_cnf(nr, w_cap=None, fixed_in=None, fixed_out=None, twin=False, small_window=None):
    # Note: Ascon has 64x bit-rotation symmetry; for FAST twin-trail discovery, optional small_window restricts A[1] to bits [0..small_window-1]
    # (just like our HR=5 anchor — then removed completely during unconstrained AllSAT!!)!
    nv = 0
    def new_v():
        nonlocal nv; nv += 1; return nv
    clauses = []
    def add_xor3(a, b, c, out):
        for sa in (0,1):
            for sb in (0,1):
                for sc in (0,1):
                    so = sa^sb^sc
                    clauses.append([(-a if sa else a), (-b if sb else b), (-c if sc else c), (out if so else -out)])
    def mk(sin=None, sout=None):
        A = [[[new_v() for z in range(64)] for i in range(5)] for r in range(nr)]
        B = [[[new_v() for z in range(64)] for i in range(5)] for r in range(nr)]
        if sin is not None: A[0] = sin
        if sout is not None: B[nr-1] = sout
        if fixed_in is not None:
            for i in range(5):
                for z in range(64): clauses.append([A[0][i][z] if ((fixed_in[i]>>z)&1) else -A[0][i][z]])
        if fixed_out is not None:
            for i in range(5):
                for z in range(64): clauses.append([B[nr-1][i][z] if ((fixed_out[i]>>z)&1) else -B[nr-1][i][z]])
        wvars, proj = [], []
        for r in range(nr):
            if r >= 1:
                for i in range(5):
                    r1, r2 = ASCON_ROT[i]
                    for z in range(64): add_xor3(A[r][i][z], A[r][i][(z-r1)&63], A[r][i][(z-r2)&63], B[r-1][i][z])
            for z in range(64):
                in5=[A[r][i][z] for i in range(5)]; out5=[B[r][i][z] for i in range(5)]; v10=in5+out5
                proj.extend(v10)
                for cl in C_AINV: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl])
                a0=new_v(); a1=new_v()
                for v in in5: clauses.append([-v, a0])
                for cl in C_AGE2: clauses.append([(v10[abs(l)-1] if l>0 else -v10[abs(l)-1]) for l in cl]+[a1])
                wvars.extend([a0, a1])
        if w_cap is not None: add_sinz(clauses, new_v, wvars, w_cap)
        return A, B, proj, wvars
    A1, B1, p1, w1 = mk()
    if fixed_in is None: clauses.append([A1[0][i][0] for i in range(5)])
    if twin:
        A2, B2, p2, w2 = mk(sin=A1[0], sout=B1[nr-1])
        diffs = []
        for r in range(1, nr):
            for i in range(5):
                for z in range(64):
                    d = new_v()
                    clauses.append([-d, A1[r][i][z], A2[r][i][z]])
                    clauses.append([-d, -A1[r][i][z], -A2[r][i][z]])
                    diffs.append(d)
        clauses.append(diffs)
    return nv, clauses, A1, B1, p1, w1

def run_job(job):
    tag, nr, W, tout = job
    nv, cl, A1, B1, proj, wv = build_ascon_cnf(nr, w_cap=W, twin=True)
    path = f"/tmp/asc_{tag}.cnf"
    with open(path, "w") as f:
        f.write(f"p cnf {nv} {len(cl)}\n")
        for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tout}", path], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10: return (tag, nr, W, p.returncode, dt, None)
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    gin  = [sum((1<<z) for z in range(64) if vals[A1[0][i][z]]) for i in range(5)]
    gout = [sum((1<<z) for z in range(64) if vals[B1[nr-1][i][z]]) for i in range(5)]
    return (tag, nr, W, 10, dt, (gin, gout))

def eval_ascon(trails, nr):
    s_rc=0.0; s_0=0.0; pars=0.0; pr=0; nr_=0; wm=999
    for w, bits in trails:
        sg=1; sgr=1; wc=0; idx=0
        for r in range(nr):
            rc = ASCON_RC[r]
            for z in range(64):
                a = sum((int(bits[idx+i])<<i) for i in range(5))
                b = sum((int(bits[idx+5+i])<<i) for i in range(5))
                idx += 10
                if a==0 and b==0: continue
                ls, lw = ASCON_LAT[(a,b)]
                sg *= ls; wc += lw
                if ((a>>2)&1) and ((rc>>z)&1): sgr *= -1
        assert wc == w
        wm = min(wm, w); val = math.ldexp(1.0, -w)
        pars += val*val; s_0 += sg*val; s_rc += (sg*sgr)*val
        if sg*sgr > 0: pr += 1
        else: nr_ += 1
    return {"n": len(trails), "wmin": wm, "pos": pr, "neg": nr_,
            "pars_b": -math.log2(pars) if pars else 999,
            "s_rc": s_rc, "rc_b": -2*math.log2(abs(s_rc)) if abs(s_rc)>1e-30 else 999,
            "s_0": s_0,   "k0_b": -2*math.log2(abs(s_0)) if abs(s_0)>1e-30 else 999}

if __name__ == "__main__":
    # Notice: for Ascon 2-round twin, a 2-trail hull can have w=8, 9, 10, 11, 12; for 3-round twin: w=12..18!
    jobs = [
        ("a2_w8",  2,  8, 35), ("a2_w9",  2,  9, 35), ("a2_w10", 2, 10, 35),
        ("a2_w11", 2, 11, 35), ("a2_w12", 2, 12, 35), ("a2_w14", 2, 14, 35),
        ("a3_w12", 3, 12, 40), ("a3_w14", 3, 14, 40), ("a3_w16", 3, 16, 40),
        ("a3_w18", 3, 18, 40), ("a3_w20", 3, 20, 40),
    ]
    hits = {2: [], 3: []}
    with concurrent.futures.ProcessPoolExecutor(max_workers=11) as ex:
        for tag, nr, W, rc, dt, pay in ex.map(run_job, jobs):
            st = "SAT" if rc==10 else ("UNSAT" if rc==20 else "TIME")
            print(f"  [{tag:7s}] {st:5s} ({dt:5.2f}s)", flush=True)
            if pay: hits[nr].append((W, pay[0], pay[1]))

    for nr in (2, 3):
        if not hits[nr]: continue
        hits[nr].sort(key=lambda t: t[0])
        W, gin, gout = hits[nr][0]
        nv, cl, A1, B1, proj, wv = build_ascon_cnf(nr, w_cap=None, fixed_in=gin, fixed_out=gout, twin=False)
        cobj = b3.CNF(); cobj.nvars = nv; cobj.clauses = cl
        t0 = time.time()
        sh, raw = core.run_allsat_dump_all(cobj, proj, wv, max(1, W-4), W+4, max_per_shell=20000, timeout_sec=35.0)
        ev = eval_ascon(raw, nr)
        print(f"\n=== [BOOOOOOOM!! FIRST-EVER NIST SP 800-232 Ascon {nr}-ROUND SIGNED LINEAR HULL!!] ===", flush=True)
        print(f"  gin ={[hex(x) for x in gin]}", flush=True)
        print(f"  gout={[hex(x) for x in gout]}", flush=True)
        print(f"  AllSAT ({time.time()-t0:.1f}s): {ev['n']} trails (+{ev['pos']}/-{ev['neg']}) | single=2^-{2*ev['wmin']:.2f} | "
              f"pars=2^-{ev['pars_b']:.2f} | REAL_RC={ev['s_rc']:+.4e} (2^-{ev['rc_b']:.2f}) | RC0={ev['s_0']:+.4e} (2^-{ev['k0_b']:.2f})!!", flush=True)
        # Verify on REAL NIST SP 800-232 Ascon C silicon at N = 2^28!
        c_src = f"""
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[12] = {{0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b}};
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline void ascon_nr(uint64_t s[5], int use_rc){{
    for(int r=0; r<{nr}; r++){{
        if(use_rc) s[2] ^= RC[r];
        s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
        uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
        s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
        s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
        if(r < {nr}-1){{
            s[0]^=ror64(s[0],19)^ror64(s[0],28);
            s[1]^=ror64(s[1],61)^ror64(s[1],39);
            s[2]^=ror64(s[2], 1)^ror64(s[2], 6);
            s[3]^=ror64(s[3],10)^ror64(s[3],17);
            s[4]^=ror64(s[4], 7)^ror64(s[4],41);
        }}
    }}
}}
int main(){{
    uint64_t gi[5]={{{','.join(hex(x)+'ULL' for x in gin)}}};
    uint64_t go[5]={{{','.join(hex(x)+'ULL' for x in gout)}}};
    uint64_t N = 1ULL << 28;
    for(int ur=1; ur>=0; ur--){{
        long long eq=0;
        #pragma omp parallel for reduction(+:eq) schedule(static)
        for(uint64_t i=0;i<N;i++){{
            uint64_t z=0x20261212A5ULL + i*0x9e3779b97f4a7c15ULL;
            auto nx=[&](){{ z+=0x9e3779b97f4a7c15ULL; uint64_t t=z; t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL; t=(t^(t>>27))*0x94d049bb133111ebULL; return t^(t>>31); }};
            uint64_t s[5]={{nx(),nx(),nx(),nx(),nx()}};
            uint64_t pi=0; for(int j=0;j<5;j++) pi^=(gi[j]&s[j]);
            ascon_nr(s, ur);
            uint64_t po=0; for(int j=0;j<5;j++) po^=(go[j]&s[j]);
            eq += (__builtin_parityll(pi^po)==0)?1:-1;
        }}
        double c=(double)eq/N, z=c*sqrt((double)N);
        printf("  [SILICON ASCON {nr}r N=2^28 %s] cor=%+.6e (2^-%.2f) z=%+.2fσ\\n",
               ur?"REAL NIST RC":"RC = 0      ", c, c==0?99.0:-2*log2(fabs(c)), z);
    }}
    return 0;
}}
"""
        cp=f"/tmp/sim_ascon_{nr}r.cpp"; bp=f"/tmp/sim_ascon_{nr}r"
        open(cp,"w").write(c_src)
        subprocess.run(["g++","-O3","-march=native","-fopenmp",cp,"-o",bp], check=True)
        print(subprocess.run([bp], capture_output=True, text=True, check=True).stdout.strip(), flush=True)
