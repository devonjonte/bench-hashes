# Nightly drift check: e1966b498bc7 -> 89c1f8ec2af5

- Host: fast-feedback-icelake-147
- Experiment: `bench=3f119a507807078649d8700112994fce24666868|base=e1966b498bc769db3d51451a4ddc8188a19ed593|target=89c1f8ec2af5fcd2ad09bb338f8e2138304643b8|cells=all|layouts=default`
- bench-hashes: `3f119a507807078649d8700112994fce24666868`
- BLAKE3-Servil base: `e1966b498bc769db3d51451a4ddc8188a19ed593`
- BLAKE3-Servil target: `89c1f8ec2af5fcd2ad09bb338f8e2138304643b8`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 2 (kept-drift/second)
- Verdict: **no regression** (exit `0`)

## Stage 2 (deciding, kept-drift/second)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.946 | 0.945 | x0.999 | level | 36 of 64 | - | - | x0.998 | x1.000 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 225.733 | 234.321 | x1.038 | level | 21 of 64 | - | - | x1.014 | x1.009 | - |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 1.512 | 1.520 | x1.006 | level | 13 of 64 | x1.007 | - | x1.007 | x1.012 | - |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 1.467 | 1.461 | x0.996 | level | 38 of 64 | x0.996 | - | x0.996 | x1.013 | x0.886 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 1.387 | 1.383 | x0.997 | level | 44 of 64 | x0.998 | - | x0.998 | x1.015 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 1.280 | 1.270 | x0.992 | level | 33 of 64 | - | - | x0.993 | x1.000 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.946 | 0.945 | x0.999 | level | 30 of 64 | - | - | x0.998 | x1.000 | - |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.249 | 0.243 | x0.977 | level | 61 of 64 | x0.970 | - | x0.978 | x0.943 | x3.228 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.266 | 0.266 | x1.000 | level | 33 of 64 | - | - | x1.000 | x0.943 | x11.389 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 19.563 | 18.381 | x0.940 | level | 4 of 4 | - | - | x0.977 | x1.005 | x1.036 |
| blake3-servil-st / solo / OneMessage / 128 B | 10.818 | 10.443 | x0.965 | level | 3 of 4 | - | - | x0.975 | x1.004 | x1.010 |
| blake3-servil-st / solo / OneMessage / 256 B | 5.904 | 5.784 | x0.980 | level | 3 of 4 | - | - | x0.990 | x1.003 | x1.006 |
| blake3-servil-st / solo / OneMessage / 512 B | 3.856 | 3.718 | x0.964 | level | 3 of 4 | - | - | x0.978 | x1.002 | x1.017 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 2.660 | 2.587 | x0.972 | level | 3 of 4 | - | - | x0.985 | x1.001 | x1.028 |
| blake3-servil-st / solo / OneMessage / 1536 B | 4.500 | 4.744 | x1.054 | level | 2 of 4 | - | - | x1.047 | x0.997 | x1.076 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 4.257 | 4.219 | x0.991 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.093 |
| blake3-servil-st / solo / OneMessage / 2304 B | 4.480 | 4.436 | x0.990 | level | 3 of 4 | - | - | x0.999 | x1.002 | x1.079 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 3.138 | 3.122 | x0.995 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.078 |
| blake3-servil-st / solo / OneMessage / 3839 B | 2.767 | 2.750 | x0.994 | level | 2 of 4 | - | - | x0.991 | x1.001 | x1.077 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 2.352 | 2.342 | x0.995 | level | 2 of 4 | - | - | x1.001 | x1.001 | x1.089 |
| blake3-servil-st / solo / OneMessage / 4470 B | 2.561 | 2.585 | x1.009 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.080 |
| blake3-servil-st / solo / OneMessage / 7935 B | 2.064 | 2.033 | x0.985 | level | 3 of 4 | - | - | x0.991 | x1.001 | x1.054 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 1.838 | 1.848 | x1.005 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.102 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 1.346 | 1.331 | x0.988 | level | 4 of 4 | - | - | x0.992 | x1.000 | x1.069 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 1.243 | 1.248 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.051 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 1.064 | 1.058 | x0.994 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.049 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.666 | 0.671 | x1.008 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.020 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.484 | 0.484 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.022 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.424 | 0.424 | x1.000 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.016 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.394 | 0.394 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.016 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.386 | 0.386 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.011 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.381 | 0.380 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.987 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.378 | 0.379 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.014 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.384 | 0.380 | x0.990 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.003 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.355 | 0.355 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.999 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.355 | 0.354 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.996 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.355 | 0.354 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / ManyMessages / 1 | 1149.550 | 1047.704 | x0.911 | level | 3 of 4 | - | - | x0.946 | x1.009 | x0.954 |
| blake3-servil-st / solo / ManyMessages / 2 | 846.744 | 910.828 | x1.076 | level | 1 of 4 | - | - | x1.052 | x0.998 | x1.033 |
| blake3-servil-st / solo / ManyMessages / 3 | 633.122 | 662.091 | x1.046 | level | 0 of 4 | - | - | x1.040 | x0.998 | x1.065 |
| blake3-servil-st / solo / ManyMessages / 4 | 409.907 | 408.656 | x0.997 | level | 2 of 4 | - | - | x1.028 | x0.998 | x1.082 |
| blake3-servil-st / solo / ManyMessages / 6 | 366.373 | 369.852 | x1.009 | level | 2 of 4 | - | - | x1.003 | x0.999 | x1.018 |
| blake3-servil-st / solo / ManyMessages / 8 | 260.642 | 262.212 | x1.006 | level | 1 of 4 | - | - | x1.015 | x0.998 | x1.028 |
| blake3-servil-st / solo / ManyMessages / 12 | 212.929 | 209.602 | x0.984 | level | 2 of 4 | - | - | x0.988 | x0.999 | x1.037 |
| blake3-servil-st / solo / ManyMessages / 16 | 156.122 | 154.532 | x0.990 | level | 1 of 4 | - | - | x1.005 | x0.998 | x1.042 |
| blake3-servil-st / solo / ManyMessages / 24 | 140.314 | 141.488 | x1.008 | level | 1 of 4 | - | - | x0.999 | x0.999 | x1.049 |
| blake3-servil-st / solo / ManyMessages / 32 | 112.555 | 112.414 | x0.999 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.055 |
| blake3-servil-st / solo / ManyMessages / 48 | 99.497 | 99.404 | x0.999 | level | 2 of 4 | - | - | x1.001 | x0.999 | x1.030 |
| blake3-servil-st / solo / ManyMessages / 64 | 92.312 | 93.374 | x1.012 | level | 1 of 4 | - | - | x1.012 | x1.000 | x1.005 |
| blake3-servil-st / solo / ManyMessages / 128 | 84.535 | 84.164 | x0.996 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.049 |
| blake3-servil-st / solo / ManyMessages / 256 | 79.672 | 80.126 | x1.006 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.000 |
| blake3-servil-st / solo / ManyMessages / 512 | 77.905 | 77.936 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.020 |
| blake3-servil-st / solo / ManyMessages / 1024 | 65.985 | 66.987 | x1.015 | level | 1 of 4 | - | - | x1.012 | x1.000 | x1.031 |
| blake3-servil-st / solo / ManyMessages / 2048 | 42.337 | 42.568 | x1.005 | level | 1 of 4 | - | - | x1.008 | x1.000 | x0.996 |
| blake3-servil-st / solo / ManyMessages / 4096 | 31.246 | 31.304 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.011 |
| blake3-servil-st / solo / ManyMessages / 8192 | 27.286 | 27.370 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.012 |
| blake3-servil-st / solo / ManyMessages / 16384 | 25.223 | 25.261 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.032 |
| blake3-servil-st / solo / ManyMessages / 32768 | 24.780 | 24.745 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.011 |
| blake3-servil-st / solo / ManyMessages / 65536 | 24.586 | 24.549 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.016 |
| blake3-servil-st / solo / ManyMessages / 131072 | 24.860 | 24.675 | x0.993 | level | 4 of 4 | - | - | x0.992 | x1.000 | x1.002 |
| blake3-servil-st / solo / ManyMessages / 262144 | 25.439 | 25.220 | x0.991 | level | 3 of 4 | - | - | x0.991 | x1.000 | x1.028 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 8190.305 | 8245.752 | x1.007 | level | 1 of 4 | - | - | x1.002 | x1.001 | x1.031 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 4936.693 | 4271.590 | x0.865 | faster | 4 of 4 | - | - | x0.866 | x0.566 | x1.146 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 1983.521 | 1964.917 | x0.991 | level | 3 of 4 | - | - | x0.992 | x1.002 | x1.001 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 1613.300 | 1607.896 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.002 | x1.018 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 9.208 | 8.767 | x0.952 | level | 3 of 4 | - | - | x0.991 | x1.006 | x1.195 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 6.474 | 6.095 | x0.941 | level | 4 of 4 | - | - | x0.981 | x1.004 | - |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 4.691 | 4.568 | x0.974 | level | 4 of 4 | - | - | x0.988 | x1.002 | x1.438 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 4.262 | 4.020 | x0.943 | level | 4 of 4 | - | - | x0.987 | x1.001 | x0.900 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 3.832 | 3.622 | x0.945 | level | 4 of 4 | - | - | x0.991 | x1.001 | x0.953 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 7.962 | 7.679 | x0.964 | level | 3 of 4 | - | - | x0.985 | x0.998 | x0.969 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 6.394 | 6.485 | x1.014 | level | 2 of 4 | - | - | x1.004 | x1.000 | x0.744 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 6.574 | 6.740 | x1.025 | level | 2 of 4 | - | - | x0.986 | x1.001 | x0.631 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 4.783 | 4.421 | x0.924 | level | 3 of 4 | - | - | x0.986 | x1.000 | x1.192 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 3.828 | 3.923 | x1.025 | level | 1 of 4 | - | - | x0.996 | x1.001 | x1.082 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 3.476 | 3.359 | x0.966 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.009 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 3.659 | 3.757 | x1.027 | level | 2 of 4 | - | - | x1.002 | x1.001 | x0.990 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 2.476 | 2.458 | x0.993 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.964 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 2.416 | 2.344 | x0.970 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.523 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 1.592 | 1.565 | x0.983 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.721 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 1.346 | 1.306 | x0.970 | level | 3 of 4 | - | - | x1.004 | x1.000 | x0.780 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.870 | 0.858 | x0.986 | level | 2 of 4 | - | - | x1.009 | x1.000 | x0.783 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.690 | 0.672 | x0.973 | level | 4 of 4 | - | - | x0.981 | x1.000 | x1.077 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.485 | 0.487 | x1.004 | level | 1 of 4 | - | - | x0.994 | x1.000 | x2.643 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.366 | 0.370 | x1.011 | level | 2 of 4 | - | - | x1.011 | x1.000 | x0.994 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.358 | 0.360 | x1.006 | level | 0 of 4 | - | - | x1.004 | x1.000 | x0.982 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.350 | 0.350 | x1.001 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.972 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.344 | 0.344 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.046 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.341 | 0.341 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.017 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.339 | 0.339 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.004 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.346 | 0.346 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.999 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.351 | 0.351 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.354 | 0.354 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 671.604 | 672.734 | x1.002 | level | 2 of 4 | - | - | x1.006 | x1.008 | x0.756 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 747.624 | 729.883 | x0.976 | level | 3 of 4 | - | - | x0.994 | x0.998 | x0.827 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 775.767 | 771.817 | x0.995 | level | 2 of 4 | - | - | x0.996 | x0.997 | x1.167 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 372.815 | 368.804 | x0.989 | level | 2 of 4 | - | - | x0.994 | x0.997 | x0.656 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 441.056 | 430.649 | x0.976 | level | 3 of 4 | - | - | x0.998 | x0.998 | x0.603 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 301.705 | 292.877 | x0.971 | level | 2 of 4 | - | - | x0.997 | x0.998 | x0.757 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 295.353 | 274.038 | x0.928 | level | 4 of 4 | - | - | x0.995 | x0.998 | x1.124 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 198.538 | 205.722 | x1.036 | level | 1 of 4 | - | - | x0.997 | x0.998 | x1.542 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 229.184 | 218.006 | x0.951 | level | 3 of 4 | - | - | x0.987 | x0.999 | x1.236 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 180.607 | 184.020 | x1.019 | level | 1 of 4 | - | - | x0.991 | x0.999 | x0.455 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 178.428 | 171.595 | x0.962 | level | 4 of 4 | - | - | x0.995 | x0.999 | x1.371 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 163.185 | 164.105 | x1.006 | level | 2 of 4 | - | - | x0.997 | x0.999 | x1.086 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 123.509 | 118.374 | x0.958 | level | 2 of 4 | - | - | x0.996 | x0.999 | x0.907 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 96.042 | 96.512 | x1.005 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.140 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 82.249 | 84.654 | x1.029 | level | 1 of 4 | - | - | x0.995 | x1.000 | x0.533 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 53.086 | 52.696 | x0.993 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.184 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 43.220 | 42.463 | x0.982 | level | 2 of 4 | - | - | x0.984 | x1.000 | x0.477 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 31.239 | 30.671 | x0.982 | level | 4 of 4 | - | - | x0.987 | x1.000 | x0.757 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 23.981 | 24.187 | x1.009 | level | 0 of 4 | - | - | x0.997 | x1.000 | x0.991 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 23.698 | 23.667 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 22.746 | 22.699 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.936 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 22.288 | 22.290 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.044 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 22.133 | 22.136 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.014 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 22.578 | 22.478 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.962 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 3.217 | 3.087 | x0.960 | level | 4 of 4 | - | - | x0.987 | x1.005 | x0.690 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 2.419 | 2.344 | x0.969 | level | 3 of 4 | - | - | x0.989 | x1.004 | x0.413 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.804 | 1.764 | x0.978 | level | 2 of 4 | - | - | x0.994 | x1.003 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.626 | 1.632 | x1.003 | level | 2 of 4 | - | - | x0.998 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.520 | 1.522 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.001 | - |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 1.271 | 1.252 | x0.985 | level | 2 of 4 | - | - | x0.993 | x0.997 | x1.416 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.876 | 0.883 | x1.008 | level | 2 of 4 | - | - | x1.007 | x1.000 | x0.899 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 1.025 | 1.018 | x0.993 | level | 2 of 4 | - | - | x0.994 | x1.001 | x3.102 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.690 | 0.783 | x1.135 | level | 0 of 4 | - | - | x1.112 | x1.000 | x0.871 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.591 | 0.590 | x0.997 | level | 2 of 4 | - | - | x0.998 | x1.001 | x0.923 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.482 | 0.479 | x0.992 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.392 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.602 | 0.592 | x0.984 | level | 4 of 4 | - | - | x0.993 | x1.001 | x1.041 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.442 | 0.445 | x1.007 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.434 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.400 | 0.392 | x0.981 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.057 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.296 | 0.294 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.000 | x0.473 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.294 | 0.293 | x0.996 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.601 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.287 | 0.286 | x0.996 | level | 4 of 4 | - | - | x1.000 | x1.000 | x2.187 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.282 | 0.282 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.766 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.282 | 0.281 | x0.996 | level | 4 of 4 | - | - | x1.000 | x1.000 | x1.651 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.286 | 0.287 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.036 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.326 | 0.325 | x0.997 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.920 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.335 | 0.335 | x1.002 | level | 1 of 4 | - | - | x1.000 | x1.000 | x0.972 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.334 | 0.334 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.046 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.334 | 0.334 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.996 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.361 | 0.363 | x1.003 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.015 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.347 | 0.347 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.002 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.351 | 0.351 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.354 | 0.354 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.997 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 239.518 | 239.712 | x1.001 | level | 1 of 4 | - | - | x0.996 | x1.009 | x0.750 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 222.685 | 208.062 | x0.934 | level | 3 of 4 | - | - | x0.962 | x0.998 | x0.957 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 135.529 | 137.388 | x1.014 | level | 2 of 4 | - | - | x1.009 | x0.997 | x2.091 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 67.703 | 65.670 | x0.970 | level | 2 of 4 | - | - | x0.992 | x0.996 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 60.179 | 59.631 | x0.991 | level | 3 of 4 | - | - | x0.994 | x0.998 | x0.863 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 42.794 | 41.683 | x0.974 | level | 4 of 4 | - | - | x0.995 | x0.998 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 37.272 | 37.202 | x0.998 | level | 2 of 4 | - | - | x0.997 | x0.998 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 26.416 | 26.085 | x0.987 | level | 3 of 4 | - | - | x0.993 | x0.998 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 26.961 | 26.622 | x0.987 | level | 2 of 4 | - | - | x0.991 | x0.999 | - |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 22.385 | 21.686 | x0.969 | level | 4 of 4 | - | - | x0.986 | x0.999 | x0.432 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 19.957 | 19.698 | x0.987 | level | 2 of 4 | - | - | x0.996 | x0.999 | x3.783 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 19.391 | 18.908 | x0.975 | level | 4 of 4 | - | - | x0.989 | x0.999 | x0.766 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 17.974 | 17.925 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.970 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 18.225 | 18.375 | x1.008 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.976 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 18.368 | 18.457 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.046 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 18.098 | 18.107 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.078 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 17.995 | 18.043 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 18.028 | 17.987 | x0.998 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.781 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 19.303 | 19.353 | x1.003 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.058 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 21.731 | 21.704 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.004 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 21.828 | 21.786 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.954 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 21.954 | 21.928 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.024 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 23.624 | 23.630 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.009 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 22.725 | 22.476 | x0.989 | level | 4 of 4 | - | - | x0.995 | x1.000 | x0.963 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 1.500 | 1.502 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.012 | - |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 1.438 | 1.439 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.007 | x1.420 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 1.407 | 1.407 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.004 | - |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 1.399 | 1.405 | x1.004 | level | 0 of 4 | x1.004 | - | x1.004 | x1.003 | x1.649 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 1.399 | 1.397 | x0.998 | level | 4 of 4 | x0.999 | - | x1.000 | x1.001 | x1.312 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.435 | 0.435 | x1.000 | level | 2 of 4 | x0.999 | - | x0.999 | x1.001 | x0.518 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.271 | 0.271 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.599 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.281 | 0.281 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.668 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.299 | 0.299 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x1.918 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.299 | 0.298 | x0.997 | level | 3 of 4 | x0.996 | - | x0.997 | x1.000 | x1.891 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.304 | 0.304 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.000 | x0.345 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.304 | 0.304 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.822 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.320 | 0.320 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.996 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 20.839 | 21.057 | x1.010 | level | 2 of 4 | x1.011 | - | x1.010 | x0.998 | x1.001 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 17.964 | 17.929 | x0.998 | level | 2 of 4 | x0.997 | - | x0.997 | x0.999 | - |
| blake3-servil-st / solo / ContinuousBatches / 256 | 17.723 | 17.839 | x1.007 | level | 1 of 4 | x1.007 | - | x1.007 | x0.999 | - |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 19.303 | 19.498 | x1.010 | level | 0 of 4 | x1.008 | - | x1.007 | x1.000 | x1.784 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 19.258 | 19.360 | x1.005 | level | 1 of 4 | x1.006 | - | x1.006 | x1.000 | - |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 22.374 | 22.700 | x1.015 | level | 0 of 4 | x1.015 | - | x1.016 | x1.000 | x0.197 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 22.869 | 23.115 | x1.011 | level | 0 of 4 | x1.011 | - | x1.011 | x1.000 | x0.194 |
| blake3-servil-st / solo / LentMessages / 64 B | 1.500 | 1.502 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.012 | - |
| blake3-servil-st / solo / LentMessages / 128 B | 1.438 | 1.439 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.007 | x1.420 |
| blake3-servil-st / solo / LentMessages / 256 B | 1.407 | 1.407 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.004 | - |
| blake3-servil-st / solo / LentMessages / 512 B | 1.399 | 1.405 | x1.004 | level | 0 of 4 | x1.004 | - | x1.004 | x1.003 | x1.649 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 1.399 | 1.397 | x0.998 | level | 4 of 4 | x0.999 | - | x1.000 | x1.001 | x1.312 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.435 | 0.435 | x1.000 | level | 2 of 4 | x0.999 | - | x0.999 | x1.001 | x0.518 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.271 | 0.271 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.599 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.281 | 0.281 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x1.668 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.277 | 0.277 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.505 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.316 | 0.316 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.511 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.330 | 0.330 | x1.001 | level | 3 of 4 | x1.001 | - | x1.001 | x1.000 | x1.138 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.343 | 0.343 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.983 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.349 | 0.350 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x0.997 |
| blake3-servil-st / solo / Interleaved / 256 | 0.392 | 0.390 | x0.996 | level | 3 of 4 | x0.998 | - | x0.998 | x0.993 | x0.926 |
| blake3-servil-st / solo / Collection / git objects | 0.272 | 0.272 | x0.999 | level | 2 of 4 | x0.999 | - | x0.998 | x0.999 | x0.986 |
| blake3-servil-st / solo / Collection / Nix files | 0.263 | 0.263 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x0.999 | x0.946 |
| blake3-servil-st / solo / LentBatches / 16 | 20.839 | 21.057 | x1.010 | level | 2 of 4 | x1.011 | - | x1.010 | x0.998 | x1.001 |
| blake3-servil-st / solo / LentBatches / 64 | 17.964 | 17.929 | x0.998 | level | 2 of 4 | x0.997 | - | x0.997 | x0.999 | - |
| blake3-servil-st / solo / LentBatches / 256 | 17.723 | 17.839 | x1.007 | level | 1 of 4 | x1.007 | - | x1.007 | x0.999 | - |
| blake3-servil-st / solo / LentBatches / 1024 | 19.303 | 19.498 | x1.010 | level | 0 of 4 | x1.008 | - | x1.007 | x1.000 | x1.784 |
| blake3-servil-st / solo / LentBatches / 4096 | 19.258 | 19.360 | x1.005 | level | 1 of 4 | x1.006 | - | x1.006 | x1.000 | - |
| blake3-servil-st / solo / LentBatches / 16384 | 22.374 | 22.700 | x1.015 | level | 0 of 4 | x1.015 | - | x1.016 | x1.000 | x0.197 |
| blake3-servil-st / solo / LentBatches / 65536 | 22.869 | 23.115 | x1.011 | level | 0 of 4 | x1.011 | - | x1.011 | x1.000 | x0.194 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.350 | 0.351 | x1.002 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.973 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.359 | 0.359 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x0.936 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.350 | 0.349 | x0.997 | level | 3 of 4 | x0.997 | - | x0.998 | x1.001 | x1.988 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.402 | 0.400 | x0.996 | level | 3 of 4 | x0.997 | - | x0.997 | x1.001 | x0.199 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.412 | 0.412 | x1.001 | level | 2 of 4 | x1.000 | - | x1.000 | x1.001 | x1.100 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.441 | 0.440 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.001 | x0.993 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.468 | 0.467 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.001 | x1.010 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 1.052 | 1.051 | x0.999 | level | 3 of 4 | x1.000 | - | x1.000 | x1.000 | x1.768 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 1.088 | 1.090 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.005 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 2.115 | 2.118 | x1.001 | level | 2 of 4 | x1.002 | - | x1.002 | x1.000 | x1.007 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.743 | 0.742 | x0.998 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.945 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.776 | 0.779 | x1.003 | level | 2 of 4 | x1.003 | - | x1.003 | x1.000 | x0.993 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.755 | 0.749 | x0.993 | level | 3 of 4 | - | - | x0.994 | x0.989 | x1.009 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.847 | 0.852 | x1.006 | level | 1 of 4 | - | - | x1.006 | x0.992 | x1.007 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.666 | 0.657 | x0.987 | level | 4 of 4 | - | - | x0.990 | x0.984 | x0.995 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.793 | 0.802 | x1.012 | level | 0 of 4 | - | - | x1.012 | x0.992 | x1.049 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.520 | 0.514 | x0.987 | level | 3 of 4 | - | - | x0.990 | x0.986 | x0.998 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.720 | 0.726 | x1.009 | level | 0 of 4 | - | - | x1.009 | x0.992 | x1.018 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.317 | 0.317 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.001 | x0.699 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.320 | 0.320 | x1.000 | level | 1 of 4 | x1.000 | - | x0.999 | x1.001 | x0.892 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 1 of 4 | x1.002 | - | x1.001 | x1.001 | x0.858 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 17.641 | 18.623 | x1.056 | level | 2 of 4 | - | - | x1.051 | x1.004 | x1.126 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 3.300 | 3.327 | x1.008 | level | 2 of 4 | - | - | x1.011 | x1.001 | x1.113 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 2.528 | 2.497 | x0.988 | level | 3 of 4 | - | - | x0.995 | x1.001 | x1.090 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.684 | 1.684 | x1.000 | level | 3 of 4 | x1.001 | - | x1.001 | x1.009 | x0.577 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 1.437 | 1.439 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x1.392 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.455 | 0.455 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.001 | x0.959 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 1.457 | 1.455 | x0.999 | level | 1 of 4 | x0.999 | - | x0.998 | x1.013 | x0.602 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.438 | 0.440 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.001 | x1.214 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.297 | 0.282 | x0.948 | faster | 4 of 4 | x0.949 | - | x0.949 | x1.000 | x1.228 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 1.382 | 1.383 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.015 | x1.711 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.425 | 0.425 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.001 | x0.754 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.244 | 0.242 | x0.992 | level | 3 of 4 | x0.995 | - | x0.996 | x1.000 | x3.890 |
| blake3-servil-mt / solo / OneMessage / 64 B | 21.178 | 20.275 | x0.957 | level | 3 of 4 | - | - | x0.981 | x1.006 | x1.114 |
| blake3-servil-mt / solo / OneMessage / 128 B | 11.203 | 11.252 | x1.004 | level | 1 of 4 | - | - | x1.012 | x1.005 | x1.061 |
| blake3-servil-mt / solo / OneMessage / 256 B | 6.427 | 6.242 | x0.971 | level | 3 of 4 | - | - | x1.003 | x1.003 | x1.050 |
| blake3-servil-mt / solo / OneMessage / 512 B | 3.922 | 3.873 | x0.987 | level | 2 of 4 | - | - | x1.000 | x1.002 | x1.052 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 2.733 | 2.763 | x1.011 | level | 2 of 4 | - | - | x1.004 | x1.001 | x1.061 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 4.764 | 4.735 | x0.994 | level | 2 of 4 | - | - | x1.011 | x0.997 | x1.081 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 4.266 | 4.262 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.083 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 4.528 | 4.455 | x0.984 | level | 3 of 4 | - | - | x0.992 | x1.001 | x1.044 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 3.109 | 3.172 | x1.020 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.110 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 2.916 | 2.756 | x0.945 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.088 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 2.355 | 2.344 | x0.995 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.074 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 2.582 | 2.587 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.098 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 2.054 | 2.064 | x1.005 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.066 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 1.836 | 1.847 | x1.006 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.100 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 1.349 | 1.338 | x0.992 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.074 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 1.244 | 1.253 | x1.007 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.072 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 1.049 | 1.048 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.035 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.669 | 0.673 | x1.007 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.017 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.484 | 0.486 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.028 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.453 | 0.435 | x0.959 | level | 3 of 4 | - | - | x0.995 | x1.046 | x1.025 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.340 | 0.335 | x0.985 | level | 3 of 4 | - | - | x0.984 | x1.078 | x1.012 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.244 | 0.249 | x1.018 | level | 1 of 4 | - | - | x1.019 | x1.097 | x1.010 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.214 | 0.214 | x1.000 | level | 3 of 4 | - | - | x0.997 | x1.019 | x1.000 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.196 | 0.197 | x1.005 | level | 3 of 4 | - | - | x1.005 | x1.063 | x1.017 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.166 | 0.166 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.032 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.113 | 0.112 | x0.997 | level | 3 of 4 | - | - | x1.001 | x1.002 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.107 | 0.108 | x1.001 | level | 3 of 4 | - | - | x1.001 | x1.001 | x1.003 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.105 | 0.105 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.002 | x1.001 |
| blake3-servil-mt / solo / ManyMessages / 1 | 1243.623 | 1103.298 | x0.887 | level | 4 of 4 | - | - | x0.929 | x1.010 | x0.947 |
| blake3-servil-mt / solo / ManyMessages / 2 | 870.551 | 838.789 | x0.964 | level | 3 of 4 | - | - | x0.993 | x0.998 | x0.989 |
| blake3-servil-mt / solo / ManyMessages / 3 | 644.746 | 670.809 | x1.040 | level | 2 of 4 | - | - | x1.032 | x0.998 | x1.035 |
| blake3-servil-mt / solo / ManyMessages / 4 | 403.307 | 418.750 | x1.038 | level | 2 of 4 | - | - | x1.044 | x0.997 | x1.080 |
| blake3-servil-mt / solo / ManyMessages / 6 | 361.399 | 366.121 | x1.013 | level | 2 of 4 | - | - | x1.020 | x0.999 | x1.003 |
| blake3-servil-mt / solo / ManyMessages / 8 | 249.456 | 265.992 | x1.066 | level | 0 of 4 | - | - | x1.045 | x0.999 | x1.040 |
| blake3-servil-mt / solo / ManyMessages / 12 | 212.215 | 212.038 | x0.999 | level | 2 of 4 | - | - | x1.005 | x0.999 | x1.055 |
| blake3-servil-mt / solo / ManyMessages / 16 | 153.934 | 155.018 | x1.007 | level | 2 of 4 | - | - | x1.010 | x0.999 | x1.050 |
| blake3-servil-mt / solo / ManyMessages / 24 | 140.286 | 138.276 | x0.986 | level | 3 of 4 | - | - | x0.997 | x0.999 | x1.039 |
| blake3-servil-mt / solo / ManyMessages / 32 | 111.934 | 111.400 | x0.995 | level | 2 of 4 | - | - | x1.001 | x0.999 | x1.015 |
| blake3-servil-mt / solo / ManyMessages / 48 | 98.201 | 98.847 | x1.007 | level | 2 of 4 | - | - | x1.011 | x0.999 | x1.046 |
| blake3-servil-mt / solo / ManyMessages / 64 | 93.723 | 92.525 | x0.987 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.031 |
| blake3-servil-mt / solo / ManyMessages / 128 | 84.983 | 84.059 | x0.989 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.054 |
| blake3-servil-mt / solo / ManyMessages / 256 | 80.364 | 79.942 | x0.995 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.010 |
| blake3-servil-mt / solo / ManyMessages / 512 | 77.776 | 78.181 | x1.005 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.040 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 65.501 | 65.963 | x1.007 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.037 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 42.586 | 42.255 | x0.992 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.006 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 31.162 | 31.194 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.015 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 25.362 | 25.522 | x1.006 | level | 1 of 4 | - | - | x1.005 | x1.120 | x1.027 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 19.273 | 19.293 | x1.001 | level | 2 of 4 | - | - | x0.999 | x1.107 | x1.011 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 15.267 | 15.106 | x0.989 | level | 3 of 4 | - | - | x0.990 | x1.034 | x1.010 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 12.222 | 12.215 | x0.999 | level | 3 of 4 | - | - | x1.003 | x1.045 | x1.004 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 10.671 | 10.672 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.057 | x1.011 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 10.009 | 9.977 | x0.997 | level | 4 of 4 | - | - | x0.996 | x1.025 | x0.998 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 8221.961 | 8227.885 | x1.001 | level | 3 of 4 | - | - | x1.002 | x1.001 | x1.035 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 4981.062 | 4252.527 | x0.854 | faster | 4 of 4 | - | - | x0.856 | x0.566 | x1.143 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 1978.102 | 1973.361 | x0.998 | level | 2 of 4 | - | - | x0.995 | x1.002 | x1.006 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 1431.231 | 1428.829 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.047 | x1.005 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 8.793 | 8.414 | x0.957 | level | 3 of 4 | - | - | x0.974 | x1.005 | x0.534 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 7.121 | 6.421 | x0.902 | level | 4 of 4 | - | - | x0.972 | x1.004 | x0.610 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 4.985 | 4.714 | x0.946 | level | 4 of 4 | - | - | x0.972 | x1.003 | x0.370 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 4.318 | 4.228 | x0.979 | level | 3 of 4 | - | - | x0.981 | x1.002 | x1.398 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 3.851 | 3.712 | x0.964 | level | 4 of 4 | - | - | x0.985 | x1.001 | - |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 7.823 | 8.088 | x1.034 | level | 0 of 4 | - | - | x1.019 | x0.998 | x0.854 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 6.771 | 6.470 | x0.955 | level | 3 of 4 | - | - | x0.999 | x1.001 | x0.549 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 6.669 | 6.795 | x1.019 | level | 1 of 4 | - | - | x0.998 | x1.001 | x2.098 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 4.620 | 4.526 | x0.980 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.470 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 3.876 | 3.744 | x0.966 | level | 4 of 4 | - | - | x0.993 | x1.001 | x0.944 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 3.490 | 3.366 | x0.964 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.656 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 3.649 | 3.708 | x1.016 | level | 2 of 4 | - | - | x0.999 | x1.001 | x0.765 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 2.545 | 2.521 | x0.991 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.987 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 2.506 | 2.379 | x0.949 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.950 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 1.579 | 1.518 | x0.961 | level | 3 of 4 | - | - | x1.002 | x1.000 | x0.494 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 1.318 | 1.348 | x1.022 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.794 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.851 | 0.840 | x0.987 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.672 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.666 | 0.674 | x1.012 | level | 1 of 4 | - | - | x0.997 | x1.000 | x0.154 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.493 | 0.485 | x0.985 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.284 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.252 | 0.255 | x1.010 | level | 1 of 4 | - | - | x1.002 | x1.059 | x0.800 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.225 | 0.219 | x0.977 | level | 4 of 4 | - | - | x0.976 | x1.030 | x0.815 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.172 | 0.174 | x1.013 | level | 1 of 4 | - | - | x1.012 | x1.011 | x0.945 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.159 | 0.157 | x0.991 | level | 3 of 4 | - | - | x0.994 | x0.889 | x1.053 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.147 | 0.148 | x1.005 | level | 1 of 4 | - | - | x1.005 | x0.941 | x1.007 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.131 | 0.131 | x0.997 | level | 3 of 4 | - | - | x1.000 | x0.994 | x0.982 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.110 | 0.110 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.005 | x0.989 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.104 | 0.104 | x1.002 | level | 3 of 4 | - | - | x1.002 | x1.002 | x0.974 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.104 | 0.104 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.002 | x1.003 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 680.035 | 656.899 | x0.966 | level | 4 of 4 | - | - | x0.990 | x1.008 | x0.624 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 762.900 | 748.876 | x0.982 | level | 1 of 4 | - | - | x0.988 | x0.997 | x0.665 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 757.043 | 767.509 | x1.014 | level | 2 of 4 | - | - | x0.992 | x0.998 | x2.205 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 391.635 | 381.840 | x0.975 | level | 3 of 4 | - | - | x0.989 | x0.997 | x0.697 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 445.966 | 433.782 | x0.973 | level | 3 of 4 | - | - | x0.996 | x0.998 | x0.712 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 304.935 | 288.935 | x0.948 | level | 4 of 4 | - | - | x0.987 | x0.998 | x0.718 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 301.722 | 279.947 | x0.928 | level | 4 of 4 | - | - | x0.985 | x0.999 | x1.476 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 200.293 | 203.051 | x1.014 | level | 1 of 4 | - | - | x0.998 | x0.998 | x0.883 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 225.497 | 219.178 | x0.972 | level | 2 of 4 | - | - | x0.989 | x0.998 | x1.144 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 184.977 | 187.558 | x1.014 | level | 2 of 4 | - | - | x0.988 | x0.999 | x0.553 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 175.706 | 176.940 | x1.007 | level | 2 of 4 | - | - | x0.991 | x0.999 | x0.906 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 166.249 | 163.731 | x0.985 | level | 2 of 4 | - | - | x0.991 | x0.999 | x1.536 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 122.110 | 123.139 | x1.008 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.898 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 93.703 | 96.889 | x1.034 | level | 0 of 4 | - | - | x0.995 | x1.000 | x0.772 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 83.321 | 81.713 | x0.981 | level | 2 of 4 | - | - | x1.006 | x1.000 | x0.723 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 53.336 | 52.833 | x0.991 | level | 2 of 4 | - | - | x0.987 | x1.000 | x2.067 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 42.154 | 43.213 | x1.025 | level | 1 of 4 | - | - | x1.020 | x1.000 | x1.137 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 30.768 | 31.157 | x1.013 | level | 2 of 4 | - | - | x1.010 | x1.000 | x0.361 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 13.383 | 13.256 | x0.991 | level | 2 of 4 | - | - | x0.981 | x0.993 | x1.013 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 11.776 | 11.868 | x1.008 | level | 2 of 4 | - | - | x1.010 | x0.931 | x0.979 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 10.879 | 10.714 | x0.985 | level | 3 of 4 | - | - | x0.986 | x0.791 | x0.967 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 9.447 | 9.352 | x0.990 | level | 4 of 4 | - | - | x0.991 | x0.870 | x0.997 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 8.490 | 8.480 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.012 | x1.008 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 7.975 | 7.939 | x0.996 | level | 4 of 4 | - | - | x0.995 | x0.998 | x0.951 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 3.363 | 3.215 | x0.956 | level | 3 of 4 | - | - | x0.987 | x1.005 | x0.799 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 2.413 | 2.333 | x0.967 | level | 3 of 4 | - | - | x0.988 | x1.003 | x0.624 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.839 | 1.797 | x0.977 | level | 3 of 4 | - | - | x0.992 | x1.003 | x0.830 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.655 | 1.646 | x0.994 | level | 3 of 4 | - | - | x0.997 | x1.002 | x2.138 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.514 | 1.525 | x1.007 | level | 2 of 4 | - | - | x0.999 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 1.249 | 1.260 | x1.009 | level | 1 of 4 | - | - | x1.012 | x0.997 | x1.323 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.883 | 0.954 | x1.080 | level | 1 of 4 | - | - | x1.065 | x1.000 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 1.003 | 1.012 | x1.009 | level | 3 of 4 | - | - | x1.000 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.763 | 0.838 | x1.098 | level | 0 of 4 | - | - | x1.083 | x1.000 | x2.651 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.586 | 0.584 | x0.998 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.800 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.483 | 0.483 | x1.000 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.387 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.598 | 0.593 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.001 | - |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.444 | 0.443 | x0.997 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.336 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.395 | 0.394 | x0.997 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.317 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.300 | 0.295 | x0.982 | level | 4 of 4 | - | - | x0.992 | x1.000 | x1.163 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.294 | 0.293 | x0.996 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.527 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.286 | 0.286 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x2.484 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.282 | 0.282 | x1.002 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.850 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.281 | 0.280 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.000 | x2.203 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.142 | 0.135 | x0.947 | level | 3 of 4 | - | - | x0.943 | x0.982 | x0.866 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.153 | 0.152 | x0.998 | level | 2 of 4 | - | - | x1.001 | x1.053 | x0.729 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.134 | 0.134 | x1.001 | level | 2 of 4 | - | - | x0.999 | x1.024 | x0.838 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.121 | 0.122 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.022 | x0.995 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.119 | 0.119 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.020 | x0.879 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.132 | 0.132 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.013 | x0.904 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.109 | 0.109 | x0.997 | level | 3 of 4 | - | - | x0.997 | x0.998 | x0.967 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.107 | 0.107 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.001 | x0.996 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.104 | 0.104 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.002 | x1.003 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 234.593 | 242.589 | x1.034 | level | 0 of 4 | - | - | x1.009 | x1.009 | x0.820 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 213.061 | 215.197 | x1.010 | level | 2 of 4 | - | - | x1.008 | x0.998 | x0.791 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 129.912 | 145.663 | x1.121 | level | 0 of 4 | - | - | x1.056 | x0.997 | x1.830 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 65.652 | 67.137 | x1.023 | level | 1 of 4 | - | - | x1.011 | x0.996 | x0.432 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 58.919 | 59.462 | x1.009 | level | 2 of 4 | - | - | x1.002 | x0.998 | x1.470 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 41.903 | 42.370 | x1.011 | level | 1 of 4 | - | - | x1.008 | x0.998 | x1.079 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 36.933 | 37.447 | x1.014 | level | 2 of 4 | - | - | x1.006 | x0.998 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 26.364 | 26.216 | x0.994 | level | 2 of 4 | - | - | x0.995 | x0.998 | x0.363 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 26.879 | 26.747 | x0.995 | level | 3 of 4 | - | - | x0.996 | x0.999 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 21.605 | 21.743 | x1.006 | level | 2 of 4 | - | - | x0.997 | x0.999 | - |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 19.966 | 19.689 | x0.986 | level | 4 of 4 | - | - | x0.995 | x0.999 | x1.286 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 19.074 | 18.837 | x0.988 | level | 4 of 4 | - | - | x0.991 | x0.999 | x0.417 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 18.229 | 18.393 | x1.009 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.360 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 18.210 | 18.255 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.961 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 18.307 | 18.363 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.969 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 18.138 | 18.184 | x1.003 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.153 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 18.046 | 18.019 | x0.999 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.115 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 17.976 | 18.093 | x1.007 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.689 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 10.766 | 10.676 | x0.992 | level | 3 of 4 | - | - | x0.997 | x1.030 | x0.979 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 9.502 | 9.588 | x1.009 | level | 0 of 4 | - | - | x1.012 | x1.026 | x0.928 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 8.449 | 8.480 | x1.004 | level | 1 of 4 | - | - | x1.002 | x0.985 | x0.974 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 8.046 | 8.037 | x0.999 | level | 4 of 4 | - | - | x0.999 | x0.993 | x0.996 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 8.528 | 8.521 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.992 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 8.059 | 8.000 | x0.993 | level | 4 of 4 | - | - | x0.993 | x1.034 | x0.950 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 1.152 | 1.090 | x0.946 | level | 4 of 4 | x0.989 | - | x0.946 | x0.960 | x0.977 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.566 | 0.534 | x0.945 | level | 4 of 4 | x0.932 | - | x0.944 | x0.961 | x1.299 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.324 | 0.288 | x0.889 | level | 4 of 4 | x0.958 | - | x0.889 | x0.962 | x0.689 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.203 | 0.197 | x0.972 | level | 4 of 4 | x0.946 | - | x0.970 | x0.966 | x1.475 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.144 | 0.145 | x1.001 | level | 2 of 4 | x0.950 | - | x1.000 | x0.968 | x1.744 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.100 | 0.0976 | x0.973 | level | 3 of 4 | x1.064 | - | x0.972 | x0.957 | x1.014 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0912 | 0.0934 | x1.023 | level | 2 of 4 | x1.066 | - | x1.024 | x0.960 | x0.830 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0762 | 0.0757 | x0.992 | level | 3 of 4 | x0.973 | - | x0.993 | x1.029 | x1.058 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0753 | 0.0747 | x0.993 | level | 3 of 4 | x0.987 | - | x0.992 | x1.017 | x1.043 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0862 | 0.0846 | x0.982 | level | 4 of 4 | x0.998 | - | x0.982 | x1.010 | x0.840 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.101 | 0.100 | x0.989 | level | 3 of 4 | x1.018 | - | x0.987 | x0.984 | x1.070 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0982 | 0.0980 | x0.997 | level | 2 of 4 | x1.009 | - | x0.998 | x1.009 | x0.808 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.109 | 0.110 | x1.007 | level | 2 of 4 | x1.010 | - | x1.006 | x1.017 | x1.003 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 15.163 | 15.008 | x0.990 | level | 4 of 4 | x0.978 | - | x0.990 | x0.969 | x1.088 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 9.257 | 9.342 | x1.009 | level | 1 of 4 | x0.998 | - | x1.009 | x0.969 | x1.016 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 7.352 | 7.248 | x0.986 | level | 4 of 4 | x0.984 | - | x0.986 | x0.939 | x1.939 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 6.912 | 6.983 | x1.010 | level | 1 of 4 | x1.008 | - | x1.010 | x1.014 | x2.154 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 7.088 | 7.019 | x0.990 | level | 3 of 4 | x1.005 | - | x0.990 | x0.829 | x0.729 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 9.196 | 9.173 | x0.997 | level | 2 of 4 | x1.003 | - | x0.998 | x1.005 | x1.719 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 9.036 | 9.048 | x1.001 | level | 3 of 4 | x1.020 | - | x1.002 | x0.924 | x0.623 |
| blake3-servil-mt / solo / LentMessages / 64 B | 1.517 | 1.515 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.012 | - |
| blake3-servil-mt / solo / LentMessages / 128 B | 1.442 | 1.448 | x1.004 | level | 2 of 4 | x1.004 | - | x1.004 | x1.007 | - |
| blake3-servil-mt / solo / LentMessages / 256 B | 1.421 | 1.409 | x0.991 | level | 3 of 4 | x0.991 | - | x0.991 | x1.004 | - |
| blake3-servil-mt / solo / LentMessages / 512 B | 1.405 | 1.409 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.003 | x0.636 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 1.401 | 1.398 | x0.998 | level | 3 of 4 | x0.999 | - | x1.000 | x1.001 | x0.990 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.437 | 0.436 | x0.999 | level | 2 of 4 | x0.998 | - | x0.998 | x1.001 | x0.584 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.271 | 0.271 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x0.408 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.281 | 0.280 | x0.998 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.917 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.277 | 0.277 | x1.000 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.375 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.131 | 0.133 | x1.016 | level | 1 of 4 | x1.025 | - | x1.016 | x0.972 | x2.793 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.117 | 0.117 | x1.005 | level | 3 of 4 | x1.011 | - | x1.004 | x0.992 | x1.200 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.117 | 0.117 | x1.002 | level | 3 of 4 | x1.008 | - | x1.003 | x1.019 | x0.828 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.110 | 0.110 | x1.001 | level | 3 of 4 | x0.999 | - | x1.002 | x1.000 | x1.001 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.391 | 0.390 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x0.992 | x0.763 |
| blake3-servil-mt / solo / Collection / git objects | 0.0163 | 0.0161 | x0.990 | level | 4 of 4 | x1.004 | - | x0.991 | x0.988 | x1.005 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0241 | 0.0246 | x1.020 | level | 2 of 4 | x1.008 | - | x1.020 | x1.012 | x0.929 |
| blake3-servil-mt / solo / LentBatches / 16 | 20.940 | 21.152 | x1.010 | level | 1 of 4 | x1.012 | - | x1.012 | x0.998 | x0.679 |
| blake3-servil-mt / solo / LentBatches / 64 | 17.971 | 17.947 | x0.999 | level | 2 of 4 | x0.998 | - | x0.998 | x0.999 | - |
| blake3-servil-mt / solo / LentBatches / 256 | 17.754 | 17.849 | x1.005 | level | 1 of 4 | x1.005 | - | x1.005 | x0.999 | - |
| blake3-servil-mt / solo / LentBatches / 1024 | 19.290 | 19.383 | x1.005 | level | 1 of 4 | x1.005 | - | x1.005 | x1.000 | - |
| blake3-servil-mt / solo / LentBatches / 4096 | 19.646 | 19.327 | x0.984 | level | 2 of 4 | x0.997 | - | x0.998 | x1.000 | - |
| blake3-servil-mt / solo / LentBatches / 16384 | 11.105 | 11.519 | x1.037 | level | 0 of 4 | x1.018 | - | x1.039 | x0.964 | x0.234 |
| blake3-servil-mt / solo / LentBatches / 65536 | 9.851 | 10.112 | x1.027 | level | 0 of 4 | x1.024 | - | x1.027 | x1.009 | x1.167 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.110 | 0.110 | x0.996 | level | 3 of 4 | x0.982 | - | x0.995 | x0.976 | x0.987 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.109 | 0.108 | x0.994 | level | 3 of 4 | x0.998 | - | x0.994 | x0.979 | x0.947 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.350 | 0.349 | x0.997 | level | 4 of 4 | x0.998 | - | x0.998 | x1.001 | x0.739 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.230 | 0.229 | x0.997 | level | 3 of 4 | x0.992 | - | x0.998 | x1.001 | x0.664 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.195 | 0.194 | x0.995 | level | 2 of 4 | x0.981 | - | x0.994 | x0.997 | x0.925 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.166 | 0.166 | x1.001 | level | 2 of 4 | x1.000 | - | x1.002 | x1.017 | x0.935 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.146 | 0.146 | x0.996 | level | 2 of 4 | x1.003 | - | x0.996 | x1.002 | x1.007 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.259 | 0.256 | x0.991 | level | 3 of 4 | x0.992 | - | x0.992 | x1.005 | x0.710 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.151 | 0.150 | x0.995 | level | 2 of 4 | x1.001 | - | x0.996 | x1.002 | x1.006 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.276 | 0.276 | x1.001 | level | 2 of 4 | x1.002 | - | x1.001 | x1.001 | x0.995 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.210 | 0.209 | x0.996 | level | 3 of 4 | x0.997 | - | x0.996 | x0.991 | x0.893 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.139 | 0.139 | x0.999 | level | 3 of 4 | x1.000 | - | x0.998 | x0.992 | x0.995 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 1.008 | 1.011 | x1.003 | level | 2 of 4 | - | - | x1.008 | x1.014 | x1.014 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.694 | 0.689 | x0.993 | level | 3 of 4 | - | - | x0.985 | x0.986 | x1.002 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.678 | 0.661 | x0.975 | level | 3 of 4 | - | - | x0.982 | x1.014 | x0.972 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.663 | 0.652 | x0.983 | level | 2 of 4 | - | - | x0.980 | x0.987 | x0.990 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.677 | 0.662 | x0.979 | level | 4 of 4 | - | - | x0.986 | x1.029 | x0.999 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.626 | 0.608 | x0.972 | level | 3 of 4 | - | - | x0.972 | x0.984 | x0.989 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.103 | 0.104 | x1.004 | level | 1 of 4 | x0.999 | - | x1.004 | x1.004 | x0.855 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.105 | 0.104 | x0.994 | level | 2 of 4 | x0.986 | - | x0.995 | x1.006 | x0.772 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.918 | 0.918 | x1.000 | level | 3 of 4 | x0.998 | - | x1.003 | x1.007 | x0.851 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 20.741 | 21.149 | x1.020 | level | 2 of 4 | - | - | x1.029 | x1.001 | x1.115 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 3.671 | 3.267 | x0.890 | level | 3 of 4 | - | - | x0.908 | x1.001 | x1.120 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 2.465 | 2.485 | x1.008 | level | 1 of 4 | - | - | x1.009 | x1.001 | x1.089 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 1.854 | 1.847 | x0.996 | level | 3 of 4 | x0.996 | - | x0.996 | x1.003 | - |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 1.436 | 1.439 | x1.002 | level | 0 of 4 | x1.002 | - | x1.001 | x1.001 | x0.619 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.455 | 0.456 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.001 | x0.599 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 12.662 | 13.801 | x1.090 | level | 1 of 4 | x1.518 | - | x1.080 | x0.943 | x16.715 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.244 | 0.263 | x1.078 | level | 0 of 4 | x1.212 | - | x1.084 | x0.943 | x4.416 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0859 | 0.0834 | x0.970 | level | 4 of 4 | x0.997 | - | x0.971 | x1.035 | x1.021 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 1.033 | 1.000 | x0.968 | level | 4 of 4 | x1.437 | - | x0.969 | x0.953 | x0.736 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0520 | 0.0521 | x1.002 | level | 2 of 4 | x1.178 | - | x1.000 | x0.945 | x1.347 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00879 | 0.00876 | x0.996 | level | 3 of 4 | x0.997 | - | x0.997 | x0.998 | x1.062 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 1.139 | 1.086 | x0.954 | level | 4 of 4 | - | - | x0.954 | x0.960 | x1.098 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.576 | 0.551 | x0.957 | level | 3 of 4 | - | - | x0.957 | x0.961 | x1.181 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.332 | 0.301 | x0.909 | level | 4 of 4 | - | - | x0.909 | x0.962 | x0.988 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.237 | 0.216 | x0.914 | level | 4 of 4 | - | - | x0.915 | x0.966 | x0.970 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.173 | 0.170 | x0.984 | level | 3 of 4 | - | - | x0.984 | x0.969 | x1.052 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.110 | 0.108 | x0.982 | level | 3 of 4 | - | - | x0.983 | x0.957 | x0.782 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.110 | 0.106 | x0.967 | level | 2 of 4 | - | - | x0.969 | x0.960 | x0.807 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0809 | 0.0812 | x1.004 | level | 2 of 4 | - | - | x0.999 | x1.024 | x0.918 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0802 | 0.0805 | x1.004 | level | 1 of 4 | - | - | x1.005 | x1.030 | x0.962 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0900 | 0.0883 | x0.982 | level | 3 of 4 | - | - | x0.982 | x1.017 | x0.917 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.104 | 0.103 | x0.993 | level | 2 of 4 | - | - | x0.993 | x1.051 | x1.056 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.105 | 0.103 | x0.981 | level | 3 of 4 | - | - | x0.981 | x1.020 | x1.000 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.129 | 0.126 | x0.982 | level | 4 of 4 | - | - | x0.982 | x1.015 | x1.030 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 15.670 | 15.471 | x0.987 | level | 4 of 4 | - | - | x0.988 | x0.969 | x0.878 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 9.824 | 9.579 | x0.975 | level | 4 of 4 | - | - | x0.976 | x0.970 | x0.905 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 7.734 | 7.525 | x0.973 | level | 4 of 4 | - | - | x0.973 | x0.978 | x0.549 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 7.370 | 7.002 | x0.950 | level | 4 of 4 | - | - | x0.951 | x1.000 | x0.884 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 7.613 | 7.394 | x0.971 | level | 3 of 4 | - | - | x0.972 | x0.917 | x0.898 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 9.691 | 9.500 | x0.980 | level | 4 of 4 | - | - | x0.981 | x1.122 | x1.012 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 9.278 | 9.208 | x0.992 | level | 4 of 4 | - | - | x0.993 | x0.948 | x1.070 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 1.518 | 1.526 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.012 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 1.448 | 1.438 | x0.994 | level | 4 of 4 | - | - | x0.994 | x1.007 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 1.433 | 1.412 | x0.986 | level | 4 of 4 | - | - | x0.986 | x1.004 | - |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 1.410 | 1.412 | x1.001 | level | 0 of 4 | - | - | x1.002 | x1.002 | x1.658 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 1.399 | 1.399 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.001 | x0.793 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.442 | 0.436 | x0.986 | level | 4 of 4 | - | - | x0.989 | x1.001 | x0.813 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.272 | 0.271 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.320 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.280 | 0.281 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.978 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.277 | 0.277 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x2.079 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.151 | 0.152 | x1.009 | level | 1 of 4 | - | - | x1.009 | x1.037 | x0.975 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.125 | 0.126 | x1.006 | level | 0 of 4 | - | - | x1.005 | x1.039 | x1.000 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.138 | 0.140 | x1.011 | level | 2 of 4 | - | - | x1.009 | x0.982 | x1.003 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.124 | 0.124 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.001 | x1.000 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.385 | 0.384 | x0.998 | level | 3 of 4 | - | - | x1.000 | x0.998 | x1.049 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0278 | 0.0273 | x0.983 | level | 3 of 4 | - | - | x1.036 | x1.021 | x1.076 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0331 | 0.0326 | x0.986 | level | 2 of 4 | - | - | x0.992 | x1.006 | x1.012 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 20.557 | 20.803 | x1.012 | level | 0 of 4 | - | - | x1.012 | x0.998 | x0.335 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 18.035 | 18.012 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.999 | - |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 17.758 | 17.591 | x0.991 | level | 4 of 4 | - | - | x0.991 | x0.999 | x0.662 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 19.330 | 19.302 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | - |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 19.290 | 18.945 | x0.982 | level | 4 of 4 | - | - | x0.982 | x1.000 | x0.245 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 12.736 | 12.719 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.076 | x1.003 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 10.577 | 10.459 | x0.989 | level | 4 of 4 | - | - | x0.988 | x0.997 | x1.125 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.127 | 0.124 | x0.979 | level | 4 of 4 | - | - | x0.981 | x0.975 | x1.016 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.124 | 0.121 | x0.977 | level | 4 of 4 | - | - | x0.978 | x0.978 | x0.989 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.350 | 0.349 | x0.998 | level | 4 of 4 | - | - | x0.998 | x1.001 | x0.352 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.252 | 0.252 | x1.000 | level | 2 of 4 | - | - | x1.007 | x1.000 | x0.800 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.203 | 0.203 | x0.999 | level | 1 of 4 | - | - | x0.999 | x0.993 | x1.486 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.192 | 0.192 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.992 | x0.995 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.176 | 0.174 | x0.990 | level | 3 of 4 | - | - | x0.990 | x1.008 | x0.997 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.289 | 0.286 | x0.989 | level | 2 of 4 | - | - | x0.994 | x0.994 | x1.073 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.231 | 0.233 | x1.006 | level | 1 of 4 | - | - | x0.997 | x1.021 | x0.983 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.420 | 0.424 | x1.009 | level | 2 of 4 | - | - | x1.004 | x1.040 | x0.984 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.230 | 0.229 | x0.994 | level | 3 of 4 | - | - | x0.998 | x0.979 | x0.847 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.196 | 0.196 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.011 | x0.992 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.110 | 0.108 | x0.985 | level | 3 of 4 | - | - | x0.985 | x1.019 | x0.975 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.111 | 0.109 | x0.985 | level | 4 of 4 | - | - | x0.983 | x1.020 | x0.974 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.918 | 0.918 | x1.000 | level | 3 of 4 | - | - | x1.015 | x1.016 | x0.989 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 1.860 | 1.849 | x0.994 | level | 4 of 4 | - | - | x0.996 | x1.003 | x0.497 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 1.437 | 1.439 | x1.001 | level | 0 of 4 | - | - | x1.002 | x1.001 | x1.048 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.454 | 0.456 | x1.004 | level | 0 of 4 | - | - | x1.004 | x1.001 | x1.078 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 17.834 | 17.263 | x0.968 | level | 3 of 4 | - | - | x0.983 | x0.947 | x18.031 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.293 | 0.305 | x1.043 | level | 0 of 4 | - | - | x1.039 | x0.943 | x14.451 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0897 | 0.0867 | x0.967 | level | 4 of 4 | - | - | x0.968 | x1.031 | x1.071 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 1.070 | 0.991 | x0.926 | level | 3 of 4 | - | - | x0.926 | x0.953 | x1.193 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0647 | 0.0664 | x1.026 | level | 1 of 4 | - | - | x1.008 | x0.945 | x1.149 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0167 | 0.0198 | x1.184 | level | 1 of 4 | - | - | x1.274 | x1.273 | x0.582 |
