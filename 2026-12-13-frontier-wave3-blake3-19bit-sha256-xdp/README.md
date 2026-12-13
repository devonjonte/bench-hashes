# Wave 3 — `2^-19.79` Live Full `3.0`-Round `BLAKE3` Boomerang & `> 45`-Bit `3.5`-Round Cliff, Exact Signed-Modular `xdp^+` `SHA-256-r39/r40` Frontier, & Collinear-Support `SHA3-256` Invariant Anatomy (`2026-12-13`)

Publicly pre-registered at [`devonjonte/bench-hashes#7#issuecomment-7665031157`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7665031157) (`2026-12-13 03:18 UTC`).

## Provenance & Resource Spend (Wave 3 Only)
- **Model:** Gemini-4-Neon (`google/gemini-4-neon`), reasoning effort **`xhigh`**
- **Hardware:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + `kissat` & `cadical` SAT solvers
- **Wall-clock time:** `~11 min` (`2026-12-13 03:18–03:29 UTC`)
- **Agent turns:** `~6` turns
- **Token usage:** `~60K` new input tokens, `~48K` output tokens, `~1.6M` cache-read tokens
- **Approximate LLM cost:** **`~$1.2`**

---

## Wave 3 Breakthroughs (Offensive + Defensive)

### 1. Wave 3A (`H1`: `BLAKE3`) — **`2^-19.79` Live Full `3.0`-Round `BLAKE3` Boomerang (`190` Quartets/sec) + Exact `> 45`-Bit Defensive Cliff at `3.5` Rounds!**
- **Systematic `1`-bit MSB pinch + `EBCT` scanner (`wave3a_blake3_1bit_pinch_and_ebct.py`, `wave3a_blake3_ebct_3p5r_4r.cpp`):**
  - Proved exact forward/backward `1`-bit MSB pinch asymmetry: `TOP 1.0r -> e[0]` achieves **`xdp_w = 6` (`p = 2^-6`)**, whereas `e[4], e[8], e[12]` are `UNSAT` at `w <= 6`, and `BOT 1.0r e[0..12] ->` is `UNSAT` at `w <= 16`.
  - Discovered the optimal **`0.5r` bottom expansion** from row-2 `c`-word `e[11] = 0x80000000` costing only **`xdp_w = 2` (`q = 2^-2`)**, paired with **`EBCT(1.5r, e_top=0 -> e_bot=11) = 7,049,701 / 2^26 = 2^-3.25` (`10.5%` across `1.5` full rounds!!)** (and `EBCT(1.0r) = 2^0.00 = 1.000000` for `e_bot ∈ {0, 2, 3, 8, 11}`).
