import numpy as np, scipy.signal as sg, subprocess, sys
SR=44100; rng=np.random.default_rng(3); hz=lambda m:440*2**((m-69)/12)
def env(n,a,r,s=1.): e=np.ones(n)*s; A=int(a*SR);Rl=int(r*SR); e[:A]=np.linspace(0,s,A)**1.5; e[-Rl:]*=np.linspace(1,0,Rl)**1.6; return e
def pluck(m,d,v,b=.5): # арфа и лютня: струна Карплуса
    f=hz(m); n=int(d*SR); N=int(SR/f-.5); x=np.zeros(n); e=rng.uniform(-1,1,N); e=sg.lfilter([1-b],[1,-b],e); p=int(N*.17); e=e-np.roll(e,p)*.8; x[:N]=e; g=.996-.0000*f
    y=sg.lfilter([1],np.concatenate([[1],np.zeros(N-1),[-g*.5,-g*.5]]),x); y/=np.abs(y).max()+1e-9; return y*v*env(n,.001,min(.25,d*.3))
def bow(m,d,v,br=1.,a=.5,r=.7,vb=5.2): # струнные: пять чуть расстроенных смычков
    n=int((d+r)*SR); t=np.arange(n)/SR; y=np.zeros(n)
    for k in range(5):
        f=hz(m)*(1+rng.normal(0,.0014)); ph=2*np.pi*np.cumsum(f*(1+.0032*np.clip(t/.8,0,1)*np.sin(2*np.pi*(vb+rng.normal(0,.3))*t+rng.uniform(0,6))))/SR; y+=sum(np.sin(h*ph+rng.uniform(0,6))/h**1.15*np.exp(-h*hz(m)/(3000*br)) for h in range(1,min(18,int(9000/hz(m))+1)))
    return y/5*v*env(n,a,r)
def flute(m,d,v):
    n=int((d+.18)*SR); t=np.arange(n)/SR; vi=np.clip((t-.25)/.5,0,1); ph=2*np.pi*np.cumsum(hz(m)*(1+.006*vi*np.sin(2*np.pi*5.1*t)))/SR; y=np.sin(ph)+.32*np.sin(2*ph)+.12*np.sin(3*ph)+.04*np.sin(4*ph); b=sg.lfilter(*sg.butter(2,[hz(m)*.9/(SR/2),min(.9,hz(m)*3/(SR/2))],'band'),rng.normal(0,1,n)); return (y*(1+.12*vi*np.sin(2*np.pi*5.1*t))+b*.35)*v*env(n,.07,.2)
def drum(v,f=62,d=.7,sn=0):
    n=int(d*SR); t=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t*38)))/SR)*np.exp(-t*7); y+=sg.lfilter(*sg.butter(2,[.01,.09],'band'),rng.normal(0,1,n))*np.exp(-t*(26 if not sn else 15))*(.9+sn*2); return y*v
class T:
    def __init__(s,L): s.L=int(L*SR); s.b=np.zeros((2,s.L))
    def add(s,t,y,pan=0.): 
        i=int(t*SR)%s.L; n=len(y); k=(np.arange(n)+i)%s.L; np.add.at(s.b[0],k,y*np.sqrt((1-pan)/2)); np.add.at(s.b[1],k,y*np.sqrt((1+pan)/2))
    def out(s,name,rv=.28,kb=80):
        n=int(2.8*SR); t=np.arange(n)/SR; o=[]
        for c in range(2):
            ir=rng.normal(0,1,n)*np.exp(-t*2.5); ir=sg.lfilter(*sg.butter(1,4200/(SR/2)),ir); ir[:int(.018*SR)]=0; ir/=np.sqrt((ir**2).sum()); w=sg.fftconvolve(np.concatenate([s.b[c]]*2),ir)[s.L:2*s.L]; o.append(s.b[c]+w*rv*1.6)
        y=np.stack(o,1); y=sg.sosfilt(sg.butter(2,32/(SR/2),'high',output='sos'),np.concatenate([y,y]),axis=0)[s.L:]; y/=np.percentile(np.abs(y),99.9); y=np.tanh(y*.95)*.82; (y*32767).astype('<i2').tofile('/tmp/m.raw'); subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','2','-i','/tmp/m.raw','-c:a','libmp3lame','-b:a',f'{kb}k','out/'+name],check=True)
