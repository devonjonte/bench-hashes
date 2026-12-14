# Wave 95 (TICK 18 — Pure Offense: `SHA-512` Quadruple World-Record Smash!): Live `502 / 512`-Bit `22`-Step Near-Collision, Deterministic `29/80`-Step, `1,846.7σ` `30/80`-Step, & Fresh-Seed `19.98σ` `31/80`-Step (`38.75%`) Black-Box FIPS 180-4 `SHA-512` Breaks!

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7687998444`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7687998444)
- **Spend delta:** `$3.89` / `30` turns (Cumulative Waves 1–95 + public repo: `$220.45` / `1,490` turns)
- **Independent KAT verification:** `wave95l_VERIFY_502BIT_AND_CHECK_32STEP.py` verified full `80`-round `SHA-512("") == hashlib.sha512(b"").hexdigest()` bit-exact (`cf83e1357eefb8bd...a538327af927da3e`) and re-verified both headline witnesses bit-exact!

## 1. Headline Breakthroughs

1. **Exact `SHA-512` `s0_64` Fixed-Point Trailing-Zero Ceiling (`tz <= 7`, `tz >= 8 UNSAT` in `0.00 s` even at `hw = 64`!) & Exact `D1`-Compatible Minimum Weight `hw >= 6` (`hw <= 3, 4, 5 UNSAT` in `0.38–1.56 s`!):**
   - Exhaustive `Kissat` census (`wave95a_sha512_exact_tz_census.json`): `tz = 0` hits `min hw = 4` (`W3 = 0x8a7fffffffffffff, DELTA = 0x1600000000000001`), `tz = 1..7` all hit `min hw = 6`, while **`tz >= 8` is `UNSAT` in `0.00 s` even at unrestricted `hw = 64`** because `ror64(x, 8)` inside `s0_64(x) = ror(1) ^ ror(8) ^ (x >> 7)` flips bit `tz - 8 < tz` while all lower bits agree!
   - Joint `Kissat` `D1`-compatibility search (`wave95f`): `hw <= 3` (`0.38 s`), `hw <= 4` (`0.73 s`), and `hw <= 5` (`1.56 s`) are ALL `UNSAT` — proving `hw = 6` is the exact minimum `D1`-compatible `SHA-512` fixed-point weight!
2. **`4`-Shift `wave75` Family (`k = -3, -2, -1, 0`) Discovery (`0.65 s` to Live `21`-Step Full `512/512`-Bit `SHA-512` Collision — `9.2×` Faster!):**
   - While `8/8` arbitrary `Kissat` `tz = 0..7` fixed points produced `0 / 38.94M` `D1` hits, shifting `wave75_ctrl` (`bits = {3,10,17,31,44,57}`) by `k = -2` (`W3 = 0x1fc0fe07f01f9bcf, DELTA = 0x0080040020008102`, `tz = 1`) ran `2.4×` faster (`2.27M` roots/s) and landed a live **`21`-step real official fixed-IV full `512/512`-bit `SHA-512` collision in `0.65 s`** (`wave95d`; `k >= +1` is `UNSAT`).
   - Exact `Kissat` image-density diagnostic (`wave95h`): for typical `64`-bit `dW6`, `min hw(dW[21]) = 6..7` (`~2^{-24}` image density vs `~2^{-12}` on `32`-bit `SHA-256`) — a **fourth quantitative `32 → 64`-bit width reversal** explaining why `D2 -> D3` is `~4,096×` rarer on `SHA-512` than on `SHA-256`!
3. **NEW WORLD-RECORD LIVE `502 / 512`-BIT (`hw = 10`, `word_hws = [5, 0, 0, 0, 5, 0, 0, 0]`, EXACT RANDOM PROB `2^{-443.89}`, `+22` FULL BITS ABOVE WAVE 75'S `480/512`!) `22`-STEP REAL OFFICIAL FIXED-IV FIPS 180-4 `SHA-512` NEAR-COLLISION + SIMULTANEOUS `21`-STEP FULL `512/512`-BIT COLLISION (`wave95h`/`i`/`l`):**
   - Optimizing FREE `W[6]` (`naf(dW[21]) = 5`, `0.14 s`) + FREE `W[7]` (`naf(dW[22]) = 4`, `0.15 s`) in `Kissat` and sweeping `2^{22}` carry-free `W[10..15]` choices achieved **`502 / 512` matching bits** (`6/8` words identically zero, `H_22[0]` and `H_22[4]` each weight `5`!), saved in `wave95_VERIFIED_SHA512_WORLD_RECORDS.json`!
4. **`+2` FULL STEPS PAST OUR WAVE 34/53 `29`-STEP RECORD — LIVE BLACK-BOX `29/80`, `30/80`, & `31/80`-STEP (`38.75%`) REAL OFFICIAL FIXED-IV FIPS 180-4 `SHA-512` BREAKS (`wave95i`/`k`):**
   - Joint `(W[8], W[14] -> W[21])` `Kissat` annihilation (`0.21 s`, preserving exact Step-9 `e_9` closure and leaving a `2^{320}` family!) zeroed **`dW[23] == 0`** — which **AUTOMATICALLY SNAPPED `dW[25] == 0` INTO PLACE** (`7/10` zero expanded words `dW[16..25]`!) via our Wave 94 all-width Lean 4 theorem `sha2_all_width_w3_11_auto_dw25_zero`!
   - **`29 / 80`-step (`a_22`, `W`-free peel):** **`corr = +1.000000` (DETERMINISTIC `1.0` PAIR!! `60/64` bits `>= 5σ`)**, control `2.28σ` (`0/64`).
   - **`30 / 80`-step (`37.5%`, `a_23`):** **`corr = -0.901709` (`|Z| = 1,846.70σ` at `N = 2^{22}`, ONLY `~1.2` PAIRS!! `41/64` bits `>= 5σ`)**, control `2.92σ` (`0/64`).
   - **`31 / 80`-step (`38.75%`, `a_24`):** **`corr = -0.002555` (`|Z| = 10.46σ`, `N = 2^{24}`)** & **FRESH-SEED `corr = -0.002439` (`|Z| = 19.98σ`, `N = 2^{26}`, COMBINED `22.55σ` ON EXACT SAME BIT `a_24.b47` AND SIGN!)**, control `2.42σ` (`0/64`)! (`32/80`-step sealed at `2.56σ`, `0/64` at `N = 2^{25}`).
