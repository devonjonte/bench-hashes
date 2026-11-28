# Nightly drift check: e1966b498bc7 -> 89c1f8ec2af5

- Host: bench-zen3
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
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 171.156 | 175.114 | x1.023 | level | 12 of 64 | - | - | x1.010 | x1.007 | x1.116 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.896 | 0.938 | x1.047 | level | 0 of 64 | x1.047 | - | x1.048 | x1.011 | x1.289 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.869 | 0.891 | x1.025 | level | 0 of 64 | x1.025 | - | x1.025 | x1.011 | x1.504 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.839 | 0.836 | x0.996 | level | 47 of 64 | x0.996 | - | x0.996 | x1.012 | x1.127 |
| blake3-servil-mt / solo / LentBatches / 65536 | 4.738 | 4.774 | x1.008 | level | 24 of 64 | x1.007 | - | x1.011 | x1.004 | x0.963 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 5.822 | 5.610 | x0.964 | level | 37 of 64 | x1.009 | - | x0.962 | x0.980 | x0.984 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.120 | 0.103 | x0.859 | faster | 46 of 64 | x0.895 | - | x0.859 | x0.998 | x0.943 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 5.828 | 5.886 | x1.010 | level | 31 of 64 | - | - | x1.010 | x0.996 | x1.046 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 16.829 | 15.322 | x0.910 | faster | 60 of 64 | - | - | x0.913 | x0.984 | x0.967 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.213 | 0.217 | x1.018 | level | 22 of 64 | - | - | x1.041 | x0.992 | x1.041 |
| blake3-servil-mt / shared-two-caches / LentBatches / 65536 | 6.121 | 6.198 | x1.013 | level | 25 of 64 | - | - | x1.012 | x0.995 | x0.995 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 64 B | 18.941 | 17.934 | x0.947 | faster | 53 of 64 | - | - | x0.954 | x0.988 | x0.952 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.224 | 0.221 | x0.987 | level | 38 of 64 | - | - | x0.992 | x0.998 | x1.008 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 7.489 | 7.855 | x1.049 | level | 1 of 4 | - | - | x1.093 | x1.010 | x1.048 |
| blake3-servil-st / solo / OneMessage / 128 B | 4.262 | 4.708 | x1.105 | level | 1 of 4 | - | - | x1.082 | x1.008 | x1.043 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.521 | 2.753 | x1.092 | level | 0 of 4 | - | - | x1.105 | x1.005 | x1.025 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.853 | 1.948 | x1.051 | level | 1 of 4 | - | - | x1.049 | x1.003 | x1.029 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.355 | 1.422 | x1.050 | level | 0 of 4 | - | - | x1.064 | x1.002 | x1.029 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.394 | 1.413 | x1.014 | level | 1 of 4 | - | - | x1.011 | x0.999 | x1.012 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 0.937 | 0.950 | x1.013 | level | 2 of 4 | - | - | x1.020 | x1.002 | x1.034 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.137 | 1.112 | x0.977 | level | 2 of 4 | - | - | x1.008 | x1.002 | x1.012 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.824 | 0.829 | x1.006 | level | 2 of 4 | - | - | x1.016 | x1.001 | x1.035 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.947 | 0.973 | x1.027 | level | 0 of 4 | - | - | x1.035 | x1.001 | x1.029 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.600 | 0.616 | x1.028 | level | 1 of 4 | - | - | x1.021 | x1.001 | x1.016 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.842 | 0.684 | x0.813 | level | 3 of 4 | - | - | x1.004 | x1.001 | x1.014 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.538 | 0.555 | x1.032 | level | 0 of 4 | - | - | x1.026 | x1.001 | x1.014 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.442 | 0.442 | x1.000 | level | 2 of 4 | - | - | x0.996 | x1.001 | x1.052 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.379 | 0.370 | x0.975 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.009 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.338 | 0.328 | x0.971 | level | 3 of 4 | - | - | x0.984 | x1.000 | x1.018 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.312 | 0.306 | x0.979 | level | 3 of 4 | - | - | x0.986 | x1.000 | x0.983 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.306 | 0.298 | x0.972 | level | 4 of 4 | - | - | x0.978 | x1.000 | x0.996 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.297 | 0.292 | x0.981 | level | 4 of 4 | - | - | x0.986 | x1.000 | x1.013 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.286 | 0.287 | x1.003 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.019 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.285 | 0.285 | x0.999 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.020 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.298 | 0.297 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.999 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.305 | 0.303 | x0.993 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.997 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.296 | 0.295 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.000 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.312 | 0.311 | x0.996 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.000 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.301 | 0.300 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.956 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.301 | 0.300 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x0.953 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.298 | 0.298 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.946 |
| blake3-servil-st / solo / ManyMessages / 1 | 430.678 | 487.927 | x1.133 | level | 0 of 4 | - | - | x1.111 | x1.011 | x1.006 |
| blake3-servil-st / solo / ManyMessages / 2 | 277.759 | 291.416 | x1.049 | level | 2 of 4 | - | - | x1.054 | x1.003 | x0.976 |
| blake3-servil-st / solo / ManyMessages / 3 | 200.585 | 203.533 | x1.015 | level | 2 of 4 | - | - | x1.039 | x1.001 | x0.988 |
| blake3-servil-st / solo / ManyMessages / 4 | 156.934 | 152.154 | x0.970 | level | 3 of 4 | - | - | x1.028 | x1.000 | x1.004 |
| blake3-servil-st / solo / ManyMessages / 6 | 123.452 | 129.375 | x1.048 | level | 2 of 4 | - | - | x1.022 | x1.000 | x0.996 |
| blake3-servil-st / solo / ManyMessages / 8 | 109.969 | 101.978 | x0.927 | level | 3 of 4 | - | - | x0.957 | x1.000 | x0.994 |
| blake3-servil-st / solo / ManyMessages / 12 | 80.056 | 78.972 | x0.986 | level | 2 of 4 | - | - | x1.011 | x1.001 | x1.005 |
| blake3-servil-st / solo / ManyMessages / 16 | 65.173 | 59.564 | x0.914 | level | 2 of 4 | - | - | x0.978 | x1.000 | x0.992 |
| blake3-servil-st / solo / ManyMessages / 24 | 45.369 | 45.045 | x0.993 | level | 2 of 4 | - | - | x1.007 | x1.000 | x0.990 |
| blake3-servil-st / solo / ManyMessages / 32 | 38.129 | 37.354 | x0.980 | level | 2 of 4 | - | - | x0.992 | x1.000 | x0.998 |
| blake3-servil-st / solo / ManyMessages / 48 | 30.639 | 29.616 | x0.967 | level | 2 of 4 | - | - | x0.989 | x1.000 | x0.986 |
| blake3-servil-st / solo / ManyMessages / 64 | 27.331 | 26.212 | x0.959 | level | 2 of 4 | - | - | x0.972 | x1.000 | x0.969 |
| blake3-servil-st / solo / ManyMessages / 128 | 23.655 | 23.003 | x0.972 | level | 3 of 4 | - | - | x0.981 | x1.000 | x1.030 |
| blake3-servil-st / solo / ManyMessages / 256 | 21.367 | 20.838 | x0.975 | level | 2 of 4 | - | - | x0.976 | x1.000 | x1.002 |
| blake3-servil-st / solo / ManyMessages / 512 | 19.175 | 19.236 | x1.003 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.980 |
| blake3-servil-st / solo / ManyMessages / 1024 | 18.616 | 18.251 | x0.980 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.968 |
| blake3-servil-st / solo / ManyMessages / 2048 | 18.343 | 18.064 | x0.985 | level | 4 of 4 | - | - | x0.989 | x1.000 | x0.975 |
| blake3-servil-st / solo / ManyMessages / 4096 | 17.938 | 17.719 | x0.988 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.991 |
| blake3-servil-st / solo / ManyMessages / 8192 | 17.249 | 17.182 | x0.996 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.003 |
| blake3-servil-st / solo / ManyMessages / 16384 | 17.172 | 17.038 | x0.992 | level | 2 of 4 | - | - | x0.990 | x1.000 | x1.002 |
| blake3-servil-st / solo / ManyMessages / 32768 | 17.497 | 17.216 | x0.984 | level | 4 of 4 | - | - | x0.983 | x1.000 | x0.996 |
| blake3-servil-st / solo / ManyMessages / 65536 | 17.498 | 17.362 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.012 |
| blake3-servil-st / solo / ManyMessages / 131072 | 18.080 | 17.964 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.022 |
| blake3-servil-st / solo / ManyMessages / 262144 | 18.548 | 18.407 | x0.992 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.010 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1810.113 | 1830.698 | x1.011 | level | 1 of 4 | - | - | x1.016 | x1.001 | x1.050 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 1237.598 | 1205.141 | x0.974 | level | 3 of 4 | - | - | x0.991 | x0.998 | x0.962 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 1179.025 | 1169.152 | x0.992 | level | 3 of 4 | - | - | x0.994 | x0.998 | x0.952 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 1146.365 | 1136.472 | x0.991 | level | 2 of 4 | - | - | x0.988 | x0.998 | x1.001 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 5.403 | 5.417 | x1.003 | level | 2 of 4 | - | - | x1.007 | x1.003 | x1.192 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 3.724 | 3.908 | x1.049 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.026 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 2.822 | 2.834 | x1.004 | level | 2 of 4 | - | - | x1.014 | x1.000 | x1.493 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 2.407 | 2.555 | x1.061 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.292 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 2.190 | 2.194 | x1.002 | level | 2 of 4 | - | - | x0.997 | x1.001 | x1.208 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.732 | 1.727 | x0.997 | level | 2 of 4 | - | - | x1.002 | x0.997 | x1.377 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 1.253 | 1.304 | x1.041 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.410 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 1.437 | 1.408 | x0.980 | level | 2 of 4 | - | - | x1.002 | x1.001 | x1.177 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 1.024 | 1.054 | x1.030 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.145 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 1.086 | 1.133 | x1.043 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.389 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.760 | 0.765 | x1.007 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.256 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.905 | 0.913 | x1.009 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.986 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.600 | 0.600 | x1.000 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.415 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.522 | 0.536 | x1.027 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.990 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.511 | 0.498 | x0.975 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.097 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.484 | 0.483 | x0.998 | level | 3 of 4 | - | - | x0.982 | x1.000 | x1.009 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.465 | 0.478 | x1.029 | level | 1 of 4 | - | - | x0.993 | x1.000 | x0.969 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.486 | 0.467 | x0.961 | level | 3 of 4 | - | - | x0.982 | x1.000 | x0.976 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.482 | 0.472 | x0.979 | level | 3 of 4 | - | - | x0.981 | x1.000 | x0.931 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.482 | 0.478 | x0.990 | level | 1 of 4 | - | - | x0.988 | x1.000 | x0.984 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.490 | 0.494 | x1.007 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.989 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.496 | 0.499 | x1.006 | level | 1 of 4 | - | - | x0.994 | x1.000 | x0.991 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.463 | 0.474 | x1.025 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.991 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.421 | 0.429 | x1.018 | level | 0 of 4 | - | - | x0.996 | x1.000 | x0.978 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.332 | 0.327 | x0.986 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.997 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.298 | 0.296 | x0.993 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.953 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.300 | 0.299 | x0.997 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.955 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.300 | 0.299 | x0.997 | level | 2 of 4 | - | - | x0.996 | x1.000 | x0.949 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 390.708 | 390.854 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.007 | x1.188 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 204.205 | 197.946 | x0.969 | level | 2 of 4 | - | - | x0.983 | x0.995 | x1.163 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 172.502 | 172.382 | x0.999 | level | 1 of 4 | - | - | x0.992 | x0.996 | x1.066 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 112.636 | 108.197 | x0.961 | level | 3 of 4 | - | - | x0.973 | x0.996 | x0.800 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 100.559 | 94.321 | x0.938 | level | 4 of 4 | - | - | x0.979 | x0.996 | x0.937 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 68.646 | 66.934 | x0.975 | level | 3 of 4 | - | - | x0.989 | x0.996 | x1.201 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 61.053 | 59.244 | x0.970 | level | 3 of 4 | - | - | x0.973 | x0.997 | x0.813 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 52.311 | 52.890 | x1.011 | level | 2 of 4 | - | - | x0.988 | x0.998 | x1.429 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 44.007 | 44.839 | x1.019 | level | 2 of 4 | - | - | x0.986 | x0.998 | x1.195 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 40.358 | 40.974 | x1.015 | level | 2 of 4 | - | - | x0.989 | x0.999 | x1.522 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 37.046 | 35.276 | x0.952 | level | 4 of 4 | - | - | x0.992 | x1.000 | x1.008 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 34.925 | 34.383 | x0.984 | level | 3 of 4 | - | - | x0.989 | x1.000 | x1.061 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 31.507 | 31.657 | x1.005 | level | 2 of 4 | - | - | x0.987 | x1.000 | x1.131 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 31.401 | 29.632 | x0.944 | level | 3 of 4 | - | - | x0.993 | x1.000 | x0.941 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 28.785 | 29.466 | x1.024 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.192 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 29.002 | 28.740 | x0.991 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.167 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 29.324 | 29.237 | x0.997 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.025 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 28.637 | 29.601 | x1.034 | level | 1 of 4 | - | - | x0.993 | x1.000 | x1.000 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 30.529 | 29.963 | x0.981 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.054 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 30.382 | 29.726 | x0.978 | level | 3 of 4 | - | - | x0.993 | x1.000 | x1.030 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 31.689 | 30.305 | x0.956 | level | 4 of 4 | - | - | x0.993 | x1.000 | x1.013 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 26.734 | 27.333 | x1.022 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.045 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 21.142 | 21.147 | x1.000 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.002 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 18.044 | 18.017 | x0.998 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.028 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 2.448 | 2.467 | x1.008 | level | 1 of 4 | - | - | x1.002 | x1.002 | x1.065 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 1.705 | 1.715 | x1.006 | level | 1 of 4 | - | - | x1.004 | x1.001 | x1.304 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.307 | 1.322 | x1.011 | level | 0 of 4 | - | - | x1.009 | x1.000 | x1.683 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.128 | 1.147 | x1.018 | level | 0 of 4 | - | - | x1.004 | x1.001 | x1.439 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.027 | 1.033 | x1.006 | level | 0 of 4 | - | - | x1.003 | x1.001 | x1.005 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 0.804 | 0.806 | x1.002 | level | 1 of 4 | - | - | x1.001 | x0.997 | x1.006 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.572 | 0.582 | x1.017 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.217 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.653 | 0.654 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.001 | x1.252 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.481 | 0.482 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.000 | x0.898 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.504 | 0.502 | x0.996 | level | 1 of 4 | - | - | x1.008 | x1.000 | x2.446 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.354 | 0.355 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.970 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.426 | 0.427 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.001 | x1.257 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.269 | 0.271 | x1.005 | level | 0 of 4 | - | - | x1.005 | x1.000 | x1.737 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.245 | 0.245 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.700 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.233 | 0.233 | x1.000 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.725 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.222 | 0.222 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.362 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.218 | 0.218 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.211 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.219 | 0.218 | x0.996 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.174 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.225 | 0.225 | x1.002 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.025 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.232 | 0.231 | x0.992 | level | 3 of 4 | - | - | x0.992 | x1.000 | x1.029 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.235 | 0.234 | x0.995 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.036 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.237 | 0.237 | x1.000 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.976 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.238 | 0.237 | x0.994 | level | 4 of 4 | - | - | x0.994 | x1.000 | x0.995 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.239 | 0.238 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x0.999 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.246 | 0.245 | x0.996 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.995 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.294 | 0.292 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.959 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.295 | 0.295 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.954 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.298 | 0.297 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.947 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 176.099 | 174.818 | x0.993 | level | 1 of 4 | - | - | x0.991 | x1.009 | x0.753 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 90.970 | 90.779 | x0.998 | level | 2 of 4 | - | - | x0.984 | x0.995 | x1.087 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 80.663 | 77.603 | x0.962 | level | 2 of 4 | - | - | x0.988 | x0.996 | x0.901 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 49.760 | 48.288 | x0.970 | level | 2 of 4 | - | - | x0.981 | x0.996 | x0.872 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 44.553 | 42.615 | x0.956 | level | 4 of 4 | - | - | x0.978 | x0.996 | x0.815 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 31.127 | 30.637 | x0.984 | level | 2 of 4 | - | - | x0.988 | x0.996 | x1.166 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 27.914 | 27.153 | x0.973 | level | 3 of 4 | - | - | x0.979 | x0.997 | x0.667 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 23.779 | 23.399 | x0.984 | level | 2 of 4 | - | - | x0.988 | x0.997 | x1.198 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 20.318 | 20.186 | x0.994 | level | 2 of 4 | - | - | x0.994 | x0.998 | x1.133 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 18.593 | 19.288 | x1.037 | level | 1 of 4 | - | - | x0.997 | x0.999 | x1.567 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 16.852 | 17.571 | x1.043 | level | 0 of 4 | - | - | x0.999 | x0.999 | x1.530 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 15.989 | 15.973 | x0.999 | level | 2 of 4 | - | - | x0.999 | x0.999 | x1.223 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 14.576 | 14.585 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.851 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 14.145 | 14.171 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.334 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 13.566 | 13.865 | x1.022 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.791 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 13.406 | 13.594 | x1.014 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.359 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 13.964 | 13.601 | x0.974 | level | 1 of 4 | - | - | x0.995 | x1.000 | x1.069 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 14.259 | 14.203 | x0.996 | level | 3 of 4 | - | - | x0.992 | x1.000 | x0.991 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 14.359 | 14.336 | x0.998 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.001 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 14.689 | 14.562 | x0.991 | level | 2 of 4 | - | - | x0.993 | x1.000 | x1.030 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 14.811 | 14.856 | x1.003 | level | 3 of 4 | - | - | x1.004 | x1.000 | x1.059 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 15.113 | 14.923 | x0.987 | level | 4 of 4 | - | - | x0.988 | x1.000 | x1.016 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 15.122 | 15.103 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.992 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 15.860 | 15.867 | x1.000 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.043 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.887 | 0.933 | x1.052 | level | 0 of 4 | x1.051 | - | x1.052 | x1.011 | x0.780 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 0.907 | 0.921 | x1.015 | level | 0 of 4 | x1.015 | - | x1.015 | x1.006 | x0.870 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 0.914 | 0.923 | x1.009 | level | 0 of 4 | x1.009 | - | x1.009 | x1.003 | x0.870 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 0.929 | 0.931 | x1.003 | level | 0 of 4 | x1.003 | - | x1.003 | x1.002 | x0.804 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 0.925 | 0.925 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.001 | x0.978 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.315 | 0.317 | x1.006 | level | 2 of 4 | x1.006 | - | x1.006 | x1.000 | x1.680 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.215 | 0.215 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.385 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.216 | 0.215 | x0.994 | level | 2 of 4 | x0.994 | - | x0.994 | x1.000 | x0.795 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.218 | 0.217 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x1.000 | x1.205 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.220 | 0.218 | x0.993 | level | 2 of 4 | x0.993 | - | x0.994 | x1.000 | x1.049 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.219 | 0.218 | x0.994 | level | 3 of 4 | x0.994 | - | x0.994 | x1.000 | x0.863 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.221 | 0.219 | x0.993 | level | 3 of 4 | x0.993 | - | x0.993 | x1.000 | x1.004 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.253 | 0.253 | x1.002 | level | 2 of 4 | x1.002 | - | x1.001 | x1.000 | x1.123 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 16.416 | 15.030 | x0.916 | level | 4 of 4 | x0.916 | - | x0.916 | x0.999 | x1.045 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 13.766 | 13.544 | x0.984 | level | 4 of 4 | x0.984 | - | x0.982 | x1.000 | x1.138 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 13.716 | 13.583 | x0.990 | level | 4 of 4 | x0.990 | - | x0.990 | x1.000 | x1.173 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 13.851 | 13.768 | x0.994 | level | 2 of 4 | x0.994 | - | x0.994 | x1.000 | x0.944 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 14.391 | 14.372 | x0.999 | level | 2 of 4 | x0.998 | - | x0.999 | x1.000 | x1.007 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 14.987 | 14.765 | x0.985 | level | 2 of 4 | x0.985 | - | x0.986 | x1.000 | x1.011 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 15.067 | 15.069 | x1.000 | level | 3 of 4 | x1.000 | - | x1.001 | x1.000 | x0.977 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.887 | 0.933 | x1.052 | level | 0 of 4 | x1.051 | - | x1.052 | x1.011 | x0.780 |
| blake3-servil-st / solo / LentMessages / 128 B | 0.907 | 0.921 | x1.015 | level | 0 of 4 | x1.015 | - | x1.015 | x1.006 | x0.870 |
| blake3-servil-st / solo / LentMessages / 256 B | 0.914 | 0.923 | x1.009 | level | 0 of 4 | x1.009 | - | x1.009 | x1.003 | x0.870 |
| blake3-servil-st / solo / LentMessages / 512 B | 0.929 | 0.931 | x1.003 | level | 0 of 4 | x1.003 | - | x1.003 | x1.002 | x0.804 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 0.925 | 0.925 | x1.000 | level | 1 of 4 | x1.000 | - | x1.000 | x1.001 | x0.978 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.315 | 0.317 | x1.006 | level | 2 of 4 | x1.006 | - | x1.006 | x1.000 | x1.680 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.215 | 0.215 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x0.385 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.216 | 0.215 | x0.994 | level | 2 of 4 | x0.994 | - | x0.994 | x1.000 | x0.795 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.219 | 0.218 | x0.996 | level | 2 of 4 | x0.996 | - | x0.996 | x1.000 | x1.009 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.230 | 0.229 | x0.992 | level | 2 of 4 | x0.992 | - | x0.995 | x1.000 | x1.001 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.235 | 0.232 | x0.989 | level | 3 of 4 | x0.989 | - | x0.990 | x1.000 | x1.039 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.260 | 0.255 | x0.982 | level | 4 of 4 | x0.982 | - | x0.984 | x1.000 | x0.926 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.298 | 0.296 | x0.993 | level | 2 of 4 | x0.993 | - | x0.994 | x1.000 | x0.942 |
| blake3-servil-st / solo / Interleaved / 256 | 0.261 | 0.259 | x0.995 | level | 2 of 4 | x0.995 | - | x0.996 | x0.995 | x0.987 |
| blake3-servil-st / solo / Collection / git objects | 0.248 | 0.246 | x0.989 | level | 3 of 4 | x0.989 | - | x0.989 | x1.000 | x0.989 |
| blake3-servil-st / solo / Collection / Nix files | 0.234 | 0.231 | x0.989 | level | 3 of 4 | x0.989 | - | x0.989 | x1.000 | x0.950 |
| blake3-servil-st / solo / LentBatches / 16 | 16.416 | 15.030 | x0.916 | level | 4 of 4 | x0.916 | - | x0.916 | x0.999 | x1.045 |
| blake3-servil-st / solo / LentBatches / 64 | 13.766 | 13.544 | x0.984 | level | 4 of 4 | x0.984 | - | x0.982 | x1.000 | x1.138 |
| blake3-servil-st / solo / LentBatches / 256 | 13.716 | 13.583 | x0.990 | level | 4 of 4 | x0.990 | - | x0.990 | x1.000 | x1.173 |
| blake3-servil-st / solo / LentBatches / 1024 | 13.851 | 13.768 | x0.994 | level | 2 of 4 | x0.994 | - | x0.994 | x1.000 | x0.944 |
| blake3-servil-st / solo / LentBatches / 4096 | 14.391 | 14.372 | x0.999 | level | 2 of 4 | x0.998 | - | x0.999 | x1.000 | x1.007 |
| blake3-servil-st / solo / LentBatches / 16384 | 14.987 | 14.765 | x0.985 | level | 2 of 4 | x0.985 | - | x0.986 | x1.000 | x1.011 |
| blake3-servil-st / solo / LentBatches / 65536 | 15.067 | 15.069 | x1.000 | level | 3 of 4 | x1.000 | - | x1.001 | x1.000 | x0.977 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.271 | 0.269 | x0.992 | level | 3 of 4 | x0.992 | - | x0.993 | x1.000 | x0.956 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.276 | 0.274 | x0.992 | level | 4 of 4 | x0.993 | - | x0.993 | x1.000 | x1.072 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.260 | 0.261 | x1.004 | level | 2 of 4 | x1.004 | - | x1.004 | x1.000 | x1.075 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.270 | 0.270 | x1.000 | level | 2 of 4 | x1.001 | - | x1.000 | x1.000 | x1.182 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.272 | 0.272 | x0.999 | level | 3 of 4 | x0.999 | - | x0.998 | x1.000 | x1.082 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.304 | 0.302 | x0.993 | level | 3 of 4 | x0.993 | - | x0.993 | x1.000 | x1.054 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.545 | 0.548 | x1.005 | level | 2 of 4 | x1.004 | - | x1.004 | x1.000 | x1.022 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.838 | 0.834 | x0.995 | level | 2 of 4 | x0.995 | - | x0.995 | x1.000 | x1.000 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 1.098 | 1.100 | x1.002 | level | 1 of 4 | x1.002 | - | x1.002 | x1.000 | x1.003 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 1.676 | 1.671 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x1.020 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.573 | 0.572 | x0.997 | level | 3 of 4 | x0.997 | - | x0.998 | x1.000 | x1.093 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.839 | 0.836 | x0.997 | level | 3 of 4 | x0.997 | - | x0.998 | x1.000 | x1.004 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.481 | 0.481 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.994 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.527 | 0.527 | x1.000 | level | 2 of 4 | - | - | x1.005 | x0.995 | x0.978 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.709 | 0.703 | x0.993 | level | 2 of 4 | - | - | x0.979 | x0.988 | x0.975 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.842 | 0.825 | x0.979 | level | 3 of 4 | - | - | x1.003 | x0.995 | x0.982 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.391 | 0.394 | x1.008 | level | 1 of 4 | - | - | x1.011 | x1.016 | x0.995 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.430 | 0.435 | x1.013 | level | 0 of 4 | - | - | x1.013 | x0.995 | x0.985 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.229 | 0.227 | x0.993 | level | 3 of 4 | x0.993 | - | x0.994 | x1.000 | x1.020 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.230 | 0.229 | x0.995 | level | 3 of 4 | x0.995 | - | x0.994 | x1.000 | x1.019 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 1 of 4 | x0.984 | - | x0.968 | x1.000 | x1.102 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 7.283 | 7.864 | x1.080 | level | 0 of 4 | - | - | x1.070 | x1.007 | x1.062 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.522 | 1.553 | x1.020 | level | 1 of 4 | - | - | x1.028 | x1.001 | x1.027 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.745 | 0.723 | x0.970 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.035 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 1.168 | 1.166 | x0.999 | level | 2 of 4 | x0.998 | - | x0.999 | x1.008 | x0.726 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 0.952 | 0.954 | x1.001 | level | 1 of 4 | x1.001 | - | x1.002 | x1.001 | x0.810 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.329 | 0.330 | x1.004 | level | 2 of 4 | x1.003 | - | x1.000 | x1.000 | x2.353 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.868 | 0.894 | x1.030 | level | 0 of 4 | x1.030 | - | x1.029 | x1.011 | x0.716 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.317 | 0.316 | x0.997 | level | 2 of 4 | x0.997 | - | x0.997 | x1.000 | x0.869 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.220 | 0.218 | x0.993 | level | 3 of 4 | x0.993 | - | x0.995 | x1.000 | x1.006 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.839 | 0.833 | x0.993 | level | 4 of 4 | x0.992 | - | x0.993 | x1.012 | x0.900 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.307 | 0.307 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.000 | x1.291 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.203 | 0.203 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.000 | x0.959 |
| blake3-servil-mt / solo / OneMessage / 64 B | 7.931 | 8.758 | x1.104 | level | 2 of 4 | - | - | x1.106 | x1.009 | x0.989 |
| blake3-servil-mt / solo / OneMessage / 128 B | 4.366 | 4.785 | x1.096 | level | 0 of 4 | - | - | x1.095 | x1.007 | x1.009 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.660 | 2.875 | x1.081 | level | 0 of 4 | - | - | x1.096 | x1.006 | x1.007 |
| blake3-servil-mt / solo / OneMessage / 512 B | 1.871 | 1.956 | x1.045 | level | 1 of 4 | - | - | x1.067 | x1.003 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.400 | 1.447 | x1.034 | level | 0 of 4 | - | - | x1.050 | x1.003 | x1.014 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.423 | 1.478 | x1.038 | level | 1 of 4 | - | - | x1.035 | x0.999 | x1.010 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 0.971 | 0.976 | x1.005 | level | 2 of 4 | - | - | x1.021 | x1.002 | x1.023 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.109 | 1.161 | x1.047 | level | 0 of 4 | - | - | x1.029 | x1.003 | x1.035 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.847 | 0.830 | x0.980 | level | 2 of 4 | - | - | x0.994 | x1.001 | x1.018 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.949 | 0.957 | x1.008 | level | 2 of 4 | - | - | x1.019 | x1.001 | x1.013 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.606 | 0.619 | x1.022 | level | 1 of 4 | - | - | x1.029 | x1.001 | x1.024 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.705 | 0.699 | x0.991 | level | 2 of 4 | - | - | x1.023 | x1.002 | x1.023 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.551 | 0.539 | x0.977 | level | 3 of 4 | - | - | x1.001 | x1.001 | x1.022 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.448 | 0.436 | x0.973 | level | 3 of 4 | - | - | x1.007 | x1.001 | x1.025 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.377 | 0.371 | x0.983 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.027 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.339 | 0.337 | x0.993 | level | 3 of 4 | - | - | x0.992 | x1.000 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.315 | 0.312 | x0.992 | level | 3 of 4 | - | - | x0.985 | x1.000 | x1.011 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.308 | 0.300 | x0.975 | level | 3 of 4 | - | - | x0.979 | x1.000 | x0.998 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.299 | 0.293 | x0.983 | level | 2 of 4 | - | - | x0.978 | x1.000 | x1.024 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.173 | 0.199 | x1.150 | level | 0 of 4 | - | - | x1.194 | x1.082 | x0.975 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.137 | 0.144 | x1.051 | level | 3 of 4 | - | - | x1.068 | x0.985 | x1.018 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.155 | 0.162 | x1.041 | level | 0 of 4 | - | - | x1.049 | x1.011 | x1.030 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.155 | 0.155 | x0.999 | level | 2 of 4 | - | - | x1.002 | x1.008 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.120 | 0.118 | x0.987 | level | 3 of 4 | - | - | x0.990 | x0.992 | x1.022 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.151 | 0.150 | x0.991 | level | 3 of 4 | - | - | x0.989 | x0.999 | x1.005 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0812 | 0.0811 | x0.999 | level | 2 of 4 | - | - | x0.998 | x0.995 | x0.995 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0839 | 0.0836 | x0.997 | level | 3 of 4 | - | - | x0.997 | x0.994 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0768 | 0.0766 | x0.996 | level | 3 of 4 | - | - | x0.997 | x1.003 | x0.966 |
| blake3-servil-mt / solo / ManyMessages / 1 | 487.902 | 479.995 | x0.984 | level | 1 of 4 | - | - | x1.035 | x1.011 | x1.018 |
| blake3-servil-mt / solo / ManyMessages / 2 | 286.901 | 280.665 | x0.978 | level | 3 of 4 | - | - | x1.019 | x1.003 | x0.983 |
| blake3-servil-mt / solo / ManyMessages / 3 | 210.666 | 209.442 | x0.994 | level | 2 of 4 | - | - | x1.024 | x1.000 | x1.000 |
| blake3-servil-mt / solo / ManyMessages / 4 | 161.689 | 157.638 | x0.975 | level | 2 of 4 | - | - | x0.992 | x1.001 | x0.999 |
| blake3-servil-mt / solo / ManyMessages / 6 | 128.563 | 126.285 | x0.982 | level | 2 of 4 | - | - | x1.004 | x1.001 | x0.983 |
| blake3-servil-mt / solo / ManyMessages / 8 | 115.213 | 103.036 | x0.894 | level | 4 of 4 | - | - | x0.937 | x1.001 | x0.996 |
| blake3-servil-mt / solo / ManyMessages / 12 | 86.672 | 77.351 | x0.892 | level | 4 of 4 | - | - | x0.937 | x0.999 | x1.002 |
| blake3-servil-mt / solo / ManyMessages / 16 | 65.340 | 61.373 | x0.939 | level | 3 of 4 | - | - | x0.945 | x0.998 | x0.988 |
| blake3-servil-mt / solo / ManyMessages / 24 | 47.833 | 46.755 | x0.977 | level | 3 of 4 | - | - | x0.968 | x1.000 | x0.991 |
| blake3-servil-mt / solo / ManyMessages / 32 | 38.898 | 37.646 | x0.968 | level | 2 of 4 | - | - | x0.991 | x1.001 | x1.006 |
| blake3-servil-mt / solo / ManyMessages / 48 | 32.079 | 30.147 | x0.940 | level | 4 of 4 | - | - | x0.951 | x1.000 | x0.991 |
| blake3-servil-mt / solo / ManyMessages / 64 | 28.910 | 26.877 | x0.930 | level | 3 of 4 | - | - | x0.952 | x1.000 | x0.985 |
| blake3-servil-mt / solo / ManyMessages / 128 | 24.136 | 23.080 | x0.956 | level | 4 of 4 | - | - | x0.967 | x1.000 | x1.055 |
| blake3-servil-mt / solo / ManyMessages / 256 | 21.639 | 20.649 | x0.954 | level | 4 of 4 | - | - | x0.982 | x1.000 | x0.973 |
| blake3-servil-mt / solo / ManyMessages / 512 | 19.180 | 19.090 | x0.995 | level | 1 of 4 | - | - | x0.989 | x1.000 | x1.007 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 18.702 | 18.339 | x0.981 | level | 4 of 4 | - | - | x0.991 | x1.000 | x0.976 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 18.194 | 18.165 | x0.998 | level | 2 of 4 | - | - | x0.993 | x1.000 | x0.973 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 18.024 | 17.838 | x0.990 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.015 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 9.934 | 9.878 | x0.994 | level | 2 of 4 | - | - | x1.006 | x1.064 | x0.998 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 9.370 | 8.419 | x0.898 | level | 4 of 4 | - | - | x0.896 | x1.083 | x0.961 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 9.039 | 7.988 | x0.884 | level | 4 of 4 | - | - | x0.879 | x1.163 | x0.907 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 7.631 | 7.758 | x1.017 | level | 3 of 4 | - | - | x1.020 | x0.961 | x1.059 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 9.869 | 9.718 | x0.985 | level | 3 of 4 | - | - | x0.985 | x1.029 | x0.986 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 10.183 | 10.151 | x0.997 | level | 1 of 4 | - | - | x0.997 | x0.987 | x1.009 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1785.095 | 1811.022 | x1.015 | level | 2 of 4 | - | - | x1.018 | x1.001 | x1.063 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 1229.005 | 1209.005 | x0.984 | level | 4 of 4 | - | - | x0.986 | x0.998 | x0.938 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 1175.534 | 1165.096 | x0.991 | level | 4 of 4 | - | - | x0.992 | x0.998 | x0.957 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 664.246 | 594.165 | x0.894 | level | 4 of 4 | - | - | x0.889 | x1.088 | x0.986 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 5.449 | 5.512 | x1.012 | level | 2 of 4 | - | - | x1.013 | x1.004 | x1.423 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 3.719 | 3.735 | x1.004 | level | 2 of 4 | - | - | x1.009 | x1.000 | x1.265 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 2.826 | 2.889 | x1.022 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.368 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 2.586 | 2.458 | x0.950 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.482 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 2.238 | 2.270 | x1.014 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.398 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.779 | 1.742 | x0.979 | level | 3 of 4 | - | - | x0.997 | x0.998 | x0.997 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 1.247 | 1.299 | x1.042 | level | 2 of 4 | - | - | x1.005 | x1.000 | x0.904 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 1.465 | 1.414 | x0.965 | level | 4 of 4 | - | - | x0.998 | x1.001 | x1.009 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 1.032 | 1.030 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.828 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 1.086 | 1.130 | x1.040 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.615 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.760 | 0.806 | x1.060 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.208 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.915 | 0.926 | x1.012 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.321 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.608 | 0.608 | x1.001 | level | 2 of 4 | - | - | x1.009 | x1.000 | x1.468 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.532 | 0.536 | x1.007 | level | 2 of 4 | - | - | x1.010 | x1.000 | x1.437 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.499 | 0.496 | x0.995 | level | 3 of 4 | - | - | x1.004 | x1.000 | x1.158 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.474 | 0.472 | x0.995 | level | 2 of 4 | - | - | x0.976 | x1.000 | x1.015 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.463 | 0.463 | x1.000 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.035 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.478 | 0.458 | x0.958 | level | 2 of 4 | - | - | x0.971 | x1.000 | x1.000 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.486 | 0.473 | x0.973 | level | 3 of 4 | - | - | x0.975 | x1.000 | x0.981 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.232 | 0.246 | x1.059 | level | 1 of 4 | - | - | x1.082 | x1.035 | x0.995 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.192 | 0.195 | x1.018 | level | 2 of 4 | - | - | x1.048 | x0.966 | x1.055 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.206 | 0.212 | x1.027 | level | 0 of 4 | - | - | x1.030 | x0.995 | x1.017 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.202 | 0.196 | x0.973 | level | 4 of 4 | - | - | x1.012 | x1.007 | x0.998 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.203 | 0.202 | x0.996 | level | 4 of 4 | - | - | x1.034 | x1.006 | x1.016 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.174 | 0.172 | x0.990 | level | 4 of 4 | - | - | x0.998 | x1.006 | x1.010 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0745 | 0.0752 | x1.010 | level | 1 of 4 | - | - | x0.990 | x1.009 | x1.006 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0752 | 0.0741 | x0.986 | level | 3 of 4 | - | - | x0.996 | x0.987 | x1.001 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0746 | 0.0744 | x0.997 | level | 3 of 4 | - | - | x0.999 | x0.996 | x0.966 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 410.535 | 396.270 | x0.965 | level | 2 of 4 | - | - | x0.988 | x1.006 | x1.017 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 207.176 | 197.442 | x0.953 | level | 3 of 4 | - | - | x0.975 | x0.996 | x1.218 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 174.855 | 175.065 | x1.001 | level | 3 of 4 | - | - | x0.971 | x0.996 | x0.882 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 118.569 | 110.561 | x0.932 | level | 2 of 4 | - | - | x0.979 | x0.996 | x0.810 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 96.560 | 93.364 | x0.967 | level | 3 of 4 | - | - | x0.988 | x0.996 | x1.098 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 69.447 | 67.583 | x0.973 | level | 2 of 4 | - | - | x0.977 | x0.996 | x1.136 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 62.627 | 59.126 | x0.944 | level | 4 of 4 | - | - | x0.977 | x0.998 | x0.830 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 53.039 | 51.573 | x0.972 | level | 2 of 4 | - | - | x0.974 | x0.998 | x1.165 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 46.660 | 43.849 | x0.940 | level | 3 of 4 | - | - | x0.968 | x0.999 | x0.895 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 42.439 | 40.821 | x0.962 | level | 3 of 4 | - | - | x0.983 | x0.999 | x0.988 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 36.026 | 36.770 | x1.021 | level | 2 of 4 | - | - | x1.000 | x1.000 | x0.981 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 34.713 | 33.603 | x0.968 | level | 2 of 4 | - | - | x0.992 | x1.000 | x0.905 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 31.168 | 30.971 | x0.994 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.164 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 30.370 | 29.666 | x0.977 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.112 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 28.507 | 28.639 | x1.005 | level | 1 of 4 | - | - | x0.999 | x1.000 | x1.322 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 28.810 | 29.228 | x1.014 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.074 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 29.425 | 29.606 | x1.006 | level | 1 of 4 | - | - | x0.993 | x1.000 | x1.013 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 29.644 | 29.073 | x0.981 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.972 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 13.551 | 12.800 | x0.945 | level | 4 of 4 | - | - | x0.997 | x1.072 | x1.038 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 11.880 | 12.336 | x1.038 | level | 0 of 4 | - | - | x0.992 | x1.014 | x1.004 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 11.561 | 10.724 | x0.928 | level | 2 of 4 | - | - | x0.913 | x1.113 | x0.904 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 10.048 | 10.837 | x1.078 | level | 1 of 4 | - | - | x1.054 | x0.938 | x1.141 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 11.168 | 11.129 | x0.997 | level | 2 of 4 | - | - | x0.992 | x0.987 | x1.008 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 9.400 | 9.475 | x1.008 | level | 3 of 4 | - | - | x1.008 | x0.977 | x1.021 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 2.477 | 2.600 | x1.050 | level | 0 of 4 | - | - | x1.006 | x1.002 | x1.178 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 1.715 | 1.766 | x1.030 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.025 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.313 | 1.327 | x1.010 | level | 0 of 4 | - | - | x1.007 | x1.000 | x1.347 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.151 | 1.152 | x1.000 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.086 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.030 | 1.040 | x1.009 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.157 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 0.805 | 0.808 | x1.003 | level | 1 of 4 | - | - | x1.003 | x0.997 | x0.934 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.575 | 0.584 | x1.016 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.259 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.655 | 0.656 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.001 | x1.388 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.481 | 0.484 | x1.005 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.860 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.504 | 0.504 | x1.000 | level | 1 of 4 | - | - | x1.009 | x1.000 | x2.503 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.354 | 0.356 | x1.005 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.149 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.428 | 0.429 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.001 | x0.947 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.325 | 0.271 | x0.835 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.646 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.246 | 0.246 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.448 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.231 | 0.231 | x1.000 | level | 3 of 4 | - | - | x1.003 | x1.000 | x1.488 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.224 | 0.224 | x0.999 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.284 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.219 | 0.219 | x1.001 | level | 1 of 4 | - | - | x1.000 | x1.000 | x1.257 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.220 | 0.218 | x0.992 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.191 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.226 | 0.224 | x0.992 | level | 3 of 4 | - | - | x0.990 | x1.000 | x1.053 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.118 | 0.147 | x1.245 | level | 1 of 4 | - | - | x1.275 | x1.046 | x1.051 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0898 | 0.0999 | x1.112 | level | 2 of 4 | - | - | x1.128 | x0.979 | x1.044 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.115 | 0.115 | x0.995 | level | 3 of 4 | - | - | x0.998 | x0.977 | x1.003 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.110 | 0.113 | x1.026 | level | 0 of 4 | - | - | x1.028 | x0.997 | x1.017 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.107 | 0.110 | x1.029 | level | 1 of 4 | - | - | x1.031 | x0.990 | x1.037 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.115 | 0.115 | x0.996 | level | 2 of 4 | - | - | x0.993 | x0.999 | x1.005 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0615 | 0.0611 | x0.994 | level | 4 of 4 | - | - | x0.994 | x1.001 | x0.999 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0687 | 0.0684 | x0.995 | level | 3 of 4 | - | - | x0.995 | x0.994 | x1.002 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0696 | 0.0691 | x0.992 | level | 4 of 4 | - | - | x0.992 | x0.996 | x0.965 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 176.835 | 175.779 | x0.994 | level | 1 of 4 | - | - | x0.991 | x1.009 | x1.014 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 92.124 | 91.103 | x0.989 | level | 2 of 4 | - | - | x0.979 | x0.995 | x1.166 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 79.537 | 77.494 | x0.974 | level | 3 of 4 | - | - | x0.984 | x0.995 | x1.175 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 50.887 | 48.905 | x0.961 | level | 3 of 4 | - | - | x0.974 | x0.996 | x0.811 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 44.310 | 42.774 | x0.965 | level | 4 of 4 | - | - | x0.977 | x0.996 | x0.815 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 31.405 | 30.847 | x0.982 | level | 2 of 4 | - | - | x0.987 | x0.996 | x2.162 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 28.017 | 27.266 | x0.973 | level | 3 of 4 | - | - | x0.981 | x0.998 | x0.637 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 23.841 | 23.536 | x0.987 | level | 2 of 4 | - | - | x0.990 | x0.997 | x1.127 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 20.429 | 20.203 | x0.989 | level | 2 of 4 | - | - | x0.991 | x0.998 | x0.954 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 18.640 | 18.553 | x0.995 | level | 2 of 4 | - | - | x0.996 | x0.999 | x1.478 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 16.867 | 16.855 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.120 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 16.047 | 16.005 | x0.997 | level | 2 of 4 | - | - | x1.001 | x0.999 | x1.970 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 14.608 | 14.621 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.865 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 14.132 | 13.954 | x0.987 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.590 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 13.569 | 13.544 | x0.998 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.818 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 13.625 | 13.413 | x0.984 | level | 4 of 4 | - | - | x0.999 | x1.000 | x1.321 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 13.600 | 13.610 | x1.001 | level | 1 of 4 | - | - | x0.998 | x1.000 | x1.067 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 14.178 | 14.107 | x0.995 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.023 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 6.832 | 6.810 | x0.997 | level | 3 of 4 | - | - | x0.992 | x1.013 | x1.018 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 6.819 | 6.271 | x0.920 | level | 2 of 4 | - | - | x0.918 | x1.035 | x0.958 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 6.477 | 5.506 | x0.850 | level | 2 of 4 | - | - | x0.848 | x1.088 | x0.880 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 5.004 | 5.583 | x1.116 | level | 0 of 4 | - | - | x1.120 | x0.944 | x1.119 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 7.721 | 7.684 | x0.995 | level | 3 of 4 | - | - | x0.996 | x0.992 | x0.997 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 7.601 | 7.510 | x0.988 | level | 3 of 4 | - | - | x0.987 | x1.011 | x0.998 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.707 | 0.655 | x0.927 | level | 3 of 4 | x0.813 | - | x0.930 | x0.962 | x0.771 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.354 | 0.337 | x0.954 | level | 3 of 4 | x0.838 | - | x0.956 | x0.963 | x0.850 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.184 | 0.178 | x0.968 | level | 2 of 4 | x0.947 | - | x0.970 | x0.964 | x1.091 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.110 | 0.108 | x0.977 | level | 3 of 4 | x0.885 | - | x0.978 | x0.969 | x0.935 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0797 | 0.0730 | x0.916 | level | 4 of 4 | x0.874 | - | x0.915 | x0.973 | x1.127 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0715 | 0.0721 | x1.009 | level | 1 of 4 | x1.010 | - | x1.014 | x0.987 | x0.887 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0547 | 0.0533 | x0.975 | level | 3 of 4 | x0.985 | - | x0.980 | x1.005 | x1.004 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0503 | 0.0515 | x1.023 | level | 1 of 4 | x0.992 | - | x1.021 | x1.013 | x0.964 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0469 | 0.0501 | x1.069 | level | 1 of 4 | x0.974 | - | x1.066 | x1.009 | x0.900 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0456 | 0.0471 | x1.035 | level | 1 of 4 | x0.976 | - | x1.035 | x1.010 | x0.970 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0464 | 0.0463 | x0.997 | level | 2 of 4 | x0.972 | - | x0.996 | x1.009 | x1.010 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0458 | 0.0425 | x0.928 | level | 4 of 4 | x1.035 | - | x0.929 | x1.009 | x1.145 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0615 | 0.0614 | x0.997 | level | 3 of 4 | x0.994 | - | x0.996 | x1.010 | x1.002 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 6.149 | 6.118 | x0.995 | level | 2 of 4 | x0.984 | - | x0.994 | x0.969 | x0.991 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 3.799 | 4.137 | x1.089 | level | 1 of 4 | x0.999 | - | x1.080 | x0.983 | x0.901 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 3.399 | 3.445 | x1.014 | level | 2 of 4 | x0.975 | - | x1.014 | x0.989 | x0.942 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 3.495 | 3.435 | x0.983 | level | 2 of 4 | x0.992 | - | x0.982 | x0.979 | x1.137 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 4.163 | 3.770 | x0.906 | level | 4 of 4 | x0.965 | - | x0.897 | x0.993 | x1.364 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 4.125 | 3.972 | x0.963 | level | 3 of 4 | x0.988 | - | x0.964 | x0.946 | x1.007 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 3.176 | 3.152 | x0.993 | level | 2 of 4 | x0.998 | - | x0.994 | x1.007 | x1.001 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.953 | 0.979 | x1.027 | level | 0 of 4 | x1.027 | - | x1.027 | x1.010 | x0.789 |
| blake3-servil-mt / solo / LentMessages / 128 B | 0.957 | 0.970 | x1.014 | level | 0 of 4 | x1.014 | - | x1.014 | x1.006 | x0.803 |
| blake3-servil-mt / solo / LentMessages / 256 B | 0.936 | 0.939 | x1.003 | level | 0 of 4 | x1.004 | - | x1.005 | x1.003 | x1.000 |
| blake3-servil-mt / solo / LentMessages / 512 B | 0.932 | 0.934 | x1.002 | level | 1 of 4 | x1.002 | - | x1.003 | x1.002 | x1.034 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 0.928 | 0.930 | x1.003 | level | 1 of 4 | x1.002 | - | x1.000 | x1.001 | x0.926 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.317 | 0.319 | x1.007 | level | 0 of 4 | x1.007 | - | x1.006 | x1.000 | x1.574 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.215 | 0.216 | x1.004 | level | 1 of 4 | x1.004 | - | x1.003 | x1.000 | x0.305 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.217 | 0.215 | x0.993 | level | 3 of 4 | x0.993 | - | x0.993 | x1.000 | x0.859 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.219 | 0.218 | x0.993 | level | 3 of 4 | x0.993 | - | x0.993 | x1.000 | x1.089 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0784 | 0.0793 | x1.011 | level | 1 of 4 | x0.967 | - | x1.016 | x1.019 | x0.952 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0653 | 0.0666 | x1.020 | level | 1 of 4 | x0.986 | - | x1.013 | x1.004 | x1.024 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0904 | 0.0890 | x0.984 | level | 2 of 4 | x0.946 | - | x0.985 | x1.008 | x0.971 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0813 | 0.0815 | x1.004 | level | 2 of 4 | x1.010 | - | x1.003 | x0.998 | x1.000 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.261 | 0.262 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x0.998 | x0.979 |
| blake3-servil-mt / solo / Collection / git objects | 0.0140 | 0.0139 | x0.997 | level | 2 of 4 | x1.023 | - | x0.985 | x0.975 | x1.007 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0209 | 0.0212 | x1.014 | level | 2 of 4 | x1.074 | - | x0.993 | x0.963 | x0.995 |
| blake3-servil-mt / solo / LentBatches / 16 | 16.280 | 14.953 | x0.918 | level | 4 of 4 | x0.919 | - | x0.919 | x0.999 | x0.961 |
| blake3-servil-mt / solo / LentBatches / 64 | 13.713 | 13.499 | x0.984 | level | 4 of 4 | x0.984 | - | x0.985 | x1.000 | x1.130 |
| blake3-servil-mt / solo / LentBatches / 256 | 13.718 | 13.570 | x0.989 | level | 4 of 4 | x0.989 | - | x0.991 | x1.000 | x1.132 |
| blake3-servil-mt / solo / LentBatches / 1024 | 13.899 | 13.758 | x0.990 | level | 3 of 4 | x0.990 | - | x0.993 | x1.000 | x0.920 |
| blake3-servil-mt / solo / LentBatches / 4096 | 14.573 | 14.366 | x0.986 | level | 3 of 4 | x0.987 | - | x0.997 | x1.000 | x1.007 |
| blake3-servil-mt / solo / LentBatches / 16384 | 5.398 | 5.500 | x1.019 | level | 2 of 4 | x0.999 | - | x1.015 | x1.001 | x0.977 |
| blake3-servil-mt / solo / LentBatches / 65536 | 4.917 | 4.844 | x0.985 | level | 3 of 4 | x0.979 | - | x0.981 | x0.996 | x1.000 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0636 | 0.0638 | x1.003 | level | 2 of 4 | x0.998 | - | x1.004 | x1.001 | x0.986 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0656 | 0.0661 | x1.007 | level | 1 of 4 | x1.010 | - | x1.005 | x1.000 | x0.960 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.260 | 0.262 | x1.007 | level | 0 of 4 | x1.007 | - | x1.007 | x1.000 | x1.056 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.129 | 0.128 | x0.987 | level | 3 of 4 | x0.959 | - | x0.991 | x1.006 | x1.019 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.141 | 0.145 | x1.024 | level | 2 of 4 | x1.047 | - | x1.028 | x0.990 | x0.985 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.153 | 0.151 | x0.990 | level | 3 of 4 | x0.948 | - | x0.988 | x0.999 | x1.038 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.344 | 0.345 | x1.004 | level | 1 of 4 | x0.954 | - | x1.004 | x1.003 | x0.981 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.269 | 0.254 | x0.944 | level | 3 of 4 | x0.829 | - | x0.948 | x1.102 | x0.823 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.433 | 0.438 | x1.013 | level | 1 of 4 | x0.980 | - | x1.012 | x1.113 | x0.999 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.351 | 0.342 | x0.973 | level | 4 of 4 | x1.031 | - | x0.977 | x0.900 | x1.126 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.189 | 0.169 | x0.896 | level | 4 of 4 | x0.716 | - | x0.898 | x1.129 | x0.771 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.396 | 0.396 | x0.999 | level | 3 of 4 | x0.982 | - | x1.001 | x0.996 | x1.006 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.816 | 0.823 | x1.009 | level | 1 of 4 | - | - | x0.979 | x0.897 | x0.987 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.327 | 0.322 | x0.985 | level | 2 of 4 | - | - | x0.985 | x0.973 | x1.000 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.790 | 0.736 | x0.932 | level | 3 of 4 | - | - | x0.957 | x0.885 | x0.965 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.484 | 0.488 | x1.009 | level | 1 of 4 | - | - | x1.002 | x0.984 | x1.002 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.580 | 0.581 | x1.002 | level | 2 of 4 | - | - | x0.975 | x0.811 | x0.957 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.288 | 0.303 | x1.051 | level | 0 of 4 | - | - | x1.050 | x0.987 | x0.990 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0456 | 0.0450 | x0.985 | level | 3 of 4 | x0.990 | - | x0.985 | x1.009 | x0.996 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0929 | 0.0930 | x1.001 | level | 2 of 4 | x0.998 | - | x1.002 | x1.002 | x0.981 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | x1.083 | - | x0.997 | x0.957 | x0.981 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 7.667 | 8.258 | x1.077 | level | 1 of 4 | - | - | x1.061 | x1.003 | x1.053 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.558 | 1.689 | x1.084 | level | 1 of 4 | - | - | x1.035 | x1.002 | x1.018 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.704 | 0.714 | x1.014 | level | 1 of 4 | - | - | x1.022 | x1.001 | x1.016 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 1.271 | 1.274 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.002 | x0.716 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 0.953 | 0.952 | x0.999 | level | 3 of 4 | x0.999 | - | x1.001 | x1.001 | x0.751 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.329 | 0.328 | x0.998 | level | 3 of 4 | x0.998 | - | x1.000 | x1.000 | x1.170 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 5.425 | 6.616 | x1.220 | level | 0 of 4 | x1.238 | - | x1.222 | x0.992 | x1.280 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.128 | 0.166 | x1.291 | level | 0 of 4 | x1.447 | - | x1.297 | x1.000 | x1.103 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0450 | 0.0471 | x1.048 | level | 1 of 4 | x0.990 | - | x1.045 | x1.009 | x0.973 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.613 | 0.589 | x0.962 | level | 3 of 4 | x0.687 | - | x0.965 | x0.955 | x0.917 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0385 | 0.0383 | x0.994 | level | 3 of 4 | x1.041 | - | x0.999 | x0.951 | x0.896 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00870 | 0.00866 | x0.995 | level | 3 of 4 | x0.998 | - | x0.981 | x1.002 | x1.117 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.651 | 0.677 | x1.041 | level | 1 of 4 | - | - | x1.040 | x0.962 | x1.141 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.333 | 0.331 | x0.993 | level | 2 of 4 | - | - | x0.994 | x0.963 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.183 | 0.182 | x0.993 | level | 2 of 4 | - | - | x0.993 | x0.964 | x1.137 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.124 | 0.129 | x1.046 | level | 0 of 4 | - | - | x1.041 | x0.970 | x1.139 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0974 | 0.0969 | x0.994 | level | 3 of 4 | - | - | x1.000 | x0.973 | x1.014 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.115 | 0.117 | x1.020 | level | 1 of 4 | - | - | x1.016 | x0.996 | x0.997 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0918 | 0.0945 | x1.030 | level | 0 of 4 | - | - | x1.018 | x1.018 | x1.038 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0759 | 0.0768 | x1.011 | level | 1 of 4 | - | - | x1.012 | x1.007 | x0.990 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0737 | 0.0761 | x1.033 | level | 0 of 4 | - | - | x1.030 | x1.018 | x0.985 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0750 | 0.0765 | x1.019 | level | 0 of 4 | - | - | x1.028 | x1.010 | x1.045 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0773 | 0.0794 | x1.027 | level | 0 of 4 | - | - | x1.010 | x1.007 | x1.069 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0763 | 0.0774 | x1.014 | level | 1 of 4 | - | - | x1.009 | x1.007 | x1.020 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0790 | 0.0791 | x1.002 | level | 3 of 4 | - | - | x1.000 | x1.010 | x1.011 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 7.392 | 7.083 | x0.958 | level | 3 of 4 | - | - | x0.955 | x0.968 | x0.988 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 5.612 | 5.515 | x0.983 | level | 4 of 4 | - | - | x0.984 | x0.979 | x1.014 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 5.252 | 5.329 | x1.015 | level | 3 of 4 | - | - | x1.016 | x0.995 | x1.031 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 5.046 | 4.890 | x0.969 | level | 3 of 4 | - | - | x0.974 | x0.977 | x1.033 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 5.976 | 6.017 | x1.007 | level | 2 of 4 | - | - | x1.007 | x1.025 | x1.066 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 4.930 | 5.300 | x1.075 | level | 2 of 4 | - | - | x1.070 | x0.928 | x1.201 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 6.528 | 6.140 | x0.941 | level | 3 of 4 | - | - | x0.941 | x1.012 | x0.880 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.953 | 0.979 | x1.028 | level | 0 of 4 | - | - | x1.028 | x1.010 | x0.862 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 0.952 | 0.968 | x1.017 | level | 0 of 4 | - | - | x1.017 | x1.006 | x1.126 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 0.933 | 0.965 | x1.035 | level | 0 of 4 | - | - | x1.005 | x1.003 | x1.324 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 0.929 | 0.937 | x1.008 | level | 0 of 4 | - | - | x1.007 | x1.002 | x1.009 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 0.926 | 0.928 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.001 | x1.048 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.317 | 0.316 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x1.079 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.215 | 0.214 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.724 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.216 | 0.215 | x0.995 | level | 3 of 4 | - | - | x0.995 | x1.000 | x1.108 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.221 | 0.219 | x0.990 | level | 3 of 4 | - | - | x0.990 | x1.000 | x1.024 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0995 | 0.0979 | x0.985 | level | 2 of 4 | - | - | x0.989 | x1.020 | x0.830 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0719 | 0.0705 | x0.980 | level | 3 of 4 | - | - | x0.983 | x1.002 | x1.037 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.140 | 0.131 | x0.938 | level | 4 of 4 | - | - | x0.938 | x0.969 | x0.902 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.115 | 0.113 | x0.985 | level | 2 of 4 | - | - | x0.987 | x0.986 | x1.062 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.263 | 0.268 | x1.020 | level | 1 of 4 | - | - | x1.014 | x1.002 | x0.987 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0315 | 0.0320 | x1.017 | level | 3 of 4 | - | - | x1.072 | x1.062 | x1.070 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0323 | 0.0339 | x1.051 | level | 2 of 4 | - | - | x0.971 | x0.958 | x0.966 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 16.211 | 14.986 | x0.924 | level | 4 of 4 | - | - | x0.924 | x0.999 | x0.954 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 13.661 | 13.366 | x0.978 | level | 3 of 4 | - | - | x0.978 | x1.000 | x1.576 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 13.664 | 13.477 | x0.986 | level | 4 of 4 | - | - | x0.986 | x1.000 | x0.726 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 13.778 | 13.720 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.208 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 14.513 | 14.376 | x0.991 | level | 3 of 4 | - | - | x0.991 | x1.000 | x1.053 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 6.071 | 5.998 | x0.988 | level | 3 of 4 | - | - | x0.992 | x1.000 | x1.060 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 6.035 | 7.473 | x1.238 | level | 0 of 4 | - | - | x1.263 | x0.994 | x1.806 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0942 | 0.0940 | x0.998 | level | 2 of 4 | - | - | x0.995 | x1.006 | x0.964 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0930 | 0.0941 | x1.011 | level | 0 of 4 | - | - | x1.013 | x0.999 | x1.023 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.263 | 0.262 | x0.997 | level | 3 of 4 | - | - | x0.997 | x1.000 | x1.056 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.148 | 0.147 | x0.991 | level | 3 of 4 | - | - | x0.990 | x0.996 | x1.018 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.164 | 0.161 | x0.983 | level | 3 of 4 | - | - | x0.984 | x0.990 | x0.980 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.241 | 0.236 | x0.977 | level | 3 of 4 | - | - | x0.979 | x0.964 | x0.993 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.355 | 0.351 | x0.989 | level | 4 of 4 | - | - | x0.990 | x1.023 | x0.999 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.366 | 0.368 | x1.006 | level | 1 of 4 | - | - | x1.004 | x1.000 | x0.987 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.511 | 0.505 | x0.988 | level | 3 of 4 | - | - | x0.989 | x0.961 | x0.995 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.578 | 0.581 | x1.005 | level | 1 of 4 | - | - | x0.966 | x1.162 | x1.059 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.300 | 0.297 | x0.990 | level | 2 of 4 | - | - | x0.990 | x1.007 | x1.007 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.440 | 0.429 | x0.976 | level | 4 of 4 | - | - | x0.976 | x1.001 | x0.999 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0787 | 0.0794 | x1.009 | level | 1 of 4 | - | - | x1.001 | x1.009 | x1.013 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0958 | 0.0963 | x1.004 | level | 0 of 4 | - | - | x1.005 | x1.003 | x0.987 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | - | - | x1.000 | x0.995 | x0.974 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 1.318 | 1.278 | x0.969 | level | 2 of 4 | - | - | x1.000 | x1.002 | x0.784 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 0.951 | 0.952 | x1.001 | level | 1 of 4 | - | - | x1.002 | x1.001 | x1.087 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.328 | 0.328 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x1.204 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 15.101 | 19.023 | x1.260 | level | 0 of 4 | - | - | x1.030 | x0.982 | x1.010 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.249 | 0.269 | x1.083 | level | 2 of 4 | - | - | x1.082 | x0.996 | x0.969 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0772 | 0.0780 | x1.010 | level | 2 of 4 | - | - | x1.025 | x1.011 | x1.016 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.593 | 0.555 | x0.935 | level | 4 of 4 | - | - | x0.938 | x0.955 | x0.981 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0745 | 0.0826 | x1.109 | level | 0 of 4 | - | - | x1.060 | x0.959 | x0.865 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0159 | 0.0159 | x1.000 | level | 3 of 4 | - | - | x0.962 | x0.979 | x1.095 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 B | 1.244 | 0.974 | x0.783 | level | 4 of 4 | - | - | x0.782 | x0.962 | x0.848 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 128 B | 0.661 | 0.503 | x0.760 | level | 4 of 4 | - | - | x0.756 | x0.963 | x1.052 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 B | 0.390 | 0.377 | x0.969 | level | 3 of 4 | - | - | x0.957 | x0.964 | x1.281 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 512 B | 0.213 | 0.179 | x0.839 | level | 4 of 4 | - | - | x0.835 | x0.969 | x0.944 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 KiB | 0.136 | 0.116 | x0.857 | level | 4 of 4 | - | - | x0.860 | x0.973 | x0.943 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 KiB | 0.104 | 0.110 | x1.052 | level | 1 of 4 | - | - | x1.050 | x0.988 | x0.961 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 KiB | 0.0878 | 0.0872 | x0.993 | level | 2 of 4 | - | - | x1.003 | x1.005 | x0.980 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 KiB | 0.0890 | 0.0922 | x1.036 | level | 0 of 4 | - | - | x1.023 | x1.012 | x0.951 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 256 KiB | 0.0881 | 0.0913 | x1.037 | level | 2 of 4 | - | - | x1.023 | x1.011 | x1.000 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 1 MiB | 0.0901 | 0.0894 | x0.992 | level | 3 of 4 | - | - | x0.979 | x1.007 | x1.079 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 4 MiB | 0.0908 | 0.0879 | x0.968 | level | 3 of 4 | - | - | x0.957 | x1.014 | x1.120 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 16 MiB | 0.0922 | 0.0893 | x0.968 | level | 3 of 4 | - | - | x0.956 | x1.013 | x1.066 |
| blake3-servil-mt / shared-two-caches / ContinuousMessages / 64 MiB | 0.112 | 0.112 | x0.996 | level | 3 of 4 | - | - | x0.989 | x1.011 | x0.942 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16 | 13.884 | 14.538 | x1.047 | level | 0 of 4 | - | - | x1.037 | x0.969 | x0.990 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 64 | 9.270 | 9.062 | x0.978 | level | 3 of 4 | - | - | x0.965 | x0.985 | x0.942 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 256 | 7.808 | 7.834 | x1.003 | level | 2 of 4 | - | - | x0.993 | x0.993 | x0.975 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 1024 | 7.473 | 7.463 | x0.999 | level | 2 of 4 | - | - | x0.989 | x0.974 | x0.913 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 4096 | 8.616 | 8.317 | x0.965 | level | 4 of 4 | - | - | x0.965 | x0.993 | x1.096 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 16384 | 7.869 | 7.812 | x0.993 | level | 1 of 4 | - | - | x0.991 | x1.021 | x1.002 |
| blake3-servil-mt / shared-two-caches / ContinuousBatches / 65536 | 6.298 | 5.746 | x0.912 | level | 3 of 4 | - | - | x0.913 | x1.023 | x0.819 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 B | 0.955 | 0.978 | x1.024 | level | 0 of 4 | - | - | x1.025 | x1.010 | x1.432 |
| blake3-servil-mt / shared-two-caches / LentMessages / 128 B | 0.955 | 0.967 | x1.013 | level | 0 of 4 | - | - | x1.013 | x1.006 | x1.254 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 B | 0.935 | 0.938 | x1.004 | level | 0 of 4 | - | - | x1.004 | x1.003 | x1.062 |
| blake3-servil-mt / shared-two-caches / LentMessages / 512 B | 0.930 | 0.937 | x1.008 | level | 0 of 4 | - | - | x1.008 | x1.002 | x1.048 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 KiB | 0.927 | 0.929 | x1.003 | level | 0 of 4 | - | - | x1.003 | x1.001 | x0.955 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 KiB | 0.317 | 0.316 | x0.996 | level | 4 of 4 | - | - | x0.996 | x1.000 | x0.907 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 KiB | 0.215 | 0.214 | x0.994 | level | 4 of 4 | - | - | x0.995 | x1.000 | x0.799 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 KiB | 0.216 | 0.215 | x0.995 | level | 2 of 4 | - | - | x0.995 | x1.000 | x1.230 |
| blake3-servil-mt / shared-two-caches / LentMessages / 256 KiB | 0.220 | 0.218 | x0.992 | level | 4 of 4 | - | - | x0.992 | x1.000 | x0.951 |
| blake3-servil-mt / shared-two-caches / LentMessages / 1 MiB | 0.106 | 0.106 | x1.001 | level | 2 of 4 | - | - | x0.996 | x0.996 | x1.019 |
| blake3-servil-mt / shared-two-caches / LentMessages / 4 MiB | 0.0873 | 0.0849 | x0.973 | level | 4 of 4 | - | - | x0.977 | x1.003 | x1.001 |
| blake3-servil-mt / shared-two-caches / LentMessages / 16 MiB | 0.0906 | 0.0861 | x0.950 | level | 3 of 4 | - | - | x0.950 | x1.016 | x0.974 |
| blake3-servil-mt / shared-two-caches / LentMessages / 64 MiB | 0.0866 | 0.0848 | x0.979 | level | 3 of 4 | - | - | x0.978 | x1.032 | x1.107 |
| blake3-servil-mt / shared-two-caches / Interleaved / 256 | 0.257 | 0.255 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.992 |
| blake3-servil-mt / shared-two-caches / Collection / git objects | 0.0298 | 0.0293 | x0.982 | level | 3 of 4 | - | - | x1.014 | x1.005 | x1.011 |
| blake3-servil-mt / shared-two-caches / Collection / Nix files | 0.0316 | 0.0317 | x1.004 | level | 1 of 4 | - | - | x1.004 | x1.000 | x1.026 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16 | 16.244 | 14.951 | x0.920 | level | 4 of 4 | - | - | x0.920 | x0.999 | x0.940 |
| blake3-servil-mt / shared-two-caches / LentBatches / 64 | 13.680 | 13.387 | x0.979 | level | 3 of 4 | - | - | x0.979 | x1.000 | x1.535 |
| blake3-servil-mt / shared-two-caches / LentBatches / 256 | 13.665 | 13.484 | x0.987 | level | 4 of 4 | - | - | x0.986 | x1.000 | x0.703 |
| blake3-servil-mt / shared-two-caches / LentBatches / 1024 | 13.806 | 13.745 | x0.996 | level | 2 of 4 | - | - | x0.996 | x1.000 | x1.245 |
| blake3-servil-mt / shared-two-caches / LentBatches / 4096 | 14.444 | 14.365 | x0.994 | level | 2 of 4 | - | - | x0.994 | x1.000 | x1.008 |
| blake3-servil-mt / shared-two-caches / LentBatches / 16384 | 7.997 | 7.751 | x0.969 | level | 3 of 4 | - | - | x0.965 | x0.983 | x1.013 |
| blake3-servil-mt / shared-two-caches / LentBatches / 65536 | 6.567 | 5.690 | x0.866 | level | 4 of 4 | - | - | x0.873 | x1.003 | x0.973 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / git objects | 0.105 | 0.101 | x0.963 | level | 3 of 4 | - | - | x0.964 | x1.002 | x0.996 |
| blake3-servil-mt / shared-two-caches / ContinuousCollection / Nix files | 0.102 | 0.105 | x1.031 | level | 2 of 4 | - | - | x1.030 | x1.001 | x0.944 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1024 | 0.261 | 0.262 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.046 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 4096 | 0.131 | 0.134 | x1.027 | level | 1 of 4 | - | - | x1.024 | x0.998 | x0.984 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 16384 | 0.141 | 0.142 | x1.009 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.038 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 | 0.176 | 0.170 | x0.970 | level | 4 of 4 | - | - | x0.965 | x1.049 | x0.911 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 262144 | 0.347 | 0.345 | x0.993 | level | 3 of 4 | - | - | x0.992 | x0.989 | x0.994 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 32 B | 0.354 | 0.352 | x0.995 | level | 2 of 4 | - | - | x0.995 | x1.006 | x1.021 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 32 B | 0.508 | 0.499 | x0.983 | level | 3 of 4 | - | - | x0.984 | x0.965 | x0.991 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 16 B | 0.520 | 0.521 | x1.002 | level | 2 of 4 | - | - | x0.998 | x0.968 | x1.051 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 65536 x 48 B | 0.284 | 0.282 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.004 | x1.023 |
| blake3-servil-mt / shared-two-caches / MerkleTree / 1048576 x 48 B | 0.436 | 0.431 | x0.987 | level | 4 of 4 | - | - | x0.988 | x0.884 | x0.998 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / saturated | 0.0937 | 0.0889 | x0.948 | level | 3 of 4 | - | - | x0.934 | x1.012 | x1.077 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 2 μs | 0.105 | 0.0987 | x0.942 | level | 4 of 4 | - | - | x0.976 | x1.002 | x1.062 |
| blake3-servil-mt / shared-two-caches / ReceivingMessage / 20 μs | 0.916 | 0.916 | x1.000 | level | 4 of 4 | - | - | x0.593 | x0.958 | x0.788 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 64 B | 1.275 | 1.279 | x1.003 | level | 2 of 4 | - | - | x1.003 | x1.002 | x1.116 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 1 KiB | 0.951 | 0.952 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.001 | x1.064 |
| blake3-servil-mt / shared-two-caches / LentIncrementalMessage / 4 KiB | 0.328 | 0.329 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.000 | x1.106 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 64 B | 16.575 | 17.111 | x1.032 | level | 1 of 4 | - | - | x1.035 | x0.997 | x0.983 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 4 KiB | 0.229 | 0.256 | x1.121 | level | 0 of 4 | - | - | x1.127 | x1.006 | x1.053 |
| blake3-servil-mt / shared-two-caches / ContinuousKeyedMessages / 1 MiB | 0.0898 | 0.0912 | x1.016 | level | 1 of 4 | - | - | x1.003 | x1.009 | x1.063 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 64 B | 0.667 | 0.615 | x0.921 | level | 4 of 4 | - | - | x0.919 | x0.955 | x0.879 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 4 KiB | 0.0649 | 0.0699 | x1.077 | level | 0 of 4 | - | - | x1.099 | x0.966 | x0.860 |
| blake3-servil-mt / shared-two-caches / ContinuousLentMessages / 1 MiB | 0.0176 | 0.0179 | x1.016 | level | 2 of 4 | - | - | x0.991 | x1.004 | x1.151 |
