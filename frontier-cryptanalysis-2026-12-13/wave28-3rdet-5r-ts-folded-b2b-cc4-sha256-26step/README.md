# Wave 28 — Four-Family Live Black-Box Breakthroughs (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7668333392`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7668333392)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM, `kissat` + OpenMP C++, 100%-disjoint per-thread `splitmix64` seeds verified with fresh-seed controls)
**Model & spend (Wave 28):** Gemini-4-Neon (`reasoning: xhigh`), `~45 min` wall-clock (incl. 1 compaction cycle), `27` turns, `300,134` new input / `185,837` output / `7,517,294` cache-read tokens, **`$4.82`** (cumulative Waves 1–28: **`$53.25`** / `332` turns).

## Headline Breakthroughs & Defensive Proofs

### 28A — `TurboSHAKE128` & `SHAKE128`: 3-Round Exact Deterministic Linearization → `2,048.2σ` Single-Bit `5 / 12` (`41.7%`) Black-Box Differential-Linear (`~4` Pairs!) & `6`-Round (`50.0%`) Defensive Wall
- **3-Round Exact Affine Linearization (`wave28a_100PCT_3R_DET_AND_6R_HUNT.py`):** Combining our globally optimal `dim_2r = 193` 2-round linear structure with our clean 6-bit `L = 3` `RHO`-cycle, solving all `12 / 12` `B_1` neighbor equations on `base_A0`'s `372` free constant bits (`0` inconsistencies), and solving `129 / 131` exact `B_2` linearization equations (including `len(xs) == 2` active pairs) leaves **`54` (`TurboSHAKE128`) / `55` (`SHAKE128`) free random message dimensions** with **100.000% exact constant `hw(ΔA_3) == 64` across `2,048 / 2,048` pairs (`prob = 1.000000` through THREE complete rounds `R0 + R1 + R2`)**!
- **State-wide `A_4` explosion:** Boosts exact `|corr| == 1.0000` bits at round 4 (`A_4`) by `10.1×`, from `88` (Wave 26A) up to **`892 / 1,600` (`55.75%` of the entire 1,600-bit state)**.
- **Live single-bit `5 / 12`-round (`41.7%` of full!) real fixed-IV 1-block `167`-byte `TurboSHAKE128` (`wave28a_a5_scan_clean.cpp`, `N = 2^24`):**
  - **`21 / 1,600` single bits `>= 1,022σ`** (`19` inside the public Squeeze-0 rate `lanes 0..20`), peaking at **exact `+0.500059` (`2^-1.00`, `2,048.2σ`, `~4` message pairs)** on `ln10.b55` and `+0.500001` (`2,048.0σ`) on `ln17.b0` (`+2.99` bits / `64×` fewer queries than Wave 26A, dropping from a 2-bit parity to a **single output bit**).
  - **Inside the first 256 bits (`lanes 0..3` digest prefix):** **`4 / 256` single bits at exact `±0.2500` (`2^-2.00`, `~16` pairs)**: `ln2.b28` (`+0.24997`, `1,023.9σ`), `ln2.b32` (`+0.25025`, `1,025.0σ`), `ln3.b10` (`+0.25042`, `1,025.7σ`), `ln3.b63` (`-0.24987`, `1,023.5σ`).
- **Defensive barriers (`5.5r` & `6.0r = 50.0%`):**
  - Exact 3-round linear-code dimension on 1,336 real 1-block rate bits (`wave28a_p0p1p2_6r_turboshake.py`): `dim(C_{012}) = 386`, `dim(C_{0123}) = 67`; `Kissat` proves `C_{012}` **`UNSAT` for `hw <= 6` (`3.64 s`) and `hw <= 8` (`9.33 s`)**.
  - Exact 2-round `χ`-`LAT` (`A_4 -> A_6`, lanes `0..20`, `wave28a_BREAK_6R_50PCT_FROM_DET892.py`): from `det_892(A_4)` **`UNSAT <= 5`** (`8.33 s`, `<= 2^-12`) on both `TurboSHAKE128` and `SHAKE128` (`cap_w = 6, 7` timed out at `20 s`).
  - Live 64-core silicon (`wave28a_SCAN_ALL_A5_CPKERNELS_FOR_6R_50PCT.py` & `wave28a_b5a6_clean.cpp`): `0 / 3,200` 2-bit `A_5` CP-kernels `>= 6σ` at `N = 2^24`; `0 / 1,600` single bits at `5.5r B_5` (max `4.10σ`) and `6.0r A_6` (max `3.65σ`, `<= 2^-11.63`) at `N = 2^27` (`5.20 s`).

### 28B — `BLAKE2b` & `BLAKE3`: Complete `W_ff == 4` Enumeration → `124.8σ` (`2^-7.54`) True Black-Box Folded `2.5r` `BLAKE2b` vs. `0 / 576` Sealed `2.5r` Folded `BLAKE3`
- **Exhaustive Wallén `SAT` enumeration (`wave28b_folded_blake2b_blake3_all_wff4.py`):** Proves `W_ff <= 3 UNSAT` on both `BLAKE2b` and `BLAKE3`, and enumerates **ALL distinct `W_ff == 4` feed-forward-invariant (`v[i]^v[i+8]`) `0.5r Col` output masks**: **exactly `6` on `BLAKE2b` (64-bit)** and **exactly `9` on `BLAKE3` (32-bit)**.
- **Live `+2.65`-bit (`39×` fewer queries) leap on true black-box folded-digest (`y[i] = v[i]^v[i+8]^IV[i]`) `2.5r` RFC 7693 `BLAKE2b` (`wave28b_folded_scan_clean.cpp`):**
  - Scan across all `16 × 4 × 6 = 384` `(dm, col, mask)` triples (`N = 2^24`): **`6` hits `>= 9.2σ`** across `dm[11]` and `dm[15]`.
  - Fresh-seed confirmation (`N = 2^29 = 536M` pairs, `1.23 s`, `dm[11] = MSB`, `mask #5 = (0x38001, 0x30002)`): **Target `col 3` = `124.8σ` (`corr = -0.0053852 = 2^-7.54`, `~34,500` pairs)** vs. control columns `0.5σ` (`col 0`), `0.9σ` (`col 1`), `0.6σ` (`col 2`).
