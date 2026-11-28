# Nightly drift check: e1966b498bc7 -> e7645eb3f985

- Host: fast-feedback-icelake-147
- Experiment: `bench=523e5c96126cf9cc2767e50095bf9e2abbf27abf|base=e1966b498bc769db3d51451a4ddc8188a19ed593|target=e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b|cells=all|layouts=default`
- bench-hashes: `523e5c96126cf9cc2767e50095bf9e2abbf27abf`
- BLAKE3-Servil base: `e1966b498bc769db3d51451a4ddc8188a19ed593`
- BLAKE3-Servil target: `e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 2 (kept-drift/second)
- Verdict: **no regression** (exit `0`)

## Stage 2 (deciding, kept-drift/second)

compare: old side: bench 523e5c96126c clean; servil e1966b498bc7 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / ManyMessages / 1 | 1144.477 | 1084.746 | x0.948 | faster | 39 of 64 | - | - | x0.956 | x0.951 | x1.029 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 651.558 | 626.052 | x0.961 | level | 43 of 64 | - | - | x0.983 | x0.951 | - |
| blake3-servil-st / solo / IdleManyMessages / 4 | 400.233 | 401.382 | x1.003 | level | 33 of 64 | - | - | x1.001 | x0.999 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 226.958 | 214.795 | x0.946 | faster | 52 of 64 | - | - | x0.980 | x0.951 | - |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.693 | 1.708 | x1.009 | level | 8 of 64 | x1.009 | - | x1.009 | x1.009 | x0.970 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 54.382 | 54.429 | x1.001 | level | 31 of 64 | - | - | x1.002 | x1.000 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 76.517 | 75.865 | x0.991 | level | 35 of 64 | - | - | x0.996 | x0.999 | - |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.248 | 0.243 | x0.979 | level | 61 of 64 | x0.971 | - | x0.979 | x0.943 | x2.794 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.268 | 0.268 | x0.999 | level | 33 of 64 | - | - | x1.000 | x0.943 | x11.876 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 523e5c96126c clean; servil e1966b498bc7 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 20.348 | 19.188 | x0.943 | level | 3 of 4 | - | - | x0.955 | x1.001 | x1.004 |
| blake3-servil-st / solo / OneMessage / 128 B | 11.479 | 10.837 | x0.944 | level | 4 of 4 | - | - | x0.951 | x1.001 | x0.995 |
| blake3-servil-st / solo / OneMessage / 256 B | 6.488 | 6.164 | x0.950 | level | 3 of 4 | - | - | x0.958 | x1.002 | x0.997 |
| blake3-servil-st / solo / OneMessage / 512 B | 4.019 | 3.784 | x0.941 | level | 4 of 4 | - | - | x0.952 | x1.001 | x0.954 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 2.757 | 2.621 | x0.951 | level | 3 of 4 | - | - | x0.955 | x1.001 | x0.978 |
| blake3-servil-st / solo / OneMessage / 1536 B | 4.875 | 4.708 | x0.966 | level | 2 of 4 | - | - | x0.964 | x0.998 | x1.024 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 4.285 | 4.237 | x0.989 | level | 3 of 4 | - | - | x0.989 | x1.001 | x1.012 |
| blake3-servil-st / solo / OneMessage / 2304 B | 4.598 | 4.466 | x0.971 | level | 4 of 4 | - | - | x0.982 | x1.002 | x1.035 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 3.169 | 3.093 | x0.976 | level | 3 of 4 | - | - | x0.976 | x1.001 | x1.047 |
| blake3-servil-st / solo / OneMessage / 3839 B | 2.775 | 2.749 | x0.991 | level | 2 of 4 | - | - | x0.991 | x1.001 | x1.007 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 2.348 | 2.335 | x0.995 | level | 2 of 4 | - | - | x0.993 | x1.001 | x0.978 |
| blake3-servil-st / solo / OneMessage / 4470 B | 2.619 | 2.589 | x0.989 | level | 4 of 4 | - | - | x0.989 | x1.001 | x0.988 |
| blake3-servil-st / solo / OneMessage / 7935 B | 2.039 | 2.029 | x0.995 | level | 3 of 4 | - | - | x0.996 | x1.001 | x1.005 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 1.844 | 1.835 | x0.995 | level | 2 of 4 | - | - | x0.991 | x1.000 | x0.975 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 1.341 | 1.325 | x0.988 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.001 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 1.239 | 1.244 | x1.004 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.985 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 1.062 | 1.054 | x0.993 | level | 3 of 4 | - | - | x0.991 | x1.000 | x1.001 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.674 | 0.669 | x0.993 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.988 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.481 | 0.486 | x1.009 | level | 1 of 4 | - | - | x1.004 | x1.000 | x0.995 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.427 | 0.419 | x0.983 | level | 4 of 4 | - | - | x0.992 | x1.000 | x0.998 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.393 | 0.393 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.984 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.385 | 0.385 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.989 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.382 | 0.381 | x0.997 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.983 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.379 | 0.378 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.983 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.380 | 0.381 | x1.002 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.999 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.355 | 0.355 | x0.998 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.998 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.355 | 0.354 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.000 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.355 | 0.354 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.999 |
| blake3-servil-st / solo / ManyMessages / 1 | 1086.338 | 1028.244 | x0.947 | level | 3 of 4 | - | - | x0.963 | x0.951 | x0.979 |
| blake3-servil-st / solo / ManyMessages / 2 | 843.234 | 868.591 | x1.030 | level | 1 of 4 | - | - | x1.018 | x1.000 | x0.980 |
| blake3-servil-st / solo / ManyMessages / 3 | 678.652 | 690.545 | x1.018 | level | 2 of 4 | - | - | x1.009 | x1.000 | x0.980 |
| blake3-servil-st / solo / ManyMessages / 4 | 445.342 | 424.591 | x0.953 | level | 2 of 4 | - | - | x1.025 | x1.000 | x0.993 |
| blake3-servil-st / solo / ManyMessages / 6 | 348.725 | 353.730 | x1.014 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.942 |
| blake3-servil-st / solo / ManyMessages / 8 | 262.123 | 258.180 | x0.985 | level | 2 of 4 | - | - | x0.985 | x0.999 | x0.935 |
| blake3-servil-st / solo / ManyMessages / 12 | 213.884 | 205.817 | x0.962 | level | 3 of 4 | - | - | x0.976 | x1.000 | x0.924 |
| blake3-servil-st / solo / ManyMessages / 16 | 156.290 | 153.512 | x0.982 | level | 3 of 4 | - | - | x0.970 | x1.000 | x0.948 |
| blake3-servil-st / solo / ManyMessages / 24 | 138.677 | 139.317 | x1.005 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.959 |
| blake3-servil-st / solo / ManyMessages / 32 | 112.350 | 110.654 | x0.985 | level | 3 of 4 | - | - | x0.987 | x1.000 | x0.939 |
| blake3-servil-st / solo / ManyMessages / 48 | 99.947 | 98.441 | x0.985 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.946 |
| blake3-servil-st / solo / ManyMessages / 64 | 92.671 | 94.285 | x1.017 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.962 |
| blake3-servil-st / solo / ManyMessages / 128 | 83.995 | 84.213 | x1.003 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.974 |
| blake3-servil-st / solo / ManyMessages / 256 | 79.625 | 80.149 | x1.007 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.989 |
| blake3-servil-st / solo / ManyMessages / 512 | 77.755 | 78.113 | x1.005 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.976 |
| blake3-servil-st / solo / ManyMessages / 1024 | 66.226 | 66.504 | x1.004 | level | 2 of 4 | - | - | x1.005 | x1.000 | x0.994 |
| blake3-servil-st / solo / ManyMessages / 2048 | 42.252 | 42.633 | x1.009 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.004 |
| blake3-servil-st / solo / ManyMessages / 4096 | 30.943 | 31.174 | x1.007 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.994 |
| blake3-servil-st / solo / ManyMessages / 8192 | 27.283 | 27.446 | x1.006 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.999 |
| blake3-servil-st / solo / ManyMessages / 16384 | 25.238 | 25.355 | x1.005 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.053 |
| blake3-servil-st / solo / ManyMessages / 32768 | 24.844 | 24.804 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.020 |
| blake3-servil-st / solo / ManyMessages / 65536 | 24.641 | 24.678 | x1.002 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.016 |
| blake3-servil-st / solo / ManyMessages / 131072 | 24.822 | 24.821 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.984 |
| blake3-servil-st / solo / ManyMessages / 262144 | 25.450 | 25.421 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.985 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 8187.579 | 8251.624 | x1.008 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.010 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 4954.484 | 4236.348 | x0.855 | faster | 4 of 4 | - | - | x0.856 | x0.566 | x1.094 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 1974.453 | 1964.237 | x0.995 | level | 3 of 4 | - | - | x0.996 | x1.002 | x0.973 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 1618.416 | 1603.282 | x0.991 | level | 4 of 4 | - | - | x0.994 | x1.002 | x1.003 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 9.243 | 9.085 | x0.983 | level | 2 of 4 | - | - | x1.015 | x1.002 | x1.215 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 6.125 | 6.647 | x1.085 | level | 0 of 4 | - | - | x1.017 | x1.001 | - |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 4.606 | 5.016 | x1.089 | level | 1 of 4 | - | - | x1.017 | x1.001 | x0.618 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 4.137 | 4.245 | x1.026 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.889 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 3.642 | 3.776 | x1.037 | level | 2 of 4 | - | - | x1.008 | x1.000 | x0.780 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 7.977 | 7.631 | x0.957 | level | 2 of 4 | - | - | x1.008 | x0.998 | x1.299 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 6.700 | 6.496 | x0.970 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.028 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 6.794 | 6.499 | x0.956 | level | 3 of 4 | - | - | x0.990 | x1.002 | x1.090 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 4.685 | 4.560 | x0.973 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.723 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 3.836 | 3.948 | x1.029 | level | 1 of 4 | - | - | x1.000 | x1.001 | x0.738 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 3.442 | 3.393 | x0.986 | level | 3 of 4 | - | - | x1.005 | x1.001 | x2.542 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 3.693 | 3.646 | x0.987 | level | 1 of 4 | - | - | x1.003 | x1.001 | x2.478 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 2.559 | 2.449 | x0.957 | level | 3 of 4 | - | - | x0.999 | x1.001 | x2.375 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 2.386 | 2.401 | x1.006 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.595 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 1.570 | 1.573 | x1.002 | level | 3 of 4 | - | - | x1.002 | x1.000 | x0.970 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 1.330 | 1.315 | x0.989 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.641 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.831 | 0.841 | x1.012 | level | 2 of 4 | - | - | x1.015 | x1.000 | x2.412 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.669 | 0.664 | x0.993 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.695 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.487 | 0.485 | x0.995 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.649 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.369 | 0.369 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.031 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.360 | 0.358 | x0.994 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.962 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.352 | 0.350 | x0.996 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.971 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.344 | 0.344 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.011 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.341 | 0.341 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.059 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.339 | 0.339 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.998 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.346 | 0.346 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.996 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.351 | 0.351 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.995 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.354 | 0.353 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.000 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 653.396 | 633.760 | x0.970 | level | 3 of 4 | - | - | x0.976 | x0.951 | x0.757 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 808.083 | 787.383 | x0.974 | level | 3 of 4 | - | - | x1.008 | x1.000 | x0.317 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 797.334 | 783.926 | x0.983 | level | 2 of 4 | - | - | x1.006 | x1.001 | - |
| blake3-servil-st / solo / IdleManyMessages / 4 | 376.111 | 398.921 | x1.061 | level | 0 of 4 | - | - | x1.017 | x1.002 | x1.011 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 445.431 | 449.044 | x1.008 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.538 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 291.536 | 294.099 | x1.009 | level | 2 of 4 | - | - | x1.020 | x1.001 | x0.604 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 282.449 | 283.642 | x1.004 | level | 2 of 4 | - | - | x1.008 | x1.000 | x0.275 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 193.538 | 224.240 | x1.159 | level | 0 of 4 | - | - | x1.016 | x1.000 | x0.679 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 225.928 | 225.389 | x0.998 | level | 2 of 4 | - | - | x1.012 | x1.000 | x1.117 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 183.475 | 183.813 | x1.002 | level | 2 of 4 | - | - | x1.011 | x1.000 | x1.182 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 172.301 | 178.140 | x1.034 | level | 0 of 4 | - | - | x1.007 | x1.000 | x0.465 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 160.470 | 166.161 | x1.035 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.562 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 125.342 | 121.162 | x0.967 | level | 3 of 4 | - | - | x1.004 | x1.000 | x0.866 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 94.951 | 98.817 | x1.041 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.524 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 82.832 | 83.966 | x1.014 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.067 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 51.455 | 52.862 | x1.027 | level | 0 of 4 | - | - | x1.032 | x1.000 | x0.565 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 42.993 | 44.437 | x1.034 | level | 1 of 4 | - | - | x1.038 | x1.000 | x0.451 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 30.979 | 31.295 | x1.010 | level | 1 of 4 | - | - | x1.008 | x1.000 | x2.059 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 24.155 | 24.042 | x0.995 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.031 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 23.714 | 23.813 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.026 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 22.743 | 22.752 | x1.000 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.976 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 22.326 | 22.341 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.992 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 22.153 | 22.167 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 22.454 | 22.502 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 3.113 | 3.205 | x1.030 | level | 0 of 4 | - | - | x1.008 | x1.002 | x0.728 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 2.376 | 2.448 | x1.031 | level | 1 of 4 | - | - | x1.005 | x1.001 | x0.870 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.767 | 1.829 | x1.036 | level | 2 of 4 | - | - | x1.002 | x1.002 | x0.456 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.615 | 1.620 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.001 | x0.462 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.506 | 1.523 | x1.012 | level | 1 of 4 | - | - | x1.002 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 1.241 | 1.282 | x1.033 | level | 1 of 4 | - | - | x1.027 | x0.998 | x1.352 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.949 | 0.890 | x0.938 | level | 3 of 4 | - | - | x0.944 | x1.001 | x2.751 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.998 | 1.031 | x1.033 | level | 1 of 4 | - | - | x1.028 | x1.002 | x1.151 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.790 | 0.756 | x0.957 | level | 2 of 4 | - | - | x0.963 | x1.000 | x5.718 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.588 | 0.597 | x1.016 | level | 2 of 4 | - | - | x1.014 | x1.001 | x0.964 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.478 | 0.491 | x1.028 | level | 0 of 4 | - | - | x1.007 | x1.001 | x2.792 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.593 | 0.596 | x1.005 | level | 1 of 4 | - | - | x1.005 | x1.001 | x2.899 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.448 | 0.444 | x0.991 | level | 3 of 4 | - | - | x0.999 | x1.001 | x1.329 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.392 | 0.395 | x1.006 | level | 2 of 4 | - | - | x1.006 | x1.000 | x2.031 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.297 | 0.295 | x0.993 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.224 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.294 | 0.292 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.300 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.286 | 0.285 | x0.995 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.872 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.282 | 0.283 | x1.003 | level | 1 of 4 | - | - | x1.000 | x1.000 | x2.723 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.281 | 0.281 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.189 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.286 | 0.287 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.889 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.325 | 0.325 | x1.000 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.955 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.335 | 0.335 | x1.002 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.947 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.334 | 0.334 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.030 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.334 | 0.334 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.063 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.362 | 0.362 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.964 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.347 | 0.347 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.001 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.352 | 0.351 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.001 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.354 | 0.354 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.000 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 242.704 | 232.370 | x0.957 | level | 3 of 4 | - | - | x0.985 | x0.952 | x0.848 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 219.456 | 222.901 | x1.016 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.010 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 135.002 | 138.276 | x1.024 | level | 2 of 4 | - | - | x1.014 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 65.842 | 69.401 | x1.054 | level | 1 of 4 | - | - | x1.018 | x1.001 | x2.012 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 61.064 | 63.614 | x1.042 | level | 0 of 4 | - | - | x1.027 | x1.002 | x0.621 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 41.578 | 43.518 | x1.047 | level | 0 of 4 | - | - | x1.023 | x1.002 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 36.743 | 38.071 | x1.036 | level | 0 of 4 | - | - | x1.021 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 25.986 | 26.837 | x1.033 | level | 1 of 4 | - | - | x1.019 | x1.001 | x0.820 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 26.835 | 27.488 | x1.024 | level | 1 of 4 | - | - | x1.015 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 22.164 | 21.924 | x0.989 | level | 1 of 4 | - | - | x1.009 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 19.630 | 19.860 | x1.012 | level | 1 of 4 | - | - | x1.009 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 18.838 | 19.273 | x1.023 | level | 0 of 4 | - | - | x1.012 | x1.000 | x0.952 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 17.704 | 17.895 | x1.011 | level | 1 of 4 | - | - | x1.010 | x1.000 | x0.858 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 18.169 | 18.270 | x1.006 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.096 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 18.271 | 18.324 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.019 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 18.076 | 18.125 | x1.003 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.963 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 17.930 | 18.045 | x1.006 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.050 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 17.974 | 18.004 | x1.002 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.492 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 19.221 | 19.313 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.012 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 21.678 | 21.803 | x1.006 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.044 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 21.797 | 21.847 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.983 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 21.923 | 21.985 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x0.983 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 23.635 | 23.647 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.985 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 22.454 | 22.502 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.004 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 1.504 | 1.493 | x0.992 | level | 4 of 4 | x0.992 | - | x0.991 | x1.002 | - |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 1.439 | 1.446 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.001 | - |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 1.404 | 1.415 | x1.008 | level | 0 of 4 | x1.005 | - | x1.005 | x1.001 | x1.126 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 1.402 | 1.407 | x1.003 | level | 0 of 4 | x1.003 | - | x1.003 | x1.001 | x1.987 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 1.400 | 1.398 | x0.999 | level | 3 of 4 | x0.999 | - | x0.998 | x1.000 | x1.397 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.437 | 0.435 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x1.001 | - |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.271 | 0.271 | x1.001 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | - |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.281 | 0.281 | x0.998 | level | 4 of 4 | x0.998 | - | x0.998 | x1.000 | x0.987 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.299 | 0.299 | x0.998 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.414 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.298 | 0.299 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.321 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.304 | 0.304 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.548 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.305 | 0.304 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.643 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.319 | 0.320 | x1.001 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | x1.002 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 20.964 | 20.892 | x0.997 | level | 2 of 4 | x0.996 | - | x0.997 | x0.999 | x0.249 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 17.994 | 17.958 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | - |
| blake3-servil-st / solo / ContinuousBatches / 256 | 17.678 | 17.777 | x1.006 | level | 0 of 4 | x1.006 | - | x1.005 | x0.999 | x0.222 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 19.152 | 19.401 | x1.013 | level | 0 of 4 | x1.013 | - | x1.013 | x1.000 | - |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 19.285 | 19.331 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.949 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 22.406 | 22.548 | x1.006 | level | 1 of 4 | x1.006 | - | x1.006 | x1.000 | x1.467 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 22.992 | 23.084 | x1.004 | level | 0 of 4 | x1.004 | - | x1.004 | x1.000 | x0.380 |
| blake3-servil-st / solo / LentMessages / 64 B | 1.504 | 1.493 | x0.992 | level | 4 of 4 | x0.992 | - | x0.991 | x1.002 | - |
| blake3-servil-st / solo / LentMessages / 128 B | 1.439 | 1.446 | x1.005 | level | 0 of 4 | x1.005 | - | x1.005 | x1.001 | - |
| blake3-servil-st / solo / LentMessages / 256 B | 1.404 | 1.415 | x1.008 | level | 0 of 4 | x1.005 | - | x1.005 | x1.001 | x1.126 |
| blake3-servil-st / solo / LentMessages / 512 B | 1.402 | 1.407 | x1.003 | level | 0 of 4 | x1.003 | - | x1.003 | x1.001 | x1.987 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 1.400 | 1.398 | x0.999 | level | 3 of 4 | x0.999 | - | x0.998 | x1.000 | x1.397 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.437 | 0.435 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x1.001 | - |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.271 | 0.271 | x1.001 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | - |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.281 | 0.281 | x0.998 | level | 4 of 4 | x0.998 | - | x0.998 | x1.000 | x0.987 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.277 | 0.277 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.000 | x0.723 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.315 | 0.316 | x1.002 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x1.071 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.330 | 0.330 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.000 | x1.881 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.342 | 0.342 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.084 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.351 | 0.349 | x0.994 | level | 3 of 4 | x0.995 | - | x0.995 | x1.000 | x1.005 |
| blake3-servil-st / solo / Interleaved / 256 | 0.392 | 0.390 | x0.996 | level | 3 of 4 | x0.996 | - | x0.997 | x0.999 | x1.209 |
| blake3-servil-st / solo / Collection / git objects | 0.272 | 0.272 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x0.999 | x1.002 |
| blake3-servil-st / solo / Collection / Nix files | 0.262 | 0.263 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x0.999 | x0.945 |
| blake3-servil-st / solo / LentBatches / 16 | 20.964 | 20.892 | x0.997 | level | 2 of 4 | x0.996 | - | x0.997 | x0.999 | x0.249 |
| blake3-servil-st / solo / LentBatches / 64 | 17.994 | 17.958 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | - |
| blake3-servil-st / solo / LentBatches / 256 | 17.678 | 17.777 | x1.006 | level | 0 of 4 | x1.006 | - | x1.005 | x0.999 | x0.222 |
| blake3-servil-st / solo / LentBatches / 1024 | 19.152 | 19.401 | x1.013 | level | 0 of 4 | x1.013 | - | x1.013 | x1.000 | - |
| blake3-servil-st / solo / LentBatches / 4096 | 19.285 | 19.331 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.949 |
| blake3-servil-st / solo / LentBatches / 16384 | 22.406 | 22.548 | x1.006 | level | 1 of 4 | x1.006 | - | x1.006 | x1.000 | x1.467 |
| blake3-servil-st / solo / LentBatches / 65536 | 22.992 | 23.084 | x1.004 | level | 0 of 4 | x1.004 | - | x1.004 | x1.000 | x0.380 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.350 | 0.350 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.001 | x1.022 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.359 | 0.359 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.001 | x0.949 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.349 | 0.349 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.001 | x2.354 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.400 | 0.400 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.001 | x1.541 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.411 | 0.411 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.001 | x0.989 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.440 | 0.439 | x0.997 | level | 3 of 4 | x0.996 | - | x0.997 | x1.001 | x0.997 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.467 | 0.465 | x0.995 | level | 4 of 4 | x0.995 | - | x0.995 | x1.001 | x0.988 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 1.049 | 1.048 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.000 | x1.490 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 1.085 | 1.085 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.008 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 2.105 | 2.106 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.010 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.741 | 0.741 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x2.196 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.776 | 0.776 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.000 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.749 | 0.746 | x0.997 | level | 3 of 4 | - | - | x0.999 | x0.998 | x1.000 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.856 | 0.856 | x1.000 | level | 2 of 4 | - | - | x0.998 | x0.992 | x1.005 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.675 | 0.659 | x0.976 | level | 3 of 4 | - | - | x0.994 | x0.998 | x0.953 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.791 | 0.803 | x1.014 | level | 0 of 4 | - | - | x1.014 | x0.992 | x1.078 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.517 | 0.518 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.006 | x0.995 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.719 | 0.722 | x1.005 | level | 2 of 4 | - | - | x1.008 | x0.992 | x1.028 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.317 | 0.317 | x1.001 | level | 1 of 4 | x1.001 | - | x1.000 | x1.001 | x0.794 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.320 | 0.320 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.001 | x0.820 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 1 of 4 | x1.000 | - | x1.003 | x1.001 | x0.887 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 19.897 | 19.016 | x0.956 | level | 2 of 4 | - | - | x0.959 | x1.005 | x0.996 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 3.527 | 3.478 | x0.986 | level | 1 of 4 | - | - | x0.974 | x1.001 | x1.012 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 2.504 | 2.488 | x0.994 | level | 3 of 4 | - | - | x0.995 | x1.001 | x1.038 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.685 | 1.716 | x1.019 | level | 0 of 4 | x1.019 | - | x1.019 | x1.009 | x0.541 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 1.437 | 1.441 | x1.003 | level | 0 of 4 | x1.003 | - | x1.002 | x1.001 | x1.281 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.454 | 0.455 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.001 | x1.130 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 1.459 | 1.463 | x1.003 | level | 1 of 4 | x1.005 | - | x1.006 | x1.002 | x1.135 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.439 | 0.440 | x1.003 | level | 1 of 4 | x1.002 | - | x1.002 | x1.001 | x1.564 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.296 | 0.283 | x0.957 | level | 4 of 4 | x0.955 | - | x0.955 | x1.000 | x1.462 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 1.383 | 1.379 | x0.997 | level | 3 of 4 | x0.996 | - | x0.995 | x1.002 | x1.014 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.424 | 0.424 | x1.000 | level | 1 of 4 | x1.000 | - | x0.999 | x1.001 | x0.836 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.243 | 0.242 | x0.997 | level | 2 of 4 | x0.999 | - | x1.000 | x1.000 | x0.914 |
| blake3-servil-mt / solo / OneMessage / 64 B | 21.259 | 20.793 | x0.978 | level | 2 of 4 | - | - | x0.986 | x1.003 | x0.967 |
| blake3-servil-mt / solo / OneMessage / 128 B | 12.161 | 11.627 | x0.956 | level | 4 of 4 | - | - | x0.964 | x1.002 | x0.999 |
| blake3-servil-mt / solo / OneMessage / 256 B | 6.720 | 6.354 | x0.946 | level | 4 of 4 | - | - | x0.964 | x1.001 | x0.967 |
| blake3-servil-mt / solo / OneMessage / 512 B | 4.150 | 3.964 | x0.955 | level | 3 of 4 | - | - | x0.963 | x1.001 | x0.941 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 2.902 | 2.694 | x0.928 | level | 4 of 4 | - | - | x0.957 | x1.000 | x0.952 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 5.002 | 4.654 | x0.930 | level | 4 of 4 | - | - | x0.951 | x0.998 | x1.007 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 4.300 | 4.238 | x0.985 | level | 3 of 4 | - | - | x0.990 | x1.001 | x0.971 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 4.572 | 4.507 | x0.986 | level | 2 of 4 | - | - | x0.979 | x1.002 | x0.984 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 3.184 | 3.123 | x0.981 | level | 3 of 4 | - | - | x0.981 | x1.000 | x1.012 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 2.774 | 2.758 | x0.994 | level | 2 of 4 | - | - | x0.996 | x1.001 | x1.029 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 2.368 | 2.335 | x0.986 | level | 4 of 4 | - | - | x0.982 | x1.001 | x0.941 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 2.551 | 2.574 | x1.009 | level | 1 of 4 | - | - | x1.008 | x1.002 | x0.951 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 2.055 | 2.036 | x0.991 | level | 3 of 4 | - | - | x0.991 | x1.001 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 1.859 | 1.844 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.951 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 1.344 | 1.332 | x0.991 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.969 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 1.246 | 1.245 | x0.999 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.984 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 1.052 | 1.055 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.989 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.669 | 0.668 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.978 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.482 | 0.481 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.992 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.455 | 0.438 | x0.962 | level | 3 of 4 | - | - | x0.965 | x0.886 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.328 | 0.332 | x1.013 | level | 2 of 4 | - | - | x1.014 | x1.017 | x1.014 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.240 | 0.243 | x1.011 | level | 1 of 4 | - | - | x1.013 | x1.086 | x1.029 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.211 | 0.212 | x1.007 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.192 | 0.195 | x1.011 | level | 1 of 4 | - | - | x1.012 | x1.023 | x1.012 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.166 | 0.165 | x0.997 | level | 2 of 4 | - | - | x0.997 | x0.964 | x0.993 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.113 | 0.112 | x0.996 | level | 3 of 4 | - | - | x0.996 | x0.994 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.107 | 0.107 | x0.997 | level | 3 of 4 | - | - | x0.996 | x0.995 | x0.998 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.105 | 0.105 | x0.996 | level | 3 of 4 | - | - | x0.995 | x0.995 | x0.999 |
| blake3-servil-mt / solo / ManyMessages / 1 | 1207.454 | 1130.938 | x0.937 | level | 2 of 4 | - | - | x0.954 | x0.952 | x0.967 |
| blake3-servil-mt / solo / ManyMessages / 2 | 873.624 | 904.447 | x1.035 | level | 2 of 4 | - | - | x1.013 | x1.000 | x0.911 |
| blake3-servil-mt / solo / ManyMessages / 3 | 687.434 | 689.170 | x1.003 | level | 2 of 4 | - | - | x0.988 | x1.000 | x0.943 |
| blake3-servil-mt / solo / ManyMessages / 4 | 430.283 | 442.469 | x1.028 | level | 2 of 4 | - | - | x1.011 | x1.000 | x0.939 |
| blake3-servil-mt / solo / ManyMessages / 6 | 368.265 | 369.275 | x1.003 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.928 |
| blake3-servil-mt / solo / ManyMessages / 8 | 279.631 | 272.089 | x0.973 | level | 3 of 4 | - | - | x0.988 | x1.000 | x0.936 |
| blake3-servil-mt / solo / ManyMessages / 12 | 216.328 | 214.541 | x0.992 | level | 2 of 4 | - | - | x0.980 | x1.000 | x0.921 |
| blake3-servil-mt / solo / ManyMessages / 16 | 158.864 | 155.920 | x0.981 | level | 2 of 4 | - | - | x0.984 | x1.000 | x0.960 |
| blake3-servil-mt / solo / ManyMessages / 24 | 141.910 | 139.507 | x0.983 | level | 3 of 4 | - | - | x0.983 | x1.000 | x0.935 |
| blake3-servil-mt / solo / ManyMessages / 32 | 113.765 | 113.654 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.913 |
| blake3-servil-mt / solo / ManyMessages / 48 | 100.711 | 99.683 | x0.990 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.927 |
| blake3-servil-mt / solo / ManyMessages / 64 | 94.205 | 93.392 | x0.991 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.922 |
| blake3-servil-mt / solo / ManyMessages / 128 | 84.131 | 84.314 | x1.002 | level | 2 of 4 | - | - | x1.004 | x1.000 | x0.984 |
| blake3-servil-mt / solo / ManyMessages / 256 | 80.494 | 80.409 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.990 |
| blake3-servil-mt / solo / ManyMessages / 512 | 77.703 | 77.911 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.970 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 65.491 | 65.993 | x1.008 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.009 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 42.698 | 42.632 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.003 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 31.280 | 30.980 | x0.990 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.995 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 24.807 | 24.330 | x0.981 | level | 2 of 4 | - | - | x0.977 | x0.920 | x1.007 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 19.023 | 19.236 | x1.011 | level | 2 of 4 | - | - | x1.010 | x0.959 | x1.008 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 14.807 | 14.868 | x1.004 | level | 2 of 4 | - | - | x1.002 | x0.992 | x1.013 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 12.148 | 12.141 | x0.999 | level | 1 of 4 | - | - | x1.003 | x1.007 | x1.012 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 10.616 | 10.643 | x1.002 | level | 1 of 4 | - | - | x1.005 | x1.015 | x1.017 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 9.973 | 9.928 | x0.995 | level | 3 of 4 | - | - | x0.996 | x0.959 | x1.001 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 8218.247 | 8244.512 | x1.003 | level | 1 of 4 | - | - | x1.001 | x1.001 | x0.991 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 4935.378 | 4218.467 | x0.855 | level | 4 of 4 | - | - | x0.855 | x0.566 | x1.084 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 1984.678 | 1973.963 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.002 | x0.968 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 1393.617 | 1401.756 | x1.006 | level | 1 of 4 | - | - | x1.006 | x1.025 | x1.004 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 8.247 | 8.802 | x1.067 | level | 1 of 4 | - | - | x1.009 | x1.001 | x0.718 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 6.456 | 6.651 | x1.030 | level | 1 of 4 | - | - | x1.023 | x1.002 | x1.192 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 4.743 | 4.830 | x1.018 | level | 1 of 4 | - | - | x1.020 | x1.000 | x0.703 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 4.097 | 4.227 | x1.032 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.751 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 3.756 | 3.823 | x1.018 | level | 1 of 4 | - | - | x1.006 | x1.000 | - |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 7.550 | 8.084 | x1.071 | level | 1 of 4 | - | - | x1.043 | x0.998 | x2.177 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 6.519 | 6.644 | x1.019 | level | 2 of 4 | - | - | x0.999 | x1.001 | x0.701 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 6.798 | 6.632 | x0.976 | level | 2 of 4 | - | - | x1.002 | x1.001 | x2.727 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 4.712 | 4.412 | x0.936 | level | 4 of 4 | - | - | x1.001 | x1.000 | x1.152 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 3.890 | 3.906 | x1.004 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.979 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 3.444 | 3.487 | x1.012 | level | 1 of 4 | - | - | x1.002 | x1.001 | x1.737 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 3.589 | 3.624 | x1.010 | level | 2 of 4 | - | - | x0.987 | x1.001 | x3.348 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 2.500 | 2.538 | x1.016 | level | 1 of 4 | - | - | x1.001 | x1.001 | x1.747 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 2.356 | 2.403 | x1.020 | level | 0 of 4 | - | - | x1.002 | x1.000 | x2.743 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 1.555 | 1.551 | x0.997 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.321 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 1.346 | 1.322 | x0.982 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.955 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.831 | 0.840 | x1.011 | level | 2 of 4 | - | - | x1.018 | x1.000 | x0.974 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.667 | 0.667 | x1.000 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.556 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.483 | 0.487 | x1.009 | level | 2 of 4 | - | - | x1.010 | x1.000 | x1.172 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.253 | 0.261 | x1.030 | level | 1 of 4 | - | - | x1.028 | x0.958 | x0.976 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.219 | 0.220 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.010 | x0.995 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.170 | 0.171 | x1.004 | level | 2 of 4 | - | - | x1.003 | x1.026 | x0.914 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.155 | 0.157 | x1.008 | level | 1 of 4 | - | - | x1.006 | x0.969 | x1.040 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.148 | 0.149 | x1.005 | level | 2 of 4 | - | - | x1.004 | x0.924 | x1.148 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.132 | 0.131 | x0.992 | level | 4 of 4 | - | - | x0.992 | x0.951 | x0.990 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.110 | 0.110 | x0.996 | level | 2 of 4 | - | - | x0.996 | x0.999 | x0.998 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.104 | 0.104 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.001 | x0.959 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.104 | 0.104 | x0.997 | level | 3 of 4 | - | - | x0.996 | x0.997 | x0.999 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 693.231 | 654.586 | x0.944 | level | 3 of 4 | - | - | x0.980 | x0.952 | x0.785 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 778.492 | 783.697 | x1.007 | level | 2 of 4 | - | - | x1.014 | x0.999 | x0.724 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 786.396 | 812.833 | x1.034 | level | 1 of 4 | - | - | x1.010 | x1.000 | x0.539 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 384.623 | 415.495 | x1.080 | level | 0 of 4 | - | - | x1.026 | x1.002 | x0.868 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 432.409 | 453.972 | x1.050 | level | 0 of 4 | - | - | x1.025 | x1.000 | x1.315 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 295.857 | 306.644 | x1.036 | level | 0 of 4 | - | - | x1.027 | x1.000 | x0.579 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 289.164 | 293.988 | x1.017 | level | 1 of 4 | - | - | x1.014 | x1.000 | x1.214 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 197.360 | 204.808 | x1.038 | level | 1 of 4 | - | - | x1.012 | x1.000 | x0.275 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 219.116 | 219.695 | x1.003 | level | 2 of 4 | - | - | x1.013 | x1.000 | x1.319 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 179.684 | 185.265 | x1.031 | level | 0 of 4 | - | - | x1.012 | x1.000 | x1.470 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 169.475 | 175.629 | x1.036 | level | 0 of 4 | - | - | x1.007 | x1.000 | x0.505 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 160.759 | 165.793 | x1.031 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.730 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 122.662 | 122.664 | x1.000 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.363 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 99.262 | 94.305 | x0.950 | level | 3 of 4 | - | - | x1.006 | x1.000 | x0.901 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 83.084 | 82.370 | x0.991 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.022 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 52.140 | 55.348 | x1.062 | level | 0 of 4 | - | - | x1.032 | x1.000 | x0.769 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 42.391 | 41.887 | x0.988 | level | 2 of 4 | - | - | x0.987 | x1.000 | x0.756 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 31.351 | 31.245 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.719 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 13.318 | 13.515 | x1.015 | level | 1 of 4 | - | - | x1.005 | x0.988 | x1.102 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 11.678 | 11.707 | x1.002 | level | 2 of 4 | - | - | x1.015 | x1.004 | x1.034 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 10.535 | 10.655 | x1.011 | level | 2 of 4 | - | - | x1.017 | x1.071 | x1.021 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 9.497 | 9.374 | x0.987 | level | 3 of 4 | - | - | x0.989 | x0.916 | x1.018 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 8.544 | 8.521 | x0.997 | level | 3 of 4 | - | - | x0.997 | x0.965 | x1.030 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 7.931 | 7.922 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.998 | x0.981 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 3.221 | 3.291 | x1.022 | level | 0 of 4 | - | - | x1.007 | x1.002 | x1.118 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 2.359 | 2.411 | x1.022 | level | 0 of 4 | - | - | x1.008 | x1.002 | x1.143 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.799 | 1.806 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.002 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.640 | 1.678 | x1.023 | level | 0 of 4 | - | - | x1.003 | x1.001 | x0.698 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.509 | 1.522 | x1.009 | level | 2 of 4 | - | - | x0.999 | x1.000 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 1.262 | 1.319 | x1.046 | level | 1 of 4 | - | - | x1.037 | x0.998 | x1.964 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.894 | 0.916 | x1.025 | level | 1 of 4 | - | - | x1.019 | x1.001 | x2.670 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 1.033 | 1.007 | x0.975 | level | 3 of 4 | - | - | x0.978 | x1.002 | x0.987 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.827 | 0.782 | x0.945 | level | 3 of 4 | - | - | x0.949 | x1.000 | x1.859 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.590 | 0.607 | x1.029 | level | 1 of 4 | - | - | x1.017 | x1.001 | x0.905 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.483 | 0.481 | x0.997 | level | 2 of 4 | - | - | x0.998 | x1.001 | x3.452 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.600 | 0.596 | x0.994 | level | 1 of 4 | - | - | x1.001 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.448 | 0.447 | x0.999 | level | 3 of 4 | - | - | x0.997 | x1.001 | x1.162 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.394 | 0.396 | x1.005 | level | 1 of 4 | - | - | x1.005 | x1.000 | x0.885 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.296 | 0.296 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x2.223 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.294 | 0.295 | x1.003 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.815 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.286 | 0.285 | x1.000 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.121 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.282 | 0.282 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.984 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.280 | 0.281 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x2.172 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.139 | 0.140 | x1.006 | level | 2 of 4 | - | - | x1.008 | x0.989 | x1.127 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.154 | 0.152 | x0.990 | level | 3 of 4 | - | - | x0.990 | x0.945 | x1.211 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.134 | 0.134 | x1.003 | level | 3 of 4 | - | - | x1.002 | x0.997 | x0.992 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.122 | 0.122 | x1.000 | level | 1 of 4 | - | - | x1.002 | x1.005 | x1.064 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.119 | 0.119 | x1.002 | level | 1 of 4 | - | - | x1.002 | x0.975 | x1.236 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.132 | 0.132 | x0.998 | level | 3 of 4 | - | - | x0.999 | x0.996 | x1.005 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.109 | 0.109 | x0.997 | level | 2 of 4 | - | - | x0.997 | x0.999 | x1.013 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.107 | 0.106 | x0.995 | level | 3 of 4 | - | - | x0.996 | x0.997 | x1.000 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.104 | 0.104 | x0.996 | level | 3 of 4 | - | - | x0.997 | x0.997 | x0.999 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 243.619 | 235.024 | x0.965 | level | 3 of 4 | - | - | x0.987 | x0.953 | x1.085 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 216.566 | 220.519 | x1.018 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.009 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 135.079 | 138.117 | x1.022 | level | 2 of 4 | - | - | x1.007 | x1.001 | x0.993 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 67.756 | 71.460 | x1.055 | level | 1 of 4 | - | - | x1.023 | x1.001 | x0.541 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 60.082 | 63.321 | x1.054 | level | 0 of 4 | - | - | x1.027 | x1.002 | x1.382 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 43.455 | 43.822 | x1.008 | level | 1 of 4 | - | - | x1.022 | x1.002 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 37.328 | 38.392 | x1.029 | level | 1 of 4 | - | - | x1.022 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 26.226 | 27.509 | x1.049 | level | 0 of 4 | - | - | x1.022 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 26.903 | 27.483 | x1.022 | level | 1 of 4 | - | - | x1.015 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 21.797 | 22.409 | x1.028 | level | 0 of 4 | - | - | x1.012 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 19.719 | 20.119 | x1.020 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.710 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 18.900 | 19.344 | x1.024 | level | 0 of 4 | - | - | x1.010 | x1.000 | x1.000 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 17.762 | 17.921 | x1.009 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.103 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 18.440 | 18.274 | x0.991 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.168 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 18.346 | 18.334 | x0.999 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.822 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 18.233 | 18.096 | x0.993 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 18.013 | 18.067 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.057 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 17.936 | 18.019 | x1.005 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.393 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 11.219 | 10.999 | x0.980 | level | 3 of 4 | - | - | x0.980 | x0.917 | x1.119 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 9.546 | 9.586 | x1.004 | level | 2 of 4 | - | - | x1.006 | x0.944 | x1.003 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 8.457 | 8.456 | x1.000 | level | 2 of 4 | - | - | x0.999 | x0.942 | x0.998 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 8.032 | 8.066 | x1.004 | level | 3 of 4 | - | - | x1.002 | x0.988 | x1.020 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 8.555 | 8.526 | x0.997 | level | 3 of 4 | - | - | x0.998 | x0.979 | x1.008 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 7.950 | 7.958 | x1.001 | level | 2 of 4 | - | - | x1.001 | x0.993 | x1.010 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 1.120 | 1.080 | x0.964 | level | 3 of 4 | x0.944 | - | x0.964 | x0.960 | x1.074 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.547 | 0.533 | x0.974 | level | 3 of 4 | x0.938 | - | x0.974 | x0.961 | x0.906 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.298 | 0.292 | x0.979 | level | 2 of 4 | x0.956 | - | x0.977 | x0.962 | x1.345 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.198 | 0.197 | x0.993 | level | 3 of 4 | x0.937 | - | x0.993 | x0.966 | x1.109 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.150 | 0.150 | x1.005 | level | 2 of 4 | x0.894 | - | x1.005 | x0.968 | x2.138 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.101 | 0.0950 | x0.945 | level | 4 of 4 | x0.995 | - | x0.945 | x0.956 | x0.737 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0947 | 0.0929 | x0.981 | level | 3 of 4 | x1.003 | - | x0.981 | x0.960 | x0.874 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0759 | 0.0756 | x0.997 | level | 4 of 4 | x0.983 | - | x0.995 | x1.026 | x2.010 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0745 | 0.0744 | x0.998 | level | 2 of 4 | x1.002 | - | x0.997 | x1.017 | x1.128 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0870 | 0.0862 | x0.991 | level | 3 of 4 | x1.001 | - | x0.990 | x1.017 | x1.285 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0997 | 0.101 | x1.011 | level | 1 of 4 | x0.974 | - | x1.009 | x1.030 | x1.086 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0974 | 0.0983 | x1.009 | level | 2 of 4 | x0.989 | - | x1.007 | x1.020 | x0.650 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.109 | 0.109 | x0.997 | level | 1 of 4 | x0.993 | - | x0.997 | x1.021 | x0.996 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 14.990 | 14.454 | x0.964 | level | 4 of 4 | x1.006 | - | x0.964 | x0.968 | x1.100 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 9.270 | 9.178 | x0.990 | level | 3 of 4 | x1.002 | - | x0.989 | x0.970 | x1.013 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 7.423 | 7.377 | x0.994 | level | 3 of 4 | x1.001 | - | x0.994 | x0.954 | x1.100 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 6.844 | 6.888 | x1.006 | level | 0 of 4 | x1.006 | - | x1.007 | x1.061 | x0.694 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 7.081 | 7.003 | x0.989 | level | 4 of 4 | x1.038 | - | x0.989 | x0.995 | x2.205 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 9.203 | 9.133 | x0.992 | level | 2 of 4 | x0.994 | - | x0.993 | x0.855 | x0.643 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 9.010 | 8.987 | x0.998 | level | 2 of 4 | x0.988 | - | x0.997 | x0.927 | x1.037 |
| blake3-servil-mt / solo / LentMessages / 64 B | 1.513 | 1.536 | x1.015 | level | 2 of 4 | x1.015 | - | x1.015 | x1.002 | - |
| blake3-servil-mt / solo / LentMessages / 128 B | 1.447 | 1.447 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.001 | - |
| blake3-servil-mt / solo / LentMessages / 256 B | 1.412 | 1.413 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.001 | - |
| blake3-servil-mt / solo / LentMessages / 512 B | 1.410 | 1.417 | x1.005 | level | 1 of 4 | x1.002 | - | x1.002 | x1.001 | x0.735 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 1.401 | 1.399 | x0.998 | level | 4 of 4 | x0.998 | - | x0.998 | x1.000 | x0.649 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.440 | 0.436 | x0.990 | level | 4 of 4 | x0.991 | - | x0.992 | x1.001 | - |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.272 | 0.271 | x0.998 | level | 2 of 4 | x0.999 | - | x0.998 | x1.000 | x1.034 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.280 | 0.281 | x1.002 | level | 3 of 4 | x0.999 | - | x0.999 | x1.000 | x2.021 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.277 | 0.277 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.000 | x0.643 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.132 | 0.133 | x1.005 | level | 2 of 4 | x0.992 | - | x1.006 | x0.925 | x1.653 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.117 | 0.117 | x0.996 | level | 3 of 4 | x1.012 | - | x0.997 | x0.998 | x0.561 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.117 | 0.116 | x0.992 | level | 2 of 4 | x1.009 | - | x0.991 | x1.006 | x0.874 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.111 | 0.110 | x0.987 | level | 4 of 4 | x0.993 | - | x0.987 | x0.999 | x1.002 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.391 | 0.390 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x1.095 |
| blake3-servil-mt / solo / Collection / git objects | 0.0163 | 0.0162 | x0.996 | level | 3 of 4 | x0.999 | - | x0.995 | x0.986 | x0.984 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0242 | 0.0250 | x1.031 | level | 1 of 4 | x1.007 | - | x1.024 | x0.993 | x1.163 |
| blake3-servil-mt / solo / LentBatches / 16 | 21.155 | 20.930 | x0.989 | level | 3 of 4 | x0.990 | - | x0.990 | x0.999 | x0.466 |
| blake3-servil-mt / solo / LentBatches / 64 | 18.020 | 17.985 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | - |
| blake3-servil-mt / solo / LentBatches / 256 | 17.692 | 17.800 | x1.006 | level | 0 of 4 | x1.006 | - | x1.005 | x0.999 | - |
| blake3-servil-mt / solo / LentBatches / 1024 | 19.140 | 19.357 | x1.011 | level | 0 of 4 | x1.012 | - | x1.012 | x1.000 | - |
| blake3-servil-mt / solo / LentBatches / 4096 | 19.241 | 19.305 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | - |
| blake3-servil-mt / solo / LentBatches / 16384 | 11.170 | 11.234 | x1.006 | level | 2 of 4 | x1.019 | - | x1.006 | x0.942 | x2.629 |
| blake3-servil-mt / solo / LentBatches / 65536 | 10.012 | 10.117 | x1.011 | level | 2 of 4 | x1.013 | - | x1.011 | x1.002 | x0.648 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.111 | 0.109 | x0.984 | level | 3 of 4 | x0.976 | - | x0.984 | x0.976 | x0.997 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.109 | 0.108 | x0.988 | level | 4 of 4 | x0.993 | - | x0.989 | x0.979 | x0.992 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.350 | 0.349 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.001 | x3.290 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.229 | 0.229 | x1.001 | level | 2 of 4 | x0.999 | - | x1.001 | x0.999 | x1.046 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.192 | 0.190 | x0.993 | level | 2 of 4 | x0.977 | - | x0.994 | x0.981 | x1.254 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.166 | 0.165 | x0.996 | level | 2 of 4 | x1.007 | - | x0.996 | x1.006 | x0.935 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.146 | 0.145 | x0.994 | level | 3 of 4 | x1.001 | - | x0.994 | x0.999 | x1.014 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.259 | 0.255 | x0.984 | level | 4 of 4 | x0.976 | - | x0.985 | x1.006 | x0.734 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.150 | 0.149 | x0.997 | level | 3 of 4 | x0.998 | - | x0.997 | x0.999 | x1.002 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.273 | 0.272 | x0.996 | level | 3 of 4 | x1.001 | - | x0.997 | x0.997 | x0.996 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.210 | 0.207 | x0.988 | level | 4 of 4 | x0.985 | - | x0.988 | x0.981 | x0.910 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.139 | 0.139 | x0.999 | level | 2 of 4 | x1.000 | - | x0.999 | x0.998 | x1.002 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 1.008 | 1.008 | x1.001 | level | 3 of 4 | - | - | x0.995 | x0.986 | x1.002 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.694 | 0.689 | x0.993 | level | 3 of 4 | - | - | x0.993 | x0.982 | x0.994 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.667 | 0.659 | x0.989 | level | 2 of 4 | - | - | x0.994 | x0.992 | x1.004 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.650 | 0.651 | x1.001 | level | 1 of 4 | - | - | x1.003 | x0.985 | x0.997 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.669 | 0.668 | x1.000 | level | 3 of 4 | - | - | x1.002 | x0.959 | x1.006 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.608 | 0.615 | x1.011 | level | 1 of 4 | - | - | x1.011 | x0.983 | x0.998 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.104 | 0.103 | x0.999 | level | 2 of 4 | x0.993 | - | x0.999 | x1.000 | x0.701 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.105 | 0.105 | x0.998 | level | 2 of 4 | x0.995 | - | x0.998 | x1.000 | x0.721 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.918 | 0.918 | x1.000 | level | 2 of 4 | x0.996 | - | x0.998 | x1.007 | x0.772 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 21.343 | 20.050 | x0.939 | level | 3 of 4 | - | - | x0.964 | x1.002 | x1.031 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 3.508 | 3.402 | x0.970 | level | 2 of 4 | - | - | x0.972 | x1.001 | x1.030 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 2.496 | 2.479 | x0.993 | level | 2 of 4 | - | - | x0.998 | x1.001 | x1.042 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 1.862 | 1.866 | x1.002 | level | 2 of 4 | x1.002 | - | x1.003 | x1.003 | - |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 1.436 | 1.439 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.001 | x1.138 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.454 | 0.455 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.001 | x0.880 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 12.917 | 14.080 | x1.090 | level | 1 of 4 | x1.512 | - | x1.078 | x0.943 | x7.244 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.253 | 0.259 | x1.021 | level | 2 of 4 | x1.139 | - | x1.025 | x0.943 | x4.099 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0846 | 0.0850 | x1.005 | level | 2 of 4 | x0.961 | - | x1.005 | x1.007 | x1.063 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 1.007 | 0.989 | x0.982 | level | 3 of 4 | x1.451 | - | x0.982 | x0.953 | x1.220 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0506 | 0.0508 | x1.004 | level | 3 of 4 | x1.188 | - | x0.999 | x0.945 | x0.981 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00876 | 0.00877 | x1.001 | level | 2 of 4 | x1.000 | - | x1.002 | x1.001 | x1.110 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 1.157 | 1.074 | x0.928 | level | 4 of 4 | - | - | x0.928 | x0.960 | x0.975 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.565 | 0.546 | x0.966 | level | 4 of 4 | - | - | x0.966 | x0.961 | x1.215 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.333 | 0.324 | x0.974 | level | 1 of 4 | - | - | x0.975 | x0.962 | x0.968 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.239 | 0.238 | x0.998 | level | 2 of 4 | - | - | x0.998 | x0.966 | x0.918 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.176 | 0.169 | x0.958 | level | 3 of 4 | - | - | x0.959 | x0.968 | x1.153 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.109 | 0.106 | x0.972 | level | 2 of 4 | - | - | x0.974 | x0.956 | x0.837 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.102 | 0.108 | x1.052 | level | 1 of 4 | - | - | x1.054 | x0.962 | x0.823 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0810 | 0.0807 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.026 | x1.039 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0804 | 0.0803 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.016 | x1.007 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0920 | 0.0909 | x0.988 | level | 2 of 4 | - | - | x0.988 | x1.033 | x1.086 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.107 | 0.105 | x0.986 | level | 3 of 4 | - | - | x0.981 | x1.002 | x1.264 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.108 | 0.105 | x0.979 | level | 2 of 4 | - | - | x0.979 | x1.019 | x1.002 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.130 | 0.128 | x0.985 | level | 3 of 4 | - | - | x0.985 | x1.016 | x1.012 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 15.375 | 15.227 | x0.990 | level | 2 of 4 | - | - | x0.990 | x0.968 | x0.872 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 9.804 | 9.643 | x0.984 | level | 3 of 4 | - | - | x0.981 | x0.974 | x0.895 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 7.880 | 7.785 | x0.988 | level | 3 of 4 | - | - | x0.988 | x0.949 | x0.474 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 7.382 | 7.175 | x0.972 | level | 3 of 4 | - | - | x0.972 | x1.023 | x1.144 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 7.840 | 7.484 | x0.955 | level | 3 of 4 | - | - | x0.955 | x0.942 | x0.652 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 9.828 | 9.534 | x0.970 | level | 4 of 4 | - | - | x0.974 | x1.096 | x1.489 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 9.312 | 9.230 | x0.991 | level | 3 of 4 | - | - | x0.989 | x0.952 | x1.472 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 1.513 | 1.518 | x1.003 | level | 1 of 4 | - | - | x1.001 | x1.002 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 1.450 | 1.442 | x0.994 | level | 4 of 4 | - | - | x0.994 | x1.001 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 1.431 | 1.410 | x0.985 | level | 4 of 4 | - | - | x0.986 | x1.001 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 1.419 | 1.413 | x0.996 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.026 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 1.398 | 1.399 | x1.001 | level | 0 of 4 | - | - | x1.000 | x1.000 | x1.171 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.441 | 0.436 | x0.990 | level | 4 of 4 | - | - | x0.990 | x1.001 | x0.523 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.272 | 0.271 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.754 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.281 | 0.281 | x1.002 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.997 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.277 | 0.278 | x1.002 | level | 0 of 4 | - | - | x1.001 | x1.000 | x0.829 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.151 | 0.150 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.046 | x1.088 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.125 | 0.125 | x0.999 | level | 3 of 4 | - | - | x1.001 | x0.995 | x0.605 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.136 | 0.139 | x1.021 | level | 0 of 4 | - | - | x1.019 | x0.979 | x0.943 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.125 | 0.124 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.998 | x1.002 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.384 | 0.383 | x0.997 | level | 4 of 4 | - | - | x0.997 | x0.995 | x1.198 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0271 | 0.0268 | x0.991 | level | 2 of 4 | - | - | x1.096 | x1.086 | x1.106 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0334 | 0.0333 | x0.997 | level | 1 of 4 | - | - | x0.996 | x1.028 | x1.000 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 20.692 | 20.866 | x1.008 | level | 1 of 4 | - | - | x1.014 | x0.999 | x0.516 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 17.999 | 18.035 | x1.002 | level | 1 of 4 | - | - | x1.001 | x1.000 | - |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 17.740 | 17.665 | x0.996 | level | 4 of 4 | - | - | x0.995 | x1.000 | - |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 19.319 | 19.313 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.790 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 19.287 | 18.951 | x0.983 | level | 4 of 4 | - | - | x0.983 | x1.000 | - |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 12.749 | 12.656 | x0.993 | level | 3 of 4 | - | - | x0.993 | x1.016 | x0.576 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 10.627 | 10.443 | x0.983 | level | 4 of 4 | - | - | x0.982 | x0.930 | x0.773 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.129 | 0.126 | x0.979 | level | 3 of 4 | - | - | x0.981 | x0.975 | x1.023 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.127 | 0.124 | x0.975 | level | 3 of 4 | - | - | x0.977 | x0.978 | x0.989 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.350 | 0.349 | x0.996 | level | 4 of 4 | - | - | x0.997 | x1.001 | x2.368 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.250 | 0.253 | x1.011 | level | 1 of 4 | - | - | x1.011 | x0.994 | x1.011 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.203 | 0.203 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.993 | x0.793 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.192 | 0.191 | x0.997 | level | 2 of 4 | - | - | x0.998 | x0.997 | x0.990 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.175 | 0.174 | x0.994 | level | 3 of 4 | - | - | x0.994 | x0.994 | x0.997 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.286 | 0.284 | x0.995 | level | 4 of 4 | - | - | x0.993 | x0.978 | x0.932 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.231 | 0.231 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.020 | x0.983 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.420 | 0.420 | x0.999 | level | 3 of 4 | - | - | x1.005 | x1.003 | x1.000 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.230 | 0.229 | x0.996 | level | 2 of 4 | - | - | x0.992 | x0.990 | x1.097 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.195 | 0.195 | x0.999 | level | 1 of 4 | - | - | x1.003 | x0.986 | x1.000 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.111 | 0.109 | x0.981 | level | 3 of 4 | - | - | x0.981 | x1.021 | x0.991 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.112 | 0.109 | x0.974 | level | 3 of 4 | - | - | x0.975 | x1.015 | x0.969 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.918 | 0.918 | x1.000 | level | 3 of 4 | - | - | x0.993 | x1.003 | x1.009 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 1.856 | 1.852 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.003 | x1.095 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 1.437 | 1.439 | x1.001 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.842 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.454 | 0.455 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.001 | x0.794 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 17.524 | 17.313 | x0.988 | level | 3 of 4 | - | - | x0.961 | x0.947 | x19.386 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.285 | 0.303 | x1.061 | level | 0 of 4 | - | - | x1.048 | x0.943 | x14.758 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0906 | 0.0916 | x1.011 | level | 2 of 4 | - | - | x1.006 | x1.019 | x1.148 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 1.042 | 1.014 | x0.973 | level | 3 of 4 | - | - | x0.974 | x0.953 | x1.018 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0656 | 0.0676 | x1.030 | level | 1 of 4 | - | - | x0.983 | x0.948 | x1.093 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0171 | 0.0167 | x0.974 | level | 2 of 4 | - | - | x0.915 | x0.913 | x1.903 |
