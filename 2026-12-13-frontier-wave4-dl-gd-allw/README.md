# Wave 4 — `BLAKE3` Differential-Linear (`DL`) Frontier, `SHA3-256` 3-Round Local Maximality & Block-1 Compliance, `C1` Guess-and-Determine Cliff, & Unconstrained `W[0..15]` `SHA-256` `xdp^+` Walls (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665188780`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665188780) (`2026-12-13 03:31 UTC`).

## Provenance & Resource Spend (Wave 4 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` SAT solver
- **Wall-clock time:** `~6.5 min` (`2026-12-13 03:31–03:38 UTC`)
- **Agent turns:** `~6` turns
- **Token usage:** `~38K` new input tokens, `~27K` output tokens, `~2.1M` cache-read tokens
- **Approximate LLM cost:** **`~$0.85`**

---

## Wave 4 Results (Offensive + Defensive)

### 1. Wave 4A (`H1`: `BLAKE3`) — Differential-Linear (`DL`) Frontier on Real Fixed-IV Hashing & Permutations (`wave4a_blake3_dl_scanner.cpp`)
- **Real fixed-IV single-block `BLAKE3` hashing (`ΔIV = 0`, 256-bit output `v[i] ^ v[i+8]`, `N = 2^22` pairs/diff):**
  - **`BLAKE3-r2` (2 rounds):**
    - `R0-bypass (Δblen=1, Δm4=+1, Δm5=-1)`: massive **`|corr| = 2^-1.57`** (`33.7%`, `690σ` at `w3.b04` — ~10-query chosen-message distinguisher!).
    - All four Diagonal `my` words (`Δm[9, 11, 13, 15] = 0x80000000`): **`|corr| = 2^-6.07 .. 2^-6.16`** (`~29σ` at `w0..3.b16`).
  - **Real fixed-IV `BLAKE3-r3` (3 rounds):** ALL `17 / 17` input differences collapse into pure noise (`max <= 3.4σ`, `|corr| < 2^-9.2`) — a `> 7.6`-bit single-round bias collapse on `R0-bypass`!
- **`BLAKE3` permutation `DL` from `e[0]` (`+1.0r` top pinch `p = 2^-6`, `N = 2^26 = 67M` pairs, `1.84 s`):**
  - `e[0] + 1.5r` (`2.5r` total): **`max|corr_mid| = 2^-6.15`** (`115.6σ`, `26` bits `>= 6σ`) → live chosen-plaintext-only `2.5`-round `DL` distinguisher (`|corr| = 2^-12.15`, `~2^24.3` pairs).
  - `e[0] + 2.0r..3.5r` (`3.0r..4.5r` total): **`0 / 512` bits `>= 6σ`** (`max <= 3.9σ`, `|corr_mid| < 2^-11.0`).
- **Structural insight:** Comparing Wave 3 & Wave 4 shows `BLAKE3`'s `1.5r` `EBCT` boomerang (`2^-19.79` live at **`3.0` rounds**) reaches a full `0.5` round deeper than chosen-plaintext single-bit differential-linear (`2.5` rounds), while real fixed-IV `BLAKE3-r3` hashing eliminates all 17 single-bit `DL` biases.

### 2. Wave 4B (`H2`: `SHA3-256`) — Exact Local Maximality of `dim = 2` & Real Block-1 `SHA3-256` 3-Round Linear Structure (`wave4b_sha3_dim3_shift_and_pad.py`)
- **Local maximality proof (`0.004 s`):** Holding our verified Wave 2/3 `SHA3-256` (`cap = 8` zero lanes) 3-round linear structure `(A64, U64, V64)` fixed, `kissat` proves **`UNSAT` in `0.004 s`** — **zero** third independent vector `W2` exists (`dim = 2` is strictly locally maximal).
- **Real Block-1 NIST `SHA3-256` compliance (`0.16 s`):** Forcing `U` and `V` to be **zero in ALL of lanes `16..24`** (`cap = 9` zero lanes for `U, V`) still solves **`SAT` in `0.16 s`** (`lane 16 = 0x5555555555555555`, `2nd-deriv_hw = 0` across all `1,600` bits after 3 full rounds!) — giving a 100%-valid Block 1 of a 2-block NIST FIPS 202 `SHA3-256` message with exact `deg(A_3) == 1`.

### 3. Wave 4C (`C1`: `Keccak[r=40, c=160]`) — Exact `~8`-Bit Guess-and-Determine Cliff (`n_r = 2` vs `n_r = 3`, `wave4c_c1_gd_standalone.py`)
- **`n_r = 2` (`1` nonlinear round, broken):** `kissat` solves `28` unknown bits (`g = 12`) in `300,743` conflicts (`eff_work ≈ 2^30.20` confs) and `24` unknown bits (`g = 16`) in `24,697` conflicts (`eff_work ≈ 2^30.59` confs — ~10 bits below `2^40`).
- **`n_r = 3` (`C1`, `2` nonlinear rounds, 15 years open):** `g = 16, 20` time out at `15 s` (`> 340k` conflicts); `g = 24` takes `27,194` conflicts (`eff_work ≈ 2^38.73` confs), `g = 28` takes `425` conflicts (`eff_work ≈ 2^36.73` confs) — costing more wall work than `2^40` bit-sliced AVX-512 brute force on `M_k`!

### 4. Wave 4D (`H3`: `SHA-256-r38 / r39 / r40`) — Unconstrained `W[0..15]` (`first_nz = 0`) Signed-Modular `xdp^+` Lower Bounds (`wave4d_sha256_allW_xdp_frontier.py`)
- Even removing ALL early-zero constraints (`W[0..15]` 100% unconstrained!):
  - `r38` 12-zero (`W[26..37]=0`): **PROVEN `UNSAT`** for `hw[16..25] <= 5, ms_xdpW <= 16` (`2.53 s`).
  - `r39` 13-zero (`W[26..38]=0`) & `r39` 12-zero (`W[27..38]=0`): **PROVEN `UNSAT`** for `hw <= 5, ms_xdpW <= 20` (`2.41 s` / `3.21 s`).
  - `r40` 13-zero (`W[27..39]=0`) & `r40` 12-zero (`W[28..39]=0`): **PROVEN `UNSAT`** for `hw <= 5, ms_xdpW <= 20` (`2.81 s` / `2.96 s`).
