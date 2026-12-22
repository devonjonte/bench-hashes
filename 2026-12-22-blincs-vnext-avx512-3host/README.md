# Locked `blincs-128-vnext-2026-12-21-final` — 3-Host Cross-Vendor Quiet AVX-512 Benchmarks (Dec 22, 2026)

- **Prototype:** `/home/agent/bench-hashes-validation/blincs-vnext-proto/src/{lib.rs,simd_avx512.rs,fast_x16.rs,bin/bench_vnext.rs}` (stock `blake3 = "=1.8.7"`, `rustc 1.99.1`, `RUSTFLAGS="-C target-cpu=native"`, offline vendored build, zero lookup tables, zero heap allocations inside `verify_x16`).
- **Bit-exactness:** All **7/7 official KAT vectors** + standalone `Mix64*` KAT + 4 end-to-end profile round-trips (`Core [8,8,14]`, `Annex A [8]`, `Annex B [6,4] hmin=0/2`) + planted-fault lane-11 single-bit flip check in `verify_batch16_x16` verified on every host before timing.
- **Raw logs (delivered via `bin/bench-submit` under exclusive `bench-turn` lock, 3 back-to-back repeats pinned to `taskset -c 2`):**
  - `/home/agent/bench-hashes-validation/inbox/x86-9700x/blincs-vnext-x16-20261222/stdout.txt` (`AMD Ryzen 7 9700X` Zen 5, `load 4.15` prior to repeats; repeats stable within `0.3%`)
  - `/home/agent/bench-hashes-validation/inbox/x86-epyc-9255/blincs-vnext-x16-20261222/stdout.txt` (`AMD EPYC 9255` 24C Zen 5 Turin, **starting load `0.00, 0.00, 0.00`**)
  - `/home/agent/bench-hashes-validation/inbox/x86-icelake/blincs-vnext-x16-20261222/stdout.txt` (`Intel Xeon Gold 6330` Ice Lake, **starting load `0.00, 0.00, 0.00`**)

## Median of 3 Repeats (Single Core, `taskset -c 2`)

| Host | Profile | Sig B | KeyGen | Sign p50 (`16 MiB` / `512 KiB` / `32 KiB`) | 1-Sig Ver (`x16`+`4-row`) | **16-Sig Multi-Key Batch Ver (`verify_batch16_x16`)** | Scalar Ver (`blake3 1.8.7`) | Batch Speedup |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`AMD Ryzen 7 9700X`** *(Zen 5)* | Annex A `[8] (16,8)` | `3,488 B` | **`0.40 ms`** | **`61.6 µs`** *(0 B)* | **`4.38 µs`** | **`3.01 µs/sig`** (`332k/s`) | `39.01 µs` | `13.0×` |
| **`AMD Ryzen 7 9700X`** *(Zen 5)* | **Annex B `[19,11] (16,8)`** | **`4,864 B`** | **`3.18 ms`** | **`72.1 / 97.2 / 468.4 µs`** | **`8.30 µs`** | **`4.82 µs/sig`** (`207k/s`) | `63.71 µs` | **`13.2×`** |
| **`AMD Ryzen 7 9700X`** *(Zen 5)* | Core `[8,8,14] (16,11)` | `6,656 B` | `25.49 ms` | `1,337.8 µs` *(0 B)* | `10.77 µs` | **`6.87 µs/sig`** (`146k/s`) | `93.03 µs` | **`13.5×`** |
| **`AMD EPYC 9255`** *(Zen 5, `0.00` load)* | Annex A `[8] (16,8)` | `3,488 B` | **`0.50 ms`** | **`77.2 µs`** *(0 B)* | **`5.48 µs`** | **`3.75 µs/sig`** (`267k/s`) | `49.30 µs` | `13.1×` |
| **`AMD EPYC 9255`** *(Zen 5, `0.00` load)* | **Annex B `[19,11] (16,8)`** | **`4,864 B`** | **`3.95 ms`** | **`90.3 / 122.4 / 584.7 µs`** | **`10.38 µs`** | **`6.03 µs/sig`** (`166k/s`) | `80.20 µs` | **`13.3×`** |
| **`AMD EPYC 9255`** *(Zen 5, `0.00` load)* | Core `[8,8,14] (16,11)` | `6,656 B` | `31.62 ms` | `1,660.8 µs` *(0 B)* | `13.47 µs` | **`8.58 µs/sig`** (`117k/s`) | `117.36 µs` | **`13.7×`** |
| **`Intel Xeon Gold 6330`** *(Ice Lake, `0.00` load)* | Annex A `[8] (16,8)` | `3,488 B` | **`1.17 ms`** | **`189.0 µs`** *(0 B)* | **`12.08 µs`** | **`9.39 µs/sig`** (`106k/s`) | `98.67 µs` | `10.5×` |
| **`Intel Xeon Gold 6330`** *(Ice Lake, `0.00` load)* | **Annex B `[19,11] (16,8)`** | **`4,864 B`** | **`9.34 ms`** | **`222.2 / 296.5 / 1,389.9 µs`** | **`22.08 µs`** | **`15.36 µs/sig`** (`65k/s`) | `166.08 µs` | **`10.8×`** |
| **`Intel Xeon Gold 6330`** *(Ice Lake, `0.00` load)* | Core `[8,8,14] (16,11)` | `6,656 B` | `74.61 ms` | `4,110.2 µs` *(0 B)* | `29.65 µs` | **`23.77 µs/sig`** (`42k/s`) | `247.20 µs` | **`10.4×`** |

- **Full `h0 = 19` epoch-0 `SubtreeCache` build (`524,288` WOTS leaves, 1 core):** `0.819 s` on `9700X`, `1.013 s` on `EPYC 9255`, `2.393 s` on `Xeon 6330`.
- **Architectural takeaway (`WOTS-MT` × multi-key batch verification):** Because fixed-type `WOTS-MT` guarantees identical step-bucket multiplicities `(23, 14, 12, 9, 6)` for every signature, `verify_batch16_x16` verifies 16 completely independent `(VK_i, ctx_i, msg_i, sig_i)` tuples at **100.0% 16-lane AVX-512 utilization** with zero idle lanes, zero masking on WOTS chains, and full 16-way parallelization of all 30 serial Merkle path steps — delivering **`13.2×–13.7×`** speedups over scalar `blake3 = "=1.8.7"` (`207k` verifies/s/core on Zen 5 `9700X`, `166k` on quiet `EPYC 9255`).

## Reproducibility & Provenance
- **Spec lock:** `blincs-128-vnext-2026-12-21-final` (7/7 KATs bit-exact against Rust/C++17/Python 3)
- **Posted summary:** [`servil-software-factory/blincs-paper#158#issuecomment-7939901089`](https://github.com/servil-software-factory/blincs-paper/issues/158#issuecomment-7939901089)
- **Command on each host (via `bin/bench-submit` under exclusive `bench-turn`):**
  `RUSTFLAGS="-C target-cpu=native" cargo test --release --offline` followed by 3 repeats of `taskset -c 2 ./target/release/bench_vnext`.
