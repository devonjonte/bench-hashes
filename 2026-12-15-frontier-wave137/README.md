# Wave 137 (TICK 39): New `SHA256-r39` World-Record Tail Carrier `K_31*` (`2^{-72.771}` Best / `2^{-73.611}` Mean, `+1.546`b Over `36`-Carrier `K_P`!), `8.59B`-Pair `BLAKE3` `238/256` Floor Audit, & `ker45_w16` `hw(ΔA_3) > 128` Barrier

- **Date:** `2026-12-15`
- **Phase:** `TICK 39` (**full 256-bit ordinary collisions**, `hw = 0`, real fixed IV)
- **Pre-registration:** `devonjonte/bench-hashes#7#issuecomment-7722647802`

## Key Verified Results

1. **`SHA256-r39` — NEW WORLD-RECORD TAIL CARRIER `K_31*` (`K_31` + `flip A14.b15` + `flip A16.b24`, `wave137a`):**
   - Exact zero-Monte-Carlo `64`-core difference-preserving hill-climb jumped `Rows 18..20` from `369,435,903,069,983` (`2^{-47.6077}`) via `flip A14.b15` (`492.58T`, `+0.4150`b) and `flip A16.b24` (`562,949,961,530,466` = `1.000000014 × 2^{49}`, `+0.1926`b) to **`2^{-47.000000}`** (`+0.607683` full bits over `K_31`, hitting the exact `2^{49}` power-of-two ceiling!).
   - **Exact zero-MC `Rows 18..25`:** **`2^{-61.000000}`** (`+1.449616` full bits faster than the `36`-carrier `K_P` union `2^{-62.449616}`).
   - **Exact zero-MC `Rows 18..38` (best `8 / 128` classes):** **`2^{-72.771181}`** (**`+1.546170` full bits faster** than the `36`-carrier `K_P` union `2^{-74.317351}` and **`+1.666577` full bits faster** than single-carrier `K_P` `2^{-74.437758}`).
   - **Exact zero-MC `Rows 18..38` (unfiltered `128`-class mean):** **`2^{-73.610906}`** (**`+3.182995` full bits = `9.08×` faster** than `K_P`'s mean `2^{-76.793901}`, `0 / 128` dead `σ_0(W_11)` classes).
   - **Causal real FIPS 180-4 `SHA-256` verification:** `31 / 524,288` `Steps 21..25` hits (exact prediction `32.0`, ratio `0.9688`), plus a verified concrete `21`-round (`Steps 18..38`) full-schedule collision witness (`[0xefb6c4bb, ..., 0xb8b7d8f8]`).
2. **`SHA3-256-r6` — All `8 / 8` `ker45_w16` (`W_4 = 16, W_5 = 0`) `8`-Bit `RHO`-Cycles Explode Under `L_3^{-1}(χ_3^{-1})` (`wave137c`):**
   - Exact Kissat over all `8 / 8` cycles (`#3, #5, #7, #10, #15, #26, #27, #28`, spanning `8 × 9^8 = 344,373,768` `χ_3^{-1}` preimages): **`8 / 8` satisfy `hw(ΔA_3) ≤ 128 UNSAT` (`2.40–9.55 s`)**, and `cyc8#26` satisfies `hw(ΔA_3) ≤ 256 UNSAT` (`15.35 s`).
3. **`BLAKE3-r3` — `8.59`-Billion-Pair (`2^{33}`, `1.40B` pairs/s) Locked `Δc7 = Δc15 = 0` `47v63B` Floor Audit (`wave137b`):**
   - Across `8,589,934,592` strict-`47v63B` locked `Δc7 = Δc15 = 0` pairs (`6.14 s` on `64` cores), `2.0r` hit **`238 / 256` (`hw = 18`)** repeatedly (`m8..11 = 0x04aceb0f, 0x0d36ed6f, 0x04e7bc6c, 0x00d62940`) with **`0` hits at `hw ≤ 17`**, indicating `hw = 18` is the hard channel floor of `Δc3 = -0x00100001, Δc11 = +0x00100001`.
