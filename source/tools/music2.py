# музыка островов и босса: инструменты из music.py + новые
import re,sys,threading
src=open('tools/music.py').read().replace("isle(); fight()",""); src=src.replace("'/tmp/m.raw'","'/tmp/m_'+name+'.raw'"); exec(src)
W=sys.argv[1:]; 
def bell(m,d,v,br=1.): n=int(d*SR); t=np.arange(n)/SR; f=hz(m); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/(d*k)) for r,a,k in ((1,1,.40),(2.003,.42*br,.26),(3.01,.22*br,.16),(4.24,.14*br,.10),(5.43,.09*br,.06)))*v*env(n,.002,.1)
def marimba(m,d,v): n=int(d*SR); t=np.arange(n)/SR; f=hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*6)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*19)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*45)+.2*rng.normal(0,1,n)*np.exp(-t*260))*v*env(n,.001,.05)
def choir(m,d,v,vow=0,a=.7,r=1.1): # хор: много расстроенных голосов сквозь форманты
    n=int((d+r)*SR); t=np.arange(n)/SR; y=np.zeros(n); f0=hz(m); F=[[(600,110,1),(1040,160,.55),(2350,260,.22),(3100,300,.10)],[(330,90,1),(720,140,.45),(2400,260,.12),(3100,300,.06)]][vow]
    for k in range(7):
        ph=np.cumsum(f0*(1+rng.normal(0,.0035)+.006*np.sin(2*np.pi*rng.uniform(4.6,5.8)*t+rng.uniform(0,6))*np.clip(t/1.2,0,1)))/SR
        for h in range(1,min(26,int(6000/f0)+1)):
            f=f0*h; g=sum(w*np.exp(-((f-c)/b)**2*.7) for c,b,w in F)+.03/h; y+=g*np.sin(2*np.pi*h*ph+rng.uniform(0,6))
    y+=sg.lfilter(*sg.butter(2,[.03,.13],'band'),rng.normal(0,1,n))*.3; return y/9*v*env(n,a,r)
def brass(m,d,v,a=.06,r=.18,br=1.):
    n=int((d+r)*SR); t=np.arange(n)/SR; y=np.zeros(n); f=hz(m); e=env(n,a,r); b=.30+.70*e**1.3*br
    for k in range(3):
        ph=2*np.pi*np.cumsum(f*(1+rng.normal(0,.0016)-.012*np.exp(-t*28)+.0025*np.sin(2*np.pi*5*t)*np.clip(t-.4,0,1)))/SR
        for h in range(1,min(20,int(8000/f)+1)): y+=np.sin(h*ph)*np.exp(-h*.30/b)/h**.2
    return np.tanh(y/3*.8)*v*e
def reed(m,d,v): # дудук
    n=int((d+.25)*SR); t=np.arange(n)/SR; vi=np.clip((t-.35)/.6,0,1); ph=2*np.pi*np.cumsum(hz(m)*(1-.03*np.exp(-t*14)+.009*vi*np.sin(2*np.pi*4.8*t)))/SR; y=sum(a*np.sin(k*ph) for k,a in ((1,1),(2,.55),(3,.62),(4,.22),(5,.30),(6,.1),(7,.14))); b=sg.lfilter(*sg.butter(2,[.02,.09],'band'),rng.normal(0,1,n)); return (y*.5+b*.18)*v*env(n,.09,.25)
def shaker(v,d=.09,f=.3): n=int(d*SR); t=np.arange(n)/SR; return sg.lfilter(*sg.butter(2,f,'high'),rng.normal(0,1,n))*np.exp(-t*38)*np.clip(t*220,0,1)*v
def conga(v,f=190,d=.35): n=int(d*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*np.cumsum(f*(1+.35*np.exp(-t*60)))/SR)*np.exp(-t*13)+.25*rng.normal(0,1,n)*np.exp(-t*170))*v
def taiko(v,f=48): n=int(1.5*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*np.cumsum(f*(1+1.1*np.exp(-t*30)))/SR)*np.exp(-t*3.6)+.5*np.sin(2*np.pi*f*1.62*t)*np.exp(-t*8)+sg.lfilter(*sg.butter(2,[.008,.08],'band'),rng.normal(0,1,n))*np.exp(-t*22)*2.2)*v
def swell(d,v): n=int(d*SR); t=np.arange(n)/SR; return sg.lfilter(*sg.butter(2,.18,'high'),rng.normal(0,1,n))*(t/d)**3*v
J=lambda s=.006:rng.normal(0,s)
def mel(m,B,off,L,f,pan=0,ev=None):
    for b,n,d in L: m.add(off+b*B+J(.008),f(n,d*B),pan)
