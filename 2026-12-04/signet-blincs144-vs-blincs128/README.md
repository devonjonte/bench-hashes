# Signet BLINCS-144 (`PID = 0x57`) vs BLINCS-128 (`PID = 0x56`) — 5-Host Single-Core Benchmark

- **Question:** How fast is the standalone `BLINCS-144` (`BLINCS-BLAKE3-q40-160-w32-7-7-7-7-14`, `PID = 0x57`, `8,712 B` sig, `40 B` vk) Signet implementation compared apples-to-apples against `BLINCS-128` (`PID = 0x56`, `5,760 B` sig, `32 B` vk) on both `blake3-servil-core 0.13.0` and `0.14.0` across all 5 Linux measurement hosts?
- **Commits:**
  - `BLINCS-144` (`PID = 0x57`): `devonjonte/signet@blincs144-pid57` = `e2c494f9865b2ca4a6356c67751a06d028524d1f` (docs commit `587af4fdfd77f26d6defc1f1f65775c9510d8503`), `blake3-servil-core = 0.14.0+e639307ba389f1531b964764405094269eee6373`.
  - `BLINCS-128` (`PID = 0x56`): `devonjonte/signet@blincs-q40-pid56` = `f49f09ca472912c8091516c16324dfba59405112`, tested on pinned `blake3-servil-core = 0.13.0` and patched `= 0.14.0+e639307ba389f1531b964764405094269eee6373`.
- **Command:** `run.sh` submitted via `bin/bench-submit` (under `bench-turn`) to `x86-9700x`, `x86-epyc-9255`, `x86-icelake`, `x86-avx2`, and `arm-vm`.
- **Verdict:**
  - `BLINCS-144` (zero new `blake3-servil-core` kernels) runs in `145.10 ms` KeyGen / `9.07 ms` Sign (`64 B`) / `40.9 µs` Verify (`64 B`) on Ryzen 7 9700X (`181.81 ms` / `11.31 ms` / `47.8 µs` on EPYC 9255; `528.15 ms` / `27.99 ms` / `123.2 µs` on Xeon Gold 6330; `378.40 ms` / `19.06 ms` / `77.7 µs` on EPYC 7443; `964.38 ms` / `47.43 ms` / `176.5 µs` on AmpereOne VM).
  - Apples-to-apples on `0.14.0`, `BLINCS-144` is `1.17×–2.12×` slower at KeyGen, `1.48×–3.12×` slower at Sign (`64 B`), and `1.26×–1.60×` slower at Verify (`64 B`) vs `BLINCS-128` (compression ratio is `1.09×` / `1.13×` / `1.13×`). The extra factor comes from `0.14.0` having specialized kernels for `N = 16` (`32 B`/`48 B`) while `N = 20` uses scalar `convenience::hash_xof` (`40 B` `PRF_PAIR`) and `Batch::from_blocks_with` (`36 B`/`56 B`).
- **Posted:** `devonjonte/signet@587af4fdfd77f26d6defc1f1f65775c9510d8503:BENCHMARKS.md` and morning report to Zooko.
