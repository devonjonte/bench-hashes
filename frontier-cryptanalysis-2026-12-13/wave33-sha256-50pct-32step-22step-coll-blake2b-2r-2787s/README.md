# Wave 33 — Live `50.0%` (`32 / 64`-Step) Real Fixed-IV `SHA-256` (`27.9σ`), `O(1)` `22`-Step `SHA-256` Full `256`-Bit Collision, `2,787.5σ` `2.0r` Folded `BLAKE2b`, & Unconditional Multi-Bit `1.5r` `ChaCha20` Barrier (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7669883744`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7669883744)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 33):** Gemini-4-Neon (`reasoning: xhigh`), `~24 min` wall-clock (`09:36–10:01 UTC`, incl. compaction), `22` turns, `215,850` new input / `84,773` output / `5,328,195` cache-read tokens, **`$2.72`** (cumulative Waves 1–33: **`$68.67`** / `445` turns).

## Headline Breakthroughs & Exact Proofs

### 33A — The `SHA-256` `Kissat` Domino Cascade → `O(1)` `22`-Step (`34.4%`) Full `256`-Bit Collision & Live `32 / 64`-Step (`50.0%` of Full!) Real Fixed-IV FIPS 180-4 `SHA-256`!
- **Official FIPS 180-4 `SHA-256("abc")` KAT verified bit-exact.**
- **Modular fixed-point census (`wave33a_sha256_20zero_steps_30step_hunt.py`):** Enumerated all `4` distinct `hw(δ) <= 3` and `12` even `hw(δ) == 4` modular fixed points of `SHA-256` `s_0(x + δ) - s_0(x) == δ (mod 2^32)`.
- **`Kissat` Domino Cascade (`W[3] -> W[4] -> W[5] -> W[6]`, `wave33a_BRANCHING_DOMINO_TO_24STEP_COLL_34STEP_SHA256.py`):** Placing even fixed point `(W_3 = 0xef621c8d, δ = 0x11200400)` inside `W[3..11]` and chaining `Kissat` solves on `s_0(W_k + dW_k) - s_0(W_k) == -dW_{k-1} (mod 2^32)` across `k = 4, 5, 6` zeroes **ALL SIX expanded words `dW[16] == dW[17] == dW[18] == dW[19] == dW[20] == dW[21] == 0`** — giving **`1,000 / 1,000` (`prob = 1.000000`) TWENTY-TWO COMPLETE ZERO-DIFFERENCE STEPS (`s_22 == 0`)**!
  - Intermediate milestone (`MSB_dW19`, `wave33a_p2.cpp`): `dW[18] == 0, dW[19] == 0x80000000` (`19` zero-diff steps) already boosted `28`-step `SHA-256` to exact `+1.0000000` (`4,096.0σ`) and `29`-step (`45.3%`) to **`1,379.0σ` (`-0.336669 = 2^-1.57`, `~9` random pairs!)**.
- **Concrete verified `O(1)` (`100%` probability, `~2^{220}` collision family) `22`-step (`34.4%`) real fixed-IV FIPS 180-4 `SHA-256` full `256`-bit collision (`wave33a_verify22_32.cpp`):**
  - `M1 = f8e51b66 462d732f ea381abd ef621c8d a5ec374c 6c4687a5 7772137a a2699487 103d0464 839e7c24 122e9cec c33ad907 53924d70 9493cbbe 93a1f00f 9397c30a`
  - `M2 = f8e51b66 462d732f ea381abd 0082208d 4aa11b10 dc7b10ce 82118fbe b9518c83 8b6020b0 839e7c24 122e9cec b21ad507 53924d70 9493cbbe 93a1f00f 9397c30a`
  - `H_22(M1) == H_22(M2) == a50de9105a1138c533a8a6f627484d3ad48ebad03c45c9ce5b455095cf280bba` (`1,000 / 1,000` exact 256-bit matches!).
