#!/usr/bin/env python3
"""
Study V9: Deep Machine-Checked (drat-trim) Full-7-Round BLAKE3f Bounds on x86-workhorse
with DUAL SHA-256 + BLAKE3 cryptographic manifests on every CNF and DRAT proof!
"""
import concurrent.futures, hashlib, os, struct, subprocess, sys, tempfile, time

sys.path.insert(0, "/home/devon/exp_v5")
import exp3_drat_xu_clustering as e3
import blake3_arx_sat as b3

SOLVER = "/home/devon/arx-sat-bin/kissat"
DRAT   = "/home/devon/arx-sat-bin/drat-trim"
OUT_DIR = "/home/devon/exp_v9/proofs"
os.makedirs(OUT_DIR, exist_ok=True)

# --- Minimal self-tested pure-Python BLAKE3 (standard, arbitrary length) ---
_IV = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
       0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19]
_PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
_M32 = 0xFFFFFFFF

def _rotr(x, n): return ((x >> n) | ((x << (32 - n)) & _M32)) & _M32

def _g(s, a, b, c, d, mx, my):
    s[a] = (s[a] + s[b] + mx) & _M32; s[d] = _rotr(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & _M32;      s[b] = _rotr(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b] + my) & _M32; s[d] = _rotr(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & _M32;      s[b] = _rotr(s[b] ^ s[c], 7)

def _compress(cv, blk, blen, ctr, flags):
    m = list(struct.unpack("<16I", blk.ljust(64, b"\x00")))
    s = list(cv) + _IV[:4] + [ctr & _M32, (ctr >> 32) & _M32, blen, flags]
    for r in range(7):
        _g(s, 0, 4,  8, 12, m[0],  m[1]);  _g(s, 1, 5,  9, 13, m[2],  m[3])
        _g(s, 2, 6, 10, 14, m[4],  m[5]);  _g(s, 3, 7, 11, 15, m[6],  m[7])
        _g(s, 0, 5, 10, 15, m[8],  m[9]);  _g(s, 1, 6, 11, 12, m[10], m[11])
        _g(s, 2, 7,  8, 13, m[12], m[13]); _g(s, 3, 4,  9, 14, m[14], m[15])
        if r < 6:
            m = [m[i] for i in _PERM]
    return [s[i] ^ s[i + 8] for i in range(8)]

def blake3_hex(data: bytes) -> str:
    CHUNK_START, CHUNK_END, PARENT, ROOT = 1, 2, 4, 8
    n = len(data)
    if n <= 1024:
        cv = list(_IV)
        off = 0
        if n == 0:
            cv = _compress(cv, b"", 0, 0, CHUNK_START | CHUNK_END | ROOT)
        else:
            while off < n:
                blk = data[off:off + 64]
                fl = (CHUNK_START if off == 0 else 0) | (CHUNK_END | ROOT if off + 64 >= n else 0)
                cv = _compress(cv, blk, len(blk), 0, fl)
                off += 64
        return struct.pack("<8I", *cv).hex()
    stack = []
    n_chunks = (n + 1023) // 1024
    for ci in range(n_chunks):
        chunk = data[ci * 1024:(ci + 1) * 1024]
        cv = list(_IV)
        off = 0
        while off < len(chunk):
            blk = chunk[off:off + 64]
            fl = (CHUNK_START if off == 0 else 0) | (CHUNK_END if off + 64 >= len(chunk) else 0)
            cv = _compress(cv, blk, len(blk), ci, fl)
            off += 64
        total = ci + 1
        if ci < n_chunks - 1:
            while (total & 1) == 0:
                left = stack.pop()
                cv = _compress(_IV, struct.pack("<16I", *(left + cv)), 64, 0, PARENT)
                total >>= 1
            stack.append(cv)
        else:
            while len(stack) > 1:
                left = stack.pop()
                cv = _compress(_IV, struct.pack("<16I", *(left + cv)), 64, 0, PARENT)
            left = stack.pop()
            cv = _compress(_IV, struct.pack("<16I", *(left + cv)), 64, 0, PARENT | ROOT)
            return struct.pack("<8I", *cv).hex()

# Self-test pure-Python BLAKE3 against official BLAKE3 test vectors (0 B and 1025 B)!
assert blake3_hex(b"") == "af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262"
assert blake3_hex(bytes(i % 251 for i in range(1025))) == "d00278ae47eb27b34faecf67b4fe263f82d5412916c1ffd97c8cb7fb814b8444"

def dual_hashes(path: str):
    data = open(path, "rb").read()
    return hashlib.sha256(data).hexdigest(), blake3_hex(data), len(data)

def build_lin_sym(num_hr, with_msg, bound, lb3=None, folded_out=False, start_is_diag=False):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    if not folded_out:
        cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    hr_w = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    for step_idx in range(num_hr):
        w_this = []
        is_diag = ((step_idx + (1 if start_is_diag else 0)) & 1) == 1
        step = e3.DIAGS if is_diag else e3.COLS
        for a, b, c, d in step:
            for r_d, r_b in ((16, 12), (8, 7)):
                ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                t1 = cnf.add2_lin_exact(state[a], ba, w_this)
                a1 = cnf.add2_lin_exact(t1, cnf.new_word(), w_this) if with_msg else t1
                ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                d1 = cnf.ror(state[d], r_d)
                da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                c1 = cnf.add2_lin_exact(state[c], da, w_this)
                cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                state[b] = cnf.ror(bp, r_b)
        hr_w.append(w_this)
    if folded_out:
        for i in range(8):
            for bit in range(32): cnf.eq(state[i][bit], state[i + 8][bit])
        cnf.add(*(state[0] + state[4]))
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    if num_hr == 4 and lb3 is not None and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 1)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 1)
    if num_hr == 3 and folded_out and lb3 is not None and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
    return cnf

