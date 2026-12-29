"""Uni cut-out rig: head, hair, torso, sleeves, hands, shorts and shoes are pieces of the ORIGINAL mascot art. Sleeves are textured meshes
skinned to shoulder/elbow, with the shoulder seam pinned under the torso. Only bare legs, hidden hair and emotion symbols are drawn."""
import math
import cv2,numpy as np,skia
from PIL import Image
from .puppet import Pose,add_cap,load,fill_holes,biggest,B
INK=(74,60,56);CX=382
def C(r,g,b,a=255): return skia.Color(int(r),int(g),int(b),int(a))
def pt(c,w=None,cap=True,a=255):
    p=skia.Paint(AntiAlias=True,Color=C(*c,a))
    if w: p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def path(ps,close=False):
    q=skia.Path();q.moveTo(*map(float,ps[0]))
    for x in ps[1:]: q.lineTo(*map(float,x))
    if close:q.close()
    return q
def smooth(ps,close=False):
    q=skia.Path();n=len(ps)
    if close:
        m=lambda i:((ps[i%n][0]+ps[(i+1)%n][0])/2,(ps[i%n][1]+ps[(i+1)%n][1])/2);q.moveTo(*m(-1))
        for i in range(n): q.quadTo(*map(float,ps[i]),*m(i))
        q.close();return q
    q.moveTo(*map(float,ps[0]))
    for i in range(1,n-1):
        e=ps[i+1] if i==n-2 else ((ps[i][0]+ps[i+1][0])/2,(ps[i][1]+ps[i+1][1])/2);q.quadTo(*map(float,ps[i]),*map(float,e))
    return q
def poly(shape,ps,blur=.7):
    m=np.zeros((shape[0]*4,shape[1]*4),np.uint8);cv2.fillPoly(m,[(np.array(ps,float)*4).astype(np.int32)],255);return cv2.GaussianBlur(cv2.resize(m,(shape[1],shape[0]),interpolation=cv2.INTER_AREA),(0,0),blur).astype(np.float32)/255
def img(a): return skia.Image.fromarray(np.ascontiguousarray(a.clip(0,255).astype(np.uint8)),colorType=skia.kRGBA_8888_ColorType)
SM=skia.SamplingOptions(skia.CubicResampler.Mitchell())
def crop(a,m=None):
    if m is not None: a=a.copy();a[...,3]*=m
    ys,xs=np.where(a[...,3]>4);x0,y0,x1,y1=xs.min(),ys.min(),xs.max()+1,ys.max()+1;return img(a[y0:y1,x0:x1]),x0,y0
