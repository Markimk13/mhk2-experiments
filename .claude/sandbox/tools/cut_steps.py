"""step length (per 1/60 s) at the hard-hit frame, by category: is there a cap at 1.00?"""
import sys, os, re, csv, math, bisect, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loss_sectors import LINE
lv = sys.argv[1]; files = sys.argv[2:]
out = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'loss_context.py'), lv, *files, '--list'], capture_output=True, text=True).stdout
hits = collections.defaultdict(list)
for line in out.splitlines():
    m = LINE.match(line)
    if not m: continue
    wd, st, kd, jolt, bd, fd = (float(m.group(k)) for k in (4, 5, 6, 7, 8, 9))
    if jolt < 10: continue
    cat = "flush" if fd < 1.5 else "coll" if wd < 1.5 else "bspwall" if bd < 1.5 else "kart" if kd < 3 else "step" if st >= 0.1 else "none"
    hits[m.group(1)].append((int(m.group(2)), float(m.group(3)), tuple(float(m.group(k)) for k in (12, 13, 14)), cat))
res = collections.defaultdict(list)
for path in files:
    karts = collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        try: karts[int(float(r['kart']))].append((float(r['t']), float(r['x']), float(r['y']), float(r['z'])))
        except: pass
    for kn, t, p, cat in hits[os.path.basename(path)[:24]]:
        rows = karts[kn]; ts = [r[0] for r in rows]
        i0, i1 = bisect.bisect_left(ts, t - 0.05), bisect.bisect_left(ts, t + 0.35)
        # per-1/60 s step lengths; the hit = largest drop of step between consecutive steps
        best = None
        for i in range(max(i0, 2), min(i1, len(rows) - 1)):
            dt0 = rows[i-1][0] - rows[i-2][0]; dt1 = rows[i][0] - rows[i-1][0]
            if dt0 <= 0 or dt1 <= 0: continue
            s0 = math.dist(rows[i-1][1:], rows[i-2][1:]) / dt0 / 60
            s1 = math.dist(rows[i][1:], rows[i-1][1:]) / dt1 / 60
            if best is None or s0 - s1 > best[0]:
                best = (s0 - s1, s0, s1)
        if best: res[cat].append(best)
for cat, v in res.items():
    s1 = sorted(round(b[2], 2) for b in v)
    s0 = sorted(round(b[1], 2) for b in v)
    print('%-8s n %3d  before: median %.2f  after: %s' % (cat, len(v), s0[len(s0)//2], ' '.join('%.2f' % x for x in s1)))
