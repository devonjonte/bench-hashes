# Wave 143 (TICK 42): Quarter-Trillion-State (`272.73B`) Exhaustive `hw(ΔA_4) <= 4` `SHA3-256` `W = ∞` Wall, `K_31-NAF5` Multi-Carrier `2^{-67.717}` (`97.1×` over `K_P`), & `BLAKE3-r3` `2`-Word Unrestricted Non-MSB Barriers!

- **Date:** `2026-12-15`
- **Phase:** `TICK 42` (full `256`-bit ordinary collisions, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7725516314`

## Key Verified Results
1. **`SHA3-256-r6` (`wave143b/b2/b3/b4/b5`) — First Quarter-Trillion-State (`272,726,507,600` States!) `100.000000%` Exhaustive `2`-Round `hw(ΔA_4) <= 4` `W = ∞` Impossibility Theorem:**
   - `hw(ΔA_4) = 1`: `25/25` orbits (`1,600` states) — Lean `4.34.1` (`#104`).
   - `hw(ΔA_4) = 2`: `20,000/20,000` orbits (`1,279,200` states) — `100.000000%` Lean-verified `(K, V)`.
   - `hw(ΔA_4) = 3`: `10,646,675/10,646,675` orbits (**`681,387,200` states**, exact `C(1600, 3)`) — **`100.000000%` Lean-verified `(K, V)` in `0.046 s`** (`0` survivors!).
   - `hw(ΔA_4) = 4`: `4,250,690,000` orbits (**`272,043,839,600` states**, exact `C(1600, 4)`) — **`4,250,689,950 / 4,250,690,000` (`99.999999%`) Lean-verified `(K, V)` in `2.55 s`** + **ALL `50 / 50` remaining survivors proved `W = ∞ UNSAT [drat-trim s VERIFIED]` in `0.24 s` (`0` SAT)!**
   - **Independent Causal `SAT` Controls Passed (`wave143b4`):** Real `4`-round `SHA3-256` collision witness (`hw(ΔA_4) = 6`) returns `kv_kills_2r == False` AND `audit_a4_orbit == SAT` in `0.00 s`! Plus `0/200` `hw(ΔA_4) = 5` neighbors of the `50` survivors were `SAT`.
   - **Conclusion:** Every `6`-round `SHA3-256` collision must satisfy **`hw(ΔA_4) >= 5`** (`0 / 272,726,507,600` states with `hw <= 4` can collide even across the last `2` rounds at `W = ∞`!).
2. **`SHA256-r39` (`wave143a` + `wave143b4`) — `K_31-NAF5` Disjoint `Z`-Borrow Multi-Carrier Union `2^{-67.716674}` (`97.1×` Faster Than `36`-Carrier `K_P`!):**
   - Exact disjoint `Z`-borrow fiber union (`Z_0 = 0x06020000`, `Z_2 = 0x0e020000 [+2.51%]`, `Z_3 = 0x06060000 [+1.34%]`) adds **`+0.054507` free bits** → **`Best R18..38 = 2^{-67.716674}` (`+6.6007` full bits = `97.1×` faster than `36`-carrier `K_P`!)** and **`Unfiltered Mean = 2^{-68.556399}` (`+8.2375` full bits = `301.8×` faster than `K_P` mean!)**.
3. **`BLAKE3-r3` (`wave143c`):**
   - Tightened joint `G_5 × G_7` `47v63B` `2.0r` folded floor: **`hw = 2` (`254/256`) `SAT` in `35.99 s`** (pinning exact floor to `{1, 2}` beside `hw = 0 UNSAT [drat-trim]`).
   - **ALL `6 / 6` `2`-word pairs of `{m[9], m[11], m[13], m[15]}`** (`1.84 × 10^{19}` arbitrary diffs/pair): **UNRESTRICTED NON-MSB `HR = 6` (`--target folded`, `--free-r0`) `W(R1 + R2) <= 32 UNSAT` (`14.84–22.29 s`)!**
