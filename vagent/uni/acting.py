"""Uni: poses, faces and the small motions that keep each pose alive.

python3 -m vagent.uni.acting sheet.png   # contact sheet of every pose and face"""
import copy,math

from .rig import *

A=lambda k,up=0,fo=0,h='fist',**q:dict(dict(k=k,up=up,fo=fo,hand=h,rot=0,front=False,letter=0,lr=0),**q)
b=dict(hL=0,hR=0,kL=0,kR=0,lean=0,head=0,hd=(0,0),lift=0,hip=0)
HIP=A('hip')
# up/fo in degrees, + = towards the head (same meaning on both sides)
POSE=dict(
 idle=dict(b,aL=HIP,aR=HIP),
 wave=dict(b,aL=HIP,aR=A('raise',-6,0,'open'),head=5),
 cheeks=dict(b,aL=A('bent',10,34,front=True),aR=A('bent',10,34,front=True),head=-5),
 panic=dict(b,aL=A('raise',4,30,'open',front=True),aR=A('raise',4,30,'open',front=True),hL=6,hR=6,hd=(0,8)),
 think=dict(b,aL=HIP,aR=A('bent',12,34,'point',front=True,rot=-10),head=7),
 cheer=dict(b,aL=A('raise',0,0,'open'),aR=A('raise',0,0,'open'),hL=30,hR=30,kL=-66,kR=-66,lift=40),
 flex=dict(b,aL=A('bent',4,34),aR=A('bent',4,34),hL=12,hR=12,head=-3),
 shrug=dict(b,aL=A('bent',-8,-30,'open'),aR=A('bent',-8,-30,'open'),head=8),
 pointR=dict(b,aL=HIP,aR=A('bent',4,0,'point'),head=4,lean=3),
 pointL=dict(b,aL=A('bent',4,0,'point'),aR=HIP,head=-4,lean=-3),
 turn=dict(b,aL=A('bent',-4,-22,'point'),aR=A('bent',0,20),head=-6,lean=-6,hL=10,hR=8),
 aha=dict(b,aL=HIP,aR=A('raise',4,0,'point',rot=20),head=-4,hd=(0,-6)),
 droop=dict(b,aL=HIP,aR=HIP,head=9,hd=(0,20),lean=3),
 blown=dict(b,aL=A('raise',-6,-4,'open'),aR=A('bent',-4,-26,'open'),lean=10,head=8,hL=-14,hR=38,kR=10,lift=30),
 like=dict(b,aL=A('like',0,0,'thumb'),aR=A('like',0,0,'thumb')),
 show=dict(b,aL=HIP,aR=A('raise',-4,0,letter=1),head=4),
 grab=dict(b,aL=A('bent',0,20,'open'),aR=A('bent',0,24,letter=1),head=6,lean=5,hL=8,hR=8),
)
# faces
EX=dict(
 vui=dict(mouth='smile',brow=(3,0)),noi=dict(),cuoi=dict(eyes='happy',mouth='grin',blush=.5,brow=(6,0)),hao=dict(eyes='big',mouth='grin',brow=(9,0)),
 soc=dict(eyes='shock',mouth='shout',gloom=.9,brow=(16,8)),choang=dict(eyes='dizzy',mouth='wobble',sweat=2,brow=(5,14)),nghi=dict(eyes='half',mouth='o',brow=(1,-13),look=(5,-5)),
 sao=dict(eyes='star',mouth='grin',brow=(12,0),blush=.4),khoc=dict(eyes='teary',mouth='cry',tears=1,brow=(7,18)),buon=dict(eyes='teary',mouth='sad',brow=(5,18)),
 tim=dict(eyes='heart',mouth='grin',blush=1,brow=(8,4)),nhay=dict(eyes='wink',mouth='grin',brow=(5,0),blush=.4),co=dict(eyes='squeeze',mouth='grit',brow=(-1,-16),sweat=1),ngac=dict(eyes='big',mouth='o',brow=(15,4)),nghiem=dict(mouth='talk',brow=(0,-9)))
EX['nghi_trai']=dict(EX['nghi'],look=(-9,-5))

def lerp(a,z,t):
    if isinstance(a,dict):
        o={}
        for k in set(a)|set(z):
            u,v=a.get(k,z.get(k) if not isinstance(z.get(k),(int,float)) else 0),z.get(k,a.get(k) if not isinstance(a.get(k),(int,float)) else 0)
            if k in('letter','front'): o[k]=z.get(k,0);continue
            o[k]=lerp(u,v,t)
        return o
    if isinstance(a,(tuple,list)): return tuple(lerp(u,v,t) for u,v in zip(a,z))
    if isinstance(a,str): return z if t>.35 else a
    return a+(z-a)*t
def run(F,d,letter):
    s,c=math.sin(F/1.9),math.cos(F/1.9);p=dict(b);p.update(lean=9*d,head=-4*d,hip=0,hL=-44*s,hR=-44*s,kL=d*(28-34*c),kR=-d*(28+34*c),lift=22)
    if d<0: p['kL'],p['kR']=-(28+34*c),(28-34*c)
    p['aL']=A('bent',9*s,10+26*s);p['aR']=A('bent',-9*s,10-26*s)
    if letter: p['aR']=A('raise',-6+4*s,3*c,letter=1,lr=8*s)
    return p,-26*abs(c)
