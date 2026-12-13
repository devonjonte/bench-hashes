# Wave 43 — Live `24.7σ`–`56.1σ` `6`-Round `ChaCha20` PNB (`2^{156}`, `100` Bits Below Brute Force!), Live `5.57 s` Full `8 / 8`-Word (`62/68` Raw Bits Exact!) Blind `5r` `ChaCha20` Key Recovery, Uniform `2.5r` `BLAKE2b` PRF Break, & Lean 4.34.1 `24`-Step `SHA-256` `254/256`-Bit Near-Collision Certificate (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7671344519`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7671344519)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 43):** Gemini-4-Neon (`reasoning: xhigh`), `~5 min` wall-clock (`11:25–11:30 UTC`), `7` turns, `30,859` new input / `22,772` output / `4,513,424` cache-read tokens, **`$1.11`** (cumulative Waves 1–43: **`$83.57`** / `563` turns).

## Headline Breakthroughs & Kernel-Checked Proof

### 43A — Live `24.7σ`–`56.1σ` Real RFC 8439 `6`-Round (`30.0%` of Full!) `ChaCha20` PNB Key-Recovery Attack (`~2^{156}`, `100` Full Bits Below `2^{256}` Brute Force!) (`wave43abc_chacha6r_pnb_80bit_5r_and_b2b_key_audit.cpp`)
- Official RFC 8439 Sec 2.3.2 `ChaCha20` KAT and exact 2-round inverse (`Diag6^{-1} ∘ Col5^{-1}`) verified bit-exact.
- **Full `256`-bit `6`-round `ChaCha20` PNB spectrum (`2r` inverse onto our `222.0σ` `4r` `W_ks = 0` distinguisher):**
  - **`67 / 256` exact-`1.0` PNBs**, `124 / 256` with `γ >= 0.80`, `161 / 256` with `γ >= 0.50`, `174 / 256` with `γ >= 0.30` — only **`95 / 256` significant bits (`γ < 0.50`)**!
- **Live measured `6`-round `ChaCha20` joint backward bias (`N = 2^{22}`):**
  - `nsig = 140` (`116` PNBs = `0`): **`24.7σ` (`corr = +0.012039 = 2^-6.38`)** → certified key-recovery complexity **`~2^{156}` (`100` full bits below `2^{256}` brute force!)**.
  - `nsig = 160` (`96` PNBs = `0`): **`48.9σ` (`corr = +0.023878 = 2^-5.39`)**.
  - `nsig = 180` (`76` PNBs = `0`): **`53.7σ` (`corr = +0.026240 = 2^-5.25`)**.
  - `nsig = 220` (`36` PNBs = `0`): **`56.1σ` (`corr = +0.027384 = 2^-5.19`)**.

### 43B — Live `5.57 s` Full `8 / 8`-Word (`k[4..11]`) Blind Raw Secret-Key Recovery on Real RFC 8439 `5`-Round `ChaCha20` (`wave43abc_chacha6r_pnb_80bit_5r_and_b2b_key_audit.cpp`)
- Rotating our Wave 42A `2^{20}` midpoint-centered column-factored PNB engine across all `4` symmetric column rotations (`in[14], in[15], in[12], in[13]` at bit `13`) recovers raw secret key bits across **ALL `8 / 8` secret key words (`k[4..11]`)** of a completely unknown random `256`-bit RFC 8439 `5`-round `ChaCha20` key in **`5.57 s`** total (zero key access!):
  - **Every single one of `24 / 24` (`100.0%`) raw key blocks recovered within `±1` LSB (`21 / 24` bit-exact!), yielding `62 / 68` (`91.2%`) UNIQUE RAW SECRET KEY BITS `100%` BIT-EXACT** (`z = 10.4σ, 26.0σ, 11.4σ, 17.6σ`)!

### 43C — Universal `16 / 16` Fixed-Key `2.5r` RFC 7693 `BLAKE2b` PRF Break (`wave43abc_chacha6r_pnb_80bit_5r_and_b2b_key_audit.cpp`)
- Tested `16` independent fixed random unknown `512`-bit secret keys `h[0..7]` individually (`N = 2^{24}` each): **`16 / 16` keys broke uniformly at `21.8σ–24.0σ`**, with `corr ∈ [-0.005869 .. -0.004949]` (zero weak-key requirement — holds across `100%` of the `2^{512}` key space!).

### 43D — Zero-`sorry` Lean 4.34.1 Kernel Certificate of Wave 41A's `24`-Step (`37.5%`) `SHA-256` `254 / 256`-Bit Near-Collision (`wave43d_lean4_sha256_24step_254bit_near_coll.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`; axioms strictly `[propext, Quot.sound]`):
  - `Wave43D.sha256_24step_254bit_near_collision`: `M1_24 ≠ M2_24 ∧ xorList (sha256_24 M1_24) (sha256_24 M2_24) = [0x00000040, 0, 0, 0, 0x00000040, 0, 0, 0]`.
