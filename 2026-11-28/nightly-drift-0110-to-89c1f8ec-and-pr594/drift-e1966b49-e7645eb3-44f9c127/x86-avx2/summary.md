# Nightly drift check: e1966b498bc7 -> e7645eb3f985

- Host: bench-zen3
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
| blake3-servil-st / solo / ManyMessages / 1 | 424.936 | 394.850 | x0.929 | faster | 46 of 64 | - | - | x0.961 | x0.954 | x0.896 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 5.494 | 5.508 | x1.003 | level | 26 of 64 | - | - | x1.004 | x1.001 | x1.023 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 382.243 | 369.672 | x0.967 | level | 45 of 64 | - | - | x0.989 | x0.953 | x0.960 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 170.464 | 167.029 | x0.980 | level | 53 of 64 | - | - | x0.989 | x0.954 | x1.162 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.174 | 1.174 | x1.000 | level | 29 of 64 | x1.000 | - | x1.000 | x1.008 | x1.134 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 5.545 | 5.566 | x1.004 | level | 26 of 64 | - | - | x1.007 | x1.001 | x1.054 |
| blake3-servil-mt / solo / Collection / git objects | 0.0134 | 0.0133 | x0.985 | level | 44 of 64 | x0.990 | - | x0.994 | x0.996 | x1.007 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.114 | 0.123 | x1.075 | slower | 23 of 64 | x1.029 | - | x1.077 | x1.000 | x1.130 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0313 | 0.0317 | x1.012 | level | 28 of 64 | - | - | x0.997 | x0.991 | x0.998 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.215 | 0.219 | x1.017 | level | 28 of 64 | - | - | x1.038 | x0.992 | x1.040 |
| blake3-servil-mt / shared-two-caches / Collection / git objects | 0.0303 | 0.0303 | x1.001 | level | 28 of 64 | - | - | x1.001 | x0.993 | x0.995 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.223 | 0.221 | x0.989 | level | 38 of 64 | - | - | x0.993 | x0.999 | x0.994 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 523e5c96126c clean; servil e1966b498bc7 clean
compare: new side: bench 523e5c96126c clean; servil e7645eb3f985 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 8.062 | 7.253 | x0.900 | level | 4 of 4 | - | - | x0.935 | x1.000 | x0.992 |
| blake3-servil-st / solo / OneMessage / 128 B | 4.667 | 4.281 | x0.917 | level | 4 of 4 | - | - | x0.942 | x0.999 | x1.006 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.779 | 2.764 | x0.995 | level | 2 of 4 | - | - | x0.945 | x1.001 | x1.015 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.976 | 1.856 | x0.940 | level | 4 of 4 | - | - | x0.943 | x1.001 | x1.019 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.420 | 1.371 | x0.965 | level | 3 of 4 | - | - | x0.968 | x1.000 | x1.005 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.404 | 1.410 | x1.004 | level | 1 of 4 | - | - | x0.985 | x0.998 | x0.963 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 0.980 | 0.907 | x0.926 | level | 4 of 4 | - | - | x0.955 | x1.001 | x0.980 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.097 | 1.051 | x0.958 | level | 3 of 4 | - | - | x0.961 | x1.001 | x0.976 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.859 | 0.811 | x0.944 | level | 4 of 4 | - | - | x0.950 | x1.001 | x0.980 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.970 | 0.949 | x0.979 | level | 4 of 4 | - | - | x0.973 | x1.000 | x0.997 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.617 | 0.592 | x0.960 | level | 4 of 4 | - | - | x0.958 | x1.001 | x1.001 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.694 | 0.673 | x0.970 | level | 3 of 4 | - | - | x0.973 | x1.001 | x0.990 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.559 | 0.556 | x0.994 | level | 2 of 4 | - | - | x0.974 | x1.001 | x0.996 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.443 | 0.437 | x0.987 | level | 4 of 4 | - | - | x0.986 | x1.001 | x1.004 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.382 | 0.372 | x0.975 | level | 4 of 4 | - | - | x0.985 | x1.000 | x0.987 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.330 | 0.333 | x1.011 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.986 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.313 | 0.309 | x0.986 | level | 3 of 4 | - | - | x0.988 | x1.000 | x1.000 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.304 | 0.300 | x0.989 | level | 2 of 4 | - | - | x0.994 | x1.000 | x0.977 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.294 | 0.293 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.940 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.289 | 0.289 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.980 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.286 | 0.284 | x0.992 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.995 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.298 | 0.296 | x0.993 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.005 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.305 | 0.304 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.001 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.296 | 0.297 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.999 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.311 | 0.311 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.991 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.302 | 0.300 | x0.994 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.963 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.303 | 0.299 | x0.989 | level | 4 of 4 | - | - | x0.988 | x1.000 | x0.954 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.302 | 0.298 | x0.987 | level | 4 of 4 | - | - | x0.987 | x1.000 | x0.953 |
| blake3-servil-st / solo / ManyMessages / 1 | 491.841 | 421.343 | x0.857 | level | 4 of 4 | - | - | x0.880 | x0.952 | x0.913 |
| blake3-servil-st / solo / ManyMessages / 2 | 314.469 | 268.215 | x0.853 | level | 4 of 4 | - | - | x0.873 | x0.999 | x0.892 |
| blake3-servil-st / solo / ManyMessages / 3 | 217.417 | 189.249 | x0.870 | level | 4 of 4 | - | - | x0.881 | x0.999 | x0.918 |
| blake3-servil-st / solo / ManyMessages / 4 | 164.197 | 151.297 | x0.921 | level | 2 of 4 | - | - | x0.919 | x1.000 | x0.930 |
| blake3-servil-st / solo / ManyMessages / 6 | 137.101 | 124.201 | x0.906 | level | 4 of 4 | - | - | x0.906 | x1.001 | x0.954 |
| blake3-servil-st / solo / ManyMessages / 8 | 111.584 | 103.121 | x0.924 | level | 3 of 4 | - | - | x0.923 | x1.001 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 12 | 85.592 | 78.870 | x0.921 | level | 3 of 4 | - | - | x0.914 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 16 | 64.050 | 60.544 | x0.945 | level | 3 of 4 | - | - | x0.916 | x1.001 | x0.966 |
| blake3-servil-st / solo / ManyMessages / 24 | 49.404 | 44.044 | x0.891 | level | 4 of 4 | - | - | x0.897 | x1.000 | x0.968 |
| blake3-servil-st / solo / ManyMessages / 32 | 40.886 | 36.613 | x0.895 | level | 4 of 4 | - | - | x0.896 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 48 | 32.918 | 29.810 | x0.906 | level | 4 of 4 | - | - | x0.929 | x1.001 | x0.975 |
| blake3-servil-st / solo / ManyMessages / 64 | 29.120 | 26.920 | x0.924 | level | 3 of 4 | - | - | x0.924 | x1.000 | x1.001 |
| blake3-servil-st / solo / ManyMessages / 128 | 24.443 | 23.713 | x0.970 | level | 3 of 4 | - | - | x0.969 | x1.000 | x0.985 |
| blake3-servil-st / solo / ManyMessages / 256 | 21.495 | 20.891 | x0.972 | level | 3 of 4 | - | - | x0.972 | x1.000 | x0.974 |
| blake3-servil-st / solo / ManyMessages / 512 | 19.514 | 19.440 | x0.996 | level | 2 of 4 | - | - | x0.985 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 1024 | 18.937 | 18.444 | x0.974 | level | 4 of 4 | - | - | x0.982 | x1.000 | x1.001 |
| blake3-servil-st / solo / ManyMessages / 2048 | 18.431 | 18.292 | x0.992 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.014 |
| blake3-servil-st / solo / ManyMessages / 4096 | 17.970 | 17.960 | x0.999 | level | 2 of 4 | - | - | x0.990 | x1.000 | x0.972 |
| blake3-servil-st / solo / ManyMessages / 8192 | 17.337 | 17.229 | x0.994 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.008 |
| blake3-servil-st / solo / ManyMessages / 16384 | 17.159 | 17.118 | x0.998 | level | 1 of 4 | - | - | x0.998 | x1.000 | x1.005 |
| blake3-servil-st / solo / ManyMessages / 32768 | 17.391 | 17.481 | x1.005 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.012 |
| blake3-servil-st / solo / ManyMessages / 65536 | 17.442 | 17.491 | x1.003 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.002 |
| blake3-servil-st / solo / ManyMessages / 131072 | 17.929 | 18.030 | x1.006 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.013 |
| blake3-servil-st / solo / ManyMessages / 262144 | 18.427 | 18.442 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.015 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1830.583 | 1815.538 | x0.992 | level | 3 of 4 | - | - | x0.979 | x1.000 | x0.991 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 1224.572 | 1209.664 | x0.988 | level | 3 of 4 | - | - | x0.984 | x0.998 | x0.970 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 1178.636 | 1173.746 | x0.996 | level | 3 of 4 | - | - | x0.992 | x0.998 | x0.974 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 1143.694 | 1141.744 | x0.998 | level | 2 of 4 | - | - | x1.002 | x0.998 | x1.090 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 5.360 | 5.727 | x1.068 | level | 0 of 4 | - | - | x1.039 | x0.998 | x1.592 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 3.664 | 3.820 | x1.042 | level | 0 of 4 | - | - | x1.019 | x0.998 | x1.044 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 2.955 | 3.031 | x1.026 | level | 1 of 4 | - | - | x1.018 | x1.000 | x1.401 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 2.410 | 2.442 | x1.013 | level | 1 of 4 | - | - | x1.006 | x1.000 | x0.900 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 2.312 | 2.179 | x0.943 | level | 3 of 4 | - | - | x1.006 | x1.000 | x1.554 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.687 | 1.754 | x1.039 | level | 0 of 4 | - | - | x1.001 | x0.997 | x1.250 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 1.239 | 1.226 | x0.989 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.902 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 1.425 | 1.495 | x1.049 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.332 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 1.021 | 1.043 | x1.022 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.429 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 1.070 | 1.112 | x1.039 | level | 0 of 4 | - | - | x1.030 | x1.000 | x1.701 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.768 | 0.758 | x0.987 | level | 2 of 4 | - | - | x1.010 | x1.000 | x1.391 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.889 | 0.903 | x1.016 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.050 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.589 | 0.599 | x1.017 | level | 1 of 4 | - | - | x1.011 | x1.000 | x1.010 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.520 | 0.537 | x1.033 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.549 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.500 | 0.501 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.416 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.477 | 0.468 | x0.982 | level | 2 of 4 | - | - | x1.017 | x1.000 | x2.053 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.468 | 0.475 | x1.015 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.278 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.477 | 0.465 | x0.975 | level | 3 of 4 | - | - | x1.004 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.468 | 0.478 | x1.023 | level | 1 of 4 | - | - | x0.998 | x1.000 | x0.953 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.472 | 0.484 | x1.026 | level | 1 of 4 | - | - | x0.993 | x1.000 | x1.028 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.498 | 0.490 | x0.985 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.007 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.488 | 0.491 | x1.006 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.002 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.453 | 0.451 | x0.996 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.000 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.422 | 0.422 | x1.000 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.990 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.334 | 0.333 | x0.999 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.976 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.299 | 0.295 | x0.988 | level | 3 of 4 | - | - | x0.988 | x1.000 | x0.963 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.302 | 0.298 | x0.989 | level | 4 of 4 | - | - | x0.992 | x1.000 | x0.953 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.303 | 0.299 | x0.987 | level | 4 of 4 | - | - | x0.988 | x1.000 | x0.954 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 375.824 | 389.230 | x1.036 | level | 0 of 4 | - | - | x1.015 | x0.953 | x0.894 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 195.562 | 203.970 | x1.043 | level | 0 of 4 | - | - | x1.018 | x0.999 | x0.891 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 167.946 | 188.025 | x1.120 | level | 0 of 4 | - | - | x1.023 | x0.997 | x0.953 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 106.929 | 119.289 | x1.116 | level | 0 of 4 | - | - | x1.024 | x0.997 | x0.826 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 93.630 | 96.480 | x1.030 | level | 1 of 4 | - | - | x1.019 | x0.999 | x0.918 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 67.079 | 69.901 | x1.042 | level | 0 of 4 | - | - | x1.020 | x0.999 | x0.920 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 60.494 | 64.968 | x1.074 | level | 1 of 4 | - | - | x1.024 | x0.999 | x1.118 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 51.508 | 52.784 | x1.025 | level | 0 of 4 | - | - | x1.023 | x0.999 | x0.971 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 44.953 | 45.225 | x1.006 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.844 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 39.664 | 40.505 | x1.021 | level | 1 of 4 | - | - | x1.009 | x1.000 | x0.990 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 37.548 | 36.513 | x0.972 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.078 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 34.415 | 36.190 | x1.052 | level | 2 of 4 | - | - | x1.007 | x1.000 | x0.983 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 31.766 | 30.716 | x0.967 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.813 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 29.311 | 30.690 | x1.047 | level | 0 of 4 | - | - | x1.002 | x1.000 | x0.928 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 29.315 | 29.609 | x1.010 | level | 1 of 4 | - | - | x1.011 | x1.000 | x1.532 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 28.737 | 29.840 | x1.038 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.111 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 29.822 | 29.219 | x0.980 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.946 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 29.599 | 29.489 | x0.996 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.018 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 29.038 | 30.464 | x1.049 | level | 1 of 4 | - | - | x0.995 | x1.000 | x1.036 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 30.834 | 29.867 | x0.969 | level | 4 of 4 | - | - | x0.995 | x1.000 | x1.013 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 31.087 | 30.599 | x0.984 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.035 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 26.646 | 26.667 | x1.001 | level | 1 of 4 | - | - | x0.995 | x1.000 | x0.991 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 21.223 | 20.935 | x0.986 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.968 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 17.903 | 18.039 | x1.008 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.013 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 2.435 | 2.482 | x1.019 | level | 0 of 4 | - | - | x1.010 | x0.999 | x1.257 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 1.700 | 1.715 | x1.009 | level | 0 of 4 | - | - | x1.007 | x1.000 | x1.340 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.309 | 1.319 | x1.007 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.049 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.126 | 1.133 | x1.007 | level | 0 of 4 | - | - | x1.004 | x1.000 | x1.388 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.027 | 1.032 | x1.005 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.211 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 0.835 | 0.800 | x0.958 | level | 3 of 4 | - | - | x0.997 | x0.997 | x1.086 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.573 | 0.603 | x1.052 | level | 0 of 4 | - | - | x1.005 | x1.000 | x1.232 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.652 | 0.651 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.001 | x2.279 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.473 | 0.477 | x1.007 | level | 0 of 4 | - | - | x1.008 | x1.000 | x1.994 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.497 | 0.499 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.954 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.359 | 0.355 | x0.989 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.733 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.426 | 0.427 | x1.003 | level | 3 of 4 | - | - | x1.001 | x1.001 | x1.467 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.268 | 0.274 | x1.022 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.690 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.245 | 0.250 | x1.021 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.204 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.229 | 0.236 | x1.031 | level | 0 of 4 | - | - | x1.007 | x1.000 | x1.568 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.221 | 0.222 | x1.005 | level | 1 of 4 | - | - | x1.005 | x1.000 | x2.259 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.219 | 0.219 | x1.003 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.667 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.219 | 0.221 | x1.010 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.004 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.226 | 0.223 | x0.990 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.994 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.233 | 0.232 | x0.994 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.042 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.235 | 0.235 | x0.999 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.046 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.238 | 0.238 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.012 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.238 | 0.238 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.004 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.238 | 0.238 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.012 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.245 | 0.245 | x0.999 | level | 1 of 4 | - | - | x0.999 | x1.000 | x0.984 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.295 | 0.291 | x0.987 | level | 4 of 4 | - | - | x0.989 | x1.000 | x0.959 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.297 | 0.294 | x0.989 | level | 3 of 4 | - | - | x0.989 | x1.000 | x0.956 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.302 | 0.298 | x0.989 | level | 4 of 4 | - | - | x0.988 | x1.000 | x0.953 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 171.125 | 168.240 | x0.983 | level | 4 of 4 | - | - | x0.988 | x0.954 | x0.998 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 88.313 | 88.182 | x0.999 | level | 2 of 4 | - | - | x0.995 | x0.997 | x0.996 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 77.034 | 79.919 | x1.037 | level | 1 of 4 | - | - | x1.001 | x0.997 | x0.790 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 48.119 | 48.509 | x1.008 | level | 1 of 4 | - | - | x0.999 | x0.998 | x0.727 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 42.441 | 42.765 | x1.008 | level | 0 of 4 | - | - | x1.004 | x0.998 | x0.921 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 30.289 | 30.526 | x1.008 | level | 1 of 4 | - | - | x1.004 | x0.998 | x0.681 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 27.161 | 27.155 | x1.000 | level | 3 of 4 | - | - | x1.001 | x0.999 | x0.774 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 23.263 | 23.471 | x1.009 | level | 1 of 4 | - | - | x1.005 | x0.999 | x1.173 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 20.053 | 20.450 | x1.020 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.371 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 18.360 | 18.725 | x1.020 | level | 2 of 4 | - | - | x1.004 | x1.000 | x0.942 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 16.774 | 16.755 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.232 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 15.942 | 15.931 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.414 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 14.594 | 14.559 | x0.998 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.888 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 14.133 | 13.910 | x0.984 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.957 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 13.546 | 13.582 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.991 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 13.508 | 13.656 | x1.011 | level | 2 of 4 | - | - | x1.009 | x1.000 | x1.466 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 13.684 | 13.654 | x0.998 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.976 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 14.221 | 14.099 | x0.991 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.003 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 14.473 | 14.378 | x0.993 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.019 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 14.622 | 14.572 | x0.997 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.001 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 14.814 | 14.792 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.028 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 15.089 | 15.090 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.972 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 15.136 | 15.043 | x0.994 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.006 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 15.831 | 15.833 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.009 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.885 | 0.924 | x1.045 | level | 0 of 4 | x1.044 | - | x1.045 | x1.002 | x1.447 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 0.903 | 0.919 | x1.018 | level | 0 of 4 | x1.019 | - | x1.017 | x1.001 | x1.572 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 0.916 | 0.921 | x1.005 | level | 1 of 4 | x1.005 | - | x1.004 | x1.000 | x1.523 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 0.930 | 0.933 | x1.004 | level | 0 of 4 | x1.003 | - | x1.002 | x1.000 | x1.023 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 0.924 | 0.927 | x1.003 | level | 1 of 4 | x1.003 | - | x1.002 | x1.000 | x0.957 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.317 | 0.316 | x0.997 | level | 2 of 4 | x0.997 | - | x1.000 | x1.000 | x0.873 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.215 | 0.214 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x1.141 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.216 | 0.215 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x1.000 | x0.590 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.219 | 0.218 | x0.996 | level | 2 of 4 | x0.997 | - | x0.996 | x1.000 | x1.173 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.219 | 0.219 | x0.998 | level | 2 of 4 | x0.998 | - | x0.999 | x1.000 | x1.262 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.219 | 0.218 | x0.998 | level | 1 of 4 | x0.997 | - | x0.998 | x1.000 | x0.959 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.221 | 0.220 | x0.994 | level | 2 of 4 | x0.994 | - | x0.994 | x1.000 | x0.985 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.255 | 0.257 | x1.009 | level | 1 of 4 | x1.009 | - | x1.008 | x1.000 | x1.117 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 15.779 | 17.654 | x1.119 | level | 0 of 4 | x1.119 | - | x1.118 | x1.000 | x1.034 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 13.600 | 14.040 | x1.032 | level | 0 of 4 | x1.032 | - | x1.032 | x1.000 | x0.788 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 13.637 | 13.671 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | x1.196 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 13.854 | 13.845 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.274 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 14.521 | 14.393 | x0.991 | level | 4 of 4 | x0.992 | - | x0.995 | x1.000 | x1.005 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 14.975 | 14.932 | x0.997 | level | 1 of 4 | x0.998 | - | x0.998 | x1.000 | x0.990 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 15.078 | 14.869 | x0.986 | level | 3 of 4 | x0.991 | - | x0.988 | x1.000 | x0.900 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.885 | 0.924 | x1.045 | level | 0 of 4 | x1.044 | - | x1.045 | x1.002 | x1.447 |
| blake3-servil-st / solo / LentMessages / 128 B | 0.903 | 0.919 | x1.018 | level | 0 of 4 | x1.019 | - | x1.017 | x1.001 | x1.572 |
| blake3-servil-st / solo / LentMessages / 256 B | 0.916 | 0.921 | x1.005 | level | 1 of 4 | x1.005 | - | x1.004 | x1.000 | x1.523 |
| blake3-servil-st / solo / LentMessages / 512 B | 0.930 | 0.933 | x1.004 | level | 0 of 4 | x1.003 | - | x1.002 | x1.000 | x1.023 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 0.924 | 0.927 | x1.003 | level | 1 of 4 | x1.003 | - | x1.002 | x1.000 | x0.957 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.317 | 0.316 | x0.997 | level | 2 of 4 | x0.997 | - | x1.000 | x1.000 | x0.873 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.215 | 0.214 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x1.141 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.216 | 0.215 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x1.000 | x0.590 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.219 | 0.219 | x0.999 | level | 2 of 4 | x0.998 | - | x1.000 | x1.000 | x0.819 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.231 | 0.229 | x0.995 | level | 3 of 4 | x0.995 | - | x0.996 | x1.000 | x0.909 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.233 | 0.232 | x0.994 | level | 3 of 4 | x0.994 | - | x0.994 | x1.000 | x0.945 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.258 | 0.256 | x0.994 | level | 2 of 4 | x0.995 | - | x0.997 | x1.000 | x0.973 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.301 | 0.297 | x0.986 | level | 4 of 4 | x0.986 | - | x0.986 | x1.000 | x0.946 |
| blake3-servil-st / solo / Interleaved / 256 | 0.262 | 0.263 | x1.003 | level | 2 of 4 | x0.999 | - | x0.998 | x0.995 | x0.997 |
| blake3-servil-st / solo / Collection / git objects | 0.248 | 0.245 | x0.991 | level | 2 of 4 | x0.991 | - | x0.992 | x1.000 | x0.934 |
| blake3-servil-st / solo / Collection / Nix files | 0.233 | 0.232 | x0.997 | level | 2 of 4 | x0.997 | - | x0.998 | x1.000 | x0.911 |
| blake3-servil-st / solo / LentBatches / 16 | 15.779 | 17.654 | x1.119 | level | 0 of 4 | x1.119 | - | x1.118 | x1.000 | x1.034 |
| blake3-servil-st / solo / LentBatches / 64 | 13.600 | 14.040 | x1.032 | level | 0 of 4 | x1.032 | - | x1.032 | x1.000 | x0.788 |
| blake3-servil-st / solo / LentBatches / 256 | 13.637 | 13.671 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | x1.196 |
| blake3-servil-st / solo / LentBatches / 1024 | 13.854 | 13.845 | x0.999 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.274 |
| blake3-servil-st / solo / LentBatches / 4096 | 14.521 | 14.393 | x0.991 | level | 4 of 4 | x0.992 | - | x0.995 | x1.000 | x1.005 |
| blake3-servil-st / solo / LentBatches / 16384 | 14.975 | 14.932 | x0.997 | level | 1 of 4 | x0.998 | - | x0.998 | x1.000 | x0.990 |
| blake3-servil-st / solo / LentBatches / 65536 | 15.078 | 14.869 | x0.986 | level | 3 of 4 | x0.991 | - | x0.988 | x1.000 | x0.900 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.271 | 0.269 | x0.993 | level | 2 of 4 | x0.993 | - | x0.993 | x1.000 | x0.922 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.274 | 0.274 | x0.999 | level | 3 of 4 | x0.999 | - | x0.998 | x1.000 | x0.909 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.261 | 0.268 | x1.027 | level | 1 of 4 | x1.028 | - | x1.026 | x1.000 | x1.012 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.270 | 0.276 | x1.023 | level | 1 of 4 | x1.022 | - | x1.022 | x1.000 | x0.997 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.274 | 0.279 | x1.016 | level | 1 of 4 | x1.016 | - | x1.017 | x1.000 | x1.033 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.305 | 0.310 | x1.018 | level | 1 of 4 | x1.018 | - | x1.016 | x1.000 | x0.995 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.547 | 0.549 | x1.003 | level | 2 of 4 | x1.003 | - | x1.002 | x1.000 | x0.977 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.838 | 0.843 | x1.006 | level | 3 of 4 | x1.006 | - | x1.010 | x1.000 | x0.984 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 1.101 | 1.111 | x1.008 | level | 1 of 4 | x1.009 | - | x1.009 | x1.000 | x1.019 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 1.672 | 1.693 | x1.012 | level | 0 of 4 | x1.012 | - | x1.012 | x1.000 | x1.001 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.573 | 0.578 | x1.009 | level | 1 of 4 | x1.008 | - | x1.010 | x1.000 | x1.091 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.840 | 0.851 | x1.014 | level | 0 of 4 | x1.014 | - | x1.014 | x1.000 | x1.003 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.492 | 0.492 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.014 | x1.008 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.524 | 0.532 | x1.014 | level | 1 of 4 | - | - | x1.012 | x0.995 | x0.985 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.708 | 0.701 | x0.990 | level | 2 of 4 | - | - | x0.986 | x0.987 | x1.000 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.850 | 0.872 | x1.025 | level | 0 of 4 | - | - | x1.017 | x0.995 | x0.995 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.399 | 0.396 | x0.993 | level | 2 of 4 | - | - | x0.999 | x1.010 | x1.000 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.440 | 0.447 | x1.017 | level | 1 of 4 | - | - | x1.021 | x0.995 | x0.984 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.229 | 0.228 | x0.995 | level | 3 of 4 | x0.995 | - | x0.996 | x1.000 | x0.946 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.230 | 0.231 | x1.001 | level | 2 of 4 | x1.001 | - | x0.999 | x1.000 | x0.981 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 3 of 4 | x0.997 | - | x0.995 | x1.000 | x0.965 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 7.623 | 7.339 | x0.963 | level | 3 of 4 | - | - | x0.962 | x1.002 | x1.019 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.598 | 1.568 | x0.981 | level | 3 of 4 | - | - | x0.966 | x1.000 | x0.992 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.741 | 0.708 | x0.955 | level | 3 of 4 | - | - | x0.981 | x1.000 | x0.982 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.167 | 1.166 | x0.999 | level | 2 of 4 | x0.999 | - | x0.999 | x1.008 | x2.058 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 0.952 | 0.954 | x1.002 | level | 1 of 4 | x1.002 | - | x1.001 | x1.000 | x1.085 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.329 | 0.328 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x1.792 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.870 | 0.878 | x1.010 | level | 0 of 4 | x1.010 | - | x1.010 | x1.002 | x1.455 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.316 | 0.318 | x1.004 | level | 1 of 4 | x1.004 | - | x1.002 | x1.000 | x0.731 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.219 | 0.219 | x0.998 | level | 3 of 4 | x0.998 | - | x0.997 | x1.000 | x1.074 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.839 | 0.839 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.002 | x2.376 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.307 | 0.307 | x1.001 | level | 2 of 4 | x1.001 | - | x0.999 | x1.000 | x1.403 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.203 | 0.203 | x0.998 | level | 1 of 4 | x0.999 | - | x0.999 | x1.000 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 64 B | 8.149 | 7.868 | x0.966 | level | 3 of 4 | - | - | x0.973 | x1.000 | x0.956 |
| blake3-servil-mt / solo / OneMessage / 128 B | 4.924 | 4.661 | x0.947 | level | 3 of 4 | - | - | x0.947 | x1.001 | x0.984 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.908 | 2.775 | x0.954 | level | 4 of 4 | - | - | x0.953 | x1.001 | x0.974 |
| blake3-servil-mt / solo / OneMessage / 512 B | 1.964 | 2.010 | x1.023 | level | 1 of 4 | - | - | x0.996 | x1.001 | x0.970 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.447 | 1.411 | x0.975 | level | 2 of 4 | - | - | x0.975 | x1.000 | x1.000 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.418 | 1.384 | x0.975 | level | 3 of 4 | - | - | x0.997 | x0.998 | x0.958 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 0.955 | 0.953 | x0.998 | level | 2 of 4 | - | - | x0.981 | x1.000 | x0.985 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.101 | 1.089 | x0.989 | level | 2 of 4 | - | - | x0.990 | x1.002 | x0.976 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.860 | 0.844 | x0.982 | level | 2 of 4 | - | - | x0.969 | x1.000 | x0.972 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.981 | 0.957 | x0.975 | level | 2 of 4 | - | - | x0.964 | x1.001 | x0.985 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.615 | 0.599 | x0.974 | level | 3 of 4 | - | - | x0.980 | x1.001 | x1.014 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.699 | 0.683 | x0.977 | level | 4 of 4 | - | - | x0.974 | x1.001 | x0.993 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.552 | 0.550 | x0.997 | level | 3 of 4 | - | - | x0.981 | x1.000 | x0.969 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.441 | 0.445 | x1.010 | level | 2 of 4 | - | - | x1.007 | x1.001 | x0.986 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.380 | 0.380 | x0.999 | level | 2 of 4 | - | - | x0.986 | x1.000 | x0.993 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.336 | 0.330 | x0.982 | level | 3 of 4 | - | - | x0.989 | x1.000 | x0.978 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.314 | 0.309 | x0.986 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.994 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.303 | 0.303 | x1.002 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.983 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.294 | 0.293 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.957 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.189 | 0.188 | x0.993 | level | 2 of 4 | - | - | x0.996 | x1.013 | x0.996 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.143 | 0.138 | x0.965 | level | 3 of 4 | - | - | x0.966 | x1.034 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.160 | 0.160 | x0.996 | level | 1 of 4 | - | - | x1.004 | x1.024 | x1.003 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.157 | 0.157 | x1.005 | level | 2 of 4 | - | - | x1.003 | x1.017 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.120 | 0.124 | x1.033 | level | 1 of 4 | - | - | x1.033 | x0.979 | x1.038 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.151 | 0.152 | x1.004 | level | 2 of 4 | - | - | x1.005 | x1.007 | x1.000 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0804 | 0.0810 | x1.007 | level | 2 of 4 | - | - | x1.007 | x1.012 | x1.003 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0837 | 0.0869 | x1.038 | level | 1 of 4 | - | - | x1.038 | x1.080 | x1.027 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0775 | 0.0776 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.002 | x1.002 |
| blake3-servil-mt / solo / ManyMessages / 1 | 514.978 | 439.283 | x0.853 | level | 4 of 4 | - | - | x0.848 | x0.955 | x0.898 |
| blake3-servil-mt / solo / ManyMessages / 2 | 325.582 | 271.628 | x0.834 | level | 4 of 4 | - | - | x0.859 | x1.001 | x0.902 |
| blake3-servil-mt / solo / ManyMessages / 3 | 247.945 | 205.925 | x0.831 | level | 4 of 4 | - | - | x0.874 | x1.000 | x0.920 |
| blake3-servil-mt / solo / ManyMessages / 4 | 178.387 | 161.133 | x0.903 | level | 3 of 4 | - | - | x0.896 | x0.999 | x0.926 |
| blake3-servil-mt / solo / ManyMessages / 6 | 146.257 | 124.680 | x0.852 | level | 4 of 4 | - | - | x0.861 | x0.999 | x0.927 |
| blake3-servil-mt / solo / ManyMessages / 8 | 120.726 | 105.532 | x0.874 | level | 4 of 4 | - | - | x0.876 | x0.999 | x0.956 |
| blake3-servil-mt / solo / ManyMessages / 12 | 93.162 | 79.192 | x0.850 | level | 4 of 4 | - | - | x0.877 | x1.000 | x0.964 |
| blake3-servil-mt / solo / ManyMessages / 16 | 67.369 | 62.897 | x0.934 | level | 2 of 4 | - | - | x0.901 | x0.999 | x0.962 |
| blake3-servil-mt / solo / ManyMessages / 24 | 50.742 | 44.471 | x0.876 | level | 4 of 4 | - | - | x0.889 | x1.002 | x0.967 |
| blake3-servil-mt / solo / ManyMessages / 32 | 42.405 | 39.233 | x0.925 | level | 3 of 4 | - | - | x0.901 | x1.000 | x0.969 |
| blake3-servil-mt / solo / ManyMessages / 48 | 34.218 | 30.040 | x0.878 | level | 4 of 4 | - | - | x0.886 | x1.000 | x0.965 |
| blake3-servil-mt / solo / ManyMessages / 64 | 29.959 | 27.679 | x0.924 | level | 4 of 4 | - | - | x0.924 | x1.000 | x0.990 |
| blake3-servil-mt / solo / ManyMessages / 128 | 24.876 | 23.674 | x0.952 | level | 3 of 4 | - | - | x0.974 | x1.001 | x1.005 |
| blake3-servil-mt / solo / ManyMessages / 256 | 21.691 | 21.072 | x0.971 | level | 2 of 4 | - | - | x0.986 | x1.000 | x0.968 |
| blake3-servil-mt / solo / ManyMessages / 512 | 19.741 | 19.450 | x0.985 | level | 3 of 4 | - | - | x0.984 | x1.000 | x1.003 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 18.845 | 18.706 | x0.993 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.999 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 18.470 | 18.215 | x0.986 | level | 4 of 4 | - | - | x0.988 | x1.000 | x0.993 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 17.921 | 17.820 | x0.994 | level | 3 of 4 | - | - | x0.991 | x1.000 | x0.981 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 9.958 | 9.874 | x0.992 | level | 2 of 4 | - | - | x0.990 | x1.040 | x0.990 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 8.783 | 8.898 | x1.013 | level | 2 of 4 | - | - | x1.010 | x0.984 | x0.992 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 8.642 | 9.596 | x1.110 | level | 1 of 4 | - | - | x1.118 | x0.911 | x1.094 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 7.604 | 7.666 | x1.008 | level | 1 of 4 | - | - | x1.010 | x1.015 | x0.995 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 9.192 | 9.905 | x1.078 | level | 1 of 4 | - | - | x1.079 | x0.876 | x1.129 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 10.054 | 10.153 | x1.010 | level | 1 of 4 | - | - | x1.010 | x0.994 | x1.006 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1854.432 | 1830.751 | x0.987 | level | 3 of 4 | - | - | x0.982 | x1.000 | x1.014 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 1237.064 | 1202.027 | x0.972 | level | 3 of 4 | - | - | x0.977 | x0.998 | x0.953 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 1179.014 | 1167.494 | x0.990 | level | 3 of 4 | - | - | x0.992 | x0.998 | x0.980 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 629.014 | 654.797 | x1.041 | level | 1 of 4 | - | - | x1.047 | x1.013 | x1.025 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 5.357 | 5.754 | x1.074 | level | 0 of 4 | - | - | x1.041 | x0.997 | x1.757 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 3.714 | 3.878 | x1.044 | level | 1 of 4 | - | - | x1.028 | x0.999 | x1.607 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 2.982 | 2.922 | x0.980 | level | 1 of 4 | - | - | x1.014 | x1.000 | x1.706 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 2.448 | 2.458 | x1.004 | level | 2 of 4 | - | - | x1.017 | x1.000 | x1.764 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 2.230 | 2.209 | x0.991 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.418 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.718 | 1.778 | x1.035 | level | 2 of 4 | - | - | x1.002 | x0.998 | x1.107 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 1.299 | 1.231 | x0.948 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.245 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 1.454 | 1.399 | x0.962 | level | 3 of 4 | - | - | x0.993 | x1.001 | x1.076 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 1.046 | 1.041 | x0.995 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.368 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 1.082 | 1.081 | x1.000 | level | 2 of 4 | - | - | x1.011 | x1.000 | x1.320 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.798 | 0.776 | x0.974 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.421 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.918 | 0.934 | x1.017 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.430 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.574 | 0.603 | x1.051 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.777 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.535 | 0.543 | x1.013 | level | 2 of 4 | - | - | x1.013 | x1.000 | x1.784 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.503 | 0.495 | x0.984 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.442 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.469 | 0.482 | x1.026 | level | 1 of 4 | - | - | x1.015 | x1.000 | x1.897 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.463 | 0.476 | x1.029 | level | 2 of 4 | - | - | x1.010 | x1.000 | x1.298 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.480 | 0.457 | x0.951 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.007 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.477 | 0.476 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.953 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.256 | 0.238 | x0.930 | level | 2 of 4 | - | - | x0.951 | x0.993 | x0.987 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.199 | 0.210 | x1.059 | level | 1 of 4 | - | - | x1.045 | x0.928 | x1.024 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.209 | 0.209 | x1.002 | level | 2 of 4 | - | - | x1.018 | x0.991 | x0.996 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.200 | 0.201 | x1.002 | level | 2 of 4 | - | - | x1.024 | x1.005 | x1.001 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.204 | 0.204 | x1.000 | level | 2 of 4 | - | - | x1.013 | x1.008 | x1.002 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.174 | 0.177 | x1.015 | level | 0 of 4 | - | - | x0.985 | x0.992 | x0.998 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0750 | 0.0747 | x0.996 | level | 2 of 4 | - | - | x0.998 | x1.010 | x1.005 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0748 | 0.0749 | x1.001 | level | 2 of 4 | - | - | x0.988 | x0.989 | x0.999 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0754 | 0.0749 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.003 | x1.006 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 385.490 | 407.412 | x1.057 | level | 1 of 4 | - | - | x1.010 | x0.954 | x1.012 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 203.765 | 205.176 | x1.007 | level | 1 of 4 | - | - | x1.012 | x0.999 | x1.029 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 173.503 | 179.083 | x1.032 | level | 0 of 4 | - | - | x1.002 | x0.998 | x0.774 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 110.383 | 111.137 | x1.007 | level | 2 of 4 | - | - | x1.004 | x0.998 | x0.703 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 93.677 | 96.720 | x1.032 | level | 0 of 4 | - | - | x1.022 | x0.999 | x0.903 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 68.737 | 72.946 | x1.061 | level | 2 of 4 | - | - | x1.003 | x0.999 | x0.780 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 64.002 | 60.535 | x0.946 | level | 2 of 4 | - | - | x1.008 | x0.999 | x0.952 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 58.067 | 52.585 | x0.906 | level | 3 of 4 | - | - | x1.003 | x0.999 | x0.690 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 45.579 | 44.272 | x0.971 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.668 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 41.093 | 41.077 | x1.000 | level | 1 of 4 | - | - | x0.997 | x1.000 | x0.812 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 36.290 | 36.808 | x1.014 | level | 1 of 4 | - | - | x1.014 | x1.000 | x1.588 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 35.324 | 34.725 | x0.983 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.918 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 34.152 | 32.266 | x0.945 | level | 4 of 4 | - | - | x0.990 | x1.000 | x0.714 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 30.068 | 30.232 | x1.005 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.126 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 27.993 | 28.764 | x1.028 | level | 1 of 4 | - | - | x1.016 | x1.000 | x1.534 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 29.338 | 28.305 | x0.965 | level | 4 of 4 | - | - | x1.002 | x1.000 | x1.115 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 29.467 | 28.765 | x0.976 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.971 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 28.592 | 29.609 | x1.036 | level | 1 of 4 | - | - | x0.992 | x1.000 | x1.022 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 13.404 | 13.317 | x0.993 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.013 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 11.648 | 11.511 | x0.988 | level | 2 of 4 | - | - | x0.998 | x0.994 | x0.996 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 11.293 | 12.249 | x1.085 | level | 1 of 4 | - | - | x1.049 | x0.945 | x1.048 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 9.837 | 9.709 | x0.987 | level | 3 of 4 | - | - | x1.006 | x1.004 | x0.982 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 10.726 | 11.331 | x1.056 | level | 1 of 4 | - | - | x1.087 | x0.893 | x1.134 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 9.268 | 9.337 | x1.007 | level | 1 of 4 | - | - | x0.977 | x0.989 | x1.013 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 2.455 | 2.501 | x1.019 | level | 0 of 4 | - | - | x1.010 | x0.998 | x1.151 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 1.711 | 1.723 | x1.007 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.288 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.313 | 1.322 | x1.007 | level | 0 of 4 | - | - | x1.008 | x1.000 | x1.215 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.131 | 1.135 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.056 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.031 | 1.032 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.194 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 0.803 | 0.806 | x1.003 | level | 1 of 4 | - | - | x0.999 | x0.998 | x1.261 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.602 | 0.572 | x0.950 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.897 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.653 | 0.651 | x0.998 | level | 3 of 4 | - | - | x0.997 | x1.001 | x1.717 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.476 | 0.476 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.508 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.498 | 0.510 | x1.024 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.879 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.353 | 0.355 | x1.004 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.515 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.427 | 0.426 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.001 | x1.318 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.270 | 0.270 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.729 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.254 | 0.248 | x0.978 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.205 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.229 | 0.230 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.807 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.221 | 0.224 | x1.010 | level | 1 of 4 | - | - | x1.005 | x1.000 | x2.942 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.217 | 0.221 | x1.016 | level | 2 of 4 | - | - | x1.008 | x1.000 | x1.742 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.219 | 0.219 | x1.000 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.956 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.225 | 0.224 | x0.995 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.036 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.144 | 0.131 | x0.908 | level | 2 of 4 | - | - | x0.903 | x1.005 | x1.009 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0946 | 0.0955 | x1.009 | level | 2 of 4 | - | - | x1.010 | x1.007 | x1.008 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.115 | 0.118 | x1.024 | level | 0 of 4 | - | - | x1.024 | x1.006 | x0.993 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.109 | 0.111 | x1.018 | level | 0 of 4 | - | - | x1.016 | x0.996 | x0.997 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.107 | 0.108 | x1.005 | level | 2 of 4 | - | - | x1.006 | x0.990 | x1.014 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.116 | 0.115 | x0.992 | level | 2 of 4 | - | - | x0.992 | x0.995 | x1.008 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0605 | 0.0608 | x1.004 | level | 2 of 4 | - | - | x1.006 | x1.014 | x1.009 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0685 | 0.0686 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.004 | x1.007 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0706 | 0.0705 | x0.999 | level | 1 of 4 | - | - | x0.999 | x0.998 | x1.004 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 172.871 | 169.902 | x0.983 | level | 3 of 4 | - | - | x0.991 | x0.954 | x1.074 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 89.124 | 89.377 | x1.003 | level | 3 of 4 | - | - | x0.998 | x0.998 | x0.808 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 77.807 | 78.354 | x1.007 | level | 1 of 4 | - | - | x1.001 | x0.998 | x1.199 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 48.591 | 49.032 | x1.009 | level | 1 of 4 | - | - | x1.002 | x0.997 | x0.480 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 43.664 | 43.237 | x0.990 | level | 2 of 4 | - | - | x1.002 | x0.999 | x0.768 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 31.101 | 30.821 | x0.991 | level | 2 of 4 | - | - | x1.003 | x0.999 | x0.931 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 27.293 | 27.391 | x1.004 | level | 2 of 4 | - | - | x1.003 | x0.999 | x0.766 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 24.183 | 24.013 | x0.993 | level | 2 of 4 | - | - | x1.003 | x0.999 | x1.480 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 20.807 | 20.201 | x0.971 | level | 2 of 4 | - | - | x1.004 | x0.999 | x1.799 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 18.432 | 19.496 | x1.058 | level | 3 of 4 | - | - | x1.004 | x1.000 | x2.218 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 16.833 | 16.798 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.185 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 15.946 | 15.908 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.289 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 14.613 | 14.537 | x0.995 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.931 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 14.091 | 13.941 | x0.989 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.038 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 13.783 | 13.599 | x0.987 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.777 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 13.591 | 13.689 | x1.007 | level | 0 of 4 | - | - | x1.008 | x1.000 | x1.303 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 13.693 | 13.689 | x1.000 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.917 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 14.193 | 14.111 | x0.994 | level | 1 of 4 | - | - | x0.996 | x1.000 | x0.998 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 6.874 | 6.970 | x1.014 | level | 2 of 4 | - | - | x1.013 | x1.045 | x0.987 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 5.842 | 5.937 | x1.016 | level | 1 of 4 | - | - | x1.024 | x1.015 | x0.982 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 5.757 | 6.897 | x1.198 | level | 0 of 4 | - | - | x1.209 | x0.920 | x1.148 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 5.100 | 5.042 | x0.989 | level | 3 of 4 | - | - | x0.991 | x1.005 | x0.998 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 7.022 | 7.680 | x1.094 | level | 2 of 4 | - | - | x1.097 | x0.926 | x1.102 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 7.571 | 7.471 | x0.987 | level | 2 of 4 | - | - | x0.987 | x1.008 | x0.987 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.679 | 0.658 | x0.970 | level | 3 of 4 | x0.748 | - | x0.974 | x0.962 | x0.726 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.341 | 0.334 | x0.979 | level | 3 of 4 | x0.827 | - | x0.981 | x0.963 | x0.827 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.177 | 0.176 | x0.992 | level | 3 of 4 | x0.930 | - | x0.994 | x0.964 | x1.012 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.112 | 0.108 | x0.964 | level | 2 of 4 | x0.877 | - | x0.965 | x0.969 | x0.981 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0795 | 0.0749 | x0.942 | level | 2 of 4 | x0.962 | - | x0.943 | x0.973 | x1.092 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0743 | 0.0727 | x0.978 | level | 4 of 4 | x1.016 | - | x0.982 | x0.986 | x0.962 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0539 | 0.0582 | x1.080 | level | 1 of 4 | x1.043 | - | x1.085 | x1.005 | x0.860 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0519 | 0.0527 | x1.015 | level | 1 of 4 | x0.963 | - | x1.014 | x1.011 | x0.976 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0495 | 0.0468 | x0.946 | level | 2 of 4 | x1.034 | - | x0.945 | x1.010 | x1.207 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0455 | 0.0434 | x0.955 | level | 3 of 4 | x0.966 | - | x0.953 | x1.009 | x1.125 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0432 | 0.0432 | x1.000 | level | 2 of 4 | x0.971 | - | x0.996 | x1.009 | x1.012 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0444 | 0.0450 | x1.014 | level | 2 of 4 | x0.988 | - | x1.011 | x1.009 | x0.976 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0612 | 0.0616 | x1.006 | level | 1 of 4 | x1.003 | - | x1.005 | x1.010 | x1.012 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 6.220 | 6.041 | x0.971 | level | 4 of 4 | x0.966 | - | x0.972 | x0.969 | x0.994 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 3.903 | 3.917 | x1.004 | level | 2 of 4 | x0.975 | - | x1.002 | x0.983 | x0.971 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 3.380 | 3.426 | x1.014 | level | 3 of 4 | x0.998 | - | x1.014 | x0.994 | x0.964 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 3.485 | 3.464 | x0.994 | level | 2 of 4 | x0.983 | - | x0.988 | x0.980 | x1.004 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 4.056 | 3.798 | x0.937 | level | 3 of 4 | x0.963 | - | x0.933 | x0.993 | x1.259 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 4.189 | 4.185 | x0.999 | level | 2 of 4 | x1.009 | - | x1.001 | x0.967 | x0.969 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 3.465 | 3.239 | x0.935 | level | 3 of 4 | x0.909 | - | x0.934 | x1.015 | x0.943 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.951 | 0.982 | x1.033 | level | 0 of 4 | x1.034 | - | x1.034 | x1.001 | x0.827 |
| blake3-servil-mt / solo / LentMessages / 128 B | 0.957 | 0.955 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.001 | x1.100 |
| blake3-servil-mt / solo / LentMessages / 256 B | 0.935 | 0.936 | x1.001 | level | 0 of 4 | x1.001 | - | x1.002 | x1.000 | x0.781 |
| blake3-servil-mt / solo / LentMessages / 512 B | 0.930 | 0.936 | x1.006 | level | 0 of 4 | x1.005 | - | x1.006 | x1.000 | x0.761 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 0.928 | 0.931 | x1.004 | level | 1 of 4 | x1.003 | - | x1.003 | x1.000 | x0.547 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.317 | 0.316 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.000 | x0.829 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.215 | 0.215 | x0.998 | level | 2 of 4 | x0.999 | - | x0.999 | x1.000 | x0.858 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.216 | 0.215 | x0.996 | level | 3 of 4 | x0.996 | - | x0.995 | x1.000 | x0.871 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.219 | 0.219 | x1.000 | level | 2 of 4 | x1.000 | - | x0.998 | x1.000 | x0.827 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0776 | 0.0809 | x1.042 | level | 0 of 4 | x1.038 | - | x1.042 | x0.999 | x0.979 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0663 | 0.0653 | x0.985 | level | 2 of 4 | x0.981 | - | x0.983 | x1.004 | x0.990 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0929 | 0.0922 | x0.993 | level | 3 of 4 | x0.992 | - | x0.994 | x0.987 | x1.061 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0816 | 0.0817 | x1.001 | level | 2 of 4 | x1.010 | - | x1.000 | x0.989 | x0.994 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.260 | 0.260 | x1.001 | level | 2 of 4 | x1.001 | - | x1.000 | x1.001 | x1.011 |
| blake3-servil-mt / solo / Collection / git objects | 0.0140 | 0.0139 | x0.991 | level | 2 of 4 | x1.001 | - | x0.997 | x0.984 | x0.968 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0210 | 0.0211 | x1.002 | level | 2 of 4 | x1.018 | - | x1.019 | x1.012 | x1.027 |
| blake3-servil-mt / solo / LentBatches / 16 | 15.621 | 16.944 | x1.085 | level | 1 of 4 | x1.084 | - | x1.082 | x1.000 | x0.852 |
| blake3-servil-mt / solo / LentBatches / 64 | 13.543 | 13.894 | x1.026 | level | 1 of 4 | x1.026 | - | x1.026 | x1.000 | x1.039 |
| blake3-servil-mt / solo / LentBatches / 256 | 13.643 | 13.647 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.000 | x1.187 |
| blake3-servil-mt / solo / LentBatches / 1024 | 13.849 | 13.857 | x1.001 | level | 2 of 4 | x1.000 | - | x1.001 | x1.000 | x1.244 |
| blake3-servil-mt / solo / LentBatches / 4096 | 14.450 | 14.427 | x0.998 | level | 3 of 4 | x0.998 | - | x0.998 | x1.000 | x0.991 |
| blake3-servil-mt / solo / LentBatches / 16384 | 5.416 | 5.325 | x0.983 | level | 3 of 4 | x0.956 | - | x0.985 | x0.999 | x0.982 |
| blake3-servil-mt / solo / LentBatches / 65536 | 4.999 | 4.850 | x0.970 | level | 4 of 4 | x0.955 | - | x0.971 | x1.009 | x0.920 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0628 | 0.0659 | x1.050 | level | 0 of 4 | x0.945 | - | x1.046 | x1.001 | x0.936 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0629 | 0.0656 | x1.043 | level | 0 of 4 | x0.969 | - | x1.040 | x1.000 | x0.913 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.261 | 0.268 | x1.027 | level | 1 of 4 | x1.027 | - | x1.027 | x1.000 | x1.016 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.129 | 0.132 | x1.025 | level | 0 of 4 | x1.044 | - | x1.020 | x0.994 | x0.993 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.147 | 0.139 | x0.944 | level | 2 of 4 | x0.907 | - | x0.943 | x1.014 | x1.057 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.149 | 0.154 | x1.036 | level | 0 of 4 | x1.155 | - | x1.036 | x0.989 | x1.095 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.345 | 0.345 | x1.002 | level | 2 of 4 | x1.041 | - | x1.001 | x0.999 | x1.004 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.238 | 0.275 | x1.158 | level | 1 of 4 | x1.777 | - | x1.149 | x0.830 | x1.240 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.435 | 0.432 | x0.994 | level | 3 of 4 | x0.980 | - | x0.994 | x1.053 | x1.004 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.346 | 0.347 | x1.005 | level | 2 of 4 | x1.013 | - | x1.005 | x0.989 | x0.951 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.176 | 0.196 | x1.116 | level | 2 of 4 | x1.362 | - | x1.124 | x0.870 | x1.379 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.397 | 0.396 | x0.998 | level | 3 of 4 | x0.990 | - | x1.000 | x1.001 | x1.006 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.828 | 0.832 | x1.005 | level | 2 of 4 | - | - | x0.987 | x0.897 | x0.984 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.327 | 0.328 | x1.003 | level | 2 of 4 | - | - | x0.993 | x0.988 | x0.997 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.780 | 0.785 | x1.007 | level | 2 of 4 | - | - | x0.997 | x0.939 | x0.996 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.486 | 0.473 | x0.974 | level | 3 of 4 | - | - | x0.969 | x0.979 | x1.007 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.588 | 0.587 | x0.999 | level | 3 of 4 | - | - | x0.979 | x0.852 | x0.969 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.295 | 0.296 | x1.005 | level | 2 of 4 | - | - | x1.002 | x0.979 | x0.995 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0455 | 0.0464 | x1.020 | level | 3 of 4 | x1.007 | - | x1.017 | x1.009 | x0.951 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0930 | 0.0930 | x1.000 | level | 1 of 4 | x0.989 | - | x0.969 | x1.010 | x1.023 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | x1.066 | - | x0.992 | x0.954 | x0.978 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 8.259 | 7.829 | x0.948 | level | 4 of 4 | - | - | x0.949 | x1.000 | x0.990 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.568 | 1.580 | x1.008 | level | 3 of 4 | - | - | x0.985 | x1.001 | x1.005 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.756 | 0.708 | x0.937 | level | 3 of 4 | - | - | x0.966 | x1.000 | x0.958 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 1.275 | 1.276 | x1.001 | level | 2 of 4 | x1.001 | - | x1.002 | x1.002 | x2.295 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 0.953 | 0.953 | x1.000 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.663 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.329 | 0.329 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x2.178 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 5.498 | 6.519 | x1.186 | level | 1 of 4 | x1.156 | - | x1.191 | x0.992 | x1.337 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.142 | 0.158 | x1.116 | level | 2 of 4 | x1.213 | - | x1.118 | x1.001 | x1.153 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0447 | 0.0439 | x0.984 | level | 3 of 4 | x0.999 | - | x0.985 | x1.009 | x0.990 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.581 | 0.566 | x0.974 | level | 3 of 4 | x0.707 | - | x0.978 | x0.955 | x0.784 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0369 | 0.0398 | x1.079 | level | 0 of 4 | x1.087 | - | x1.067 | x1.001 | x1.024 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00874 | 0.00862 | x0.987 | level | 2 of 4 | x0.994 | - | x0.998 | x1.006 | x0.841 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.667 | 0.645 | x0.967 | level | 3 of 4 | - | - | x0.967 | x0.962 | x0.832 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.344 | 0.336 | x0.978 | level | 3 of 4 | - | - | x0.979 | x0.963 | x0.882 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.187 | 0.185 | x0.990 | level | 3 of 4 | - | - | x0.990 | x0.964 | x1.024 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.127 | 0.128 | x1.004 | level | 1 of 4 | - | - | x1.007 | x0.969 | x0.871 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0996 | 0.0974 | x0.978 | level | 2 of 4 | - | - | x0.988 | x0.971 | x0.993 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.116 | 0.119 | x1.029 | level | 1 of 4 | - | - | x1.007 | x0.999 | x1.007 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0912 | 0.0932 | x1.022 | level | 2 of 4 | - | - | x1.008 | x1.007 | x1.052 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0768 | 0.0772 | x1.006 | level | 1 of 4 | - | - | x1.005 | x1.011 | x0.988 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0757 | 0.0760 | x1.004 | level | 2 of 4 | - | - | x1.009 | x1.008 | x1.003 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0740 | 0.0750 | x1.013 | level | 2 of 4 | - | - | x1.015 | x1.004 | x0.929 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0767 | 0.0800 | x1.044 | level | 0 of 4 | - | - | x1.041 | x1.016 | x1.013 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0761 | 0.0778 | x1.022 | level | 1 of 4 | - | - | x1.025 | x1.013 | x0.990 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0768 | 0.0790 | x1.028 | level | 1 of 4 | - | - | x1.040 | x1.009 | x0.944 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 7.391 | 7.109 | x0.962 | level | 4 of 4 | - | - | x0.953 | x0.971 | x0.999 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 5.686 | 5.587 | x0.983 | level | 3 of 4 | - | - | x0.991 | x0.978 | x0.996 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 5.198 | 5.218 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.039 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 4.974 | 5.143 | x1.034 | level | 0 of 4 | - | - | x1.016 | x0.994 | x1.084 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 5.843 | 5.201 | x0.890 | level | 4 of 4 | - | - | x0.896 | x0.983 | x0.997 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 5.018 | 4.862 | x0.969 | level | 3 of 4 | - | - | x0.976 | x1.015 | x1.017 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 7.221 | 6.302 | x0.873 | level | 3 of 4 | - | - | x0.869 | x1.171 | x0.806 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.949 | 0.978 | x1.031 | level | 0 of 4 | - | - | x1.031 | x1.001 | x1.115 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 0.951 | 0.951 | x0.999 | level | 2 of 4 | - | - | x0.998 | x1.001 | x1.449 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 0.932 | 0.935 | x1.003 | level | 0 of 4 | - | - | x1.004 | x1.000 | x1.015 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 0.929 | 0.932 | x1.004 | level | 0 of 4 | - | - | x1.004 | x1.000 | x1.242 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 0.927 | 0.928 | x1.000 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.735 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.317 | 0.316 | x0.994 | level | 4 of 4 | - | - | x0.994 | x1.000 | x1.012 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.215 | 0.215 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.133 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.215 | 0.216 | x1.004 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.712 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.220 | 0.220 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.895 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0994 | 0.0987 | x0.993 | level | 2 of 4 | - | - | x0.997 | x1.029 | x0.984 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0731 | 0.0730 | x0.999 | level | 2 of 4 | - | - | x1.001 | x0.996 | x0.998 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.140 | 0.134 | x0.957 | level | 2 of 4 | - | - | x0.974 | x0.933 | x0.996 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.115 | 0.113 | x0.975 | level | 3 of 4 | - | - | x0.970 | x0.908 | x0.961 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.269 | 0.265 | x0.984 | level | 2 of 4 | - | - | x0.994 | x0.997 | x1.009 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0285 | 0.0317 | x1.113 | level | 0 of 4 | - | - | x1.071 | x1.054 | x1.066 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0343 | 0.0326 | x0.950 | level | 3 of 4 | - | - | x1.001 | x0.960 | x0.995 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 15.544 | 16.930 | x1.089 | level | 1 of 4 | - | - | x1.089 | x1.000 | x0.893 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 13.532 | 13.885 | x1.026 | level | 1 of 4 | - | - | x1.025 | x1.000 | x1.225 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 13.646 | 13.560 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.780 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 13.782 | 13.822 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.495 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 14.483 | 14.365 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.958 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 6.598 | 6.255 | x0.948 | level | 3 of 4 | - | - | x0.946 | x0.971 | x0.895 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 6.838 | 6.959 | x1.018 | level | 3 of 4 | - | - | x1.024 | x1.010 | x1.070 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0929 | 0.0932 | x1.004 | level | 1 of 4 | - | - | x1.008 | x1.001 | x0.953 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0922 | 0.0929 | x1.007 | level | 2 of 4 | - | - | x1.013 | x1.000 | x0.947 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.263 | 0.261 | x0.992 | level | 3 of 4 | - | - | x0.992 | x1.000 | x0.985 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.147 | 0.149 | x1.013 | level | 1 of 4 | - | - | x1.009 | x0.989 | x0.966 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.168 | 0.168 | x1.001 | level | 2 of 4 | - | - | x1.003 | x1.011 | x0.904 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.237 | 0.235 | x0.990 | level | 2 of 4 | - | - | x0.991 | x0.993 | x0.976 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.355 | 0.353 | x0.995 | level | 3 of 4 | - | - | x0.994 | x1.031 | x0.982 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.367 | 0.366 | x0.995 | level | 2 of 4 | - | - | x0.996 | x1.007 | x1.013 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.509 | 0.505 | x0.992 | level | 2 of 4 | - | - | x0.992 | x0.934 | x1.004 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.583 | 0.580 | x0.995 | level | 2 of 4 | - | - | x0.984 | x0.911 | x1.008 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.299 | 0.301 | x1.006 | level | 2 of 4 | - | - | x1.007 | x0.975 | x1.041 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.434 | 0.436 | x1.005 | level | 1 of 4 | - | - | x1.003 | x0.996 | x1.007 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0781 | 0.0798 | x1.022 | level | 1 of 4 | - | - | x1.018 | x1.015 | x0.982 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0960 | 0.0954 | x0.994 | level | 3 of 4 | - | - | x0.997 | x0.998 | x1.006 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | - | - | x0.996 | x0.993 | x0.975 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 1.273 | 1.277 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.002 | x1.972 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 0.950 | 0.953 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.145 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.328 | 0.328 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.155 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 16.799 | 18.001 | x1.072 | level | 2 of 4 | - | - | x1.099 | x0.982 | x0.974 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.241 | 0.280 | x1.162 | level | 1 of 4 | - | - | x1.075 | x0.986 | x0.998 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0787 | 0.0784 | x0.996 | level | 2 of 4 | - | - | x0.999 | x1.006 | x1.015 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.600 | 0.577 | x0.962 | level | 3 of 4 | - | - | x0.963 | x0.955 | x0.819 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0763 | 0.0907 | x1.188 | level | 0 of 4 | - | - | x0.967 | x0.927 | x0.840 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0159 | 0.0172 | x1.081 | level | 1 of 4 | - | - | x0.999 | x1.007 | x0.976 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 B | 1.218 | 0.873 | x0.717 | level | 4 of 4 | - | - | x0.717 | x0.962 | x0.831 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 128 B | 0.653 | 0.500 | x0.766 | level | 4 of 4 | - | - | x0.761 | x0.963 | x0.885 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 B | 0.383 | 0.374 | x0.976 | level | 2 of 4 | - | - | x0.964 | x0.964 | x0.917 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 512 B | 0.195 | 0.183 | x0.940 | level | 4 of 4 | - | - | x0.939 | x0.969 | x0.983 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 KiB | 0.133 | 0.124 | x0.931 | level | 3 of 4 | - | - | x0.931 | x0.974 | x0.928 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 KiB | 0.106 | 0.107 | x1.006 | level | 2 of 4 | - | - | x1.012 | x0.985 | x0.924 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 KiB | 0.0879 | 0.0880 | x1.001 | level | 2 of 4 | - | - | x1.004 | x1.006 | x1.024 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 KiB | 0.0894 | 0.0922 | x1.031 | level | 1 of 4 | - | - | x1.025 | x1.009 | x0.930 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 KiB | 0.0878 | 0.0907 | x1.033 | level | 1 of 4 | - | - | x1.022 | x1.010 | x0.979 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 MiB | 0.0906 | 0.0892 | x0.985 | level | 3 of 4 | - | - | x0.972 | x1.009 | x1.035 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 MiB | 0.0899 | 0.0894 | x0.994 | level | 2 of 4 | - | - | x0.982 | x1.013 | x1.066 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 MiB | 0.0929 | 0.0989 | x1.065 | level | 1 of 4 | - | - | x1.051 | x1.013 | x0.919 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 MiB | 0.111 | 0.110 | x0.993 | level | 1 of 4 | - | - | x0.985 | x1.012 | x0.973 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16 | 14.201 | 14.215 | x1.001 | level | 2 of 4 | - | - | x0.994 | x0.969 | x0.991 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 64 | 9.265 | 9.310 | x1.005 | level | 2 of 4 | - | - | x0.991 | x0.982 | x0.953 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 256 | 7.954 | 8.090 | x1.017 | level | 2 of 4 | - | - | x1.003 | x0.998 | x0.887 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 1024 | 7.504 | 7.854 | x1.047 | level | 1 of 4 | - | - | x1.030 | x0.984 | x0.753 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 4096 | 8.240 | 8.454 | x1.026 | level | 1 of 4 | - | - | x1.026 | x0.988 | x0.961 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16384 | 7.644 | 7.690 | x1.006 | level | 2 of 4 | - | - | x1.006 | x0.952 | x1.006 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 65536 | 6.694 | 5.983 | x0.894 | level | 4 of 4 | - | - | x0.893 | x1.066 | x0.808 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 B | 0.950 | 0.980 | x1.031 | level | 0 of 4 | - | - | x1.031 | x1.001 | x1.504 |
| blake3-servil-mt / shared-two-caches / LentMessages / 128 B | 0.953 | 0.950 | x0.997 | level | 4 of 4 | - | - | x0.996 | x1.001 | x1.299 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 B | 0.935 | 0.935 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.077 |
| blake3-servil-mt / shared-two-caches / LentMessages / 512 B | 0.931 | 0.936 | x1.006 | level | 0 of 4 | - | - | x1.005 | x1.000 | x1.282 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 KiB | 0.927 | 0.929 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x0.776 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 KiB | 0.318 | 0.316 | x0.995 | level | 4 of 4 | - | - | x0.995 | x1.000 | x0.884 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 KiB | 0.215 | 0.215 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.967 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 KiB | 0.216 | 0.216 | x1.003 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.568 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 KiB | 0.220 | 0.218 | x0.995 | level | 2 of 4 | - | - | x0.995 | x1.000 | x0.884 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 MiB | 0.107 | 0.105 | x0.979 | level | 3 of 4 | - | - | x0.975 | x0.989 | x1.081 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 MiB | 0.0840 | 0.0845 | x1.005 | level | 1 of 4 | - | - | x1.006 | x1.007 | x1.060 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 MiB | 0.0846 | 0.0921 | x1.088 | level | 2 of 4 | - | - | x1.090 | x0.947 | x1.130 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 MiB | 0.0861 | 0.0865 | x1.004 | level | 2 of 4 | - | - | x1.005 | x0.966 | x0.986 |
| blake3-servil-mt / shared-two-caches / Interleaved / 256 | 0.256 | 0.257 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.001 | x1.000 |
| blake3-servil-mt / shared-two-caches / Collection / git objects | 0.0294 | 0.0297 | x1.008 | level | 2 of 4 | - | - | x0.946 | x0.950 | x0.957 |
| blake3-servil-mt / shared-two-caches / Collection / Nix files | 0.0322 | 0.0319 | x0.992 | level | 3 of 4 | - | - | x1.025 | x1.012 | x1.043 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16 | 15.577 | 16.957 | x1.089 | level | 1 of 4 | - | - | x1.089 | x1.000 | x0.918 |
| blake3-servil-mt / shared-two-caches / LentBatches / 64 | 13.552 | 13.888 | x1.025 | level | 1 of 4 | - | - | x1.025 | x1.000 | x1.284 |
| blake3-servil-mt / shared-two-caches / LentBatches / 256 | 13.652 | 13.566 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.775 |
| blake3-servil-mt / shared-two-caches / LentBatches / 1024 | 13.795 | 13.840 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.452 |
| blake3-servil-mt / shared-two-caches / LentBatches / 4096 | 14.448 | 14.316 | x0.991 | level | 3 of 4 | - | - | x0.992 | x1.000 | x0.960 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16384 | 7.650 | 7.835 | x1.024 | level | 1 of 4 | - | - | x1.027 | x1.004 | x1.012 |
| blake3-servil-mt / shared-two-caches / LentBatches / 65536 | 5.740 | 5.944 | x1.035 | level | 1 of 4 | - | - | x1.039 | x0.994 | x1.110 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / git objects | 0.104 | 0.101 | x0.974 | level | 2 of 4 | - | - | x0.975 | x1.002 | x0.970 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / Nix files | 0.104 | 0.105 | x1.013 | level | 2 of 4 | - | - | x1.012 | x1.001 | x0.944 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1024 | 0.261 | 0.259 | x0.994 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.978 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 4096 | 0.131 | 0.134 | x1.025 | level | 2 of 4 | - | - | x1.025 | x0.997 | x0.995 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 16384 | 0.146 | 0.140 | x0.961 | level | 3 of 4 | - | - | x0.960 | x1.008 | x0.984 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 | 0.178 | 0.181 | x1.019 | level | 1 of 4 | - | - | x1.019 | x1.024 | x0.993 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 262144 | 0.348 | 0.344 | x0.989 | level | 4 of 4 | - | - | x0.989 | x1.008 | x0.985 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 32 B | 0.354 | 0.350 | x0.989 | level | 4 of 4 | - | - | x0.989 | x0.984 | x1.044 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 32 B | 0.504 | 0.494 | x0.980 | level | 3 of 4 | - | - | x0.983 | x0.966 | x1.003 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 16 B | 0.521 | 0.520 | x0.998 | level | 3 of 4 | - | - | x0.995 | x1.017 | x1.087 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 48 B | 0.283 | 0.283 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.001 | x0.967 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 48 B | 0.430 | 0.435 | x1.014 | level | 0 of 4 | - | - | x1.013 | x1.037 | x1.019 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / saturated | 0.0918 | 0.0949 | x1.034 | level | 2 of 4 | - | - | x1.023 | x1.017 | x0.995 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 2 μs | 0.107 | 0.0980 | x0.920 | level | 4 of 4 | - | - | x0.959 | x1.008 | x1.051 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | - | - | x0.718 | x0.959 | x0.841 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 64 B | 1.274 | 1.278 | x1.003 | level | 2 of 4 | - | - | x1.004 | x1.002 | x2.270 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 1 KiB | 0.951 | 0.954 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.604 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 4 KiB | 0.328 | 0.328 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.320 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 64 B | 16.424 | 17.242 | x1.050 | level | 1 of 4 | - | - | x1.010 | x0.996 | x0.987 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.224 | 0.260 | x1.158 | level | 0 of 4 | - | - | x1.135 | x1.012 | x1.084 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 1 MiB | 0.0932 | 0.0919 | x0.986 | level | 3 of 4 | - | - | x0.975 | x1.007 | x1.049 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 64 B | 0.667 | 0.622 | x0.931 | level | 4 of 4 | - | - | x0.929 | x0.955 | x0.774 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 4 KiB | 0.0676 | 0.0753 | x1.114 | level | 0 of 4 | - | - | x1.053 | x0.955 | x0.836 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 1 MiB | 0.0164 | 0.0173 | x1.059 | level | 1 of 4 | - | - | x1.008 | x1.017 | x0.945 |
