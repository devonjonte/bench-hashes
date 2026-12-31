# Does L3-aware worker placement help on a Ryzen 9 3900X running Windows 11?

BLAKE3-Servil `82026b3bdd4b767f3e75ce03ae5ec940001d6754` vs `ea59aed374f826c794fc1d0c51f48f74a8e89001` on bench-hashes `5183a496e154f2f457eb0faa795c3de93c387d9b`.

```
bench-hashes check --when-quiet --fork ..\BLAKE3 --against 82026b3bdd4b --new ea59aed374f826c794fc1d0c51f48f74a8e89001 --cells all --keep gate-win-quiet-samples
```

The log records no slower cells in either stage. Solo multithreaded ContinuousBatches at 16,384 messages took 36.1% less wall time (4/4 pairs); Windows provided no per-thread cycle or instruction evidence. IdleOneMessage at 64 KiB, multithreaded, remained level at x1.065 (2/4 faster), leaving the earlier x1.170 finding unresolved. The second stage judged eight other cells. Six whole-pair retries for background load are included. Host security and update settings differed from ordinary desktop use; the load monitor lacked process attribution. Reported to Zooko in session; no upstream verdict posted.
