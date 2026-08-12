#!/usr/bin/env python3
"""Mayuri'z — Independence Day Reel.  1080x1920 @30fps.
Usage:  python3 render.py            -> full MP4
        python3 render.py --preview  -> contact sheet of key frames
"""
import os, sys, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

# ─────────────────────────── EDIT ME ────────────────────────────
CONFIG = dict(
    tagline    = "Handmade with love",
    price_old  = "120",
    price_new  = "80",
    cta        = "DM TO ORDER",
    handle     = "",                      # e.g. "@mayuriz.crochet"
    sale_line  = "INDEPENDENCE DAY SALE",
    year_line  = "80th INDEPENDENCE DAY  ·  15 AUGUST 2026",
)
# ────────────────────────────────────────────────────────────────

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FD   = os.path.join(HERE, "fonts")
UP   = "/root/.claude/uploads/96ba1fcc-e4a7-5145-9f6a-d1f18f41a88e/"
IMG_HAND, IMG_FLAT, IMG_POSTER = (UP+"08b320b0-53b9de5d99814e2f9212fb299f684611.jpg",
                                  UP+"4afb43f7-ff6e2ce036da4b6aa485d8a75a4f846a.jpg",
                                  UP+"52b470b6-a5338771a0d84dbe8f5d8af192b8a44d.jpg")

SAFFRON=(255,103,31); GREEN=(19,136,8); WHITE=(255,255,255)
NAVY=(0,0,128); GOLD=(238,198,116); INK=(28,26,38); CREAM=(247,240,228)

F = lambda n,s: ImageFont.truetype(os.path.join(FD,n), s)

SC = [("kargil",4.8), ("chakra",3.6), ("punch",4.4), ("product",4.0), ("offer",4.4)]
T0={}; _a=0.0
for _n,_d in SC: T0[_n]=_a; _a+=_d
DUR=_a; NF=int(round(DUR*FPS)); TRD=0.44

cl  = lambda t: 0.0 if t<0 else (1.0 if t>1 else t)
seg = lambda t,a,b: cl((t-a)/(b-a)) if b>a else 0.0
eo  = lambda t: 1-(1-cl(t))**3
eio = lambda t: (4*t**3 if t<.5 else 1-(-2*t+2)**3/2) if 0<=t<=1 else cl(t)
def eob(t,s=1.9): t=cl(t); return 1+(s+1)*(t-1)**3+s*(t-1)**2
def eoe(t,p=3.0):
    t=cl(t); return 1-math.cos(t*math.pi*p)*math.exp(-3.2*t)*(1-t)

# ───────────────────────── helpers ─────────────────────────
def over(dst, src, a, x, y):
    h,w = a.shape
    x,y = int(round(x)), int(round(y))
    x0,y0 = max(0,x), max(0,y); x1,y1 = min(W,x+w), min(H,y+h)
    if x0>=x1 or y0>=y1: return
    sx0,sy0 = x0-x, y0-y; sx1,sy1 = sx0+(x1-x0), sy0+(y1-y0)
    al = a[sy0:sy1, sx0:sx1][...,None]
    d  = dst[y0:y1, x0:x1]
    s  = src[sy0:sy1, sx0:sx1] if src.ndim==3 else src
    d += (s-d)*al

def rgba_np(pil):
    arr = np.asarray(pil.convert("RGBA"), np.float32)
    return arr[...,:3], arr[...,3]/255.0

def text_img(txt, font, fill, stroke=0, sfill=(0,0,0), track=0):
    if track and len(txt)>1:
        adv=[font.getlength(c) for c in txt]
        tw=int(sum(adv)+track*(len(txt)-1))+2*stroke+10
        asc,desc=font.getmetrics(); th=asc+desc+2*stroke+10
        im=Image.new("RGBA",(tw,th),(0,0,0,0)); d=ImageDraw.Draw(im)
        x=float(stroke+5)
        for c in txt:
            d.text((x,stroke+5),c,font=font,fill=fill+(255,),
                   stroke_width=stroke,stroke_fill=sfill+(255,))
            x+=font.getlength(c)+track
        return rgba_np(im)
    d0=ImageDraw.Draw(Image.new("RGBA",(8,8)))
    b=d0.textbbox((0,0),txt,font=font,stroke_width=stroke)
    im=Image.new("RGBA",(b[2]-b[0]+10, b[3]-b[1]+10),(0,0,0,0))
    ImageDraw.Draw(im).text((-b[0]+5,-b[1]+5),txt,font=font,fill=fill+(255,),
                            stroke_width=stroke,stroke_fill=sfill+(255,))
    return rgba_np(im)

