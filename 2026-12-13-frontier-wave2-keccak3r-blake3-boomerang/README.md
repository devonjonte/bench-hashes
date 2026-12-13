# Wave 2 — Collinear-Support 3-Round Linear Structures on `Keccak-f[1600]` & Live 3.0-Round `BLAKE3` Boomerang Quartets (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7664751375`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7664751375) (`2026-12-13 02:56 UTC`).

## Provenance & Resource Spend (Wave 2 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` SAT solver
- **Wall-clock time:** `~21 min` (`2026-12-13 02:56–03:17 UTC`)
- **Agent turns:** `~10` turns
- **Token usage:** `~110K` new input tokens, `~90K` output tokens, `~2.2M` cache-read tokens
- **Approximate LLM cost:** **`~$2.1`**

---

## Wave 2 Breakthroughs (Offensive + Defensive)

### 1. Wave 2C (`H1`: `BLAKE3-r3`) — Live Verified Full `3.0`-Round `BLAKE3` Boomerang Quartets (`2^{-27.19}`, **`+20.81`-Bit / `1.84M×` Amplification**)
- **Optimal `1.0`-round and `1.5`-round `BLAKE3` permutation (`Δm = 0`) trails (`kissat`, `wave2c_blake3_boomerang_verify.py`):**
  - `1.0` round (`Col + Diag`): proved `w <= 1 UNSAT`, exact optimum **`w = 2`** (`p = 2^{-2}`).
  - `1.5` rounds (`Col + Diag + Col` AND `Diag + Col + Diag`): proved **`w <= 10 UNSAT`**, found **`w = 12`** (`p = 2^{-12.02}` empirical `48/200,000`, `q = 2^{-12.09}` empirical `46/200,000` on real `BLAKE3`!).
  - `1.5` rounds ending in feed-forward collision (`e1_perm_ff_1p5r`): proved **`w <= 12 UNSAT`** (`11.24 s`).
  - `1.5` rounds 1-block same-length (`e0_1blk_same_len_1p5r`): proved **`w <= 8 UNSAT`** (`8.25 s`).
- **Live `2.5`-round `BLAKE3` boomerang (`1.0r` + `1.5r`, naive `p^2 q^2 = 2^{-28.00}`, `wave2c_blake3_live_boomerang.cpp`):**
  - `rot = 0`: **`9,820 / 2^{29} = 2^{-15.74}`** (`1.99 s`) — **`+12.26`-bit (`4,900×`) boomerang amplification**!
  - `rot = 1`: `94 / 2^{29} = 2^{-22.45}` (`+5.55`-bit amplification); `rot = 2, 3`: `0 / 2^{29}` (boomerang incompatibility!).
- **Live FULL `3.0`-round `BLAKE3` boomerang (`1.5r` + `1.5r`, naive `p^2 q^2 = 2^{-48.00}`, `wave2c_blake3_3r_live_quartet.cpp`):**
  - `rot = 0, 1, 2`: `0 / 2^{30}` (middle incompatibility).
  - **`rot = 3`: `7 / 2^{30} = 2^{-27.19}` (`5.02 s`) — `+20.81`-bit (`1,840,000×`) boomerang amplification!!**
  - Concrete full `3.0`-round `BLAKE3` quartet certified bit-exact in pure Python (`wave2_independent_verify_both.py`):
    - `m0 = dbb991c3 ab2a6faa a155a225 eac82eb6 c3fa41b5 144cbb05 1a60fe63 640f999e aa784f8a 68a49780 6f39adbb acb875f0 fd9aa83b 14853f6e 87d74b82 be00d934`
    - `p1 = f6dd6819 ad985021 a198ab56 ee6cb992 3982ae6a 1da2ced3 2e5e57ed cc1318bc 3af57e9f 1ea0522f 343269f4 497f9c09 4f942fc4 be232b0c 4d8e5b54 eb844bd3`
    - `p3 = 14186d92 6adf17bb 360ca721 0c807e68 ce0841e7 64643a6f a43a2619 8b345af2 0e4cf094 1c63a2a2 4016d854 383fe033 6e06cdeb 60a48e4d 359ae374 7caa224e`
- **Mechanism exposed by half-round trace (`wave2_independent_verify_both.py`):**
  - `s1 ^ s2` collapses to **1 single bit (`1` word!) at `1.0` round (`R0 Diag`)**, and `s1 ^ s3` collapses to **1 single bit (`1` word!) at `2.5` rounds (`R2 Col`)** — turning the middle `1.0` round (`R1 Col + R1 Diag`) into an extended boomerang switch (`EBCT`) where `R1 Col` passes freely without matching the single fixed 14-bit middle difference!
- **Scope note:** This is a **3.0-round permutation boomerang distinguisher** (known fixed `m`, chosen `p1, p2` and inverse queries on `c3, c4`), not a 3-round collision attack.

---

