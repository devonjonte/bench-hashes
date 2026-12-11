#!/usr/bin/env python3
"""
Paper A Mathematical Core: Brute-Force-Verified Exact Signed Linear-Correlation Calculators
for:
  1. n-bit Modular Addition z = x + y (mod 2^n)  [Wallen 2003 exact sign & weight]
  2. SHA-256 Bitwise Choose Ch(e,f,g) = (e & f) ^ (~e & g)
  3. SHA-256 Bitwise Majority Maj(a,b,c) = (a & b) ^ (a & c) ^ (b & c)
  4. SHA-3 / Keccak 5-bit Chi S-box y_i = x_i ^ (~x_{i+1} & x_{i+2})

Includes exhaustive brute-force Walsh-Hadamard self-tests proving 100.000% sign & magnitude
exactness BEFORE running any multi-round hull enumeration!
"""
import os, subprocess, sys, tempfile

sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import blake3_arx_sat as b3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
ALLSAT = os.path.expanduser("~/arx-sat-bin/allsat_hull")


def wallen_add_signed(alpha: int, beta: int, gamma: int, n: int = 32):
    """Exact signed Wallen linear correlation of z = (x + y) mod 2^n:
    Returns (valid: bool, weight: int, sign: int in {+1, -1}) such that
      E_{x,y}[(-1)^{<alpha,x> ^ <beta,y> ^ <gamma,x+y>}] = sign * 2^{-weight} (or 0 if invalid).
    Exact theorem: u_{n-1} = 0; for i = n-1 down to 0:
      if u_i == 0: valid requires alpha_i == gamma_i and beta_i == gamma_i (factor +1, weight +0)
      if u_i == 1: weight += 1, sign *= (-1)^{(alpha_i ^ gamma_i) & (beta_i ^ gamma_i)}
      u_{i-1} = u_i ^ alpha_i ^ beta_i ^ gamma_i.
    """
    u = 0
    weight = 0
    neg_parity = 0
    for i in range(n - 1, -1, -1):
        ai = (alpha >> i) & 1
        bi = (beta >> i) & 1
        gi = (gamma >> i) & 1
        if u == 0:
            if ai != gi or bi != gi:
                return False, 0, 0
        else:
            weight += 1
            neg_parity ^= (ai ^ gi) & (bi ^ gi)
        u = u ^ ai ^ bi ^ gi
    return True, weight, (-1 if neg_parity else 1)


def ch_bit_signed(ae: int, af: int, ag: int, gm: int):
    """Exact signed linear correlation of 1-bit Ch(e,f,g) = (e & f) ^ (~e & g):
      E[(-1)^{ae*e ^ af*f ^ ag*g ^ gm*Ch(e,f,g)}].
    Returns (valid, weight, sign)."""
    if gm == 0:
        return (ae == 0 and af == 0 and ag == 0), 0, 1
    # gm == 1: Ch = e*(f^g) ^ g.
    # Fix e=0: (-1)^{(1^ag)*g ^ af*f} -> nonzero (+1/2) iff af==0 and ag==1.
    # Fix e=1: (-1)^{ae ^ (1^af)*f ^ ag*g} -> nonzero (+1/2 * (-1)^ae) iff af==1 and ag==0.
    if (af ^ ag) != 1:
        return False, 0, 0
    sign = -1 if (af == 1 and ae == 1) else 1
    return True, 1, sign


def maj_bit_signed(aa: int, ab: int, ac: int, gm: int):
    """Exact signed linear correlation of 1-bit Maj(a,b,c) = ab ^ ac ^ bc:
      E[(-1)^{aa*a ^ ab*b ^ ac*c ^ gm*Maj(a,b,c)}]."""
    if gm == 0:
        return (aa == 0 and ab == 0 and ac == 0), 0, 1
    s = aa + ab + ac
    if s not in (1, 3):
        return False, 0, 0
    return True, 1, (-1 if s == 3 else 1)


def build_keccak_chi_lat():
    """Exact 32x32 signed linear approximation table for Keccak 5-bit Chi S-box:
      y_i = x_i ^ ((~x_{(i+1)%5}) & x_{(i+2)%5}) for i = 0..4.
    Returns dict (alpha, gamma) -> (weight, sign) for all nonzero correlations."""
    chi = []
    for x in range(32):
        y = 0
        for i in range(5):
            b0 = (x >> i) & 1
            b1 = (x >> ((i + 1) % 5)) & 1
            b2 = (x >> ((i + 2) % 5)) & 1
            y |= ((b0 ^ ((1 ^ b1) & b2)) << i)
        chi.append(y)
    lat = {}
    for a in range(32):
        for g in range(32):
            tot = 0
            for x in range(32):
                p = (bin(a & x).count("1") ^ bin(g & chi[x]).count("1")) & 1
                tot += (-1 if p else 1)
            if tot != 0:
                mag = abs(tot)
                # mag / 32 = 2^-w
                w = 5 - (mag.bit_length() - 1)
                assert (1 << (5 - w)) == mag
                lat[(a, g)] = (w, 1 if tot > 0 else -1)
    return lat


KECCAK_CHI_LAT = build_keccak_chi_lat()


