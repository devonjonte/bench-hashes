# Wave 108 (TOCK 24 — Defensive Lean `4.34.1` Formalization & Toolkit Sync): Universal All-Width Zero-Carry `G(Δmx = +1)` `14`-Bit Propagation + Triple-Stage `BLAKE2b` (`1.5r`/`2.0r`/`2.5r` `393/512`) Record + `BLAKE2b` KAT Self-Test!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7692872080`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7692872080)
- **Public repo commit:** [`devonjonte/hash-collision-frontier @ ea008be1`](https://github.com/devonjonte/hash-collision-frontier/commit/ea008be1236f027d480c0cbcbeca2ff7e2a3cd74) (`git-bolt` BLAKE3 `58d2b435c3dd4dc4843e516d131aa886665d1f6bf401cd0c05a89251230fce5a`)
- **Spend delta:** `$1.62` / `12` turns (Cumulative Waves 1–108 + public repo: `$250.82` / `1,733` turns)

## Formalized Results (`74` Checked Theorems across `5` Target-Aligned Modules, `15` `drat-trim` Receipts, `./verify_all.sh` GREEN!)

1. **`HashFrontier.Blake3.blake2_G_zero_carry_exact_14bit_diff`** (`proofs/Blake3.lean`, `[propext, Quot.sound]`, ZERO `Classical.choice`!):
   - Proves symbolically for EVERY bit width `w`, EVERY rotation quadruple `(r1, r2, r3, r4)`, and ANY `(a, b, c, d, mx, my)` satisfying the `4` zero-carry equations (`8` independent bits = `2^{-8}` per `G`, explaining Wave 107's exact `1 / 65,474 ≈ 2^{-16.00}` `hw == 28` acceptance rate!), that `blakeG r1 r2 r3 r4 a b c d (mx + 1) my` differs from `blakeG r1 r2 r3 r4 a b c d mx my` by the exact constant XOR quadruple `(da2, db2, dc2, dd2)` (`hw = 2 + 5 + 4 + 3 = 14` on both `BLAKE2b` & `BLAKE2s`!).
2. **`HashFrontier.Blake3.blake2b_1p5r_2r_2p5r_real_iv_records`** (`proofs/Blake3.lean`, `[propext, Quot.sound]`, replacing `2.0r`-only witness!):
   - Single kernel-verified official prime-root IV `RFC 7693` `BLAKE2b` (`126v127B`) witness proving SIMULTANEOUSLY `1.5r` **full `1,024/1,024`-bit state collision**, `2.0r` **exact-floor `484/512` (`hw = 28`, `2^{-358.94}`)**, and **`2.5r` `393/512` (`hw = 119`, `2^{-115.58}`)** near-collision!
3. **Upgraded `tools/blake3_arx_sat.py --self-test`:** Now also verifies official `RFC 7693` `BLAKE2b("")` bit-exact against `hashlib.blake2b`, alongside `BLAKE3("")` and `4,096/4,096` Lipmaa–Moriai `xdp^+`.
