# рисованные бесшовные текстуры земли, 9 слоёв 512x512, цвет относительно среднего
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, sys
N=1024; rng=np.random.default_rng(11); y,x=np.mgrid[0:N,0:N].astype('f4')
def noise(f,o=4,ax=1,ay=1):
    r=np.zeros((N,N),'f4');a=1
    for k in range(o):
        fx,fy=max(1,int(f*ax*2**k)),max(1,int(f*ay*2**k)); p=rng.random((fy,fx)).astype('f4'); u,v=x/N*fx,y/N*fy; i,j=u.astype(int),v.astype(int); s=u-i;t=v-j; s=s*s*(3-2*s);t=t*t*(3-2*t)
        q=lambda j,i:p[j%fy,i%fx]; r+=a*((q(j,i)*(1-s)+q(j,i+1)*s)*(1-t)+(q(j+1,i)*(1-s)+q(j+1,i+1)*s)*t);a*=.5
    r-=r.min();return r/r.max()
def warp(a,d,f=3):
    dx=(noise(f,3)-.5)*d; dy=(noise(f,3)-.5)*d; return a[((y+dy).astype(int))%N,((x+dx).astype(int))%N]
def vor(p,wd=0,wf=4):
    X=x+(noise(wf,4)-.5)*wd; Y=y+(noise(wf,4)-.5)*wd
    d1=np.full((N,N),1e9,'f4'); d2=d1.copy(); ix=np.zeros((N,N),int)
    for k,(a,b) in enumerate(p):
        dx=np.abs(X-a)%N;dx=np.minimum(dx,N-dx);dy=np.abs(Y-b)%N;dy=np.minimum(dy,N-dy);d=np.hypot(dx,dy); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); ix[m]=k; d1=np.where(m,d,d1)
    return d1,d2-d1,ix
def shade(h,s=6.):  # свет сверху слева по высоте
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; return np.clip(1+(-gx-gy)*.6,.45,1.7)
def rgb(*c): return np.array(c,'f4')
def lerp(a,b,t): return a+(b-a)*np.asarray(t)[...,None]
def blades(base,n,cols,L,W,layers=5,dr=None):
    im=Image.fromarray((np.clip(base,0,1)*255).astype('uint8')); dw=ImageDraw.Draw(im)
    for q in range(layers):
        t=q/(layers-1)
        for k in range(n):
            a,b=rng.random(2)*N; an=(-np.pi/2+rng.normal()*.75) if rng.random()<.75 else rng.random()*6.283; l=L*(.6+rng.random()*.8); c0=np.array(cols[rng.integers(len(cols))]); c=c0*(.50+.62*t+rng.random()*.18); bend=rng.normal()*.5; p=[(a,b)]
            for s in range(1,5): an2=an+bend*s/4; p.append((p[-1][0]+np.cos(an2)*l/4,p[-1][1]+np.sin(an2)*l/4))
            col=tuple(int(min(1,v)*255) for v in c); w=W*(.7+rng.random()*.6)
            for ox in (-N,0,N):
                for oy in (-N,0,N):
                    if not(-80<a+ox<N+80 and -80<b+oy<N+80): continue
                    for s in range(4): dw.line([(p[s][0]+ox,p[s][1]+oy),(p[s+1][0]+ox,p[s+1][1]+oy)],fill=col,width=max(1,int(round(w*(1-s*.22)))))
    return np.asarray(im).astype('f4')/255
def spots(im,n,f):
    for k in range(n): f(im,*(rng.random(2)*N))
def pebbles(col,n,r0,r1,cs,hm=None,up=1.3):
    for k in range(n):
        a,b=rng.random(2)*N; r=r0+(r1-r0)*rng.random()**2.5; e=.65+rng.random()*.35; an=rng.random()*3.14; dx=(x-a+N/2)%N-N/2; dy=(y-b+N/2)%N-N/2; R=int(r*1.8)+3
        ys=(np.arange(int(b)-R,int(b)+R+1))%N; xs=(np.arange(int(a)-R,int(a)+R+1))%N; g=np.ix_(ys,xs); u=dx[g]*np.cos(an)+dy[g]*np.sin(an); v=(-dx[g]*np.sin(an)+dy[g]*np.cos(an))/e; d=np.hypot(u,v)/r+np.sin(np.arctan2(v,u)*3+k)*.07
        sh=np.clip(1-(np.hypot(u-r*.12,v-r*.18)/r-.85)*3,0,1)*.45; col[g]*=(1-sh*np.clip(d*2-1.2,0,1))[...,None]
        m=np.clip((1-d)*r*.6,0,1); li=.72+up*.42*np.clip(-(dx[g]+dy[g])/r*.7+.35,0,1.2); c=np.array(cs[rng.integers(len(cs))])*(.85+.3*rng.random()); col[g]=col[g]*(1-m[...,None])+(c*li[...,None])*m[...,None]
    return col