class Rig:
    def __init__(s,logo=None):
        P=Pose('like',logo=logo);im=P.base;H,W=im.shape[:2];raw=load('thumbs_up_both');s.parts=P.parts
        S=[(405,8),(330,2),(270,30),(235,72),(218,110),(206,165),(199,200),(172,240),(150,272),(146,300),(160,328),(169,350),(167,380),(158,402),(140,432),(118,475),(104,525),(101,565),(100,600),(108,622),(119,640),(118,612),(129,578),(133,618),(150,652),(178,676),(216,692),(262,738),(380,752),(500,738),(540,697),(585,672),(604,642),(607,622),(604,650),(586,683),(622,662),(645,625),(655,590),(656,545),(650,490),(634,440),(616,402),(604,380),(605,350),(618,322),(632,292),(630,262),(612,222),(594,196),(581,170),(577,130),(570,100),(545,70),(516,55),(495,25),(460,6),(430,4)]
        # hair behind: fill what the sleeves hid
        hsv=cv2.cvtColor((raw[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2HSV);hair=((hsv[...,0]>8)&(hsv[...,0]<36)&(hsv[...,1]>.62)&(hsv[...,2]>.55)&(raw[...,3]>200)).astype(np.uint8)*255
        hair[:,:142][:540]=0;yy,xx=np.mgrid[0:H,0:W];hair[(yy<560)&((xx<146)|(xx>632))]=0
        hair=cv2.erode(cv2.morphologyEx(hair,cv2.MORPH_OPEN,np.ones((3,3))),np.ones((9,9)))
        keep=hair.copy();keep[:395][(im[:395,:,3]>200)&(xx[:395]>146)&(xx[:395]<632)]=255
        u=np.clip((np.abs(xx-CX)-165)/115,0,1)[...,None];v=np.clip((yy-420)/280,0,1)[...,None]
        fill=(np.array([216,78,26])*(1-u)+np.array([240,130,60])*u)*(1-.05*v);fill=fill.astype(np.float32)
        ctr=np.zeros_like(keep);ctr[:385,215:560]=255;kk=np.maximum(cv2.GaussianBlur(keep,(0,0),5)*(keep>0),ctr*(keep>0));kk=cv2.GaussianBlur(kk,(0,0),1.5)[...,None]/255.;hb=np.zeros_like(im);hb[...,:3]=im[...,:3]*kk+fill*(1-kk);Sm=poly((H,W),S,.6);al=im[...,3]/255.;Sm[:350,140:640]=al[:350,140:640];hb[...,3]=Sm*255
        surf=skia.Surface(W,H);c=surf.getCanvas();c.drawImage(img(hb),0,0)
        br=(122,52,18)
        for q in [[(182,240),(172,290),(190,335),(186,390),(160,440),(142,500),(140,560),(150,620)],[(232,300),(236,360),(214,420),(188,480),(180,560),(196,640)],[(598,215),(615,280),(590,340),(600,390),(622,450),(628,520),(616,580)],[(560,320),(546,370),(566,430),(588,500),(584,580),(566,650)]]: c.drawPath(smooth(q),pt(br,2.4,a=150))
        i=S.index((172,240));j=S.index((612,222));c.drawPath(smooth(S[i-1:j+1]),pt(br,3.4));i=j-1;c.drawPath(smooth(S[i:j+2]),pt(br,3.4))
        s.hb=surf.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
        # head front: crown + face + ears (brows removed, drawn separately)
        s.brows=[]
        for x0,y0,x1,y1 in [(304,151,364,173),(448,160,502,187)]:
            r=im[y0:y1,x0:x1].copy();m=((r[...,2]<150)*255).astype(np.uint8);m=biggest(m);a=cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3))),(0,0),.7);b=r.copy();b[...,3]=a;s.brows.append((img(b),x0,y0,x1-x0,y1-y0))
            im[y0:y1,x0:x1,:3]=cv2.GaussianBlur(cv2.inpaint(np.ascontiguousarray(r[...,:3]).astype(np.uint8),cv2.dilate(m,np.ones((7,7))),5,cv2.INPAINT_TELEA),(0,0),1.2)
        F=[(405,-5),(120,-5),(120,212),(225,212),(218,240),(221,262),(238,283),(258,291),(272,290),(284,315),(300,340),(320,358),(345,372),(372,381),(400,384),(430,380),(460,370),(487,352),(503,332),(509,318),(530,314),(548,298),(557,275),(556,255),(545,242),(548,212),(680,212),(680,-5)]
        s.head=crop(im,poly((H,W),F,.8)*Sm)
        # torso, neck, hood
        T=[(351,374),(413,376),(414,386),(445,386),(476,394),(494,412),(502,436),(503,447),(512,480),(520,515),(527,543),(532,600),(536,640),(541,690),(545,722),(575,750),(575,866),(190,866),(190,750),(209,722),(214,690),(219,640),(223,600),(228,541),(238,515),(252,480),(264,446),(264,428),(273,405),(292,391),(320,384),(351,383)]
        t=im.copy();tm=poly((H,W),T,.7);low=(yy>835)&(t[...,:3].mean(2)<60);tm[low]=0;w=(yy>452)&(yy<536)&((xx<262)|(xx>506));t[w,:3]=np.where((t[w,:3].min(1,keepdims=True)<240),254,t[w,:3]);t[...,3]*=tm
        surf=skia.Surface(W,H);c=surf.getCanvas();c.drawImage(img(t),0,0);s.torso=(surf.makeImageSnapshot(),0,0)
        s.shorts=crop(im*np.where((yy>838)&(yy<1009)&(im[...,:3].mean(2)<95),1,0)[...,None])
        fl=[(212,1147),(208,1136),(216,1125),(232,1121),(248,1127),(254,1138),(303,1135),(306,1200),(200,1222),(158,1212),(158,1180)];s.shoe=(crop(im,poly((H,W),fl,.6)),(259,1140))
        def hand(n,ps,anc,d,sc,wh=False):
            a=load(n)
            if wh: 
                Y=np.mgrid[0:a.shape[0],0:a.shape[1]][0];k=np.clip((246-a[...,:3].min(2))/22,0,1);a[...,3]=np.where(Y<464,a[...,3]*k,a[...,3])
            if n=='thinking_question':
                Y=np.mgrid[0:a.shape[0],0:a.shape[1]][0];m=((a[...,:3].min(2)>224)&(Y<650)).astype(np.uint8);a[cv2.dilate(m,np.ones((3,3)))>0]=0
            i,x,y=crop(a,poly(a.shape[:2],ps,.6));return dict(i=i,x=x-anc[0],y=y-anc[1],ang=math.degrees(math.atan2(d[0],d[1])),s=sc)
        s.hands=dict(thumb=hand('thumbs_up_both',[(0,262),(96,262),(94,358),(106,372),(107,398),(92,425),(66,440),(40,442),(30,425),(-2,420)],(74,408),(-34,-44),1.05),
          open=hand('cheer_certificate',[(748,350),(870,350),(870,425),(809,484),(818,494),(808,524),(778,512),(744,490),(756,464)],(780,494),(30,-62),1.25,True),
          point=hand('point',[(8,355),(50,352),(112,424),(118,427),(131,440),(128,455),(106,478),(82,490),(76,470),(40,466),(15,440),(20,395)],(103,460),(-60,-40),1.15))
        h=dict(hand('thumbs_up_both',[(-2,335),(14,322),(40,321),(56,326),(74,340),(92,352),(106,372),(107,398),(92,425),(66,440),(40,442),(30,425),(-2,420)],(74,408),(-34,-44),1.05));i=h['i'];sf=skia.Surface(i.width()+8,i.height()+8);c=sf.getCanvas();c.drawImage(i,4,4);ox,oy=h['x']-4,h['y']-4;c.translate(-ox-74,-oy-408)
        c.drawPath(smooth([(46,324),(58,325),(70,336),(84,342),(93,356)]),pt(INK,3.4));h.update(i=sf.makeImageSnapshot(),x=ox,y=oy);s.hands['fist']=h
        s.arms={}
        def armart(key,n,ps,hood,to,sc,rot,S,E,W,hd,flip=False,front=False,whole=False):
            """cut a sleeve drawn by the artist and place it on the 'like' torso. hood: seam point in source, to: same point on the torso"""
            a=load(n);m=poly(a.shape[:2],ps,.6);w=a.shape[1]
            a[...,3]*=m
            if flip: a=a[:,::-1].copy();F=lambda q:(w-1-q[0],q[1])
            else: F=lambda q:q
            th=math.radians(rot);hx,hy=F(hood)
            T=lambda q:(to[0]+sc*((F(q)[0]-hx)*math.cos(th)-(F(q)[1]-hy)*math.sin(th)),to[1]+sc*((F(q)[0]-hx)*math.sin(th)+(F(q)[1]-hy)*math.cos(th)))
            ys,xs=np.where(a[...,3]>3);x0,y0,x1,y1=max(0,xs.min()-2),max(0,ys.min()-2),min(w,xs.max()+3),min(a.shape[0],ys.max()+3);tex=img(a[y0:y1,x0:x1]);g=9
            gx=np.arange(0,x1-x0+g,g).clip(0,x1-x0);gy=np.arange(0,y1-y0+g,g).clip(0,y1-y0);U,V=np.meshgrid(gx,gy);tcs=np.stack([U.ravel(),V.ravel()],1).astype(np.float32)
            X=(U.ravel()+x0-hx)*sc;Y=(V.ravel()+y0-hy)*sc;P=np.stack([to[0]+X*math.cos(th)-Y*math.sin(th),to[1]+X*math.sin(th)+Y*math.cos(th)],1)
            nx=len(gx);idx=[]
            for j in range(len(gy)-1):
                for i in range(nx-1): k=j*nx+i;idx+=[k,k+1,k+nx,k+1,k+nx+1,k+nx]
            hv=np.array(hd,float);hv[0]*=-1 if flip else 1;ha=math.degrees(math.atan2(hv[0],hv[1]))-rot
            S,E,W=[np.array(T(q)) for q in(S,E,W)];u=(W-E)/np.linalg.norm(W-E)-(S-E)/np.linalg.norm(S-E);u/=np.linalg.norm(u)
            ds=np.linalg.norm(P-S,axis=1);t=(P-E)@u;sm=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
            d2=(E-S)/np.linalg.norm(E-S);w1=sm(0,1,(246-P[:,0])/95)*(1 if not whole else sm(-35,75,(P-S)@d2));w2=sm(-60,60,t)
            s.arms[key]=dict(tex=tex,tcs=tcs,P=P,idx=idx,w1=w1,w2=w2,S=S,E=E,W=W,ha=ha,front=front,whole=whole,t=t)
        s.armart=armart
        HL=(266,438)
        armart('bent','point',[(131,437),(119,463),(101,479),(79,487),(72,510),(88,562),(138,622),(200,642),(240,634),(300,612),(330,520),(345,470),(321,417),(300,421),(262,452),(238,478),(214,500),(204,494),(166,450),(144,437)],(320,418),HL,1.12,-6,(285,480),(168,560),(106,466),(-60,-40))
        armart('raise','cheer_certificate',[(738,468),(752,486),(778,511),(810,521),(819,552),(803,612),(758,722),(703,812),(650,892),(600,880),(590,760),(594,697),(637,629),(697,533),(712,505)],(597,699),HL,1.06,-7,(622,770),(720,640),(782,508),(30,-62),flip=True)
        armart('like','thumbs_up_both',[(267,437),(200,410),(160,385),(122,362),(107,363),(107,385),(93,421),(60,440),(34,436),(30,460),(46,502),(98,558),(150,594),(200,622),(222,645),(262,640),(275,520)],(266,438),HL,1,0,(238,520),(110,480),(70,420),(-34,-44))
        armart('hip','point',[(552,428),(600,474),(662,556),(690,612),(696,650),(690,684),(644,732),(598,753),(560,756),(562,768),(551,775),(536,764),(508,700),(507,676),(521,676),(544,650),(566,630),(518,552),(516,545),(526,470)],(551,433),(258,438),1.08,0,(560,500),(660,650),(560,700),(-60,20),flip=True,whole=True)
        cap=add_cap(Pose('like')).cap;s.cap=(img(cap[0]),cap[1],cap[2])
        tq=load('thinking_question')[384:440,280:322];lum=tq[...,:3].mean(2);m=biggest(fill_holes(((tq[...,1]<165)*255).astype(np.uint8)));tq[...,3]=cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3))),(0,0),.7);s.omouth=crop(tq)
        s.eyes=[(img(p['img']),p['x'],p['y'],p['img'].shape[1],p['img'].shape[0]) for p in s.parts[:2]];q=s.parts[2];s.mouth=(img(q['img']),q['x'],q['y'],q['img'].shape[1],q['img'].shape[0])
    # ---- limbs
    def tube(s,c,ps,ws,fill,shade,side,start_line=True):
        P=[];n=26;(a,b,d)=ps
        for i in range(n+1):
            t=i/n
            if t<.5: u=t/.5;m=((a[0]+b[0])/2,(a[1]+b[1])/2)
            x=(1-t)**2*a[0]+2*t*(1-t)*(2*b[0]-(a[0]+d[0])/2)*1+t*t*d[0];y=(1-t)**2*a[1]+2*t*(1-t)*(2*b[1]-(a[1]+d[1])/2)+t*t*d[1]
            # blend a bezier (soft) with the straight bones (sharp elbow)
            q=(a[0]+(b[0]-a[0])*t*2,a[1]+(b[1]-a[1])*t*2) if t<.5 else (b[0]+(d[0]-b[0])*(t*2-1),b[1]+(d[1]-b[1])*(t*2-1));P.append((x*.55+q[0]*.45,y*.55+q[1]*.45))
        w=np.interp(np.linspace(0,1,n+1),np.linspace(0,1,len(ws)),ws)
        def lay(col,dw,k=1,oy=0,ox=0):
            for i in range(n):
                q=(w[i]*k+dw)*2;c.drawLine(P[i][0]+ox*w[i],P[i][1]+oy*w[i],P[i+1][0]+ox*w[i],P[i+1][1]+oy*w[i],pt(col,q))
        lay(INK,1.7);lay(shade,-1.7);lay(fill,-1.7,.84,-.12,-.08*side)
        return P,None

    def arm(s,c,sd,p,part='all'):
        """p: k=arm art, up=shoulder rotation, fo=forearm rotation (deg, + = towards the head), hand, rot, front."""
        A=s.arms[p['k']];up,fo=p.get('up',0),p.get('fo',0);P=A['P']
        def rot(Q,o,d): th=np.deg2rad(d);cs,sn=np.cos(th),np.sin(th);v=Q-o;return np.stack([v[...,0]*cs-v[...,1]*sn,v[...,0]*sn+v[...,1]*cs],-1)+o
        Q=rot(P,A['E'],fo*A['w2']);Q=rot(Q,A['S'],up*A['w1']);W=rot(rot(A['W'],A['E'],fo),A['S'],up)
        idx=A['idx']
        if part=='fore': k=np.array(idx).reshape(-1,3);idx=k[(A['w2'][k].min(1)>.02)].ravel().tolist()
        c.save()
        if sd>0: c.translate(760,0);c.scale(-1,1)
        vs=skia.Vertices(skia.Vertices.kTriangles_VertexMode,[skia.Point(float(x),float(y)) for x,y in Q],[skia.Point(float(x),float(y)) for x,y in A['tcs']],None,idx)
        c.drawVertices(vs,skia.Paint(AntiAlias=True,Shader=A['tex'].makeShader(skia.TileMode.kDecal,skia.TileMode.kDecal,skia.SamplingOptions(skia.FilterMode.kLinear))))
        if not A['whole']:
            h=s.hands[p['hand']];m=-1 if p['hand']=='open' else 1;m=-m if p.get('hf') else m
            c.save();c.translate(float(W[0]),float(W[1]));c.rotate(up+fo)
            if p.get('letter'):
                c.save();c.rotate(-(up+fo)+p.get('lr',-8));c.translate(-34,-104);R=skia.RRect.MakeRectXY(skia.Rect(-88,-60,88,60),12,12);c.drawRRect(R,pt((255,255,255)));c.drawRRect(R,pt((49,109,211),8));c.drawPath(path([(-84,-54),(0,10),(84,-54)]),pt((49,109,211),8));c.drawCircle(0,20,15,pt((246,3,84)));c.restore()
            c.rotate(-(A['ha']-h['ang']*m)+p.get('rot',0));c.scale(m*h['s'],h['s']);c.drawImage(h['i'],h['x'],h['y'],SM);c.restore()
        c.restore()
    def leg(s,c,sd,hip,knee):
        S=(CX+sd*122,975);a=math.radians(hip);K=(S[0]+sd*78*math.sin(a),S[1]+78*math.cos(a));b=math.radians(hip+knee);A=(K[0]+sd*86*math.sin(b),K[1]+86*math.cos(b))
        s.tube(c,(S,K,A),[46,45,42],(254,229,208),(247,208,184),-1);(i,x,y),(ax,ay)=s.shoe;c.save();c.translate(*A)
        c.rotate(-sd*(hip+knee)*(1 if abs(hip+knee)>14 else .3));c.scale(-sd,1);c.drawImage(i,x-ax,y-ay-2,SM);c.restore()
        return A
    # ---- face
    def face(s,c,e,vis,F):
        L=e.get('look',(0,0));ek=e.get('eyes','n');bl=e.get('blink',1)
        for k,(i,x,y,w,h) in enumerate(s.eyes):
            cx,cy=x+w/2+L[0],y+h/2+L[1];sd=-1 if k==0 else 1;ec=(cx+(6 if k==0 else -9),cy+8)
            c.save();c.translate(cx,cy)
            if ek=='n' and bl<.25 or ek=='closed' or (ek=='wink' and k==1): c.drawPath(smooth([(-29,-3),(0,17),(29,-3)]),pt((58,28,18),7))
            elif ek=='happy': c.drawPath(smooth([(-29,13),(0,-24),(29,13)]),pt((58,28,18),7.5))
            elif ek=='squeeze': c.drawPath(path([(-sd*24,-18),(sd*20,2),(-sd*24,20)]),pt((58,28,18),7.5))
            elif ek=='shock': c.drawCircle(0,2,33,pt((255,255,255)));c.drawCircle(0,2,33,pt((58,28,18),4.5));c.drawCircle(L[0]*.5,2,8,pt((58,28,18)))
            elif ek=='dizzy':
                q=[((3+t*.9)*math.cos(t*.55+F*.35*sd),(3+t*.9)*math.sin(t*.55+F*.35*sd)) for t in range(32)];c.drawPath(smooth(q),pt((58,28,18),5))
            elif ek=='star':
                r=36+3*math.sin(F/3);q=[(r*(1 if n%2==0 else .47)*math.sin(n*math.pi/5),-r*(1 if n%2==0 else .47)*math.cos(n*math.pi/5)) for n in range(10)];c.drawPath(path(q,True),pt((255,170,20)));c.drawPath(path(q,True),pt((58,28,18),4))
            elif ek=='heart':
                r=1.15+.1*math.sin(F/3);c.scale(r,r);q=skia.Path();q.moveTo(0,28);q.cubicTo(-44,0,-26,-34,0,-12);q.cubicTo(26,-34,44,0,0,28);c.drawPath(q,pt((246,3,84)))
            else:
                k2=1.2 if ek=='big' or ek=='teary' else 1;c.scale(k2,k2*max(.3,bl)*(.62 if ek=='half' else 1));c.translate(-w/2,-h/2);c.drawImage(i,0,0,SM);c.translate(w/2,h/2)
                gx,gy=(6 if k==0 else -7),2
                if ek in('big','teary','n'): c.drawCircle(gx+7,gy-9,6 if ek!='n' else 4.5,pt((255,255,255)))
                if ek=='teary': 
                    c.drawCircle(gx-6,gy+9+math.sin(F/2)*1.5,4,pt((255,255,255)));c.drawOval(skia.Rect(gx-20,gy+14,gx+18,gy+27),pt((179,207,255),a=230))
            c.restore()
        bi,br=e.get('brow',(0,0)) # raise px, tilt deg (+ = worried: inner ends up)
        for k,(i,x,y,w,h) in enumerate(s.brows):
            sd=-1 if k==0 else 1;c.save();c.translate(x+w/2+L[0]*.5,y+h/2-bi);c.rotate(sd*br);c.scale(1.12,1.12);c.drawImage(i,-w/2,-h/2,SM);c.restore()
        m=e.get('mouth','talk');i,x,y,w,h=s.mouth;mx,my=x+w/2+L[0]*.4,y+h/2;o,wd=vis
        ink=pt((58,28,18),5.5);talk=o>.24;c.save();c.translate(mx,my)
        def orig(sx,sy,flip=False): c.scale(sx,-sy if flip else sy);c.drawImage(i,-w/2,-h/2,SM)
        if m=='talk' and not talk and o<.24: c.drawPath(smooth([(-30,-8),(0,13),(30,-8)]),ink)
        elif m=='talk': c.translate(0,-h*.28*(1-min(1,o)));orig(wd,max(.17,o))
        elif m=='grin': orig(1.12,1.12+ .05*math.sin(F/2))
        elif m=='smile':
            if talk: orig(.8*wd,o*.85)
            else: c.drawPath(smooth([(-34,-10),(0,20),(34,-10)]),ink)
        elif m=='sad':
            if talk: orig(.62*wd,.25+o*.5,True)
            else: c.drawPath(smooth([(-26,14),(0,-10),(26,14)]),ink)
        elif m=='cry': c.translate(0,4);orig(.95,.8+.12*math.sin(F/1.6),True)
        elif m=='wobble':
            if talk: orig(.6*wd,.2+o*.5)
            else: c.drawPath(smooth([(-32+k*8,(6 if k%2 else -6)+math.sin(F/1.5+k)*2) for k in range(9)]),ink)
        elif m=='o': 
            g,gx,gy=s.omouth;r=1.25+(.55*o if talk else .1*math.sin(F/3));c.scale(r,r);c.drawImage(g,-g.width()/2,-g.height()/2,SM)
        elif m=='shout': orig(.95,1.45+.12*math.sin(F/1.4))
        elif m=='grit':
            R=skia.RRect.MakeRectXY(skia.Rect(-38,-17,38,17),14,14);c.drawRRect(R,pt((255,255,255)));c.drawRRect(R,pt((58,28,18),4.5));c.drawLine(-37,0,37,0,pt((58,28,18),2.5))
            for q in(-19,0,19): c.drawLine(q,-16,q,16,pt((58,28,18),2.5))
        c.restore()
        if e.get('blush'): 
            for q in(300,482): c.drawOval(skia.Rect(q-34,250,q+34,284),skia.Paint(AntiAlias=True,Color=C(246,60,84,int(105*e['blush'])),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,7)))
        if e.get('gloom'):
            c.save();c.drawRect(skia.Rect(290,176,508,275),skia.Paint(AntiAlias=True,MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,9),Shader=skia.GradientShader.MakeLinear([skia.Point(0,150),skia.Point(0,262)],[C(49,109,211,int(120*e['gloom'])),C(49,109,211,0)])));c.restore()
        if e.get('tears'):
            for k,q in enumerate((322,474)):
                for n in range(2):
                    u=((F*1.0+n*9+k*5)%18)/18;X=q+(-1 if k==0 else 1)*(10+34*u);Y=262+18*u+90*u*u;c.save();c.translate(X,Y);d=skia.Path();d.moveTo(0,-17);d.cubicTo(13,0,10,13,0,13);d.cubicTo(-10,13,-13,0,0,-17);c.drawPath(d,pt((179,207,255)));c.drawPath(d,pt((49,109,211),3));c.restore()
        if e.get('sweat'):
            for n,(X,Y,r) in enumerate([(604,60,1.7),(168,95,1.3)][:e['sweat']]):
                u=((F+n*11)%26)/26;c.save();c.translate(X,Y+46*u);c.scale(r,r);d=skia.Path();d.moveTo(0,-20);d.cubicTo(15,0,12,15,0,15);d.cubicTo(-12,15,-15,0,0,-20);A=int(255*(1-u**3));c.drawPath(d,pt((179,207,255),a=A));c.drawPath(d,pt((49,109,211),3,a=A));c.restore()
        if e.get('vein'):
            c.save();c.translate(512,72);r=1+.12*math.sin(F/2);c.scale(r,r)
            for q in range(4): c.save();c.rotate(q*90);c.drawPath(smooth([(7,24),(8,8),(24,7)]),pt((246,3,84),6.5));c.restore()
            c.restore()
    def draw(s,c,p,e,vis,F,hairlag=0.,flip=False,cap=False,prop=None):
        """p: pose numbers. Origin: source art coordinates (feet y=1212, x=382)."""
        i,x,y=s.shorts;c.save();hy=p.get('hip',0);c.translate(0,0)
        for sd,k in((-1,'L'),(1,'R')): s.leg(c,sd,p['h'+k],p['k'+k])
        c.save();c.translate(CX,960);c.rotate(p.get('lean',0)*.55);c.translate(-CX,-960);c.drawImage(i,x,y,SM);c.restore();c.drawPath(path([(222,836),(540,836),(545,880),(216,880)],True),pt((27,26,26)));c.save();c.translate(CX,850);c.rotate(p.get('lean',0));c.translate(-CX,-850);c.drawRect(skia.Rect(228,800,534,852),pt((27,26,26)))
        hr=p.get('head',0);HX,HY=CX,385;g=p.get('hd',(0,0))
        def ht(): c.save();c.translate(HX+g[0],HY+g[1]);c.rotate(hr);c.scale(p.get('hsx',1),p.get('hsy',1));c.translate(-HX,-HY)
        hb=s.hb;yy,xx=np.mgrid[0:hb.shape[0]+20,0:hb.shape[1]+240].astype(np.float32);u=np.clip((yy-215)/480,0,1);dx=hairlag*u**1.5+4*u*np.sin(F/6-yy/80);lift=p.get('lift',0)*u**1.3
        pre=hb.copy();pre[...,:3]*=pre[...,3:]/255;w=cv2.remap(pre,xx-120-dx-(xx-120-CX)*lift*.0016,yy+lift*np.abs(xx-120-CX)/260,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        im=img(np.concatenate([w[...,:3]/np.maximum(w[...,3:]/255,1e-3),w[...,3:]],2))
        ht();c.drawImage(im,-120,0,SM);c.restore()
        t,_,_=s.torso
        for sd,k in((-1,'L'),(1,'R')):
            if not s.arms[p['a'+k]['k']]['whole']: s.arm(c,sd,p['a'+k])
        c.drawImage(t,0,0,SM)
        for sd,k in((-1,'L'),(1,'R')):
            if s.arms[p['a'+k]['k']]['whole']: s.arm(c,sd,p['a'+k])
        if flip: c.save();c.clipRect(skia.Rect(280,530,490,730));c.translate(770,0);c.scale(-1,1);c.drawImage(t,0,0,SM);c.restore()
        ht();h,x,y=s.head;c.drawImage(h,x,y,SM);s.face(c,e,vis,F)
        if cap: c.drawImage(s.cap[0],s.cap[1],s.cap[2],SM)
        c.restore()
        if prop: prop(c)
        for sd,k in((-1,'L'),(1,'R')):
            if p['a'+k].get('front'): s.arm(c,sd,p['a'+k],'fore')
        c.restore();c.restore()
