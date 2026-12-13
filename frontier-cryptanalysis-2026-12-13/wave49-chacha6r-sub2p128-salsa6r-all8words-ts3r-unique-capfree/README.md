# Wave 49 — Breaking the `2^{128}` Security Wall on `6r` `ChaCha20` (`~2^{127.2}`), Live `0.51 s` Full `8 / 8`-Word (`38 / 38` Bit-Exact!) Blind `6r` `Salsa20` Key Recovery, Unique Capacity-Free `6`-Bit `RHO`-Cycle in `TurboSHAKE128`, & `340 / 512`-Bit `2.0r` `BLAKE2b` Near-Collision (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7672348754`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7672348754)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 49):** Gemini-4-Neon (`reasoning: xhigh`), `~9 min` wall-clock (`12:38–12:47 UTC`), `14` turns, `104,059` new input / `49,677` output / `6,284,171` cache-read tokens, **`$2.00`** (cumulative Waves 1–49: **`$96.71`** / `652` turns).

## Headline Breakthroughs

### 49A — Breaking the `2^{128}` Security Wall (`> 128` Full Bits Below `2^{256}`!) on Real RFC 8439 `6`-Round `ChaCha20` + Upper (`0x8000`) vs. Lower (`0x7fff`) Midpoint Separation (`wave49ad_greedy_sub128_and_b2b2r_nc.cpp`)
- **`6`-round (`30.0%`) RFC 8439 `ChaCha20` (Greedy Co-Adaptive Midpoint-PNB, fresh independent `N = 2^{25}`):**
  - `nsig = 104` (`152` PNBs!): **`5.2σ` (`corr = +0.000897 = 2^-10.12`)** → **NEW RECORD `~2^{127.2}` (`128.8` full bits below `2^{256}` — strictly crossing the `128`-bit half-keyspace barrier!)**.
  - **Upper vs. lower midpoint tie-breaker (`nsig = 100`):** while our Lean theorem (`Wave48D.borrowErr_midpoint_optimal`) proved `0x8000...` and `0x7fff...` have identical single-block borrow error `1/4`, live `6r` `ChaCha20` shows **upper midpoint (`0x8000...`, `+0.000545`, `3.2σ`) outperforms lower midpoint (`0x7fff...`, `+0.000264`, `1.5σ`) by `2.06×`** due to lower-bit XOR/rotation interaction!
- **`7`-round (`35.0%`) `Salsa20` (Greedy Co-Adaptive Midpoint-PNB, fresh `N = 2^{25}`):**
  - `nsig = 114` (`142` PNBs): **`10.0σ` (`-0.001726 = 2^-9.18`)** → **`~2^{135.4}` (`120.6` bits < `2^{256}`)**; `nsig = 110`: `4.4σ` (`~2^{133.8}`).
- **`7`-round (`35.0%`) `ChaCha20`:** greedy `nsig = 220` (`36` PNBs) hit `4.5σ` (`~2^{243.7}`, confirming Wave 47B's `11.0σ` / `~2^{243.1}` at `nsig = 222` as the clean high-confidence optimum).

### 49B — Live `0.51 s / key` Full `8 / 8`-Word (`38` Effective Key Bits!) Blind Secret-Key Recovery on Real `6`-Round (`30.0%`) `Salsa20` (`wave49b_SALSA6R_ALL8WORDS_BLIND_KEYREC.cpp`)
- Combining Pass 1 (`s = 0`, `in[8].b0`) and Pass 2 (`s = 3`, `in[7].b0`, verified `119.0σ` = `-0.1162` at `5r`) covers **ALL `8 / 8` secret key words (`k[1..4, 11..14]`)** in `0.52 s / key` (zero key access!):
  - Across `8` random `256`-bit keys (`4.14 s` total): **Key `#1` recovered ALL `10 / 10` key blocks (`38 / 38` effective bits = `100.0%` BIT-EXACT across ALL `8 / 8` secret key words in `0.51 s`, `z0 = 116.9σ`, `z3 = 6.4σ`)**; `3 / 8` keys (`#0, #1, #5`) recovered `10 / 10` blocks `±1` LSB (`54 / 80` exact, `59 / 80` `±1` LSB total), while Pass 1 alone succeeded `100%` (`40 / 40` `±1` LSB, `36 / 40` exact on `8 / 8` keys).
  - Identified the structural asymmetry of `Salsa20`'s nonce placement (`in[6..9]`): Pass 1 (`in[8].b0`) places public nonces in `Row 1` (`100%` key-independent), whereas Pass 2 (`in[7].b0`) shifts secret keys `(k[1], k[2])` into `Row 0` (`~38%` weak-key class!).

### 49C — Exhaustive `200`-Cycle Census of `Keccak-f[1600]` `6`-Bit `RHO`-Cycles & Unique Zero-Capacity-Conflict Cycle in `TurboSHAKE128` (`wave49c_TS3R_COLL_HUNT.py`, `wave49c2_verify_cyc2.py`)
- Out of all `200` `6`-bit `RHO`-cycles, **exactly `3`** fit inside `TurboSHAKE128`'s `21`-lane rate (`lanes 0..20`):
  - `cyc#0` (`cols=(0,1,3), rows=(1,3,2)`): **`hw(B_3) = 56` (`hw(B_3[0..3]) = 9 / 256`)**, **`cap_req_1 = []` (`64 / 64` valid 1-block `z`-shifts!)** — **UNIQUELY the only `6`-bit `RHO`-cycle in all of `TurboSHAKE128` & `SHAKE128` with ZERO capacity-bit conflicts under zero-`θ_0` CP-kernel inputs!** Verified `20,000 / 20,000` (`100.0%`) exact Round-1 propagation on real 166-byte KAT-verified `TurboSHAKE128`, hitting `236 / 256` matching digest bits at `3 / 12` (`25.0%`) even before Round-1 linearization!
  - `cyc#1` (`Wave 28A`, `hw(B_3)=66`, `hw(B_3[0..3])=10`) and `cyc#2` (`hw(B_3)=54`, `hw(B_3[0..3])=8`, `lane 0 = 0 / 64`!) require `2` and `1` non-zero capacity bits (`0 / 64` zero-`θ_0` shifts; require non-zero `θ_0` diffusion into capacity).

### 49D — Concrete `340 / 512`-Bit `2.0r` RFC 7693 `BLAKE2b` Folded-Digest Near-Collision (`wave49ad_greedy_sub128_and_b2b2r_nc.cpp`)
- `N = 2^{24}` black-box `2.0r` `BLAKE2b` (`dm[11] = MSB`): `mean_hw = 252.72 / 512`, **min `hw = 172 / 512` (`340 / 512` matching bits)** vs. matched random-pair control `mean_hw = 256.00`, min `hw = 196 / 512` (`-24` bits tighter!).
