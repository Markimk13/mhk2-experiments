"""How near an item must come to hit a kart, beside it: Fakebox, X-Feld and Wurfloch, normal and special.

usage: item_reach.py <build dir> <Groesse in %> <kart size in %>      (E2E_PLANNERS as the patcher prints it)

The computer kart drops the item, the test moves it towards player 1 from the side; the recorder of
item_log.py gives the first hit. The Glibberkugel moves by itself, so it reports "no hit" here. About 60 s.
"""
import sys,os,time,math,struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import item_base as B
P=B.P
build,fac,size=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
g=B.Sim(build)
try:
    cells={("size",k):fac for k in (1,4,5,6)}; cells.update({("hit",k):0 for k in (0,1,4,5,6)})
    g.race(B.settings(track=3,karts=2,sizes=size,cells=cells)); me,other=g.cs[0],g.cs[1]
    for special in (0,1):
        for kind in (1,5,6,4):
            g.ghosts([me]); e=None
            e=g.fire(other,kind,special,1)
            if not e: print('none',kind); continue
            g.place(e,(0,500,0)) 
            m=g.u32(e+P.ITEM_MODEL[kind]) if kind in P.ITEM_MODEL else 0
            sc=g.f(m+0x2c) if m else None
            if kind==4:
                g.wait(.1+ .1*2.5*(3 if special else 1)*fac/100)
            g.calm(me,6); g.log_items.take()
            c=g.vec(me+0x10); f,r=g.axes(me)
            g.write(me+0x2AC,b'\0')
            res=[]
            hit=None
            top=2.0*3*fac/100+2+size/100*2
            d=top
            while d>0 and not hit:
                p=(c[0]+r[0]*d,c[1],c[2]+r[1]*d)
                g.place(e,p); time.sleep(.02)
                for ev in g.log_items.take():
                    if ev['what']=='hit' and ev['car']==me: hit=ev
                d-=max(.05,top/120)
            if hit: print('reach kind',B.NAMES[kind],'special',special,'size%',fac,'kart',size,'first hit at',round(math.hypot(hit['at'][0]-hit['cat'][0],hit['at'][2]-hit['cat'][2]),2),'3D',round(math.dist(hit['at'],hit['cat']),2),'model scale',sc,'hole size',hit['size'],flush=True)
            else: print('no hit',B.NAMES[kind],special,fac,size,'scale',sc,flush=True)
            g.calm(me,8)
finally: g.kill(); B.T.restore()