### 2. Wave 2B (`H2` & `C3`: `Keccak-f[1600]`) — Discovery of **Collinear-Support (`det == 0`) 3-Round Linear Structures** Escaping Wave 1's Lane-Pair Barrier!
- **The exact escape mechanism (`wave2b_keccak_coupled_3r_real_sat.py`, `wave2b_keccak1600_sha3_3r_linstruct_exact.py`):**
  - Wave 1 proved that classic lane-pair linear structures (forbidding adjacent active lanes in `chi`) have exact 3-round dimension `dim_3r == 0` across all `k = 1..5` columns.
  - Over `GF(2)`, however, `chi(c ⊕ t_0 u ⊕ t_1 v)` has **zero `t_0 t_1` quadratic term** even with adjacent active bits in the same row whenever the exact `2×2` determinant vanishes:
    `B(u)[x+1,y,z] · B(v)[x+2,y,z] ⊕ B(v)[x+1,y,z] · B(u)[x+2,y,z] == 0`.
  - Using `RC64[0]`-invariant periodic lifting (fixing `BU` neighbors `(cx±1, cy, cz)` of the 11 `RC64[0]`-affected `C_1` positions), `kissat` constructed **live, bit-exact verified REAL `3`-round linear structures (`deg(A_3) == 1` across ALL `1,600` output bits!!)** on:
    - **`Keccak-f[25]`, `[50]`, `[100]`, `[200]`** (`cap = 0` and `cap = 3` lanes, including `dim = 3` on `Keccak-f[50]` in `0.42 s`!),
    - **REAL `Keccak-f[1600]` with `SHA3-256` zero capacity (`cap = 8` lanes = `512` zero bits!!):** `w = 4, dim = 2` (`0.71 s`, verified **`0/1` quadratic pairs across all 1,600 bits after 3 full rounds!**),
    - **REAL `Keccak-f[1600]` with `C3` (`Keccak[r=1440, c=160]`) zero capacity (`cap = 3` lanes):** `w = 2` (`0.12 s`), `w = 4` (`0.16 s`), `w = 8` (`1.82 s`), all verified **`0/1` quadratic pairs across all 1,600 bits after 3 full rounds!**.
- **Sharp defensive boundary simultaneously proved:**
  - `SHA3-256 (cap = 8l) w = 2, dim = 2`: **PROVEN `UNSAT` (`0.05 s`)**.
  - `C3 (cap = 3l) w = 2, dim = 3`: **PROVEN `UNSAT` (`3.03 s`)**.
  - Collinear-support 3-round linear structures genuinely **exist** (`dim = 2`, refuting universal `dim_3r == 0` outside lane-pair structures!), yet are tightly dimension-pinched (`dim = 2` vs `dim = 64..193` for 2-round structures) because pairwise `det == 0` over-constrains `dim >= 3`.

---

### 3. Wave 2A (`C1`: `Keccak[r=40, c=160, n_r=3]`) — Real Coupled `2`-Round Linear Structure Inside the 40-Bit Rate (`y = 0` Only!)
- Using the exact same collinear-support `det == 0` encoder (`wave2a_c1_general_subspace.py`, `wave2a_c1_coupled_2r_check.py`):
  - Beat Wave 1's 4-bit single-bit clique for 1-round linear structures inside the 40-bit rate (`dim = 5, nrounds = 1` SAT in `0.18 s`).
  - **Discovered and live-verified a real coupled `2`-round linear structure (`dim = 2, R = 2`, `0/1` quadratic pairs across all 200 bits of `Keccak-f[200]`) inside the 40-bit rate alone (`y = 0`, where `P_0` NEVER cancels!)** when a prefix block sets the 160-bit capacity (`3.06 s`, `basis = [['08','02','0d','04','d6'], ['00','02','09','04','c4']]`).
  - Also benchmarked naive `kissat` CNF inversion of `B_1[*, 0](S_in ^ M_k) == chi_1^{-1}(H_0)` (`n_r = 2`): timed out at `10 s` due to XOR chains blocking Gaussian elimination.

---

### 4. Wave 2D (`H3`: `SHA-256-r39`) — Exact Structural Kill of Shifted-`+1` `P8` on Standard-IV 39-Step SHA-256
- Direct exact check (`wave2d_sha256_r39_step1_check.py`):
  - In `r38`, `W[15]` is a free message input word (`ΔW[15] = 0xfc400800`).
  - Shifting `P8` forward by `+1` turns `W[15]` into `W'[16] = s1(W'[14]) + W'[9] + s0(W'[1]) + W'[0]`, where `RHS = 0xfbc00800` — **violating the Step-16 message schedule by exact `0x00800000`**!
  - Repairing Step 16 via `ΔW'[0] = 0x00800000` (the unique word affecting only `W'[16]` and not `W'[17..38]`) diffuses through Steps `0..7` to `min_hw(ΔA[4..7], ΔE[4..7]) = 96/256` bits over `50,000` trials — **closing the Wave 1 theoretical shifted-`+1` `P8` escape hatch on standard-IV `SHA-256-r39`**!
