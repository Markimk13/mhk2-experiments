"""Shift points of a way sideways in geo_routes.inc: route_shift.py <way from 1> <point>=<units to the right of the way> ... [--write]"""
import sys,re,math
sys.path.insert(0,"sandbox/tools"); import route_build as RB
p="sandbox/tools/geo_routes.inc"; raw=open(p).read()
names=re.findall(r"^; track \d+ (.*)$",raw,re.M); R=RB.decode(RB.read_inc())
for r,n in zip(R,names): r["name"]=n
assert b"".join(RB.encode(r,True) for r in R)==RB.read_inc(), "the table does not survive decode and encode"
way=int(sys.argv[1])-1; P=R[way]["points"]; Q=list(P)
for s in sys.argv[2:]:
    if s=="--write": continue
    i,w=s.split("="); i=int(i); w=float(w); dx,dz=P[i+1][0]-P[i-1][0],P[i+1][2]-P[i-1][2]; L=math.hypot(dx,dz)
    Q[i]=(P[i][0]+dz/L*w,P[i][1],P[i][2]-dx/L*w,P[i][3]); print(i,[round(v,1) for v in P[i]],[round(v,1) for v in Q[i]])
R[way]["points"]=Q
if "--write" in sys.argv: RB.write_inc(p,R,True)   # then asm2py.py