def isle():
    B=60/74.; bar=4*B; P=[('Dm',[50,57,62,65,69]),('Bb',[46,53,58,62,65]),('F',[41,53,57,60,65]),('C',[48,55,60,64,67]),('Dm',[50,57,62,65,69]),('Gm',[43,55,58,62,67]),('Bb',[46,53,58,62,65]),('A',[45,57,61,64,69])]; m=T(bar*24)
    M1=[(0,74,1.5),(1.5,72,.5),(2,69,2),(4,70,1.5),(5.5,69,.5),(6,65,2),(8,69,1),(9,72,1),(10,77,1.5),(11.5,76,.5),(12,76,1),(13,74,.5),(13.5,72,.5),(14,72,2),(16,74,1.5),(17.5,76,.5),(18,77,1),(19,81,1),(20,79,1.5),(21.5,77,.5),(22,74,2),(24,77,1),(25,74,1),(26,70,1),(27,72,1),(28,73,2.5),(30.5,69,1.5)]
    for q in range(24):
        c=P[q%8][1]; t=q*bar; s=q//8
        for i,k in enumerate([0,2,3,4,3,2,4,3] if s!=1 else [0,2,4,2,3,4,3,2]): m.add(t+i*B/2+rng.normal(0,.006),pluck(c[k]+(12 if k and s else 0),2.4,.30*(1.1 if i==0 else .8)*rng.uniform(.85,1.05)),.28*np.sin(i))
        for i,n in enumerate(c[:4]): m.add(t,bow(n,bar*.98,[.17,.10,.10,.09][i]*(1. if s else .7),.8,.9,1.2),[-.1,-.5,.45,.2][i])
        m.add(t,bow(c[0]-12,bar*.95,.16,.7,.5,1.),0)
        if s==2:
            for i,n in enumerate([c[3]+12,c[4]+12]): m.add(t+i*2*B,bow(n,2*B,.085,1.2,.35,.7),-.35+i*.7)
        if s: 
            m.add(t,drum(.30,55),0); m.add(t+2.5*B,drum(.16,70,.5),.2); m.add(t+3*B,drum(.2,62,.5),-.2)
        if q%8==7: m.add(t+3*B,pluck(81,3,.14),.5); m.add(t+3.5*B,pluck(85,3,.12),-.5)
    for s in (0,1,2):
        for b,n,d in M1:
            t=s*8*bar+b*B; 
            if s==0 and b<16: continue
            if s<2: m.add(t+rng.normal(0,.01),flute(n,d*B*.95,.21),.15)
            else: m.add(t,bow(n,d*B,.17,1.4,.12,.35,5.6),-.15); m.add(t,flute(n+12,d*B*.9,.055),.3)
    m.out('music1.mp3')
def fight():
    B=60/126.; bar=4*B; P=[[38,50,57,62,65],[38,50,57,62,65],[34,46,53,58,62],[36,48,55,60,64],[38,50,57,62,65],[43,55,58,62,67],[34,46,53,58,62],[33,45,52,57,61]]; m=T(bar*16)
    for q in range(16):
        c=P[q%8]; t=q*bar; s=q//8
        for i in range(8): m.add(t+i*B/2,bow([c[0],c[0],c[1],c[0],c[2],c[0],c[1],c[2]][i]+(12 if i in(2,4) else 0),B*.32,.26*(1.25 if i%4==0 else .9),1.1,.012,.12),-.3)
        for i in range(16): m.add(t+i*B/4,bow([c[2],c[3],c[4],c[3]][i%4]+12,B*.14,.075*(1.3 if i%4==0 else 1),1.6,.008,.07),.45)
        for b,v,f in ((0,.62,52),(.75,.34,58),(1.5,.44,52),(2.5,.5,55),(3,.36,66),(3.5,.42,60)): m.add(t+b*B,drum(v,f),.1*np.sin(b*3))
        for b in (1,3): m.add(t+b*B,drum(.17,180,.25,1),-.2)
        for i,n in enumerate([c[1],c[3],c[4]]): m.add(t,bow(n+(12 if s else 0),bar*.92,.12,1.3,.06,.4),[-.4,.1,.4][i])
    for s in (0,1):
        for b,n,d in [(0,74,3),(3,77,1),(4,76,2),(6,72,2),(8,70,3),(11,74,1),(12,72,4),(16,74,2),(18,77,2),(20,79,3),(23,77,1),(24,77,2),(26,74,2),(28,73,3.6)]: m.add(s*8*bar+b*B,bow(n,d*B*.95,.24,1.8,.05,.25,5.8),0); s and m.add(s*8*bar+b*B,bow(n-12,d*B*.95,.16,1.6,.05,.25),.2)
    m.out('music2.mp3',.2)
isle(); fight()
