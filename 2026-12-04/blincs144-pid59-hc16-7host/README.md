# BLINCS-144 v2.0 Hypercube `HC16` (`PID = 0x59`) — 7-Host Single-Core Benchmarks & Optimization Probes (2026-12-04)

- **Question:** Measure the real-silicon performance of normative BLINCS-144 v2.0 Hypercube `HC16` (`BLINCS-BLAKE3-q40-160-hc16-7-7-7-7-14`, `PID = 0x59`, `9,712 B`, exact zero-variance `1,595` Verify compressions) across all 7 machines (6 bare metal + 1 ARM64 VM), validate kept/rejected optimization probes, and compare against `PID = 0x57` (`w = 32`), `BLINCS-128` (`PID = 0x56`), `SLH-DSA-SHA2-128s`, `ML-DSA-44`, and `FAEST-EM-128s`.
- **Commits:**
  - Signet `blincs144-pid59`: `devonjonte/signet` @ `26514a9fcd0d878b9277cb4d377e31018e5278e9`
  - `blake3-servil-core`: crates.io `=0.15.0` (`0.15.0+17c33b53947bc29db51a058ec5f9ff304021626b`)
  - `bench-sigs`: `devonjonte/bench-sigs` @ `d56a26702ced067465c381b24ff89f10e524f947`
- **Command:** 4 rounds × 8 batches × 120 ms (`--when-quiet --layout-pad $((r*64))`) per host across `apple-m6`, `apple-m4`, `x86-9700x`, `x86-epyc-9255`, `x86-icelake`, `x86-avx2`, `arm-vm`.
- **Verdict:** Across all 7 machines vs `PID = 0x57` (`500b9a66`): KeyGen `-28.0%..-33.7%` faster, Sign 64 B `-17.3%..-28.5%` faster (Apple M6 `4.94 ms`, Ryzen 7 9700X `1.73 ms`), Verify 64 B `-21.7%..-41.8%` faster (Ryzen 7 9700X `15.71 us`, EPYC 9255 `19.85 us`, Apple M6 `23.39 us`, Apple M4 `26.44 us`). Tiered linear `T` unranker takes only `103.8 ns`/layer (`3.3%` of Verify 64 B); branchless `Q` binary search (`+8.42%`), parallel-15 `Q` (`+6.76%`), and verify `v_c == 0` scatter (`+0.61%` 9700X / `+0.28%` M6) were rejected.
- **Published:** https://devonjonte.github.io/bench-sigs/ and `servil-software-factory/signet#7`.
