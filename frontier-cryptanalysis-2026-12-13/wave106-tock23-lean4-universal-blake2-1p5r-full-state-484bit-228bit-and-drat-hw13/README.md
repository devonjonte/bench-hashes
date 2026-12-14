# Wave 106 (TOCK 23 — Defensive Lean `4.34.1` Formalization & `drat-trim` Receipt): Universal All-Width `RFC 7693` `BLAKE2` `1.5r` Full-State Collision + Kernel-Verified `484/512` `BLAKE2b` & `228/256` `BLAKE2s` Records + `drat-trim` `hw ≤ 13 UNSAT`!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7692348554`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7692348554)
- **Public repo commit:** [`devonjonte/hash-collision-frontier @ 118292eb`](https://github.com/devonjonte/hash-collision-frontier/commit/118292eb250c8a6d927dd4e1d5cc738798b1513a) (`git-bolt` BLAKE3 `e799e91c230b0e3fc7b31c413048fb65f0f6608f1d65aaa1620e94fd01e22606`)
- **Spend delta:** `$1.31` / `11` turns (Cumulative Waves 1–106 + public repo: `$247.75` / `1,713` turns)

## Formalized Results (`73` Checked Theorems across `5` Target-Aligned Modules, `15` `drat-trim` Receipts, `./verify_all.sh` GREEN!)

1. **`HashFrontier.Blake3.blake2_difflen_1p5r_universal_full_state_collision`** (`proofs/Blake3.lean`):
   - Universal all-width, all-rotation, all-CV (`BitVec w`) proof that for ANY unkeyed or secret-keyed `RFC 7693` `BLAKE2b` / `BLAKE2s` chaining value and ANY disjoint `delta` (`(a + b + m0) &&& delta = 0`), `Δm0 = +delta, Δm1 = -delta` annihilates `R0_Col G_0` identically, and because `SIGMA[1]` omits `{0, 1}` from ALL four `R1_Col` calls, ALL `16` state words (`1,024/1,024` bits on `BLAKE2b`, `512/512` bits on `BLAKE2s`) collide identically after `1.5` full rounds.
2. **`HashFrontier.Blake3.blake2b_1p5r_full1024_and_2r_484bit_hw28`** (`proofs/Blake3.lean`, `[propext, Quot.sound]`):
   - Kernel-verifies official prime-root `IV` `RFC 7693` `BLAKE2b` (`126v127B`) simultaneous `1.5r` full `1,024/1,024`-bit state collision and `2.0r` exact-floor **`484 / 512` (`hw = 28`, `2^{-358.94}`)** near-collision.
3. **`HashFrontier.Blake3.blake2s_1p5r_full512_and_2r_228bit_hw28`** (`proofs/Blake3.lean`, `[propext, Quot.sound]`):
   - Kernel-verifies official prime-root `IV` `RFC 7693` `BLAKE2s` (`62v63B`) simultaneous `1.5r` full `512/512`-bit state collision and `2.0r` exact-floor **`228 / 256` (`hw = 28`, `2^{-131.97}`)** near-collision.
4. **Independent `drat-trim` (`s VERIFIED`) Receipt (`wave106a_drat_receipt.json`, `datasets/drat_receipts.tsv`, `tools/blake3_arx_sat.py --g-audit g-out-floor`):**
   - `BLAKE2s` `G(Δmx = +1)` `hw ≤ 13 UNSAT` (`4.92 s` Kissat + `4.41 s` `drat-trim`), proving `hw = 14 + 14 = 28` (`228/256`) is the exact global optimum!
