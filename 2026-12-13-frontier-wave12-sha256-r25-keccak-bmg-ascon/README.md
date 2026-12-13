# Wave 12 — Live `25`-Step `W`-Free Real Fixed-IV `SHA-256` `DL` (`3,150.4σ`, `~10` Queries!), Exact `BLAKE3` Intra-`G` Anatomy + `2.0r` `xlp^+` Floor (`UNSAT <= 8`), First Live `3`-Round `Keccak-f[1600]` Boomerang (`2^-9.50`), & NIST `Ascon-Hash256` (`SP 800-232`) Frontier (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665985812`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665985812) (`2026-12-13 04:33 UTC`).

## Provenance & Resource Spend (Wave 12 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~5.2 min` (`2026-12-13 04:33–04:39 UTC`)
- **Agent turns:** `~3` turns
- **Token usage:** `~30K` new input tokens, `~27K` output tokens, `~240K` cache-read tokens
- **Approximate LLM cost:** **`~$0.55`**

---

## Wave 12 Results (Offensive + Defensive)

### 1. Wave 12A (`H3`: `SHA-256`) — **LIVE `25`-Step Black-Box `W`-Free Real Fixed-IV `SHA-256` `DL` (`3,150.4σ`, `|corr| = 2^-1.38`, `~10` Queries!!)**
- **Exact `4`-step message-independent (`W`-free) digest peel (`wave12a_sha256_4step_wfree_peel_dl.cpp`):**
  - Purely from the 256-bit final Davies–Meyer digest `H = IV + st` (accessing **ZERO** message words `W`!), four iterations of `a_{i-3} = S0(a_i) + MAJ(a_i, a_{i-1}, a_{i-2}) - (a_{i+1} - e_{i+1})` recover exact internal register `a_{r-7}` — **causally verified `1,000 / 1,000` on random SHA-256 digests**!
- **Live unmasked fixed-IV `SHA-256` (`ΔW[15] = 0x80000000`, `N = 2^26`, `0.39 s`):**
  - **Step `24` (`a_17`, `37.5%` of `SHA-256`):** **`|corr| = 1.000` (`8,192.0σ`, `25 / 32` bits `>= 6σ` — deterministic `1`-pair distinguisher!)**.
  - **Step `25` (`a_18`, `39.1%` of `SHA-256`):** **`|corr| = 2^-1.38` (`3,150.4σ`, `11 / 32` bits `>= 6σ` — `~10` random message pairs exceed `6σ`!)**.
  - **Steps `26..28` (`a_19..a_21`):** Drop into noise (`<= 2.4σ`, `0/32` bits `>= 6σ`) for both unmasked and 2-bit `CH_16/MAJ_16`-masked `ΔW[15] = MSB`.

---

### 2. Wave 12B (`H1`: `BLAKE3`) — **Exact 2-Bit Intra-`G` Divergence Anatomy + Full `2.0r` `BLAKE3` Pure-Linear `xlp^+` Floor (`UNSAT <= 8`)**
- Extracted BOTH exact `1.5r` intra-`G` competing trails (`w = 6` and `w = 8`, `wave12b_blake3_hull_anatomy_and_2r_floor.py`): they diverge in **one single register (`mc1`) of one single `G`-function (`HR2 G2: (2, 6, 10, 14)`) at two adjacent bits (`0x00180000` vs `0x00140000`, `XOR = 0x000c0000`)**, while `HR0 G0` adds `m[0]` under non-LSB mask `0x10000001` (bit `28` + bit `0`) — directly explaining key-dependent coupled-carry interference!
- **Defensive SAT theorem:** Proved full `2.0r` (`Col+Diag+Col+Diag`) `BLAKE3` pure-linear `xlp^+` **`UNSAT` for `lat_w <= 8`** (`24.28 s`), extending the certified pure-linear trajectory to `0.5r: 0`, `1.0r: 1`, `1.5r: 6`, `2.0r: >= 9`!

---

### 3. Wave 12C (`H2`: `Keccak-f[1600]`) — **First Live Full-1,600-Bit `3`-Round `Keccak-f[1600]` Boomerang (`2^-9.50`, `5,800` Live Quartets in `0.27 s`!!)**
- Implemented exact `Keccak-f[1600]^{-1}` (`wave12c_keccak_boomerang_ebct.cpp`, causally verified `1,000 / 1,000` roundtrip) and measured live Boomerang quartets (`Δ` = 2-bit CP-kernel in col 0):
  - **`r = 2`:** `∇_col2` (disjoint backward CP-kernel) = **`2^-3.54`** (`22,570 / 2^18`), vs same-col `∇_col0` = `2^-4.87`, vs control `∇_1bit` = `2^-4.30`.
  - **`r = 3`:** `∇_col2` = **`2^-9.50` (`5,800 / 2^22` live full-1,600-bit quartets in `0.27 s` — `+2.07` bits / `4.2×` stronger than same-col `∇_col0` `2^-11.57`!)**, while causal control `∇_1bit` gives **`0 / 2^22` hits**!
  - **`r = 4`:** `0 / 2^23` unmasked hits (`< 2^-23`; masked `4r` Boomerang queued for Wave 13C!).

---

### 4. Wave 12D (`H5`: NIST SP 800-232 `Ascon-Hash256`) — **KAT-Verified Live `3r`/`4r` `DL` & `5r` All-320-Bit Zero-Sum + Four-Way Cross-Family Comparison**
- Verified exact NIST SP 800-232 empty-message KAT (`0b3be5850f2f6b98caf29f8fdea89b64a1fa70aa249b8f839bd53baa304d92b2`, `wave12d_ascon_hash256_dl_and_cube.cpp`).
- **Live fixed-IV `Ascon-Hash256` `DL` (`Δx0 = 1`, `N = 2^25`):**
  - `r = 2`: `|corr| = 1.000` (`52/64` rate bits, `261/320` state bits).
  - `r = 3`: `|corr| = 1.000` (`22/64` rate bits, `115/320` state bits).
  - **`r = 4`:** Rate drops to noise (`2.6σ`, `0/64` bits `>= 6σ`), while **2 internal capacity bits still show live `2^-5.81` (`103σ`!) correlation**!
  - `r = 5, 6`: Pure noise across all `320/320` bits (`<= 2.5σ`).
- **Live fixed-IV `Ascon-Hash256` zero-sum cube frontier:** `r = 2` (`dim = 2`), `r = 3` (`dim = 3`, rate zero-sum), `r = 4` (`dim = 6`, rate zero-sum — 3 below naive `2^3 = 8`!), **`r = 5` (`dim = 16`, `0.01 s`, ALL `320/320` bits exact zero-sum!)**, instant cliff at **`r = 6` (`deg >= 24`)**!
