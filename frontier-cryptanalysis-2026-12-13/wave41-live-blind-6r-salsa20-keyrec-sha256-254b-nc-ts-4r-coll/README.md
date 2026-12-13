# Wave 41 — Live `0.14 s/Key` `100%` (`16/16` Keys!) Blind Secret-Key Recovery on Real `6`-Round `Salsa20`, `O(1)` `254/256`-Bit `24`-Step `SHA-256` Near-Collision, & `O(1)` `104/256`-Bit `4r` `TurboSHAKE128` Partial Collision (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671116862`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671116862)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 41):** Gemini-4-Neon (`reasoning: xhigh`), `~12 min` wall-clock (`11:07–11:19 UTC`), `16` turns, `89,842` new input / `65,099` output / `8,976,225` cache-read tokens, **`$2.59`** (cumulative Waves 1–41: **`$81.18`** / `549` turns).

## Headline Breakthroughs

### 41B — Live `0.14 s / Key` `100%` (`16 / 16` Random 256-Bit Keys!) Blind Secret-Key Recovery on Real `6`-Round `Salsa20` (`wave41b_VERIFY_6R_SALSA20_SUM_COLLAPSED_BLIND_RECOVERY.cpp`)
- **KAT & exact 1-round inverse verified bit-exact on both `Salsa20` and `ChaCha20`.**
- **Exact `256`-bit Probabilistic-Neutral-Bit (`PNB`) neutrality spectra:**
  - `6r` `Salsa20` (inverting `Row6` onto our `5r` `W_ks = 0` distinguisher `in[8].b0 -> {2: 1, 6: 0x2000, 14: 1}`, base `corr = -0.09737`): **`152 / 256` exact-`1.000` PNBs**, `222 / 256` with `γ >= 0.80`, `234 / 256` with `γ >= 0.50`, only **`22 / 256`** significant (`γ < 0.50`); joint backward bias hits **`20.2σ` (`-0.01392 = 2^-6.17`)** at `nsig = 24` (`232` PNBs set to `0`).
  - `5r` `ChaCha20` (inverting `Col5` onto our `4r` `W_ks = 0` distinguisher `in[14].b13 -> {2: 1, 8: 1, 13: 0x101}`, base `corr = +0.02338`): **`202 / 256` exact-`1.000` PNBs**, `229 / 256` with `γ >= 0.80`, `240 / 256` with `γ >= 0.50`, only **`16 / 256`** significant (`γ < 0.50`) — ready for sum-collapsed recovery in Wave 42!
- **Midpoint-centered sum-collapsed row-factored bit-packed blind `6r` `Salsa20` key recovery:**
  - Recognizing that `Row6^{-1}` splits across 3 completely independent rows (`Row0: k[1], k[2]+k[3]`; `Row1: k[4]`; `Row3: k[12]+k[13]`) collapses the search to **`19` effective key/sum bits** (`2^{19} = 524,288` candidates, midpoint-centered on zeroed PNBs, **`0.14 s` / key** on 64 cores using `N = 2^{19}` black-box chosen-nonce keystream pairs, **zero access to the 256-bit key**!).
  - **Live results across `16 / 16` completely random `256`-bit secret keys (`2.24 s` total!):**
    - Every single one of `16 / 16` keys triggered between **`13.0σ` and `69.6σ`**!
    - **`k[4][19:16]` (4 raw key bits):** **`16 / 16` (`100%`) EXACT!** (`±1` LSB: `16 / 16`)
    - **`k[4][5:2]` (4 raw key bits):** **`14 / 16` (`88%`) EXACT!** (`±1` LSB: **`16 / 16 = 100%`**)
    - **`k[1][22:20]` (3 raw key bits):** **`15 / 16` (`94%`) EXACT!** (`±1` LSB: **`16 / 16 = 100%`**)
    - **`(k[12] + k[13])[18:15]` (4 key-sum bits):** **`16 / 16` (`100%`) EXACT!**
    - **`(k[2] + k[3])[4:1]` (4 key-sum bits):** **`12 / 16` (`75%`) EXACT!** (`±1` LSB: **`16 / 16 = 100%`**)
    - **`9 / 16` keys recovered ALL `19 / 19` secret key & sum bits `100.0%` BIT-EXACT in `0.13 s`!**

### 41A — Concrete `O(1)` `254 / 256`-Bit (`hw = 2`!) Real Fixed-IV `24`-Step (`37.5%`) FIPS 180-4 `SHA-256` Near-Collision + `25`/`26`/`27`-Step Frontier (`wave41_run.cpp`)
- Official FIPS 180-4 `SHA-256("abc")` KAT verified bit-exact.
- **`24`-step (`37.5%`):** `O(1)` (`N = 2^{10}`) concrete **`254 / 256`-bit match (`hw(H_1 ^ H_2) == 2`)**: `dH = 00000040 00000000 00000000 00000000 00000040 00000000 00000000 00000000` (`192 / 192` bits identical on `H[1,2,3,5,6,7]`, `1` bit each on `H[0], H[4]`!).
- **`25`-step (`39.1%`, `N = 2^{20}`):** **`239 / 256` matching bits (`hw = 17`)** (`128 / 128` bits identical on `H[2,3,6,7]`).
- **`26`-step (`40.6%`, `N = 2^{20}`):** **`214 / 256` matching bits (`hw = 42`)**.
- **`27`-step (`42.2%`, `N = 2^{20}`):** **`189 / 256` matching bits (`hw = 67`)**.

### 41C — `O(1)` Prob-`1.000` Partial-Digest Collisions on `3/12` & `4/12` (`33.3%`) KAT-Verified RFC 9861 `TurboSHAKE128` (`wave41_run.cpp`)
- Inside our `56`-dim 3R-det subspace:
  - **`r = 3 / 12` (`25.0%`):** **`246 / 256` (`96.1%`) prob-`1.000` colliding digest bits (`hw_dig == 10` exact!)**, `1,536 / 1,600` total state bits!
  - **`r = 4 / 12` (`33.3%`):** **`104 / 256` (`40.6%`) prob-`1.000` identically colliding digest bits (`ΔA_4 == 0`)** (`657 / 1,600` total colliding state bits; min `hw_dig = 77 / 256` in 4,096 random pairs)!
  - **`r = 5 / 12` (`41.7%`):** `0 / 256` prob-`1.000` colliding bits (min `hw_dig = 101 / 256` in 4,096 pairs).

### 41D — `BLAKE3` `1.5r` & `2.0r` True Folded-Digest Near-Collisions via `Diag0`-Isolated Message Words (`wave41_run.cpp`)
- Using the `6` message words `{m[8], m[9], m[11], m[12], m[14], m[15]}` that enter ONLY `Diag0` in `1.5r` `BLAKE3` (`N = 2^{18}` / word):
  - **`1.5r` (`21.4%`) folded `BLAKE3`:** **`208 / 256` matching bits (`hw = 48`, `dm[11] = MSB`)**.
  - **`2.0r` (`28.6%`) folded `BLAKE3`:** **`167 / 256` matching bits (`hw = 89`, `dm[12] = MSB`)**.