def jungle(): # ля дорийский, 96, калимба, маримба, конги, флейта
    B=60/96.; bar=4*B; P=[[45,52,57,60,64],[45,52,57,60,64],[50,57,62,66,69],[43,50,55,59,62],[45,52,57,60,64],[40,52,55,59,64],[41,48,53,57,60],[43,50,55,59,62]]; m=T(bar*24)
    for q in range(24):
        c=P[q%8]; t=q*bar; s=q//8
        for i,(k,o) in enumerate([(2,0),(4,0),(3,0),(4,0),(1,12),(4,0),(3,0),(2,12)]): m.add(t+i*B/2+J(),marimba(c[k]+o,.9,.24*(1.15 if i%4==0 else .85)*rng.uniform(.85,1.1)),-.35)
        if s: 
            for i in (1,3,6,7,11,14): m.add(t+i*B/4+J(.004),marimba(c[[3,4,2,3,4,3][[1,3,6,7,11,14].index(i)]]+12,.6,.12),.5)
        m.add(t,pluck(c[0]-0,2.6,.34,.8),0); m.add(t+2.5*B,pluck(c[0]+(7 if q%2 else 12),1.4,.2,.8),0)
        for b,f,v in ((0,150,.36),(.75,210,.18),(1.5,240,.26),(2,150,.26),(2.75,240,.16),(3,210,.24),(3.5,250,.2)): m.add(t+b*B+J(.004),conga(v,f),.2 if f>200 else -.1)
        for i in range(8): m.add(t+i*B/2,shaker(.05*(1.5 if i%2 else 1)),.55)
        for n,p in zip(c[1:4],(-.4,.1,.4)): m.add(t,bow(n,bar*.98,.055+.02*s,.7,.9,1.2),p)
    M=[(0,69,1.5),(1.5,71,.5),(2,72,1),(3,76,1),(4,74,2.5),(6.5,72,.5),(7,71,1),(8,69,1),(9,66,1),(10,69,2),(12,67,3),(16,69,1),(17,72,1),(18,76,1.5),(19.5,79,.5),(20,76,1.5),(21.5,74,.5),(22,71,2),(24,72,1),(25,69,1),(26,65,2),(28,67,1),(29,71,1),(30,74,1.6)]
    mel(m,B,8*bar,M,lambda n,d:flute(n+12,d*.93,.16),.15); mel(m,B,16*bar,M,lambda n,d:flute(n+12,d*.9,.13),.25); mel(m,B,16*bar,M,lambda n,d:reed(n,d*.95,.12),-.2)
    m.out('m_jungle.mp3',.26)
def snow(): # ми минор, 66, челеста, хор, скрипка
    B=60/66.; bar=3*B; P=[[40,52,59,64,67],[36,48,55,60,64],[43,50,55,59,62],[38,50,57,62,66],[40,52,59,64,67],[45,52,57,60,64],[36,48,55,60,67],[47,54,59,63,66]]; m=T(bar*24)
    for q in range(24):
        c=P[q%8]; t=q*bar; s=q//8
        for i,k in enumerate([2,3,4,3,4,2]): m.add(t+i*B/2+J(),bell(c[k]+12+(12 if i==2 and s else 0),2.6,.13*rng.uniform(.8,1.1)),.5*np.sin(i*1.7+q))
        m.add(t,bow(c[0],bar*.98,.17,.7,.7,1.2),0)
        for n,p in zip(c[1:],(-.45,-.1,.2,.5)): m.add(t,(choir(n,bar*.95,.115,1 if s!=1 else 0) if s!=1 else bow(n,bar*.98,.10,1.,.9,1.2)),p)
        if q%4==3: m.add(t+2*B,bell(88,3.5,.05),-.5); m.add(t+2.5*B,bell(91,3.5,.045),.5)
        if s==2: m.add(t,drum(.22,50,.9),0); m.add(t+2*B,drum(.10,66,.6),.2)
    M=[(0,71,2),(2,76,1),(3,74,1.5),(4.5,72,.5),(5,71,1),(6,71,1),(7,74,1),(8,79,1),(9,78,2.5),(12,76,2),(14,79,1),(15,76,1.5),(16.5,74,.5),(17,72,1),(18,72,1),(19,76,1),(20,79,1),(21,78,1.5),(22.5,75,1.3)]
    mel(m,B,8*bar,M,lambda n,d:bow(n,d*.95,.19,1.2,.16,.5,5.4),-.1); mel(m,B,16*bar,M,lambda n,d:flute(n+12,d*.95,.10),.3); mel(m,B,16*bar,M,lambda n,d:bow(n,d*.95,.16,1.3,.14,.5,5.4),-.2)
    m.out('m_snow.mp3',.40)
