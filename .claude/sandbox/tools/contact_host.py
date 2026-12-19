"""The contact code of the real exe on a box and triangles, without the game (issue #32; sandbox only).

contact_host.c loads an exe's image at its own address in a 32-bit program of its own and calls only the pure
functions 0x4EFD90 (a pair of shapes), 0x4EF7C0 (its contact) and 0x4EFA70 (merging). Class Host gives a box
(the chassis: half sizes .625 forward, .2 up, .555 side, centre .0875 in front of the body) and triangles to it.
The program is built with the Visual Studio compiler on the first use, into builds/contact_host.

usage (from .claude/sandbox): py tools/contact_host.py <NN> <new exe> [--base exe] [--seconds 40] [--seed 1] [--all-on]
    Random boxes at the triangles of track NN (work/lNN/data/mk2/levelNN/objects/level.bsp) through both exes (the default base: the
    original). Counts the contacts that differ; "unexpected" are those that are not a push tilted against its
    triangle, with an edge switched off, that now has the triangle's own normal and the same points.
    --all-on: every edge counts as a real edge; then nothing may change.
"""
import argparse, collections, math, os, random, struct, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(H, "..")
OUT = os.path.join(ROOT, "builds", "contact_host")


def build():
    exe, src = os.path.join(OUT, "host.exe"), os.path.join(H, "contact_host.c")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        os.makedirs(OUT, exist_ok=True)
        sys.path.insert(0, H)
        import paths
        cl = paths.msvc_tool("ml.exe")
        if not cl:
            raise SystemExit("needs Visual Studio with the C++ tools (MSVC x86)")
        vcvars = os.path.join(cl[:cl.upper().index("\\VC\\") + 4], "Auxiliary", "Build", "vcvarsamd64_x86.bat")
        bat = os.path.join(OUT, "build.bat")
        with open(bat, "w") as f:
            f.write('@echo off\ncall "%s" >nul\ncd /d "%%~dp0"\ncl /nologo /O1 /GS- "%s" /link /BASE:0x10000 /FIXED '
                    '/DYNAMICBASE:NO /OUT:host.exe\n' % (vcvars, os.path.abspath(src)))
        subprocess.run(["cmd", "/c", bat], check=True, stdout=subprocess.DEVNULL)
    return exe


class Host:
    def __init__(s, exe=None, *patch):
        """patch: address, hex bytes, ... written into the image first"""
        s.p = subprocess.Popen([build(), os.path.abspath(exe or os.path.join(ROOT, "work", "MHK2-XXL.orig.exe")), "24", *patch],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def run(s,m,half,tris,tol=.05,eps=.05):
        """m = (x axis, y axis, z axis, position); tris = [(a,b,c,n,bits)]"""
        b=struct.pack('<4f',tol,*half)+b''.join(struct.pack('<4f',*v,0) for v in m[:3])+struct.pack('<4f',*m[3],1)+struct.pack('<if',len(tris),eps)
        for a,q,c,n,f in tris: b+=struct.pack('<12fi',*a,*q,*c,*n,f)
        s.p.stdin.write(b); s.p.stdin.flush(); out=[]
        rd=s.p.stdout.read
        for _ in tris:
            d=rd(160); f=struct.unpack('<40f',d); i=struct.unpack('<40I',d)
            # res index r: floats; U(res,o) byte offsets
            out.append(dict(ok=i[0],axis=f[1:4],dist=f[4],nA=i[5],nB=i[6],fB=i[8],mB=i[9],q=i[10],n=i[11],normal=f[12:15],pts=[f[15+4*k:19+4*k] for k in range(min(4,i[11]))]))
        nc,=struct.unpack('<I',rd(4)); con=[]
        for _ in range(nc):
            d=rd(0xE0); k,=struct.unpack_from('<I',d,0xAC)
            con.append((struct.unpack_from('<3f',d,0),[struct.unpack_from('<4f',d,12+40*j) for j in range(min(k,4))]))
        return out,con


def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lv")
    ap.add_argument("exe")
    ap.add_argument("--base")
    ap.add_argument("--seconds", type=float, default=40)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--all-on", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, H)
    import bsp_edge_flags as B
    random.seed(a.seed)
    T = B.tri_list(os.path.join(ROOT, "work", "l%s" % a.lv, "data", "mk2", "level%s" % a.lv, "objects", "level.bsp"))
    FL, N = B.build(T)
    S, P = Host(a.base), Host(a.exe)
    grid=collections.defaultdict(list)
    for i,(A,b,c,*_) in enumerate(T):
        if N[i] is None: continue
        for x in range(int(min(A[0],b[0],c[0])//4),int(max(A[0],b[0],c[0])//4)+1):
            for z in range(int(min(A[2],b[2],c[2])//4),int(max(A[2],b[2],c[2])//4)+1): grid[x,z].append(i)
    def unit(v): l=math.sqrt(dot(v,v)); return tuple(x/l for x in v)
    cnt=collections.Counter(); t0=time.time(); bad=[]
    while time.time()-t0<a.seconds:
        i=random.randrange(len(T))
        if N[i] is None: continue
        A,b,c=T[i][:3]; u,v=random.random(),random.random()
        if u+v>1: u,v=1-u,1-v
        p=[A[k]+u*(b[k]-A[k])+v*(c[k]-A[k]) for k in range(3)]
        n=N[i] if random.random()<.8 else unit([random.gauss(0,1) for _ in '123'])
        up=unit([n[k]+random.gauss(0,.04 if random.random()<.7 else .6) for k in range(3)]); f=unit(cross(up,[random.gauss(0,1) for _ in '123'])); s=cross(f,up)
        h=random.uniform(-.05,.06)+.2
        pos=[p[k]+up[k]*h for k in range(3)]
        ids=[j for j in {j for x in range(int((pos[0]-.9)//4),int((pos[0]+.9)//4)+1) for z in range(int((pos[2]-.9)//4),int((pos[2]+.9)//4)+1) for j in grid[x,z]} if all(min(q[k] for q in T[j][:3])<pos[k]+.9 and max(q[k] for q in T[j][:3])>pos[k]-.9 for k in range(3))][:60]
        ts=[(*T[j][:3],N[j],15 if a.all_on else FL[j]) for j in ids]
        o1,c1=S.run((f,up,s,pos),(.625,.2,.555),ts); o2,c2=P.run((f,up,s,pos),(.625,.2,.555),ts)
        cnt['boxes']+=1
        for j,x,y in zip(ids,o1,o2):
            if not x['q']: 
                cnt['none']+=1
                if y['q']: bad.append(('new',j))
                continue
            cnt['contacts']+=1
            if repr(x)==repr(y): continue
            own=abs(abs(dot(y['normal'],N[j]))-1)<1e-4; same=x['pts']==y['pts'] and x['n']==y['n']
            cnt['changed']+=1
            if not(own and same and FL[j]!=15): bad.append((j,FL[j],x['normal'],y['normal'],N[j]))
            cnt['side flipped' if dot(x['normal'],y['normal'])<0 else 'same side']+=1
            tl=math.degrees(math.acos(max(-1,min(1,dot(x['normal'],y['normal']))))); cnt['tilt<%d'%(10*(int(tl//10)+1))]+=1
            cnt['min depth changed %.2f'%(math.floor(min(q[3] for q in x['pts'])*100)/100)]+=1
    print(a.lv, "seed", a.seed, "all edges on" if a.all_on else "", dict(cnt), "unexpected", len(bad), bad[:3])


if __name__ == "__main__":
    main()
