import time, json, glob, subprocess

M32 = 0xffffffff
def ror32(x, n): return ((x>>n)|(x<<(32-n))) & M32
def s0_32(x): return ror32(x,7)^ror32(x,18)^(x>>3)
def s1_32(x): return ror32(x,17)^ror32(x,19)^(x>>10)
def expand32(W16):
    W = list(W16)
    for t in range(16, 40):
        W.append((s1_32(W[t-2]) + W[t-7] + s0_32(W[t-15]) + W[t-16]) & M32)
    return W
def naf32(d):
    d &= M32
    if d == 0: return 0
    best = 32
    for v in (d, (-d)&M32):
        c = 0
        while v:
            if v & 1:
                if v & 2: v += 1
                else: v -= 1
                c += 1
            v >>= 1
        if c < best: best = c
    return best

print("Wave 89/93 SHA-256 files:", sorted(glob.glob("/home/devon/overnight_bt/wave89*.json") + glob.glob("/home/devon/overnight_bt/wave93*.json")), flush=True)
d89 = json.load(open("/home/devon/overnight_bt/wave89_SHA256_24STEP_FULL_COLLISIONS.json")) if glob.glob("/home/devon/overnight_bt/wave89_SHA256_24STEP_FULL_COLLISIONS.json") else None
for p in sorted(glob.glob("/home/devon/overnight_bt/wave89*.json") + glob.glob("/home/devon/overnight_bt/wave93*.json")):
    j = json.load(open(p))
    print(f"  {p}: type={type(j).__name__}, keys/len={list(j.keys())[:8] if isinstance(j,dict) else len(j)}", flush=True)
