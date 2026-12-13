# Wave 71 — TICK 6 (Pure Offense: `2^{112}` `2`-Round Bilinear-Radical Connector → `1,309,167` Live `4`-Round FIPS 202 `SHA3-256` Full `256`-Bit Collisions at `2^{-7.6798}` [`334,714` col/sec!], & Live `244 / 256`-Bit `5`-Round `SHA3-256` Near-Collision!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7678801255`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7678801255)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 71 TICK 6 + `W2` paper/site updates `blincs-paper#128 @ 223129fb` & `5818d08e`):** Gemini-4-Neon (`reasoning: xhigh`), `~32 min` (`19:15–19:47 UTC`), `31` turns, `332,312` new input / `165,645` output / `6,768,130` cache-read tokens, **`$4.50`** (cumulative Waves 1–71: **`$161.16`** / `1,050` turns).

---

## 1. The `2`-Round Bilinear-Radical Target-Difference Connector (`wave71c`, `wave71i`, `wave71j`)
On real `1`-block (`135`-byte, `0x06...0x80` padded, `capacity = 0`) FIPS 202 `SHA3-256`:
- **Step 1 (Dense `L^{-1}` Target):** Pull the unique zero-diagonal `6`-bit `RHO`-cycle `cyc[0] = [(2,0,0), (2,4,0), (3,0,34), (3,3,34), (4,3,47), (4,4,47)]` (`dig_b2 = 0`, `row0_b2 = 0`) back through `L^{-1} = θ^{-1} ∘ ρ^{-1} ∘ π^{-1}` to get a **dense** target `ΔA_1` (`hw = 822`, **`0 / 320` zero rows**!).
- **Step 2 (`Kissat` + GF(2) RREF):** Because `χ_0` has degree `2`, `R_0(M) ⊕ R_0(M ⊕ ΔM) == ΔA_1` is **100% affine-linear in `M`** for any fixed `ΔM`! Encoding `R_0` plus all `12 / 12` `χ_1` identity control bits (`B_1[bx-1, by, bz] == 1`, `B_1[bx+1, by, bz] == 0`) solves in **`0.40 s`** via `Kissat`, yielding a concrete witness `(M_w, ΔM)` inside a **`126`-dimensional** `R_0` affine subspace!
- **Step 3 (Bilinear-Radical Collapse — THE KEY DISCOVERY!):** Computing the exact degree-`≤ 2` ANF of all `12` `χ_1` control bits over that `126`-D subspace reveals that **all `12` quadratic forms have total bilinear rank ONLY `4` (`0.21 s`)** → **exact radical dimension = `122`**, on which all `12` `χ_1` control bits become **100% linear**! Solving the remaining `10` linear constraints yields an **EXACT `112`-DIMENSIONAL (`2^{112}`!!) AFFINE SUBSPACE OF VALID `135`-BYTE FIPS 202 `SHA3-256` PAIRS THAT ALL SATISFY *BOTH* ROUND 0 AND ROUND 1 (`ΔA_2 == cyc[0]`) WITH EXACT PROBABILITY `1.000000`!**

## 2. Live Silicon Breakthroughs (`wave71d`, `wave71k`, pure-Python KAT verified!)
Sweeping `2^{28} = 268,435,456` valid `135`-byte pairs inside the `2^{112}` subspace (`3.91 s`, 64 threads, `O(1)` memory):
- **`4`-Round FIPS 202 `SHA3-256` Full `256`-Bit Collisions:** **`1,309,167 / 268,435,456`** → **EXACT EMPIRICAL PROBABILITY = `2^{-7.6798}` (`1` in `205.04` pairs = `334,714` FULL `256`-BIT COLLISIONS PER SECOND!!)** — matching Wave 61's theoretical `2`-round hull `2^{-7.681}` to 4 digits and beating HashSmash's `2^{12}` `4`-round `SHA3-256` benchmark by **`> 4.3` bits (`20×` faster)**!
  - Concrete KAT-verified `4r` collision (`135 B`, `0x06...0x80`):
    - `M1 = 5886796234df42c84420e29464c3e36c0992fdc81be74de54a71d7d45e6e2e4889fed8cbb5410197f700b98d6e7c3af2dc91845cfe38008d39fbd3261c88d7d7ea010cba97e865d7a8b16a7e33323d4cecce8d2991b1b7bc5828432c6039fa13b40b1b7f0243a7757f288359eaf8384d4f73e245c288199b238f673c072cf76f4c1d0687c47fda`
    - `M2 = d2859b52c5cee8dde37d0f1b88fc38bb343a3b9623ad391687890a97636be19f92c8f923f53aba020743580b9e2c3b9611d3b512fca67f6f525198b2498f03236f5d848b9712e114eec3aed1740f3ce134ff4e7be3d99d11bf235765e37e994e19e3bbbf788c03c4d696512cf7d567845241501384b288412db9e67ef4edfbdd7b43688d85bd50`
    - `SHA3-256_4r(M1) == SHA3-256_4r(M2) == 10dc1b5f0298992680f0a157f3286f0490ffa2b0b3dac428e301fd7d1b01723d`
- **`5`-Round FIPS 202 `SHA3-256` Near-Collision (`244 / 256` matching bits — only `12` differing bits out of `256`, random prob `2^{-228.1}`!):**
  - `M1 = f216656a14df42c944a0c0bf44e863683802f7855be56da43bb31784bf7a6728395cf88bb4519b962720a38d66183bb6cc83aef67ef0a1cd927cbaa7450fd396fe4505a3427c67679810ab5e7610b347f67c996b83f12e39b02b512d6de95a179f0733b37290c715efc442552bf1611d7fff6621d299071121b8f174c74c636f645b2405c3df5e`
  - `M2 = 7815875ae5cee8dce3fd2d30a8d7b8bf05aa31db63af1957f64bcac7827fa8ff226ad963f42a2003d763420b96483ad201c19fb87c6ede2ff9d6f133100807627b198d924286e3a4de626ff1312db2ea2e4d5a39f199049457204564eeae394a32ef9373085f63a4467a902036dc3ed462cdd47794a396cb2f8e7036348d6fdd53054a0f821dd4`
  - `H5(M1) ^ H5(M2) = 000005000800002010400000000000a000200000040002000000000040000000` (`hw = 12`)

## 3. Exact `5`-Round Obstruction Across All `8` `6`-Bit `RHO`-Cycles (`wave71g`)
Exhaustively checking ALL `8` `6`-bit `RHO`-cycles × ALL `4^6 = 4,096` `χ_3` outputs `ΔA_4` proves the exact minimum `5`-round digest weight via `6`-bit `RHO`-cycles is **`7` bits (`249/256`, `cyc[0]`)** and **`6` bits (`250/256`, `cyc[5]`)** (`0/32,768` reach `0` digest bits due to forbidden `x != 4` rows in `Row 0` of `ΔB_4`), directly setting up **TOCK 6**!