def haunt(): # до минор, 58, низкие струнные, колокол, шкатулка, дудук
    B=60/58.; bar=4*B; P=[[36,48,55,60,63],[36,48,56,60,63],[41,48,53,56,60],[43,50,55,59,62],[36,48,55,60,63],[34,46,53,58,61],[44,51,56,60,63],[43,50,55,59,65]]; m=T(bar*16)
    for q in range(16):
        c=P[q%8]; t=q*bar; s=q//8
        for n,p in zip(c[:4],(0,-.5,.2,.5)): m.add(t,bow(n,bar*.99,.13 if n>40 else .2,.55,1.4,1.8,4.),p)
        for i,k in enumerate([4,3,2,3,4,3,1,2] if q%2==0 else [3,4,3,2,1,2,3,4]): 
            if (i+q)%7!=6: m.add(t+i*B/2+J(.014),bell(c[k]+24,1.7,.055*rng.uniform(.6,1.1),1.4)*(1+.0),.45*np.sin(i*2.1))
        m.add(t,choir(c[3],bar*.95,.10*(1+s*.4),1,1.4,1.8),-.3); m.add(t,choir(c[4]-(12 if s==0 else 0),bar*.95,.09,1,1.6,1.8),.35)
        if q%4==0: m.add(t,bell(48,6,.30,1.6),-.15); m.add(t,taiko(.18,40),0)
        if q%4==3: m.add(t+2*B,swell(2*B,.05),.4)
        if q%2: m.add(t+3*B,drum(.14,44,1.),0)
    M=[(0,67,3),(3,68,1),(4,67,2.5),(6.5,65,.5),(7,63,1),(8,65,2),(10,68,1),(11,72,1),(12,71,3.5),(16,72,2),(18,75,1),(19,74,.5),(19.5,72,.5),(20,70,3),(23,68,1),(24,72,1.5),(25.5,70,.5),(26,68,2),(28,67,1),(29,65,1),(30,62,1.8)]
    mel(m,B,0,M,lambda n,d:reed(n,d*.97,.15) if d>0 else None,.1); mel(m,B,8*bar,M,lambda n,d:bow(n+12,d*.95,.12,1.,.25,.7,5.),-.25); mel(m,B,8*bar,M,lambda n,d:reed(n,d*.97,.12),.15)
    m.out('m_haunt.mp3',.46)