L=[]
# 0 трава
b=lerp(rgb(.10,.17,.04),rgb(.20,.30,.07),noise(6)); g=blades(b,2600,[(.30,.44,.11),(.36,.50,.13),(.25,.40,.10),(.44,.52,.16)],46,7); L.append(g)
# 1 луг: клевер, сухие травинки, мелкие цветы
b=lerp(rgb(.12,.18,.05),rgb(.24,.30,.08),noise(5)); g=blades(b,2000,[(.40,.47,.14),(.50,.50,.18),(.32,.45,.12),(.58,.54,.24)],40,6)
im=Image.fromarray((np.clip(g,0,1)*255).astype('uint8')); dw=ImageDraw.Draw(im)
for k in range(230):
    a,b2=rng.random(2)*N; r=9+rng.random()*6; c=np.array([.34,.46,.17])*(.75+rng.random()*.45); t0=rng.random()*6
    for j in range(3):
        cx,cy=a+np.cos(t0+j*2.09)*r*.8,b2+np.sin(t0+j*2.09)*r*.8
        for ox in (-N,0,N):
            for oy in (-N,0,N): dw.ellipse([cx+ox-r*.62,cy+oy-r*.62,cx+ox+r*.62,cy+oy+r*.62],fill=tuple(int(min(1,v)*255) for v in c)); dw.line([(cx+ox,cy+oy),(a+ox,b2+oy)],fill=tuple(int(min(1,v*1.35)*255) for v in c),width=2)
L.append(np.asarray(im).astype('f4')/255)
# 2 тропа: утоптанная земля с камешками
h=noise(5,6); fine=noise(60,2); c=lerp(rgb(.36,.25,.15),rgb(.60,.45,.29),h*.75+fine*.25); c*=shade(noise(14,4)*.5+fine*.12,14)[...,None]; c=pebbles(c,900,3,8,[(.55,.47,.38),(.42,.36,.31),(.66,.58,.47)]); c=pebbles(c,120,10,26,[(.60,.54,.46),(.50,.47,.45),(.68,.60,.50)]); L.append(c)
# 3 песок: рябь, ракушки, крупинки
rp=np.sin((y/N*9+(noise(3,3)-.5)*2.2)*2*np.pi)*.5+.5; h=rp*.6+noise(24,3)*.25; c=lerp(rgb(.74,.60,.40),rgb(.93,.80,.58),h)*shade(h,9)[...,None]*(.94+.12*rng.random((N,N)))[...,None]; c=pebbles(c,110,3,9,[(.95,.88,.78),(.80,.64,.52),(.55,.50,.46)]); L.append(c)
# 4 скала: пласты, сколы и трещины
p=rng.random((30,2))*N; d1,e,i=vor(p,150,5); t=rng.random(30)[i]; p2=rng.random((150,2))*N; d3,e3,i3=vor(p2,60,9); t3=rng.random(150)[i3]; X=(x+(noise(3,4)-.5)*160); st=noise(4,6,1,5); f=lambda q:np.clip(q,0,1)**.5
h=st*.62+f(e/60)*.40+t*.30+f(e3/26)*.12+t3*.12+noise(40,3)*.12; c=lerp(rgb(.34,.32,.32),rgb(.64,.61,.57),np.clip(st*.6+t*.3+t3*.2-.1,0,1))*(.30+.70*shade(h,7))[...,None]; c*=(.62+.38*np.clip(e/7,0,1))[...,None]; ms=np.clip((noise(6,5)-.62)*5,0,1)*.40; c=lerp(c,rgb(.40,.42,.26),ms); L.append(c)
# 5 снег
h=noise(4,6)*.7+noise(40,2)*.10; c=lerp(rgb(.78,.85,.95),rgb(1,1,1),h)*(.35+.65*shade(h,9))[...,None]; sp=rng.random((N,N)); c=np.where((sp>.9985)[...,None],1.25,c); L.append(np.clip(c,0,1.25))
# 6 брусчатка
G=9; p=[]
for j in range(G):
    for k in range(G): p.append((((k+.5+(j%2)*.5+(rng.random()-.5)*.42)*N/G)%N,((j+.5+(rng.random()-.5)*.38)*N/G)%N))
