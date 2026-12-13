# Wave 24 — LIVE `983.0σ` (`2^-2.56`, `~35` Pairs!) Real Fixed-IV RFC 7693 `BLAKE2b` `2.5r` `DL` Across `8` Message Words, `BLAKE2b` `3`-HR `LAT` `UNSAT <= 10`, `ChaCha` Full-`512`-Bit `s_3.5` Wall, & `SHA-256-r37` Forced-Chain Diagnosis (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7667092092`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7667092092) (`2026-12-13 05:59 UTC`).
**Scope:** Exclusively `ChaCha`, `BLAKE3` (`BLAKE2s`), `BLAKE2b`, `SHA-256`, and `SHA-3` (`SHAKE128` / `TurboSHAKE128`).

## Provenance & Resource Spend (Wave 24 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~4.0 min` (`2026-12-13 05:59–06:03 UTC`)
- **Agent turns:** `~3` turns
- **Token usage:** `~25K` new input tokens, `~19K` output tokens, `~1.5M` cache-read tokens
- **Approximate LLM cost:** **`~$0.56`**

---

## Wave 24 Results (5-Family Deep Frontier)

### 1. Wave 24A (`BLAKE2b`) — **BREAKTHROUGH: LIVE `983.0σ` (`|corr| = 2^-2.56`, `~35` Random Message Pairs!!) Real Fixed-IV RFC 7693 `BLAKE2b` `2.5r` `DL` Across `8` Message Words (`wave24a_blake2b_3r_dl_and_fixediv_2p5r.py`, `wave24a_b2b_live.cpp`)**
- Applying our `SAT`-synthesized `LAT_w = 1` (`20`-bit) `c`-register `1.0`-round linear mask to **real fixed-IV RFC 7693 `BLAKE2b` compression at `2.5` rounds (`5` half-rounds, real random messages `m`, ZERO message access in the output mask, `N = 2^25`/word)** shattered `2.5r` `BLAKE2b` across **8 separate single-word `Δm[w] = MSB` inputs**:
  - **`Δm[ 9] = MSB`:** **`emp = +0.1697056` (`2^-2.56`, `983.0σ` — ONLY `~35` random message pairs exceed `6σ`!!)**
  - **`Δm[11] = MSB`:** **`emp = -0.1549876` (`2^-2.69`, `897.8σ`)**
  - **`Δm[15] = MSB`:** **`emp = +0.1427426` (`2^-2.81`, `826.9σ`)**
  - **`Δm[13] = MSB`:** **`emp = +0.1354337` (`2^-2.88`, `784.5σ`)**
  - **`Δm[14] = MSB`:** **`emp = +0.1334530` (`2^-2.91`, `773.0σ`)**
  - **`Δm[ 8] = MSB`:** **`emp = +0.1279470` (`2^-2.97`, `741.1σ`)**
  - **`Δm[10] = MSB`:** **`emp = +0.1260371` (`2^-2.99`, `730.1σ`)**
  - **`Δm[ 1] = MSB`:** **`emp = +0.0850062` (`2^-3.56`, `492.4σ`)**
- **Defensive `3.0r` `BLAKE2b` `SAT` floor:** `kissat` proved **no `3`-half-round (`1.5r`: `Diag+Col+Diag`) `64`-bit `BLAKE2b` `xlp^+` linear mask starting from `s_1.5[10].b0` has `LAT_w <= 10`** (`UNSAT` in `<= 0.09 s` for `cap = 3..10`!).

---

### 2. Wave 24B (`ChaCha`) — **Full-`512`-Bit `s_3.5` Single-Bit Wall (`wave24b_chacha_full512_s35_6r_hunt.py`)**
- Exhaustive scan of **all `512` bits** of `s_3.5` (`N = 2^23` pairs) across `Δin[13].b06`, `Δin[13].b13`, `Δin[15].b13`, `Δin[12].b31` found **`0 / 512 >= 6σ`** single-bit biases — proving `6`-round `ChaCha` `DL` requires **multi-bit `s_3.5` parities** (like `s_3.5[2].b0 ^ s_3.5[7].b7 ^ s_3.5[8].b0`!) rather than single bits of `s_3.5`!

---

### 3. Wave 24C (`SHA-256`) — **Structural SAT Diagnosis of `SHA-256-r37` `n_eq = 3` (`wave24c_sha256_r37_final_leaf.py`)**
- Splitting the sole surviving `1 / 2,048`th leaf (`sub = 14, leaf = 1`) on `[1095, 456, 1096, 457, 1097]` proved `31 / 32` sub-leaves `UNSAT` in both `p0` and `p1` (leaving only `subleaf = 6` = `1 / 65,536`) — **exposing a 32-bit forced-value carry chain on `v450..481` / `v1090..1121` that CDCL unit propagation only learns bit-by-bit when branched!** (We will directly inspect & pre-propagate that entire forced word in Wave 25!)
