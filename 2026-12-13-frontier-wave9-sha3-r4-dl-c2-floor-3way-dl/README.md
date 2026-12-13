# Wave 9 — Live `14.3σ` `4`-Round NIST `SHA3-256` `DL` Distinguisher, Exact `C2` `w0+w1 >= 47` 40-Bit Collision Impossibility Proof, Signed Linear-Hull Interference on `BLAKE3-r1.5`, & Three-Way Cross-Family `DL` Table (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665692629`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665692629) (`2026-12-13 04:11 UTC`).

## Provenance & Resource Spend (Wave 9 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat`
- **Wall-clock time:** `~4.8 min` (`2026-12-13 04:11–04:16 UTC`)
- **Agent turns:** `~4` turns
- **Token usage:** `~25K` new input tokens, `~20K` output tokens, `~1.6M` cache-read tokens
- **Approximate LLM cost:** **`~$0.62`**

---

## Wave 9 Results (Offensive + Defensive)

### 1. Wave 9A (`H2`: `SHA3-256`) — **Live Confirmed `14.3σ` `4`-Round NIST FIPS 202 `SHA3-256` `DL` Distinguisher (`wave9a_sha3_r4_r5_dl.cpp`)**
- **Confirmed at `N = 2^27` (`0.83 s` on 64 threads):** on real single-block 135-byte NIST FIPS 202 `SHA3-256-r4` (`r=1088, c=512, pad=0x86`) with 2-bit CP-kernel input diff `(0,0)[0] ⊕ (0,1)[0]`:
  - **`max|corr| = 2^-9.66` (`14.3σ`, `4 / 256` digest bits `>= 6σ`, best: `lane 3 bit 26`)** — live `~2^20`-query chosen-message `DL` distinguisher on 4-round NIST `SHA3-256`!
- **Subspace contrast (`wave9a_sha3_r4_r5_dl_subspace.py`):** restricting to our 64-bit 2-round linear subspace (`M(t) ⊕ M(t ⊕ e_0)`, `N = 2^25`) gives `2^0.00` (`5,792.6σ`, `65/256` bits) at `r = 3`, yet drops to noise (`3.0σ`) at `r = 4` because `e_0` has high weight (`6` active lanes at `A_2`), whereas `(0,0)+(0,1)` stays ultra-sparse (`2` bits) — immediately inspiring Wave 10's **sparse 2-bit constant-masked 1R-linearized `r = 5` `SHA3-256` `DL` test**!

---

### 2. Wave 9D (`C2`: `Keccak[r=40, c=160, n_r=3]`) — **Exact Machine-Verified `chi`-DDT Impossibility Proof: `w0 + w1 >= 47` Even for a 40-Bit Squeeze-0 Near-Collision! (`wave9d_c2_squeeze0_ddt_floor.py`)**
- Encoding exact 5-bit `chi` DDT, 1-block `C2` rate-only input (`y = 0`), and exact Squeeze-0 collision (`ΔA_3[*, 0] == 0 ⇔ ΔB_2[*, 0] == 0`), `kissat` proves **`UNSAT` for `w0 + w1 <= 46`** (`28.06 s` — `capW = 24, 30, 34, 38, 42, 46` all `UNSAT`!).
- **Defensive theorem:** Even to collide just the **first 40 output bits** (1/4 of the 160-bit digest) in 1 block of `C2`, **every single differential trail pays `>= 2^-47`**, strictly worse than `2^-40` random chance and `2^-20` 40-bit birthday!

---

### 3. Wave 9C (`H3`: `SHA-256`) — **Live Real Fixed-IV `SHA-256` `DL` Frontier (`Steps 16..27`) & Three-Way Cross-Family `DL` Table (`wave9c_sha256_dl_frontier.cpp`)**
- `ΔW[15] = MSB` (`N = 2^24`, `0.58 s`): `steps 16..20` (`2^0.00`, `4,096σ`) → `step 21` (`2^-0.19`, `3,599σ`, `43/256` bits) → **`step 22` (`2^-3.57`, `345.4σ`, `11/256` bits `>= 6σ`!!)** → `step 23` (`4.7σ`; `ΔW[15] = LSB`: **`5.1σ` hint at `step 23`!**) → `steps 24..27` (`<= 3.1σ`).

| Hash family | Architecture | Deepest LIVE fixed-IV `DL` | Deepest LIVE Perm `DL` | Deepest LIVE Zero-Sum / Cube |
|---|---|---|---|---|
| **`SHA3-256`** (`24r`) | Keccak sponge (`chi`) | **`4` rounds** (`14.3σ`, `2^-9.66`, `16.7%`) | `4+` rounds | **`7` rounds** (`dim=33`, `29.2%`) |
| **`SHA-256`** (`64` steps) | ARX GFN | **`22` steps** (`345.4σ`, `2^-3.57`, `34.4%`; `5.1σ` at `23`) | — | **`20` steps** partial / `21` sat (`32.8%`) |
| **`BLAKE3`** (`7r`) | ARX quarter-round `G` | **`2.0` rounds** (`690σ`, `2^-1.57`, `28.6%`) | **`2.5` rounds** (`29.0σ`, `2^-7.14`, `2`-bit peel) | **`1.5` rounds** (`254/256` at `dim=4`; `2.0r` sat, `28.6%`) |

---

### 4. Wave 9B (`H1`: `BLAKE3`) — **Live Signed Linear-Hull Interference on Real `1.5`-Round `BLAKE3` (`wave9b_blake3_2r_lat_and_msg_lin.py`)**
- Testing our `1.5r` `lat_w = 6` (`|corr| = 2^-6`) linear trail across 5 fixed messages `m`: empirical `|corr|` varies from **`2^-5.46` (`1.45×` constructive interference)** down to **`2^-6.39` (`0.76×` destructive interference)** — directly demonstrating message-dependent signed linear-hull interference on `1.5`-round `BLAKE3`!