def fit(t, maxw=W*0.90):
    """scale factor so a text asset never exceeds maxw"""
    return min(1.0, maxw/max(1,t[1].shape[1]))

def shadow_of(alpha, blur=25, spread=1.0):
    return np.clip(cv2.GaussianBlur(alpha,(0,0),blur)*spread,0,1)

def put_text(dst,t,cx=None,cy=None,x=None,y=None,op=1.0,scale=1.0,shadow=0.0):
    rgb,a=t
    if abs(scale-1.0)>1e-3:
        h,w=a.shape; nw,nh=max(1,int(w*scale)),max(1,int(h*scale))
        ip=cv2.INTER_AREA if scale<1 else cv2.INTER_CUBIC
        rgb=cv2.resize(rgb,(nw,nh),interpolation=ip); a=cv2.resize(a,(nw,nh),interpolation=ip)
    h,w=a.shape
    px = (cx-w/2) if cx is not None else x
    py = (cy-h/2) if cy is not None else y
    if shadow>0:
        over(dst,np.zeros((h,w,3),np.float32),shadow_of(a,9)*op*shadow,px,py+5)
    over(dst,rgb,a*op,px,py)

def rounded_mask(w,h,r):
    m=Image.new("L",(w,h),0); ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],r,fill=255)
    return np.asarray(m,np.float32)/255.0

def cover_resize(img,w,h):
    ih,iw=img.shape[:2]; s=max(w/iw,h/ih)
    r=cv2.resize(img,(int(math.ceil(iw*s)),int(math.ceil(ih*s))),interpolation=cv2.INTER_AREA)
    y=(r.shape[0]-h)//2; x=(r.shape[1]-w)//2
    return r[y:y+h, x:x+w]

def vgrad(top,bot,h=H,w=W):
    t=np.linspace(0,1,h,dtype=np.float32)[:,None,None]
    c=np.array(top,np.float32)[None,None]*(1-t)+np.array(bot,np.float32)[None,None]*t
    return np.repeat(c,w,axis=1)

def radial(cx,cy,sig,step=4):
    yy,xx=np.mgrid[0:H:step,0:W:step].astype(np.float32)
    g=np.exp(-(((xx-cx)**2+(yy-cy)**2)/(2*sig**2)))
    return cv2.resize(g,(W,H))

