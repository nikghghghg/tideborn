# звуки: все синтезируются здесь и складываются в одну дорожку out/sfx.mp3 + карта
import numpy as np, scipy.signal as sg, subprocess, json
SR=44100; rng=np.random.default_rng(8)
T=lambda d:np.arange(int(round(d*SR)))/SR
nz=lambda d:rng.normal(0,1,int(round(d*SR)))
def bp(x,a,b,o=2): return sg.sosfilt(sg.butter(o,[max(20,a)/(SR/2),min(.97,b/(SR/2))],'band',output='sos'),x)
def lp(x,f,o=2): return sg.sosfilt(sg.butter(o,min(.97,f/(SR/2)),output='sos'),x)
def hp(x,f,o=2): return sg.sosfilt(sg.butter(o,f/(SR/2),'high',output='sos'),x)
def sweep(x,f0,f1,q=1.2,cur=1.): # полоса, которая едет по частоте
    n=len(x);B=256;y=np.zeros(n+B);w=np.hanning(2*B)
    for i in range(0,n,B):
        k=(i/n)**cur; f=f0*(f1/f0)**k; s=np.zeros(2*B); c=x[i:i+2*B]; s[:len(c)]=c; S=np.fft.rfft(s*w); fr=np.fft.rfftfreq(2*B,1/SR); S*=np.exp(-(np.log2(np.maximum(fr,20)/f)*q)**2); r=np.fft.irfft(S); y[i:i+2*B]+=r[:len(y[i:i+2*B])]
    return y[:n]
def modal(d,fs,ds,am): t=T(d); return sum(a*np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t/dd) for f,dd,a in zip(fs,ds,am))
def nrm(x,p=.9): return x/(np.abs(x).max()+1e-9)*p
def env(x,a=.004,r=.05): n=len(x);A=max(1,int(a*SR));R=max(1,int(r*SR)); x=x.copy(); x[:A]*=np.linspace(0,1,A); x[-R:]*=np.linspace(1,0,R)**1.5; return x
def mix(d,*L):
    y=np.zeros(int(round(d*SR)))
    for t,s,g in L: i=int(t*SR); s=s[:max(0,len(y)-i)]; y[i:i+len(s)]+=s*g
    return y
def verb(x,d=.6,w=.25,f=5000): n=int(round(d*SR)); ir=lp(nz(d),f)*np.exp(-np.arange(n)/SR*6/d); ir/=np.sqrt((ir**2).sum()); y=np.concatenate([x,np.zeros(int(round(d*SR*.7)))]); return y+sg.fftconvolve(y,ir)[:len(y)]*w*1.4
S={}
def add(n,*v): S[n]=[nrm(env(x,.001,.03),g) for x,g in v]
STEEL=[1,1.483,2.092,2.561,3.386,4.13,5.32,6.71]
def clang(f,d=1.1,br=1.): return modal(d,[f*r*(1+rng.normal(0,.004)) for r in STEEL],[d*.34/(1+.35*i) for i in range(8)],[1,.8,.75,.6,.5*br,.4*br,.3*br,.2*br])+mix(d,(0,hp(nz(.03),3000)*np.exp(-T(.03)*160),2.2))
def whoosh(d,f0,fm,f1,sh=.45): t=T(d)/d; e=np.exp(-((t-sh)/.20)**2); n=nz(d); a=sweep(n,f0,fm,1.5); b=sweep(n,fm,f1,1.5); return (a*(t<sh)+b*(t>=sh))*e
def wood(f,d=.12): return modal(d,[f,f*1.9,f*2.7,f*4.1],[.035,.02,.015,.01],[1,.6,.45,.25])+mix(d,(0,bp(nz(.012),1200,6000)*np.exp(-T(.012)*300),.6))
def thud(f=85,d=.22): t=T(d); return np.sin(2*np.pi*np.cumsum(f*(1+1.3*np.exp(-t*55)))/SR)*np.exp(-t*20)
def voice(d,f0,f1,form,rough=.3,br=.25): # голос: пила сквозь форманты
    t=T(d); f=f0*(f1/f0)**(t/d)*(1+.02*lp(nz(d),12)*30*.05); ph=np.cumsum(f)/SR; s=2*(ph%1)-1; s+=rough*np.sign(np.sin(2*np.pi*ph*.5))*.8; s=s*(1+rough*lp(nz(d),70)*8*.3)+nz(d)*br; return sum(bp(s,F-B,F+B,1)*g for F,B,g in form)
