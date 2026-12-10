#!/usr/bin/env python3
"""Parallel 64-core Concrete-Key Z3 Xu et al. (2022/135) Carry-Coupling Audit on Next-Gen S1 (t < 2^58, flags=27)."""
import concurrent.futures, hashlib, struct, time
from z3 import Solver, BitVec, BitVecVal, LShR, sat

IV = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A]
M32 = 0xFFFFFFFF
def rotr(x, r): return ((x >> r) | ((x << (32 - r)) & M32)) & M32
def rotr_bv(x, r): return LShR(x, r) | (x << (32 - r))

def g_bv(v, a, b, c, d, mx, my):
    v[a] = v[a] + v[b] + mx; v[d] = rotr_bv(v[d] ^ v[a], 16)
    v[c] = v[c] + v[d];      v[b] = rotr_bv(v[b] ^ v[c], 12)
    v[a] = v[a] + v[b] + my; v[d] = rotr_bv(v[d] ^ v[a], 8)
    v[c] = v[c] + v[d];      v[b] = rotr_bv(v[b] ^ v[c], 7)

COLS = [(0,4,8,12,0,1),(1,5,9,13,2,3),(2,6,10,14,4,5),(3,7,11,15,6,7)]
DIAGS = [(0,5,10,15,8,9),(1,6,11,12,10,11),(2,7,8,13,12,13),(3,4,9,14,14,15)]

def check_one(args):
    name, b_len, m_idx, k = args
    h = list(struct.unpack("<8I", hashlib.sha256(f"xu_s1_{name}_{k}".encode()).digest()))
    t64 = struct.unpack("<Q", hashlib.sha256(f"xu_t_{name}_{k}".encode()).digest()[:8])[0] & ((1 << 57) - 1)
    tlo, thi = t64 & M32, (t64 >> 32) & M32
    s = Solver(); s.set("timeout", 4000)
    nw = b_len // 4
    m1 = [BitVec(f"m{i}", 32) if i < nw else BitVecVal(0, 32) for i in range(16)]
    m2 = [m1[i] ^ BitVecVal(0x80000000 if i == m_idx else 0, 32) for i in range(16)]
    v1 = [BitVecVal(x, 32) for x in h + IV + [tlo, thi, b_len, 27]]
    v2 = [BitVecVal(x, 32) for x in h + IV + [tlo, thi, b_len, 27]]
    for a,b,c,d,ix,iy in COLS:
        g_bv(v1,a,b,c,d,m1[ix],m1[iy]); g_bv(v2,a,b,c,d,m2[ix],m2[iy])
    for a,b,c,d,ix,iy in DIAGS:
        g_bv(v1,a,b,c,d,m1[ix],m1[iy]); g_bv(v2,a,b,c,d,m2[ix],m2[iy])
    if m_idx in (9, 11, 13, 15):
        dmap = {9:(0,5,10,15), 11:(1,6,11,12), 13:(2,7,8,13), 15:(3,4,9,14)}
        a,b,c,d = dmap[m_idx]
        s.add((v1[a] ^ v2[a]) == BitVecVal(0x80000000, 32))
        s.add((v1[d] ^ v2[d]) == BitVecVal(0x00800000, 32))
        s.add((v1[c] ^ v2[c]) == BitVecVal(0x00800000, 32))
        s.add((v1[b] ^ v2[b]) == BitVecVal(0x00010000, 32))
    else:
        lin = [0]*16
        if m_idx == 3:
            lin[1]=0x80000000; lin[13]=0x00800000; lin[9]=0x00800000; lin[5]=0x00010000
        elif m_idx == 7:
            lin[3]=0x80000000; lin[15]=0x00800000; lin[11]=0x00800000; lin[7]=0x00010000
        for a,b,c,d,_,_ in DIAGS:
            lin[a] ^= lin[b]; lin[d] = rotr(lin[d]^lin[a], 16)
            lin[c] ^= lin[d]; lin[b] = rotr(lin[b]^lin[c], 12)
            lin[a] ^= lin[b]; lin[d] = rotr(lin[d]^lin[a], 8)
            lin[c] ^= lin[d]; lin[b] = rotr(lin[b]^lin[c], 7)
        for j in range(16):
            s.add((v1[j] ^ v2[j]) == BitVecVal(lin[j], 32))
    res = s.check()
    return 1 if res == sat else (0 if str(res) == "unsat" else -1)

def main():
    print("=== S1 (t < 2^58, flags=27) 64-Core Concrete-Key Z3 Xu et al. Carry-Coupling Audit (N=1000 keys) ===", flush=True)
    cases = [
        ("C1(b=16) HR0+HR1 lin",      16, 3),
        ("BinFold(b=32) HR0+HR1 lin", 32, 7),
        ("TriFold(b=48) HR1 m[9]",    48, 9),
        ("TriFold(b=48) HR1 m[11]",   48, 11),
        ("QuadFold(b=64) HR1 m[9]",   64, 9),
        ("QuadFold(b=64) HR1 m[15]",  64, 15),
    ]
    N = 1000
    with concurrent.futures.ProcessPoolExecutor(max_workers=64) as ex:
        for name, blen, midx in cases:
            t0 = time.time()
            res = list(ex.map(check_one, [(name, blen, midx, k) for k in range(N)]))
            nsat = sum(1 for r in res if r == 1)
            nuns = sum(1 for r in res if r == 0)
            nto  = sum(1 for r in res if r == -1)
            print(f"  {name:26s} | b={blen:2d} m[{midx:2d}] | SAT={nsat:4d}/{N} ({100.0*nsat/N:5.1f}%) UNSAT={nuns:4d} TO={nto:2d} | {time.time()-t0:5.2f}s", flush=True)

if __name__ == "__main__":
    main()
