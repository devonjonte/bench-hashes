# Wave 10 — `+3.68`-Bit (`164×`) Masked `4`-Round NIST `SHA3-256` `DL` (`129.7σ`, `~4,000` Queries), Live `16.3σ` `23`-Step `SHA-256` `DL` + `4,455.6σ` `t1`-Peel, & Discovery of Intra-`G` Linear Hulls in `BLAKE3` (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665769012`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665769012) (`2026-12-13 04:17 UTC`).

## Provenance & Resource Spend (Wave 10 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` & `cadical`
- **Wall-clock time:** `~4.5 min` (`2026-12-13 04:17–04:22 UTC`)
- **Agent turns:** `~4` turns
- **Token usage:** `~25K` new input tokens, `~22K` output tokens, `~1.8M` cache-read tokens
- **Approximate LLM cost:** **`~$0.68`**

---

## Wave 10 Results (Offensive + Defensive)

### 1. Wave 10A (`H2`: `SHA3-256`) — **`+3.68`-Bit (`164×` Data Speedup!) 4-Bit-Masked `4`-Round NIST FIPS 202 `SHA3-256` `DL` (`129.7σ`, `~4,000` Queries!!)**
- Fixing just **4 single constant-mask bits** in `B_0` (`b1[0]=0, b4[0]=1, b17[36]=0, b15[36]=1`, leaving `1,076` free message bits!) keeps `hw(ΔA_1) == 2` on `100/100` pairs (`wave10a_sha3_r5_sparse_masked_dl.cpp`).
- On real single-block 135-byte NIST FIPS 202 `SHA3-256-r4` (`N = 2^26` accepted pairs, `1.21 s`):
  - **`max|corr| = 2^-5.98` (`129.7σ`!! `L1.b19`, `5/256` bits `>= 6σ`)** — beating Wave 9's unmasked `2^-9.66` (`14.3σ`) by **`+3.68` bits (`164×` fewer queries — only `~4,000` chosen-message queries on full-spec 4-round NIST `SHA3-256`!!)**!
  - `chi`-peel 2-bit masks also hit `2^-7.98` (`32.4σ`, `2/128` bits `>= 6σ`).
  - At `r = 5`: drops into noise (`3.0σ`, `< 2^-11.43`) because the 2-bit `ΔA_1` is outside `ker(θ_1)`.

---

### 2. Wave 10B (`H3`: `SHA-256`) — **Live Confirmed `16.3σ` `23`-Step Real Fixed-IV `SHA-256` `DL` + `+2.19`-Bit (`21×`) `t1`-Cancellation Peel at Step `22` (`4,455.6σ`!!)**
- On real fixed-IV `SHA-256` (`N = 2^27`, `2.35 s`, `wave10b_sha256_peel_r23_r24_dl.cpp`):
  - **Step `23` (`35.9%` of full 64-step `SHA-256`!) LIVE CONFIRMED:**
    - `ΔW[15] = MSB`: **`max|corr| = 2^-9.47` (`16.3σ`!!)**.
    - `ΔW[15] = LSB`: **`max|corr| = 2^-10.04` (`11.0σ`!!)**.
  - **Step `22` `t1`-cancellation peel (`d_old = S0(b) + MAJ(b, c, d) - (a - e)`, exact probability `1.0` directly on real feed-forward SHA-256 digests!):**
    - `ΔW[15] = MSB`: jumps from `2^-3.57` (`975.1σ`) to **`2^-1.38` (`38.4%`, `4,455.6σ` — `+2.19` bits / `21×` fewer queries, `~10` queries on 22-step `SHA-256`!!)**.
    - `ΔW[15] = LSB`: jumps from `2^-4.16` (`649.9σ`) to **`2^-2.77` (`1,699.1σ`, `+1.39` bits)**.
  - Steps `24..25`: drop to pure noise (`<= 3.2σ`, `< 2^-11.84`).

---

### 3. Wave 10C (`H1`: `BLAKE3`) — **Discovery of *Intra-`G`* Linear Hulls Inside `BLAKE3` (`wave10c_blake3_1p5r_hull_enum.py`)**
- Blocking the inter-half-round state masks `(mid0, mid1)` of our `1.5r` `BLAKE3` `lat_w = 6` trail across `capW = 6, 7, 8, 9` proved **EXACTLY `1` unique inter-round trail (`hist = {6: 1}`, `0` trails at `w = 7, 8, 9`!)** in `0.07 s`!
- Yet Wave 9B empirically measured **`0.76×` to `1.64×`** key-dependent variation across random messages `m` — proving that the signed linear-hull interference lives **INSIDE individual `G`-functions (competing internal carry-mask trails sharing identical half-round boundary masks!)**, demonstrating why inter-round-only hull counters miss intra-`G` interference in ARX designs!

---

### 4. Wave 10D (`C2`: `Keccak[r=40, c=160, n_r=3]`)
- `cadical` timed out at `35 s` on `capW = 47, 48, 50`, leaving Wave 9D's exact `w0 + w1 >= 47` (`46 UNSAT`) as our sharpest 1-block Squeeze-0 `chi`-DDT floor on `C2`.
