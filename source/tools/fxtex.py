import numpy as np
from PIL import Image, ImageDraw, ImageFilter
N=256; y,x=np.mgrid[0:N,0:N]/(N-1)*2-1; r=np.hypot(x,y); th=np.arctan2(y,x); rng=np.random.default_rng(3)
def noise(f,o=5):
    t=np.zeros((N,N));a=1;s=0
    for k in range(o):
        n=max(2,int(f*2**k)); p=rng.random((n+1,n+1)); u=np.linspace(0,n-1e-6,N); i=u.astype(int); d=u-i; d=d*d*(3-2*d); I,J=np.meshgrid(i,i); D,E=np.meshgrid(d,d); t+=a*((p[J,I]*(1-D)+p[J,I+1]*D)*(1-E)+(p[J+1,I]*(1-D)+p[J+1,I+1]*D)*E); s+=a; a*=.55
    return t/s
def warp(a,k,f=4):
    u=noise(f)-.5;v=noise(f)-.5; I=np.clip((np.arange(N)[:,None]+u*k).astype(int),0,N-1);J=np.clip((np.arange(N)[None]+v*k).astype(int),0,N-1); return a[I,J]
ss=lambda a,b,q:(lambda t:t*t*(3-2*t))(np.clip((q-a)/(b-a),0,1)); C=[]
def draw(fn,blur=2,glow=9,S=4):
    im=Image.new('L',(N*S,N*S)); fn(ImageDraw.Draw(im),N*S); im=im.resize((N,N),Image.LANCZOS); a=np.asarray(im.filter(ImageFilter.GaussianBlur(blur*.4)))/255.; g=np.asarray(im.filter(ImageFilter.GaussianBlur(glow)))/255.; return np.clip(a+g*.9,0,1)
w=.55*(1-ss(-1,.9,-y))+.02; f=1-ss(.2,1,np.abs(x+.12*np.sin(y*5))/(w+.05)); C.append(warp(f*ss(1,.5,y)*ss(-1.0,-.6,y),46,4)*(.55+.7*noise(5)))            # 0 пламя
C.append(np.clip((1-ss(.25,.95,r+.5*(noise(4)-.5)))*(.35+.9*noise(5)),0,1))                                                   # 1 дым
a=np.abs(th+np.pi/2); c=np.exp(-((r-.78+.10*(a/1.6)**2)/(.09*np.clip(1-a/1.75,0.02,1)))**2)*(a<1.75); c=np.where(r<.78,np.maximum(c,.55*np.clip((r-.42)/.36,0,1)**2*np.clip(1-a/1.6,0,1)*(.5+.8*noise(9))),c); C.append(c)                                 # 2 росчерк
def lt(d,n):
    def br(p,a,L,w):
        for i in range(9):
            q=(p[0]+np.cos(a)*L,p[1]+np.sin(a)*L); d.line([p,q],fill=255,width=int(w)); p=q; a+=rng.uniform(-.75,.75); a=a*.8+np.pi/2*.2
            if rng.random()<.35 and w>7: br(p,a+rng.choice([-1,1])*.8,L*.6,w*.45)
            w*=.93
    br((n*.5,n*.03),np.pi/2,n*.105,n*.022)
C.append(draw(lt))                                                                                                            # 3 молния
def bat(d,n):
    P=[(0,-.10),(.06,-.22),(.09,-.08),(.30,-.34),(.92,-.20),(.70,-.02),(.62,.20),(.46,.06),(.34,.26),(.20,.10),(.08,.26),(0,.36)]; P=P+[(-a,b) for a,b in P[::-1]]; d.polygon([((a+1)/2*n,(b+1)/2*n) for a,b in P],fill=255)
C.append(draw(bat,1,3))                                                                                                      # 4 летучая мышь
hx=np.maximum(np.abs(x)*.866+np.abs(y)*.5,np.abs(y)); C.append(np.exp(-((hx-.80)/.035)**2)+.5*np.exp(-((hx-.66)/.02)**2)+.28*(hx<.8)*(.35+hx)+.5*(hx<.8)*np.exp(-((np.abs(np.sin(x*9+y*5)))/.08)**2)*.5) # 5 пластина
b=(1-ss(.18,.34,r+.25*(noise(6)-.5)))
for k in range(26):
    t=rng.uniform(0,6.28);q=rng.uniform(.35,.88);s=rng.uniform(.02,.075); px,py=np.cos(t)*q,np.sin(t)*q; b=np.maximum(b,1-ss(s*.6,s,np.hypot(x-px,y-py))); u=np.clip((x*np.cos(t)+y*np.sin(t))/q,0,1); d=np.hypot(x-px*u,y-py*u); b=np.maximum(b,(1-ss(.004,.03,d))*.8)
