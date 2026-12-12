# Pass-2 Deep Red-Team Log (All Nine Stopping Walls)

**Date:** 2026-12-12 (`01:46–02:24 UTC`)  
**Model & Additional Effort Invested:** **Gemini-4-Neon (`reasoning: xhigh`)** — **~95k additional generated tokens** and **~38 minutes wall-clock time** across all 9 non-100% families (live `x86-workhorse` SAT/OpenMP runs + Python end-to-end 100/100 verifiers).

---

## Three Genuine Frontier Advances (All 100/100 Bit-Exact Live Verified!)

| Family | Pass-1 Frontier | **Pass-2 Frontier** | Gain | New Algorithm & Live Verification | Pass-2 Effort |
| --- | ---: | ---: | :---: | --- | --- |
| **`MMO-AES-128`** (`10` r) | `5/10` (`50.0%`), stop `N=6` | **`6/10` (`60.0%`), stop `N=7`** | **+1 r (+10.0%)** | **`E_6` (`D_msg` Splice-and-Cut MITM via `ShiftRows²` even/odd-column invariant):** `O(2^8)` `BLUE` enumerator (`512` ops, `256 B` RAM, avg `257.7` triples) + `256` `RED` ops -> 32-bit clean tag at `x_3` -> **`2^{120}` time, `< 1 KiB` RAM (`T×M′=2^{120}`)** (`verify_aes_r6_mitm.py`, 100/100 live!). Works even with 2-level KDF! | ~24k tok, ~9 min |
| **`MMO-AES-256`** (`14` r) | `5/14` (`35.7%`), stop `N=6` | **`6/14` (`42.9%`), stop `N=7`** | **+1 r (+7.1%)** | **`A256_6` (same `D_msg` `ShiftRows²` Splice-and-Cut MITM):** fixed `K_msg` makes key schedule irrelevant -> **`2^{120}` time, `< 1 KiB` RAM (`T×M′=2^{120}`)** (`verify_aes_r6_mitm.py`, 100/100 live!). Matches `6/14` Rebound CR and works even with 2-level KDF! | ~10k tok, ~4 min |
| **`MD5`** (`64` s, `-short`) | `43/64` (`67.2%`), stop `N=44` | **`46/64` (`71.9%`), stop `N=47`** | **+3 s (+4.7%)** | **`M_{44..46}` (Round-1 3-Word `IF`-Absorption + Indirect MITM):** `b=3` (`Q_5=0, Q_6=0xFFFFFFFF`) absorbs all `2^{32}` values of `Q_4` strictly into `{M[3], M[4], M[7]}` leaving `S_{16}` identical; `W_R = M[15]` (`> b+4`) stays disjoint through `N=46`, matching at step `22` (`Q_{19}+M[15]==BLUE(S_{23})`) -> **`2^{96}` time, `32 GiB` RAM (`T×M′=2^{111}`)** (`verify_md5_ladder.py`, 100/100 live!). | ~18k tok, ~7 min |

---

## Six Walls That Held Firm Under Pass-2 Red-Teaming

1. **`BLAKE3` (`N = 2 / 7` — HELD FIRM! | ~16k tok, ~7 min):**
   - `cadical` proved **16/16 UNSAT** on all 8 single-output-word 32-byte folded `HR 1..3` linear masks through **`W <= 14` (`0x8`)** and **`W <= 16` (`0x4`, exceeding all `2^{33.9}` `0x4 FORS_PRF` outputs!)** even after giving away `64` bits of `sk_seed` (`h_0, h_4`) to peel `HR 0`.
   - Proved exact minimum 1-half-round (`HR 3` only!) folded linear weight is **`W = 6`** (`UNSAT W <= 5`; SAT `W = 6` at `y[6][13]`) because folding couples two different diagonals.
   - Proved `cadical` **UNSAT through `W <= 36`** on full 2-round `Δt_0 -> HR 0..3` differentials.
   - Discovered a real **`10.26σ`** (`cor = -2^{-9.64}`) bias on artificially isolated `v[8][31] -> y[3][4]` over `HR 1..3` folded (`N = 2^{26}`), AND proved that any real `Δt_0` through `HR 0`'s `G` forces **>= 7 extra active bits** (`dCol0 = (0x80080000, 0x10001000, 0x80000008, 0x808)`), extinguishing the signal down to **`|z| = 3.43` noise (`N = 2^{26}`)**.
2. **`SHA-3 / Keccak-f[1600]` (`N = 5 / 24` — HELD FIRM! | ~8k tok, ~3 min):**
   - Exact Round-0 `χ_0` conflict graph on all 19 Layer-2 bits of `st[4]` (`10/171` edges -> max independent set `I_{11}` = `11` bits with `deg(R0)=1`, `ZERO=256/256` at `N=4`). Minimal-conflict extensions `d = 16, 17, 18` at `N = 5` measured **`ZERO = 0/256, CONST = 0/256, TRUE-LIN = 0/256`**.
3. **`ChaCha` (`N = 7 / 20` — HELD FIRM! | ~3k tok, ~1 min):**
   - Checked `0x4 FORS_PRF`'s `2^{33.9}` outputs (`2^{21.8}` fixed-`Δt_0` pairs): world-record 256-bit `ChaCha-7` needs `2^{48.6}` pairs and `2^{207.7} >> 2^{128}` time.
4. **`SHA-256` (`N = 24 / 64` — HELD FIRM! | ~8k tok, ~3 min):**
   - Computed exact `5 × 8` linear/independence matrix of `Phi_{16..23}(R)` and `Psi_{16..23}(B)` in Double-Bridge `N = 24`: `0/8` equations admit an `O(1)` linear solve on either side, locking the `2^{128}` 2-list wall; confirmed `HRS16` unique tree tweaks block multi-target sharing across `10^9` Merkle/FORS nodes.
5. **`SHA-1` (`N = 34 / 80` — HELD FIRM! | ~12k tok, ~5 min):**
   - Proved exact algebraic dimension wall for fixed-`cv` `160`-bit `SHA-1` indirect partial matching (`g=5`): `dR + dB + M <= 1024 - 32(N - 5) = 96` at `N = 34`, whereas beating `2^{128}` requires `min(dR, dB, M) >= 33` (`dR + dB + M >= 99 > 96`). Attempted linear Round-1 `IF`-absorption (`ΔW[b], -ROL5, -ROR2`), catching rigorously that any `W_R` orthogonal to `[m+g..N-1]` disturbs `W[0..b+5]` and breaks absorption.
6. **`Ascon` (`N = 6 / 12` — HELD FIRM! | ~6k tok, ~2 min):**
   - Exact Round-1 (`N=2`) full-state conflict graph on 19 Layer-2 bits (`135/171` edges -> max R1-independent set = `2` bits `{1, 6}`). Conditional cubes killing all R0/R1 `t_0` quadratic terms (`K0=0`, `K0=0xFFFF..FFFF`, `K1=0`, 64 trials, `FP < 2^{-64}`) measured **`ZERO = 0 / 64`** at `N=6, d=19`.
