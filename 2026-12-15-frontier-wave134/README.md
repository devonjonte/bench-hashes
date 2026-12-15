# Wave 134 (TOCK 37): Exhaustive 64,000-Orbit `SHA3-256-r6` `W ≤ 224` Barrier, 8 New `BLAKE3-r3` `drat-trim` Receipts, & Lean 4 `K_31` Multi-Carrier Disjointness

- **Date:** `2026-12-15`
- **Phase:** `TOCK 37` (**defensive formalization & independent certification**; attack class: **full 256-bit ordinary collisions**, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7720473249`
- **Synced toolkit commit:** `devonjonte/hash-collision-frontier @ e583e59` (`97` checked Lean `4.34.1` theorems, `0 sorry`, `0 native_decide`; `38` independent `drat-trim s VERIFIED` receipts; `./verify_all.sh` GREEN)

## Key Verified Results

1. **`SHA3-256-r6` — First 100.000% Exhaustive Classification of ALL `64,000` Canonical `2`-Column `4`-Bit `ker(θ)` `ΔA_3` Orbits (`4,096,000` Concrete States!!, `ΔA_4` & `ΔA_5` Completely Free / Non-Kernel Allowed):**
   - **Stage 1 (`0.87 s`, `16,281,728` exact `χ_3` DDT `ΔA_4` branches + sound `(K_5, V_5)` Row-0 filter):** `61,247 / 64,000` (`95.698%` = `3,919,808` states) proved `W = ∞` impossible (`2,753` orbits / `6,953` `ΔA_4` branches survive).
   - **Stage 2 (`4.89 s`, exact Kissat `W = ∞` across all `2,753` survivors, `0` timeouts):** `2,073 / 2,753` `W = ∞` `UNSAT` → **`63,320 / 64,000` (`98.9375%` = `4,052,480` states) are `W = ∞` IMPOSSIBLE**; only **`680 / 64,000` (`1.0625%`)** admit any `W = ∞` trail (lowest arbitrary-SAT weight `323` on `o_2633 = (2,3,4)@0 + (3,2,3)@49`).
   - **Stage 3 (exact Kissat weight sweep across ALL `680 / 680` `W = ∞` SAT orbits, `0` timeouts):**
     - `W_3 + W_4 + W_5 ≤ 106`: **`680 / 680 UNSAT`**
     - `W_3 + W_4 + W_5 ≤ 128`: **`680 / 680 UNSAT`** (`8.29 s`)
     - `W_3 + W_4 + W_5 ≤ 160`: **`680 / 680 UNSAT`** (`23.19 s`)
     - `W_3 + W_4 + W_5 ≤ 192`: **`680 / 680 UNSAT`** (`42.09 s`)
     - `W_3 + W_4 + W_5 ≤ 224`: **`680 / 680 UNSAT`** (`71.76 s`) — **almost `2×` past `128`-bit birthday and `+118` bits above the `107`-bit frontier!!**
   - **Independent `drat-trim` receipt + causal control:** Added `--audit-orbit` to `tools/sha3_w_inf_auditor.py`: `o_2633` `--max-w -1` = `SAT` (`0.02 s`, causal control PASS), `--max-w 224` = `UNSAT` (`0.16 s`, **`[drat-trim] s VERIFIED!`**).
2. **`BLAKE3-r3` — `8` New Independent `drat-trim s VERIFIED` Real `256`-Bit Output-Hash Receipts (`HR = 6 --target folded --free-r0 --msb-only W(R1+R2) ≤ 96`):**
   - ALL `4 / 4` `R0_Diag mx` words: `m[8]` (`51.44 s`), `m[10]` (`38.04 s`), `m[12]` (`50.95 s`), `m[14]` (`47.71 s`) — **`s VERIFIED`**.
   - ALL `4 / 4` `R0_Col my` words: `m[1]` (`58.82 s`), `m[3]` (`37.17 s`), `m[5]` (`45.71 s`), `m[7]` (`34.26 s`) — **`s VERIFIED`**.
   - Combined with Wave 128 (`m[9, 11, 13, 15]` `≤ 128 [drat-trim]`), **`12 / 16` single words of `BLAKE3` (`100%` of `R0_Diag m[8..15]` and `100%` of `my` words `m[1,3,5,7,9,11,13,15]`)** now carry independent `drat-trim s VERIFIED` output-hash barriers at `W ≤ 96–128`.
3. **`SHA256-r39` — Two New Zero-`sorry` Lean `4.34.1` Theorems (`proofs/Sha2ScheduleAndRecords.lean`, `95 → 97` theorems):**
   - `sha256_r39_k31_z0_z3_borrow_fibers_exact_and_disjoint`: symbolically proves over ALL `2^{32}` words `E20 : BitVec 32` that primary `Z_0 = 0x06020000` and secondary bit-17 borrow `Z_3 = 0x06060000` are exact, strictly disjoint sub-fibers of `E20 - 0x06020000` (certifying the additive multi-carrier union `2^{-73.378864} → 2^{-73.3660}`).
   - `sha256_r39_k31_z3_borrow_carrier_concrete_steps18_38_witness`: kernel-verified concrete `21`-round (`Steps 18..38`) real FIPS 180-4 `SHA-256` full-schedule collision witness entering `E20 ^^^ E20' = 0x06060000` (`E20 = 0x06442059, E20' = 0x00422059`) at Step `20` and colliding identically at Step `38` (`[0xb4f2a32e, ..., 0x41a24a09]`).
