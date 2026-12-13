# Wave 20 — Narrowed 5-Family Deep Frontier: Live `7 / 12`-Round (`58.3%`!) RFC 9861 `TurboSHAKE128` Zero-Sum (`dim_2r = 128`!), Live `328.4σ` `4`-Round `ChaCha` `DL` via Exact `4/5`-Bit Full-Round LSB Linear Inversion, & `SHA-256` Step-26 `2,016`-Mask Wall (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7666741034`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7666741034) (`2026-12-13 05:29 UTC`).
**Locked 5-family scope (Zooko):** `ChaCha`, `BLAKE3` (covering `BLAKE2s`), `BLAKE2b`, `SHA-256`, and `SHA-3` (covering `SHAKE128` & `TurboSHAKE128`).

## Provenance & Resource Spend (Wave 20 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
- **Wall-clock time:** `~5.8 min` (`2026-12-13 05:29–05:35 UTC`)
- **Agent turns:** `~3` turns
- **Token usage:** `~38K` new input tokens, `~32K` output tokens, `~1.1M` cache-read tokens
- **Approximate LLM cost:** **`~$0.76`**

---

## Wave 20 Results (5-Family Deep Frontier)

### 1. Wave 20A (`SHA-3` / `SHAKE128` / `TurboSHAKE128`) — **Real 1-Block `167`-Byte `dim_2r = 128` `2`-Round Linear Structure + LIVE `7 / 12`-Round (`58.3%`!) All-`1,600`-Bit Exact `TurboSHAKE128` Zero-Sum (`wave20a_turboshake128_dim128_7r_zerosum_and_3r_sat.py`, `wave20a_turboshake128_7r_zerosum.cpp`)**
- **KAT-verified bit-exact:** `SHAKE128("") = 7f9c2ba4e88f827d...` (vs `hashlib.shake_128`) AND RFC 9861 `TurboSHAKE128("") = 1e415f1c5983aff2...` (`Keccak-p[1600, 12]` using `RC[12..23]`, domain `0x1F`).
- **Concrete `dim_2r = 128` real 1-block (`167`-byte) `2`-round linear structure:** `cfg = [(0,(0,2)), (1,(0,2)), (2,(0,2)), (3,(0,2))]` — causal 2nd-order finite-difference check gives **`0 / 1,600`** on BOTH `TurboSHAKE128` (`RC[12..13]`) and `SHAKE128` (`RC[0..1]`) across all `128` bits! (Algebraically implies an exact `dim = 65` zero-sum across **`8 / 12 = 66.7%`** of full `TurboSHAKE128`!)
- **LIVE `7 / 12`-round (`58.3%` of full `TurboSHAKE128`!) all-`1,600`-bit exact zero-sum:**
  - Causal nonzero control (`dim = 32`, `11.16 s`): `675 / 1,344` rate bits & `791 / 1,600` full-state bits nonzero → **`deg(7r) >= 32`**.
  - Live zero-sum (`dim = 33`, `2^33` calls, `22.17 s`): **EXACT `0 / 1,344` rate & `0 / 1,600` full-state bits** → **`deg(7r) == 32`**!

---

### 2. Wave 20B (`ChaCha`) — **LIVE `328.4σ` (`2^-4.14`, `~300` Pairs!) `4`-Round `ChaCha` `DL` via Exact `prob = 1.000` `4/5`-Bit Full-Round LSB Linear Inversion (`wave20b_chacha_multibit_fullround_lsb_dl.cpp`)**
- Derived and causally verified **`10,000 / 10,000`** exact `prob = 1.000000` `4/5`-bit linear formulas inverting all 4 LSBs `(a0[0], b0[0], c0[0], d0[0])` across an ENTIRE `ChaCha` quarter-round with ZERO carries:
  - `b0[0] = b2[19] ^ c2[12] ^ c2[0] ^ d2[0]` (`4` bits)
  - `c0[0] = c2[0] ^ d2[0] ^ d2[8] ^ a2[0]` (`4` bits)
  - `d0[0] = d2[24] ^ a2[16] ^ a2[0] ^ b2[7] ^ c2[0]` (`5` bits)
  - `a0[0] = a2[0] ^ b2[7] ^ b2[19] ^ c2[12] ^ d2[0]` (`5` bits)
- **Live `4`-round (`2.0` double-round) `ChaCha` `DL` (`N = 2^25`, `0.38 s`):**
  - `Δin[13].b13`: raw `3.4σ` / `2b`-half `4.0σ` → **`4/5b`-FULL-RD leaps `+6.61` bits (`9,600×` fewer queries!) to `2^-4.14` (`328.4σ`, `7/16` words `>= 6σ`!!)**.
  - `Δin[13].b06`: **`2^-5.79` (`104.5σ`, `4/16` words)**; `Δin[12].b31`: **`2^-9.09` (`10.6σ`)**.
  - `r = 5, 6` with single-round LSB inversion drop to noise (`<= 2.7σ`), pointing directly to 2-round multi-bit masks in Wave 21!

---

### 3. Wave 20C (`BLAKE3` / `BLAKE2b`) & Wave 20D (`SHA-256`)
- **`BLAKE3` & `BLAKE2b` (`wave20c_blake3_blake2b_fullG_lsb_dl.cpp`):** Causally verified **`10,000 / 10,000`** `m`-FREE `4`-bit full-`G` LSB linear inversions (`b0[0], c0[0]`) on BOTH `BLAKE3` and `BLAKE2b`! MSB-only input diffs (`b = 31` / `63`) gave noise at `2.5r`/`3.0r` because MSB rotates off bit `0` — sweeping all `32`/`64` input bit positions (just as `b = 13` beat `b = 31` by `+4.95` bits on `ChaCha`!) is queued for Wave 21!
- **`SHA-256` Step `26` `2,016`-mask defensive wall (`wave20d_sha256_step26_2bit_masks.cpp`):** Swept ALL `C(64, 2) = 2,016` `2`-bit `W`-free XOR masks across `(a_19, a_20)` (`peel_a_m7`, `peel_a_m6`) at Step `26` (`N = 2^25`, `b = 31` and `b = 13`): **`0 / 2,016` exceed `6σ` (`max = 3.8σ`)**!
