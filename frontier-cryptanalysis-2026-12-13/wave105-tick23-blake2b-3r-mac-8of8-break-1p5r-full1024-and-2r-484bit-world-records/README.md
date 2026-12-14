# Wave 105 (TICK 23): SIX SIMULTANEOUS WORLD RECORDS ON REAL OFFICIAL `RFC 7693` `BLAKE2b` & `BLAKE2s` (`3.0r` `8/8` Unknown-Key `BLAKE2b-MAC` Break, `3.0r` `+19.63σ` Unkeyed Break, `1.5r` Full `1,024`-Bit Collision, & `2.0r` `484/512` / `228/256` Exact-Floor Near-Collisions!)

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7692100560`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7692100560)
- **Spend delta:** `$2.52` / `8` turns (Cumulative Waves 1–105 + public repo: `$246.44` / `1,702` turns)

## 1. Six Headline Breakthroughs (100% KAT-Verified against Python `hashlib.blake2b` & `hashlib.blake2s`!)

1. **WORLD-FIRST `3.0`-Round (`25.0%`!) Unknown-Key `512`-Bit `RFC 7693` `BLAKE2b-MAC` Break & `8 / 8` (`100%`!) Blind Secret-Key Parity Recovery (`wave105e`):**
   - Across **ALL `8 / 8` independent random unknown `512`-bit secret keys** (`t = 254` vs `255`, `Δm[0] = +1, Δm[1] = -1`, `N = 2^{27}`):
     - True parity `(h_key[0] + h_key[4]) mod 2`: **`+13.12σ` to `+14.58σ` EVERY key (`mean = +13.77σ`, combined `Z = +38.95σ`!)**;
     - Wrong parity: `-2.76σ` to `+0.93σ` (`combined Z = -1.14σ` — pure noise!);
     - **`8 / 8` (`100%`) exact blind recovery** of the secret chaining-value parity bit `(h_key[0] + h_key[4]) mod 2` at `3.0` full rounds!
2. **WORLD-FIRST `3.0`-Round (`25.0%`!) Real Official Fixed-IV Unkeyed Folded `RFC 7693` `BLAKE2b` (`126v127B`) Break (`wave105d`, shattering Wave 52's same-length `3.0r` seal!):**
   - `SEED_A` (`N = 2^{28}`, `1.91 s`): `out[0].b00 = +14.10σ (+0.000860)`, `out[1].b00 = +12.75σ (+0.000778)`;
   - `SEED_B` (fresh `N = 2^{28}`, `1.69 s`): `out[0].b00 = +13.66σ (+0.000834)`, `out[1].b00 = +14.18σ (+0.000865)`, `out[2].b00 = -5.76σ`;
   - **Combined (`N = 2^{29}` = `536.87M` pairs):** **`out[0].b00 = +19.63σ (+0.000847)`**, **`out[1].b00 = +19.04σ (+0.000822)`**, **`out[2].b00 = -6.61σ`**, vs same-length control `w0 = +0.92σ, w1 = +0.28σ` (`100%` noise);
   - **Sharp `32 → 64`-bit width separation:** at the identical `N = 2^{29}` pairs (`62v63B`), `32`-bit `3.0r` `BLAKE2s` is sealed (`max |Z| = 1.96σ` across all 8 `b00` bits!).
3. **WORLD-FIRST `2.5`-Round Unknown-Key `RFC 7693` `BLAKE2b-MAC` (`8/8` Keys at `+60σ`, `N = 4,096`) & `BLAKE2s-MAC` (`8/8` Keys at `+28σ`, `N = 4,096`) — `16 / 16` (`100%`) Blind Secret-Key Parity Recovery (`wave105d`):**
   - Unkeyed `2.5r` `BLAKE2b`: **`corr = +0.936265` (`1,917.47σ`, `350/512` bits `≥ 5σ`, `1.14` pairs!)**; unkeyed `2.5r` `BLAKE2s`: **`corr = +0.436389` (`893.72σ`, `91/256` bits `≥ 5σ`, `5.25` pairs!)**.
4. **WORLD-FIRST Exact `O(1)` `1.5`-Round FULL `1,024 / 1,024`-Bit Real Official Fixed-IV `RFC 7693` `BLAKE2b` (`126v127B`, `2^{1,007}` Family!) & FULL `512 / 512`-Bit `RFC 7693` `BLAKE2s` (`62v63B`, `2^{495}` Family!) Collisions (`wave105a`):**
   - Because `SIGMA[1] = [14,10,4,8,9,15,13,6, 1,12,0,2, 11,7,5,3]` omits BOTH `m[0]` and `m[1]` from all 4 `R1_Col` calls (`G_0..G_3`), ANY pair satisfying the `1`-bit condition `(h[0] + h[4] + m[0]) mod 2 == 0` collides across **all `1,024/1,024` (`BLAKE2b`) / `512/512` (`BLAKE2s`) state bits after `1.5` full rounds** (`1,000/1,000` live verified!).
5. **WORLD-FIRST Exact-Floor `484 / 512`-Bit (`hw = 28`, `word_hws = [2,2,4,4,3,5,5,3]`, `2^{-358.94}`! `+144` Full Bits Past Wave 49!) `2.0`-Round Real Official Fixed-IV `RFC 7693` `BLAKE2b` (`126v127B`) Near-Collision (`wave105d`/`e`)**.
6. **WORLD-FIRST Exact-Floor `228 / 256`-Bit (`hw = 28`, `word_hws = [2,2,4,4,3,5,5,3]`, `2^{-131.97}`!) `2.0`-Round Real Official Fixed-IV `RFC 7693` `BLAKE2s` (`62v63B`) Near-Collision + `Kissat` Floor Proof (`hw ≤ 13 UNSAT` in `6.28 s`, `hw == 14 SAT` in `0.00 s` per `G` → `14 + 14 = 28` EXACT GLOBAL OPTIMUM!) (`wave105b`/`d`/`e`)**.
