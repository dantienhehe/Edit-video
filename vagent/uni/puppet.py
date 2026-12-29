"""Uni puppet: animates the ORIGINAL mascot PNGs (no redraw). Eyes/mouth are cut from the art and squashed for blink and lip-sync;
head, hair and forearms move with smooth warp fields, so there are no seams. The shirt logo follows the sub-brand."""
import cv2, numpy as np
from PIL import Image

from ..common import ROOT
B=str(ROOT/'brands'/'unigroup')+'/'
def load(n): return np.array(Image.open(f'{B}mascot/{n}.png').convert('RGBA')).astype(np.float32)
# boxes x0,y0,x1,y1 in source pixels; arm: elbow pivot, hand point, radius of influence
R=dict(
 like=dict(f='thumbs_up_both',eyes=[(296,182,372,262),(432,186,506,270)],mouth=(326,268,456,356),neck=(385,385),logo=(385,618,190,0),clear=(290,530,470,712),arms=[((80,440),(60,330),105),((690,440),(720,330),105)]),
 point=dict(f='point',eyes=[(320,186,376,266),(430,192,506,276)],mouth=(358,280,446,336),neck=(410,370),logo=(400,620,190,2),clear=(305,525,498,715),arms=[((190,560),(50,410),92)]),
 think=dict(f='thinking_question',eyes=[(182,290,264,384),(318,268,394,358)],mouth=(280,384,322,440),neck=(320,470),logo=(362,712,112,0),clear=(232,670,395,826),arms=[]),
 cheer=dict(f='cheer_certificate',eyes=[(388,476,462,566),(510,462,590,552)],mouth=(428,556,560,642),neck=(500,680),logo=(495,915,168,0),clear=(405,825,600,1010),arms=[((735,640),(820,420),150)]),
 bag=dict(f='thumbs_up_backpack',eyes=[(300,158,376,240),(420,182,496,266)],mouth=(332,254,432,316),neck=(370,350),logo=(342,612,160,4),clear=(245,515,428,706),arms=[((110,480),(85,330),105)]),
)
def read_logo(path=None): return np.array(Image.open(path or B+'logos/uniwrite.png').convert('RGBA')).astype(np.float32)
def over(dst,src,x,y):
    h,w=src.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(dst.shape[1],x+w),min(dst.shape[0],y+h)
    if x1<=x0 or y1<=y0:return
    s=src[y0-y:y1-y,x0-x:x1-x];a=s[...,3:]/255;d=dst[y0:y1,x0:x1];d[...,:3]=s[...,:3]*a+d[...,:3]*(1-a);d[...,3:]=np.maximum(d[...,3:],s[...,3:])
def fill_holes(m):
    c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);o=np.zeros_like(m);cv2.drawContours(o,c,-1,255,-1);return o