def build_diff_sym(num_hr, bound, lb3=12, out_zero_words=0, start_is_diag=False):
    cnf = b3.CNF()
    state = [cnf.new_word() for _ in range(16)]
    if out_zero_words in (0, 8):
        cnf.add(*(state[0] + state[4] + state[8] + state[12]))
    else:
        cnf.add(*[bit for w in state for bit in w])
    hr_w = []
    for step_idx in range(num_hr):
        w_this = []
        is_diag = ((step_idx + (1 if start_is_diag else 0)) & 1) == 1
        step = e3.DIAGS if is_diag else e3.COLS
        for a, b, c, d in step:
            state[a] = cnf.add2_diff_exact(state[a], state[b], w_this)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 16)
            state[c] = cnf.add2_diff_exact(state[c], state[d], w_this)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 12)
            state[a] = cnf.add2_diff_exact(state[a], state[b], w_this)
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 8)
            state[c] = cnf.add2_diff_exact(state[c], state[d], w_this)
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 7)
        hr_w.append(w_this)
    for i in range(out_zero_words):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    all_w = [v for ws in hr_w for v in ws]
    cnf.add_at_most(all_w, bound)
    if num_hr == 4 and out_zero_words == 0 and bound >= lb3:
        cnf.add_at_most(hr_w[0], bound - lb3)
        cnf.add_at_most(hr_w[3], bound - lb3)
        cnf.add_at_most(hr_w[0] + hr_w[1], bound - 2)
        cnf.add_at_most(hr_w[2] + hr_w[3], bound - 2)
    return cnf

def build_quadfold_coll(num_hr, bound):
    cnf, state, msg, weights = e3.build_exact_diff_cnf(
        active_words=list(range(16)), fixed_words=[], start_hr=0, num_hr=num_hr, bound=bound)
    for i in range(4):
        for bit in range(32):
            cnf.eq(state[i][bit], state[i + 8][bit])
    return cnf