add('swing',*[(whoosh(.26+.04*i,500,2600-300*i,900),.62) for i in range(3)]); add('heavy',*[(whoosh(.42,220,1300-200*i,400,.5)+.4*whoosh(.42,90,260,120,.5),.8) for i in range(2)])
add('hit',*[(mix(.34,(0,thud(95+12*i,.24),1.),(0,bp(nz(.05),900,5200)*np.exp(-T(.05)*70),.55),(.012,wood(520+90*i),.55),(.03+.01*i,wood(840+60*i,.09),.35),(.004,bp(nz(.16),250,900)*np.exp(-T(.16)*26),.5)),.95) for i in range(4)])
add('crit',(mix(.6,(0,thud(70,.4),1.1),(0,bp(nz(.07),700,6000)*np.exp(-T(.07)*50),.8),(.01,wood(430),.7),(.035,wood(700),.5),(.0,clang(1850,.6),.35)),1.))
add('block',*[(verb(clang(1080+170*i,1.0),.5,.16),.9) for i in range(3)]); add('ring',(verb(modal(1.6,[2093*r for r in (1,1.5,2.01,2.67,3.4)],[.7,.6,.45,.3,.22],[1,.7,.5,.4,.25])*np.clip(T(1.6)*60,0,1),.8,.3),.5)); add('clink',*[(clang(2500+400*i,.35,.6),.45) for i in range(2)])
def bones(n,d,lo=480,hi=1500): return mix(d,*[(rng.uniform(0,1)**1.5*d*.75,wood(rng.uniform(lo,hi),.13),rng.uniform(.4,1)) for _ in range(n)])
add('die',*[(verb(mix(.95,(0,bones(15,.85),1.),(0,thud(75,.3),.7),(.0,sweep(nz(.6),900,160,1.4)*np.exp(-T(.6)*5),.35)),.4,.15),.9) for i in range(2)])
add('hurt',*[(mix(.4,(0,voice(.30,175-25*i,110,[(620,130,1),(1180,180,.5),(2500,350,.12)],.2,.12)*np.exp(-T(.30)*8),1.),(0,thud(110,.2),.25)),.75) for i in range(2)])
add('boom',(verb(mix(1.5,(0,lp(nz(1.3),420)*np.exp(-T(1.3)*4.2),1.),(0,thud(48,.9)*1.,1.4),(0,bp(nz(.1),500,5000)*np.exp(-T(.1)*40),.7),(.1,bones(12,.9,200,700),.3)),.9,.3,2500),1.))
F1=[(420,170,1),(900,240,.7),(1900,500,.25),(180,90,.9)]
add('roar',(verb(voice(1.9,92,58,F1,.9,.55)*np.sin(np.pi*np.clip(T(1.9)/1.9,0,1)**.55)**1.1,1.1,.35,3000),1.)); add('growl',*[(voice(.75,105-22*i,72-10*i,F1,.9,.4)*np.sin(np.pi*(T(.75)/.75)**.7),.75) for i in range(3)])
coin=lambda f:modal(.5,[f,f*1.51,f*2.36,f*3.3],[.16,.12,.08,.05],[1,.7,.5,.3])
add('coin',*[(mix(.55,(0,coin(2650+180*i),1.),(.055,coin(3300+160*i),.8)),.5) for i in range(3)])
def creak(d,a,b): t=T(d); f=a*(b/a)**(t/d)*(1+.3*lp(nz(d),9)*6); ph=np.cumsum(f)/SR; im=(np.diff(np.floor(ph),prepend=0)>0)*rng.uniform(.5,1,len(t)); r=modal(.05,[640,1130,1720,2600],[.012,.01,.007,.004],[1,.8,.5,.3]); return sg.fftconvolve(im,r)[:len(t)]
bell=lambda f,d=1.4:modal(d,[f,f*2.01,f*3.02,f*4.2,f*5.4],[d*.4,d*.25,d*.16,d*.1,d*.06],[1,.45,.28,.18,.1])
add('chest',(verb(mix(1.9,(0,clang(700,.2,.4),.35),(.02,wood(300),.8),(.08,creak(.55,34,95)*np.sin(np.pi*T(.55)/.55)**.5,.9),(.62,wood(190),.9),*[(.5+i*.085,bell(f,1.2),.30) for i,f in enumerate((784,988,1175,1568,1976))]),.9,.3),.9))
harp=lambda f,d=1.2:modal(d,[f*k for k in range(1,8)],[d*.35/k**.7 for k in range(1,8)],[1/k**1.2 for k in range(1,8)])
add('loot',(verb(mix(1.1,*[(i*.06,harp(f),.6) for i,f in enumerate((659,880,1319))]),.6,.25),.55))
def brass(f,d): t=T(d); e=np.clip(t*22,0,1)*np.clip((d-t)*7,0,1); y=sum(np.sin(2*np.pi*f*k*t*(1+.0)+k)*np.exp(-k*.32/(.35+.65*np.clip(t*9,0,1)))/k**.35 for k in range(1,13)); return y*e
add('level',(verb(mix(2.0,*[(0,brass(f,.20),.35) for f in (392,523,659)],*[(.22,brass(f,.20),.35) for f in (392,587,784)],*[(.44,brass(f,1.1),.36) for f in (523,659,784,1047)],(.44,hp(nz(1.4),5000)*np.exp(-T(1.4)*3.2),.22),(.44,thud(65,.5),.8),*[(.5+i*.07,bell(f,1.),.14) for i,f in enumerate((1047,1319,1568,2093))]),1.1,.35),.85))
add('heal',(verb(mix(1.5,*[(i*.08,bell(f,1.2),.4) for i,f in enumerate((523,659,784,1047))],(0,sum(np.sin(2*np.pi*f*T(1.3)+rng.uniform(0,6)) for f in (262,330,392,523))*np.sin(np.pi*T(1.3)/1.3),.16)),1.,.4),.6))
rev=lambda x:x[::-1]
add('seal',(mix(.62,(0,rev(hp(nz(.3),2500)*np.exp(-T(.3)*14)),.35),(.24,np.sin(2*np.pi*np.cumsum(58+70*np.exp(-T(.36)*22))/SR)*np.exp(-T(.36)*9),1.),(.26,modal(.36,[311,466,740],[.12,.1,.07],[1,.7,.4]),.35)),.85))
def crack(d,n): return mix(d,*[(rng.uniform(0,1)**1.4*d*.9,hp(nz(.012),1800)*np.exp(-T(.012)*350),rng.uniform(.3,1)) for _ in range(n)])
add('bolt',(verb(mix(.95,(0,hp(nz(.05),900)*np.exp(-T(.05)*60),1.2),(0,crack(.55,70),.9),(.01,lp(nz(.8),500)*np.exp(-T(.8)*6),.9),(0,sweep(nz(.3),6000,500,1.)*np.exp(-T(.3)*12),.8)),.7,.25),.95))
add('ice',*[(verb(mix(.7,*[(rng.uniform(0,.12),modal(.4,[f,f*1.7,f*2.9],[.09,.06,.03],[1,.6,.4]),.4) for f in rng.uniform(1700,4200,8)],(0,crack(.3,26),.6)),.5,.25),.6) for i in range(2)])
def fl(d): t=T(d); return lp(nz(d),1500)*(.6+.4*lp(nz(d),16)*7)*np.sin(np.pi*np.clip(t/d,0,1)**.45)
add('fire',*[(mix(.7,(0,fl(.65),1.),(0,sweep(nz(.4),300,1500,1.3)*np.sin(np.pi*T(.4)/.4),.7),(0,crack(.5,16),.3)),.8) for i in range(2)])
def bub(d,n): return mix(d,*[(rng.uniform(0,.8)*d,(lambda f,q:np.sin(2*np.pi*np.cumsum(f*(1+1.4*T(q)/q))/SR)*np.exp(-T(q)*38))(rng.uniform(380,1500),.09),rng.uniform(.2,.8)) for _ in range(n)])
add('wave',*[(mix(.85,(0,bp(nz(.75),350,5200)*np.exp(-T(.75)*6)*np.clip(T(.75)*40,0,1),.9),(0,lp(nz(.4),500)*np.exp(-T(.4)*9),.7),(.05,bub(.7,22),.35)),.75) for i in range(2)])
rus=lambda d,a,b,k:bp(nz(d),a,b)*(.35+.65*np.clip(lp(nz(d),60)*9,0,2))*np.exp(-T(d)*k)
add('slap',*[(mix(.17,(0,thud(120,.12),.8),(0,rus(.15,1500,6500,24),.55)),.55) for i in range(3)]); add('stone',*[(mix(.14,(0,thud(170,.08),.6),(0,wood(330+50*i,.07),.45),(0,bp(nz(.05),900,4200)*np.exp(-T(.05)*80),.55)),.55) for i in range(3)]); add('snow',*[(mix(.24,(0,thud(105,.12),.5),(0,crack(.17,60),.5),(0,rus(.2,900,4200,16),.9)),.6) for i in range(3)]); add('sand',*[(mix(.22,(0,thud(105,.12),.6),(0,rus(.2,700,3800,18),.9)),.5) for i in range(3)]); add('plank',*[(mix(.18,(0,wood(180+25*i,.16),1.),(0,thud(115,.12),.6)),.6) for i in range(3)])
add('page',(rus(.24,1800,8000,9),.4)); add('grab',(mix(.12,(0,rus(.11,500,2600,26),1.),(0,thud(140,.08),.4)),.45)); add('draw',(verb(mix(.75,(0,sg.fftconvolve(bp(nz(.32),2500,9000)*np.linspace(.3,1,int(.32*SR)),modal(.2,[2300,3400,4700,6100],[.06,.05,.04,.03],[1,.8,.7,.5]))[:int(.32*SR)]*.05,1.),(.29,clang(2050,.45,.7),.22)),.4,.2),.6))
add('no',(mix(.3,(0,modal(.14,[196,294],[.05,.04],[1,.5]),1.),(.12,modal(.16,[156,233],[.06,.04],[1,.5]),1.)),.5)); add('click',(modal(.06,[1150,1900],[.014,.009],[1,.5]),.35)); add('tick',(modal(.04,[1650,2700],[.009,.006],[1,.4]),.25))
add('shot',*[(mix(.42,(0,sweep(nz(.35),2600,500,1.2)*np.exp(-T(.35)*10),1.),(0,np.sin(2*np.pi*np.cumsum(240+700*np.exp(-T(.25)*18))/SR)*np.exp(-T(.25)*12),.6)),.7) for i in range(2)])
bt=T(.34); add('beam',(env(sum(np.sin(2*np.pi*f*bt+a)*g for f,a,g in ((74,0,1),(148.6,1,.7),(223,2,.4),(446,1,.25)))*.6+bp(nz(.34),500,2500)*.5,.05,.05),.6))
# фон: петли
def loopify(x,c=1.2): n=int(c*SR); w=np.linspace(0,1,n)**.5; y=x[n:].copy(); y[-n:]=y[-n:]*w[::-1]+x[:n]*w; return y
def place(d,L):
    y=np.zeros(int(round(d*SR)))
    for t,s,g in L: i=int(t*SR); idx=(np.arange(len(s))+i)%len(y); np.add.at(y,idx,s*g)
    return y
