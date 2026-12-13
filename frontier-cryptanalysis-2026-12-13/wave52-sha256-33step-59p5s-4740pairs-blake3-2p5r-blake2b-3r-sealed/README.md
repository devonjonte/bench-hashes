# Wave 52 — `59.5σ` (`2^-6.11`, `~4,740` Pairs, `9 / 32` Bits!) Leap on `33 / 64`-Step (`51.6%`!) Real Fixed-IV `SHA-256`, `38.6B`-Evaluation Sealing of `2.5r` Folded `BLAKE3` (`0 / 576`), & `8,192`-Bit Sealing of `3.0r` Folded `BLAKE2b` (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7672822851`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7672822851)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 52):** Gemini-4-Neon (`reasoning: xhigh`), `~5.5 min` wall-clock (`13:06–13:12 UTC`), `6` turns, `45,798` new input / `23,073` output / `3,673,091` cache-read tokens, **`$1.03`** (cumulative Waves 1–52: **`$102.31`** / `688` turns).

## Headline Breakthroughs & Exact Folded-Digest Barrier Closures

### 52D — `+1.16`-Bit (`5.0×` Fewer Pairs!) Leap to `59.5σ` (`2^-6.11`, `~4,740` Pairs, `9 / 32` Bits!) on `33 / 64`-Step (`51.6%` — Over Half of Full!) Real Fixed-IV FIPS 180-4 `SHA-256` (`wave52cd_BLAKE2b_3R_AND_SHA256_33_8BIT.cpp`)
- Adding `6` bits of `S0(a_24)/S1(e_24)` sign-lock conditioning onto Wave 47A's `4`-bit Step-23/24 zero-carry/Ch/Maj filter (`10` bits total on the `128` free input bits of `W[12..15]`, leaving **`2^{118}` distinct valid black-box fixed-IV pairs!**) jumped **`33 / 64`-step (`51.6%`) real fixed-IV `SHA-256`** (`N = 2^{24}`):
  - **`9 / 32` bits `>= 6σ`**, peak **`a_26.b15 = +0.014521` (`2^-6.11`, `59.5σ` — only `~4,740` pairs!)** — a **`+4.37`-bit (`420×` fewer pairs!)** cumulative amplification over Wave 37A (`2^-10.48`)!
  - `34 / 64`-step (`53.1%`) remained sealed at `2.3σ` (`N = 2^{24}`).

### 52A, 52B, & 52C — Exact `+0.5`-Round Folded-Digest Separation Between `BLAKE3` (`2.0r` Broken / `2.5r` Sealed) and `BLAKE2b` (`2.5r` Broken / `3.0r` Sealed) (`wave52ab_BLAKE3_2P5R_AND_2R_AUDIT.py`, `wave52ab_run.cpp`, `wave52cd_BLAKE2b_3R_AND_SHA256_33_8BIT.cpp`)
- **Exact `BLAKE3` column-skipping schedule:** identified all `4` `BLAKE3` message words (`m[8], m[9], m[11], m[15]`) that remain exclusively inside `Diag` across all three rounds `R0, R1, R2` (`m[8]: D8→D15→D14`, `m[9]: D9→D12→D10`, `m[11]: D11→D9→D12`, `m[15]: D15→D14→D13`), explaining Wave 51C's `57.8σ` `2.0r` folded `BLAKE3` breakthrough (`m[9].b31`).
- **`2.5r` (`35.7%`) folded official `BLAKE3` SEALED (`38.6 BILLION` mask evaluations!):** across ALL `16 m[0..15].b31 × 4 cols × 9 B3 W_ff = 4 masks = 576` tests at `N = 2^{26}` (`67.1M` pairs/word): **`0 / 576` hits `>= 6σ` (max `4.2σ` noise, `<= 2^-10.9`)**!
- **`2.0r` folded `BLAKE3` anatomy:** `0 / 256` key-dependent amplitude leakage across `16` random `256`-bit keys in `keyed_hash` mode (`max sd = 0.0056`), `Diag W_ff = 6` stays noise (`<= 1.4σ`), and `2.0r` folded near-collision matches random (`mean_hw = 128.00 / 256`), proving Wave 51C's `16` single folded bits (`57.8σ` at `out[1].b16`) are uniquely the active `2.0r` folded distinguisher.
- **`3.0r` folded RFC 7693 `BLAKE2b` SEALED across all `8,192` single folded digest bits (`N = 2^{23}`):** `0 / 8,192` hits `>= 6σ` (max `4.1σ` noise), establishing an **exact `+0.5`-round folded-digest separation** (`BLAKE3`: `2.0r` broken / `2.5r` sealed; `BLAKE2b`: `2.5r` broken / `3.0r` sealed)!