def pose_at(k,F,t):
    dy=0
    if k in('run','runL','runb'): return run(F,-1 if k=='runb' else 1,k=='runL')
    p=copy.deepcopy(POSE[k]);s=math.sin
    L,Rr=p['aL'],p['aR']
    if k=='wave': Rr['up']=-6+7*s(F/2.4);Rr['fo']=20*s(F/2.4-.6);Rr['rot']=10*s(F/2.4-1.2);p['head']+=3*s(F/4.8);dy=-10*abs(s(F/4.8))
    if k=='cheer':
        q=abs(s(t/5.2));dy=-95*q;p['hL']=p['hR']=6+26*q;p['kL']=p['kR']=-66*q;p['lift']=42*math.cos(t/5.2)*(-1 if s(t/5.2)>0 else 1);w=s(F/2.2)
        L['up']=6*w;Rr['up']=-6*w;L['fo']=14*s(F/2.2-.7);Rr['fo']=-14*s(F/2.2-.7);L['rot']=8*s(F/2.2-1.3);Rr['rot']=-L['rot'];p['head']=6*s(t/5.2)
    if k=='panic':
        p['head']=9*s(F/2.1);p['hd']=(5*s(F/1.05),8);p['lean']=3*s(F/4.2)
        for z,g in((L,1),(Rr,-1)): z['fo']=30+7*s(F/1.4+g);z['up']=6+3*s(F/2.1)*g
    if k=='flex':
        d=math.exp(-t/4);dy=-3*abs(s(F*1.4));p['head']=-3+1.5*s(F*1.7)
        for z in(L,Rr): z['up']=4+3*s(F*1.6)-14*d;z['fo']=34+4*s(F*1.6)-50*d
    if k=='droop': p['hd']=(3*s(F*1.5),24);p['head']=9+2*s(F/3);p['hL']=p['hR']=-3
    if k=='blown': L['up']=-6+9*s(F/1.4);L['fo']=-4+16*s(F/1.4-.8);Rr['up']=-4+9*s(F/1.2);Rr['fo']=-26+18*s(F/1.2-.8);p['hd']=(3*s(F*1.3),0)
    if k=='turn': g=t/2.9;L['up']=-4+7*s(g);L['fo']=-18+16*math.cos(g);L['rot']=10*math.cos(g);p['lean']=-6+3*s(g);Rr['fo']=20-6*s(g)
    if k=='think': p['head']=7+2.5*s(F/6);Rr['fo']=33+3*s(F/3);Rr['rot']=-10+9*max(0,s(F/2.6))
    if k=='shrug':
        dy=-6*abs(s(t/5));p['head']=8+3*s(F/5)
        for z in(L,Rr): z['up']=-8+7*abs(s(t/5));z['fo']=-30+6*s(F/3.5)
    if k=='show': Rr['up']=-4+5*s(F/4);Rr['fo']=8*s(F/4-.7);Rr['lr']=-6+10*s(F/4-1.2);dy=-14*abs(s(F/5.5));p['head']=4+3*s(F/5.5)
    if k in('pointL','pointR'): z=L if k=='pointL' else Rr;g=max(0,s(F/3.4));z['up']=4-7*g;z['fo']=16*g;z['rot']=8*g;p['head']+=2*s(F/6.8)
    if k=='aha': dy=-60*abs(s(min(t,12)/12*math.pi)) if t<12 else 0;Rr['up']=4+4*s(F/3);Rr['fo']=6*s(F/3-.7)
    if k=='like':
        g=max(0,s(F/3.4));p['head']+=5*s(F/6.8);dy=-8*g
        for z in(L,Rr): z['up']=5*g;z['fo']=6*g;z['rot']=-10*g
    if k=='cheeks':
        p['head']=-8*s(F/6);p['lean']=5*s(F/6);dy=-7*abs(s(F/6))
        for z,g in((L,1),(Rr,-1)): z['fo']=32+4*s(F/3);z['up']=10+4*s(F/6)*g
    if k=='grab': p['head']=6+3*s(F/3);L['fo']=20+10*s(F/3)
    return p,dy

def sheet(out):
    r=Rig();P=list(POSE);X=list(EX);n=max(len(P),len(X));S=skia.Surface(8*340,math.ceil(n/8)*700);c=S.getCanvas();c.clear(skia.ColorWHITE)
    f=skia.Font(skia.Typeface.MakeFromFile(B+'fonts/Montserrat-Bold.ttf'),24)
    for i in range(n):
        p,e=P[i%len(P)],X[i%len(X)];c.save();c.translate(i%8*340+15,i//8*700+70);c.scale(.4,.4);r.draw(c,POSE[p],EX[e],(.9,1),i*7);c.restore();t=f'{p} + {e}';c.drawString(t,i%8*340+170-f.measureText(t)/2,i//8*700+610,f,pt((183,25,47)))
    S.makeImageSnapshot().save(str(out))


if __name__=='__main__':
    import sys
    sheet(sys.argv[1] if len(sys.argv)>1 else 'uni_sheet.png')