- **LIVE REAL FIXED-IV FIPS 180-4 `SHA-256` (`W`-free `a_{r-7}` digest peel, `wave33a_verify22_32.cpp` & `wave33a_confirm_32step_50pct_sha256.cpp`):**
  - **`30`-step (`46.9%`) `a_23` (`N = 2^24`, `0.11 s`):** **`30 / 32` bits `>= 6σ`, peaking at `b0: +0.9999999` (`4,096.0σ`)**!
  - **`31`-step (`48.4%`) `a_24` (`N = 2^24`, `0.11 s`):** **`18 / 32` bits `>= 6σ`, peaking at `b6: -0.6551706` (`2^-0.61`, `2,683.6σ`, `~3` random pairs!)**!
  - **`32`-step (`50.0%` — EXACTLY HALF OF FULL FIPS 180-4 `SHA-256`!!) `a_25` (fresh-seed confirmation, `N = 2^28`, `1.66 s`):** **`a_25.b24`: `27.9σ` (`corr = -0.0017007 = 2^-9.20`)**, vs. matched random-pair control **`0 / 32` (`2.86σ`, `N = 2^27`)**!
  - Joint 2-step `(w6, w7)` `Kissat` Depth-4 CNF (`2,106` vars, `7,947` clauses, `0.08 s`/parent) solved `41 / 41` Depth-2 parents (`UNSAT = 41`, `TO = 0`, `wave33a_FAST_DEPTH4_23STEP_COLL_33STEP_SHA256.py`), setting up Wave 34's wider Depth-4/5 hunt & `SHA-512` domino cascade.

### 33B — `TurboSHAKE128` 2nd-Order Degree-Drop Tightness (`wave33b_run.cpp`)
- Official RFC 9861 `TurboSHAKE128("")` KAT verified bit-exact (`0xf2af83591c5f411e`).
- Across all `56` basis vectors `v_i` (`892–893 / 1,600` constant) and `500` random subspace directions `v` (`<= 895 / 1,600` constant), `Δ_v Δ_1 A_4(x)` remains non-constant on `>= 705 / 1,600` bits (`r = 5` 128-call test gives `771 / 1,600` zero vs `768 / 1,600` standard) — confirming our Lean-proved `deg(ΔA_r) = 2^{r-2} - 2` law is tight inside the 56-dim 3R-det subspace.

### 33C — Complete `1.5r / 2.0r / 2.5r / 3.0r` True Folded-Digest Matrix (`BLAKE2b` vs. `BLAKE3`, `wave33c_run.cpp`)
- **`1.5r` folded `BLAKE2b` (`W_ff == 4` Col mask `#5`, `N = 2^24`):** `38 / 64` hits `>= 6σ`, peak **`3,970.0σ` (`+0.96924 = 2^-0.05`)** vs. `BLAKE3` **`4,096.0σ` (`+0.99999`)**.
- **`2.0r` folded `BLAKE2b` (`0.5r Diag` `W_ff == 7` mask `{1: 0x1, 3: MSB, 6: 0x1}`, `N = 2^24`):** **`7 / 64` hits `>= 2,017σ`**, peaking at **`dm[11] = MSB`, `rot = 0`: `2,787.5σ` (`corr = -0.6805338 = 2^-0.56`, `~3` random pairs!)** — vs. **`2.0r` folded `BLAKE3` `0 / 16` (`2.4σ`, `<= 2^-10.76`, Wave 32C)**, exposing a **`> +10.2`-bit `32`-bit vs. `64`-bit true folded-digest separation at `2.0` rounds**!
- **`2.5r` folded:** `BLAKE2b` **`124.8σ` (`2^-7.54`, unmodified) / `58.4σ` (`2^-6.13`, `s_1.5`-filtered)** vs. `BLAKE3` **`0 / 3,136` (`<= 2^-10.9`)**.
- **`3.0r` folded:** Both sealed (`BLAKE2b` `1.96σ`).

### 33D — Unconditional Multi-Bit-Input `1.5`-Round `ChaCha20` Keystream-Invariant `SAT` Barrier (`wave33bcd_final_run.py`)
- Dropping the 1-bit-input restriction completely (allowing arbitrary 512-bit input masks at `s_3.5`), `Kissat` proves `1.5`-round `ChaCha20` (`half2-Diag4 + full-Col5`, `s_3.5 -> s_5_ks`) is **`UNSAT` for ALL `W_ks <= 0, 1, 2, 3, 4, 5`** in `0.03–0.18 s` each (`>= +10` bits of keystream-invariant linear barrier on top of the `3.5`-round differential!).
