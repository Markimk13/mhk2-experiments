"""Which karts a Wurfloch swallows: eight places of a hole round player 1 (flat distance, height).

usage: item_holehit.py <build dir> <Groesse in %> <0 normal | 1 special>
(E2E_PLANNERS as the patcher prints it)

The hole belongs to the computer kart, is full grown and put there for 0.15 s; the recorder of
item_log.py says whether it hit. Expected: a hit within 0.95 x the size on the ground and within
1.6 + half that distance in height. Prints OK / WRONG per place.
"""
import sys,os,time,math,struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P=B.P
g=B.Sim(sys.argv[1]); fac=int(sys.argv[2]); sp=int(sys.argv[3])
try:
    g.race(B.settings(track=3,karts=2,cells={("size",4):fac,("hit",4):0})); me,o=g.cs
    R=2.5*(3 if sp else 1)*fac/100*.95
    for fd,dy,want in ((.9,0,1),(1.08,0,0),(.2,1.6+.1*R+1,0),(.2,1.0+.1*R-.5 if R<5 else .1*R+1,1),(.8,-(1.0+.4*R),1),(.8,-(2.8+.4*R),0),(0,1.2,1),(0,2.6,0)):
        g.ghosts([me,o]); e=g.fire(o,P.PU_HOLE,sp,1)
        t0=time.time()
        while g.f(e+0x5c)<R/.95-.01 and time.time()-t0<8: time.sleep(.02)
        g.calm(me,6); c=g.vec(me+0x10); f,r=g.axes(me)
        g.place(e,(c[0]+r[0]*fd*R,c[1]+dy,c[2]+r[1]*fd*R)); g.log_items.take(); g.write(me+0x2AC,b'\0'); time.sleep(.15)
        h=[x for x in g.log_items.take() if x['what']=='hit' and x['car']==me]
        print('size',round(R/.95,1),'flat',round(fd*R,1),'hole above kart by',round(dy,1),'hit' if h else 'no hit','OK' if bool(h)==bool(want) else 'WRONG',flush=True)
        g.place(e,(0,900,0)); g.wait(.3)
finally: g.kill(); B.T.restore()
