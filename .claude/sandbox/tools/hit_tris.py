"""Issue #32: what the kart touches at each hard hit, and what else explains the hit.

usage (from .claude/sandbox): [LOSS_BSP=<file>] py tools/hit_tris.py <NN> <recording.csv> [...] [--cat none flush] [--grow 0.03]

Works on ai_race.py and race_recorder.py recordings. Hard hits come from loss_context.py (its
kinds: flush, wall, bsp, kart, step, none; --cat picks them, default none and flush; all six
for a full count). The hit frame is the largest one-frame speed drop; "dv dir" is the
direction of that velocity change. First these are set aside, each counted on its own:
  (frozen by a power-up)   car state (animation) 24 near the hit
  (braking)                brake > 0 in the 4 frames before: at Formel 1 downforce one physics
                           step with locked wheels takes 10..15 units/s (the computer karts
                           tap the brake at crests, e.g. level07 x -43 z 190)
  (landing: dv points up)  the vertical speed was taken, not the forward speed
  (placed object < 2)      a RigidBodyElement of the track's objects.txt (start position)
  (other kart < 2.5)       another kart at the hit frame
For the rest, the chassis box (karts.txt half sizes 0.625 / 0.2 / 0.555, offset x 0.0875;
BOX_* as in box_clear.py) grown by --grow is tested against the triangles of level.bsp and the
three collision meshes (separating axes) in the two frames before the hit, the hit frame and
where the box would be after one more step at the old velocity. The four wheels (spheres of
radius 0.2 in this engine) are tested too; a wheel within reach of a steep face adds
"(wheel on a steep face)". Per touching triangle: material, normal, the deepest box corner
below its plane, its height range against the box bottom, and its kind:
  floor  ny > 0.9 (road the box rests on)
  slope  ny 0.5..0.9 (kerbs, banks: level02's snow banks are materials 40 / 41)
  step   steep, top edge less than 0.45 above the box bottom (a ledge or a road piece's side)
  wall   steep and higher
A hit counts as its worst kind: wall, step, slope, floor only, nothing.
"""
import argparse
import bisect
import collections
import csv
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rwmesh  # noqa: E402
from loss_sectors import LINE  # noqa: E402

HX = float(os.environ.get('BOX_HX', '0.625'))
HY = float(os.environ.get('BOX_HY', '0.2'))
HZ = float(os.environ.get('BOX_HZ', '0.555'))
OX = float(os.environ.get('BOX_OX', '0.0875'))
OY = float(os.environ.get('BOX_UP', '0'))


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def box_of(r, grow):
    f = (r['fx'], r['fy'], r['fz']); u = (r['ux'], r['uy'], r['uz']); s = (r['sx'], r['sy'], r['sz'])
    c = tuple(r[k] + f[i] * OX + u[i] * OY for i, k in enumerate('xyz'))
    return c, (f, u, s), (HX + grow, HY + grow, HZ + grow)


def overlaps(box, P):
    c, ax, h = box
    v = [sub(p, c) for p in P]
    e = [sub(P[1], P[0]), sub(P[2], P[1]), sub(P[0], P[2])]
    axes = list(ax) + [cross(e[0], e[1])] + [cross(a, b) for a in ax for b in e]
    for a in axes:
        if dot(a, a) < 1e-12:
            continue
        p = [dot(x, a) for x in v]
        r = sum(h[i] * abs(dot(ax[i], a)) for i in range(3))
        if min(p) > r or max(p) < -r:
            return False
    return True


