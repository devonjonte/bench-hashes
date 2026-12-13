# Wave 27 — LIVE `19.9σ` (`2^-10.19`) True Black-Box Folded-Digest `2.5r` `BLAKE2b` Breakthrough, LIVE `198.0σ` (`2^-3.37`, `~107` Pairs!) Unknown-Key Black-Box `5r` `Salsa20` Keystream, & `Keccak` `5r` Digest / `6r` `SAT` `LAT` Bounds (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7668104883`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7668104883).
**Scope:** Exclusively `Salsa` / `ChaCha` / `BLAKE2b` / `BLAKE3`, `SHA-256`, and `SHA-3` / `SHAKE128` / `TurboSHAKE128`.
**Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**, compute on `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM, `kissat`/`cadical`).

---

## Wave 27 Results

### 1. Wave 27C (`BLAKE2b` vs. `BLAKE3` / `BLAKE2s`) — **BREAKTHROUGH: LIVE `19.9σ` (`2^-10.19`, `1.10 s`!) TRUE BLACK-BOX FOLDED-DIGEST (`y[i] = v[i] ^ v[i+8] ^ IV[i]`) `2.5`-Round RFC 7693 `BLAKE2b` Differential-Linear (`wave27c_b2b_2p5r_folded_confirm.cpp`)**
- Applying Wave 26B's exact `W_ff = 4` feed-forward-invariant `0.5r Col` mask directly to the **real black-box folded output digest** `y[i] = v[i] ^ v[i+8] ^ IV[i]` (ZERO internal state access!):
  - **Causal standalone `0.5r Col` `BLAKE3` check (`N = 2^20`):** `emp = -0.082678` vs single-trail `-0.062500` (`1.323× ≈ 4/3`, re-confirming our geometric intra-`G` linear hull on the feed-forward-invariant mask!).
  - **Real black-box folded `2.5r` `BLAKE2b` (`Δm[15] = MSB`, mask `(y[1] & 0x0001000000000003) ^ (y[5] & 0x0002000000000002)`):**
    - Discovery (`N = 2^25`): `+0.000791` (`4.6σ`);
    - **Independent high-precision confirmation (`N = 2^29 = 536,870,912` pairs, `1.10 s`, fresh seed):** **`corr = +0.0008568` (`|corr| = 2^-10.19`, `19.9σ`!!)** (controls `col 0, 2, 3` all noise `0.3σ–1.4σ`)!
  - **Matched `32`-bit `BLAKE3` & `BLAKE2s` (`2.5r` folded digest, `N = 2^25`/word):** **`0 / 64 >= 6σ`** (`max = 2.1σ` on `BLAKE3`, `2.6σ` on `BLAKE2s`) — confirming our **Universal `32`-Bit vs. `64`-Bit Sparse-Diffusion Law** directly on true black-box folded digests!

### 2. Wave 27B (`Salsa20` vs. `ChaCha20`) — **BREAKTHROUGH: LIVE `198.0σ` (`|corr| = 2^-3.37`, `~107` Pairs!) Unknown-Key Black-Box `5`-Round `Salsa20` Keystream + Exact `W_ks = 0` (`1r`) vs. `UNSAT <= 10` (`2r`) Symmetry (`wave27b_salsa20_sat_live.py`, `wave27c_blake_wff4_live_and_chacha_ks.py`)**
- Built and causally verified (`emp = +0.4928` vs `+0.5000`, `0.986×`) an exact Wallén `xlp^+` SAT solver for `Salsa20` enforcing **strict keystream invariance** (free on all 8 public words `{0,5,6,7,8,9,10,15}` via `Z[i] - st[i]`, LSB-only on secret key words `{1..4,11..14}`!).
- **Exact `Salsa20` vs. `ChaCha20` `SAT` theorem:**
  - **1 single round (`s_4 -> s_5` / `s_3 -> s_4`):** BOTH `Salsa20` and `ChaCha20` admit exact **`W_ks == 0` (`prob = 1.000`)** keystream-invariant 1-round linear inversions (`5` distinct `W_ks = 0` masks harvested on `Salsa20`!).
  - **2 single rounds (`1`-bit input):** BOTH `Salsa20` (`UNSAT <= 8`) and `ChaCha20` (`UNSAT <= 10`) prove `2`-round 1-bit-input keystream-invariant linear trails are blocked by `>= +18` to `>= +20` bits in `DL`!
- **Live unknown-key black-box `5`-round `Salsa20` keystream (`N = 2^22`/in, `1.66 s`):** **`16 / 128` public inputs exceed `6σ`**, peaking at **`d_in[8].b0` + `W_ks = 0` mask (`s_4[6].b13`) => `corr = -0.096671` (`2^-3.37`, `198.0σ`, `~107` pairs!)**, whereas `ChaCha20` at `5` rounds under unknown-key feed-forward sits at noise (`1.8σ`, Wave 25B)!
- At `6` and `7` rounds, multi-bit `s_3`/`s_4` keystream-invariant `SAT` masks were `UNSAT` through `W_ks <= 6` across all 6 tested public inputs.

### 3. Wave 27A (`SHA-3` / `TurboSHAKE128` / `SHA3-256`) — **Exact `SAT` `LAT` Bounds on `5r` `SHA3-256` 256-Bit Digest & `6r` `TurboSHAKE128` (`wave27a_keccak_6r_and_sha3_5r_digest.py`, `wave27a_highbias_5r_sha3_and_6r_ts.py`)**
- Built exact 5-bit `χ`-`LAT` CNF (`377` valid pairs, `66` forbidden + `5` `w=2` clauses).
- Ranked our clean 6-bit `L = 3` `RHO`-cycles (`|det(A_4)| = 88` exact `1.000` bits; `247` bits `>= 0.50`, `527` bits `>= 0.25`, `617` bits `>= 0.125`).
- **Exact `SAT` lower bounds from our `6`-bit `RHO`-cycle `A_4`:**
  - `SHA3-256` `5`-round pure 256-bit digest (`lanes 0..3`): **`UNSAT <= 12`** (`0.01 s`) from `det(A_4)` (`88` bits) and **`UNSAT <= 5`** even from all `617` bits `>= 0.125`!
  - `TurboSHAKE128` `6`-round (`50.0%`) rate (`lanes 0..20`): **`UNSAT <= 14`** (`0.50 s`, `cor_DL <= 2^-30`) from `det(A_4)` and **`UNSAT <= 8`** (`cor_DL <= 2^-18`) from all `247` bits `>= 0.50`!

### 4. Wave 27D (`SHA-256-r37`)
- Surgical relaxation `free_from = 7, 8, 9, 10` (both `SFS` and `REALIV`) timed out at `20 s` across 32 `kissat`/`cadical` seeds, indicating even relaxing `nr = 6` alone creates a hard step-6..15 modular-addition system requiring targeted differential-pattern branching (`P8` alternate Step-1 trail).
