# Wave 32 — Live `997.3σ` `29`-Step (`45.3%`) Real Fixed-IV `SHA-256`, `O(1)` `19`-Step `SHA-256` Full Collision, `1,136.9σ` `28`-Step `SHA-512`, & Exact `BLAKE3` Folded Cliff (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7669768745`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7669768745)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 32):** Gemini-4-Neon (`reasoning: xhigh`), `~9 min` wall-clock (`09:27–09:36 UTC`), `9` turns, `62,024` new input / `52,588` output / `5,825,030` cache-read tokens, **`$1.85`** (cumulative Waves 1–32: **`$65.95`** / `423` turns).

## Headline Breakthroughs & Exact Proofs

### 32A — Shifted `W[3..11]` Local Collision (`19` Complete Zero-Difference Steps!) → Live `997.3σ` `29`-Step (`45.3%`) `SHA-256` & `1,136.9σ` `28`-Step `SHA-512`
- **Both official FIPS 180-4 KATs (`SHA-256("abc")` & `SHA-512("abc")`) verified bit-exact.**
- **Exact shift-symmetry construction (`wave32a_run.cpp`):** Shifting our 9-word local collision to `W[3..11]` (`dW[0..2] == 0, dW[12..15] == 0`), enforcing `e_9 & δ == 0` (`dCh_9 == 0 => dW[9] == 0 => dW[16] == 0`) and `e_10 & δ == δ` (`dCh_10 == 0 => dW[10] == 0 => dW[17] == 0`), and placing our Lean-proved `s_0` modular fixed point `(W_fix, δ)` at `W[3]` zeroes `dW[18] = (s_0(W1[3]+δ) - s_0(W1[3])) + dW[11] == 0` — yielding **`1,000 / 1,000` (`prob = 1.000000`) NINETEEN complete zero-difference steps (`s_19 == 0`, `dW[16] == dW[17] == dW[18] == 0`)** on BOTH **`SHA-256`** and **`SHA-512`**!
- **Concrete verified `19`-step real fixed-IV FIPS 180-4 `SHA-256` full 256-bit collision (`O(1)` time, `~2^{250}` collision family, `wave32_confirm_29sha256_28sha512_and_b3_1p5r.cpp`):**
  - `M1 = b5ce16b1 1fa96f7d 350f829f a22dffff 291e9318 7c060f5b 61115492 28fbfcbf 04c2766c d69ae77b 2b66e866 ba0aaa3f 7acab150 069875d8 83269f71 1e836f28`
  - `M2 = b5ce16b1 1fa96f7d 350f829f a2320000 9bc187f1 914f6401 80f55493 692cfcbe 4ee3828b d69ae77b 2b66e866 ba06aa3e 7acab150 069875d8 83269f71 1e836f28`
  - `H_19(M1) == H_19(M2) == 8940072b1db6c8f45567352cd480cf4e5af64da020ef28053c254aa049d96b7c`
- **Live real fixed-IV FIPS 180-4 `SHA-256` (`W`-free `a_{r-7}` digest peel):**
  - Prefix `(W0..W6)` locks exact `dW[19] = 0xfffff000` (`naf_w = 1`) and `dW[20] = 0xfffff800` (`naf_w = 1`).
  - `28`-step (`43.8%`) `a_21` (`N = 2^24`, `0.10 s`): `25 / 32` bits `>= 6σ`, peaking at **`4,008.8σ` (`-0.97872 = 2^-0.03`)**!
  - **`29`-step (`45.3%` of full!) `a_22` (fresh-seed confirmation, `N = 2^27`, `0.80 s`):** **`9 / 32` bits `>= 13.1σ`**, peaking at **`a_22.b25`: `997.3σ` (`corr = -0.0860875 = 2^-3.54`, `~135` random pairs!)** (plus `b16: 907.3σ`, `b4: 337.2σ`, `b8: 198.1σ`, `b29: 188.2σ`, `b15: 149.0σ`, `b24: 118.8σ`, `b20: 14.4σ`, `b13: 13.1σ`)!
  - Steps `30` (`46.9%`) and `31` (`48.4%`) stay clean noise (`2.2σ`, `2.3σ` at `N = 2^26`, `<= 2^-11.8`).
- **Live real fixed-IV FIPS 180-4 `SHA-512` (`W`-free `a_{r-7}` digest peel):**
  - `27`-step `a_20` (`N = 2^24`, `0.16 s`): **`61 / 64` bits `>= 6σ`, exact `+1.0000000` (`4,096.0σ`)**!
  - **`28`-step `a_21` (`N = 2^24`, `0.14 s`):** **`29 / 64` bits `>= 6σ`, peaking at `a_21.b31`: `1,136.9σ` (`corr = -0.2775643 = 2^-1.85`, `~13` random pairs!)**!
  - Steps `29, 30` stay noise (`2.1σ`, `2.5σ` at `N = 2^26`, `<= 2^-11.7`).

### 32C — Exact `BLAKE3` True Black-Box Folded-Digest Cliff (`1.5r` `4,096σ` → `2.0r`/`2.5r` Sealed!)
- **`1.5r` folded `BLAKE3` (`W_ff == 4` Col mask `#4`, `N = 2^24`):** **`50 / 64` hits `>= 6σ`, peaking at `+0.9999913` (`4,096.0σ`, essentially deterministic `1.000`!)** on `dm[15] = MSB`.
- **`2.0r` folded `BLAKE3` (`0.5r Diag` `W_ff == 6` SAT mask `{2: 0x10, 5: 0x20000000}`, `N = 2^24`):** **`0 / 16` hits `>= 6σ` (max `2.4σ`, `<= 2^-10.76`)**!
- Confirms a **`> +10.7`-bit instant true folded-digest cliff between `1.5r` and `2.0r` on 32-bit `BLAKE3`**, mirroring its `1.5r -> 2.0r` algebraic-degree saturation cliff (Wave 6).

### 32D — Single-Bit Optimality on Unknown-Key `4r` `ChaCha20` & `5r` `Salsa20` Keystreams (`wave32bcd_run.cpp`)
- Exhaustive 2-bit same-word public-nonce flips around our winning inputs (`N = 2^22`):
  - `ChaCha20` `4r` (`in[14].{b13, b_j}`): best 2-bit (`b13 + b14`) drops `-1.65` bits to `+0.00862` (`17.7σ`) vs. 1-bit `+0.02710` (`2^-5.21`).
  - `Salsa20` `5r` (`in[8].{b0, b_j}`): best 2-bit (`b0 + b6`) collapses into noise (`2.0σ`) vs. 1-bit `-0.09667` (`2^-3.37`).
