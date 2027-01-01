#!/bin/sh
# track_mod.c into the patcher's table (tools/mhk2patch/track_mod.py)
d=$(dirname "$0")
py "$d/c2py.py" "$d/track_mod.c" TRACK_MOD "$d/../../tools/mhk2patch/track_mod.py" track_open track_step track_title track_flags
py -c "import sys; sys.path.insert(0, sys.argv[1]); import track_host; track_host.lib()" "$d" > /dev/null      # the same code for Python, once, before tests run side by side
