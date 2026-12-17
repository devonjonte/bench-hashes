#!/bin/sh
# Adversarial checks of `git bolt doctor --repair` (git-bolt #183), by the reviewer.
# Each case builds a Notebook under a throwaway HOME and prints what happened.
set -u
BIN=${BIN:-/home/agent/git-bolt-review-183/target/release/git-bolt}
W=$(mktemp -d /home/agent/tmp/repair-adv.XXXXXX)
export HOME=$W/home; NB=$HOME/.local/share/git-bolt/notebook
H='# git-bolt-notebook-v1'
o() { printf '%s%038d' "$1" "$2"; }           # a 40-hex Git ID starting with shard $1
d() { printf '%064d' "$1" | tr 0 "$2"; }       # a 64-hex digest of one repeated digit... (digit $2)
rec() { printf '%s\t%s\t%s\n' "$1" "$2" "$3"; }
fresh() { rm -rf "$HOME" "$W/victim"; mkdir -p "$NB"; chmod 700 "$NB"; }
run() { "$BIN" doctor --repair > "$W/out.txt" 2>"$W/err.txt"; rc=$?; sed "s#$W#\$W#g" "$W/out.txt" "$W/err.txt" | cut -c1-330; echo "exit=$rc"; }
sum() { sha256sum "$1" | cut -c1-16; }
echo "=== A. last line cut short, two good records before it"
fresh; { echo "$H"; rec commit "$(o aa 1)" "$(d 1 a)"; rec blob "$(o aa 2)" "$(d 1 b)"; printf 'tree\t%s\t%s' "$(o aa 3)" "abc123"; } > "$NB/aa.tsv"; chmod 644 "$NB/aa.tsv"
before=$(sum "$NB/aa.tsv"); run
echo "backup identical: $([ "$(sum "$NB/aa.tsv.damaged-1")" = "$before" ] && echo yes || echo NO); modes: file $(stat -c %a "$NB/aa.tsv") backup $(stat -c %a "$NB/aa.tsv.damaged-1"); records now: $(grep -c -v '^#' "$NB/aa.tsv")"
echo "--- second run:"; run; ls "$NB" | tr '\n' ' '; echo
echo "=== B. emptied"
fresh; : > "$NB/0b.tsv"; run; echo "file now: $(head -c 40 "$NB/0b.tsv" | tr '\n' '|') backup bytes: $(wc -c < "$NB/0b.tsv.damaged-1")"
echo "=== C. unreadable (mode 000)"
fresh; { echo "$H"; rec commit "$(o cc 1)" "$(d 1 a)"; } > "$NB/cc.tsv"; chmod 000 "$NB/cc.tsv"; run; echo "mode still: $(stat -c %a "$NB/cc.tsv"); files: $(ls "$NB" | tr '\n' ' ')"; chmod 600 "$NB/cc.tsv"
echo "=== D. one Git ID under two digests"
fresh; { echo "$H"; rec commit "$(o dd 1)" "$(d 1 a)"; rec commit "$(o dd 1)" "$(d 1 b)"; } > "$NB/dd.tsv"; before=$(sum "$NB/dd.tsv"); run; echo "unchanged: $([ "$(sum "$NB/dd.tsv")" = "$before" ] && echo yes || echo NO); files: $(ls "$NB" | tr '\n' ' ')"
echo "=== E. a conflicting pair AFTER a cut line and garbage (pair must still win)"
fresh; { echo "$H"; echo "garbage"; rec commit "$(o ee 1)" "$(d 1 a)"; rec blob "$(o ee 1)" "$(d 1 a)"; printf 'tree\t%s\tabc' "$(o ee 3)"; } > "$NB/ee.tsv"; before=$(sum "$NB/ee.tsv"); run; echo "unchanged: $([ "$(sum "$NB/ee.tsv")" = "$before" ] && echo yes || echo NO); files: $(ls "$NB" | tr '\n' ' ')"
echo "=== F. the shard is a symlink to a damaged file elsewhere"
fresh; printf 'junk' > "$W/victim"; ln -s "$W/victim" "$NB/f0.tsv"; run; echo "victim: $(cat "$W/victim"); files: $(ls "$NB" | tr '\n' ' ')"
echo "=== G. the first backup names are taken: a symlink to a victim file, and a directory"
fresh; : > "$NB/1a.tsv"; printf 'precious' > "$W/victim"; ln -s "$W/victim" "$NB/1a.tsv.damaged-1"; mkdir "$NB/1a.tsv.damaged-2"; run; echo "victim: $(cat "$W/victim"); files: $(ls "$NB" | tr '\n' ' ')"
echo "=== H. control bytes in a dropped line and in the file (nothing of them may reach the terminal)"
fresh; { echo "$H"; printf '\033]0;owned\007\033[31mred\tx\ty\n'; rec commit "$(o 2b 1)" "$(d 1 a)"; printf 'a\000b\n'; } > "$NB/2b.tsv"; run; echo "escape bytes in output: $(cat "$W/out.txt" "$W/err.txt" | tr -d '\n -~' | wc -c)"
echo "=== I. the directory cannot be written (no backup possible)"
fresh; : > "$NB/3c.tsv"; chmod 500 "$NB"; run; echo "file bytes: $(wc -c < "$NB/3c.tsv")"; chmod 700 "$NB"
echo "=== J. a flat one-file Notebook through GIT_BOLT_NOTEBOOK"
fresh; { echo "$H"; rec commit "$(o 4d 1)" "$(d 1 a)"; printf 'blob\t%s\tff' "$(o 5e 2)"; } > "$W/flat.tsv"; GIT_BOLT_NOTEBOOK="$W/flat.tsv" run; echo "flat records: $(grep -c -v '^#' "$W/flat.tsv"); beside it: $(ls "$W" | grep flat | tr '\n' ' ')"; rm -f "$W"/flat.tsv*
echo "=== K. three shards: one cut, one conflicting, one sound"
fresh; { echo "$H"; printf 'commit\t%s\tabc' "$(o 61 1)"; } > "$NB/61.tsv"; { echo "$H"; rec commit "$(o 62 1)" "$(d 1 a)"; rec commit "$(o 62 1)" "$(d 1 c)"; } > "$NB/62.tsv"; { echo "$H"; rec commit "$(o 63 1)" "$(d 1 a)"; } > "$NB/63.tsv"; s63=$(sum "$NB/63.tsv"); run; echo "sound shard untouched: $([ "$(sum "$NB/63.tsv")" = "$s63" ] && echo yes || echo NO); files: $(ls "$NB" | tr '\n' ' ')"
echo "=== L. extra arguments"
fresh; "$BIN" doctor --repair --json >/dev/null 2>"$W/err.txt"; echo "exit=$? $(head -1 "$W/err.txt" | cut -c1-120)"
echo "=== M. no Notebook at all"
rm -rf "$HOME"; mkdir -p "$HOME"; run
rm -rf "$W"