def slow(d,f,lo,hi): n=int(round(d*SR)); k=max(2,int(d*f)); p=rng.uniform(lo,hi,k); p=np.append(p,p[0]); x=np.linspace(0,k,n,endpoint=False); i=x.astype(int); u=x-i; u=u*u*(3-2*u); return p[i]*(1-u)+p[i+1]*u
def chirp(kind):
    if kind==0: f=rng.uniform(3200,4600); return np.concatenate([np.concatenate([np.sin(2*np.pi*np.cumsum(f*(1+.22*np.sin(np.pi*T(.06)/.06)*(-1)**k))/SR)*np.sin(np.pi*T(.06)/.06),np.zeros(int(.035*SR))]) for k in range(rng.integers(3,7))])
    if kind==1: d=.28; f=rng.uniform(2400,3200); return np.sin(2*np.pi*np.cumsum(f*(1.35-.5*T(d)/d))/SR)*np.sin(np.pi*T(d)/d)
    if kind==2: d=.5; f=rng.uniform(1700,2300); t=T(d); return np.sin(2*np.pi*np.cumsum(f*(1+.10*np.sin(2*np.pi*22*t)))/SR)*np.sin(np.pi*t/d)
    if kind==3: d=.42; f=rng.uniform(900,1200); return voice(d,f,f*.72,[(1500,500,1),(2600,600,.6)],.2,.05)*np.sin(np.pi*T(d)/d)   # чайка
    d=.55; t=T(d); return np.concatenate([np.sin(2*np.pi*390*t)*np.sin(np.pi*t/d)**.7,np.zeros(int(.25*SR)),np.sin(2*np.pi*360*T(.9))*np.sin(np.pi*T(.9)/.9)**.6*(1+.2*np.sin(2*np.pi*7*T(.9)))])   # сова
