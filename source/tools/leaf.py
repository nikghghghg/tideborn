# карточки листвы: 4 клетки 256 (ветка дуба, ветка пошире, лапа ели, цвет/мелкий лист), R тень, G прожилка-тепло, A форма
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
S=1024; rng=np.random.default_rng(5); out=Image.new('RGBA',(1024,256))
def leafp(cx,cy,an,L,W,n=16,tip=1.0):
    P=[]
    for s in (1,-1):
        r=range(n+1) if s>0 else range(n,-1,-1)
        for k in r:
            t=k/n; w=W*np.sin(np.pi*t**.8)**.85*(1 if t<.7 else 1-(t-.7)/.3*.35*tip); P.append((cx+np.cos(an)*L*t-np.sin(an)*w*s+np.cos(an+1.57)*L*.12*np.sin(t*3),cy+np.sin(an)*L*t+np.cos(an)*w*s+np.sin(an+1.57)*L*.12*np.sin(t*3)))
    return P
def put(d,cx,cy,an,L,W,v,warm,vein=True,tip=1.):
    P=leafp(cx,cy,an,L,W,tip=tip); d.polygon(P,fill=(int(255*v),int(255*warm),0,255)); n=len(P)//2
    # светлая половина и прожилка
    H=P[:n]+[(cx+np.cos(an)*L*t+np.cos(an+1.57)*L*.12*np.sin(t*3),cy+np.sin(an)*L*t+np.sin(an+1.57)*L*.12*np.sin(t*3)) for t in np.linspace(1,0,9)]; d.polygon(H,fill=(int(min(255,255*v*1.22)),int(255*warm),0,255))
    if vein: d.line([(cx+np.cos(an)*L*t+np.cos(an+1.57)*L*.12*np.sin(t*3),cy+np.sin(an)*L*t+np.sin(an+1.57)*L*.12*np.sin(t*3)) for t in np.linspace(.02,.93,9)],fill=(int(255*v*.72),int(255*warm),0,255),width=5)
def cellimg(f):
    im=Image.new('RGBA',(S,S),(120,120,0,0)); d=ImageDraw.Draw(im); f(d); a=np.asarray(im).astype('f4'); m=a[...,3]>128
    # цвет продолжаем за край, чтобы не было тёмной каймы
    b=im.copy(); base=np.asarray(im).astype('f4'); rgb=base[...,:3]*m[...,None]; w=m.astype('f4')
    acc=rgb.copy(); ww=w.copy()
    for r in (6,14,30,60,140):
        k=Image.fromarray((w*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)); kk=np.asarray(k).astype('f4')/255; q=np.stack([np.asarray(Image.fromarray(np.clip(rgb[...,c],0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype('f4') for c in range(3)],-1); fill=q/np.maximum(kk,.004)[...,None]; hole=(ww<.5)&(kk>.01); acc[hole]=fill[hole]; ww[hole]=1
    acc=np.clip(acc,0,255); A=Image.fromarray((m*255).astype('uint8')).resize((256,256),Image.LANCZOS); C=Image.fromarray(acc.astype('uint8')).resize((256,256),Image.LANCZOS); C.putalpha(A); return C
def broad(nl,L,W,rad,tip):
    def f(d):
        for q in range(4): # ветки
            an=rng.random()*6.28; d.line([(S/2,S/2),(S/2+np.cos(an)*330,S/2+np.sin(an)*330)],fill=(70,150,0,255),width=12)
        for lay in range(3):
            n=[nl,nl,nl//2+1][lay]; R=[rad,rad*.66,rad*.28][lay]; v=[.50,.64,.78][lay]
            for k in range(n):
                an=k/n*6.283+rng.random()*.5+lay*.4; r=R*(.75+rng.random()*.35); cx,cy=S/2+np.cos(an)*r,S/2+np.sin(an)*r; put(d,cx,cy,an+rng.normal()*.55,L*(.8+rng.random()*.4),W*(.8+rng.random()*.4),v*(.85+.3*rng.random()),.4+.5*rng.random(),tip=tip)
    return f
def fir(d): # стебель снизу вверх, v растёт к кончику
    d.line([(S/2,S-6),(S/2,60)],fill=(80,200,0,255),width=20)
    for lay in range(2):
        for k in range(46):
            t=k/45; y=S-20-t*(S-90); w=(1-t)**.65*430*(.55+.45*np.sin(min(1,t*6+.25)*1.57))+40
            for s in (-1,1):
                a=-1.57+s*(1.02-.35*t+rng.normal()*.07); l=w*(.85+rng.random()*.25)*(1 if lay==0 else .72); v=(.52 if lay==0 else .74)*(.85+rng.random()*.3); x0,y0=S/2,y; x1,y1=x0+np.cos(a)*l,y0+np.sin(a)*l*.8+l*.10
                n=np.array([-(y1-y0),x1-x0]); n=n/np.hypot(*n)*(9.5 if lay==0 else 8); d.polygon([(x0+n[0],y0+n[1]),(x1,y1),(x0-n[0],y0-n[1])],fill=(int(255*min(1,v)),int(255*(.3+.5*t)),0,255))
def bloom(d):
    for lay in range(3):
        n=[26,20,12][lay]
        for k in range(n):
            an=rng.random()*6.283; r=(400,300,190)[lay]*np.sqrt(rng.random()); cx,cy=S/2+np.cos(an)*r,S/2+np.sin(an)*r; R=62+rng.random()*30; v=(.55,.72,.86)[lay]*(.9+rng.random()*.2); a0=rng.random()*6
            for j in range(5):
                a=a0+j*1.2566; px,py=cx+np.cos(a)*R*.55,cy+np.sin(a)*R*.55; d.ellipse([px-R*.48,py-R*.48,px+R*.48,py+R*.48],fill=(int(255*min(1,v*(.94+.03*j))),110,0,255))
            d.ellipse([cx-R*.2,cy-R*.2,cx+R*.2,cy+R*.2],fill=(int(255*v*.8),250,0,255))
for k,f in enumerate([broad(9,250,72,250,1.),broad(7,330,110,215,.6),fir,bloom]): out.paste(cellimg(f),(k*256,0))
out.save('out/leaf.webp',lossless=True); 
p=Image.new('RGB',(1024,256),(120,150,190)); a=np.asarray(out).astype('f4')/255; c=a[...,0:1]*np.array([.42,.62,.24]); p=Image.fromarray(((np.asarray(p)/255*(1-a[...,3:])+c*a[...,3:])*255).clip(0,255).astype('uint8')); p.save('o/lf.png')
