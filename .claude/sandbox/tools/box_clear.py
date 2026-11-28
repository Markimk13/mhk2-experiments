"""lowest chassis-box corner above level.bsp ground: hard hits (frame before) vs all frames"""
import sys, os, csv, math, bisect, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loss_sectors import LINE
from loss_context import load_level, ground_at
lv = sys.argv[1]; files = sys.argv[2:]
walls, ground, steep = load_level(lv)
# karts.txt "chassis size" (half sizes) and "chassis coll offset"; environment BOX_HX, BOX_HY,
# BOX_HZ, BOX_OX, BOX_UP (offset y) for a changed karts.txt
HX = float(os.environ.get('BOX_HX', '0.625'))
HY = float(os.environ.get('BOX_HY', '0.2'))
HZ = float(os.environ.get('BOX_HZ', '0.555'))
OX = float(os.environ.get('BOX_OX', '0.0875'))
OY = float(os.environ.get('BOX_UP', '0'))
def corners(r):
    out = []
    for a in (OX - HX, OX + HX):
        for b in (-HZ, HZ):
            out.append([r['x'] + r['fx'] * a + r['ux'] * (OY - HY) + r['sx'] * b,
                        r['y'] + r['fy'] * a + r['uy'] * (OY - HY) + r['sy'] * b,
                        r['z'] + r['fz'] * a + r['uz'] * (OY - HY) + r['sz'] * b])
    return out
NAMES = ('rear left', 'rear right', 'front left', 'front right')
def clear(r, which=False):
    best, idx = 9, None
    for k, c in enumerate(corners(r)):
        g = ground_at(ground, c[0], c[2], c[1] + 0.5)
        if g is not None and c[1] - g < best:
            best, idx = c[1] - g, k
    return (best, idx) if which else best
out = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'loss_context.py'), lv, *files, '--list'], capture_output=True, text=True).stdout
hits = collections.defaultdict(list)
for line in out.splitlines():
    m = LINE.match(line)
    if not m: continue
    wd, st, kd, jolt, bd, fd = (float(m.group(k)) for k in (4, 5, 6, 7, 8, 9))
    if jolt < 10: continue
    cat = "flush" if fd < 1.5 else "coll" if wd < 1.5 else "bspwall" if bd < 1.5 else "kart" if kd < 3 else "step" if st >= 0.1 else "none"
    hits[m.group(1)].append((int(m.group(2)), float(m.group(3)), tuple(float(m.group(k)) for k in (12, 13, 14)), cat))
base = []
res = collections.defaultdict(list)
corner = collections.defaultdict(collections.Counter)
for path in files:
    karts = collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        try:
            karts[int(float(r['kart']))].append({k: float(r[k]) for k in ('t','x','y','z','vx','vy','vz','fx','fy','fz','sx','sy','sz','ux','uy','uz')})
        except: pass
    for kn, rows in karts.items():
        for i in range(0, len(rows), 7):
            r = rows[i]
            if math.sqrt(r['vx']**2 + r['vy']**2 + r['vz']**2) > 45:
                base.append(clear(r))
    for kn, t, p, cat in hits[os.path.basename(path)[:24]]:
        rows = karts[kn]; ts = [r['t'] for r in rows]
        i0, i1 = bisect.bisect_left(ts, t - 0.05), bisect.bisect_left(ts, t + 0.35)
        i = min(range(i0, i1), key=lambda k: math.dist((rows[k]['x'], rows[k]['y'], rows[k]['z']), p))
        # lowest clearance in the 3 frames before the hit frame
        cl, idx = min(clear(rows[k], True) for k in range(max(0, i - 3), i))
        res[cat].append(cl)
        corner[cat][NAMES[idx] if idx is not None else '?'] += 1
def q(v):
    v = sorted(v); n = len(v)
    return 'n %4d  p10 %.3f  median %.3f  below 0.01: %3.0f %%' % (n, v[n//10], v[n//2], 100 * sum(1 for x in v if x < 0.01) / n)
print('level%s all frames > 45:  %s' % (lv, q(base)))
for cat, v in res.items():
    print('  before hits, %-8s %s  lowest corner: %s' % (cat, q(v), dict(corner[cat])))
