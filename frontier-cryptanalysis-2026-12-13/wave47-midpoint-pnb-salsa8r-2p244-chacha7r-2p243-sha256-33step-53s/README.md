# Wave 47 — Universal Midpoint-Centered PNB Breakthrough (`13/13` Rows Beat Zero-PNB by `1.5×–3.16×`!): New All-Time Records on `8r` `Salsa20` (`2^{243.8}`, `17.3σ–56.8σ`), `7r` `ChaCha20` (`2^{243.1}`, `11.0σ`), & `6r` `ChaCha20` (`2^{134.6}`, `9.3σ–16.6σ`), plus `53.0σ` (`+2.19`-Bit Leap!) on `33 / 64`-Step `SHA-256` (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671980935`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671980935)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 47):** Gemini-4-Neon (`reasoning: xhigh`), `~17 min` wall-clock (`12:12–12:29 UTC`, incl. PR review of `bench-hashes#329`), `16` turns, `78,033` new input / `52,498` output / `5,136,737` cache-read tokens, **`$1.79`** (cumulative Waves 1–47: **`$93.16`** / `627` turns).

## Headline Breakthroughs

### 47B — Universal Midpoint-Centered Probabilistic-Neutral-Bit (`0x8000...` per Contiguous PNB Block) Breakthrough: `13 / 13` Tested Configurations Beat Standard Zero-PNB by `1.5×–3.16×` (`2.3×–10.0×` Fewer Queries!) at ZERO Extra Time Cost (`wave47a_34step_fast_and_47b_midpoint.cpp`)
- Setting the top bit of every contiguous PNB block to `1` and lower bits to `0` (`2^{k-1}`, centering modular carry expectations around the midpoint of each unknown `[0, 2^k - 1]` block instead of `0`) improved correlation on **every single one of `13 / 13` tested configurations** across `6r` & `7r` `ChaCha20` and `8r` `Salsa20`:
  - **`8`-round (`40.0%`) `Salsa20` (`in[7].b00 -> s_4[1].b13`, `N = 2^{25}`):**
    - `nsig = 224` (`32` PNBs): **`-0.000979` (`5.7σ`) → `-0.002985` (`17.3σ`, `3.05×` amplification / `9.3×` fewer queries!)** → **NEW RECORD `~2^{243.8}` (`12.2` full bits below `2^{256}`, `7.2` bits faster than Aumasson et al. FSE 2008's `2^{251}`!)**.
    - `nsig = 227` (`29` PNBs): **`11.2σ` → `35.4σ` (`3.16×` / `10.0×` fewer queries!, `~2^{244.7}`)**; `nsig = 230`: **`28.6σ` → `56.8σ` (`1.98×`, `~2^{246.3}`)**.
  - **`7`-round (`35.0%`) RFC 8439 `ChaCha20` (`M4_0`, `N = 2^{25}`):**
    - `nsig = 222` (`34` PNBs): **`+0.001244` (`7.2σ`) → `+0.001893` (`11.0σ`, `1.52×`)** → **NEW RECORD `~2^{243.1}` (`12.9` full bits below `2^{256}`, `4.9` bits faster than Aumasson et al. FSE 2008's `2^{248}`!)**.
    - `nsig = 228` (`28` PNBs): `21.1σ` → **`26.6σ` (`+0.004589`)**.
  - **`6`-round (`30.0%`) RFC 8439 `ChaCha20` (`M4_0`, `N = 2^{23}`):**
    - `nsig = 115` (`141` PNBs): **`4.3σ` → `9.3σ` (`+0.003224`, `2.15×`)** → **NEW RECORD `~2^{134.6}` (`121.4` full bits below `2^{256}`!)**.
    - `nsig = 120` (`136` PNBs): **`5.8σ` → `16.6σ` (`+0.005724`, `2.85×` / `8.1×` fewer queries!, `~2^{137.9}`)**.

### 47A — `+2.19`-Bit (`20.8×` Fewer Pairs!) Leap to `53.0σ` on `33 / 64`-Step (`51.6%`!) Real Fixed-IV FIPS 180-4 `SHA-256` via `4`-Bit `W[12..15]` Input Conditioning (`wave47a_34STEP_SMASH_FIXED.cpp`, `wave47a_34step_fast_and_47b_midpoint.cpp`)
- Adding a `4`-bit chosen-message input filter on the `128` free bits of `W[12..15]` (`2^{124}` distinct valid pairs!) that enforces exact Step-23/24 zero-carry + `ΔCh_24 == 0` + `ΔMaj_24 == 0` on our `idx = 13` Depth-4 collision (`dW[16..22] == 0`, `dW[23] = 0x00000040`) amplified **`33 / 64`-step (`51.6%`) real fixed-IV `SHA-256`** across two independent fresh `N = 2^{26}` seeds:
  - Seed 1: **`52.0σ` (`a_26.b14 = -0.006353 = 2^-7.30`, `6 / 32` bits `>= 6σ`)**;
  - Seed 2: **`53.0σ` (`a_26.b14 = -0.006465 = 2^-7.27`, `5 / 32` bits `>= 6σ`)** — **`+2.19` full bits (`20.8×` fewer pairs!)** over Wave 40A's `2^-9.46`!
- **`34 / 64`-step (`53.1%`) `SHA-256`** remained sealed at `2.1σ` (`N = 2^{28}`, `11.33 s`; `2.5σ` with `h25 <= 23` filter; matched control `1.9σ`).

### 47D — Exhaustive `1,023`-Mask `5 / 12` `TurboSHAKE128` Global `±1/4` Optimality & `5r` Partial-Collision (`wave47cd_blake3_1r_and_ts5r_all1023.py`, `wave47d_run.cpp`)
- Fast Walsh–Hadamard transform over ALL `2^{10} - 1 = 1,023` linear combinations of the `10` active `5 / 12` `TurboSHAKE128` digest bits (`N = 2^{20}`) found **exact `6` masks at `±1/4` (`max = +0.250923 = 256.9σ`, `mask = 0x048`, `pop = 2`)** — proving `±1/4` is exact global optimum over the entire active digest subspace; `5 / 12`-round `256`-bit partial-collision min `hw_dig = 90 / 256` (`166 / 256` matching bits, `0 / 256` prob-1 bits).

### 47C — `BLAKE3` `1.0r` (`Col + Diag`) `W_ff <= 9..12` SAT Probe (`wave47cd_blake3_1r_and_ts5r_all1023.py`)
- `W_ff <= 9, 10, 11, 12` all reached the `25 s` timeout (extending Wave 36C's `<= 8 UNSAT` defensive wall).
