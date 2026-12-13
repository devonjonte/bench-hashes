# Wave 7 — Live End-to-End `2.5r` `BLAKE3` 2-Bit-Peel `DL` (`29σ`), Certified `xlp^+` Pure-Linear `BLAKE3` Trails (`|corr|=2^-1` at `1r`, `2^-6` at `1.5r`), Exact `Keccak` `chi`-DDT vs `chi`-LAT Asymmetry, & Three-Way Cross-Family Integral Saturation Table (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665535614`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665535614) (`2026-12-13 03:59 UTC`).

## Provenance & Resource Spend (Wave 7 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~6 min` (`2026-12-13 03:59–04:05 UTC`)
- **Agent turns:** `~4` turns
- **Token usage:** `~34K` new input tokens, `~28K` output tokens, `~1.6M` cache-read tokens
- **Approximate LLM cost:** **`~$0.75`**

---

## Wave 7 Results (Offensive + Defensive)

### 1. Wave 7B (`H1`: `BLAKE3`) — Live End-to-End `2.5r` Chosen-Plaintext `DL` (`29.0σ`) & Exact Wallén `xlp^+` Pure-Linear Pillar (`wave7b_blake3_e2e_dl_and_lat.py`, `wave7b_e2e_2p5r_dl.cpp`)
- **Live end-to-end full `2.5`-round chosen-plaintext-only `BLAKE3` `DL` (`N = 2^24`, `0.18 s`, zero inverse queries!):**
  - Starting from the real `1.0r -> e[0]` (`w=6`) input diff `DIN` through all 5 half-rounds (`R0 Col + R0 Diag + R1 Col + R1 Diag + R2 Col`):
  - Every single 1-bit output mask stays invisible (`max = 2^-10.39`, `3.0σ`, `0/512` bits `>= 6σ`).
  - Our exact `2`-bit `G`-peel mask `d1 = rol(d2, 8) ⊕ a2` (`g1.b03`) hits **`|corr| = 2^-7.14` (`29.0σ`, `19` peeled bits `>= 6σ`)** — matching theoretical `2^-6 × 2^-1.12 = 2^-7.12` to `0.02` bits!
- **Causally certified (`4,096 / 4,096` 4-bit Walsh–Hadamard match!) Wallén/Schulte-Geers `xlp^+` pure-linear SAT bounds on `BLAKE3`:**
  - `0.5` round (`1` `G` function): exact **`lat_w = 0`** (`|corr| = 1.0`, exact linear relation across `G` via LSB `a[0], b[0], c[0], d[0]`!).
  - `1.0` round (`Col + Diag`): `w = 0 UNSAT`, exact **`lat_w = 1`** (`|corr| = 2^-1`, `corr^2 = 2^-2`!).
  - `1.5` rounds (`Col + Diag + Col`): **`lat_w <= 6`** (`|corr| = 2^-6`, `corr^2 = 2^-12` — opening Wave 8's live real-`BLAKE3` pure-linear & multi-bit-mask `3.0r/3.5r` `DL` investigation!).

---

### 2. Wave 7C (`Keccak-f[25..200]`) — Exact `chi`-DDT vs `chi`-LAT Duality & Asymmetry Table (`wave7c_keccak_lat_and_r4_diff.py`)
| Permutation | `w` | `R = 2` DDT | `R = 2` LAT (`corr^2`) | `R = 3` DDT | `R = 3` LAT (`corr^2`) | `R = 4` DDT |
|---|---|---|---|---|---|---|
| `Keccak-f[25]` | `1` | `8` | `8` | `16` | `16` | `<= 23` |
| `Keccak-f[50]` | `2` | `8` | `8` | **`18`** | **`<= 16`** (`LAT` beats `DDT`!) | **`28..29`** (`27 UNSAT`, `29 SAT`) |
| `Keccak-f[100]` | `4` | `8` | `8` | **`19`** | **`20`** (`19 UNSAT`, `DDT` beats `LAT`!) | — |
| `Keccak-f[200]` | `8` | `8` | `8` | **`20`** (`19 UNSAT`) | **`20`** (`19 UNSAT`, `20 SAT`) | — |

---

### 3. Wave 7D — Three-Way Cross-Family Algebraic-Degree Saturation Benchmark (`SHA3-256` vs `SHA-256` vs `BLAKE3`, `wave7d_sha256_cube_integral.cpp`)
Live fixed-IV `SHA-256` `W[15]` top-28-bit cube (`N = 2^28`, `0.61 s`, 2 independent bases, random baseline = `64/256`):
`r16 = 256/256` → `r17 = 234` → `r18 = 190` → `r19 = 137` → `r20 = 92` → **`r21 = 69/256` (random baseline!)** (`r22..24 = 66, 68, 65`).

| Hash family | Architecture | Cube input | 100% zero-sum | Full `deg >= 28` saturation | % of full rounds |
|---|---|---|---|---|---|
| **`SHA3-256`** (`24r`) | Keccak sponge (deg-2 `chi`) | 3-col 2R-lin (`dim=64`) | **7r** (`dim=33`, live!) | **8r+** (`deg <= 64`) | **`> 33%`** |
| **`SHA-256`** (`64` steps) | ARX GFN (`CH/MAJ/S0/S1`) | `W[15]` top 28b (15 free steps) | **16** steps | **21** steps (`6` active steps!) | **`32.8%`** (`9.4%` active) |
| **`BLAKE3`** (`7r`) | ARX quarter-round `G` | `Diag-my` MSB `4×7b` (`dim=28`) | **1.0r** | **2.0r** (`1.5r`: `254/256` at `dim=4`!) | **`28.6%`** |

---

### 4. Wave 7A (`H3`: `SHA-256-r37`) — Exact Analytic Reduction of Step-7 `A1[3] == A2[3]` (`wave7a_sha256_r37_analytic_a3.py`)
- Proved analytically that out of all `256` `(S0(A1[6]), A5 ⊕ A4)` sign patterns, **exactly `2` patterns** satisfy `A1[3] == A2[3]` (`Pattern #0` and `Pattern #1` = exact `P8` reference!), removing `544` adder variables from `n_eq = 3` (`12,000 → 11,488`). Both patterns timed out at `45 s` on `REAL_K37`.
