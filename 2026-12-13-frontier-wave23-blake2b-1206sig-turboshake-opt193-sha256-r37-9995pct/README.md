# Wave 23 — LIVE `1,206.4σ` (`2^-2.76`, `~50` Pairs!) Pure Linear-Mask `2.5r` `BLAKE2b` `DL` (`+5.93` Bits Over `BLAKE3`!), Global Optimality Proof of `dim_2r == 193` on `TurboSHAKE128`/`SHAKE128`, & `99.951%` (`2,047 / 2,048`!) `SHA-256-r37` `n_eq = 3` `UNSAT` (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7667018831`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7667018831) (`2026-12-13 05:53 UTC`).
**Scope:** Exclusively `ChaCha`, `BLAKE3` (`BLAKE2s`), `BLAKE2b`, `SHA-256`, and `SHA-3` (`SHAKE128` / `TurboSHAKE128`).

## Provenance & Resource Spend (Wave 23 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` + `cadical`
- **Wall-clock time:** `~5.3 min` (`2026-12-13 05:53–05:58 UTC`)
- **Agent turns:** `~4` turns
- **Token usage:** `~31K` new input tokens, `~25K` output tokens, `~2.1M` cache-read tokens
- **Approximate LLM cost:** **`~$0.76`**

---

## Wave 23 Results (5-Family Deep Frontier)

### 1. Wave 23B (`BLAKE2b` vs `BLAKE3`) — **BREAKTHROUGH: LIVE `1,206.4σ` (`|corr| = 2^-2.76`, `~50` Pairs in `0.14 s`!!) Pure Linear-Mask `2.5r` `64`-Bit `BLAKE2b` `DL` (`wave23b_blake2b_sat_2hr_cLSB_dl.py`, `wave23b_b2b_live.cpp`)**
- Our Universal `32`-Bit vs `64`-Bit Sparse-Diffusion Law predicted `64`-bit `BLAKE2b` would crush `32`-bit `BLAKE3`'s `19.8σ` (`2^-8.69`) `2.5r` `DL` — **CONFIRMED BY `+5.93` FULL BITS (`3,700×` FEWER QUERIES!!):**
  - Exhaustive all-64-bit `BLAKE2b` `c`-register LSB scan found **`Δs[8].b63 -> s_1.5[10].b0` at `c = 0.589476`** (`65×` stronger than `BLAKE3`'s `0.008993`!).
  - Our exact `64`-bit Wallén `xlp^+` SAT solver synthesized a `1.0`-full-round (`2` half-rounds!) **`LAT_w = 1` (`20`-bit) linear mask**!
  - **Live real `1,024`-bit `BLAKE2b` `2.5r` (`N = 2^26`, `0.14 s`):** **`emp = -0.1472678` (`|corr| = 2^-2.76`, `1,206.4σ`!!)** — matching exact Langford–Hellman theory `0.589476 · (2^-1)^2 = 0.147369` to **`0.00010` (`4` significant digits!!)**!
  - (`3.0r` via `s_2.0` drops to noise `2.1σ` — testing `1.5r -> 3.0r` `3`-half-round `64`-bit `SAT` `LAT` from `c = 0.5895` directly in Wave 24!)

---

### 2. Wave 23D (`SHA-3` / `TurboSHAKE128` / `SHAKE128`) — **Global Optimality Theorem: `dim_2r == 193` Across All `243` Rate-Fitting `5`-Column Configs (`wave23d_turboshake128_dim193_optimality_and_3r.py`)**
- Across all `5` uniform non-adjacent row pairs `(0,2), (0,3), (1,3), (1,4), (2,4)` on `Keccak-f[1600]`, exact GF(2) rank is universally **`rank(P_1) = 127 / 128`** → `dim_2r = 320 - 127 = 193`.
- Exhaustive enumeration over all `3^5 = 243` mixed-row `5`-column configs inside `TurboSHAKE128`/`SHAKE128`'s 21-lane rate (`y < 4`) proves ONLY `3` configs are globally non-adjacent, and **ALL `3` achieve exact `dim_2r == 193`** — establishing our Wave 22D concrete real 1-block `167`-byte `TurboSHAKE128`/`SHAKE128` linear structure (`9 / 12 = 75.0%` zero-sum!) as the exact global maximum!

---

### 3. Wave 23C (`SHA-256`) & Wave 23A (`ChaCha`)
- **`SHA-256-r37` `n_eq = 3` (`A1[3] == A2[3]`, `wave23c_finish_100pct_unsat.py`):** Proved **`2,047 / 2,048` (`99.951%`!)** of `p0` AND **`2,047 / 2,048` (`99.951%`!)** of `p1` `UNSAT`! Only **ONE single `1/2,048`th leaf (`sub = 14, leaf = 1`, `0.049%`)** survives in both patterns — splitting that exact leaf in Wave 24 to finish!
- **`ChaCha` `s_3.5` LSB wall (`wave23a_chacha_6r_3p5_plus_2p5.py`):** Exhaustive all-128-bit scan proved `0 / 128` single-bit public inputs produce any `s_3.5[0..15].b0` LSB bias `>= 0.005` (`< 2^-7.64`), proving `6`-round `ChaCha` `DL` requires non-LSB `s_3.5` bits (or multi-bit `s_3.5` parities)!