# ───────────────────── assets ─────────────────────
A={}
def build_assets():
    print("building assets…", flush=True)
    sc=cv2.imread(os.path.join(HERE,"scrunchie.png"),cv2.IMREAD_UNCHANGED)
    A["scr_rgb"]=cv2.cvtColor(sc[:,:,:3],cv2.COLOR_BGR2RGB).astype(np.float32)
    A["scr_a"]=sc[:,:,3].astype(np.float32)/255.0
    A["poster"]=cv2.cvtColor(cv2.imread(IMG_POSTER),cv2.COLOR_BGR2RGB).astype(np.float32)
    A["hand"]  =cv2.cvtColor(cv2.imread(IMG_HAND),  cv2.COLOR_BGR2RGB).astype(np.float32)

    # brand logo lifted off the poster
    p=A["poster"]; ph,pw=p.shape[:2]
    crop=p[int(.145*ph):int(.295*ph), int(.21*pw):int(.81*pw)]
    lum=crop.mean(axis=2)
    # ink extraction: gold script is darker than its LOCAL background, which is
    # unevenly lit across the poster — a global threshold inverts on the shaded side.
    bgl=cv2.GaussianBlur(lum,(0,0),40)
    al=np.clip((bgl-lum-10.0)/30.0,0,1)
    al=cv2.GaussianBlur(al,(0,0),.6)**0.85
    s=780/crop.shape[1]; nh=int(crop.shape[0]*s)
    A["logo_a"]=cv2.resize(al,(780,nh))
    A["logo_gold"]=np.full((nh,780,3),GOLD,np.float32)

    # chakra 0..24 spokes
    def chakra(n_spokes, size=560, col=NAVY, ss=3):
        S=size*ss; im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
        c=S/2; R=S*0.47; rim=S*0.030; hub=S*0.062; C=col+(255,)
        d.ellipse([c-R,c-R,c+R,c+R],outline=C,width=int(rim))
        Ri=R-rim*1.6
        for i in range(min(n_spokes,24)):
            a=math.radians(i*15-90)
            d.line([c+math.cos(a)*hub*0.9, c+math.sin(a)*hub*0.9,
                    c+math.cos(a)*Ri,      c+math.sin(a)*Ri], fill=C, width=int(S*0.0115))
            d.ellipse([c+math.cos(a)*Ri-S*.012, c+math.sin(a)*Ri-S*.012,
                       c+math.cos(a)*Ri+S*.012, c+math.sin(a)*Ri+S*.012], fill=C)
        d.ellipse([c-hub,c-hub,c+hub,c+hub],fill=C)
        return rgba_np(im.resize((size,size),Image.LANCZOS))
    A["chakra"]=[chakra(i) for i in range(25)]

    # ── mountains: dark rock, snow only on the crests ──
    def ridge(n, seed, amp, base, oct_=5):
        """cosine-interpolated fBm -> rounded, majestic peaks (not a sawtooth)"""
        rng=np.random.default_rng(seed); y=np.zeros(n)
        for o in range(oct_):
            pts=3*(2**o); v=rng.random(pts+1)
            xi=np.linspace(0,pts,n); i0=np.clip(np.floor(xi).astype(int),0,pts-1)
            w=(1-np.cos((xi-i0)*np.pi))/2
            y+=(v[i0]*(1-w)+v[i0+1]*w)*(amp/(1.88**o))
        return base-y

    def mtn_layer(wp, seed, amp, base, rock, snow_h, lit):
        r=ridge(wp,seed,amp,base)
        y0=int(max(0,r.min()-6)); h=H-y0
        yy=np.arange(y0,H,dtype=np.float32)[:,None]
        m=(yy>=r[None,:]).astype(np.float32)
        depth=yy-r[None,:]
        rng=np.random.default_rng(seed+9)
        jit=np.interp(np.linspace(0,90,wp),np.arange(91),rng.random(91))*0.45+0.70
        sn=np.clip(1-depth/(snow_h*jit[None,:]),0,1)**1.25
        # snow gathers on the high peaks, bare rock down in the valleys
        elev=np.clip((r.max()-r)/(r.max()-r.min()+1e-6),0,1)
        sn*=(0.42+0.58*elev**0.85)[None,:]
        slope=np.gradient(r); sn*=np.clip(1-np.abs(slope)[None,:]*0.030,0.30,1)
        rgb=np.full((h,wp,3),rock,np.float32)
        rgb=rgb*(1-sn[...,None])+np.array((246,250,255),np.float32)[None,None]*sn[...,None]
        sh=np.clip(slope[None,:]*0.10,-.34,.30)
        rgb=np.clip(rgb*(1+sh)[...,None]*lit,0,255)
        return rgb, cv2.GaussianBlur(m,(0,0),0.7), y0

    A["mtn"]=[mtn_layer(wp,sd,amp,base,rock,sh,lit) for sd,amp,base,rock,sh,lit,wp in [
        (7 ,300, H*0.615,( 96,110,142),250,1.00,1500),
        (23,370, H*0.700,( 68, 80,110),225,0.94,1420),
        (41,430, H*0.800,( 44, 52, 78),200,0.88,1330),
        (58,330, H*0.930,( 26, 31, 50),165,0.82,1240)]]

    A["sky_cold"]=vgrad((14,26,62),(108,96,120))
    A["sky_warm"]=vgrad((54,78,102),(228,188,160))
    A["grad_punch"]=vgrad((255,252,246),(246,240,232))
    A["grad_offer"]=vgrad((22,26,58),(9,11,28))
    A["glow_offer"]=radial(W/2,H*0.34,430)[...,None]
    A["grad_prod"]=vgrad((252,246,237),(233,222,206))
    A["vig_prod"]=(1-radial(W/2,H*0.42,700))[...,None]
    A["rad_c"]=radial(W/2,H/2,520)
    yy,xx=np.mgrid[0:H:4,0:W:4].astype(np.float32)
    A["ang"]=np.arctan2(yy-H/2,xx-W/2)

    # flag
    fw,fh=430,286
    fl=np.zeros((fh,fw,3),np.float32)
    fl[:fh//3]=SAFFRON; fl[fh//3:2*fh//3]=WHITE; fl[2*fh//3:]=GREEN
    cr,ca=A["chakra"][24]; cs=int(fh*0.30)
    cr=cv2.resize(cr,(cs,cs)); ca=cv2.resize(ca,(cs,cs))
    yo=fh//2-cs//2; xo=fw//2-cs//2
    fl[yo:yo+cs,xo:xo+cs]=fl[yo:yo+cs,xo:xo+cs]*(1-ca[...,None])+cr*ca[...,None]
    A["flag"]=fl

    an=lambda s:F("Anton.ttf",s); pb=lambda s:F("PoppinsBold.ttf",s)
    ps=lambda s:F("PoppinsSemi.ttf",s); db=lambda s:F("DevaBold.ttf",s)
    mb=lambda s:F("MontserratXBold.ttf",s)
    T={}
    T["from"]   = text_img("FROM THE PEAKS OF", ps(48), (255,238,214), 3, (12,18,34), track=9)
    T["kargil"] = text_img("KARGIL", an(200), WHITE, 5, (14,24,44), track=14)
    T["toevery"]= text_img("TO EVERY HOME IN INDIA", pb(58), WHITE, 4, (8,42,8), track=3)
    T["year"]   = text_img(CONFIG["year_line"], ps(34), WHITE, 3, (8,42,8), track=2)
    T["hgt_hi"] = text_img("हर घर तिरंगा", db(150), SAFFRON, 5, (255,255,255))
    T["hgt_en"] = text_img("HAR GHAR TIRANGA", pb(50), INK, 0, INK, track=9)
    T["why_hi"] = text_img("तो बालों में क्यों नहीं?", db(100), GREEN, 5, (255,255,255))
    T["why_en"] = text_img("WHY NOT IN YOUR HAIR TOO?", pb(42), INK, 0, INK, track=5)
    T["chips"]  = [text_img(s, pb(34), WHITE, 0, WHITE, track=2)
                   for s in ("100% HANDMADE","SOFT ON HAIR","TIRANGA PRIDE")]
    T["sale"]   = text_img(CONFIG["sale_line"], mb(58), WHITE, 0, WHITE, track=2)
    T["cel"]    = text_img("CELEBRATING OUR 80th INDEPENDENCE DAY", ps(31), GOLD, 0, GOLD, track=3)
    T["cta"]    = text_img(CONFIG["cta"], pb(58), (20,22,44), 0, INK, track=7)
    T["hand_l"] = text_img("REAL SIZE", pb(28), (245,240,232), 0, INK, track=5)
    rupee="₹" if F("PoppinsBold.ttf",40).getlength("₹")>5 else "Rs."
    T["old"]    = text_img(rupee+CONFIG["price_old"], pb(76), (216,210,228), 0, INK)
    T["new"]    = text_img(rupee+CONFIG["price_new"], an(210), (255,226,132), 0, INK)
    if CONFIG["handle"]:
        T["handle"]=text_img(CONFIG["handle"], ps(36), CREAM, 0, CREAM, track=4)
    A["T"]=T
    print("assets ready", flush=True)

# ───────────────────────── scenes ─────────────────────────
def sc_kargil(t,d):
    T=A["T"]; p=t/d
    warm=eio(seg(p,0.05,0.95))
    f=A["sky_cold"]*(1-warm)+A["sky_warm"]*warm
    sg=radial(W*0.70, H*0.36-60*warm, 300+150*warm, 8)[...,None]
    f=np.clip(f+sg*np.array([255,196,120],np.float32)*(0.42+0.38*warm),0,255)

    for i,(rgb,m,y0) in enumerate(A["mtn"]):
        par=(i+1)/4.0; wp=rgb.shape[1]
        off=int((wp-W)*(0.5+0.30*math.sin(p*0.85+i*1.3)*par))
        off=max(0,min(wp-W,off))
        sub=rgb[:,off:off+W]; sm=m[:,off:off+W]
        haze=0.34*(1-par)
        sub=sub*(1-haze)+np.array([158+70*warm,172+52*warm,206],np.float32)*haze
        over(f,sub,sm,0,y0)

    # snow (half-res)
    rng=np.random.default_rng(4); n=150
    sxs=rng.random(n)*W; sys_=rng.random(n)*H; spd=0.35+rng.random(n)*1.5
    yy=(sys_+t*spd*150)%H; xx=(sxs+np.sin(t*0.8+sys_*0.02)*26)%W
    ov=np.zeros((H//2,W//2),np.float32)
    for x,y,r in zip(xx,yy,(0.7+rng.random(n)*1.5)):
        cv2.circle(ov,(int(x/2),int(y/2)),max(1,int(r)),1.0,-1)
    ov=cv2.resize(cv2.GaussianBlur(ov,(0,0),0.9),(W,H))*0.5
    over(f,np.full((H,W,3),245,np.float32),ov,0,0)

    z=1.0+0.075*eio(p)
    if z>1.001:
        nw,nh=int(W*z),int(H*z)
        f=cv2.resize(f,(nw,nh))[(nh-H)//2:(nh-H)//2+H,(nw-W)//2:(nw-W)//2+W]
    f=np.ascontiguousarray(f)

    fp=seg(p,0.16,0.52)
    if fp>0:
        fl=A["flag"]; fh,fw=fl.shape[:2]
        vis=max(2,int(fw*eo(fp))); cut=fl[:,:vis]
        yy2=np.arange(fh,np.float32)[:,None] if False else np.arange(fh,dtype=np.float32)[:,None]
        xx2=np.arange(vis,dtype=np.float32)[None,:]; ph=t*5.2
        dy=np.sin(xx2/38.0-ph)*(5.5+xx2/vis*13)+np.sin(xx2/17.0-ph*1.7)*2.2
        mapx=np.repeat(xx2,fh,axis=0).astype(np.float32); mapy=(yy2+dy).astype(np.float32)
        cutw=cv2.remap(cut,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        cutw=np.clip(cutw*(1.0+0.16*np.sin(xx2/38.0-ph+1.2))[...,None],0,255)
        al=cv2.remap(np.ones((fh,vis),np.float32),mapx,mapy,cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT,borderValue=0)
        px,py=W*0.28, H*0.30
        cv2.line(f,(int(px)-7,int(py)-28),(int(px)-7,int(H*0.60)),(228,230,238),8)
        over(f,cutw,al*min(1,fp*3),px,py)

    o1=seg(p,0.30,0.52); o2=seg(p,0.42,0.66)
    if o1>0: put_text(f,T["from"],cx=W/2,cy=H*0.735-18*(1-eo(o1)),op=o1,
                      scale=fit(T["from"]),shadow=.7)
    if o2>0: put_text(f,T["kargil"],cx=W/2,cy=H*0.818,op=o2,
                      scale=fit(T["kargil"],W*0.86)*(0.90+0.10*eob(o2)),shadow=.85)
    return f

def sc_chakra(t,d):
    T=A["T"]; p=t/d
    f=np.full((H,W,3),(250,250,252),np.float32)
    bh=int(H*0.34)
    s1=eo(seg(p,0.0,0.34)); s2=eo(seg(p,0.06,0.42))
    if s1>0: f[:int(bh*s1)]=SAFFRON
    if s2>0: f[H-int(bh*s2):]=GREEN
    br=seg(p,0.30,1.0)
    if br>0:
        ray=(np.sin(A["ang"]*14+t*1.1)*0.5+0.5)**3
        g=cv2.resize(ray,(W,H))*A["rad_c"]*0.30*br
        f=np.clip(f+g[...,None]*np.array(GOLD,np.float32),0,255)
    ns=int(cl(seg(p,0.16,0.72))*24)
    rgb,al=A["chakra"][ns]
    grow=0.62+0.38*eob(seg(p,0.10,0.60))
    rot=(1-eo(seg(p,0.10,0.92)))*120+p*22
    S=max(8,int(560*grow))
    r2=cv2.resize(rgb,(S,S)); a2=cv2.resize(al,(S,S))
    M=cv2.getRotationMatrix2D((S/2,S/2),-rot,1.0)
    r2=cv2.warpAffine(r2,M,(S,S)); a2=cv2.warpAffine(a2,M,(S,S))
    cy=H*0.455
    over(f,np.zeros((S,S,3),np.float32),shadow_of(a2,14)*0.22,W/2-S/2,cy-S/2+10)
    over(f,r2,a2,W/2-S/2,cy-S/2)
    o1=seg(p,0.44,0.66); o2=seg(p,0.66,0.86)
    if o1>0: put_text(f,T["toevery"],cx=W/2,cy=H*0.795+16*(1-eo(o1)),op=o1,
                      scale=fit(T["toevery"]),shadow=.5)
    if o2>0: put_text(f,T["year"],cx=W/2,cy=H*0.862,op=o2,scale=fit(T["year"]))
    return f

def sc_punch(t,d):
    T=A["T"]; p=t/d
    f=A["grad_punch"].copy()
    a1=seg(p,0.03,0.24)
    if a1>0:
        put_text(f,T["hgt_hi"],cx=W/2,cy=H*0.185-26*(1-eo(a1)),op=a1,
                 scale=fit(T["hgt_hi"]),shadow=.30)
        put_text(f,T["hgt_en"],cx=W/2,cy=H*0.262,op=seg(p,0.12,0.32),scale=fit(T["hgt_en"]))
    sp=seg(p,0.20,0.56)
    if sp>0:
        e=eoe(sp); S=max(24,int(650*(0.30+0.70*e)))
        r2=cv2.resize(A["scr_rgb"],(S,S)); a2=cv2.resize(A["scr_a"],(S,S))
        M=cv2.getRotationMatrix2D((S/2,S/2),(1-e)*300,1.0)
        r2=cv2.warpAffine(r2,M,(S,S)); a2=cv2.warpAffine(a2,M,(S,S))
        cy=H*0.505
        cf=seg(p,0.46,0.72)
        if cf>0:
            cr,ca=A["chakra"][24]; cs=max(8,int(S*0.29))
            cr=cv2.resize(cr,(cs,cs)); ca=cv2.resize(ca,(cs,cs))
            Mc=cv2.getRotationMatrix2D((cs/2,cs/2),-t*46,1.0)
            cr=cv2.warpAffine(cr,Mc,(cs,cs)); ca=cv2.warpAffine(ca,Mc,(cs,cs))
            over(f,cr,ca*cf,W/2-cs/2,cy-cs/2)
        over(f,np.zeros((S,S,3),np.float32),shadow_of(a2,14)*0.22*sp,W/2-S/2+5,cy-S/2+14)
        over(f,r2,a2,W/2-S/2,cy-S/2)
    a2_=seg(p,0.62,0.82)
    if a2_>0:
        put_text(f,T["why_hi"],cx=W/2,cy=H*0.800+22*(1-eo(a2_)),op=a2_,
                 scale=fit(T["why_hi"]),shadow=.25)
        put_text(f,T["why_en"],cx=W/2,cy=H*0.868,op=seg(p,0.70,0.90),scale=fit(T["why_en"]))
    return f

def card(dst,img,cx,cy,w,h,r=34,op=1.0):
    c=cover_resize(img,w,h); m=rounded_mask(w,h,r)
    over(dst,np.zeros((h,w,3),np.float32),shadow_of(m,20)*0.38*op,cx-w/2+4,cy-h/2+14)
    over(dst,c,m*op,cx-w/2,cy-h/2)

def sc_product(t,d):
    T=A["T"]; p=t/d
    f=A["grad_prod"].copy()
    f=np.clip(f-A["vig_prod"]*26,0,255)

    z=1.0+0.045*eio(p)
    cw=int(W*0.70*z); ch=int(cw*1445/1088)
    ap=eo(seg(p,0.0,0.30))
    card(f,A["poster"],W/2,H*0.300-30*(1-ap),cw,ch,34,op=ap)

    hp=eo(seg(p,0.32,0.62))
    if hp>0:
        hw=int(W*0.40); hh=int(hw*1.32)
        cx=W*0.715+(W*0.55)*(1-hp)
        card(f,A["hand"],cx,H*0.700,hw,hh,26,op=hp)
        put_text(f,T["hand_l"],cx=cx,cy=H*0.700+hh/2+28,op=hp)

    for i,ct in enumerate(T["chips"]):
        cp=seg(p,0.46+i*0.09,0.64+i*0.09)
        if cp<=0: continue
        tw,th=ct[1].shape[1],ct[1].shape[0]
        pw,phh=tw+52,th+26
        cxp=W*0.285; cyp=H*0.615+i*92
        m=rounded_mask(pw,phh,phh//2)
        col=[SAFFRON,GREEN,(198,44,32)][i]
        over(f,np.zeros((phh,pw,3),np.float32),shadow_of(m,9)*0.34*cp,cxp-pw/2+3,cyp-phh/2+7)
        over(f,np.full((phh,pw,3),col,np.float32),m*cp,cxp-pw/2,cyp-phh/2)
        put_text(f,ct,cx=cxp,cy=cyp,op=cp)
    return f

def sc_offer(t,d):
    T=A["T"]; p=t/d
    f=A["grad_offer"].copy()
    f=np.clip(f+A["glow_offer"]*np.array([46,40,74],np.float32),0,255)
    rng=np.random.default_rng(11); n=110
    cx0=rng.random(n)*W; cy0=rng.random(n)*H; sp=0.4+rng.random(n)*1.3
    cols=np.array([SAFFRON,WHITE,GREEN,GOLD],np.float32)[rng.integers(0,4,n)]
    for i in range(n):
        yv=(cy0[i]+t*sp[i]*120)%(H+60)-30
        xv=cx0[i]+math.sin(t*1.3+i)*20
        box=cv2.boxPoints(((xv,yv),(7+(i%4)*3,(7+(i%4)*3)*0.55),(t*160+i*37)%360)).astype(np.int32)
        cv2.fillConvexPoly(f,box,tuple(float(c) for c in cols[i]))

    dp=eo(seg(p,0.0,0.26))
    if dp>0:
        S=max(8,int(620*(0.85+0.15*dp)))
        r2=cv2.resize(A["scr_rgb"],(S,S)); a2=cv2.resize(A["scr_a"],(S,S))
        M=cv2.getRotationMatrix2D((S/2,S/2),math.sin(t*1.4)*4,1.0)
        r2=cv2.warpAffine(r2,M,(S,S)); a2=cv2.warpAffine(a2,M,(S,S))
        over(f,r2,a2*dp,W/2-S/2,H*0.325-S/2)

    sp2=seg(p,0.20,0.40)
    if sp2>0: put_text(f,T["sale"],cx=W/2,cy=H*0.575,op=sp2,
                       scale=fit(T["sale"],W*0.88)*(0.92+0.08*eob(sp2)))
    op_=seg(p,0.32,0.48)
    if op_>0:
        tw=T["old"][1].shape[1]; x=W*0.30-tw/2
        put_text(f,T["old"],cx=W*0.30,cy=H*0.663,op=op_*0.85)
        sl=seg(p,0.40,0.52)
        if sl>0:
            cv2.line(f,(int(x-8),int(H*0.663)),(int(x-8+(tw+16)*eo(sl)),int(H*0.663)),
                     (236,76,64),7)
    np_=seg(p,0.44,0.60)
    if np_>0:
        bl=seg(p,0.44,0.62)
        if bl<1:
            ov=np.zeros((H,W),np.float32)
            cv2.circle(ov,(int(W*0.635),int(H*0.660)),int(120+520*bl),1.0,14)
            over(f,np.full((H,W,3),GOLD,np.float32),
                 cv2.GaussianBlur(ov,(0,0),22)*(1-bl)*0.85,0,0)
        put_text(f,T["new"],cx=W*0.635,cy=H*0.660,op=1.0,
                 scale=0.55+0.45*eob(np_,2.4),shadow=.5)
    cp=seg(p,0.58,0.74)
    if cp>0: put_text(f,T["cel"],cx=W/2,cy=H*0.752,op=cp,scale=fit(T["cel"]))
    tp=seg(p,0.64,0.80)
    if tp>0:
        tw,th=T["cta"][1].shape[1],T["cta"][1].shape[0]
        pw,phh=tw+84,th+44
        m=rounded_mask(pw,phh,phh//2)
        pulse=1+0.025*math.sin(t*7)
        pw2,ph2=int(pw*pulse),int(phh*pulse); m2=cv2.resize(m,(pw2,ph2))
        over(f,np.zeros((ph2,pw2,3),np.float32),shadow_of(m2,14)*0.5*tp,W/2-pw2/2,H*0.842-ph2/2+9)
        over(f,np.full((ph2,pw2,3),(255,214,92),np.float32),m2*tp,W/2-pw2/2,H*0.842-ph2/2)
        put_text(f,T["cta"],cx=W/2,cy=H*0.842,op=tp)
    lp=seg(p,0.72,0.90)
    if lp>0:
        la=A["logo_a"]; lh,lw=la.shape; s=0.58
        nw,nh=int(lw*s),int(lh*s)
        lr2=cv2.resize(A["logo_gold"],(nw,nh)); la2=cv2.resize(la,(nw,nh))
        over(f,lr2,la2*lp,W/2-nw/2,H*0.900)
        if CONFIG["handle"]:
            put_text(f,T["handle"],cx=W/2,cy=H*0.965,op=lp)
    return f

SCENES=dict(kargil=sc_kargil,chakra=sc_chakra,punch=sc_punch,
            product=sc_product,offer=sc_offer)
ORDER=[n for n,_ in SC]; DURS=dict(SC)

def scene_at(t):
    for n in ORDER:
        if t < T0[n]+DURS[n]-1e-6: return n, t-T0[n]
    return ORDER[-1], DURS[ORDER[-1]]-1e-4

def band_wipe(f,prog):
    bh=H//3
    if prog<0.5: x0,x1=0,int(W*eio(prog*2))
    else:        x0,x1=int(W*eio((prog-0.5)*2)),W
    if x1<=x0: return f
    f[0:bh,     x0:x1]=SAFFRON
    f[bh:2*bh,  x0:x1]=WHITE
    f[2*bh:H,   x0:x1]=GREEN
    ex=x1 if prog<0.5 else x0
    if 0<ex<W: cv2.line(f,(int(ex),0),(int(ex),H),GOLD,6)
    return f

def frame_at(i):
    t=i/FPS
    for k in range(len(ORDER)-1):
        B=T0[ORDER[k+1]]
        if abs(t-B)<TRD/2:
            pr=(t-(B-TRD/2))/TRD
            n=ORDER[k] if pr<0.5 else ORDER[k+1]
            lt=min(max(t-T0[n],0.0),DURS[n]-1e-4)
            return np.clip(band_wipe(SCENES[n](lt,DURS[n]),pr),0,255).astype(np.uint8)
    n,lt=scene_at(t)
    return np.clip(SCENES[n](lt,DURS[n]),0,255).astype(np.uint8)

if __name__=="__main__":
    build_assets()
    if "--preview" in sys.argv:
        keys=[0.9,2.6,4.3,4.8,5.6,6.9,8.2,9.6,11.2,12.6,13.6,15.4,17.2,18.6,19.8,20.9]
        tiles=[]
        for k in keys:
            fr=cv2.resize(frame_at(int(k*FPS)),(230,409))
            cv2.putText(fr,f"{k:.1f}s",(6,24),cv2.FONT_HERSHEY_SIMPLEX,.6,(0,0,0),4)
            cv2.putText(fr,f"{k:.1f}s",(6,24),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1)
            tiles.append(fr)
        rows=[np.hstack(tiles[i:i+8]) for i in range(0,16,8)]
        cv2.imwrite("preview.png",cv2.cvtColor(np.vstack(rows),cv2.COLOR_RGB2BGR))
        print("wrote preview.png"); sys.exit()

    import imageio_ffmpeg, time
    FF=imageio_ffmpeg.get_ffmpeg_exe()
    out=os.path.join(HERE,"mayuriz_independence_day.mp4")
    cmd=[FF,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
         "-f","lavfi","-i","anullsrc=r=44100:cl=stereo",
         "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
         "-profile:v","high","-level","4.1","-c:a","aac","-b:a","128k","-shortest",
         "-movflags","+faststart",out]
    pr=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    st=time.time()
    for i in range(NF):
        pr.stdin.write(frame_at(i).tobytes())
        if i%90==0: print(f"  {i}/{NF}  {time.time()-st:.0f}s",flush=True)
    pr.stdin.close(); rc=pr.wait()
    if rc!=0: print(pr.stderr.read().decode()[-2500:])
    print(f"done rc={rc} {time.time()-st:.0f}s -> {out}")
