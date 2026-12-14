# Wave 127 (TICK 34): `BLAKE3-r3` Real `256`-Bit Output-Hash `W(R1 + R2) ≤ 128` Barrier (All `16/16` Single Words Mapped) & `SHA256-r39` `b = 31` Front Bridge

- **Date:** `2026-12-14`
- **Phase:** `TICK 34` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, targeting live HashSmash `BLAKE3-r3` [untouched `~128`b] and `SHA256-r39` [`86.50`b])
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7705755487`
- **Spend:** `$0.90` (`5` turns); cumulative Waves 1–127: **`$301.08`** (`2,113` turns)

## Key Findings (Attack Class: Full 256-Bit Ordinary Collision Trail & Characteristic Bounds)

1. **`BLAKE3-r3` real `256`-bit output hash (`HR = 6`, `--target folded`, `--iv fixed`, `--free-r0`, `--msb-only`, `wave127b, c, d`):**
   - **Past the `128`-bit birthday barrier on the actual `3.0`-round `256`-bit `v[i] ⊕ v[i+8]` output hash (even with all of Round `0` free!):**
     - **ALL `4 / 4` `R0_Diag` `my` single words (`m[9], m[11], m[13], m[15]`):** **`W(R1 + R2) ≤ 128 UNSAT`** (`43.11 s`, `42.90 s`, `56.93 s`, `47.47 s` — upgrading Wave 64's `2.5r` `512`-bit internal-state proof to the actual `3.0r` `256`-bit output hash!).
     - **ALL `4 / 4` `R0_Diag` `mx` single words (`m[8], m[10], m[12], m[14]`):** **`W(R1 + R2) ≤ 96 UNSAT`** (`49.87 s`, `41.88 s`, `47.00 s`, `38.71 s`).
     - **Entire `15`-pattern `4`-word subspace `{m[9], m[11], m[13], m[15]}`:** **`W(R1 + R2) ≤ 80 UNSAT`** (`23.56 s`; `≤ 64` in `12.53 s`).
     - **Complete `16 / 16` single-word MSB coverage (`m[0..15]`):** `16/16` **`W(R1 + R2) ≤ 32 UNSAT`** (`m[0]` `5.58 s`, `m[2]` `10.50 s`, `m[4]` `8.91 s`, `m[6]` `6.64 s`), `14/16 ≤ 48 UNSAT` (`m[0]` `34.02 s`, `m[4]` `25.26 s`), `12/16 ≤ 64 UNSAT`, `8/16 ≤ 96 UNSAT`, `4/16 ≤ 128 UNSAT`.
2. **`SHA256-r39` (`b = 31`, `W[26] = 0x80000000`) front-half feasibility (`wave127a, c, d`):**
   - `ΔA[9] == 0` from Step `8` (`ΔA[4..7] = ΔE[4..7] = 0`) is **`UNSAT` (`0.14 s`)**, whereas **`ΔA[10] = ΔA[11] == 0`** is **`SAT` (`5.88 s`)** (`dA = [(8, 1), (9, 8)]`, `dE = [(8, 1), (9, 6), (10, 9), (11, 8)]`).
   - Direct concrete-pair `(A, A')` SAT bridging across all `11+` dense steps `8..18` times out at `35 s` without a signed-bit generalized-condition search (which is the proper `SHA-256` front-bridge methodology for `38–40` rounds).
