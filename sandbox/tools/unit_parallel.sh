#!/bin/sh
# The unit tests, one process per file, six at a time (Git Bash, from the repository): sh sandbox/tools/unit_parallel.sh
# Prints the output of the files that fail and the number of tests run.
OUT=$(mktemp -d); ROOT=$(pwd); cd tests
for f in test_*.py; do echo "${f%.py}"; done | OUT="$OUT" xargs -P 6 -I{} sh -c 'py -W ignore -m unittest {} > "$OUT/{}.txt" 2>&1 || touch "$OUT/{}.failed"'
cd "$ROOT"; bad=0
for f in "$OUT"/*.failed; do [ -e "$f" ] && { bad=1; tail -25 "${f%.failed}.txt"; echo "FAILED $(basename "${f%.failed}")"; }; done
cat "$OUT"/*.txt | awk '/^Ran/ {s += $2} END {print s " tests"}'
rm -r "$OUT"; exit $bad