def run_job(job):
    kind, lbl, params, b, solve_to, drat_to = job
    if kind == "lin":
        nhr, wmsg, lb3, fout, sdiag = params
        cnf = build_lin_sym(nhr, wmsg, b, lb3=lb3, folded_out=fout, start_is_diag=sdiag)
    elif kind == "diff":
        nhr, lb3, oz, sdiag = params
        cnf = build_diff_sym(nhr, b, lb3=lb3, out_zero_words=oz, start_is_diag=sdiag)
    else:
        (nhr,) = params
        cnf = build_quadfold_coll(nhr, b)

    tag = f"{lbl}_b{b}"
    with tempfile.TemporaryDirectory(prefix=f"v9_{tag}_") as td:
        cnf_path = os.path.join(td, f"{tag}.cnf")
        drat_path = os.path.join(td, f"{tag}.drat")
        cnf.write_dimacs(cnf_path)
        c_sha, c_b3, c_sz = dual_hashes(cnf_path)
        t0 = time.monotonic()
        try:
            proc = subprocess.run([SOLVER, "-q", cnf_path, drat_path],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=solve_to)
            dt_solve = time.monotonic() - t0
        except subprocess.TimeoutExpired:
            return (lbl, b, "TIMEOUT", float(solve_to), 0.0, c_sha, c_b3, "", "", c_sz, 0)
        if proc.returncode == 10:
            return (lbl, b, "SAT", dt_solve, 0.0, c_sha, c_b3, "", "", c_sz, 0)
        if proc.returncode != 20:
            return (lbl, b, f"ERR({proc.returncode})", dt_solve, 0.0, c_sha, c_b3, "", "", c_sz, 0)

        d_sha, d_b3, d_sz = dual_hashes(drat_path)
        t1 = time.monotonic()
        try:
            dv = subprocess.run([DRAT, cnf_path, drat_path, "-t", str(int(drat_to))],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=drat_to + 30)
            dt_drat = time.monotonic() - t1
            ok = ("s VERIFIED" in dv.stdout)
            status = "UNSAT_VERIFIED" if ok else "DRAT_FAIL"
        except subprocess.TimeoutExpired:
            dt_drat = float(drat_to)
            status = "UNSAT_DRAT_TO"
        return (lbl, b, status, dt_solve, dt_drat, c_sha, c_b3, d_sha, d_b3, c_sz, d_sz)

def main():
    jobs = []
    for b in (12, 13, 14):
        jobs.append(("diff", "D_free_HR3_m0_sym", (3, 12, 0, False), b, 600, 600))
    for b in (13, 14, 15):
        jobs.append(("lin", "W_outFold_HR2_mAny_sym", (2, True, None, True, False), b, 1200, 1200))
    for b in (12, 13, 14):
        jobs.append(("lin", "W_outFold_HR2_m0_sym", (2, False, None, True, False), b, 1200, 1200))
    for b in (18, 20, 22, 24):
        jobs.append(("lin", "W_outFold_HR3_mAny_sym", (3, True, 13, True, True), b, 1800, 1800))
        jobs.append(("lin", "W_outFold_HR3_m0_sym", (3, False, 12, True, True), b, 1800, 1800))
    for b in (15, 16, 17, 18, 19):
        jobs.append(("lin", "W_free_HR4_mAny_sym", (4, True, 7, False, False), b, 2400, 2400))
    for b in (13, 14, 15, 16, 17):
        jobs.append(("lin", "W_free_HR4_m0_sym", (4, False, 6, False, False), b, 2400, 2400))
    for b in (19, 20, 21, 22, 24, 26):
        jobs.append(("diff", "D_free_HR4_m0_sym", (4, 12, 0, False), b, 2400, 2400))
    for b in (12, 14, 16, 18):
        jobs.append(("diff", "D_outZero256_HR2_m0_sym", (2, 12, 8, False), b, 1200, 1200))
    for b in (14, 16, 18):
        jobs.append(("coll", "QuadColl_HR3", (3,), b, 1200, 1200))
        jobs.append(("coll", "QuadColl_HR4", (4,), b, 1200, 1200))

    print(f"=== STUDY V9: {len(jobs)} PARALLEL DUAL-HASHED DRAT JOBS ON x86-workhorse ===", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=40) as ex:
        for res in ex.map(run_job, jobs):
            lbl, b, st, ts, td, cs, cb, ds, db, csz, dsz = res
            print(f"  {lbl:24s} b={b:2d} | {st:14s} | solve={ts:6.1f}s drat={td:6.1f}s | cnf_sha256={cs[:16]} cnf_b3={cb[:16]} | drat_sha256={ds[:16] or '-':16s} drat_b3={db[:16] or '-':16s}", flush=True)

if __name__ == "__main__":
    main()
