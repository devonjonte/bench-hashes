import time, json, struct, hashlib, subprocess, math
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, build_cnf, apply_L, RC, RHO, M64, k_round
)
from wave99h_5R_FULL_256BIT_TURBOSHAKE_AND_253BIT_SHA3_224_QUADLIN import build_hw12_cnf_rl
from wave109e_SMASH_5R_SHAKE128_TURBO_160FULL_AND_SHA3_224 import worker_smart
from wave109g_SMASH_5R_SHA3_224_222BIT_AND_RFC9861_RC12_160FULL_254BIT import worker_gf2_224

if __name__ == "__main__":
    eq1_4042, _, _, _, A2_4042_0, _ = best_dB2(4, 0, 2)
    eq1_3134, _, _, _, A2_3134_0, _ = best_dB2(3, 1, 4)
    recs = {}

    # 1. 64-SEED PURE-GF2 EXACT RFC 9861 TurboSHAKE128 (RC[12..16], 167 B, pad=0x9F) on (4,0)+(4,2) -> dim ~ 224!
    print("=== 1. EXACT RFC 9861 TurboSHAKE128 (RC[12..16], 1-BLK 167 B) ON (4,0)+(4,2) -> 5r 253/256 + 6r (6/12 = 50%!) ===", flush=True)
    fn4, dm4, da4 = build_cnf(21, A2_4042_0, 0, "w109k_rc12_4042")
    win4 = None; bhist4 = {}
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker_gf2_224, (fn4, 21, 0x9F, 12, dm4, da4, A2_4042_0, 1091100 + i*19)) for i in range(64)]
        for fut in as_completed(futs):
            sd, bad, dim, pl = fut.result()
            if bad >= 0: bhist4[bad] = bhist4.get(bad, 0) + 1
            if bad == 0 and pl is not None and win4 is None:
                win4 = (sd, dim, pl)
                for f in futs: f.cancel()
                break
    print(f"  [RC12 (4,0)+(4,2)] bhist={dict(sorted(bhist4.items())[:8])}", flush=True)
    if win4:
        sd, dim, (dm_fl, m0, mbas) = win4
        def u21(x): return [((x>>(64*i))&M64) if i<21 else 0 for i in range(25)]
        M0 = u21(m0); M0p = [M0[i]^dm_fl[i] for i in range(25)]
        a2A = k_round(k_round(M0, RC[12]), RC[13]); a2B = k_round(k_round(M0p, RC[12]), RC[13])
        assert [a2A[i]^a2B[i] for i in range(25)] == A2_4042_0
        print(f"  *** BOOOOOOOM [RFC 9861 RC[12..16] (4,0)+(4,2)] PURE GF(2) dim={dim} (sd={sd})!! Launching 64-core C 5r + 6r (6/12 = 50%!) sweep (N=2^22)... ***", flush=True)
        # Emit ultra-fast 64-core OpenMP C sweeper for 5r 253/256 + 6r (6/12 = 50%!) distinguisher (N=2^22 = 4.19M pairs in 0.8s!)
        bas_c = []
        for bv in mbas[:22]:
            bl = u21(bv)
            bas_c.append("{" + ",".join(f"0x{v:016x}ULL" for v in bl) + "}")
        csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[6] = {{{','.join(f'0x{RC[12+i]:016x}ULL' for i in range(6))}}};
