# Wave 74 — TOCK 7 (Defense, Formalization, & Cross-Target Generalization: Exact `107`-Bit `Q_2` Linearization Phase Transition [`dim = 5 → 8 → 75` (`2^{75}`!!)], Kernel-Verified Lean `4.34.1` `5r` `248/256`-Bit `TurboSHAKE128` Witness, & Full Upgrade of `devonjonte/hash-collision-frontier`!) (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7680333480`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7680333480)
**Public cryptanalyst repo updated:** [`devonjonte/hash-collision-frontier @ b3942faa`](https://github.com/devonjonte/hash-collision-frontier/commit/b3942faa9bba3409bd7a8c6ed54f082fe06cdeb5) (`git-bolt --strict --no-shallow` BLAKE3 `018d56f0...`, `./verify_all.sh` GREEN!)
**Model & spend (Wave 74 TOCK 7):** Gemini-4-Neon (`reasoning: xhigh`), `~23 min` (`21:02–21:25 UTC`), `18` turns, `93,791` new input / `48,289` output / `2,952,225` cache-read tokens, **`$1.45`** (cumulative Waves 1–74 + repo: **`$169.42`** / `1,116` turns).

---

## 1. Exact `Q_2` Bilinear-Rank Anatomy & `107`-Bit Linearization Phase Transition (`wave74a_Q2_RANK_ANATOMY.py`)
Solved why Wave 73's `TurboSHAKE128` `3`-round-locked subspace blew past `194 / 12 = 16`:
- Each of the `12` Round-2 `χ_2` control bits of `B_2` is a sum of `11` bits of `A_2 = χ_1(B_1)`, and every `χ_1` output bit is a single rank-`2` quadratic product `(1 ⊕ B_1[x+1]) · B_1[x+2]`, bounding every individual form's bilinear rank to `<= 22` (`14–20` measured; all `12/12` linearly independent!).
- Fixing one factor per distinct `A_2` bit (`107` linear constraints!) simultaneously collapses **ALL `12` Round-2 quadratic forms to identically zero (`Q_2 == 0`)**, creating a sharp phase transition at `dim(lin B_1) = 107`:
  - **`SHA3-256` (`linB1_dim = 64 < 107`):** individual ranks `[20,14,18,18,18,20,20,18,18,20,16,20]` (sum `220`), `len(kb)` drops by `12` per step (`64 → 52 → 40 → 28 → 16`), exact isotropic ceiling **`dim = 5` (`2^5 = 32` `100%`-prob `4r` collisions)**.
  - **`SHA3-224` (`linB1_dim = 98 < 107`):** individual ranks sum `220`, `len(kb)` drops `98 → 86 → ... → 15`, exact ceiling **`dim = 8` (`2^8 = 256` `100%`-prob `4r` collisions)**.
  - **`TurboSHAKE128` (`linB1_dim = 194 > 107`!):** individual ranks `[20,16,16,16,18,20,20,14,18,20,18,18]` (sum `214`); `len(kb)` drops `194 → ... → 91 → 89 → 88 → 87` and **FREEZES AT `87 = 194 - 107`**, where all `12` Round-2 control bits become `100%` linear → exact uncapped isotropic ceiling **`dim = 87 - 12 = 75` (`2^{75} = 3.78 × 10^{22}` `100.000000%` `4r` collisions!!)**!

## 2. Lean `4.34.1` Formalization & Upgrade of [`devonjonte/hash-collision-frontier`](https://github.com/devonjonte/hash-collision-frontier) (`b3942faa`)
- Added **`proofs/Chi5DerivativeLinearization.lean`** (`5` `#print axioms` headline theorems / `6` total decls, `[propext]` only, `0 sorry`).
- Added **`HashFrontier.Sha3R6.turboshake128_5r_248bit_near_collision`** to `proofs/Sha3R6.lean` (`[propext, Quot.sound]`, `0 sorry`): kernel-verifies that our concrete `167`-byte `0x9F` `TurboSHAKE128` witness is **simultaneously** a full `256`-bit `4`-round collision (`hw_4r == 0`) AND a `248/256`-bit `5`-round (`5/12`) near-collision (`hw_5r == 8`).
- Upgraded **`tools/sha3_bilinear_connector.py`** with **`--mode 3r`** (live-verified on `x86-workhorse`: `32 / 32 = 2^0.000` `4r` FIPS 202 `SHA3-256` collisions in `0.49 s`!).
- Updated `GUIDE.md`, `README.md` (`5` Lean modules, `38` `#print axioms` headline theorems / `92` total decls), and `datasets/sha3_r6_cycles_obstructions_and_witnesses.json`; `./verify_all.sh` passed `100%` GREEN with `0` privacy hits.

## 3. Prep for Wave 75 — TICK 8 (`SHA-256` Semi-Free-Start Collision Assault!)
Mapped exact `[Head LC + Quiet Zone + Tail LC]` architecture directly from Wave 65's `15`-step quiet-zone theorem (`9 + 15 + 9 = 33+` steps with `ΔW[9..23] = 0` → `Δstate[9] == Δstate[24] == 0` at cost `0` bits!) for Wave 75 (TICK 8)'s offensive rotation back onto **`SHA-256` (`SHA256-r39`/`r40` target)**!
