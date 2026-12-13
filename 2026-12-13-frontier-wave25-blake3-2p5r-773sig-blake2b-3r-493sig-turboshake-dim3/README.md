# Wave 25 — LIVE `773.5σ` Fixed-IV `2.5r` `BLAKE3` (`35.7%`!), `774.7σ` Fixed-IV `2.5r` `BLAKE2s`, & `493.9σ` Fixed-IV `3.0r` `BLAKE2b` Compression `DL`, `Keccak-f[1600]` `c = 0..8` `dim_3r = 2` Local Maximality, & `SHA-256-r37` Backbone Extraction (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7667153816`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7667153816) (`2026-12-13 06:04 UTC`).
**Scope:** Exclusively `ChaCha`, `BLAKE3` (`BLAKE2s`), `BLAKE2b`, `SHA-256`, and `SHA-3` (`SHAKE128` / `TurboSHAKE128`).

## Provenance & Resource Spend (Wave 25 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~4.9 min` (`2026-12-13 06:04–06:09 UTC`)
- **Agent turns:** `~3` turns
- **Token usage:** `~29K` new input tokens, `~23K` output tokens, `~1.5M` cache-read tokens
- **Approximate LLM cost:** **`~$0.65`**

---

## Wave 25 Results (5-Family Deep Frontier)

### 1. Wave 25A (`BLAKE3`, `BLAKE2s`, `BLAKE2b`) — **GRAND FINALE BREAKTHROUGH: LIVE Fixed-IV `2.5r` `BLAKE3` (`773.5σ`), Fixed-IV `2.5r` `BLAKE2s` (`774.7σ`), & Fixed-IV `3.0r` `BLAKE2b` (`493.9σ`) Compression `DL` (`wave25a_blake3_blake2s_fixediv_2p5r_and_b2b_3r.py`, `wave25a_fixediv_all.cpp`)**
Applying our `SAT`-synthesized `LAT_w = 1` (`20`-bit) `c`-register `1.0`-round linear masks (`c8..c11`, **zero message access in the output mask!**) to the real fixed-IV `16`-word compression state `v[0..15]` (before feed-forward `v[i] ^ v[i+8]`) across all 16 single-word `Δm[w] = MSB` inputs (`N = 2^25`/word):
- **Real fixed-IV `BLAKE3` `2.5r` (`35.7%` of full `7`-round `BLAKE3`!):** **`12 / 16` single-word inputs exceed `6σ`**, peaking at **`Δm[11] = MSB` (`|corr| = 2^-2.90`, `773.5σ`, `~55` random pairs!)**, with `Δm[9, 13, 15]` all at `~772σ` (`2^-2.91`), `Δm[8, 10, 12, 14]` at `~692σ` (`2^-3.06`), and `Δm[1, 3, 5, 7]` at `~25σ` (`2^-7.83`)!
- **Real fixed-IV RFC 7693 `BLAKE2s` `2.5r`:** **`12 / 16` single-word inputs exceed `6σ`**, peaking at **`Δm[15] = MSB` (`|corr| = 2^-2.90`, `774.7σ`)**!
- **Real fixed-IV RFC 7693 `BLAKE2b` `3.0r` (`6` half-rounds!!):** **`3 / 16` single-word inputs smash `3.0` FULL ROUNDS**:
  - **`Δm[11] = MSB` (`c9`):** **`|corr| = 2^-3.55` (`493.9σ`, `~140` random pairs!)**
  - **`Δm[13] = MSB` (`c10`):** **`|corr| = 2^-3.56` (`492.5σ`)**
  - **`Δm[15] = MSB` (`c11`):** **`|corr| = 2^-3.56` (`492.4σ`)**
- *(Scope honesty: these `20`-bit linear masks act on the 16-word internal compression state `v[0..15]` before final feed-forward `v[i] ^ v[i+8]`; testing feed-forward-invariant `v[i] ^ v[i+8]` masks is a clean next step!)*

---

### 2. Wave 25D (`SHA-3` / `TurboSHAKE128` / `SHAKE128` / `Keccak-f[1600]`) — **Universal Local Maximality of `dim_3r = 2` Even at `c = 0` (All 25 Lanes Free!)**
- Extending our exact `3`-round collinear-support `dim_3r = 2` linear structure to `dim_3r >= 3` via `kissat` is **`UNSAT` in `0.010 s`** across **ALL three capacity regimes**:
  - `SHA3-256` (`c = 8`, `17` rate lanes): `UNSAT` (`0.0098 s`)
  - `TurboSHAKE128` / `SHAKE128` (`c = 4`, `21` rate lanes): `UNSAT` (`0.0101 s`)
  - Full unconstrained `Keccak-f[1600]` (`c = 0`, all `25` lanes free!): `UNSAT` (`0.0101 s`)!

---

### 3. Wave 25B (`ChaCha`) & Wave 25C (`SHA-256-r37` `n_eq = 3`)
- **`ChaCha` (`wave25b_chacha_6r_perm_and_ff5r.py`, `wave25b_chacha_6r_live.cpp`):**
  - `6`-round (`3.0` double-round) `ChaCha` permutation with `Col_lin_inv` top + `LAT_w = 1` bottom reaches `4.7σ` (`2^-10.76`) on `Col_inv(e[8].b31) -> c10` at `N = 2^26` (`< 6σ`).
  - **Feed-forward effect on `5`-round `ChaCha` (`N = 2^26`):** Raw state `s_5` reproduces `58.3σ` (`2^-7.14`), while adding the random unknown key `in[4..11]` into `s_5[4..11]` (keeping keystream strictly key-free!) drops the `20`-bit mask to `1.8σ` (`2^-12.19`) because modular carry from the unknown key words randomizes the non-LSB taps in `w4..11` (highlighting why RFC 8439's feed-forward shields multi-bit non-LSB masks!).
- **`SHA-256-r37` `n_eq = 3` (`wave25c_sha256_r37_backbone_collapse.py`):** 64-core automated backbone probing extracted **`31` forced literals in `p0`** (`v450..481 = 0x8041004d`, `v1090..1121 = 0x3200804d` on forced bits) and **`32` forced literals in `p1`** in `4.1 s`; the collapsed CNFs remain hard (`TO` at `15 s`), confirming non-trivial solver resistance beyond the forced carry prefix.
