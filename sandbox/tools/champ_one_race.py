"""karts_champ.py's checks for the first race of a championship only (issue #16): stops after the standings page,
so the points of one number of karts take 3 to 5 min instead of four races. The same arguments as karts_champ.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import karts_champ as K

E = K.E


class Done(Exception):
    pass


real_pages, real_run = K.page_through, E.run_spec


def pages(g, km, out, stem, st, k):
    r = real_pages(g, km, out, stem, st, k)
    if st in (0x11, 0x12):
        raise Done
    return r


def run(*a):
    try:
        return real_run(*a)
    except Done:
        print("DONE: first race checked, points by place %s" % [K.state["pts"][x] for x in K.state["rank"]], flush=True)
        return False


K.page_through, E.run_spec = pages, run
K.main()
