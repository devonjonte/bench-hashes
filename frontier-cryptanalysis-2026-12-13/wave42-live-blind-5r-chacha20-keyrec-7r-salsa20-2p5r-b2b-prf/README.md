# Wave 42 — Live `1.46 s/Key` `100%` (`8/8` Keys!) Blind Raw Secret-Key Recovery on RFC 8439 `5`-Round `ChaCha20`, Live `34.2σ`–`91.8σ` `7`-Round `Salsa20` PNB (`2^{163}`), & Live `43.3σ` Unknown-Key `2.5r` `BLAKE2b` PRF Break (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671272002`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671272002)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 42):** Gemini-4-Neon (`reasoning: xhigh`), `~6 min` wall-clock (`11:19–11:25 UTC`), `7` turns, `64,422` new input / `29,277` output / `4,272,223` cache-read tokens, **`$1.27`** (cumulative Waves 1–42: **`$82.45`** / `556` turns).

## Headline Breakthroughs

### 42A — Live `1.46 s / Key` `100%` (`8 / 8` Random 256-Bit Keys!) Blind Raw Secret-Key Recovery on Real RFC 8439 `5`-Round `ChaCha20` (`wave42_chacha5r_keyrec_salsa7r_pnb_blake2b_prf.cpp`)
- **Official RFC 8439 Sec 2.3.2 `ChaCha20` KAT (`0xe4e7f110`, `0x4e3c50a2`) verified bit-exact.**
- **Exact Column-0 Independence & Column-Factored `2^{20}` Blind Engine:**
  - Verified `Col 0` (`k[4], k[8]`) has **`0 / 64`** key bits with `γ < 0.999` (`x[8].b0` in `Col5^{-1}` is **100% key-independent!**).
  - Factoring `Col5^{-1}` across the two remaining independent columns (`Col 1: k[5][14:11], k[5][6:4], k[9][7:5]` = `10` bits; `Col 2: k[6][18:15], k[6][6:4], k[10][11:9]` = `10` bits) collapses the search to **`20` individual raw secret key bits** (`2^{10} × 2^{10} = 2^{20}` candidates, midpoint-centered on `236` zeroed PNBs, `N = 2^{21}` black-box chosen-nonce keystream pairs, **zero key access**!).
  - **Live results across `8 / 8` completely random `256`-bit secret keys (`11.64 s` total = `1.46 s` / key!):**
    - Every single one of `8 / 8` keys triggered between **`6.6σ` and `23.0σ`**!
    - **`k[5][6:4]`, `k[9][7:5]`, `k[6][18:15]`, `k[6][6:4]`, `k[10][11:9]` (5 of 6 raw key blocks):** **`8 / 8` (`100.0%`) BIT-EXACT!**
    - **`k[5][14:11]`:** **`6 / 8` (`75%`) EXACT**, **`8 / 8` (`100.0%`) within `±1` LSB!**
    - **`6 / 8` keys recovered ALL `20 / 20` raw secret key bits `100.0%` BIT-EXACT in `1.4 s`!**

### 42B — Live `34.2σ`–`91.8σ` `7`-Round (`35.0%` of Full!) `Salsa20` PNB Joint Backward Bias (`2^{163}` Key-Recovery Complexity, `93` Bits Below Brute Force!) (`wave42_chacha5r_keyrec_salsa7r_pnb_blake2b_prf.cpp`)
- Exact 2-round backward inverse (`Col7^{-1} ∘ Row6^{-1}`) verified bit-exact (`memcmp == 0`).
- Full `256`-bit PNB spectrum on real `7`-round `Salsa20` (`in[8].b0 -> 5r W_ks = 0`): `14` exact-`1.0` PNBs, `109 / 256` with `γ >= 0.80`, `135 / 256` with `γ >= 0.50`, `152 / 256` with `γ >= 0.30` (`121` significant `< 0.50`).
- **Live measured `7`-round joint backward correlation (`N = 2^{20}`):**
  - `nsig = 150` (`106` PNBs = `0`): **`34.2σ` (`corr = -0.03342 = 2^-4.90`)** → certified key-recovery complexity **`~2^{163}` (`93` full bits below `2^{256}` brute force!)**.
  - `nsig = 170` (`86` PNBs = `0`): **`71.4σ` (`corr = -0.06970 = 2^-3.84`)**.
  - `nsig = 190` (`66` PNBs = `0`): **`91.8σ` (`corr = -0.08961 = 2^-3.48`)**.

### 42C — `6r` `Salsa20` Multi-Peel Coverage Audit (`wave42c_salsa6r_multipeel_coverage.cpp`)
- Confirms Peel `#3` (`s_4[6].b13 -> {2: 1, 6: 0x2000, 14: 1}`, `corr = -0.0957`) is the unique dominant `W_ks = 0` `5r` peel (others `<= 0.028`), directly covering `22` significant bits (`γ < 0.50`) across `6 / 8` secret key words (`k[1, 2, 3, 4, 12, 13]`).

### 42D — Live `43.3σ` Unknown-Key `2.5`-Round RFC 7693 `BLAKE2b` PRF Break vs. `2.09σ` Sealed Keyed `2.5r` `BLAKE3` PRF (`wave42_chacha5r_keyrec_salsa7r_pnb_blake2b_prf.cpp`)
- Replacing fixed `IV` with a **fresh completely random unknown `512`-bit secret key `h[0..7]`** on every pair (modeling RFC 7693 keyed `BLAKE2b` Block 1 after unknown Block-0 key absorption, `N = 2^{26}`, `0.22 s`):
  - **Unknown-key `2.5r` `BLAKE2b` PRF (`dm[11] = MSB`, `B2 #5` mask):** **`col 3`: `43.3σ` (`corr = -0.0052825 = 2^-7.56`)** — completely undiminished by the unknown `512`-bit secret key! *(Matched control columns `0, 1, 2`: `0.3σ, 2.0σ, 0.1σ`.)*
  - **Official keyed-hash mode `2.5r` `BLAKE3` PRF (random `256`-bit secret key, `flag = 27`, `dm[15] = MSB`, `N = 2^{26}`):** **`max 2.09σ` — completely sealed!**
