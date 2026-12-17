#!/bin/sh
set -eu
BENCH_SHA="db59aef1001584d75bd53eddffcc211f3c6b6ff7"
FORK_SHA="b11ce5e5f98016088c3c23edce871816207e6ec9"
B3SUM_SHA="d97d55c38cb2381fb5345dcad4eab75b28d8f279"

WORKDIR="$HOME/work-refresh-0200"
mkdir -p "$WORKDIR"

sync_repo() {
  url=$1; dir=$2; sha=$3
  if [ ! -d "$dir/.git" ]; then
    git clone "$url" "$dir"
  fi
  git -C "$dir" fetch origin --tags
  git -C "$dir" checkout --detach "$sha"
  git -C "$dir" clean -ffd --quiet
}

sync_repo "https://github.com/servil-software-factory/bench-hashes.git" "$WORKDIR/bench-hashes" "$BENCH_SHA"
sync_repo "https://github.com/servil-software-factory/BLAKE3.git" "$WORKDIR/BLAKE3" "$FORK_SHA"
sync_repo "https://github.com/servil-software-factory/b3sum.git" "$WORKDIR/b3sum" "$B3SUM_SHA"

EXE=$(cd "$WORKDIR/bench-hashes" && cargo run --release --quiet -- build-against "$WORKDIR/BLAKE3" | tail -n 1)
echo "Built bench-hashes exe: $EXE"

# 1. Library benchmark (--all) after quiet check
"$EXE" quiet --wait
"$EXE" --all

# 2. b3sum benchmark (same cwd so benchmark-results/<host>/ gets both + unified map)
CONTENDERS_FILE="$(pwd)/b3sum-contenders.txt"
python3 "$WORKDIR/bench-hashes/tools/b3sum-contenders.py" \
  "$WORKDIR/b3sum" "$WORKDIR/b3sum-contenders-0170" "$B3SUM_SHA" \
  > "$CONTENDERS_FILE"
cat "$CONTENDERS_FILE"

"$EXE" quiet --wait
python3 - "$EXE" "$HOME/b3sum-bench-files" "$CONTENDERS_FILE" <<'PY'
import subprocess, sys
exe, files, cfile = sys.argv[1], sys.argv[2], sys.argv[3]
contenders = [line.strip() for line in open(cfile) if "=" in line]
subprocess.run([exe, "b3sum", "--files", files, *contenders], check=True)
PY

echo "DONE:"
ls -la benchmark-results/*