def self_test_exact_signs():
    # 1. Exhaustive 4-bit modular addition (16*16*16 = 4,096 triples -> 100% exhaustive!)
    for a in range(16):
        for b in range(16):
            for g in range(16):
                tot = 0
                for x in range(16):
                    for y in range(16):
                        z = (x + y) & 15
                        p = (bin(a & x).count("1") ^ bin(b & y).count("1") ^ bin(g & z).count("1")) & 1
                        tot += (-1 if p else 1)
                val, w, sgn = wallen_add_signed(a, b, g, n=4)
                if tot == 0:
                    assert not val, f"Wallen false positive at {a},{b},{g}"
                else:
                    assert val and sgn * (256 >> w) == tot, f"Wallen mismatch at {a},{b},{g}: {tot} vs {sgn}*{256>>w}"
    # 2. Exhaustive 1-bit Ch & Maj
    for ae in (0, 1):
        for af in (0, 1):
            for ag in (0, 1):
                for gm in (0, 1):
                    tc = tm = 0
                    for e in (0, 1):
                        for f in (0, 1):
                            for g in (0, 1):
                                ch = (e & f) ^ ((1 ^ e) & g)
                                mj = (e & f) ^ (e & g) ^ (f & g)
                                lin = (ae & e) ^ (af & f) ^ (ag & g)
                                tc += (-1 if (lin ^ (gm & ch)) else 1)
                                tm += (-1 if (lin ^ (gm & mj)) else 1)
                    vc, wc, sc = ch_bit_signed(ae, af, ag, gm)
                    vm, wm, sm = maj_bit_signed(ae, ab := af, ac := ag, gm)
                    assert (tc == 0 and not vc) or (vc and sc * (8 >> wc) == tc)
                    assert (tm == 0 and not vm) or (vm and sm * (8 >> wm) == tm)
    # 3. Keccak Chi Parseval check: sum_{a} cor(a, g)^2 == 1 for all g in 0..31!
    for g in range(32):
        s2 = sum(2.0 ** (-2 * w) for (a, gg), (w, _) in KECCAK_CHI_LAT.items() if gg == g)
        assert abs(s2 - 1.0) < 1e-12
    print(f"[PASS] Exhaustive exact-sign verification: Wallen 4-bit (4,096/4,096), Ch (16/16), Maj (16/16), Keccak-Chi ({len(KECCAK_CHI_LAT)} nonzero entries)!")


def add_seq_counter_shells(cnf: b3.CNF, lits, k_max: int):
    n = len(lits)
    if n == 0:
        return {w: 0 for w in range(k_max + 1)}
    m = min(k_max + 1, n)
    s = [[cnf.new_var() for _ in range(m)] for _ in range(n)]
    cnf.add(-lits[0], s[0][0])
    for j in range(1, m):
        cnf.add(-s[0][j])
    for i in range(1, n):
        cnf.add(-lits[i], s[i][0])
        cnf.add(-s[i - 1][0], s[i][0])
        for j in range(1, m):
            cnf.add(-lits[i], -s[i - 1][j - 1], s[i][j])
            cnf.add(-s[i - 1][j], s[i][j])
    return {w: (-s[n - 1][w] if w + 1 <= m else 0) for w in range(k_max + 1)}


def run_allsat_dump_all(cnf: b3.CNF, proj, weights, w_min: int, w_max: int,
                        max_per_shell=100000, timeout_sec=180.0):
    """Run allsat_hull dumping ALL trails (up to max_per_shell) so we can compute exact signed sums!"""
    shells = add_seq_counter_shells(cnf, weights, w_max)
    with tempfile.TemporaryDirectory(prefix="pa_hull_") as td:
        cp = os.path.join(td, "hull.cnf")
        mp = os.path.join(td, "hull.meta")
        dp = os.path.join(td, "trails.dump")
        cnf.write_dimacs(cp)
        with open(mp, "w") as f:
            f.write("P " + " ".join(str(v) for v in proj) + "\n")
            f.write("W " + " ".join(str(v) for v in weights) + "\n")
            for w in range(w_min, w_max + 1):
                f.write(f"S {w} {shells[w]}\n")
        cmd = [ALLSAT, cp, mp, dp, str(max_per_shell), str(timeout_sec), str(max_per_shell * 10)]
        out = subprocess.check_output(cmd, text=True)
        shell_res = []
        for line in out.splitlines():
            if line.startswith("SHELL "):
                parts = dict(tok.split("=", 1) for tok in line.split()[1:] if "=" in tok)
                shell_res.append({
                    "w": int(parts["w"]), "status": parts["status"],
                    "count": int(parts["count"]), "t": float(parts["t"]),
                })
        trails = []
        if os.path.exists(dp):
            with open(dp) as f:
                for line in f:
                    w_s, bits = line.strip().split()
                    trails.append((int(w_s), bits))
        return shell_res, trails


def solve_kissat(cnf: b3.CNF, timeout=90):
    with tempfile.TemporaryDirectory(prefix="pa_opt_") as td:
        cp = os.path.join(td, "q.cnf")
        cnf.write_dimacs(cp)
        p = subprocess.run([KISSAT, cp], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, timeout=timeout)
        if p.returncode != 10:
            return None
        vals = {}
        for line in p.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0:
                        vals[abs(v)] = (v > 0)
        for cl in cnf.clauses:
            if not any((lit > 0 and vals.get(lit, False)) or (lit < 0 and not vals.get(-lit, False)) for lit in cl):
                raise RuntimeError(f"Kissat witness violated clause {cl}!")
        return vals


if __name__ == "__main__":
    self_test_exact_signs()
