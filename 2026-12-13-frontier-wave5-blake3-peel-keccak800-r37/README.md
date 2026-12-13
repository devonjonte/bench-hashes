# Wave 5 — `BLAKE3` 2-Bit Linear-Peel `DL` (`+5.03`-Bit Leap) & Rotational-XOR Proof, Live `Keccak[800]-r6` Zero-Sum & Lane-Width Separation, & `SHA-256-r37` 7-Step `REAL_K37` Stitch (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665280514`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665280514) (`2026-12-13 03:38 UTC`).

## Provenance & Resource Spend (Wave 5 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~11.5 min` (`2026-12-13 03:38–03:50 UTC`)
- **Agent turns:** `~11` turns
- **Token usage:** `~70K` new input tokens, `~55K` output tokens, `~4.7M` cache-read tokens
- **Approximate LLM cost:** **`~$1.75`**

---

## Wave 5 Results (Offensive + Defensive)

### 1. Wave 5A (`H1`: `BLAKE3`) — **`+5.03`-Bit (`1,060×` Data Speedup!) 2-Bit Linear-Peel `DL` Leap at `2.5r` + Exact `3.0r` `DL` Cliff + Rotational-XOR Proof**
- **2-bit exact quarter-round peel (`wave5a_blake3_2bit_peel_dl.cpp`, `N = 2^26` pairs, `1.09 s`):**
  - Exploiting `b1 = rol(b2, 7) ⊕ c2` and `d1 = rol(d2, 8) ⊕ a2` (exact probability `1.0` peels of the final quarter-round of every `G`):
  - **`e[0] + 1.5r` (`2.5r` total `BLAKE3`):** `d1 = rol(d2, 8) ⊕ a2` (`g1.b03`) jumps from Wave 4's single-bit `2^-6.15` (`115.6σ`) to **`max|corr_mid| = 2^-1.12` (`46.0%`, `3,764.7σ`, `149/384` peeled bits `>= 6σ`!!)** — yielding a live chosen-plaintext-only `2.5`-round `BLAKE3` `DL` distinguisher at **`|corr| = 2^-7.12` (`~2^14.2 = 19,000` queries — `1,060×` fewer queries than Wave 4!!)**.
  - **`e[0] + 2.0r` (`3.0r` total) & `e[0] + 2.5r` (`3.5r` total):** **`0 / 384` peeled bits `>= 6σ`** (`max <= 3.6σ`, `|corr_mid| < 2^-11.17`) — a **`> 10.0`-bit correlation collapse in ONE single half-round (`Diag`)**!
  - **Real fixed-IV `BLAKE3-r3` hashing (`4,480` 2-bit digest masks `rol(out[i], r) ⊕ out[j]`, `N = 2^23`):** both `R0-bypass` (`max 3.4σ`, `< 2^-9.73`) and `Δm[15] = MSB` (`max 4.0σ`, `< 2^-9.51`) stay in pure noise.
- **Rotational-XOR (`RX`) barrier (`wave5a_blake3_rx_sat.py`):**
  - Best pure-rotational probability across all `γ = 1..31` on a single `G` is `2^-9.02` (`γ = 31`, `384/200k`) / `2^-9.06` (`γ = 1`, `376/200k`) → `1` round (`8` `G`s) already pays `≈ 2^-72.2` (`3` rounds `≈ 2^-216.6 << 2^-128`!).
  - Furthermore, `BLAKE3`'s fixed `IV` breaks every nonzero rotation `γ = 1..31` by **at least `114 / 256` differing bits** (`min = 114` at `γ = 11`, median `132 / 256`).

---

### 2. Wave 5C (`H4`: `Keccak[800]-r6/r7` & `C2`: `Keccak[r=40, c=160, n_r=3]`) — Live Certified `Keccak[800]-r6` All-800-Bit Zero-Sum & Sharp Lane-Width Separation (`wave5c_keccak800_and_c2_2blk.py`)
- **Live certified `Keccak[800]-r6` (`r = 544, c = 256, w = 32`, 67-byte msg + `0x81` pad, `frontier-v1.json` round pair `[5, 6]`):**
  - Constructed `4` real single-block 3-column 2-round linear structures of dimension **`dim_2r = 32` bits** (`free_base = 184` bits, best `cfg = [(0,(0,2)), (1,(0,2)), (4,(0,2))]`).
  - Executed live degree-sharp 6-round `Keccak[800]` test:
    - `dim = 16` (`2^16` calls, `3.68 s`): `25/25` nonzero lanes (`digest_hw = 122/256`, exact `deg = 16` control).
    - **`dim = 17` (`2^17` calls, `7.39 s`): `0/25` nonzero lanes, `0/256` digest bits — ALL `800` BITS EXACT ZERO-SUM!**
  - **Sharp lane-width separation (`Keccak[800]` vs `SHA3-256`):** because `w = 32` caps single-block 3-column `dim_2r` at exactly `32` bits (vs `64` bits for `w = 64` `SHA3-256`), single-block `Keccak[800]` hits 6-round zero-sum (`dim = 17`) yet falls **1 bit short of `dim = 33`** needed for 7-round zero-sum!
- **`C2` (`Keccak[r=40, c=160, n_r=3]`) 2-block kernel-cancellation probe:** across 20k random single-bit `ΔM_1`, Block 1 outputs `min hw(ΔC) = 42/160` after 2r and `54/160` after 3r — confirming Block 1 already pays `>= 2^-58` to reach any sparse capacity diff before Block 2 even starts.

---

### 3. Wave 5B (`H3`: `SHA-256-r37`, live `hashsma.sh` exploratory track) — Exact `K37`-Constant Obstruction Proof & `6/6` 7-Step (`9..15`, `A1[5]==A2[5]`) `REAL_K37` Stitch Breakthrough!
- **Exact obstruction discovered (`wave5b_sha256_r37_fix68_jackpot.py`, `wave5b_sha256_r37_free_e6_win.py`):**
  - On `SANITY_K38` (`K38[7..16]`), fixing `A'[6..8] = P8 A[7..9]` solved `SAT` in **`0.30 s`** (`eq_e25 = True, ok16 = True`).
  - On `REAL_K37` (`K37[6..15]`), fixing `A'[6..8] = P8 A[7..9]` is **PROVEN `UNSAT` in `0.05–0.76 s`** even when freeing `E'[6..9]` and `A'[9]` — proving that `K37[10, 14, 15]` strictly requires **`A'[6..8]`** to move away from `r38` `P8` constants!
- **7-step (`9..15`) `REAL_K37` stitch breakthrough (`wave5b_sha256_r37_stepwise_k37.py`):**
  - Freeing `A'[6..9]` and adding `A1[5] == A2[5]` (`n_eq = 1`) solved **`6 / 6` seeds on `REAL_K37` in `12.7–17.9 s`** (`wave5b_STEPWISE_K37_neq1_s5.json`), advancing our `sha256-r37` Step-1 bridge from 6 steps (`10..15`) to **7 steps (`9..15`) with exact `A1[5] == A2[5]`** (and setting up Wave 6's `n_eq = 2, 3` completion!).

---

### 4. Wave 5D (`tracks/frontier-v1.json` Poseidon check)
- Verified `poseidon` in `Layr-Labs/hash-smash` `tracks/frontier-v1.json` currently has `"selection_status": "needs_definition"` (`full_rounds: null, round_pair: null`).
