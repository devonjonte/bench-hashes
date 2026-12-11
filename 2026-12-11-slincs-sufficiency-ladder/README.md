# 2026-12-11: SLINCS-Sufficiency Deterministic Forgery Ladders (`BLAKE3` & `SHA-256`)

**Question (Zooko):** At what reduced round/step count `N` does `BLINCS[BLAKE3f-rN]-short` / `SLINCS[SHA256f-rN]-short` (`|M| <= 64 B`, target security level $2^{128}$, $q_s \le 10^9$ signatures) resist deterministic forgery below $2^{128}$, and how does that threshold compare against the collision-resistance frontier for each primitive?

## Summary of Results

| Primitive | Full Depth | Collision Break Frontier | Short-Input Forgery Frontier (`< 2^{128}`) | Fraction Broken |
| :--- | :---: | :---: | :--- | :---: |
| **`BLAKE3f`** (hardened `2026-12-10-r2`) | 7 rounds | 2 rounds (`2^{62.62}`, `28.6%`) | Broken at `N = 1` (`48 μs`, Algorithm `A_1`); **stopped at `N = 2`** | `1 / 7` (`14.3%`) |
| **`SHA256f`** | 64 steps | 38–39 steps (`2^{54.8}`–`2^{85.3}`, `60.9%`) | Broken through `N = 23` (`2^{113}` time / `2^{112}` RAM, Double-Bridge `S_{20..23}`); **stopped at `N = 24`** (or stopped at `N = 21` under `O(1)` RAM / HashSmash `T × M′` cost) | `23 / 64` (`35.9%`) |

## Files & Reproduction

- `BLAKE3_LADDER_NOTES.md`: Complete Algorithm `A_1` (`N = 1`) and "Why I stopped at `N = 2`" analysis across all four hardened `BLINCS` surfaces.
- `forge_blincs_r1_short.py`: Standalone Python verifier running 650/650 deterministic `O(1)` forgeries across all message lengths `0..64 B` (`python3 forge_blincs_r1_short.py`).
- `SHA256_LADDER_NOTES.md`: Complete Algorithms `S_{1..23}` (including `bridge8`, 64-bit Bridge-MITM, and Double-Bridge Complete Separation) and "Why I stopped at `N = 24`" analysis across all five surfaces.
- `verify_sha256_ladder.py`: Standalone Python verifier running live `N = 1..17` deterministic forgeries and `100/100` bit-exact verification of Double-Bridge Complete Separation for `N = 20..23` (`python3 verify_sha256_ladder.py`).
- `SHA256SUMS` & `BLAKE3SUMS`: Dual cryptographic checksums for all archived artifacts.

Interactive web presentation: `https://devonjonte.github.io/blincs-paper/slincs-sufficiency.html`