def biggest(m,k=1):
    n,l,s,_=cv2.connectedComponentsWithStats(m);i=1+np.argsort(-s[1:,4])[:k];return (np.isin(l,i)*255).astype(np.uint8)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class Pose:
    def __init__(s,key,flip=False,logo=None):
        logo=read_logo(logo)
        c=R[key];im=load(c['f']);s.key=key;H,W=im.shape[:2]
        a=(im[...,3]>40).astype(np.uint8)
        if key=='think':
            im[:235,495:]=0;im=im[:826].copy();H=826 # bubble is drawn by the scene; ragged bottom hidden by the desk
            wh=((im[...,:3].min(2)>226)|(im[...,3]<40)).astype(np.uint8);wh=cv2.erode(wh,np.ones((2,2)))
            lab=cv2.connectedComponents(wh,connectivity=4)[1];out=set(np.unique(lab[:800,0]))|set(np.unique(lab[:800,-1]));out.discard(0)
            m=np.isin(lab,list(out));m=cv2.dilate(m.astype(np.uint8),np.ones((3,3)));im[m>0]=0
            a=(im[...,3]>40).astype(np.uint8)
        n,l,st,_=cv2.connectedComponentsWithStats(a)
        for i in range(1,n):
            if st[i,4]<(2500 if key!='cheer' else 1800): im[l==i]=0
        # shirt logo swap
        x0,y0,x1,y1=c['clear'];r=im[y0:y1,x0:x1];sat=r[...,:3].max(2)-r[...,:3].min(2);m=((sat>26)*255).astype(np.uint8)
        if key=='think': # keep the sleeve outline and hand
            m[:, :]=np.where(sat>60,255,0)
        m=cv2.dilate(m,np.ones((9,9)));rgb=np.ascontiguousarray(r[...,:3]).astype(np.uint8);f=cv2.inpaint(rgb,m,5,cv2.INPAINT_TELEA);w=cv2.GaussianBlur(m,(0,0),2)[...,None]/255.
        r[...,:3]=f*np.maximum(w,m[...,None]/255.)+r[...,:3]*(1-np.maximum(w,m[...,None]/255.))
        if flip: im=im[:,::-1].copy()
        fx=(lambda x:W-x) if flip else (lambda x:x)
        fb=(lambda b:(W-b[2],b[1],W-b[0],b[3])) if flip else (lambda b:b)
        cx,cy,lw,rot=c['logo'];cx=fx(cx);rot=-rot if flip else rot
        lh=int(lw*logo.shape[0]/logo.shape[1]);L=cv2.resize(logo,(lw,lh),interpolation=cv2.INTER_AREA);p=20;L=cv2.copyMakeBorder(L,p,p,p,p,cv2.BORDER_CONSTANT)
        L=cv2.warpAffine(L,cv2.getRotationMatrix2D((L.shape[1]/2,L.shape[0]/2),-rot,1),(L.shape[1],L.shape[0]));over(im,L,int(cx-L.shape[1]/2),int(cy-L.shape[0]/2))
        s.W,s.H=W,H;s.parts=[]
        def cut(box,kind):
            x0,y0,x1,y1=fb(box);r=im[y0:y1,x0:x1].copy();lum=r[...,:3].mean(2)
            m=((lum<(125 if kind=='eye' else 150))*255).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5)));m=biggest(fill_holes(m))
            D=17 if kind=='eye' else 11
            hard=cv2.dilate(m,np.ones((3,3)));al=cv2.GaussianBlur(hard,(0,0),0.8)
            pt=r.copy();pt[...,3]=al
            im8=np.ascontiguousarray(r[...,:3]).astype(np.uint8);f=cv2.inpaint(im8,cv2.dilate(m,np.ones((D,D))),7,cv2.INPAINT_TELEA).astype(np.float32)
            f2=cv2.GaussianBlur(f,(0,0),5);w=cv2.GaussianBlur(cv2.dilate(m,np.ones((D,D))),(0,0),1.5)[...,None]/255.
            im[y0:y1,x0:x1,:3]=f2*w+r[...,:3]*(1-w)
            ys,xs=np.where(hard>0);bx=(xs.min(),ys.min(),xs.max()+1,ys.max()+1);q=pt[bx[1]:bx[3],bx[0]:bx[2]]
            return dict(kind=kind,img=q,x=x0+bx[0],y=y0+bx[1])
        for e in c['eyes']: s.parts.append(cut(e,'eye'))
        s.parts.append(cut(c['mouth'],'mouth'))
        s.base=im;s.neck=(fx(c['neck'][0]),c['neck'][1]);s.arms=[((fx(e[0]),e[1]),(fx(h[0]),h[1]),rr) for e,h,rr in c['arms']]
        hsv=cv2.cvtColor((im[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2HSV);hair=((hsv[...,0]>8)&(hsv[...,0]<38)&(hsv[...,1]>.55)&(im[...,3]>40)).astype(np.float32)
        s.yy,s.xx=np.mgrid[0:H+0,0:W].astype(np.float32);nk=s.neck[1]
        s.hw=cv2.GaussianBlur(cv2.dilate(hair,np.ones((9,9))),(0,0),9)*ss(nk-150,nk+230,s.yy)
        if key=='cheer': s.hw*=(s.xx>190)
        s.cap=None
    def render(s,mouth=(1,1),blink=1.,head=0.,sway=0.,arms=(0,0),phase=0.,pad=70):
        """mouth=(open 0..1.2, width); blink 0..1; head/arms in degrees; sway px."""
        im=s.base.copy()
        for p in s.parts:
            q=p['img'];h,w=q.shape[:2]
            if p['kind']=='eye':
                if blink<.22:
                    cx,cy=p['x']+w/2,p['y']+h*.5;n=4;lay=np.zeros((int(h+40)*n,int(w+40)*n),np.uint8)
                    cv2.ellipse(lay,(lay.shape[1]//2,lay.shape[0]//2-int(6*n)),(int(w*.46*n),int(13*n)),0,12,168,255,int(5.5*n),cv2.LINE_AA)
                    lay=cv2.resize(lay,(int(w+40),int(h+40)),interpolation=cv2.INTER_AREA);c4=np.zeros(lay.shape+(4,),np.float32);c4[...,:3]=(58,28,18);c4[...,3]=lay;over(im,c4,int(cx-lay.shape[1]/2),int(cy-lay.shape[0]/2));continue
                k=max(.13,blink);nh=max(4,int(round(h*k)));over(im,cv2.resize(q,(w,nh),interpolation=cv2.INTER_AREA),p['x'],int(p['y']+h*.56-nh*.56))
            else:
                k=max(.16,mouth[0]);nh=max(5,int(round(h*k)));nw=max(8,int(round(w*mouth[1])));over(im,cv2.resize(q,(nw,nh),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC).clip(0,255),int(p['x']+w/2-nw/2),int(p['y']+(h-nh)*.22))
        if s.cap is not None: 
            t=s.cap; im=cv2.copyMakeBorder(im,0,0,0,0,cv2.BORDER_CONSTANT)
        im[...,:3]*=im[...,3:]/255
        T=pad+(150 if s.cap is not None else 0);im=cv2.copyMakeBorder(im,T,pad//2,pad,pad,cv2.BORDER_CONSTANT)
        if s.cap is not None: 
            c,cx,cy=s.cap;cc=c.copy();a=cc[...,3:]/255;y0,x0=cy+T,cx+pad;d=im[y0:y0+c.shape[0],x0:x0+c.shape[1]];d[...]=np.concatenate([cc[...,:3]*a,cc[...,3:]],2)+d*(1-a)
        yy,xx=np.mgrid[0:im.shape[0],0:im.shape[1]].astype(np.float32);X=xx-pad;Y=yy-T
        dx=np.zeros_like(X);dy=np.zeros_like(X);nx,ny=s.neck
        def rot(px,py,deg,w):
            th=np.deg2rad(deg)*w;c,ss_=np.cos(th),np.sin(th);ux,uy=X-px,Y-py;return (c*ux+ss_*uy)-ux,(-ss_*ux+c*uy)-uy
        a,b=rot(nx,ny,head,(1-ss(ny-40,ny+190,Y))*((1-ss(205,285,np.hypot(X-500,(Y-490)*.95))) if s.key=='cheer' else 1));dx+=a;dy+=b
        for (e,h,r),d in zip(s.arms,arms):
            v=np.array(h,float)-e;n=np.hypot(*v);v/=n;t=(X-e[0])*v[0]+(Y-e[1])*v[1];perp=np.abs(-(X-e[0])*v[1]+(Y-e[1])*v[0])
            w=ss(-20,n*.75,t)*(1-ss(r*.95,r*1.5,perp));a,b=rot(e[0],e[1],d,w);dx+=a;dy+=b
        hw=np.zeros_like(X);hw[T:T+s.H,pad:pad+s.W]=s.hw
        dx-=sway*hw*np.sin(phase-(Y-ny)/130)
        return cv2.remap(im,xx+dx,yy+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT),pad,T
def add_cap(pose):
    ban=np.array(Image.open(B+'raw/uniwrite_banner.png').convert('RGB')).astype(np.float32);k=3365/1600;x0,y0,x1,y1=[int(v*k) for v in (822,146,1010,250)];r=ban[y0:y1,x0:x1]
    sat=r.max(2)-r.min(2);lum=r.mean(2);X=np.arange(r.shape[1])[None]/k+822;Y=np.arange(r.shape[0])[:,None]/k+146
    dark=(lum<78)&(sat<60);tas=(X>976)&(X<996)&(Y>176)&(lum<215)&(sat>30);dark&=~((Y>222)|((Y>198)&(X>974)));m=biggest(cv2.morphologyEx(((dark|tas)*255).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5))))
    a=cv2.GaussianBlur(m,(0,0),1.0);c=np.dstack([r,a])
    # eyes in banner (display) 890.5,280 / 935.5,283 -> source like: 333,222 / 469,230
    f=(469-333)/((935.5-890.5)*k);c=cv2.resize(c,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC).clip(0,255);ex,ey=(890.5*k-x0)*f,(280*k-y0)*f
    pose.cap=(c,int(333-ex),int(222-ey));return pose

import re,unicodedata,json,os
def viseme(w):
    w=unicodedata.normalize('NFD',w.lower());w=unicodedata.normalize('NFC',re.sub('[\u0300\u0301\u0303\u0309\u0323]','',w))
    for ch,v in (('aăâ',(1.0,.95)),('oôơ',(.85,.68)),('uư',(.5,.55)),('eê',(.65,1.0)),('iy',(.42,1.05))):
        if any(c in w for c in ch): return v
    return (.3,.8)
def word_times(t,a,b):
    ws=t.split();wt=[2+min(len(w),6)*.35+(2.6 if w[-1] in '.,?!:' else 0) for w in ws];S=sum(wt);o=[]
    for w,x in zip(ws,wt): o.append([w,a,a+x/S*(b-a)]);a+=x/S*(b-a)
    return o
