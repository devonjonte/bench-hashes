# Wave 6 — Real Fixed-IV `BLAKE3` Algebraic-Degree Saturation Cliff (`1.5r → 2.0r`), Exact `Keccak` `chi`-DDT Scaling Law (`16 → 18 → 19 → 20`), & `SHA-256-r37` 8-Step `REAL_K37` Stitch (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665432060`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665432060) (`2026-12-13 03:50 UTC`).

## Provenance & Resource Spend (Wave 6 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` & `cadical`
- **Wall-clock time:** `~7.5 min` (`2026-12-13 03:50–03:58 UTC`)
- **Agent turns:** `~6` turns
- **Token usage:** `~35K` new input tokens, `~25K` output tokens, `~2.6M` cache-read tokens
- **Approximate LLM cost:** **`~$0.88`**

---

## Wave 6 Results (Offensive + Defensive)

### 1. Wave 6B (`H1`: `BLAKE3` Real Fixed-IV Hashing) — **Instant `deg >= 28` Saturation Cliff Between `1.5r` and `2.0r` (`wave6b_blake3_cube_integral.cpp`)**
Tested across two independent random base messages (so random expectation is `128/512` state bits, `64/256` digest bits):
- **`1.0` round (`R0`):** exact **`512/512` state (`256/256` digest) ZERO-SUM** across all separable `Diag-my` MSB/LSB cubes (`dim = 4..28`).
- **`1.5` rounds (`R1 Col`):** **`510/512` state (`254/256` digest!!) exact zero-sum at `dim = 4` (`16` calls!)**, `496/512` at `dim = 8`, `418/512` at `dim = 12`, `388/512` at `dim = 16`, `332/512` at `dim = 28`.
- **`2.0` rounds (`R1 Diag`):** **INSTANT TOTAL ALGEBRAIC-DEGREE SATURATION PAST `deg >= 28` IN ONE SINGLE HALF-ROUND!** Even at `dim = 28` (`2^28 = 268M` calls, `1.19 s`), `2.0r` drops straight to random baseline (`119/512` state, `66/256` digest) across ALL 12 cube families (`MSB`, `LSB`, single-word `m[15]`, all-16-word MSB).
- **Cross-family defensive contrast (`ARX` vs `SPONGE`):**
  - `BLAKE3` (ARX): 32-bit carry chains explode algebraic degree past `28` by **`2.0` rounds** (`28%` of full 7r), while its deepest distinguisher is our **Boomerang (`3.0r` live at `2^-19.79`)**.
  - `SHA3-256` (Keccak sponge): quadratic `chi` bounds degree strictly as `2^r` → **live `7`-round zero-sum (`dim = 33`)**, while its differential/boomerang trails hit hard walls earlier.

---

### 2. Wave 6C (`C2` & `H4`: `Keccak-f[25..800]`) — **Exact `chi`-DDT Minimum Differential Weight Scaling Law (`wave6c_keccak_chi_ddt_scaling.py`, `wave6c_r3_cutoffs.py`)**
Exact 5-bit `chi` DDT encoding (`REM_BAD = 256`, exact `w ∈ {0, 2, 3, 4}`) proved via `kissat`:

| Permutation | Lane width `w` | Exact `R = 2` min weight | **Exact `R = 3` min weight** |
|---|---|---|---|
| `Keccak-f[25]` | `w = 1` | **`8`** (`7 UNSAT`, `8 SAT`) | **`16`** (`15 UNSAT`, `16 SAT`) |
| `Keccak-f[50]` | `w = 2` | **`8`** (`7 UNSAT`, `8 SAT`) | **`18`** (`17 UNSAT`, `18 SAT`) |
| `Keccak-f[100]` | `w = 4` | **`8`** (`7 UNSAT`, `8 SAT`) | **`19`** (`18 UNSAT`, `19 SAT`) |
| `Keccak-f[200]` | `w = 8` | **`8`** (`7 UNSAT`, `8 SAT`) | **`20`** (`19 UNSAT`, `20 SAT`!) |
| `Keccak-f[400]` | `w = 16` | **`8`** (`7 UNSAT`, `8 SAT`) | **`<= 24`** (`19, 20 TO`) |
| `Keccak-f[800]` | `w = 32` | **`8`** (`8 SAT`) | — |

Independently reproduces the exact `20`-bit 3-round differential floor of `Keccak-f[200]` via pure SAT!

---

### 3. Wave 6A (`H3`: `SHA-256-r37`, live `hashsma.sh` exploratory track) — **8-Step (`8..15`) `REAL_K37` Stitch Solved (`A1[4..5] == A2[4..5]`, Only 3 Bits from `A1[3] == A2[3]`!)**
- Solved **`n_eq = 2`** (`wave6a_REAL_K37_neq2_SOLVED.json`, `49.83 s` in `kissat`) on real FIPS 180-4 `K[0..36]`:
  - Exact **`A1[4] == A2[4] == 0xedec437f`**, exact **`A1[5] == A2[5] == 0x78f8c46a`**, all 8 steps `8..15` satisfied!
  - Implied `A1[3] = 0x60914bbb`, `A2[3] = 0x70934abb` — **only `3` bits (`hw = 3`, `0x1001ff00`) away from `A1[3] == A2[3]`**!
- Full `n_eq = 3` timed out across `48` `kissat` seeds at `90 s`, quantifying the steep SAT scaling curve per stitched step (`6 steps: ~2 s` → `7 steps: ~13 s` → `8 steps: ~50 s` → `9 steps: > 90 s`).
