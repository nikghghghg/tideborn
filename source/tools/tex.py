# атлас палитр + 8 слоёв рисованных материалов (камень, дерево, трава...)
from PIL import Image, ImageFilter
import numpy as np, glob
A='a/'
def g(p): return Image.open(glob.glob(A+p)[0]).convert('RGB').resize((256,256),Image.BOX)
src=[g('*Hexagon*/addons/*/Textures/hexagons_medieval.png'),g('*Dungeon*/addons/*/Assets/texture/dungeon_texture.png')]+[g('*Adv*/addons/*/Textures/%s_texture.png'%n) for n in ('knight','mage','rogue','barbarian')]+[g('*Skel*/addons/*/Textures/skeleton_texture.png')]
own=Image.new('RGB',(256,256)); cols=['e9d3a0','c9b07a','8a5a38','6e4429','5f9a3c','86b84a','8c8f96','6d7078','e6e0d0','b5533c','2f7d8c','3f6236','d94f5c','f0c23c','b07adf','ff8f4a']
for i,c in enumerate(cols): own.paste(tuple(int(c[j:j+2],16) for j in (0,2,4)),((i%4)*64,(i//4)*64,(i%4)*64+64,(i//4)*64+64))
src.append(own); 
def demon(im):
    a=np.asarray(im).astype(float)/255; m=(a[...,0]>.82)&(a[...,1]>.5)&(a[...,1]<.86)&(a[...,2]>.38)&(a[...,2]<.76)&(a[...,0]-a[...,2]>.18); l=a.mean(-1); o=a.copy(); o[m]=np.stack([.22+.42*l,.03+.13*l,.06+.15*l],-1)[m]; return Image.fromarray((o*255).astype('uint8'))
own2=Image.new('RGB',(256,256)); c2=['2a2628','1c1a26','4b4648','a8d8f0','f2f7fc','5f9fc4','2f5a2a','7fb23a','5a6e34','e8e4da','d8a63a','7a4fb0','2fa89a','9c3f30','e7a2b4','3a2a20']
for i,c in enumerate(c2): own2.paste(tuple(int(c[j:j+2],16) for j in (0,2,4)),((i%4)*64,(i//4)*64,(i%4)*64+64,(i//4)*64+64))
src+=[demon(src[2]),demon(src[4]),own2,src[7]]; at=Image.new('RGB',(1024,768))
for i,s in enumerate(src): at.paste(s,((i%4)*256,(i//4)*256))
import colorsys
def grade(im):
    a=np.asarray(im).astype(float)/255; l=a@[.3,.6,.1]; g=l[...,None]+(a-l[...,None])*.56; b=(a[...,2]>a[...,0]*1.25)&(a[...,2]>.3); g[b]=g[b]*[.62,.66,.70]; gr=(a[...,1]>a[...,0]*1.1)&(a[...,1]>a[...,2]*1.1); g[gr]*=[.80,.74,.6]; return Image.fromarray((np.clip(g*.88,0,1)*255).astype('uint8'))
at=grade(at); at.save('out/atlas.png',optimize=True); np.save('out/atlas.npy',np.asarray(at)); at.tobytes(); open('out/atlas.rgb','wb').write(at.tobytes())
N=256; rng=np.random.default_rng(4); y,x=np.mgrid[0:N,0:N]
def noise(f,o=4,ax=1,ay=1):
    r=np.zeros((N,N));a=1
    for k in range(o):
        fx,fy=max(1,int(f*ax*2**k)),max(1,int(f*ay*2**k)); p=rng.random((fy,fx)); u,v=x/N*fx,y/N*fy; i,j=u.astype(int),v.astype(int); s=u-i;t=v-j; s=s*s*(3-2*s);t=t*t*(3-2*t)
        q=lambda j,i:p[j%fy,i%fx]; r+=a*((q(j,i)*(1-s)+q(j,i+1)*s)*(1-t)+(q(j+1,i)*(1-s)+q(j+1,i+1)*s)*t);a*=.5
    r-=r.min();return r/r.max()
def vor(n):
    p=rng.random((n,2))*N; d=[]
    for a,b in p:
        dx=np.abs(x-a);dx=np.minimum(dx,N-dx);dy=np.abs(y-b);dy=np.minimum(dy,N-dy);d.append(np.hypot(dx,dy))
    d=np.sort(np.array(d),0) if 0 else np.array(d); i=d.argmin(0); s=np.partition(d,1,0); return s[0],s[1]-s[0],i
L=[]
L.append(.92+.12*noise(6))                                              # 0 гладкое
a,e,i=vor(26); t=rng.random(26)[i]; L.append((.74+.2*t+.2*noise(12))*np.clip(.5+e/7,0,1)+.02) # 1 камень
gr=noise(3,4,1,9)*.5+np.abs(np.sin((y/N*8+noise(3,2)*.9)*np.pi*2))*.25; pl=(y%64<3)*.4; L.append(.72+.42*gr-pl+rng.random(4)[y//64]*.1) # 2 дерево
b=noise(40,2,1,.35); L.append(.68+.42*noise(8)*.5+.42*b*.8)              # 3 трава
L.append(.86+.1*np.sin((y/N*10+noise(3,2)*1.6)*np.pi*2)*.5+.13*noise(64,1)) # 4 песок
a,e,i=vor(60); t=rng.random(60)[i]; L.append(.62+.3*noise(9)+np.where(t>.62,np.clip(1-a/9,0,1)*.4,0)) # 5 тропа
L.append(.86+.18*noise(5,5))                                            # 6 штукатурка
r=y//32; xx=(x+(r%2)*16)%32; L.append(.72+.3*(y%32)/32+.12*rng.random((8,9))[r%8,((x+(r%2)*16)//32)%8]-(xx<2)*.25) # 7 черепица
mt=noise(2,3,1,40)*.18+(noise(30,2)>.93)*-.12; L.append(.86+mt)            # 8 металл
L.append(.93+.1*noise(50,2)+.04*noise(5))                               # 9 кожа лица
L.append(.62+.55*noise(3,3,18,1))                                       # 10 волосы
a,e,i=vor(150); L.append(.78+.2*noise(7)+np.clip(e/6,0,.14))              # 11 выделанная кожа
L.append(.80+.11*((x//2+y//2)%2)+.05*np.sin(x*1.57)+.16*noise(6))        # 12 ткань
u=(x%16-8)/8.;v=((y+(x//16%2)*8)%16-8)/8.; rr=np.hypot(u,v); L.append(.42+.75*np.exp(-((rr-.68)/.2)**2)) # 13 кольчуга
L.append(.8+.3*((x+y)%8<4)*.6+.1*noise(8)); L.append(np.ones((N,N)))      # 14 золотая нить, 15 свет
cr=np.abs(noise(5,4)-.5); L.append(.70+.32*noise(9)-.3*np.exp(-(cr/.012)**2)-.16*(noise(34,2)>.72)) # 16 кость
L=[np.clip(l,0.2,1.35)/1.35*255 for l in L]; Image.fromarray(np.concatenate(L).astype('uint8')).save('out/detail.png',optimize=True)