- **True folded-digest `32`-bit vs. `64`-bit separation:** Exhaustive scan across ALL `16 × 4 × 9 = 576` `(dm, col, W_ff=4)` triples on true black-box folded `2.5r` (`35.7%`) `BLAKE3` at `N = 2^26` (`67.1M` pairs each): **`0 / 576` hits `>= 6σ` (max `4.21σ`, `<= 2^-10.93`) → `>= +3.39`-bit live folded-digest separation**!
- *(Causal-testing note: fresh-seed confirmation caught a `splitmix64` thread-seed stride-1 overlap bug in the initial draft scan; fixed to `rng = splitmix64(base ^ (tid+1)*0xd1b54a32d192ed03ULL)` and re-verified cleanly across Wave 28A–28D.)*

### 28C — `ChaCha20` & `Salsa20`: Live `222.0σ` (`2^-5.21`) Unknown-Key Black-Box `4`-Round `ChaCha20` Keystream & Complete `W_ks <= 1` Boundaries
- **Breakthrough on unknown-key black-box `4`-round RFC 8439 `ChaCha20` keystream (`wave28c_chacha4r_and_salsa6r_targeted.py`, `wave28d_run.cpp`):**
  - Exact `SAT` enumerates all `4` `W_ks == 0` `Diag4` keystream-invariant peels (using public words `{0..3, 12..15}` subtracted from keystream `Z` plus LSB-only on secret key words `{4..11}`), shattering Wave 26C's `0 / 64` single-bit wall across **`39` `(in_bit, mask)` pairs**.
  - Fresh-seed confirmation (`N = 2^26`, `0.12 s`, `in[14].b13`, `Diag4` mask `#2 = {2: 0x1, 8: 0x1, 13: 0x101}`): **`222.0σ` (`corr = +0.0270993 = 2^-5.21`, `~1,360` pairs)** vs. control masks `#0: 2.6σ`, `#1: 3.5σ`, `#3: 5.7σ`.
- **Complete `W_ks <= 1` 1-bit-in boundaries (`wave28c_salsa6r_chacha5r_live_ks.py`):**
  - `ChaCha20` `Col5` (`5r`): exactly `4` `W_ks <= 1` 1-bit-in masks (`0` at `W_ks = 1`); live `0 / 512` `>= 6σ` (`N = 2^23`, max `3.45σ`, `<= 2^-9.71`).
  - `Salsa20` `Row6` (`6r`): `70` `W_ks <= 1` 1-bit-in masks (`5` at `W_ks = 0`, `65` at `W_ks = 1`); live `0 / 8,960` `>= 6σ` (`N = 2^23`, max `4.17σ`, `<= 2^-9.44`), and internal `s_5` has `0 / 65,536` single-bit hits `>= 7σ` at `N = 2^22`.
  - Confirms **`Salsa20` `5r` (`198.0σ`, `2^-3.37`) vs. `ChaCha20` `4r` (`222.0σ`, `2^-5.21`) = `+1` full round and `+1.84` bits separation even with optimal `W_ks == 0` peels on both ciphers!**

### 28D — Real Fixed-IV FIPS 180-4 `SHA-256`: Exact `W[2..10]` Zero-`dW[16]` Local Collision → `3,846.3σ` (`2^-1.59`, `~9` Pairs!) Live `26`-Step (`40.6%`) Black-Box `W`-Free Peel
- **Deterministic 9-word local collision (`wave28d_SHA256_STEP26_27_LOCAL_COLLISION_BREAKTHROUGH.py`, `wave28d_27step.cpp`):** Injecting `dW[2] = 2^b`, enforcing `a_4[b] = a_5[b] = a_2[b]` (`de_5 = de_6 = 0`) and `e_9[b] = 1` (`dCh_9 = 0 => dW[9] = 0 => dW[16] = 0`), and solving `W2[3..10]` deterministically yields **`1,000 / 1,000` (`prob = 1.000000`) exact state equality entering Step 17 (`d(a_17..h_17) == 0` AND `dW[16] == 0`)** — delaying the first state difference 2 full steps past `W[15]`.
- **Live `26`-step (`40.6%` of full FIPS 180-4!) real fixed-IV `SHA-256` black-box `W`-free `a_19` peel (`wave28d_27step.cpp`):**
  - `25`-step `a_18`: exact `+1.0000000` (`2,048.0σ`, `29 / 32` bits `>= 6σ`, zero filtering!).
  - **`26`-step `a_19` (`327 / 1,024` `(b, ob)` pairs `>= 6σ`):** Fresh-seed confirmation (`N = 2^27`, `0.84 s`, `b = 31 -> a_19.b11`): **`3,846.3σ` (`corr = +0.3319961 = 2^-1.59`, `~9` random pairs!!)**!
- **Defensive barrier at Step 27 (`42.2%`):** Exhaustive `32 × 32` scan (`N = 2^22`, `1.25 s`) gives `0 / 1,024` `>= 6σ` (max `3.0σ`, `<= 2^-9.39`), and `dW[15]` Step-15..17 message modification at Step 26 gives `0 / 1,024` (max `2.99σ`).
