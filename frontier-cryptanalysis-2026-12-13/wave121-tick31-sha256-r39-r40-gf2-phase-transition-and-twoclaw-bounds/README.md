# Wave 121 (TICK 31): Exact `SHA256-r38/r39` vs `SHA256-r40` Full-Ordinary-Collision Schedule Phase Transition & Two-Claw Tail Bounds

- **Date:** `2026-12-14`
- **Phase:** `TICK 31` (refocused strictly on **full 256-bit ordinary collisions**, `hw = 0`, real fixed IV, for the four open live HashSmash targets: `BLAKE3-r3`, `SHA256-r39`, `SHA256-r40`, `SHA3-r6`)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7701247592`
- **Spend:** `$7.45` (`52` turns, covering HashSmash candidate verification plus Wave 121); cumulative Waves 1–121: **`$288.53`** (`2,008` turns)

## Question

Why did live `yukon.org/hashsmash` full-ordinary-collision attacks drop **`SHA256-r38`** to `55.65` bits and **`SHA256-r39`** to `86.50` bits while **`SHA256-r40`** remains completely untouched (`—`)? And what sparse schedules survive for **`SHA256-r39`** (`< 86.50` bits), **`SHA256-r40`** (single-claw trailing-zero vs two-claw closing window `W[30..39]` / `W[31..39]`), and **`BLAKE3-r3`** (`free-R0` 6-half-round differential trails)?

## Key Findings (Attack Class: Full 256-Bit Ordinary Collision Schedule / Trail Analysis)

1. **Exact `GF(2)` nullspace phase transition explaining `SHA256-r38/r39` vs untouched `SHA256-r40`:**
   - Requiring `ΔW[0..L-1] == 0` (free leading prefix to connect the IV/chaining value) and `ΔW[s..R-1] == 0` (`12` trailing zero words):
     - At **`R = 38` (`L = 7, s = 26, q = 12`)** and **`R = 39` (`L = 8, s = 27, q = 12`)**, the `GF(2)` nullspace has dimension **`dim = 2`** and contains a sparse **`tot_hw = 25`, `9`-active-word eigen-schedule** (`W[8] = 0x80000000`, `W[9] = W[16] = 0x11002000`, `W[10] = W[17] = 0x80000000`, `W[11] = 0x14044aa8`, `W[12] = 0x00205000`, `W[24] = 0x0a020000`, `W[26] = 0x80000000`, `W[0..7] == 0`, `W[27..38] == 0`).
     - In `wave121g`, `Kissat` lifted this `39`-round eigen-schedule to an **exact concrete modular `SHA-256` message pair** (`SAT` in **`0.651 s`**, total modular NAF = `25`, `9/39` active words, `8` leading zeros `W[0..7]`, `12` trailing zeros `W[27..38]`).
     - Shifting the same eigen-schedule right by one step to **`R = 40`** (`W[28..39] == 0`) requires `W[16] = W[9] ⊕ W[0] = 0 ⇒` **`W[0] = 0x80000000`** (`L = 0`), breaking the zero prefix!
2. **Exhaustive `2^{32} - 1` (`17.18` billion vectors) `GF(2)` proof across all four `32`-dim trailing-zero `SHA256-r40` subspaces (`wave121f`, `64`-core OpenMP Gray code):**
   - `R40_L6_s31_q9` (`W[0..5]=0, W[31..39]=0`): global `min_tot = 303`, `min_exp = 160`, `min_nz_exp = 13/15` (`1.75 s`)
   - `R40_L5_s30_q10` (`W[0..4]=0, W[30..39]=0`): global `min_tot = 302`, `min_exp = 144`, `min_nz_exp = 12/14` (`1.49 s`)
   - `R40_L4_s29_q11` (`W[0..3]=0, W[29..39]=0`): global `min_tot = 305`, `min_exp = 123`, `min_nz_exp = 11/13` (`1.35 s`)
   - `R40_L3_s28_q12` (`W[0..2]=0, W[28..39]=0`): global `min_tot = 303`, `min_exp = 104`, `min_nz_exp = 11/12` (`1.30 s`)
   - **Verdict:** Over `GF(2)`, NO sparse single-claw trailing-zero `40`-round schedule exists anywhere in these `32`-dimensional subspaces.
3. **Concrete modular `Kissat` `SHA256-r40` single-claw & two-claw closing-window bounds (`wave121b, c, d, g`):**
   - Single-claw sparse support `UNSAT`: `r40_s28_L9_a16_18` (`2.66 s`), `r40_s29_L10_gap` (`5.91 s`), `r40_s28_L9_a14_15` (`7.54 s`), `r40_s25_L7_max15` (`8.71 s`), `r40_s26_L7_p8gap` (`14.79 s`).
   - Two-claw `L ≥ 9` closing windows (mandatory by our Lean `4.34.1` theorem `sha2_all_width_no_lc_le_8`):
     - `q16_31` (`q = 15`), `q17_31` (`q = 14`), `q15_30` (`q = 15`), `q16_30` (`q = 14`): **ALL `NAF_tail ≤ 5 UNSAT`** (`5.63–19.85 s`).
     - `q18_31` (`q = 13`, `W[18..30] == 0`): without `ΔW[39] ≠ 0`, `tot_naf = 2` (`W[31] = W[38] = 0x80000000`) is **proved `UNSAT` (`1.57 s`)** to close a 9-step local collision; **with mandatory `ΔW[39] ≠ 0`**, **`NAF_tail ≤ 4 UNSAT` (`6.77 s`)** and **`NAF_tail = 6 SAT` (`10.33 s`)** on `{31, 32, 34, 36, 39}` (`ΔW[31]=+1, ΔW[32]=+0x40, ΔW[34]=+0x80000, ΔW[36]=-0x81, ΔW[39]=+0x40`).
     - `q17_30` (`q = 13`, `W[17..29] == 0`): `tot_naf = 4` (`W[30], W[37], W[39]`) fails local-collision closure (`UNSAT` in `5.54–6.22 s`) because `W[31..36]` are zero.
     - `q19_31` (`q = 12`, `W[19..30] == 0`, `ΔW[39] ≠ 0`): **`NAF_tail ≤ 3 UNSAT` (`1.34 s`)**, exact minimum **`NAF_tail = 4 SAT` (`0.23 s`)** (`W[31]=W[38]=0x80000000, W[32]=W[39]=0x20000000`).
4. **`BLAKE3-r3` (`6`-half-round full output-hash `free-R0` differential SAT audit, `wave121e`):**
   - All `18` unconstrained non-MSB single-word (`m[0..15]`) + pair (`{4,5}`, `{8,11}`) `W(R1+R2) ≤ 48` and `≤ 80` instances timed out at `20 s` (`88k–176k` vars), confirming a full 6-half-round differential solver needs structured `R1` half-state / multi-chunk pruning (queued for Wave 123).

## Artifacts
- `wave121a..g_*.py` and corresponding `.json` outputs (`SHA256SUMS` + `BLAKE3SUMS`).