C.append(b)                                                                                                                  # 6 брызги
st=np.exp(-np.abs(x)*26*(.3+np.abs(y)))*np.clip(1-np.abs(y),0,1)+np.exp(-np.abs(y)*26*(.3+np.abs(x)))*np.clip(1-np.abs(x),0,1); u,v=(x+y)*.707,(x-y)*.707; C.append(np.clip(st+.5*np.exp(-np.abs(u)*40*(.3+np.abs(v)))*np.clip(1-1.8*np.abs(v),0,1)+.5*np.exp(-np.abs(v)*40*(.3+np.abs(u)))*np.clip(1-1.8*np.abs(u),0,1)+np.exp(-(r/.1)**2),0,1)) # 7 звезда
C.append(np.clip(np.exp(-((r-.84)/.035)**2)+.6*np.where(r<.84,np.clip((r-.35)/.49,0,1)**3,0)*(.4+.9*noise(9)),0,1))         # 8 волна
def cl(d,n):
    for k,o in enumerate((-.42,-.02,.38)):
        for i in range(60):
            t=i/59; X=o+.26*np.sin(t*2.2)-.12; Y=-.86+1.7*t; w=.075*np.sin(np.pi*t)**.7*(1.1 if k==1 else .85); d.ellipse([((X-w)+1)/2*n,((Y-w)+1)/2*n,((X+w)+1)/2*n,((Y+w)+1)/2*n],fill=255)
C.append(draw(cl,1,8))                                                                                                      # 9 когти
C.append(np.clip((1-ss(.75,1,np.hypot(x*2.3+.6*y*y,y)*1.05))*(.55+.45*np.cos(x*3)),0,1))                                    # 10 лепесток
s=np.cos(th*3+9*np.sqrt(r+.02)); C.append(np.clip(ss(.1,.95,s)*(1-ss(.62,1,r))*(.45+.8*noise(7))+np.exp(-(r/.12)**2),0,1))    # 11 воронка
def runes(dem):
    def f(d,n):
        c=n/2; R=lambda q,w:d.ellipse([c-q*c,c-q*c,c+q*c,c+q*c],outline=255,width=int(w*n)); P=lambda a,q:(c+np.cos(a)*q*c,c+np.sin(a)*q*c)
        R(.93,.012);R(.74,.008);R(.40,.008)
        k=5 if dem else 8; st=2 if dem else 3
        for i in range(k): d.line([P(i*2*np.pi/k-np.pi/2,.74),P((i+st)*2*np.pi/k-np.pi/2,.74)],fill=255,width=int(.009*n))
        for i in range(18 if dem else 24):
            a=i*2*np.pi/(18 if dem else 24)
            if dem: d.line([P(a,.77),P(a+.09,.84),P(a-.04,.90)],fill=255,width=int(.011*n)); d.line([P(a+.09,.84),P(a+.16,.79)],fill=255,width=int(.008*n))
            else: d.ellipse([P(a,.835)[0]-n*.012,P(a,.835)[1]-n*.012,P(a,.835)[0]+n*.012,P(a,.835)[1]+n*.012],outline=255,width=int(.006*n)); d.line([P(a+.13,.79),P(a+.13,.88)],fill=255,width=int(.007*n))
        if dem: d.polygon([P(-np.pi/2,.30),P(.5,.13),P(np.pi/2,.34),P(np.pi-.5,.13)],outline=255); d.ellipse([c-.07*c,c-.2*c,c+.07*c,c+.2*c],fill=255)
        else:
            for i in range(8): d.line([P(i*np.pi/4,.12),P(i*np.pi/4,.34)],fill=255,width=int(.01*n))
    return f
C.append(draw(runes(1),1,5)); C.append(draw(runes(0),1,5))                                                                 # 12, 13 круги
def hand(d,n):
    def limb(pts,w0,w1):
        for a,b in zip(pts[:-1],pts[1:]):
            for i in range(16): t=i/15; X=a[0]+(b[0]-a[0])*t;Y=a[1]+(b[1]-a[1])*t;w=w0+(w1-w0)*(pts.index(a)+t)/(len(pts)-1); d.ellipse([((X-w)+1)/2*n,((Y-w)+1)/2*n,((X+w)+1)/2*n,((Y+w)+1)/2*n],fill=255)
    limb([(.05,1.),(-.08,.5),(.04,.12),(0,-.05)],.17,.13)
    for X,Y,k in ((-.46,-.62,-.32),(-.2,-.86,-.16),(.08,-.92,.04),(.34,-.78,.24),(.58,-.28,.36)): limb([(k*.35,-.02),(k*.95,-.32 if X<.5 else -.08),(X,Y)],.085,.022)
C.append(draw(hand,1,6))                                                                                                    # 14 рука тени
C.append(np.clip(np.exp(-(r/.13)**2)+.45*np.exp(-(r/.38)**2),0,1))                                                           # 15 искра
def crack(d,n):
    c=n/2
    for i in range(9):
        a=i*2*np.pi/9+rng.uniform(-.25,.25); p=(c,c); w=n*.030; L=n*rng.uniform(.065,.10)
        for j in range(5):
            q=(p[0]+np.cos(a)*L,p[1]+np.sin(a)*L); d.line([p,q],fill=255,width=max(2,int(w))); 
            if j>0 and rng.random()<.6: b=a+rng.choice([-1,1])*.9; d.line([q,(q[0]+np.cos(b)*L*.8,q[1]+np.sin(b)*L*.8)],fill=200,width=max(2,int(w*.5)))
            p=q; a+=rng.uniform(-.55,.55); w*=.70
z=np.zeros((N,N)); C+=[draw(crack,1,6),z,z,z]
A=np.concatenate([np.concatenate([np.clip(c,0,1)*np.clip((1-np.maximum(np.abs(x),np.abs(y)))*14,0,1) for c in C[i:i+4]],1) for i in range(0,20,4)]); Image.fromarray((A*255).astype('uint8')).save('out/fx.png',optimize=True)
