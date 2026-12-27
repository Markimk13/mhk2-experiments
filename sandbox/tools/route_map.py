r"""A map (SVG) of a track with its road, the ways route_find.py found and the routes of the computer karts.

usage: route_map.py <track> <out.svg> [--found found.json] [--routes geo_routes.inc]
Blue: the routes built into the driver; orange: found in the track files alone (dashed), with rank and estimated gain;
grey: the road with its progress in tenths.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_build as RB
from track_line import Line


def main():
    a = sys.argv[1:]
    opt = {}
    for k in ("--found", "--routes"):
        if k in a:
            i = a.index(k)
            opt[k] = a[i + 1]
            del a[i:i + 2]
    t, out = int(a[0]), a[1]
    ln = Line(t, step=2.0)
    xs, zs = [p[0] for p in ln.pts], [p[2] for p in ln.pts]
    x0, z0, w, h = min(xs) - 40, min(zs) - 40, max(xs) - min(xs) + 80, max(zs) - min(zs) + 80
    P = lambda pts: " ".join("%.1f,%.1f" % (p[0] - x0, p[2] - z0) for p in pts)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f" width="1000" font-family="sans-serif" font-size="11"><rect width="100%%" height="100%%" fill="#fff"/>' % (w, h)]
    for i in range(0, ln.n, 4):                          # the road in pieces of its own width
        s.append('<polyline points="%s" fill="none" stroke="#c8c8c8" stroke-width="%.1f"/>' % (P([ln.pts[(i + k) % ln.n] for k in range(6)]), ln.width[i]))
    s.append('<polyline points="%s" fill="none" stroke="#888" stroke-width="0.8"/>' % P(ln.pts + ln.pts[:1]))
    for k in range(10):
        p = ln.pts[int(k * ln.n / 10)]
        s.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="#444"/><text x="%.1f" y="%.1f" fill="#444">%.1f</text>' % (p[0] - x0, p[2] - z0, p[0] - x0 + 4, p[2] - z0 - 4, k / 10))
    if "--found" in opt:
        for k, q in enumerate(json.load(open(opt["--found"]))):
            m = q["pts"][len(q["pts"]) // 2]
            s.append('<polyline points="%s" fill="none" stroke="#e07000" stroke-width="2" stroke-dasharray="5 3"/><text x="%.1f" y="%.1f" fill="#b05000">%d: %.1f s</text>' % (P(q["pts"]), m[0] - x0 + 4, m[2] - z0, k, q["gain"]))
    for k, q in enumerate(RB.decode(RB.read_inc(opt.get("--routes", RB.OUT))), 1):
        if q["track"] == t:
            m = q["points"][len(q["points"]) // 2]
            s.append('<polyline points="%s" fill="none" stroke="#1060d0" stroke-width="2.5"/><text x="%.1f" y="%.1f" fill="#1060d0" font-weight="bold">Route %d</text>' % (P(q["points"]), m[0] - x0 + 4, m[2] - z0 + 12, k))
    open(out, "w", encoding="utf-8").write("\n".join(s) + "\n</svg>\n")


if __name__ == "__main__":
    main()