def corners(box):
    c, ax, h = box
    out = []
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                out.append(tuple(c[n] + ax[0][n] * h[0] * i + ax[1][n] * h[1] * j + ax[2][n] * h[2] * k for n in range(3)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lv')
    ap.add_argument('files', nargs='+')
    ap.add_argument('--cat', nargs='+', default=['none', 'flush'])
    ap.add_argument('--grow', type=float, default=0.03)
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    bsp = os.environ.get('LOSS_BSP') or os.path.join(here, '..', 'work', 'l' + a.lv, 'data', 'mk2', 'level' + a.lv, 'objects', 'level.bsp')
    tris = []
    for _, ts in rwmesh.load(bsp):
        for t in ts:
            P = t[:3]
            if P[0] == P[1] or P[1] == P[2] or P[0] == P[2]:
                continue
            tris.append((P, t[3]))
    cbase = os.path.join(here, '..', 'work', 'l' + a.lv, 'data', 'mk2', 'level' + a.lv, 'objects')
    for code, f in ((-1, 'collision_objects'), (-2, 'collision_border'), (-3, 'collision_drop')):
        pth = os.path.join(cbase, f + '.dff')
        if os.path.exists(pth):
            for _, ts in rwmesh.load(pth):
                for t in ts:
                    if not (t[0] == t[1] or t[1] == t[2] or t[0] == t[2]):
                        tris.append((t[:3], code))
    grid = collections.defaultdict(list)
    for n, (P, m) in enumerate(tris):
        xs = [p[0] for p in P]; zs = [p[2] for p in P]
        for gx in range(int(math.floor(min(xs) / 4)), int(math.floor(max(xs) / 4)) + 1):
            for gz in range(int(math.floor(min(zs) / 4)), int(math.floor(max(zs) / 4)) + 1):
                grid[(gx, gz)].append(n)
    from loss_context import pt_tri

    def cand_at(c):
        out = set()
        for gx in range(int(math.floor((c[0] - 1) / 4)), int(math.floor((c[0] + 1) / 4)) + 1):
            for gz in range(int(math.floor((c[2] - 1) / 4)), int(math.floor((c[2] + 1) / 4)) + 1):
                out.update(grid.get((gx, gz), ()))
        return out
    objs = []                                   # placed rigid bodies (barrels, crates; start positions)
    otxt = os.path.join(here, '..', 'work', 'l' + a.lv, 'objects.txt')
    if os.path.exists(otxt):
        import re
        for blk in re.split(r'(?:DYNAMIC )?OBJECT START', open(otxt, encoding='cp1252').read())[1:]:
            pm = re.search(r'"position" (\S+) (\S+) (\S+)', blk)
            if 'class RigidBodyElement' in blk and pm:
                objs.append(tuple(map(float, pm.groups())))
    out = subprocess.run([sys.executable, os.path.join(here, 'loss_context.py'), a.lv, *a.files, '--list'],
                         capture_output=True, text=True, env=os.environ).stdout
    kinds = collections.Counter()
    for path in a.files:
        karts = collections.defaultdict(list)
        for r in csv.DictReader(open(path)):
            try:
                d = {k: float(r[k]) for k in ('t', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'fx', 'fy', 'fz', 'ux', 'uy', 'uz', 'cstate', 'brk')}
                if r.get('sx'):
                    d.update({k: float(r[k]) for k in ('sx', 'sy', 'sz')})
                else:                                   # race_recorder.py files: fx fy fz is the side, forward = up x side
                    d['sx'], d['sy'], d['sz'] = side = d['fx'], d['fy'], d['fz']
                    d['fx'], d['fy'], d['fz'] = cross((d['ux'], d['uy'], d['uz']), side)
                karts[int(float(r['kart']))].append(d)
            except ValueError:
                pass
        for line in out.splitlines():
            m = LINE.match(line)
            if not m or m.group(1) != os.path.basename(path)[:24]:
                continue
            wd, st, kd, jolt, bd, fd = (float(m.group(k)) for k in (4, 5, 6, 7, 8, 9))
            if jolt < 10:
                continue
            cat = 'flush' if fd < 1.5 else 'wall' if wd < 1.5 else 'bsp' if bd < 1.5 else 'kart' if kd < 3 else 'step' if st >= 0.1 else 'none'
            if cat not in a.cat:
                continue
            kn, t = int(m.group(2)), float(m.group(3))
            p = tuple(float(m.group(k)) for k in (12, 13, 14))
            rows = karts[kn]; ts = [r['t'] for r in rows]
            i0, i1 = bisect.bisect_left(ts, t - 0.05), bisect.bisect_left(ts, t + 0.35)
            i = min(range(i0, i1), key=lambda k: math.dist((rows[k]['x'], rows[k]['y'], rows[k]['z']), p))
            vel = [(r['vx'], r['vy'], r['vz']) for r in rows]
            sp = [math.sqrt(dot(v, v)) for v in vel]
            j = max(range(max(i0, 1), i1), key=lambda k: sp[k - 1] - sp[k])
            dv = sub(vel[j], vel[j - 1]); ldv = math.sqrt(dot(dv, dv)) or 1
            i = j
            if any(rows[k]['cstate'] == 24 for k in range(max(0, j - 3), min(len(rows), j + 3))):
                kinds['(frozen by a power-up)'] += 1
                continue
            if any(rows[k]['brk'] > 0 for k in range(max(0, j - 4), j)):
                kinds['(braking)'] += 1
                continue
            if dv[1] / ldv > 0.7:
                kinds['(landing: dv points up)'] += 1
                continue
            if objs and min(math.dist(o, (rows[j]['x'], rows[j]['y'], rows[j]['z'])) for o in objs) < 2.0:
                kinds['(placed object < 2)'] += 1
                continue
            near = 99
            for k2, r2 in karts.items():
                if k2 != kn:
                    q = bisect.bisect_left([x['t'] for x in r2], rows[j]['t'])
                    for qq in (q - 1, q):
                        if 0 <= qq < len(r2):
                            near = min(near, math.dist((r2[qq]['x'], r2[qq]['y'], r2[qq]['z']), (rows[j]['x'], rows[j]['y'], rows[j]['z'])))
            if near < 2.5:
                kinds['(kart %.1f away)' % 0 if False else '(other kart < 2.5)'] += 1
                continue
            print('%s #%d t %.2f %s jolt %.0f -> %.0f, dv dir (%.2f %.2f %.2f)  (%.1f %.1f %.1f)' % (m.group(1), kn, rows[j]['t'], cat, sp[j - 1], sp[j], *(x / ldv for x in dv), *p))
            seen = {}
            pred = dict(rows[i - 1]); dt = rows[i]['t'] - rows[i - 1]['t']
            for c in 'xyz':
                pred[c] += pred['v' + c] * dt
            rows.append(pred)
            for k in (i - 2, i - 1, i, len(rows) - 1):
                r = rows[k]
                box = box_of(r, a.grow)
                bottom = min(q[1] for q in corners(box_of(r, 0)))
                cand = set()
                for gx in range(int(math.floor((r['x'] - 2) / 4)), int(math.floor((r['x'] + 2) / 4)) + 1):
                    for gz in range(int(math.floor((r['z'] - 2) / 4)), int(math.floor((r['z'] + 2) / 4)) + 1):
                        cand.update(grid.get((gx, gz), ()))
                for n in cand:
                    P, mt = tris[n]
                    if not overlaps(box, P):
                        continue
                    nn = cross(sub(P[1], P[0]), sub(P[2], P[0])); ln = math.sqrt(dot(nn, nn)); nn = tuple(x / ln for x in nn)
                    depth = max(dot(sub(P[0], q), nn) for q in corners(box_of(r, 0)))
                    top = max(q[1] for q in P) - bottom
                    kind = 'floor' if nn[1] > 0.9 else 'slope' if nn[1] > 0.5 else 'step' if top < 0.45 else 'wall'
                    vf = (r['vx'], r['vy'], r['vz']); sp = math.sqrt(dot(vf, vf)) or 1
                    if n not in seen or depth > seen[n][0]:
                        seen[n] = (depth, 9 if k == len(rows) - 1 else k - i, mt, nn, top, min(q[1] for q in P) - bottom, kind, dot(vf, nn) / sp)
            wheels = {}
            for k in (i - 2, i - 1, len(rows) - 1):
                r = rows[k]
                for wn, (wx, wz) in enumerate(((0.542, -0.46), (0.542, 0.46), (-0.487, -0.46), (-0.487, 0.46))):
                    c = tuple(r[q] + r['f' + q] * wx + r['u' + q] * -0.1 + r['s' + q] * wz for q in 'xyz')
                    for n in cand_at(c):
                        P, mt = tris[n]
                        dd = pt_tri(c, P)
                        if dd < 0.2 + a.grow:
                            nn = cross(sub(P[1], P[0]), sub(P[2], P[0])); ln = math.sqrt(dot(nn, nn)); nn = tuple(x / ln for x in nn)
                            if nn[1] < 0.7:
                                key = (n, wn)
                                if key not in wheels or dd < wheels[key][0]:
                                    wheels[key] = (dd, 9 if k == len(rows) - 1 else k - i, mt, nn, max(q[1] for q in P) - (c[1] - 0.2))
            for (n, wn), (dd, fr, mt, nn, top) in sorted(wheels.items(), key=lambda x: x[1][0]):
                print('    wheel %s frame %+d mat %3d n (%5.2f %5.2f %5.2f) dist %.3f top %.2f over wheel bottom' % (('FL', 'FR', 'RL', 'RR')[wn], fr, mt, *nn, dd, top))
            if wheels:
                kinds['(wheel on a steep face)'] += 1
            rows.pop()
            for n, (depth, fr, mt, nn, top, low, kind, vn) in sorted(seen.items(), key=lambda x: -x[1][0]):
                if kind == 'floor' and depth < 0.02:
                    continue
                mname = {-1: 'objects', -2: 'border', -3: 'drop'}.get(mt, 'mat %3d' % mt)
                print('    frame %+d %-5s %-8s n (%5.2f %5.2f %5.2f) v.n %5.2f corner below plane %.3f  y %.2f..%.2f over box bottom' % (fr, kind, mname, *nn, vn, depth, low, top))
            ks = set(v[6] for v in seen.values() if not (v[6] == 'floor' and v[0] < 0.02))
            kinds['wall' if 'wall' in ks else 'step' if 'step' in ks else 'slope (kerb, bank)' if 'slope' in ks else 'floor only' if ks else 'nothing'] += 1
    print('hits:', dict(kinds))


if __name__ == '__main__':
    main()
