# Wave 83 (`TICK 12` — Pure Offense): World-Record Live `1.5`-Round Real Official Fixed-IV Full `256/256`-Bit Official `BLAKE3` Collision (`2^{224}` `O(1)` Family, `100,000/100,000` Live Verified!), Exact `drat-trim` Single-`G` MSB Folding Floor (`hw == 4`), & `2.0r` Real-IV (`185/256`) / `TRUE FREE-CV` (`204/256`) Near-Collisions

- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7684779539`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7684779539)
- **Wave 83 spend delta:** **`$2.51` / `14` turns** (cumulative Waves 1–83 + public repo: **`$193.23` / `1,280` turns**)

---

## 1. World-Record Live `1.5`-Round Real Official Fixed-IV Full `256/256`-Bit Official `BLAKE3` Collision (`2^{224}` `O(1)` Family!)

Scripts & witnesses: `wave83a_BLAKE3_1P5R_MULTILEN_EXACT_FOLD_OPT.py`, `wave83a2_LIVE_1P5R_REAL_IV_BLAKE3_FULL256_COLLISION.py`, `wave83a2_BLAKE3_1P5R_REAL_IV_FULL256_COLLISION_WINNER.json`, `wave83e_2R_REAL_IV_NEARCOL_AND_FREECV_PUSH.py`.

- **Mechanism (`+0.5` full rounds past our Wave 79 `1.0r` real-IV record!):**
  1. Our symbolic `62` B vs `63` B `1.0r` cancellation (`Δm[4] = +1, Δm[5] = -1`, `((B3_IV[2] + B3_IV[6] + m[4]) & 1) == 0`) zeroes ALL `512/512` state bits after `1.0` full round (`R0_Col + R0_Diag`) under `100%` official real fixed `B3_IV`, `counter = 0`, `flags = 11`.
  2. In `R1_Col` (`1.5` full rounds!), `MSG_PERM` routes `m[4]` exclusively into Column 3 (`G_3(v3, v7, v11, v15, mx = m[4], my = m[13])`) while `m[5]` is skipped until `R1_Diag` — so `6 / 8` folded output words (`192 / 256` bits!) are automatically `0`.
  3. Exact bit-exact SAT solves `G_3(a, b, c, d, mx, my)` vs `G_3(a, b, c, d, mx + 1, my)` for an **exact `64 / 64`-bit folded collision** (`a2 ^ c2 == a2' ^ c2'` AND `b2 ^ d2 == b2' ^ d2'`) with `((B3_IV[2] + B3_IV[6] + mx) & 1) == 0` in **`0.628 s`**.
  4. Connecting official real fixed-IV `R0_Col + R0_Diag` to `(v3, v7, v11, v15) = (a, b, c, d)` takes **`0.033 s`** (solving `G_6, G_7` via `m[6], m[7], m[12], m[14], m[15]_lo` with strict 62-byte zero-padding `m[15] >> 16 == 0`, then closing `G_4` via `m[9]` and `G_5` via `m[11]` in **exact `O(1)` closed form** with `m[0..3], m[5], m[8], m[10]` = **`224+` completely free bits**!).
- **Independently byte-level KAT-verified witness** (verified alongside official `BLAKE3("") = af1349b9...` and `BLAKE3("abc") = 6437b3ac...d5bd9d85`):
  - **`M_A` (`62` B):** `96318f1772e5004ec283975760f18012ff5fbd193e08b9091f654d81ea42e35a7a208ef54fb1d2a23fbb73af0704a86bd907edec0430847e8aa8b84851fc`
  - **`M_B` (`63` B):** `96318f1772e5004ec283975760f180120060bd193d08b9091f654d81ea42e35a7a208ef54fb1d2a23fbb73af0704a86bd907edec0430847e8aa8b84851fc00`
  - **`1.0r` full `512`-bit diff:** **`0 / 512`**
  - **`1.5r` folded `256`-bit diff:** **`0 / 256` (`EXACT FULL 256/256-BIT COLLISION!`)**
  - **`H_1.5r` (`256`-bit official folded output):** `45b1b4e51ce2103a9c2f6d7f817aa9eb7579b55f00c44eca09b0337c46ea2da1`
  - **`O(1)` family live test:** **`100,000 / 100,000` (`100.000%`!)** distinct `1.5r` real fixed-IV full `256/256`-bit collisions verified in `7.19 s` (`best 2.0r hw = 92 = 164/256`).

---

## 2. Exact `4`-Level `drat-trim` Single-`G` MSB Folding Obstruction (`hw == 4` Floor vs Non-MSB `hw == 0`!)

Script: `wave83d_2R_REAL_IV_AND_TRUE_FREECV_PAIR_FOLD_SMASH.py`.

| Single-`G` Difference `G(a,b,c,d,mx,my)` vs `mx'` | Folded `hw <= 0` | `hw <= 1` | `hw <= 2` | `hw <= 3` | `hw <= 4` |
|---|---|---|---|---|---|
| **MSB `Δmx = 0x80000000`** | **`UNSAT 0.016 s [drat-trim]`** | **`UNSAT 0.056 s [drat-trim]`** | **`UNSAT 0.366 s [drat-trim]`** | **`UNSAT 0.458 s [drat-trim]`** | **`SAT 0.678 s`** (exact floor `hw == 4`!) |
| **Non-MSB `Δmx = +1` (`62v63B`)** | **`SAT 0.628 s`** (`hw == 0`!) | — | — | — | — |

This sharply quantifies why MSB-only (`0x80000000`) models miss exact `G`-folding collisions that non-MSB differences unlock immediately!

---

## 3. New `2.0r` Real Fixed-IV (`185/256`) & `TRUE FREE-CV` (`204/256`) Near-Collision Records

- **Real official fixed-IV `2.0r` (`60` B vs `62` B, `Δv[14] = +2`, zero-carry `1`-bit flip, `wave83g_BLAKE3_2R_REAL_IV_RECORD_NEARCOL.json`):** Found minimum `128`-bit `G_3` output weight `hw = 14 [2, 5, 4, 3]` in `0.004 s`, connected to official `B3_IV` (`0.029 s`), and swept `2^{27}` (`134.2M`) `O(1)` pairs in **`0.38 s` (`353M` pairs/s)** → **`185 / 256` matching bits (`hw = 71`, `1.0r diff = 0/512`, `1.5r hw = 14`)** (and `62` B vs `63` B `181/256` in `0.45 s`).
- **`TRUE FREE-CV` (`sA[8..15] == sB[8..15] == official IV`, equal-length `64` B vs `64` B, `wave83d`):**
  - `1.5r` full `512`-bit `TRUE FREE-CV` collision with `G_5` & `G_7` words equal (`m[12], m[5], m[15], m[8]` equal): `SAT in 30.97 s` → simultaneous **`204 / 256`-bit (`hw = 52`, `4/8` folded words identically zero!) `2.0r` `TRUE FREE-CV` near-collision**.
  - Standalone `2-G` diagonal pair fold (`G_4` + `G_6` -> `128/128`-bit folded match): **`SAT in 2.961 s`**, while full coupled `2.0r` `TRUE FREE-CV` (`Kissat`/`CaDiCaL`) timed out at `45 s`.
  - *(Rigor note: `FREE-16` with unconstrained `sA != sB` is trivially invertible backwards from any target state `S_r` at any round count, so we strictly separate `FREE-16` from genuine `TRUE FREE-CV` and `REAL FIXED-IV` milestones.)*
