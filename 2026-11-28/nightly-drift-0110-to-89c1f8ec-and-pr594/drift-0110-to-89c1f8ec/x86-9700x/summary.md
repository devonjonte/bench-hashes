# Nightly drift check: e1966b498bc7 -> 89c1f8ec2af5

- Host: bench-9700x
- Experiment: `bench=3f119a507807078649d8700112994fce24666868|base=e1966b498bc769db3d51451a4ddc8188a19ed593|target=89c1f8ec2af5fcd2ad09bb338f8e2138304643b8|cells=all|layouts=default`
- bench-hashes: `3f119a507807078649d8700112994fce24666868`
- BLAKE3-Servil base: `e1966b498bc769db3d51451a4ddc8188a19ed593`
- BLAKE3-Servil target: `89c1f8ec2af5fcd2ad09bb338f8e2138304643b8`
- Scope: `--cells all` (layouts: default)
- Deciding stage: stage 2 (kept-drift/second)
- Verdict: **REGRESSION** (exit `1`)

## Stage 2 (deciding, kept-drift/second)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / ManyMessages / 1 | 552.814 | 611.471 | x1.106 | slower | 19 of 64 | - | - | x1.079 | x1.011 | x1.038 |
| blake3-servil-st / solo / ManyMessages / 8 | 213.282 | 221.149 | x1.037 | level | 24 of 64 | - | - | x1.023 | x1.003 | x0.994 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.758 | 0.762 | x1.005 | level | 0 of 64 | x1.005 | - | x1.005 | x1.013 | x1.015 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.725 | 0.728 | x1.004 | level | 1 of 64 | x1.004 | - | x1.004 | x1.015 | x0.898 |
| blake3-servil-mt / solo / Collection / git objects | 0.0175 | 0.0174 | x0.997 | level | 36 of 64 | x1.000 | - | x0.998 | x0.993 | x0.998 |
| blake3-servil-mt / solo / LentBatches / 16384 | 2.622 | 2.603 | x0.993 | level | 38 of 64 | x0.994 | - | x0.999 | x0.998 | x0.999 |
| blake3-servil-mt / solo / LentBatches / 65536 | 2.341 | 2.341 | x1.000 | level | 31 of 64 | x1.001 | - | x0.999 | x0.999 | x1.000 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.248 | 0.247 | x0.995 | level | 36 of 64 | - | - | x0.992 | x0.987 | x1.003 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0404 | 0.0417 | x1.030 | level | 20 of 64 | - | - | x1.024 | x1.017 | x1.024 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 3.035 | 3.040 | x1.002 | level | 31 of 64 | - | - | x1.000 | x0.992 | x1.010 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 2.532 | 2.539 | x1.002 | level | 30 of 64 | - | - | x0.996 | x0.999 | x1.002 |

## Stage 1 (initial screen, kept-drift)