d1,e,i=vor(p,26,9); t=rng.random(len(p))[i]; t2=rng.random(len(p))[i]; u=np.clip(e/52,0,1); dome=np.sin(u*np.pi/2)**.75; h=dome*1.5+noise(22,4)*.30+noise(5,3)*.2; c=lerp(rgb(.42,.40,.38),rgb(.70,.65,.58),t*.7+noise(8,4)*.35-.05); c=lerp(c,rgb(.55,.48,.48),(t2>.8)*.5)*(.42+.58*shade(h,5))[...,None]; gr=np.clip(1.25-e/9,0,1); c=lerp(c,lerp(rgb(.25,.21,.15),rgb(.25,.30,.12),np.clip(noise(5)*2-.8,0,1))*(.8+.4*noise(60,2))[...,None],gr); L.append(c)
# 7 пепел и базальт
p=rng.random((60,2))*N; d1,e,i=vor(p,90,7); t=rng.random(60)[i]; h=np.sin(np.clip(e/40,0,1)*np.pi/2)*.6+noise(10,6)*.8; c=lerp(rgb(.20,.17,.17),rgb(.42,.35,.33),noise(5,5)*.7+t*.3)*(.35+.65*shade(h,7))[...,None]; c*=(.42+.58*np.clip(e/8,0,1))[...,None]; c=pebbles(c,420,3,12,[(.30,.26,.26),(.45,.38,.36),(.20,.17,.18)]); L.append(c)
# 8 мёртвая земля: жухлая трава, листья, корни
b=lerp(rgb(.16,.17,.15),rgb(.28,.28,.22),noise(6,5)); g=blades(b,1500,[(.38,.40,.30),(.30,.36,.30),(.46,.44,.34),(.26,.30,.27)],40,5)
im=Image.fromarray((np.clip(g,0,1)*255).astype('uint8')); dw=ImageDraw.Draw(im)
for k in range(260):
    a,b2=rng.random(2)*N; r=10+rng.random()*13; an=rng.random()*6.28; c=np.array([(.42,.30,.18),(.34,.24,.17),(.50,.38,.22),(.30,.27,.24)][rng.integers(4)])*(.8+.4*rng.random()); P=[(np.cos(an)*r,np.sin(an)*r),(np.cos(an+1.5)*r*.45,np.sin(an+1.5)*r*.45),(-np.cos(an)*r,-np.sin(an)*r),(np.cos(an-1.5)*r*.45,np.sin(an-1.5)*r*.45)]
    for ox in (-N,0,N):
        for oy in (-N,0,N): dw.polygon([(a+ox+u+3,b2+oy+v+4) for u,v in P],fill=(34,34,30)); dw.polygon([(a+ox+u,b2+oy+v) for u,v in P],fill=tuple(int(min(1,q)*255) for q in c)); dw.line([(a+ox+P[0][0],b2+oy+P[0][1]),(a+ox+P[2][0],b2+oy+P[2][1])],fill=tuple(int(min(1,q*.7)*255) for q in c),width=2)
L.append(np.asarray(im).astype('f4')/255)
out=[]
for l in L:
    l=np.clip(l,0,1.3)**2.2; g0=(l@np.array([.3,.59,.11]))[...,None]; m=l.mean((0,1)); mg=m@np.array([.3,.59,.11]); q=l/m; gq=g0/mg; l=(gq+(q-gq)*.55)*.42                      # линейно, среднее .42
    big=np.stack([np.asarray(Image.fromarray(l[...,k]).resize((8,8),Image.BOX).resize((N,N),Image.BICUBIC)) for k in range(3)],-1); l=l/np.clip(big/.42,.7,1.4)**.6
    q=np.stack([np.asarray(Image.fromarray(l[...,k].astype('f4')).resize((512,512),Image.LANCZOS)) for k in range(3)],-1); out.append((np.clip(q,0,1)**(1/2.2)*255).astype('uint8'))
Image.fromarray(np.concatenate(out)).save('out/ground.webp',quality=86,method=6)
t=Image.new('RGB',(3*512,3*512))
T=[(.115,.165,.045),(.15,.18,.05),(.44,.27,.14),(.72,.55,.33),(.29,.28,.30),(.8,.86,.95),(.5,.46,.4),(.13,.10,.10),(.10,.115,.10)]
for k,o in enumerate(out): q=(o/255.)**2.2/.42*np.array(T[k]); t.paste(Image.fromarray((np.clip(q,0,1)**(1/2.2)*255).astype('uint8')),((k%3)*512,k//3*512))
t.resize((1200,1200)).save('o/g.png')
