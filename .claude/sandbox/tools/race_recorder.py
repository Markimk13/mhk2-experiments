r"""The race recorder with the sandbox's out dir: runs ..\..\..\tools\race_recorder.py (the public one,
also in the release zip), whose recordings go to ..\runs\user here (ignored by git).

usage: race_recorder.py [out dir] [--once] [--video [--quality normal]] [--audio] [--merge] [--no-data]
The options and file formats: tools\race_recorder.py (its doc and --help). The window for players:
tools\race_recorder.pyw.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from race_recorder import main  # noqa: E402

if __name__ == "__main__":
    main(default_out=os.path.join(os.path.dirname(HERE), "runs", "user"))