compare: old side: bench 3f119a507807 clean; servil e1966b498bc7 clean
compare: new side: bench 3f119a507807 clean; servil 89c1f8ec2af5 clean
| cell | old ns/unit | new ns/unit | new/old | verdict | pairs faster | CPU time | energy | cycles | instructions | cache misses |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| blake3-servil-st / solo / OneMessage / 64 B | 6.092 | 6.369 | x1.046 | level | 2 of 4 | - | - | x1.012 | x1.014 | x0.922 |
| blake3-servil-st / solo / OneMessage / 128 B | 4.030 | 4.012 | x0.996 | level | 3 of 4 | - | - | x0.977 | x1.008 | x0.957 |
| blake3-servil-st / solo / OneMessage / 256 B | 2.671 | 2.624 | x0.982 | level | 2 of 4 | - | - | x0.980 | x1.007 | x0.947 |
| blake3-servil-st / solo / OneMessage / 512 B | 1.851 | 1.839 | x0.994 | level | 2 of 4 | - | - | x0.986 | x1.010 | x1.014 |
| blake3-servil-st / solo / OneMessage / 1 KiB | 1.502 | 1.482 | x0.987 | level | 2 of 4 | - | - | x0.985 | x1.005 | x0.966 |
| blake3-servil-st / solo / OneMessage / 1536 B | 1.385 | 1.375 | x0.993 | level | 2 of 4 | - | - | x0.985 | x1.002 | x0.987 |
| blake3-servil-st / solo / OneMessage / 2 KiB | 0.834 | 0.845 | x1.013 | level | 1 of 4 | - | - | x0.999 | x1.003 | x1.026 |
| blake3-servil-st / solo / OneMessage / 2304 B | 1.018 | 1.012 | x0.995 | level | 2 of 4 | - | - | x1.002 | x1.004 | x1.025 |
| blake3-servil-st / solo / OneMessage / 3 KiB | 0.715 | 0.711 | x0.994 | level | 2 of 4 | - | - | x0.996 | x1.003 | x0.987 |
| blake3-servil-st / solo / OneMessage / 3839 B | 0.755 | 0.789 | x1.045 | level | 1 of 4 | - | - | x1.044 | x1.003 | x1.016 |
| blake3-servil-st / solo / OneMessage / 4 KiB | 0.451 | 0.449 | x0.994 | level | 2 of 4 | - | - | x0.993 | x1.003 | x1.007 |
| blake3-servil-st / solo / OneMessage / 4470 B | 0.588 | 0.573 | x0.975 | level | 3 of 4 | - | - | x0.980 | x1.002 | x1.005 |
| blake3-servil-st / solo / OneMessage / 7935 B | 0.596 | 0.582 | x0.977 | level | 3 of 4 | - | - | x0.976 | x1.003 | x1.012 |
| blake3-servil-st / solo / OneMessage / 8 KiB | 0.361 | 0.359 | x0.993 | level | 2 of 4 | - | - | x0.980 | x1.001 | x0.996 |
| blake3-servil-st / solo / OneMessage / 16 KiB | 0.224 | 0.224 | x0.997 | level | 2 of 4 | - | - | x0.998 | x1.001 | x0.987 |
| blake3-servil-st / solo / OneMessage / 32 KiB | 0.192 | 0.184 | x0.958 | level | 3 of 4 | - | - | x0.965 | x1.000 | x0.969 |
| blake3-servil-st / solo / OneMessage / 64 KiB | 0.141 | 0.138 | x0.982 | level | 3 of 4 | - | - | x0.981 | x1.000 | x0.936 |
| blake3-servil-st / solo / OneMessage / 128 KiB | 0.115 | 0.112 | x0.970 | level | 4 of 4 | - | - | x0.970 | x1.000 | x0.910 |
| blake3-servil-st / solo / OneMessage / 256 KiB | 0.102 | 0.101 | x0.992 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.904 |
| blake3-servil-st / solo / OneMessage / 512 KiB | 0.0907 | 0.0907 | x1.001 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.929 |
| blake3-servil-st / solo / OneMessage / 1 MiB | 0.0848 | 0.0852 | x1.006 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.015 |
| blake3-servil-st / solo / OneMessage / 2 MiB | 0.0843 | 0.0846 | x1.003 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.026 |
| blake3-servil-st / solo / OneMessage / 3 MiB | 0.0845 | 0.0850 | x1.005 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.062 |
| blake3-servil-st / solo / OneMessage / 4 MiB | 0.0843 | 0.0850 | x1.008 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.064 |
| blake3-servil-st / solo / OneMessage / 8 MiB | 0.0899 | 0.0908 | x1.010 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.064 |
| blake3-servil-st / solo / OneMessage / 32 MiB | 0.128 | 0.131 | x1.022 | level | 0 of 4 | - | - | x1.022 | x1.000 | x1.025 |
| blake3-servil-st / solo / OneMessage / 64 MiB | 0.129 | 0.132 | x1.021 | level | 0 of 4 | - | - | x1.021 | x1.000 | x1.029 |
| blake3-servil-st / solo / OneMessage / 128 MiB | 0.129 | 0.131 | x1.016 | level | 0 of 4 | - | - | x1.017 | x1.000 | x1.027 |
| blake3-servil-st / solo / ManyMessages / 1 | 619.060 | 645.325 | x1.042 | level | 2 of 4 | - | - | x1.038 | x1.014 | x1.004 |
| blake3-servil-st / solo / ManyMessages / 2 | 277.120 | 262.328 | x0.947 | level | 3 of 4 | - | - | x0.900 | x1.003 | x0.945 |
| blake3-servil-st / solo / ManyMessages / 3 | 221.209 | 195.786 | x0.885 | level | 3 of 4 | - | - | x0.898 | x1.005 | x0.950 |
| blake3-servil-st / solo / ManyMessages / 4 | 136.732 | 128.258 | x0.938 | level | 3 of 4 | - | - | x0.935 | x1.018 | x0.932 |
| blake3-servil-st / solo / ManyMessages / 6 | 104.334 | 95.944 | x0.920 | level | 4 of 4 | - | - | x0.932 | x1.017 | x0.954 |
| blake3-servil-st / solo / ManyMessages / 8 | 111.075 | 102.285 | x0.921 | level | 3 of 4 | - | - | x0.929 | x1.015 | x0.964 |
| blake3-servil-st / solo / ManyMessages / 12 | 82.991 | 80.557 | x0.971 | level | 3 of 4 | - | - | x0.980 | x1.002 | x0.972 |
| blake3-servil-st / solo / ManyMessages / 16 | 61.123 | 57.613 | x0.943 | level | 3 of 4 | - | - | x0.958 | x0.995 | x0.977 |
| blake3-servil-st / solo / ManyMessages / 24 | 50.716 | 49.574 | x0.977 | level | 3 of 4 | - | - | x1.000 | x1.001 | x0.981 |
| blake3-servil-st / solo / ManyMessages / 32 | 32.951 | 30.339 | x0.921 | level | 4 of 4 | - | - | x0.949 | x1.002 | x0.971 |
| blake3-servil-st / solo / ManyMessages / 48 | 23.280 | 21.024 | x0.903 | level | 4 of 4 | - | - | x0.941 | x0.999 | x0.971 |
| blake3-servil-st / solo / ManyMessages / 64 | 19.308 | 18.174 | x0.941 | level | 3 of 4 | - | - | x0.960 | x0.996 | x0.979 |
| blake3-servil-st / solo / ManyMessages / 128 | 13.699 | 13.034 | x0.951 | level | 3 of 4 | - | - | x0.964 | x1.000 | x0.958 |
| blake3-servil-st / solo / ManyMessages / 256 | 10.878 | 10.112 | x0.930 | level | 4 of 4 | - | - | x0.933 | x0.999 | x0.973 |
| blake3-servil-st / solo / ManyMessages / 512 | 9.113 | 8.738 | x0.959 | level | 4 of 4 | - | - | x0.960 | x1.000 | x0.944 |
| blake3-servil-st / solo / ManyMessages / 1024 | 8.072 | 7.872 | x0.975 | level | 3 of 4 | - | - | x0.979 | x1.000 | x0.930 |
| blake3-servil-st / solo / ManyMessages / 2048 | 7.616 | 7.643 | x1.004 | level | 0 of 4 | - | - | x1.003 | x1.000 | x0.925 |
| blake3-servil-st / solo / ManyMessages / 4096 | 7.423 | 7.521 | x1.013 | level | 0 of 4 | - | - | x1.015 | x1.000 | x0.960 |
| blake3-servil-st / solo / ManyMessages / 8192 | 7.021 | 7.050 | x1.004 | level | 1 of 4 | - | - | x1.005 | x1.000 | x1.054 |
| blake3-servil-st / solo / ManyMessages / 16384 | 6.723 | 7.438 | x1.106 | level | 1 of 4 | - | - | x1.009 | x1.000 | x1.023 |
| blake3-servil-st / solo / ManyMessages / 32768 | 6.759 | 6.772 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.926 |
| blake3-servil-st / solo / ManyMessages / 65536 | 6.889 | 6.933 | x1.006 | level | 1 of 4 | - | - | x1.005 | x1.000 | x0.967 |
| blake3-servil-st / solo / ManyMessages / 131072 | 7.195 | 7.209 | x1.002 | level | 2 of 4 | - | - | x1.002 | x1.000 | x0.985 |
| blake3-servil-st / solo / ManyMessages / 262144 | 7.677 | 7.663 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.983 |
| blake3-servil-st / solo / ManyLongMessages / 4 | 1686.423 | 1697.729 | x1.007 | level | 2 of 4 | - | - | x1.002 | x1.001 | x0.987 |
| blake3-servil-st / solo / ManyLongMessages / 16 | 1376.941 | 621.780 | x0.452 | faster | 4 of 4 | - | - | x0.457 | x0.575 | x1.273 |
| blake3-servil-st / solo / ManyLongMessages / 64 | 499.511 | 486.097 | x0.973 | level | 4 of 4 | - | - | x0.974 | x0.998 | x0.876 |
| blake3-servil-st / solo / ManyLongMessages / 256 | 445.995 | 443.644 | x0.995 | level | 3 of 4 | - | - | x0.994 | x0.998 | x0.855 |
| blake3-servil-st / solo / IdleOneMessage / 64 B | 3.501 | 3.492 | x0.997 | level | 3 of 4 | - | - | x1.002 | x1.006 | x0.915 |
| blake3-servil-st / solo / IdleOneMessage / 128 B | 2.434 | 2.432 | x0.999 | level | 3 of 4 | - | - | x1.005 | x1.004 | x1.035 |
| blake3-servil-st / solo / IdleOneMessage / 256 B | 1.939 | 1.927 | x0.994 | level | 2 of 4 | - | - | x1.000 | x1.003 | x0.783 |
| blake3-servil-st / solo / IdleOneMessage / 512 B | 1.650 | 1.671 | x1.013 | level | 1 of 4 | - | - | x1.001 | x1.002 | x0.566 |
| blake3-servil-st / solo / IdleOneMessage / 1 KiB | 1.534 | 1.534 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.648 |
| blake3-servil-st / solo / IdleOneMessage / 1536 B | 1.156 | 1.158 | x1.002 | level | 1 of 4 | - | - | x0.998 | x0.998 | x0.798 |
| blake3-servil-st / solo / IdleOneMessage / 2 KiB | 0.838 | 0.817 | x0.975 | level | 3 of 4 | - | - | x0.997 | x1.001 | x0.526 |
| blake3-servil-st / solo / IdleOneMessage / 2304 B | 0.921 | 0.925 | x1.004 | level | 2 of 4 | - | - | x0.992 | x1.002 | x0.354 |
| blake3-servil-st / solo / IdleOneMessage / 3 KiB | 0.595 | 0.584 | x0.981 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.345 |
| blake3-servil-st / solo / IdleOneMessage / 3839 B | 0.491 | 0.490 | x0.999 | level | 1 of 4 | - | - | x0.998 | x1.001 | x0.414 |
| blake3-servil-st / solo / IdleOneMessage / 4 KiB | 0.444 | 0.452 | x1.017 | level | 0 of 4 | - | - | x0.999 | x1.000 | x0.741 |
| blake3-servil-st / solo / IdleOneMessage / 4470 B | 0.538 | 0.549 | x1.020 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.702 |
| blake3-servil-st / solo / IdleOneMessage / 7935 B | 0.285 | 0.281 | x0.986 | level | 3 of 4 | - | - | x0.982 | x1.001 | x0.530 |
| blake3-servil-st / solo / IdleOneMessage / 8 KiB | 0.254 | 0.258 | x1.016 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.127 |
| blake3-servil-st / solo / IdleOneMessage / 16 KiB | 0.143 | 0.142 | x0.991 | level | 2 of 4 | - | - | x0.998 | x1.000 | x0.813 |
| blake3-servil-st / solo / IdleOneMessage / 32 KiB | 0.100 | 0.0991 | x0.989 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.659 |
| blake3-servil-st / solo / IdleOneMessage / 64 KiB | 0.0923 | 0.0911 | x0.987 | level | 4 of 4 | - | - | x0.998 | x1.000 | x0.404 |
| blake3-servil-st / solo / IdleOneMessage / 128 KiB | 0.0879 | 0.0877 | x0.997 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.901 |
| blake3-servil-st / solo / IdleOneMessage / 256 KiB | 0.0880 | 0.0864 | x0.981 | level | 3 of 4 | - | - | x0.996 | x1.000 | x1.036 |
| blake3-servil-st / solo / IdleOneMessage / 512 KiB | 0.0949 | 0.0967 | x1.019 | level | 0 of 4 | - | - | x1.015 | x1.000 | x0.995 |
| blake3-servil-st / solo / IdleOneMessage / 1 MiB | 0.0994 | 0.0998 | x1.004 | level | 2 of 4 | - | - | x1.013 | x1.000 | x1.028 |
| blake3-servil-st / solo / IdleOneMessage / 2 MiB | 0.100 | 0.0998 | x0.998 | level | 2 of 4 | - | - | x1.013 | x1.000 | x1.006 |
| blake3-servil-st / solo / IdleOneMessage / 3 MiB | 0.0971 | 0.0989 | x1.019 | level | 2 of 4 | - | - | x1.012 | x1.000 | x1.029 |
| blake3-servil-st / solo / IdleOneMessage / 4 MiB | 0.0979 | 0.0967 | x0.988 | level | 4 of 4 | - | - | x1.010 | x1.000 | x1.033 |
| blake3-servil-st / solo / IdleOneMessage / 8 MiB | 0.0976 | 0.0998 | x1.022 | level | 1 of 4 | - | - | x1.021 | x1.000 | x1.058 |
| blake3-servil-st / solo / IdleOneMessage / 32 MiB | 0.123 | 0.126 | x1.026 | level | 0 of 4 | - | - | x1.038 | x1.000 | x1.027 |
| blake3-servil-st / solo / IdleOneMessage / 64 MiB | 0.127 | 0.130 | x1.024 | level | 0 of 4 | - | - | x1.024 | x1.000 | x1.032 |
| blake3-servil-st / solo / IdleOneMessage / 128 MiB | 0.128 | 0.131 | x1.019 | level | 0 of 4 | - | - | x1.020 | x1.000 | x1.030 |
| blake3-servil-st / solo / IdleManyMessages / 1 | 239.250 | 236.327 | x0.988 | level | 3 of 4 | - | - | x0.997 | x1.008 | x1.034 |
| blake3-servil-st / solo / IdleManyMessages / 2 | 122.961 | 122.009 | x0.992 | level | 2 of 4 | - | - | x1.002 | x0.998 | x1.306 |
| blake3-servil-st / solo / IdleManyMessages / 3 | 103.845 | 103.612 | x0.998 | level | 1 of 4 | - | - | x1.001 | x0.998 | x1.159 |
| blake3-servil-st / solo / IdleManyMessages / 4 | 60.994 | 61.192 | x1.003 | level | 2 of 4 | - | - | x0.996 | x0.998 | x3.528 |
| blake3-servil-st / solo / IdleManyMessages / 6 | 53.201 | 52.769 | x0.992 | level | 3 of 4 | - | - | x0.997 | x0.998 | x1.377 |
| blake3-servil-st / solo / IdleManyMessages / 8 | 32.515 | 33.867 | x1.042 | level | 1 of 4 | - | - | x1.021 | x0.998 | x2.273 |
| blake3-servil-st / solo / IdleManyMessages / 12 | 29.205 | 30.424 | x1.042 | level | 0 of 4 | - | - | x1.020 | x0.998 | x1.897 |
| blake3-servil-st / solo / IdleManyMessages / 16 | 17.015 | 17.644 | x1.037 | level | 1 of 4 | - | - | x1.008 | x0.998 | x1.176 |
| blake3-servil-st / solo / IdleManyMessages / 24 | 15.861 | 16.392 | x1.033 | level | 0 of 4 | - | - | x1.011 | x0.999 | x0.613 |
| blake3-servil-st / solo / IdleManyMessages / 32 | 12.116 | 12.460 | x1.028 | level | 2 of 4 | - | - | x1.008 | x0.999 | x1.515 |
| blake3-servil-st / solo / IdleManyMessages / 48 | 10.666 | 10.835 | x1.016 | level | 1 of 4 | - | - | x1.007 | x0.999 | x2.406 |
| blake3-servil-st / solo / IdleManyMessages / 64 | 9.920 | 9.899 | x0.998 | level | 2 of 4 | - | - | x1.005 | x0.999 | x1.434 |
| blake3-servil-st / solo / IdleManyMessages / 128 | 8.838 | 8.772 | x0.993 | level | 1 of 4 | - | - | x0.998 | x1.000 | x0.935 |
| blake3-servil-st / solo / IdleManyMessages / 256 | 8.101 | 7.975 | x0.984 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.863 |
| blake3-servil-st / solo / IdleManyMessages / 512 | 7.685 | 7.805 | x1.016 | level | 1 of 4 | - | - | x1.007 | x1.000 | x2.267 |
| blake3-servil-st / solo / IdleManyMessages / 1024 | 7.628 | 7.614 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.000 | x0.869 |
| blake3-servil-st / solo / IdleManyMessages / 2048 | 7.575 | 7.639 | x1.008 | level | 2 of 4 | - | - | x1.002 | x0.999 | x0.967 |
| blake3-servil-st / solo / IdleManyMessages / 4096 | 7.854 | 7.892 | x1.005 | level | 1 of 4 | - | - | x0.997 | x1.000 | x1.097 |
| blake3-servil-st / solo / IdleManyMessages / 8192 | 8.369 | 8.171 | x0.976 | level | 4 of 4 | - | - | x1.001 | x1.000 | x1.011 |
| blake3-servil-st / solo / IdleManyMessages / 16384 | 8.552 | 8.527 | x0.997 | level | 3 of 4 | - | - | x1.006 | x1.000 | x1.022 |
| blake3-servil-st / solo / IdleManyMessages / 32768 | 8.567 | 8.689 | x1.014 | level | 1 of 4 | - | - | x1.003 | x1.000 | x1.027 |
| blake3-servil-st / solo / IdleManyMessages / 65536 | 8.502 | 8.318 | x0.978 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.002 |
| blake3-servil-st / solo / IdleManyMessages / 131072 | 7.902 | 7.820 | x0.990 | level | 3 of 4 | - | - | x1.002 | x1.000 | x1.023 |
| blake3-servil-st / solo / IdleManyMessages / 262144 | 8.131 | 8.331 | x1.025 | level | 1 of 4 | - | - | x1.019 | x1.000 | x1.070 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 B | 2.413 | 2.443 | x1.012 | level | 2 of 4 | - | - | x1.011 | x1.005 | x0.851 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 B | 1.694 | 1.699 | x1.003 | level | 1 of 4 | - | - | x1.003 | x1.004 | x1.007 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 B | 1.355 | 1.361 | x1.005 | level | 0 of 4 | - | - | x1.003 | x1.003 | x0.523 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 B | 1.167 | 1.169 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.002 | x0.571 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 KiB | 1.079 | 1.079 | x1.000 | level | 1 of 4 | - | - | x1.001 | x1.001 | x0.820 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1536 B | 0.813 | 0.811 | x0.998 | level | 3 of 4 | - | - | x0.999 | x0.998 | x0.912 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 KiB | 0.585 | 0.583 | x0.997 | level | 4 of 4 | - | - | x0.998 | x1.001 | x1.670 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2304 B | 0.653 | 0.649 | x0.993 | level | 4 of 4 | - | - | x0.994 | x1.002 | x0.477 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 KiB | 0.419 | 0.418 | x0.998 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.187 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3839 B | 0.342 | 0.342 | x1.001 | level | 2 of 4 | - | - | x1.001 | x1.001 | x0.787 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 KiB | 0.312 | 0.312 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.984 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4470 B | 0.384 | 0.383 | x0.999 | level | 4 of 4 | - | - | x1.000 | x1.001 | x0.739 |
| blake3-servil-st / solo / BriefIdleOneMessage / 7935 B | 0.193 | 0.192 | x0.998 | level | 2 of 4 | - | - | x0.997 | x1.001 | x0.541 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 KiB | 0.179 | 0.180 | x1.001 | level | 2 of 4 | - | - | x1.002 | x1.000 | x1.917 |
| blake3-servil-st / solo / BriefIdleOneMessage / 16 KiB | 0.101 | 0.101 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.847 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 KiB | 0.0707 | 0.0705 | x0.997 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.500 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 KiB | 0.0655 | 0.0655 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.000 | x0.753 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 KiB | 0.0629 | 0.0628 | x0.997 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.581 |
| blake3-servil-st / solo / BriefIdleOneMessage / 256 KiB | 0.0622 | 0.0621 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x1.702 |
| blake3-servil-st / solo / BriefIdleOneMessage / 512 KiB | 0.0668 | 0.0674 | x1.009 | level | 0 of 4 | - | - | x1.010 | x1.000 | x1.058 |
| blake3-servil-st / solo / BriefIdleOneMessage / 1 MiB | 0.0699 | 0.0707 | x1.011 | level | 1 of 4 | - | - | x1.011 | x1.000 | x1.043 |
| blake3-servil-st / solo / BriefIdleOneMessage / 2 MiB | 0.0706 | 0.0712 | x1.009 | level | 1 of 4 | - | - | x1.010 | x1.000 | x1.063 |
| blake3-servil-st / solo / BriefIdleOneMessage / 3 MiB | 0.0701 | 0.0708 | x1.009 | level | 1 of 4 | - | - | x1.007 | x1.000 | x1.056 |
| blake3-servil-st / solo / BriefIdleOneMessage / 4 MiB | 0.0701 | 0.0706 | x1.007 | level | 1 of 4 | - | - | x1.006 | x1.000 | x1.061 |
| blake3-servil-st / solo / BriefIdleOneMessage / 8 MiB | 0.0714 | 0.0720 | x1.007 | level | 1 of 4 | - | - | x1.012 | x1.000 | x1.044 |
| blake3-servil-st / solo / BriefIdleOneMessage / 32 MiB | 0.126 | 0.129 | x1.028 | level | 0 of 4 | - | - | x1.028 | x1.000 | x1.028 |
| blake3-servil-st / solo / BriefIdleOneMessage / 64 MiB | 0.129 | 0.132 | x1.023 | level | 0 of 4 | - | - | x1.023 | x1.000 | x1.031 |
| blake3-servil-st / solo / BriefIdleOneMessage / 128 MiB | 0.129 | 0.131 | x1.017 | level | 0 of 4 | - | - | x1.018 | x1.000 | x1.028 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1 | 166.624 | 166.890 | x1.002 | level | 2 of 4 | - | - | x0.999 | x1.008 | x1.105 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2 | 83.615 | 83.595 | x1.000 | level | 3 of 4 | - | - | x0.999 | x0.998 | x1.050 |
| blake3-servil-st / solo / BriefIdleManyMessages / 3 | 72.419 | 72.303 | x0.998 | level | 3 of 4 | - | - | x0.998 | x0.998 | x0.848 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4 | 42.417 | 42.140 | x0.993 | level | 4 of 4 | - | - | x0.997 | x0.998 | x0.416 |
| blake3-servil-st / solo / BriefIdleManyMessages / 6 | 36.844 | 36.836 | x1.000 | level | 3 of 4 | - | - | x0.998 | x0.998 | x0.729 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8 | 22.637 | 23.388 | x1.033 | level | 2 of 4 | - | - | x1.019 | x0.998 | x3.427 |
| blake3-servil-st / solo / BriefIdleManyMessages / 12 | 20.481 | 20.941 | x1.022 | level | 3 of 4 | - | - | x1.015 | x0.999 | x0.736 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16 | 11.911 | 12.089 | x1.015 | level | 2 of 4 | - | - | x1.005 | x0.998 | x0.976 |
| blake3-servil-st / solo / BriefIdleManyMessages / 24 | 11.019 | 11.363 | x1.031 | level | 1 of 4 | - | - | x1.019 | x0.998 | x0.832 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32 | 8.459 | 8.545 | x1.010 | level | 2 of 4 | - | - | x1.008 | x1.000 | x0.785 |
| blake3-servil-st / solo / BriefIdleManyMessages / 48 | 7.348 | 7.405 | x1.008 | level | 1 of 4 | - | - | x1.005 | x0.999 | x0.768 |
| blake3-servil-st / solo / BriefIdleManyMessages / 64 | 6.765 | 6.824 | x1.009 | level | 1 of 4 | - | - | x1.007 | x0.999 | x1.267 |
| blake3-servil-st / solo / BriefIdleManyMessages / 128 | 5.948 | 5.976 | x1.005 | level | 1 of 4 | - | - | x1.004 | x0.999 | x0.715 |
| blake3-servil-st / solo / BriefIdleManyMessages / 256 | 5.643 | 5.665 | x1.004 | level | 1 of 4 | - | - | x1.003 | x1.000 | x0.912 |
| blake3-servil-st / solo / BriefIdleManyMessages / 512 | 5.444 | 5.444 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.120 |
| blake3-servil-st / solo / BriefIdleManyMessages / 1024 | 5.375 | 5.353 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.907 |
| blake3-servil-st / solo / BriefIdleManyMessages / 2048 | 5.335 | 5.334 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.108 |
| blake3-servil-st / solo / BriefIdleManyMessages / 4096 | 5.480 | 5.489 | x1.002 | level | 3 of 4 | - | - | x1.003 | x1.000 | x1.103 |
| blake3-servil-st / solo / BriefIdleManyMessages / 8192 | 5.874 | 5.860 | x0.998 | level | 3 of 4 | - | - | x1.001 | x1.000 | x1.009 |
| blake3-servil-st / solo / BriefIdleManyMessages / 16384 | 6.007 | 6.013 | x1.001 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.023 |
| blake3-servil-st / solo / BriefIdleManyMessages / 32768 | 6.099 | 6.085 | x0.998 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.027 |
| blake3-servil-st / solo / BriefIdleManyMessages / 65536 | 6.029 | 6.048 | x1.003 | level | 2 of 4 | - | - | x1.003 | x1.000 | x1.020 |
| blake3-servil-st / solo / BriefIdleManyMessages / 131072 | 6.062 | 6.056 | x0.999 | level | 1 of 4 | - | - | x1.002 | x1.000 | x1.018 |
| blake3-servil-st / solo / BriefIdleManyMessages / 262144 | 6.995 | 7.033 | x1.005 | level | 2 of 4 | - | - | x1.006 | x1.000 | x1.024 |
| blake3-servil-st / solo / ContinuousMessages / 64 B | 0.747 | 0.753 | x1.008 | level | 0 of 4 | x1.008 | - | x1.008 | x1.012 | x1.166 |
| blake3-servil-st / solo / ContinuousMessages / 128 B | 0.858 | 0.859 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.007 | x0.793 |
| blake3-servil-st / solo / ContinuousMessages / 256 B | 0.916 | 0.917 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.004 | x1.303 |
| blake3-servil-st / solo / ContinuousMessages / 512 B | 0.945 | 0.945 | x1.001 | level | 1 of 4 | x1.000 | - | x1.001 | x1.002 | x1.071 |
| blake3-servil-st / solo / ContinuousMessages / 1 KiB | 0.963 | 0.964 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x0.935 |
| blake3-servil-st / solo / ContinuousMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.001 | x0.920 |
| blake3-servil-st / solo / ContinuousMessages / 16 KiB | 0.0913 | 0.0910 | x0.997 | level | 4 of 4 | x0.997 | - | x0.996 | x1.000 | x1.497 |
| blake3-servil-st / solo / ContinuousMessages / 64 KiB | 0.0652 | 0.0652 | x1.000 | level | 2 of 4 | x1.000 | - | x0.998 | x1.000 | x1.024 |
| blake3-servil-st / solo / ContinuousMessages / 256 KiB | 0.0669 | 0.0667 | x0.997 | level | 4 of 4 | x0.997 | - | x0.997 | x1.000 | x1.128 |
| blake3-servil-st / solo / ContinuousMessages / 1 MiB | 0.0677 | 0.0676 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x1.002 |
| blake3-servil-st / solo / ContinuousMessages / 4 MiB | 0.0686 | 0.0686 | x1.000 | level | 2 of 4 | x1.000 | - | x1.001 | x1.000 | x1.041 |
| blake3-servil-st / solo / ContinuousMessages / 16 MiB | 0.0690 | 0.0688 | x0.996 | level | 4 of 4 | x0.996 | - | x0.997 | x1.000 | x1.081 |
| blake3-servil-st / solo / ContinuousMessages / 64 MiB | 0.0796 | 0.0796 | x0.999 | level | 3 of 4 | x0.999 | - | x1.000 | x1.000 | x0.994 |
| blake3-servil-st / solo / ContinuousBatches / 16 | 6.083 | 6.053 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x0.998 | x1.440 |
| blake3-servil-st / solo / ContinuousBatches / 64 | 5.319 | 5.324 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x0.999 | x1.996 |
| blake3-servil-st / solo / ContinuousBatches / 256 | 5.344 | 5.311 | x0.994 | level | 2 of 4 | x0.994 | - | x0.993 | x1.000 | x1.457 |
| blake3-servil-st / solo / ContinuousBatches / 1024 | 5.642 | 5.626 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x2.175 |
| blake3-servil-st / solo / ContinuousBatches / 4096 | 5.538 | 5.625 | x1.016 | level | 3 of 4 | x0.996 | - | x0.993 | x1.000 | x1.011 |
| blake3-servil-st / solo / ContinuousBatches / 16384 | 6.157 | 6.121 | x0.994 | level | 3 of 4 | x0.994 | - | x0.994 | x1.000 | x0.933 |
| blake3-servil-st / solo / ContinuousBatches / 65536 | 6.196 | 6.204 | x1.001 | level | 2 of 4 | x1.001 | - | x1.002 | x1.000 | x1.278 |
| blake3-servil-st / solo / LentMessages / 64 B | 0.747 | 0.753 | x1.008 | level | 0 of 4 | x1.008 | - | x1.008 | x1.012 | x1.166 |
| blake3-servil-st / solo / LentMessages / 128 B | 0.858 | 0.859 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.007 | x0.793 |
| blake3-servil-st / solo / LentMessages / 256 B | 0.916 | 0.917 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.004 | x1.303 |
| blake3-servil-st / solo / LentMessages / 512 B | 0.945 | 0.945 | x1.001 | level | 1 of 4 | x1.000 | - | x1.001 | x1.002 | x1.071 |
| blake3-servil-st / solo / LentMessages / 1 KiB | 0.963 | 0.964 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x0.935 |
| blake3-servil-st / solo / LentMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.001 | x0.920 |
| blake3-servil-st / solo / LentMessages / 16 KiB | 0.0913 | 0.0910 | x0.997 | level | 4 of 4 | x0.997 | - | x0.996 | x1.000 | x1.497 |
| blake3-servil-st / solo / LentMessages / 64 KiB | 0.0652 | 0.0652 | x1.000 | level | 2 of 4 | x1.000 | - | x0.998 | x1.000 | x1.024 |
| blake3-servil-st / solo / LentMessages / 256 KiB | 0.0619 | 0.0615 | x0.992 | level | 4 of 4 | x0.992 | - | x0.993 | x1.000 | x0.373 |
| blake3-servil-st / solo / LentMessages / 1 MiB | 0.0694 | 0.0692 | x0.998 | level | 2 of 4 | x0.998 | - | x0.997 | x1.000 | x0.915 |
| blake3-servil-st / solo / LentMessages / 4 MiB | 0.0698 | 0.0705 | x1.010 | level | 0 of 4 | x1.010 | - | x1.011 | x1.000 | x1.207 |
| blake3-servil-st / solo / LentMessages / 16 MiB | 0.0758 | 0.0763 | x1.006 | level | 1 of 4 | x1.006 | - | x1.007 | x1.000 | x1.056 |
| blake3-servil-st / solo / LentMessages / 64 MiB | 0.131 | 0.131 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x1.028 |
| blake3-servil-st / solo / Interleaved / 256 | 0.110 | 0.109 | x0.999 | level | 2 of 4 | x0.999 | - | x1.000 | x0.999 | x1.004 |
| blake3-servil-st / solo / Collection / git objects | 0.0839 | 0.0847 | x1.009 | level | 2 of 4 | x1.009 | - | x1.009 | x0.999 | x1.028 |
| blake3-servil-st / solo / Collection / Nix files | 0.0737 | 0.0745 | x1.011 | level | 2 of 4 | x1.011 | - | x1.012 | x0.999 | x1.032 |
| blake3-servil-st / solo / LentBatches / 16 | 6.083 | 6.053 | x0.995 | level | 3 of 4 | x0.995 | - | x0.995 | x0.998 | x1.440 |
| blake3-servil-st / solo / LentBatches / 64 | 5.319 | 5.324 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x0.999 | x1.996 |
| blake3-servil-st / solo / LentBatches / 256 | 5.344 | 5.311 | x0.994 | level | 2 of 4 | x0.994 | - | x0.993 | x1.000 | x1.457 |
| blake3-servil-st / solo / LentBatches / 1024 | 5.642 | 5.626 | x0.997 | level | 3 of 4 | x0.997 | - | x0.997 | x1.000 | x2.175 |
| blake3-servil-st / solo / LentBatches / 4096 | 5.538 | 5.625 | x1.016 | level | 3 of 4 | x0.996 | - | x0.993 | x1.000 | x1.011 |
| blake3-servil-st / solo / LentBatches / 16384 | 6.157 | 6.121 | x0.994 | level | 3 of 4 | x0.994 | - | x0.994 | x1.000 | x0.933 |
| blake3-servil-st / solo / LentBatches / 65536 | 6.196 | 6.204 | x1.001 | level | 2 of 4 | x1.001 | - | x1.002 | x1.000 | x1.278 |
| blake3-servil-st / solo / ContinuousCollection / git objects | 0.109 | 0.110 | x1.008 | level | 0 of 4 | x1.008 | - | x1.008 | x1.000 | x1.061 |
| blake3-servil-st / solo / ContinuousCollection / Nix files | 0.117 | 0.117 | x1.005 | level | 1 of 4 | x1.005 | - | x1.005 | x1.000 | x1.091 |
| blake3-servil-st / solo / MerkleTree / 1024 | 0.0995 | 0.0996 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.001 | x0.658 |
| blake3-servil-st / solo / MerkleTree / 4096 | 0.107 | 0.107 | x1.003 | level | 1 of 4 | x1.003 | - | x1.003 | x1.001 | x1.130 |
| blake3-servil-st / solo / MerkleTree / 16384 | 0.107 | 0.107 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.001 | x0.967 |
| blake3-servil-st / solo / MerkleTree / 65536 | 0.120 | 0.120 | x1.002 | level | 2 of 4 | x1.002 | - | x1.002 | x1.001 | x0.972 |
| blake3-servil-st / solo / MerkleTree / 262144 | 0.159 | 0.163 | x1.021 | level | 0 of 4 | x1.021 | - | x1.021 | x1.001 | x1.005 |
| blake3-servil-st / solo / MerkleTree / 65536 x 32 B | 0.308 | 0.308 | x1.000 | level | 3 of 4 | x1.000 | - | x1.000 | x1.000 | x1.099 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 32 B | 0.387 | 0.392 | x1.012 | level | 0 of 4 | x1.012 | - | x1.011 | x1.000 | x1.000 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 16 B | 0.698 | 0.703 | x1.007 | level | 0 of 4 | x1.007 | - | x1.008 | x1.000 | x1.187 |
| blake3-servil-st / solo / MerkleTree / 65536 x 48 B | 0.215 | 0.215 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.000 | x0.935 |
| blake3-servil-st / solo / MerkleTree / 1048576 x 48 B | 0.286 | 0.290 | x1.011 | level | 0 of 4 | x1.011 | - | x1.012 | x1.000 | x1.004 |
| blake3-servil-st / solo / InterleavedTurn / 256 | 0.244 | 0.243 | x0.997 | level | 3 of 4 | - | - | x0.998 | x1.001 | x0.958 |
| blake3-servil-st / solo / InterleavedTurn / 1024 x 1 KiB | 0.207 | 0.206 | x0.994 | level | 3 of 4 | - | - | x0.996 | x0.992 | x0.942 |
| blake3-servil-st / solo / IdleInterleavedTurn / 256 | 0.271 | 0.278 | x1.028 | level | 1 of 4 | - | - | x1.030 | x0.968 | x1.028 |
| blake3-servil-st / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.233 | 0.238 | x1.020 | level | 2 of 4 | - | - | x1.037 | x0.992 | x0.930 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 256 | 0.196 | 0.199 | x1.012 | level | 2 of 4 | - | - | x1.004 | x0.989 | x1.038 |
| blake3-servil-st / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.169 | 0.173 | x1.024 | level | 2 of 4 | - | - | x1.026 | x0.992 | x0.929 |
| blake3-servil-st / solo / ReceivingMessage / saturated | 0.0843 | 0.0839 | x0.996 | level | 3 of 4 | x0.996 | - | x0.997 | x1.001 | x0.971 |
| blake3-servil-st / solo / ReceivingMessage / 2 μs | 0.0923 | 0.0922 | x0.999 | level | 4 of 4 | x0.998 | - | x0.997 | x1.001 | x1.026 |
| blake3-servil-st / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 3 of 4 | x1.001 | - | x0.998 | x1.001 | x0.932 |
| blake3-servil-st / solo / IncrementalMessage / 64 B | 7.626 | 7.850 | x1.029 | level | 1 of 4 | - | - | x0.977 | x1.010 | x0.935 |
| blake3-servil-st / solo / IncrementalMessage / 1 KiB | 1.925 | 1.924 | x0.999 | level | 1 of 4 | - | - | x1.007 | x1.005 | x0.950 |
| blake3-servil-st / solo / IncrementalMessage / 4 KiB | 0.578 | 0.593 | x1.026 | level | 1 of 4 | - | - | x1.025 | x1.004 | x0.980 |
| blake3-servil-st / solo / LentIncrementalMessage / 64 B | 0.808 | 0.807 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.009 | x0.873 |
| blake3-servil-st / solo / LentIncrementalMessage / 1 KiB | 0.989 | 0.990 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x0.838 |
| blake3-servil-st / solo / LentIncrementalMessage / 4 KiB | 0.290 | 0.290 | x1.000 | level | 2 of 4 | x1.000 | - | x0.999 | x1.001 | x1.151 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 64 B | 0.757 | 0.761 | x1.006 | level | 0 of 4 | x1.006 | - | x1.004 | x1.013 | x0.949 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x1.034 |
| blake3-servil-st / solo / ContinuousKeyedMessages / 1 MiB | 0.0678 | 0.0680 | x1.004 | level | 0 of 4 | x1.004 | - | x1.004 | x1.000 | x1.022 |
| blake3-servil-st / solo / ContinuousLentMessages / 64 B | 0.723 | 0.726 | x1.005 | level | 0 of 4 | x1.005 | - | x1.004 | x1.015 | x0.646 |
| blake3-servil-st / solo / ContinuousLentMessages / 4 KiB | 0.282 | 0.281 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.001 | x1.345 |
| blake3-servil-st / solo / ContinuousLentMessages / 1 MiB | 0.0561 | 0.0560 | x0.997 | level | 2 of 4 | x0.997 | - | x0.997 | x1.000 | x1.548 |
| blake3-servil-mt / solo / OneMessage / 64 B | 7.010 | 7.635 | x1.089 | level | 2 of 4 | - | - | x1.072 | x1.017 | x0.987 |
| blake3-servil-mt / solo / OneMessage / 128 B | 4.075 | 4.157 | x1.020 | level | 2 of 4 | - | - | x1.017 | x1.009 | x1.024 |
| blake3-servil-mt / solo / OneMessage / 256 B | 2.794 | 2.852 | x1.021 | level | 1 of 4 | - | - | x1.028 | x1.012 | x1.032 |
| blake3-servil-mt / solo / OneMessage / 512 B | 1.908 | 1.905 | x0.999 | level | 2 of 4 | - | - | x1.008 | x1.008 | x1.015 |
| blake3-servil-mt / solo / OneMessage / 1 KiB | 1.522 | 1.518 | x0.997 | level | 2 of 4 | - | - | x0.991 | x1.002 | x0.984 |
| blake3-servil-mt / solo / OneMessage / 1536 B | 1.426 | 1.403 | x0.984 | level | 2 of 4 | - | - | x0.986 | x1.001 | x0.985 |
| blake3-servil-mt / solo / OneMessage / 2 KiB | 0.859 | 0.852 | x0.991 | level | 3 of 4 | - | - | x0.985 | x1.003 | x1.037 |
| blake3-servil-mt / solo / OneMessage / 2304 B | 1.037 | 1.024 | x0.988 | level | 3 of 4 | - | - | x0.984 | x1.003 | x1.022 |
| blake3-servil-mt / solo / OneMessage / 3 KiB | 0.738 | 0.737 | x0.999 | level | 2 of 4 | - | - | x1.004 | x1.001 | x0.988 |
| blake3-servil-mt / solo / OneMessage / 3839 B | 0.759 | 0.799 | x1.052 | level | 1 of 4 | - | - | x1.054 | x1.002 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 4 KiB | 0.460 | 0.477 | x1.037 | level | 2 of 4 | - | - | x1.041 | x1.001 | x1.028 |
| blake3-servil-mt / solo / OneMessage / 4470 B | 0.575 | 0.593 | x1.031 | level | 2 of 4 | - | - | x1.025 | x1.002 | x1.004 |
| blake3-servil-mt / solo / OneMessage / 7935 B | 0.601 | 0.591 | x0.984 | level | 3 of 4 | - | - | x0.989 | x1.001 | x1.010 |
| blake3-servil-mt / solo / OneMessage / 8 KiB | 0.368 | 0.371 | x1.007 | level | 2 of 4 | - | - | x1.010 | x1.001 | x1.006 |
| blake3-servil-mt / solo / OneMessage / 16 KiB | 0.225 | 0.225 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x0.988 |
| blake3-servil-mt / solo / OneMessage / 32 KiB | 0.197 | 0.186 | x0.948 | level | 3 of 4 | - | - | x0.963 | x1.001 | x0.985 |
| blake3-servil-mt / solo / OneMessage / 64 KiB | 0.143 | 0.137 | x0.960 | level | 3 of 4 | - | - | x0.961 | x1.000 | x0.949 |
| blake3-servil-mt / solo / OneMessage / 128 KiB | 0.115 | 0.113 | x0.985 | level | 2 of 4 | - | - | x0.985 | x1.000 | x0.899 |
| blake3-servil-mt / solo / OneMessage / 256 KiB | 0.102 | 0.102 | x0.996 | level | 3 of 4 | - | - | x0.995 | x1.000 | x0.876 |
| blake3-servil-mt / solo / OneMessage / 512 KiB | 0.0596 | 0.0620 | x1.041 | level | 1 of 4 | - | - | x1.035 | x0.939 | x0.981 |
| blake3-servil-mt / solo / OneMessage / 1 MiB | 0.0480 | 0.0489 | x1.019 | level | 1 of 4 | - | - | x1.015 | x0.990 | x0.986 |
| blake3-servil-mt / solo / OneMessage / 2 MiB | 0.0436 | 0.0433 | x0.994 | level | 2 of 4 | - | - | x0.996 | x0.993 | x0.979 |
| blake3-servil-mt / solo / OneMessage / 3 MiB | 0.0409 | 0.0412 | x1.006 | level | 1 of 4 | - | - | x1.004 | x0.993 | x0.983 |
| blake3-servil-mt / solo / OneMessage / 4 MiB | 0.0388 | 0.0393 | x1.012 | level | 1 of 4 | - | - | x1.011 | x1.000 | x0.994 |
| blake3-servil-mt / solo / OneMessage / 8 MiB | 0.0378 | 0.0382 | x1.010 | level | 2 of 4 | - | - | x1.009 | x0.988 | x0.993 |
| blake3-servil-mt / solo / OneMessage / 32 MiB | 0.0737 | 0.0745 | x1.011 | level | 1 of 4 | - | - | x1.011 | x0.998 | x1.002 |
| blake3-servil-mt / solo / OneMessage / 64 MiB | 0.0735 | 0.0742 | x1.011 | level | 0 of 4 | - | - | x1.010 | x0.996 | x1.001 |
| blake3-servil-mt / solo / OneMessage / 128 MiB | 0.0732 | 0.0736 | x1.004 | level | 2 of 4 | - | - | x1.005 | x1.001 | x1.001 |
| blake3-servil-mt / solo / ManyMessages / 1 | 623.236 | 635.274 | x1.019 | level | 1 of 4 | - | - | x1.035 | x1.006 | x0.979 |
| blake3-servil-mt / solo / ManyMessages / 2 | 280.652 | 250.845 | x0.894 | level | 3 of 4 | - | - | x0.899 | x1.005 | x0.931 |
| blake3-servil-mt / solo / ManyMessages / 3 | 226.989 | 200.098 | x0.882 | level | 3 of 4 | - | - | x0.887 | x1.006 | x0.923 |
| blake3-servil-mt / solo / ManyMessages / 4 | 140.068 | 132.093 | x0.943 | level | 3 of 4 | - | - | x0.955 | x1.018 | x0.930 |
| blake3-servil-mt / solo / ManyMessages / 6 | 110.855 | 97.891 | x0.883 | level | 3 of 4 | - | - | x0.913 | x1.011 | x0.968 |
| blake3-servil-mt / solo / ManyMessages / 8 | 105.738 | 104.973 | x0.993 | level | 1 of 4 | - | - | x1.002 | x1.017 | x0.976 |
| blake3-servil-mt / solo / ManyMessages / 12 | 84.903 | 78.256 | x0.922 | level | 4 of 4 | - | - | x0.931 | x1.001 | x0.963 |
| blake3-servil-mt / solo / ManyMessages / 16 | 60.136 | 58.533 | x0.973 | level | 2 of 4 | - | - | x0.985 | x0.997 | x0.975 |
| blake3-servil-mt / solo / ManyMessages / 24 | 50.760 | 49.652 | x0.978 | level | 2 of 4 | - | - | x1.005 | x0.999 | x0.989 |
| blake3-servil-mt / solo / ManyMessages / 32 | 33.295 | 30.718 | x0.923 | level | 4 of 4 | - | - | x0.956 | x1.000 | x0.976 |
| blake3-servil-mt / solo / ManyMessages / 48 | 23.810 | 22.134 | x0.930 | level | 4 of 4 | - | - | x0.938 | x0.999 | x0.972 |
| blake3-servil-mt / solo / ManyMessages / 64 | 19.724 | 18.034 | x0.914 | level | 4 of 4 | - | - | x0.939 | x0.996 | x0.972 |
| blake3-servil-mt / solo / ManyMessages / 128 | 13.827 | 13.249 | x0.958 | level | 4 of 4 | - | - | x0.970 | x1.000 | x0.966 |
| blake3-servil-mt / solo / ManyMessages / 256 | 10.726 | 10.318 | x0.962 | level | 3 of 4 | - | - | x0.963 | x1.000 | x0.964 |
| blake3-servil-mt / solo / ManyMessages / 512 | 9.099 | 9.051 | x0.995 | level | 3 of 4 | - | - | x0.980 | x1.000 | x0.912 |
| blake3-servil-mt / solo / ManyMessages / 1024 | 8.070 | 8.015 | x0.993 | level | 3 of 4 | - | - | x0.988 | x1.000 | x0.972 |
| blake3-servil-mt / solo / ManyMessages / 2048 | 7.589 | 7.615 | x1.003 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.905 |
| blake3-servil-mt / solo / ManyMessages / 4096 | 7.459 | 7.517 | x1.008 | level | 1 of 4 | - | - | x1.009 | x1.000 | x0.943 |
| blake3-servil-mt / solo / ManyMessages / 8192 | 3.281 | 3.313 | x1.010 | level | 1 of 4 | - | - | x1.001 | x0.982 | x0.959 |
| blake3-servil-mt / solo / ManyMessages / 16384 | 2.725 | 2.772 | x1.017 | level | 1 of 4 | - | - | x1.013 | x1.005 | x0.952 |
| blake3-servil-mt / solo / ManyMessages / 32768 | 2.648 | 2.635 | x0.995 | level | 2 of 4 | - | - | x0.993 | x0.981 | x0.938 |
| blake3-servil-mt / solo / ManyMessages / 65536 | 2.414 | 2.414 | x1.000 | level | 2 of 4 | - | - | x0.998 | x0.992 | x0.904 |
| blake3-servil-mt / solo / ManyMessages / 131072 | 2.413 | 2.449 | x1.015 | level | 1 of 4 | - | - | x1.015 | x1.000 | x0.965 |
| blake3-servil-mt / solo / ManyMessages / 262144 | 2.873 | 2.905 | x1.011 | level | 1 of 4 | - | - | x1.012 | x1.008 | x1.019 |
| blake3-servil-mt / solo / ManyLongMessages / 4 | 1692.584 | 1711.753 | x1.011 | level | 2 of 4 | - | - | x1.008 | x1.001 | x0.982 |
| blake3-servil-mt / solo / ManyLongMessages / 16 | 1385.001 | 622.441 | x0.449 | faster | 4 of 4 | - | - | x0.452 | x0.575 | x1.246 |
| blake3-servil-mt / solo / ManyLongMessages / 64 | 500.838 | 488.991 | x0.976 | level | 4 of 4 | - | - | x0.977 | x0.998 | x0.909 |
| blake3-servil-mt / solo / ManyLongMessages / 256 | 240.881 | 236.621 | x0.982 | level | 3 of 4 | - | - | x0.980 | x0.976 | x0.958 |
| blake3-servil-mt / solo / IdleOneMessage / 64 B | 3.499 | 3.539 | x1.011 | level | 1 of 4 | - | - | x1.005 | x1.006 | x0.977 |
| blake3-servil-mt / solo / IdleOneMessage / 128 B | 2.441 | 2.479 | x1.016 | level | 1 of 4 | - | - | x1.005 | x1.004 | x2.092 |
| blake3-servil-mt / solo / IdleOneMessage / 256 B | 1.925 | 1.958 | x1.017 | level | 1 of 4 | - | - | x1.002 | x1.003 | x1.374 |
| blake3-servil-mt / solo / IdleOneMessage / 512 B | 1.678 | 1.682 | x1.002 | level | 2 of 4 | - | - | x0.999 | x1.002 | x0.834 |
| blake3-servil-mt / solo / IdleOneMessage / 1 KiB | 1.534 | 1.545 | x1.007 | level | 1 of 4 | - | - | x0.999 | x1.001 | x0.749 |
| blake3-servil-mt / solo / IdleOneMessage / 1536 B | 1.162 | 1.148 | x0.988 | level | 3 of 4 | - | - | x0.997 | x0.998 | x0.813 |
| blake3-servil-mt / solo / IdleOneMessage / 2 KiB | 0.828 | 0.829 | x1.002 | level | 2 of 4 | - | - | x0.998 | x1.001 | x0.882 |
| blake3-servil-mt / solo / IdleOneMessage / 2304 B | 0.950 | 0.931 | x0.981 | level | 3 of 4 | - | - | x0.992 | x1.002 | x0.811 |
| blake3-servil-mt / solo / IdleOneMessage / 3 KiB | 0.594 | 0.601 | x1.013 | level | 0 of 4 | - | - | x1.000 | x1.000 | x1.308 |
| blake3-servil-mt / solo / IdleOneMessage / 3839 B | 0.494 | 0.494 | x1.001 | level | 2 of 4 | - | - | x1.005 | x1.001 | x1.019 |
| blake3-servil-mt / solo / IdleOneMessage / 4 KiB | 0.448 | 0.443 | x0.989 | level | 2 of 4 | - | - | x0.998 | x1.001 | x0.477 |
| blake3-servil-mt / solo / IdleOneMessage / 4470 B | 0.530 | 0.551 | x1.039 | level | 0 of 4 | - | - | x1.000 | x1.001 | x0.682 |
| blake3-servil-mt / solo / IdleOneMessage / 7935 B | 0.276 | 0.273 | x0.987 | level | 2 of 4 | - | - | x1.000 | x1.001 | x2.136 |
| blake3-servil-mt / solo / IdleOneMessage / 8 KiB | 0.261 | 0.258 | x0.990 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.283 |
| blake3-servil-mt / solo / IdleOneMessage / 16 KiB | 0.144 | 0.143 | x0.997 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.914 |
| blake3-servil-mt / solo / IdleOneMessage / 32 KiB | 0.0974 | 0.0991 | x1.017 | level | 0 of 4 | - | - | x1.005 | x1.000 | x1.612 |
| blake3-servil-mt / solo / IdleOneMessage / 64 KiB | 0.0903 | 0.0893 | x0.989 | level | 2 of 4 | - | - | x1.004 | x1.000 | x1.237 |
| blake3-servil-mt / solo / IdleOneMessage / 128 KiB | 0.0874 | 0.0859 | x0.982 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.704 |
| blake3-servil-mt / solo / IdleOneMessage / 256 KiB | 0.0878 | 0.0885 | x1.007 | level | 1 of 4 | - | - | x0.990 | x1.000 | x0.863 |
| blake3-servil-mt / solo / IdleOneMessage / 512 KiB | 0.0583 | 0.0612 | x1.049 | level | 0 of 4 | - | - | x1.043 | x0.987 | x0.961 |
| blake3-servil-mt / solo / IdleOneMessage / 1 MiB | 0.0513 | 0.0525 | x1.023 | level | 1 of 4 | - | - | x1.021 | x0.983 | x0.993 |
| blake3-servil-mt / solo / IdleOneMessage / 2 MiB | 0.0470 | 0.0466 | x0.991 | level | 3 of 4 | - | - | x1.014 | x1.030 | x0.971 |
| blake3-servil-mt / solo / IdleOneMessage / 3 MiB | 0.0441 | 0.0445 | x1.009 | level | 1 of 4 | - | - | x1.011 | x1.001 | x0.964 |
| blake3-servil-mt / solo / IdleOneMessage / 4 MiB | 0.0423 | 0.0423 | x1.000 | level | 3 of 4 | - | - | x1.013 | x1.010 | x0.971 |
| blake3-servil-mt / solo / IdleOneMessage / 8 MiB | 0.0390 | 0.0395 | x1.013 | level | 1 of 4 | - | - | x1.009 | x1.003 | x1.002 |
| blake3-servil-mt / solo / IdleOneMessage / 32 MiB | 0.0685 | 0.0694 | x1.014 | level | 0 of 4 | - | - | x1.021 | x1.001 | x1.000 |
| blake3-servil-mt / solo / IdleOneMessage / 64 MiB | 0.0724 | 0.0733 | x1.011 | level | 1 of 4 | - | - | x1.009 | x1.003 | x1.002 |
| blake3-servil-mt / solo / IdleOneMessage / 128 MiB | 0.0729 | 0.0732 | x1.005 | level | 2 of 4 | - | - | x1.005 | x1.000 | x1.000 |
| blake3-servil-mt / solo / IdleManyMessages / 1 | 238.970 | 236.156 | x0.988 | level | 3 of 4 | - | - | x1.004 | x1.008 | x1.078 |
| blake3-servil-mt / solo / IdleManyMessages / 2 | 121.462 | 120.390 | x0.991 | level | 3 of 4 | - | - | x0.999 | x0.998 | x0.987 |
| blake3-servil-mt / solo / IdleManyMessages / 3 | 104.499 | 102.720 | x0.983 | level | 3 of 4 | - | - | x0.999 | x0.998 | x0.719 |
| blake3-servil-mt / solo / IdleManyMessages / 4 | 62.481 | 61.796 | x0.989 | level | 2 of 4 | - | - | x0.995 | x0.998 | x0.428 |
| blake3-servil-mt / solo / IdleManyMessages / 6 | 52.651 | 53.384 | x1.014 | level | 1 of 4 | - | - | x1.001 | x0.998 | x1.144 |
| blake3-servil-mt / solo / IdleManyMessages / 8 | 32.237 | 33.965 | x1.054 | level | 1 of 4 | - | - | x1.016 | x0.998 | x1.443 |
| blake3-servil-mt / solo / IdleManyMessages / 12 | 29.459 | 29.852 | x1.013 | level | 2 of 4 | - | - | x1.011 | x0.999 | x0.563 |
| blake3-servil-mt / solo / IdleManyMessages / 16 | 17.262 | 17.593 | x1.019 | level | 2 of 4 | - | - | x1.006 | x0.998 | x1.127 |
| blake3-servil-mt / solo / IdleManyMessages / 24 | 15.987 | 16.548 | x1.035 | level | 1 of 4 | - | - | x1.019 | x0.999 | x2.925 |
| blake3-servil-mt / solo / IdleManyMessages / 32 | 12.195 | 12.506 | x1.026 | level | 2 of 4 | - | - | x1.008 | x0.999 | x0.892 |
| blake3-servil-mt / solo / IdleManyMessages / 48 | 10.783 | 10.773 | x0.999 | level | 1 of 4 | - | - | x1.011 | x0.999 | x0.850 |
| blake3-servil-mt / solo / IdleManyMessages / 64 | 9.871 | 10.029 | x1.016 | level | 1 of 4 | - | - | x1.003 | x0.999 | x0.921 |
| blake3-servil-mt / solo / IdleManyMessages / 128 | 8.763 | 8.680 | x0.991 | level | 3 of 4 | - | - | x1.000 | x0.999 | x0.640 |
| blake3-servil-mt / solo / IdleManyMessages / 256 | 8.080 | 8.149 | x1.009 | level | 3 of 4 | - | - | x0.999 | x1.000 | x0.586 |
| blake3-servil-mt / solo / IdleManyMessages / 512 | 7.719 | 7.624 | x0.988 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.261 |
| blake3-servil-mt / solo / IdleManyMessages / 1024 | 7.604 | 7.527 | x0.990 | level | 3 of 4 | - | - | x0.997 | x0.999 | x0.656 |
| blake3-servil-mt / solo / IdleManyMessages / 2048 | 7.500 | 7.586 | x1.011 | level | 1 of 4 | - | - | x0.998 | x1.000 | x1.001 |
| blake3-servil-mt / solo / IdleManyMessages / 4096 | 7.794 | 7.770 | x0.997 | level | 2 of 4 | - | - | x0.997 | x1.000 | x1.032 |
| blake3-servil-mt / solo / IdleManyMessages / 8192 | 3.411 | 3.380 | x0.991 | level | 3 of 4 | - | - | x0.998 | x1.005 | x0.969 |
| blake3-servil-mt / solo / IdleManyMessages / 16384 | 2.996 | 3.000 | x1.001 | level | 2 of 4 | - | - | x0.985 | x0.987 | x0.968 |
| blake3-servil-mt / solo / IdleManyMessages / 32768 | 3.024 | 2.969 | x0.982 | level | 3 of 4 | - | - | x0.988 | x1.023 | x0.948 |
| blake3-servil-mt / solo / IdleManyMessages / 65536 | 2.597 | 2.554 | x0.983 | level | 3 of 4 | - | - | x0.989 | x1.005 | x0.938 |
| blake3-servil-mt / solo / IdleManyMessages / 131072 | 2.446 | 2.483 | x1.015 | level | 1 of 4 | - | - | x1.001 | x0.991 | x0.978 |
| blake3-servil-mt / solo / IdleManyMessages / 262144 | 3.396 | 3.469 | x1.022 | level | 2 of 4 | - | - | x1.026 | x1.001 | x1.004 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 B | 2.441 | 2.453 | x1.005 | level | 2 of 4 | - | - | x1.001 | x1.005 | x0.931 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 B | 1.696 | 1.710 | x1.008 | level | 0 of 4 | - | - | x1.003 | x1.004 | x1.298 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 B | 1.358 | 1.365 | x1.005 | level | 0 of 4 | - | - | x1.003 | x1.003 | x0.797 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 B | 1.168 | 1.169 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.002 | x0.424 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 KiB | 1.082 | 1.081 | x0.999 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.676 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1536 B | 0.812 | 0.810 | x0.998 | level | 3 of 4 | - | - | x0.999 | x0.998 | x0.505 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 KiB | 0.586 | 0.585 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.001 | x0.957 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2304 B | 0.655 | 0.651 | x0.993 | level | 4 of 4 | - | - | x0.993 | x1.002 | x0.859 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 KiB | 0.420 | 0.419 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.793 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3839 B | 0.342 | 0.343 | x1.002 | level | 2 of 4 | - | - | x1.003 | x1.001 | x1.558 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 KiB | 0.313 | 0.312 | x0.998 | level | 2 of 4 | - | - | x0.999 | x1.001 | x0.693 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4470 B | 0.384 | 0.384 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.809 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 7935 B | 0.194 | 0.193 | x0.996 | level | 3 of 4 | - | - | x0.996 | x1.000 | x0.915 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 KiB | 0.180 | 0.180 | x1.002 | level | 2 of 4 | - | - | x1.001 | x1.000 | x0.786 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 16 KiB | 0.101 | 0.101 | x1.004 | level | 0 of 4 | - | - | x1.003 | x1.000 | x1.170 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 KiB | 0.0708 | 0.0706 | x0.997 | level | 3 of 4 | - | - | x0.998 | x1.000 | x0.614 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 KiB | 0.0655 | 0.0655 | x0.999 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.385 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 KiB | 0.0631 | 0.0630 | x0.998 | level | 2 of 4 | - | - | x1.000 | x1.000 | x1.116 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 256 KiB | 0.0625 | 0.0621 | x0.994 | level | 3 of 4 | - | - | x0.994 | x1.000 | x1.162 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 512 KiB | 0.0484 | 0.0488 | x1.008 | level | 2 of 4 | - | - | x1.014 | x1.002 | x0.953 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 1 MiB | 0.0437 | 0.0444 | x1.015 | level | 1 of 4 | - | - | x1.013 | x0.970 | x0.987 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 2 MiB | 0.0362 | 0.0372 | x1.028 | level | 0 of 4 | - | - | x1.028 | x1.028 | x0.987 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 3 MiB | 0.0324 | 0.0330 | x1.019 | level | 0 of 4 | - | - | x1.016 | x0.972 | x0.994 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 4 MiB | 0.0311 | 0.0312 | x1.003 | level | 1 of 4 | - | - | x1.001 | x0.996 | x1.002 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 8 MiB | 0.0293 | 0.0299 | x1.022 | level | 1 of 4 | - | - | x1.020 | x1.002 | x1.002 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 32 MiB | 0.0690 | 0.0699 | x1.013 | level | 0 of 4 | - | - | x1.013 | x1.002 | x1.001 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 64 MiB | 0.0731 | 0.0740 | x1.012 | level | 0 of 4 | - | - | x1.011 | x1.000 | x1.002 |
| blake3-servil-mt / solo / BriefIdleOneMessage / 128 MiB | 0.0733 | 0.0736 | x1.004 | level | 2 of 4 | - | - | x1.004 | x0.999 | x1.001 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1 | 166.676 | 167.485 | x1.005 | level | 2 of 4 | - | - | x0.999 | x1.008 | x1.096 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2 | 83.907 | 83.484 | x0.995 | level | 3 of 4 | - | - | x0.998 | x0.998 | x1.039 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 3 | 72.391 | 72.638 | x1.003 | level | 1 of 4 | - | - | x1.000 | x0.998 | x1.212 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4 | 42.401 | 42.486 | x1.002 | level | 2 of 4 | - | - | x1.000 | x0.998 | x0.901 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 6 | 36.885 | 36.986 | x1.003 | level | 2 of 4 | - | - | x1.001 | x0.998 | x1.228 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8 | 22.656 | 23.572 | x1.040 | level | 1 of 4 | - | - | x1.021 | x0.998 | x0.800 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 12 | 20.539 | 21.064 | x1.026 | level | 2 of 4 | - | - | x1.017 | x0.999 | x0.962 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16 | 11.975 | 12.121 | x1.012 | level | 2 of 4 | - | - | x1.004 | x0.998 | x1.294 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 24 | 11.064 | 11.423 | x1.032 | level | 0 of 4 | - | - | x1.020 | x0.998 | x0.840 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32 | 8.517 | 8.596 | x1.009 | level | 1 of 4 | - | - | x1.008 | x1.000 | x1.544 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 48 | 7.371 | 7.426 | x1.007 | level | 2 of 4 | - | - | x1.005 | x0.999 | x0.950 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 64 | 6.777 | 6.837 | x1.009 | level | 1 of 4 | - | - | x1.007 | x1.000 | x0.738 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 128 | 5.979 | 5.995 | x1.003 | level | 1 of 4 | - | - | x1.002 | x0.999 | x1.018 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 256 | 5.663 | 5.676 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.000 | x0.934 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 512 | 5.443 | 5.445 | x1.000 | level | 2 of 4 | - | - | x1.001 | x1.000 | x1.870 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 1024 | 5.365 | 5.354 | x0.998 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.028 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 2048 | 5.347 | 5.326 | x0.996 | level | 3 of 4 | - | - | x1.000 | x1.000 | x1.153 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 4096 | 5.420 | 5.399 | x0.996 | level | 3 of 4 | - | - | x0.998 | x1.000 | x1.030 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 8192 | 2.821 | 2.821 | x1.000 | level | 1 of 4 | - | - | x0.995 | x0.998 | x0.969 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 16384 | 2.424 | 2.427 | x1.001 | level | 2 of 4 | - | - | x0.999 | x1.009 | x0.972 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 32768 | 2.265 | 2.211 | x0.976 | level | 3 of 4 | - | - | x0.973 | x0.997 | x0.960 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 65536 | 1.870 | 1.865 | x0.997 | level | 2 of 4 | - | - | x0.996 | x1.001 | x0.960 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 131072 | 1.809 | 1.836 | x1.015 | level | 1 of 4 | - | - | x1.015 | x0.987 | x0.986 |
| blake3-servil-mt / solo / BriefIdleManyMessages / 262144 | 2.313 | 2.356 | x1.018 | level | 1 of 4 | - | - | x1.017 | x0.993 | x1.014 |
| blake3-servil-mt / solo / ContinuousMessages / 64 B | 0.370 | 0.348 | x0.941 | level | 4 of 4 | x0.985 | - | x0.943 | x0.960 | x1.044 |
| blake3-servil-mt / solo / ContinuousMessages / 128 B | 0.183 | 0.176 | x0.959 | level | 3 of 4 | x1.018 | - | x0.960 | x0.960 | x0.999 |
| blake3-servil-mt / solo / ContinuousMessages / 256 B | 0.0982 | 0.0942 | x0.959 | level | 4 of 4 | x0.950 | - | x0.957 | x0.961 | x0.911 |
| blake3-servil-mt / solo / ContinuousMessages / 512 B | 0.0527 | 0.0500 | x0.948 | level | 4 of 4 | x1.096 | - | x0.944 | x0.961 | x1.016 |
| blake3-servil-mt / solo / ContinuousMessages / 1 KiB | 0.0401 | 0.0412 | x1.027 | level | 1 of 4 | x1.084 | - | x1.024 | x0.965 | x1.001 |
| blake3-servil-mt / solo / ContinuousMessages / 4 KiB | 0.0360 | 0.0358 | x0.993 | level | 2 of 4 | x1.106 | - | x0.980 | x0.968 | x0.986 |
| blake3-servil-mt / solo / ContinuousMessages / 16 KiB | 0.0302 | 0.0306 | x1.013 | level | 2 of 4 | x1.045 | - | x1.000 | x0.981 | x0.993 |
| blake3-servil-mt / solo / ContinuousMessages / 64 KiB | 0.0278 | 0.0275 | x0.991 | level | 2 of 4 | x0.999 | - | x0.987 | x1.008 | x0.989 |
| blake3-servil-mt / solo / ContinuousMessages / 256 KiB | 0.0272 | 0.0271 | x0.997 | level | 2 of 4 | x1.009 | - | x0.994 | x1.005 | x1.001 |
| blake3-servil-mt / solo / ContinuousMessages / 1 MiB | 0.0246 | 0.0244 | x0.991 | level | 4 of 4 | x1.041 | - | x0.992 | x1.004 | x1.001 |
| blake3-servil-mt / solo / ContinuousMessages / 4 MiB | 0.0251 | 0.0251 | x0.997 | level | 3 of 4 | x1.071 | - | x0.997 | x1.004 | x0.999 |
| blake3-servil-mt / solo / ContinuousMessages / 16 MiB | 0.0258 | 0.0255 | x0.989 | level | 3 of 4 | x1.008 | - | x0.990 | x1.004 | x1.010 |
| blake3-servil-mt / solo / ContinuousMessages / 64 MiB | 0.0313 | 0.0312 | x0.996 | level | 2 of 4 | x0.991 | - | x0.997 | x1.004 | x0.997 |
| blake3-servil-mt / solo / ContinuousBatches / 16 | 2.891 | 2.874 | x0.994 | level | 3 of 4 | x1.032 | - | x0.996 | x0.962 | x1.013 |
| blake3-servil-mt / solo / ContinuousBatches / 64 | 1.885 | 1.897 | x1.006 | level | 0 of 4 | x1.004 | - | x1.004 | x0.973 | x1.017 |
| blake3-servil-mt / solo / ContinuousBatches / 256 | 2.174 | 2.160 | x0.994 | level | 2 of 4 | x0.995 | - | x0.993 | x0.984 | x1.000 |
| blake3-servil-mt / solo / ContinuousBatches / 1024 | 1.864 | 1.873 | x1.004 | level | 1 of 4 | x1.029 | - | x1.003 | x0.999 | x1.005 |
| blake3-servil-mt / solo / ContinuousBatches / 4096 | 2.060 | 2.081 | x1.010 | level | 1 of 4 | x0.996 | - | x1.001 | x0.999 | x0.995 |
| blake3-servil-mt / solo / ContinuousBatches / 16384 | 2.143 | 2.114 | x0.986 | level | 3 of 4 | x0.994 | - | x0.997 | x0.999 | x1.000 |
| blake3-servil-mt / solo / ContinuousBatches / 65536 | 1.758 | 1.741 | x0.991 | level | 3 of 4 | x1.002 | - | x0.983 | x0.998 | x0.982 |
| blake3-servil-mt / solo / LentMessages / 64 B | 0.748 | 0.749 | x1.001 | level | 1 of 4 | x1.001 | - | x1.002 | x1.012 | x2.136 |
| blake3-servil-mt / solo / LentMessages / 128 B | 0.857 | 0.858 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x1.007 | x0.662 |
| blake3-servil-mt / solo / LentMessages / 256 B | 0.915 | 0.917 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.004 | x1.368 |
| blake3-servil-mt / solo / LentMessages / 512 B | 0.945 | 0.944 | x0.999 | level | 3 of 4 | x0.999 | - | x0.999 | x1.002 | x1.713 |
| blake3-servil-mt / solo / LentMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x1.001 | x0.700 |
| blake3-servil-mt / solo / LentMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 0 of 4 | x1.001 | - | x1.001 | x1.001 | x1.253 |
| blake3-servil-mt / solo / LentMessages / 16 KiB | 0.0911 | 0.0909 | x0.998 | level | 2 of 4 | x0.998 | - | x0.998 | x1.000 | x1.429 |
| blake3-servil-mt / solo / LentMessages / 64 KiB | 0.0652 | 0.0652 | x1.000 | level | 3 of 4 | x1.000 | - | x0.999 | x1.000 | x1.287 |
| blake3-servil-mt / solo / LentMessages / 256 KiB | 0.0621 | 0.0615 | x0.991 | level | 4 of 4 | x0.991 | - | x0.991 | x1.000 | x0.405 |
| blake3-servil-mt / solo / LentMessages / 1 MiB | 0.0387 | 0.0389 | x1.005 | level | 2 of 4 | x1.014 | - | x1.001 | x1.047 | x0.990 |
| blake3-servil-mt / solo / LentMessages / 4 MiB | 0.0321 | 0.0326 | x1.014 | level | 1 of 4 | x1.024 | - | x0.996 | x1.009 | x1.023 |
| blake3-servil-mt / solo / LentMessages / 16 MiB | 0.0296 | 0.0296 | x1.000 | level | 2 of 4 | x1.005 | - | x1.011 | x1.007 | x1.001 |
| blake3-servil-mt / solo / LentMessages / 64 MiB | 0.0729 | 0.0735 | x1.007 | level | 2 of 4 | x0.998 | - | x1.008 | x0.999 | x1.002 |
| blake3-servil-mt / solo / Interleaved / 256 | 0.109 | 0.109 | x1.001 | level | 1 of 4 | x1.001 | - | x1.001 | x0.999 | x1.010 |
| blake3-servil-mt / solo / Collection / git objects | 0.0174 | 0.0174 | x0.999 | level | 3 of 4 | x1.001 | - | x1.005 | x0.997 | x1.007 |
| blake3-servil-mt / solo / Collection / Nix files | 0.0176 | 0.0176 | x1.001 | level | 1 of 4 | x1.002 | - | x1.011 | x1.007 | x1.023 |
| blake3-servil-mt / solo / LentBatches / 16 | 6.097 | 6.059 | x0.994 | level | 3 of 4 | x0.994 | - | x0.994 | x0.998 | x0.988 |
| blake3-servil-mt / solo / LentBatches / 64 | 5.324 | 5.322 | x1.000 | level | 2 of 4 | x1.000 | - | x1.000 | x0.999 | x1.172 |
| blake3-servil-mt / solo / LentBatches / 256 | 5.354 | 5.314 | x0.993 | level | 3 of 4 | x0.993 | - | x0.992 | x1.000 | x0.944 |
| blake3-servil-mt / solo / LentBatches / 1024 | 5.656 | 5.630 | x0.995 | level | 4 of 4 | x0.995 | - | x0.995 | x1.000 | x0.935 |
| blake3-servil-mt / solo / LentBatches / 4096 | 5.560 | 5.511 | x0.991 | level | 3 of 4 | x0.991 | - | x0.992 | x1.000 | x0.864 |
| blake3-servil-mt / solo / LentBatches / 16384 | 2.684 | 2.670 | x0.995 | level | 3 of 4 | x1.012 | - | x0.999 | x1.002 | x1.001 |
| blake3-servil-mt / solo / LentBatches / 65536 | 2.308 | 2.265 | x0.981 | level | 2 of 4 | x0.984 | - | x1.009 | x1.004 | x1.043 |
| blake3-servil-mt / solo / ContinuousCollection / git objects | 0.0353 | 0.0350 | x0.991 | level | 3 of 4 | x1.016 | - | x0.992 | x0.989 | x1.008 |
| blake3-servil-mt / solo / ContinuousCollection / Nix files | 0.0338 | 0.0338 | x0.998 | level | 1 of 4 | x0.996 | - | x1.005 | x0.989 | x0.997 |
| blake3-servil-mt / solo / MerkleTree / 1024 | 0.0997 | 0.0998 | x1.001 | level | 2 of 4 | x1.001 | - | x1.001 | x1.001 | x0.478 |
| blake3-servil-mt / solo / MerkleTree / 4096 | 0.0576 | 0.0574 | x0.996 | level | 2 of 4 | x1.005 | - | x1.004 | x1.000 | x1.020 |
| blake3-servil-mt / solo / MerkleTree / 16384 | 0.0463 | 0.0465 | x1.006 | level | 1 of 4 | x1.022 | - | x1.003 | x1.005 | x0.905 |
| blake3-servil-mt / solo / MerkleTree / 65536 | 0.0408 | 0.0411 | x1.007 | level | 2 of 4 | x1.000 | - | x1.010 | x0.997 | x1.020 |
| blake3-servil-mt / solo / MerkleTree / 262144 | 0.0897 | 0.0909 | x1.014 | level | 1 of 4 | x1.004 | - | x1.014 | x1.000 | x1.014 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 32 B | 0.0793 | 0.0805 | x1.014 | level | 1 of 4 | x1.012 | - | x1.007 | x1.004 | x1.082 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 32 B | 0.179 | 0.180 | x1.007 | level | 1 of 4 | x1.003 | - | x1.007 | x1.001 | x1.003 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 16 B | 0.270 | 0.271 | x1.003 | level | 1 of 4 | x1.003 | - | x1.001 | x1.006 | x1.085 |
| blake3-servil-mt / solo / MerkleTree / 65536 x 48 B | 0.0585 | 0.0579 | x0.989 | level | 3 of 4 | x0.997 | - | x1.005 | x1.003 | x1.036 |
| blake3-servil-mt / solo / MerkleTree / 1048576 x 48 B | 0.148 | 0.149 | x1.004 | level | 2 of 4 | x1.000 | - | x1.004 | x1.004 | x1.002 |
| blake3-servil-mt / solo / InterleavedTurn / 256 | 0.279 | 0.280 | x1.004 | level | 1 of 4 | - | - | x0.996 | x0.991 | x0.943 |
| blake3-servil-mt / solo / InterleavedTurn / 1024 x 1 KiB | 0.143 | 0.156 | x1.089 | level | 1 of 4 | - | - | x1.092 | x0.983 | x0.964 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 256 | 0.238 | 0.255 | x1.072 | level | 1 of 4 | - | - | x1.069 | x1.018 | x1.002 |
| blake3-servil-mt / solo / IdleInterleavedTurn / 1024 x 1 KiB | 0.181 | 0.214 | x1.179 | level | 1 of 4 | - | - | x1.197 | x0.983 | x0.969 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 256 | 0.201 | 0.205 | x1.023 | level | 2 of 4 | - | - | x1.023 | x0.989 | x1.020 |
| blake3-servil-mt / solo / BriefIdleInterleavedTurn / 1024 x 1 KiB | 0.135 | 0.151 | x1.116 | level | 1 of 4 | - | - | x1.119 | x0.983 | x0.943 |
| blake3-servil-mt / solo / ReceivingMessage / saturated | 0.0276 | 0.0277 | x1.001 | level | 2 of 4 | x0.969 | - | x1.001 | x1.001 | x0.993 |
| blake3-servil-mt / solo / ReceivingMessage / 2 μs | 0.0922 | 0.0922 | x1.000 | level | 2 of 4 | x1.006 | - | x1.004 | x1.002 | x0.993 |
| blake3-servil-mt / solo / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 1 of 4 | x1.003 | - | x0.991 | x1.004 | x0.980 |
| blake3-servil-mt / solo / IncrementalMessage / 64 B | 8.813 | 9.049 | x1.027 | level | 2 of 4 | - | - | x1.010 | x1.009 | x0.932 |
| blake3-servil-mt / solo / IncrementalMessage / 1 KiB | 1.791 | 1.765 | x0.985 | level | 2 of 4 | - | - | x0.991 | x1.007 | x0.937 |
| blake3-servil-mt / solo / IncrementalMessage / 4 KiB | 0.583 | 0.585 | x1.004 | level | 2 of 4 | - | - | x1.000 | x1.002 | x0.999 |
| blake3-servil-mt / solo / LentIncrementalMessage / 64 B | 0.780 | 0.837 | x1.073 | level | 2 of 4 | x1.073 | - | x1.073 | x1.003 | x1.030 |
| blake3-servil-mt / solo / LentIncrementalMessage / 1 KiB | 0.989 | 0.990 | x1.002 | level | 0 of 4 | x1.002 | - | x1.002 | x1.001 | x1.390 |
| blake3-servil-mt / solo / LentIncrementalMessage / 4 KiB | 0.290 | 0.290 | x0.998 | level | 4 of 4 | x0.998 | - | x0.999 | x1.001 | x0.845 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 64 B | 4.290 | 4.198 | x0.978 | level | 4 of 4 | x0.981 | - | x0.969 | x0.944 | x1.050 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 4 KiB | 0.0613 | 0.0614 | x1.001 | level | 2 of 4 | x1.020 | - | x0.978 | x0.957 | x1.020 |
| blake3-servil-mt / solo / ContinuousKeyedMessages / 1 MiB | 0.0247 | 0.0247 | x1.000 | level | 1 of 4 | x1.045 | - | x1.001 | x1.004 | x1.004 |
| blake3-servil-mt / solo / ContinuousLentMessages / 64 B | 0.294 | 0.287 | x0.978 | level | 2 of 4 | x1.510 | - | x0.970 | x0.952 | x1.113 |
| blake3-servil-mt / solo / ContinuousLentMessages / 4 KiB | 0.0212 | 0.0212 | x1.000 | level | 1 of 4 | x1.021 | - | x0.994 | x0.964 | x0.968 |
| blake3-servil-mt / solo / ContinuousLentMessages / 1 MiB | 0.00800 | 0.00797 | x0.996 | level | 2 of 4 | x0.979 | - | x1.005 | x1.004 | x1.235 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 B | 0.336 | 0.322 | x0.961 | level | 4 of 4 | - | - | x0.959 | x0.960 | x0.998 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 128 B | 0.177 | 0.172 | x0.970 | level | 3 of 4 | - | - | x0.957 | x0.960 | x0.961 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 B | 0.0964 | 0.0936 | x0.971 | level | 3 of 4 | - | - | x0.970 | x0.961 | x0.962 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 512 B | 0.0600 | 0.0608 | x1.014 | level | 1 of 4 | - | - | x1.017 | x0.961 | x1.010 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 KiB | 0.0478 | 0.0500 | x1.046 | level | 2 of 4 | - | - | x1.030 | x0.965 | x1.050 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 KiB | 0.0625 | 0.0626 | x1.001 | level | 1 of 4 | - | - | x1.031 | x1.051 | x0.955 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 KiB | 0.0384 | 0.0381 | x0.993 | level | 2 of 4 | - | - | x1.000 | x0.975 | x0.995 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 KiB | 0.0330 | 0.0329 | x0.996 | level | 3 of 4 | - | - | x0.989 | x1.008 | x1.026 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 256 KiB | 0.0322 | 0.0330 | x1.025 | level | 0 of 4 | - | - | x1.017 | x1.005 | x0.996 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 1 MiB | 0.0328 | 0.0333 | x1.016 | level | 1 of 4 | - | - | x1.025 | x1.004 | x1.006 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 4 MiB | 0.0330 | 0.0339 | x1.026 | level | 0 of 4 | - | - | x1.024 | x1.004 | x0.999 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 16 MiB | 0.0390 | 0.0402 | x1.032 | level | 1 of 4 | - | - | x1.025 | x1.004 | x1.013 |
| blake3-servil-mt / shared-one-cache / ContinuousMessages / 64 MiB | 0.0441 | 0.0459 | x1.040 | level | 1 of 4 | - | - | x1.042 | x1.004 | x0.950 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16 | 3.517 | 3.561 | x1.012 | level | 1 of 4 | - | - | x1.001 | x0.963 | x1.021 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 64 | 2.528 | 2.595 | x1.026 | level | 1 of 4 | - | - | x1.030 | x0.973 | x1.030 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 256 | 2.589 | 2.642 | x1.020 | level | 2 of 4 | - | - | x1.023 | x0.985 | x1.010 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 1024 | 2.366 | 2.401 | x1.015 | level | 2 of 4 | - | - | x1.010 | x0.998 | x1.031 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 4096 | 2.797 | 2.776 | x0.992 | level | 2 of 4 | - | - | x1.003 | x1.002 | x1.012 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 16384 | 2.507 | 2.479 | x0.989 | level | 3 of 4 | - | - | x1.031 | x1.000 | x1.056 |
| blake3-servil-mt / shared-one-cache / ContinuousBatches / 65536 | 2.247 | 2.278 | x1.014 | level | 2 of 4 | - | - | x0.982 | x1.002 | x0.980 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 B | 0.747 | 0.749 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.012 | x1.115 |
| blake3-servil-mt / shared-one-cache / LentMessages / 128 B | 0.857 | 0.858 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.007 | x0.755 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 B | 0.915 | 0.916 | x1.002 | level | 0 of 4 | - | - | x1.002 | x1.004 | x1.452 |
| blake3-servil-mt / shared-one-cache / LentMessages / 512 B | 0.945 | 0.944 | x0.999 | level | 2 of 4 | - | - | x0.999 | x1.002 | x0.943 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 KiB | 0.963 | 0.963 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.001 | x0.923 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 KiB | 0.285 | 0.285 | x1.001 | level | 1 of 4 | - | - | x1.001 | x1.001 | x1.202 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 KiB | 0.0912 | 0.0909 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.975 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 KiB | 0.0655 | 0.0653 | x0.997 | level | 4 of 4 | - | - | x0.997 | x1.000 | x0.937 |
| blake3-servil-mt / shared-one-cache / LentMessages / 256 KiB | 0.0618 | 0.0621 | x1.004 | level | 2 of 4 | - | - | x0.998 | x1.000 | x1.099 |
| blake3-servil-mt / shared-one-cache / LentMessages / 1 MiB | 0.0441 | 0.0465 | x1.056 | level | 2 of 4 | - | - | x1.013 | x1.024 | x1.011 |
| blake3-servil-mt / shared-one-cache / LentMessages / 4 MiB | 0.0386 | 0.0380 | x0.984 | level | 3 of 4 | - | - | x1.000 | x0.997 | x1.012 |
| blake3-servil-mt / shared-one-cache / LentMessages / 16 MiB | 0.0718 | 0.0715 | x0.997 | level | 2 of 4 | - | - | x0.998 | x1.002 | x0.987 |
| blake3-servil-mt / shared-one-cache / LentMessages / 64 MiB | 0.131 | 0.131 | x1.003 | level | 2 of 4 | - | - | x0.993 | x1.022 | x1.003 |
| blake3-servil-mt / shared-one-cache / Interleaved / 256 | 0.109 | 0.109 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.998 | x1.017 |
| blake3-servil-mt / shared-one-cache / Collection / git objects | 0.0388 | 0.0434 | x1.120 | level | 0 of 4 | - | - | x1.163 | x1.158 | x1.107 |
| blake3-servil-mt / shared-one-cache / Collection / Nix files | 0.0379 | 0.0360 | x0.949 | level | 4 of 4 | - | - | x1.109 | x1.082 | x1.088 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16 | 6.054 | 6.095 | x1.007 | level | 0 of 4 | - | - | x1.007 | x0.998 | x1.205 |
| blake3-servil-mt / shared-one-cache / LentBatches / 64 | 5.339 | 5.341 | x1.000 | level | 2 of 4 | - | - | x1.000 | x0.999 | x1.007 |
| blake3-servil-mt / shared-one-cache / LentBatches / 256 | 5.273 | 5.271 | x1.000 | level | 2 of 4 | - | - | x0.999 | x1.000 | x0.974 |
| blake3-servil-mt / shared-one-cache / LentBatches / 1024 | 5.624 | 5.622 | x1.000 | level | 3 of 4 | - | - | x1.000 | x1.000 | x0.788 |
| blake3-servil-mt / shared-one-cache / LentBatches / 4096 | 5.490 | 5.485 | x0.999 | level | 3 of 4 | - | - | x0.999 | x1.000 | x1.432 |
| blake3-servil-mt / shared-one-cache / LentBatches / 16384 | 2.991 | 3.185 | x1.065 | level | 0 of 4 | - | - | x0.996 | x0.984 | x1.007 |
| blake3-servil-mt / shared-one-cache / LentBatches / 65536 | 2.453 | 2.661 | x1.084 | level | 0 of 4 | - | - | x0.988 | x1.001 | x0.963 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / git objects | 0.0521 | 0.0509 | x0.977 | level | 3 of 4 | - | - | x0.957 | x0.991 | x1.029 |
| blake3-servil-mt / shared-one-cache / ContinuousCollection / Nix files | 0.0508 | 0.0497 | x0.978 | level | 3 of 4 | - | - | x0.971 | x0.989 | x0.999 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1024 | 0.0996 | 0.0997 | x1.001 | level | 0 of 4 | - | - | x1.001 | x1.001 | x0.962 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 4096 | 0.0620 | 0.0652 | x1.051 | level | 2 of 4 | - | - | x0.991 | x0.988 | x1.010 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 16384 | 0.0497 | 0.0501 | x1.008 | level | 1 of 4 | - | - | x0.989 | x0.971 | x1.003 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 | 0.119 | 0.119 | x1.004 | level | 1 of 4 | - | - | x0.998 | x0.987 | x1.012 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 262144 | 0.183 | 0.183 | x1.002 | level | 2 of 4 | - | - | x0.994 | x1.004 | x1.000 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 32 B | 0.0934 | 0.0930 | x0.996 | level | 2 of 4 | - | - | x0.994 | x1.004 | x0.978 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 32 B | 0.347 | 0.347 | x1.002 | level | 1 of 4 | - | - | x1.011 | x1.027 | x0.997 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 16 B | 0.541 | 0.545 | x1.008 | level | 1 of 4 | - | - | x1.000 | x1.054 | x1.031 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 65536 x 48 B | 0.0673 | 0.0682 | x1.013 | level | 2 of 4 | - | - | x1.009 | x1.008 | x1.000 |
| blake3-servil-mt / shared-one-cache / MerkleTree / 1048576 x 48 B | 0.276 | 0.279 | x1.010 | level | 1 of 4 | - | - | x1.005 | x1.040 | x1.007 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / saturated | 0.0418 | 0.0402 | x0.960 | level | 4 of 4 | - | - | x0.948 | x1.007 | x1.033 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 2 μs | 0.0923 | 0.0923 | x1.000 | level | 3 of 4 | - | - | x0.957 | x1.000 | x1.051 |
| blake3-servil-mt / shared-one-cache / ReceivingMessage / 20 μs | 0.915 | 0.915 | x1.000 | level | 2 of 4 | - | - | x1.000 | x1.008 | x1.050 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 64 B | 0.781 | 0.838 | x1.073 | level | 1 of 4 | - | - | x1.073 | x1.003 | x1.135 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 1 KiB | 0.989 | 0.991 | x1.002 | level | 1 of 4 | - | - | x1.002 | x1.001 | x0.860 |
| blake3-servil-mt / shared-one-cache / LentIncrementalMessage / 4 KiB | 0.290 | 0.294 | x1.013 | level | 0 of 4 | - | - | x1.000 | x1.001 | x1.076 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 64 B | 4.532 | 4.576 | x1.010 | level | 2 of 4 | - | - | x0.952 | x0.946 | x1.023 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 4 KiB | 0.0760 | 0.0777 | x1.022 | level | 3 of 4 | - | - | x0.986 | x0.985 | x1.008 |
| blake3-servil-mt / shared-one-cache / ContinuousKeyedMessages / 1 MiB | 0.0326 | 0.0331 | x1.015 | level | 1 of 4 | - | - | x0.996 | x1.004 | x0.996 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 64 B | 0.288 | 0.301 | x1.047 | level | 1 of 4 | - | - | x1.035 | x0.952 | x1.028 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 4 KiB | 0.0382 | 0.0387 | x1.012 | level | 1 of 4 | - | - | x0.979 | x0.965 | x0.955 |
| blake3-servil-mt / shared-one-cache / ContinuousLentMessages / 1 MiB | 0.0149 | 0.0149 | x1.002 | level | 2 of 4 | - | - | x1.022 | x1.019 | x1.001 |
