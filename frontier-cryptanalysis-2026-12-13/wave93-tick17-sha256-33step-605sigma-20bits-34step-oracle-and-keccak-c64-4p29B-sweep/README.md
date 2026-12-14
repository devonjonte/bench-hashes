# Wave 93 (TICK 17 — Pure Offense): `SHA-256` `naf(dW[24]) = 7` `24`-Step Collision (`605.57σ`, `20/32` Bits at `33/64`-Step!), `30M`-Sample `(e & DELTA)` Law & `34/64`-Step Oracle (`+0.385` at `dW[24] = MSB`), & `4.29B`-Pair `c6[4]` `90.5M`/s `5`-Round Keccak Sweep

- **Date:** 2026-12-14 UTC
- **Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7687750037`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7687750037)
- **Spend delta:** `$1.25` / `7` turns (Cumulative Waves 1–93 + public repo: `$215.16` / `1,449` turns)
- **Compute host:** `x86-workhorse` (64-thread Zen-4, `kissat`, GCC `-O3 -march=native -fopenmp`)

## 1. Headline Results

1. **`SHA-256` `30M`-Sample `(e_7 & DELTA)` Carry-Cancellation Law, `naf(dW[24]) = 7` `24`-Step Collision, & `605.57σ` (`20 / 32` Bits!) at `33 / 64`-Step (`51.6%`) (`wave93a`):**
   - Across `30,000,000` random `(e, f, g)` triples for `DELTA = 0x02880100`:
     - `(e & DELTA) == 0`: **`0 / 10M` hit `naf <= 5`** (`min_seen = 6`, `21,871` at `naf <= 6`).
     - `(e & DELTA) == DELTA`: **`4,821 / 10M` hit `naf <= 5` and `443 / 10M` hit `naf <= 4`** (`min_seen = 3`!).
     - `Kissat` verified **`dW[8] == 0x80000000` (`MSB`) is `SAT` in `0.01 s`** on `DELTA = 0x02880100`.
   - Hunting `35 s` on 64 threads produced `4` new `naf <= 9` `24`-step full `256/256`-bit `SHA-256` collisions down to **`naf(dW[24]) = 7`** (`dW[24] = 0xfe1f830f`), locking exact `dW[25] = dW[26] = 0` via MITM (`w11 = 0x487a0048, w24 = 0xcafac021`) and hitting **`605.57σ` (`20 / 32` bits >= `5σ`!)** on true black-box `33 / 64`-step (`51.6%`) FIPS 180-4 `SHA-256` (`N = 2^{27} = 134.2M` pairs; `34/64`-step `2.56σ`).
   - **Exact `34 / 64`-Step (`53.1%`) & `35 / 64`-Step (`54.7%`) Oracle Phase Diagram (`N = 200,000`, `dW[25] = dW[26] = 0`):**
     - `dW[24] = 0x80000000` (`MSB`, `hw = 1`): **`34/64` = `172.35σ` (`corr = +0.38538`, `~7` pairs!)**, `35/64` = `2.19σ`.
     - `dW[24] = 0x00010000` (`hw = 1`): **`34/64` = `66.54σ` (`corr = -0.14878`, `~45` pairs!)**.
     - `dW[24] = 0x10040001` (`naf = 3`): `34/64` = `3.24σ` (`-0.00724`).

2. **`2.1×`-Accelerated `90.5M` Pairs/s `c6[4]` `5`-Round Keccak Sweeper (`4.29B` Pairs!) & Hybrid `SHA3-256` `c6[4]` Verification (`wave93b`):**
   - Skipping redundant `R_0..R_2` on lane `B` (`B_3 = A_3 ^ L(c6[4])`) + Row-0-only `χ_4` doubled sweep throughput to **`90.5M` pairs/sec** (`2^{32} = 4,294,967,296` pairs in `47.46 s`): observed **`4` independent `hw = 7` (`249/256`, `p ≈ 2^{-30.0}`)** hits and `0` `hw = 6` hits (`p < 2^{-32}`, matching `c6[4]`'s theoretical `W_R3 + W_R4 ≈ 35`-bit cost!).
   - Also confirmed hybrid `--max-ddt2 40` generalizes cleanly to `c6[4]` on real `135`-byte FIPS 202 `SHA3-256` (`SAT 5.58 s`, `linB1_dim = 144 → 3r-LOCKED DIM = 29` = `2^{29}` pairs!).
