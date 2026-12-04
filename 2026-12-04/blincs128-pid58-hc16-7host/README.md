# 7-Host Single-Core Benchmarks: BLINCS-128-0x58 (`05933b60`) & BLINCS-144-0x59 (`fff5f24d`) on `blake3-servil-core =0.15.0`

- **Question:** Measure initial 7-host single-core performance of `BLINCS-128-0x58` (`BLINCS-BLAKE3-q40-128-hc16-7-7-7-7-14`, `PID = 0x58`, `6,720 B`) alongside `BLINCS-144-0x59` (`PID = 0x59`, `9,712 B`), `SLH-DSA-128s`, `ML-DSA-44` (`mldsa-native` & `pyca/verified-garbage`), and `FAEST-EM-128s`.
- **Commits:** `devonjonte/signet:blincs-pid58` @ `05933b60d3bb2a51e3bc5757239d26e6d02600cc`, `devonjonte/signet:blincs144-pid59` @ `fff5f24d5fe39d6e7979180bcf91dac4e86f17ce`, `devonjonte/bench-sigs:main` @ `e91f336b5076c708cf9da67264146212a9db74d8`, `blake3-servil-core = 0.15.0+17c33b53947bc29db51a058ec5f9ff304021626b`.
- **Command:** `bench-sigs --contender signet --when-quiet --batches 8 --batch-ms 120 --idle-batches 12 --layout-pad $((r*64))` (`r = 0..3`, 4 alternating layouts per host across 6 bare-metal hosts + `arm-vm`).
- **Verdict:** `BLINCS-128-0x58` is `-57.7%..-61.1%` faster KeyGen, `-47.2%..-51.6%` faster Sign 64 B, and `-50.4%..-59.5%` faster Verify 64 B than `BLINCS-128-0x56`; #1 fastest Verify 1 MiB on all 7 hosts (`74.0 µs` on 9700X) and #1 fastest Sign 16 MiB on all 6 bare-metal hosts (`4.27 ms` on 9700X, `10.18 ms` on Apple M6).
- **Published:** `https://devonjonte.github.io/bench-sigs/` and `servil-software-factory/signet#7`.