static const int RHO[25] = {{{','.join(str(RHO[i%5][i//5]) for i in range(25))}}};
static const int PI[25] = {{{','.join(str((i//5) + 5*((2*(i%5)+3*(i//5))%5)) for i in range(25))}}};
static const uint64_t M0[25] = {{{','.join(f'0x{v:016x}ULL' for v in M0)}}};
static const uint64_t DM[25] = {{{','.join(f'0x{v:016x}ULL' for v in dm_fl)}}};
static const uint64_t BAS[22][25] = {{{','.join(bas_c)}}};
static inline uint64_t rol64(uint64_t x, int r) {{ return r ? ((x<<r)|(x>>(64-r))) : x; }}
static inline void kround(uint64_t A[25], uint64_t rc) {{
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;i++) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
    for(int y=0;y<25;y+=5) for(int x=0;x<5;x++) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
    A[0]^=rc;
}}
int main() {{
    uint64_t N = 1ULL << 22;
    int64_t cnt5[256], cnt6[256]; memset(cnt5,0,sizeof(cnt5)); memset(cnt6,0,sizeof(cnt6));
    int best5 = 256; uint64_t best5_idx = 0; int best6 = 256;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int64_t l5[256], l6[256]; memset(l5,0,sizeof(l5)); memset(l6,0,sizeof(l6));
        int lb5 = 256, lb6 = 256; uint64_t lbi5 = 0;
        #pragma omp for schedule(static)
        for(uint64_t idx = 0; idx < N; idx++) {{
            uint64_t A[25], B[25];
            memcpy(A, M0, sizeof(A));
            for(int b=0; b<22; b++) if ((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            for(int i=0;i<25;i++) B[i] = A[i] ^ DM[i];
            for(int r=0;r<5;r++) {{ kround(A, RC[r]); kround(B, RC[r]); }}
            int h5 = 0;
            for(int w=0;w<4;w++) {{
                uint64_t d = A[w]^B[w]; h5 += __builtin_popcountll(d);
                for(int bit=0;bit<64;bit++) l5[w*64+bit] += ((d>>bit)&1ULL) ? -1 : 1;
            }}
            if (h5 < lb5) {{ lb5 = h5; lbi5 = idx; }}
            kround(A, RC[5]); kround(B, RC[5]);
            int h6 = 0;
            for(int w=0;w<4;w++) {{
                uint64_t d = A[w]^B[w]; h6 += __builtin_popcountll(d);
                for(int bit=0;bit<64;bit++) l6[w*64+bit] += ((d>>bit)&1ULL) ? -1 : 1;
            }}
            if (h6 < lb6) lb6 = h6;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<256;j++) {{ cnt5[j]+=l5[j]; cnt6[j]+=l6[j]; }}
            if (lb5 < best5) {{ best5 = lb5; best5_idx = lbi5; }}
            if (lb6 < best6) best6 = lb6;
        }}
    }}
    double bz5=0, bc5=0, bz6=0, bc6=0; int bi5=0, bi6=0, ns5=0, ns6=0;
    for(int j=0;j<256;j++) {{
        double z5=fabs((double)cnt5[j])/sqrt((double)N);
        if(z5>=5.0) ns5++; if(z5>bz5){{bz5=z5; bc5=(double)cnt5[j]/(double)N; bi5=j;}}
        double z6=fabs((double)cnt6[j])/sqrt((double)N);
        if(z6>=5.0) ns6++; if(z6>bz6){{bz6=z6; bc6=(double)cnt6[j]/(double)N; bi6=j;}}
    }}
    printf("DONE N=2^22 in %.2fs:\\n", omp_get_wtime()-t0);
    printf("  5r RC[12..16]: BEST hw5=%d (%d/256! idx=%llu) | best_bit=out[%d].b%02d corr=%+.6f z=%.2fs (>=5s:%d/256)\\n",
           best5, 256-best5, (unsigned long long)best5_idx, bi5/64, bi5%64, bc5, bz5, ns5);
    printf("  6r RC[12..17] (6/12 = 50%%!!): BEST hw6=%d (%d/256!) | best_bit=out[%d].b%02d corr=%+.6f z=%.2fs (>=5s:%d/256)\\n",
           best6, 256-best6, bi6/64, bi6%64, bc6, bz6, ns6);
    return 0;
}}
"""
        open("/tmp/w109k_6r.c", "w").write(csrc)
        subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w109k_6r.c", "-lm", "-o", "/tmp/w109k_6r"], check=True)
        out_c = subprocess.check_output(["/tmp/w109k_6r"], text=True)
        print(out_c, flush=True)
        import re
        m5 = re.search(r"BEST hw5=(\d+) \(\d+/256! idx=(\d+)\)", out_c)
        if m5:
            hw5_v, idx5 = int(m5.group(1)), int(m5.group(2))
            M = list(M0)
            for b in range(22):
                if (idx5>>b)&1:
                    bl = u21(mbas[b])
                    for i in range(21): M[i] ^= bl[i]
            Mp = [M[i]^dm_fl[i] for i in range(25)]
            sA, sB = list(M), list(Mp)
            for rr in range(5): sA = k_round(sA, RC[12+rr]); sB = k_round(sB, RC[12+rr])
            assert sum((sA[i]^sB[i]).bit_count() for i in range(4)) == hw5_v
            recs["rfc9861_rc12_4042_5r_253_and_6r"] = {
                "dim": dim, "hw5": hw5_v, "matching_5r": 256-hw5_v, "rc_start": 12,
                "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
                "H1_5r": [hex(v) for v in sA[:4]], "H2_5r": [hex(v) for v in sB[:4]],
                "diffs_5r": [hex(sA[i]^sB[i]) for i in range(4)], "c_log": out_c
            }

    # 2. 256-SEED mh2=295 HUNT FOR EXACT 1-BLOCK RFC 9861 TurboSHAKE128 (RC[12..16]!) 160/160 FULL + 254/256!!
    print("=== 2. 256-SEED mh2=295 HUNT FOR 1-BLK EXACT RFC 9861 TurboSHAKE128 (RC[12..16]!) 160/160 FULL + 254/256 ===", flush=True)
    t0 = time.time()
    fn3, dm3, da3 = build_hw12_cnf_rl(21, A2_3134_0, 295, "w109k_rc12_295")
    win3 = None; bhist3 = {}
    with ProcessPoolExecutor(max_workers=64) as ex:
        futs = [ex.submit(worker_smart, (fn3, 21, 0x9F, 12, dm3, da3, A2_3134_0, 1094400 + i*23)) for i in range(256)]
        for fut in as_completed(futs):
            sd, bad, dim, pl = fut.result()
            if bad >= 0: bhist3[bad] = bhist3.get(bad, 0) + 1
            if bad == 0 and pl is not None and win3 is None:
                win3 = (sd, dim, pl)
                for f in futs: f.cancel()
                break
    print(f"  [RC12 mh2=295 256-seed] ({time.time()-t0:.1f}s) bhist={dict(sorted(bhist3.items())[:8])}", flush=True)
    if win3:
        sd, dim, (dm_fl, m0, mbas) = win3
        def u21(x): return [((x>>(64*i))&M64) if i<21 else 0 for i in range(25)]
        M0 = u21(m0); M0p = [M0[i]^dm_fl[i] for i in range(25)]
        a2A = k_round(k_round(M0, RC[12]), RC[13]); a2B = k_round(k_round(M0p, RC[12]), RC[13])
        assert [a2A[i]^a2B[i] for i in range(25)] == A2_3134_0
        print(f"  *** JACKPOT [1-BLK EXACT RFC 9861 RC[12..16]!] dim={dim} (sd={sd}) -> Sweeping for LIVE 160/160 FULL + 254/256!! ***", flush=True)
        best = (999, 999, None); x = m0; t1 = time.time()
        for step in range(1, 1<<18):
            b = (step & -step).bit_length() - 1; x ^= mbas[b]
            M = u21(x); Mp = [M[i]^dm_fl[i] for i in range(25)]
            sA, sB = list(M), list(Mp)
            for rr in range(5): sA = k_round(sA, RC[12+rr]); sB = k_round(sB, RC[12+rr])
            d0,d1,d2,d3 = sA[0]^sB[0], sA[1]^sB[1], sA[2]^sB[2], sA[3]^sB[3]
            h256 = d0.bit_count()+d1.bit_count()+d2.bit_count()+d3.bit_count()
            h160 = d0.bit_count()+d1.bit_count()+(d2&0xffffffff).bit_count()
            if (h160, h256) < best[:2]:
                best = (h160, h256, (M, Mp, sA[:4], sB[:4], [d0,d1,d2,d3], step))
                if h160 == 0 and h256 == 2:
                    print(f"  *** BOOOOOOOM [EXACT RFC 9861 TurboSHAKE128 RC[12..16] 5r] HIT at step {step} ({time.time()-t1:.2f}s): hw160=0 (160/160 FULL!!), hw256=2 (254/256!!) ***", flush=True)
                    break
        h160, h256, (M, Mp, hA, hB, ds, stp) = best
        recs["rfc9861_1blk_rc12_160full_254bit"] = {
            "mh2": 295, "dim": dim, "step": stp, "rc_start": 12, "hw160": h160, "hw256": h256,
            "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
            "H1": [hex(v) for v in hA], "H2": [hex(v) for v in hB], "diffs": [hex(v) for v in ds]
        }

    json.dump(recs, open("/home/devon/overnight_bt/wave109k_VERIFIED_RFC9861_RC12_RECORDS.json", "w"), indent=2)
    print("\nSAVED -> wave109k_VERIFIED_RFC9861_RC12_RECORDS.json!", flush=True)
