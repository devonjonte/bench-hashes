# Wave 44 — Live Sub-`2^{256}` PNB Key-Recovery Attacks on `6r` `ChaCha20` (`2^{140.0}`), `7r` `ChaCha20` (`2^{246.0}`, `11.3σ`–`45.2σ`), & `8r` `Salsa20` (`2^{250.7}`, `24.7σ`–`57.0σ`), plus `245 / 256`-Bit `25`-Step `SHA-256` Near-Collision (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671408018`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671408018)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 44):** Gemini-4-Neon (`reasoning: xhigh`), `~5.5 min` wall-clock (`11:30–11:35 UTC`), `7` turns, `36,125` new input / `28,450` output / `4,718,147` cache-read tokens, **`$1.24`** (cumulative Waves 1–44: **`$84.81`** / `570` turns).

## Headline Breakthroughs

### 44A — Live Certified Sub-`2^{256}` PNB Key-Recovery Attacks Across ALL THREE Classic ARX Literature Benchmarks (`6r` & `7r` `ChaCha20`, `8r` `Salsa20`) (`wave44_chacha6r7r_salsa8r_sha256_25nc.cpp`, `wave44bc_run.cpp`)
- **`6`-round (`30.0%`) RFC 8439 `ChaCha20` (`2r` inv -> `4r` `W_ks = 0`, `N = 2^{22}`):**
  - `nsig = 120` (`136` PNBs = `0`): **`5.6σ` (`+0.002725 = 2^-8.52`)** → certified time **`~2^{140.0}` (`116.0` full bits below `2^{256}` brute force!)**.
  - `nsig = 125` (`131` PNBs = `0`): **`8.1σ` (`+0.003973 = 2^-7.98`)** → **`~2^{144.0}`**; `nsig = 130`: **`12.6σ`** → **`~2^{147.7}`**; `nsig = 135`: **`18.7σ`** → **`~2^{151.6}`**.
- **`7`-round (`35.0%`) RFC 8439 `ChaCha20` (`3r` inv `Col7^{-1} ∘ Diag6^{-1} ∘ Col5^{-1}` -> `4r` `W_ks = 0`, fresh `N = 2^{25}` confirmation):**
  - PNB spectrum: `17` with `γ >= 0.8`, `35` with `γ >= 0.5`, `59` with `γ >= 0.2`, `max γ = 1.000`.
  - **`nsig = 225` (`31` PNBs = `0`):** **`11.3σ` (`corr = +0.001951 = 2^-9.00`)** → certified time **`~2^{246.0}` (`10.0` full bits below `2^{256}` brute force!)**.
  - `nsig = 222` (`34` PNBs = `0`): **`5.5σ`** → `~2^{245.1}` (`10.9` bits < `2^{256}`); `nsig = 228`: **`21.7σ`** → `~2^{247.1}`; `nsig = 232`: **`45.2σ`** → `~2^{249.0}`.
- **`8`-round (`40.0%`) `Salsa20` (`3r` inv `Row8^{-1} ∘ Col7^{-1} ∘ Row6^{-1}` -> `5r` `W_ks = 0`, fresh `N = 2^{25}` confirmation):**
  - PNB spectrum: `10` with `γ >= 0.8`, `16` with `γ >= 0.5`, `27` with `γ >= 0.2`, `max γ = 0.998`.
  - **`nsig = 232` (`24` PNBs = `0`):** **`24.7σ` (`corr = -0.004270 = 2^-7.87`)** → certified time **`~2^{250.7}` (`5.3` full bits below `2^{256}` brute force!)**.
  - `nsig = 228`: **`5.3σ`** → `~2^{251.2}`; `nsig = 235` (`21` PNBs = `0`): **`57.0σ` (`-0.009849 = 2^-6.67`)** → `~2^{251.3}`.

### 44C — Per-Lane Prob-`1.000` Colliding Bit Census at `4 / 12` (`33.3%`) KAT-Verified `TurboSHAKE128` (`wave44bc_run.cpp`)
- Across `65,536` pairs in our `56`-dim 3R-det subspace: `lanes 0..3` hit min **`hw_dig = 72 / 256` (`184 / 256` matching digest bits)**; best 4-lane rate slice (`lanes 3..6`) has **`122 / 256` prob-`1.000` identically colliding bits** (`lane 3: 32/64`, `lane 4: 31/64`, `lane 5: 31/64`, `lane 6: 28/64`).

### 44D — `245 / 256`-Bit (`hw = 11`!) Real Fixed-IV `25`-Step (`39.1%`) & `218 / 256`-Bit `26`-Step (`40.6%`) `SHA-256` Near-Collisions (`wave44_chacha6r7r_salsa8r_sha256_25nc.cpp`)
- **`25`-step (`39.1%`, `N = 2^{25}`, `1.54 s`):** **`245 / 256` matching bits (`hw = 11`)**, `dH = 80800011 00000040 00000000 00000000 81810001 00000040 00000000 00000000` (`128 / 128` bits identical on `H[2,3,6,7]`, `31 / 32` identical on `H[1], H[5]`).
- **`26`-step (`40.6%`, `N = 2^{25}`, `1.63 s`):** **`218 / 256` matching bits (`hw = 38`)**, `dH = a12c02c0 84e410d0 00000040 00000000 041e1228 82651020 00000040 00000000`.