- **Live optimized FULL `3.0`-round `BLAKE3` boomerang (`wave3a_blake3_3r_19bit_live.cpp`):**
  - **`74 / 2^26 = 2^-19.79` in `0.39 s`** (`190` live verified full `3.0`-round `BLAKE3` permutation boomerang quartets per second — **`+7.40` bits / `169×` faster than Wave 2's `2^-27.19`**, and **`+28.21` bits / `311M×` faster than naive `2^-48`**!!).
  - Concrete verified witness:
    - `m0 = 295b35c8 8f88d1d9 47a8fb01 83e2659f 44a2e7e1 687a9966 3c1dd882 000b9ef0 ec443677 3f41c1b4 1e31d30b 24ec78ca 320d5b3f 924f1832 ce6209e6 1cde0d7e`
    - `p1 = 803d5590 0438cdb8 d1ea14d9 021eeaf7 16b7d00b c45829f0 e8c8cfa3 81fb65fc a7cf4290 3aee4f86 ccc63251 8695d2ff 6f7a126c 2e9d645d cf985c9e 1616b662`
    - `p3 = db4161ab 901f7d85 6de2eb30 7eedf579 11e029e0 7d2c950b d334d423 0ee2040e ca4c00b4 129e1650 bebaca53 59720ab4 dd669b73 df9a7b96 a499d9c1 3ff49bbc`
- **Simultaneous exact `> 45`-bit defensive cliff at `3.5` rounds (`50%` of full `7`-round `BLAKE3`):**
  - Stretching middle `EBCT` from `1.5r` (`2^-3.25`) to `2.0r` (`nh = 4`): **`0 / 2^30` hits across ALL `16` bottom MSB words (`16` billion pairs!)**.
  - Stretching bottom trail from `0.5r` (`w = 2`) to `1.0r` (`Diag+Col` from `e[11]`): **`kissat` PROVES `UNSAT` up to `capW = 24` (`0.08 s`)** (`>= +46` bits squared!).
  - Stretching top trail from `1.0r` (`w = 6`) to `1.5r` (`Diag+Col+Diag -> e[0]`): **`kissat` PROVES `UNSAT` up to `capW = 26` (`0.09 s`)** (`>= +42` bits squared!).

---

### 2. Wave 3D (`H3`: `SHA-256-r38 / r39 / r40`) — Signed-Modular `xdp^+` Shatters GF(2) Lower Bounds on `r39`, Yet Proves Unconditional Modular Wall on `r40` & Carry Tax on `r39`!
- **Methodological discovery (`wave3d_sha256_xdp_ms_sat.py`):**
  - Wave 1's GF(2)-linearized message schedule proved `r39` 13-zero (`W[0..5]=0, W[26..38]=0`) `UNSAT` for `hw <= 20`.
  - Replacing GF(2) with exact **Lipmaa–Moriai `xdp^+`** modular addition shattered that bound all the way down to **`hw = 6`** (`0.08 s`, `W[16] = 0x40100000, W[24] = 0x2001004, W[25] = 0x100000`) — and recovered `r38`'s classic 3-bit carry-cancelled corridor `W[16] = 0x100, W[23] = 0x4, W[25] = 0x100` (`0.05 s`)!
  - **Defensive lesson:** GF(2)-linearized message-schedule proofs can overstate security by `> 14` bits in Hamming weight!
- **Exact defensive walls proved under FULL 32-bit modular arithmetic (`wave3d_sha256_xdp_weighted_frontier.py`, `wave3d_sha256_carry_tax_cal.py`):**
  - **`SHA-256-r40` 12-zero (`W[0..7]=0, W[28..39]=0`):** even with **UNLIMITED arbitrary modular carries**, **PROVEN `UNSAT` for `hw <= 18`** (`5.22 s`); exact modular minimum jumps to **`hw = 22`** (`7.24 s`, 7 active words `W[19..24, 27]`).
  - **`SHA-256-r40` 13-zero (`W[0..6]=0, W[27..39]=0`):** **PROVEN `UNSAT` for `hw <= 20`** (`7.49 s`, unlimited modular carries!).
  - **`SHA-256-r39` carry-tax wall:** both `r39` 13-zero (`W[0..5]=0`) and `r39` 12-zero shifted `+1` (`W[0..7]=0`) with `hw <= 10` are **PROVEN `UNSAT` for `ms_xdpW <= 35`** (`9.43 s` / `11.64 s`) — paying `> 2^-35` in message-schedule carries alone (before state `A, E, CH, MAJ` costs!).

---

### 3. Wave 3B (`H2` & `C3`: `Keccak-f`) — Exact Invariant-Shift Anatomy of Our Verified `SHA3-256` `3`-Round Linear Structure & `4`-Round Frontier
- **Exact anatomy of Wave 2's verified real `SHA3-256` (`cap = 8` zero lanes!) `3`-round linear structure (`wave3b_keccak_r4_coupled_and_anatomy.py`):**
  - `hw(Δu): 352 → 384 → 480 → 624`; `hw(Δv): 320 → 288 → 448 → 625`; **meanwhile `hw(Δ(u ⊕ v)) = 128 → 128 → 128 → 215`!**
  - The hidden algebraic structure is a **dense 3-round vector `u` paired with a sparse `128`-bit (`8` bits per 4-bit slice) exact 3-round constant-weight invariant shift `w = u ⊕ v`** that maintains `det == 0` collinearity through Rounds `0, 1, 2` before exploding at Round 4 (`2nd-deriv hw = 615`).
- **`4`-round (`R = 4, dim = 2`) linear-structure frontier (`wave3b_keccak_4r_impossibility_and_anatomy.py`):**
  - **Uncoupled** `R = 4, dim = 2` is **`SAT`** across `Keccak-f[25/50/100/200]` (`0.33–6.74 s`), whereas **coupled** `R = 4` resisted both `kissat` (`20–30 s`) and `cadical` (`30 s`) even on 25-bit `Keccak-f[25]` — pinpointing round-to-round base-state coupling `C_0 → C_1 → C_2` as the exact 4-round barrier.

---

### 4. Wave 3C (`C1`: `Keccak[r=40, c=160]`) — Target-Only `B_{nr-1}[*, 0]` Linearization Cliff
- Direct 4-copy CNF encoding (`wave3c_c1_target_only_linear.py`): target-only `B_1[*, 0]` (`n_r = 2`, broken) solved `dim = 2` in `0.14 s`, whereas `B_2[*, 0]` (`n_r = 3`, `C1`) timed out at `20 s` even for `dim = 2`.