def capital(): # соль мажор, 6/8, танец: лютня, свирель, бубен, волынка-бурдон
    B=60/112./1.; bar=3*B*1.; P=[[43,55,59,62,67],[43,55,59,62,67],[48,55,60,64,67],[50,57,62,66,69],[52,55,59,64,67],[48,55,60,64,67],[45,57,60,64,69],[50,57,62,66,69]]; m=T(bar*48)
    for q in range(48):
        c=P[(q//1)%8]; t=q*bar; s=q//16
        for i,k in enumerate([0,3,4,2,4,3]): m.add(t+i*B/2+J(.005),pluck(c[k]+(12 if k and i==2 else 0),1.6,.30*(1.2 if i in(0,3) else .75)*rng.uniform(.85,1.1),.35),-.3+.1*np.sin(i))
        m.add(t,bow(c[0]-(0 if c[0]>45 else 0),bar*.9,.13,.9,.05,.4),0)
        if s: 
            for n,p in zip(c[2:],(-.5,.3,.5)): m.add(t,bow(n,bar*.55,.075,1.2,.04,.4),p)
            m.add(t,drum(.32,62),0); m.add(t+1.5*B,drum(.18,82,.4),.2); m.add(t+2.5*B,drum(.12,90,.3),.2)
            for i in range(6): m.add(t+i*B/2,shaker(.06*(1.7 if i in(2,5) else .8),.12,.42),.5)
        if s==2: 
            for n in (43,50,55): m.add(t,reed(n,bar*.98,.035),-.1)
    M=[(0,74,1),(1,79,.5),(1.5,78,.5),(2,76,.5),(2.5,74,.5),(3,71,1.5),(4.5,74,1.5),(6,76,1),(7,72,.5),(7.5,76,.5),(8,79,1),(9,78,1.5),(10.5,74,1.4),(12,76,1),(13,79,.5),(13.5,83,.5),(14,81,.5),(14.5,79,.5),(15,76,1),(16,72,.5),(16.5,76,1.5),(18,72,.5),(18.5,76,.5),(19,81,1),(20,79,.5),(20.5,76,.5),(21,78,.5),(21.5,76,.5),(22,74,1.8)]
    M2=[(0,83,1.5),(1.5,81,.5),(2,79,1),(3,83,1),(4,86,1.8),(6,84,1),(7,83,.5),(7.5,81,.5),(8,79,1),(9,81,2.8),(12,79,1),(13,76,1),(14,71,1),(15,72,1),(16,76,1),(17,79,1),(18,81,1.5),(19.5,79,.5),(20,76,1),(21,74,1),(22,78,1),(23,81,.9)]
    for off,L in ((8,M),(16,M),(24,M2),(32,M),(40,M2)): mel(m,B,off*bar,L,lambda n,d:flute(n,d*.9,.19),.2)
    for off,L in ((16,M),(24,M2),(32,M),(40,M2)): mel(m,B,off*bar,L,lambda n,d:pluck(n-0,max(.5,d*1.6),.17,.25),-.45)
    for off,L in ((32,M),(40,M2)): mel(m,B,off*bar,L,lambda n,d:bow(n-12,d*.9,.13,1.5,.04,.2),0)
    m.out('m_capital.mp3',.22)
def volcano(): # ре фригийский, 84, тайко, низкая медь, хор
    B=60/84.; bar=4*B; P=[[38,50,57,62,65],[39,51,58,63,67],[38,50,57,62,65],[36,48,55,60,63],[34,46,53,58,62],[39,51,55,58,63],[33,45,52,57,60],[38,50,57,62,66]]; m=T(bar*16)
    for q in range(16):
        c=P[q%8]; t=q*bar; s=q//8
        for b,v,f in ((0,.62,44),(1.5,.34,52),(2,.44,44),(3,.30,58),(3.5,.36,52)): m.add(t+b*B+J(.004),taiko(v,f),.12*np.sin(b*4))
        for i in range(8): m.add(t+i*B/2,bow(c[0]+(12 if i%4 in(1,3) else 0),B*.34,.20*(1.25 if i%2==0 else .8),.9,.015,.14),-.25)
        for i in range(8): m.add(t+i*B/2+B/4,shaker(.045,.07,.2),.5)
        for n,p in zip(c[1:],(-.4,0,.3,.5)): m.add(t,choir(n,bar*.94,.12 if s else .08,0 if s else 1,.5,.9),p)
        if q%2==0: m.add(t,brass(c[0],bar*.8,.20,.3,.5,.7),-.1); m.add(t,brass(c[0]+7,bar*.8,.11,.3,.5,.6),.25)
        if q%4==3: m.add(t+2*B,swell(2*B,.10),0); m.add(t+3.5*B,taiko(.4,62),.2)
    M=[(0,62,2),(2,65,1),(3,63,1),(4,67,3),(7,65,1),(8,62,1.5),(9.5,63,.5),(10,65,2),(12,63,2),(14,60,1.8),(16,62,1),(17,65,1),(18,70,2),(20,70,1.5),(21.5,67,.5),(22,63,2),(24,64,2),(26,69,2),(28,66,3.6)]
    mel(m,B,0,M,lambda n,d:brass(n,d*.92,.17,.05,.2),.05); mel(m,B,8*bar,M,lambda n,d:brass(n,d*.92,.17,.05,.2),.05); mel(m,B,8*bar,M,lambda n,d:bow(n+12,d*.95,.15,1.6,.08,.3,5.6),-.3)
    m.out('m_volcano.mp3',.30)
def boss(): # до минор, 144, хор, медь, тайко, струнные шестнадцатыми
    B=60/144.; bar=4*B; P=[[36,48,55,60,63],[36,48,55,60,63],[44,48,56,60,63],[43,50,55,59,62],[36,48,55,60,63],[41,48,53,56,60],[37,49,53,56,61],[43,50,55,59,65]]; m=T(bar*32)
    for q in range(32):
        c=P[(q//1)%8]; t=q*bar; s=q//8
        for i in range(16): 
            r=[0,0,12,0,0,7,0,12,0,0,12,0,3 if c[4]-c[3]==3 else 4,0,7,12][i]; m.add(t+i*B/4+J(.002),bow(c[0]+r,B*.16,.20*(1.35 if i%4==0 else .85),1.2,.007,.08),-.25 if i%2 else .1)
        for b,v,f in ((0,.75,46),(1,.30,70),(1.5,.5,50),(2,.42,58),(2.5,.55,48),(3.25,.36,62),(3.5,.5,54)): m.add(t+b*B+J(.003),taiko(v*(.75 if s==2 else 1),f),.15*np.sin(b*5))
        for b in (1,3): s!=2 and m.add(t+b*B,drum(.24,190,.25,1),-.15)
        for i in range(8): m.add(t+i*B/2,shaker(.05,.06,.35),.45)
        if s!=0 or q%2==0:
            for n,p in zip(c[1:],(-.45,-.1,.25,.5)): m.add(t,choir(n+(12 if s==3 and n<60 else 0),bar*(.9 if s else 1.8),.17 if s!=2 else .20,0,.05 if s else .3,.35),p)
        if s in (1,3):
            for b,d in ((0,.6),(.75,.2),(1.5,.6),(2.5,.9)): 
                for n in (c[0]+12,c[2],c[3]): m.add(t+b*B,brass(n,d*B,.095,.015,.10),.2)
        if q%8==7: m.add(t+2*B,swell(2*B,.16),0); [m.add(t+(3+i/4)*B,taiko(.35+.1*i,60-i*3),0) for i in range(4)]
        if q%8==0: m.add(t,bell(48,4,.24,1.6),0); m.add(t,shaker(.35,1.6,.16)*1.,.1)
    M=[(0,72,3),(3,75,1),(4,74,1.5),(5.5,72,.5),(6,67,2),(8,68,2),(10,72,1),(11,75,1),(12,74,3),(15,71,1),(16,72,1),(17,75,1),(18,79,2),(20,80,2),(22,77,1),(23,75,1),(24,77,2),(26,73,2),(28,74,1.5),(29.5,77,.5),(30,71,1.8)]
    for o in (8,24): mel(m,B,o*bar,M,lambda n,d:brass(n-12,d*.93,.20,.03,.14),0)
    for o in (8,16,24): mel(m,B,o*bar,M,lambda n,d:bow(n,d*.95,.20,1.8,.05,.25,5.8),-.2)
    mel(m,B,16*bar,M,lambda n,d:choir(n,d*.93,.26,0,.06,.3),.1); mel(m,B,24*bar,M,lambda n,d:bow(n+12,d*.95,.11,1.9,.05,.25,5.8),.3)
    m.out('m_boss.mp3',.24)
def dun(): # подземелье: ре минор, 50, гул, капли, редкие удары, хор и виолончель
    B=60/50.; bar=4*B; P=[[38,45,50,57,65],[38,45,50,58,65],[36,43,51,55,63],[38,45,50,57,62],[34,41,50,53,62],[36,43,48,55,64],[37,44,49,52,61],[38,45,50,57,62]]; m=T(bar*16)
    for q in range(16):
        c=P[q%8]; t=q*bar; s=q//8
        m.add(t,bow(c[0],bar*1.0,.24,.45,1.6,2.0,3.5),0); m.add(t,bow(c[1],bar*1.0,.13,.5,1.8,2.0,3.5),-.4)
        for n,p in zip(c[2:4],(-.35,.4)): m.add(t+B*.5,choir(n,bar*.8,.11+.05*s,1,1.5,2.0),p)
        for b,v in ((0,.34),(.38,.20)): m.add(t+b*B,drum(v,42,1.1),0)
        if q%2: m.add(t+2*B,taiko(.24,38),.1); m.add(t+3.3*B,pluck(c[4]+12,4,.08),.6)
        if q%3==0: m.add(t+1.4*B,bell(c[4]+24,4,.045,1.5),-.6); m.add(t+1.75*B,bell(c[3]+24,4,.035,1.5),.6)
        if q%4==2: m.add(t+B,swell(3*B,.045),-.3)
    M=[(0,62,3),(3,65,1),(4,63,2.5),(6.5,62,1.5),(8,58,2),(10,60,2),(12,57,3.6),(16,62,2),(18,65,2),(20,67,1.5),(21.5,65,.5),(22,64,2),(24,61,3),(27,64,1),(28,62,3.6)]
    mel(m,B,2*bar,[x for x in M if x[0]<16],lambda n,d:bow(n-12,d*.97,.21,.9,.35,.8,4.6),.1); mel(m,B,8*bar,M,lambda n,d:bow(n-12,d*.97,.21,.9,.35,.8,4.6),.1); mel(m,B,8*bar,M,lambda n,d:reed(n,d*.97,.08),-.3)
    m.out('m_dun.mp3',.55)
for k in W or ['jungle','snow','haunt','capital','volcano','boss','dun']: globals()[k](); print(k,flush=True)