D=10.; A={}
br=lambda d,f:lp(nz(d+1.2),f)
A['sea']=loopify(br(D,900)*np.interp(T(D+1.2),np.linspace(0,D+1.2,60),np.interp(np.linspace(0,D+1.2,60),np.arange(0,13,1.),[.3,.5,1.,.7,.4,.3,.45,.95,1.,.6,.35,.3,.5]))+bp(nz(D+1.2),1800,6500)*.05*np.interp(T(D+1.2),np.arange(0,13,1.),[.1,.1,.7,1.,.5,.2,.1,.4,1.,.8,.3,.1,.1]))
wind=lambda d,a,b,s:sweep(nz(d+1.2),a,b,1.6)*slow(d+1.2,.7,.35,1.)*s
A['forest']=loopify(bp(nz(D+1.2),300,2600)*slow(D+1.2,.6,.15,.5))*.5+place(D,[(rng.uniform(0,D),verb(chirp(rng.integers(0,3)),.7,.35),rng.uniform(.08,.28)) for _ in range(13)])*1.1
cic=lambda d,f:np.sin(2*np.pi*f*T(d))*(np.sin(2*np.pi*17*T(d))>.2)*slow(d,.8,0,1)
A['jungle']=loopify(bp(nz(D+1.2),250,1800)*.18)+hp(cic(D,5200)*.10+cic(D,4300)*.08,1500)+place(D,[(rng.uniform(0,D),verb(chirp(rng.integers(0,3)),.9,.5),rng.uniform(.1,.3)) for _ in range(16)])+place(D,[(rng.uniform(0,D),verb(voice(.5,300,220,[(700,200,1),(1300,300,.5)],.4,.1)*np.sin(np.pi*T(.5)/.5),.9,.6),.12) for _ in range(3)])
A['wind']=loopify(bp(nz(D+1.2),180,900)*slow(D+1.2,.6,.25,1.)*.9+bp(nz(D+1.2),700,1100,3)*slow(D+1.2,.9,0,.8)*.7)
A['lava']=loopify(lp(nz(D+1.2),130)*2.6*slow(D+1.2,.8,.5,1.)+bp(nz(D+1.2),200,700)*.12)+place(D,[(rng.uniform(0,D),bub(.5,4)*.5,rng.uniform(.2,.6)) for _ in range(16)])+place(D,[(rng.uniform(0,D),crack(.4,8),.18) for _ in range(9)])
ck=np.concatenate([np.concatenate([np.sin(2*np.pi*4550*T(.018))*np.sin(np.pi*T(.018)/.018),np.zeros(int(.016*SR))]) for _ in range(4)])
A['night']=loopify(bp(nz(D+1.2),150,700)*slow(D+1.2,.5,.15,.6)*.7)+place(D,[(i*.62+rng.normal(0,.03),ck,.13) for i in range(16)])+place(D,[(i*.83+.2,ck*.8,.07) for i in range(12)])+place(D,[(2.2,verb(chirp(4),1.4,.7),.30),(7.4,verb(voice(1.6,210,150,[(480,120,1),(900,200,.3)],.1,.25)*np.sin(np.pi*T(1.6)/1.6),1.5,.9),.12)])
A['cave']=loopify(bp(nz(D+1.2),70,320)*slow(D+1.2,.5,.4,1.)*1.2)+place(D,[(rng.uniform(0,D),verb((lambda f:np.sin(2*np.pi*np.cumsum(f*(1+.8*T(.07)/.07))/SR)*np.exp(-T(.07)*45))(rng.uniform(700,1500)),1.6,.9),rng.uniform(.2,.5)) for _ in range(9)])
A['fireL']=loopify(lp(nz(D+1.2),420)*.5*slow(D+1.2,3,.5,1.))+place(D,[(rng.uniform(0,D),crack(.05,3),rng.uniform(.3,1)) for _ in range(60)])
LV={'sea':.55,'forest':.5,'jungle':.5,'wind':.5,'lava':.6,'night':.5,'cave':.6,'fireL':.5}
out=[];M={};t=0
def push(n,x,lo=0):
    global t
    if lo: x=np.concatenate([x[-int(.15*SR):],x,x[:int(.15*SR)]])
    M.setdefault(n,[]).append([round((t+(int(.15*SR) if lo else 0))/SR,4),round((len(x)-(2*int(.15*SR) if lo else 0))/SR,4)]); out.append(x); g=np.zeros(int(.06*SR)); out.append(g); t+=len(x)+len(g)
for n,v in S.items():
    for x in v: push(n,x)
for n,x in A.items(): push('~'+n,nrm(x,1)*LV[n]/max(.25,np.sqrt((nrm(x,1)**2).mean())*4),1)
y=np.concatenate([np.zeros(int(.05*SR))]+out); [q.__setitem__(0,round(q[0]+.05,4)) for v in M.values() for q in v]
y=np.clip(y,-1,1); (y*32000).astype('<i2').tofile('/tmp/s.raw'); subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','1','-i','/tmp/s.raw','-c:a','libmp3lame','-b:a','80k','out/sfx.mp3'],check=True)
json.dump(M,open('out/sfx.json','w'),separators=(',',':')); print(len(y)/SR,'с',sum(len(v) for v in M.values()),'звуков')
