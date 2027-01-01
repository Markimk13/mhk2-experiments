#!/bin/sh
# track_host.py check for the eight tracks side by side (needs work/all, see sandbox/README.md)
d=$(dirname "$0"); o=$(mktemp -d)
py -c "import sys; sys.path.insert(0, sys.argv[1]); import track_host; track_host.lib()" "$d"
for n in 1 2 3 4 5 6 7 8; do py "$d/track_host.py" check $n > "$o/$n" 2>&1 & done; wait
for n in 1 2 3 4 5 6 7 8; do echo "track $n: $(tail -n 4 "$o/$n")"; done; rm -r "$o"
