#!/bin/sh
# The b3sum and crowd parts of an x86 record, as release-0110's script ran
# them: four link layouts a b3sum build, then crowd. The library part
# (--all) is refresh-0200-v2's, same commits.
set -eu
export PATH="$HOME/.cargo/bin:$PATH"
if [ "${BOUNDED:-}" != yes ]; then
  export BOUNDED=yes
  status=0
  timeout --kill-after=30s 10800s sh "$0" || status=$?
  printf 'EXIT=%s\n' "$status"
  exit "$status"
fi
BENCH_SHA=db59aef1001584d75bd53eddffcc211f3c6b6ff7
FORK_SHA=b11ce5e5f98016088c3c23edce871816207e6ec9
B3SUM_SHA=d97d55c38cb2381fb5345dcad4eab75b28d8f279
W="$HOME/work-refresh-0200"
O=$(pwd)
export CARGO_BUILD_JOBS=8 CARGO_INCREMENTAL=0 LAYOUTS=4
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS
for r in bench-hashes:$BENCH_SHA BLAKE3:$FORK_SHA b3sum:$B3SUM_SHA; do
  test "$(git -C "$W/${r%%:*}" rev-parse HEAD)" = "${r##*:}"
  test -z "$(git -C "$W/${r%%:*}" status --porcelain)"
done
EXE=$(cd "$W/bench-hashes" && cargo run --release --quiet -- build-against "$W/BLAKE3" | tail -n 1)
(cd "$W/bench-hashes" && python3 tools/b3sum-contenders.py "$W/b3sum" "$W/b3sum-contenders-0170-l4" "$B3SUM_SHA") > "$O/b3sum-contenders.txt" 2> "$O/b3sum-contenders.log"
"$EXE" quiet --wait
tr '\n' '\0' < "$O/b3sum-contenders.txt" | xargs -0 "$EXE" b3sum --files "$HOME/b3sum-bench-files" > "$O/b3sum.stdout.txt" 2> "$O/b3sum.stderr.txt"
"$EXE" crowd > "$O/crowd.stdout.txt" 2> "$O/crowd.stderr.txt"
ls -la benchmark-results/*
