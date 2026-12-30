# персонажи: форма задаётся полем расстояний, потом сетка, цвета, веса костей и затенение
import numpy as np, sys, json, fast_simplification
from skimage.measure import marching_cubes
from multiprocessing import Pool
B=['hips','spine','chest','neck','head','uaL','faL','haL','uaR','faR','haR','thL','shL','ftL','thR','shR','ftR']; BI={b:i for i,b in enumerate(B)}
ln=lambda p:np.sqrt((p*p).sum(-1))
def cap(a,b,r,q=None):
    a,b=np.array(a,'f4'),np.array(b,'f4'); q=r if q is None else q; ba=b-a; L=float(ba@ba)
    return lambda p:(lambda h:ln(p-a-ba*h[...,None])-(r+(q-r)*h))(np.clip(((p-a)@ba)/L,0,1))
def ell(c,r):
    c,r=np.array(c,'f4'),np.array(r,'f4')
    def f(p):
        q=p-c;k=ln(q/r);return k*(k-1)/np.maximum(ln(q/(r*r)),1e-6)
    return f
def box(c,h,r=.01,R=None):
    c,h=np.array(c,'f4'),np.array(h,'f4')
    def f(p):
        q=p-c
        if R is not None:q=q@np.array(R,'f4')
        q=np.abs(q)-h+r;return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
    return f
def tor(c,R,r,ax=1,sz=1):
    c=np.array(c,'f4')
    def f(p):
        q=p-c;o=[i for i in range(3) if i!=ax];return np.hypot(np.hypot(q[...,o[0]],q[...,o[1]]*sz)-R,q[...,ax])-r
    return f
sub=lambda f,*g:(lambda p:np.max([f(p)]+[-h(p) for h in g],0)); inter=lambda f,*g:(lambda p:np.max([f(p)]+[h(p) for h in g],0)); grow=lambda f,a:(lambda p:f(p)-a)
yb=lambda a,b:(lambda p:np.maximum(a-p[...,1],p[...,1]-b)); pl=lambda n,d:(lambda p:p@np.array(n,'f4')-d); shell=lambda f,t:(lambda p:np.abs(f(p))-t)
un=lambda *g:(lambda p:np.min([h(p) for h in g],0))
def hx(c): return (np.array([int(c[i:i+2],16) for i in (0,2,4)])/255)**2.2
class M:
    def __init__(s): s.g=[]; s.eyes=None; s.stub=0; s.hw=.20; s.hz=.215
    def add(s,col,lay,k,*prims): s.g.append((hx(col),lay,k,prims)); return s
    def ev(s,p,full=False):
        best=None
        for gi,(c,l,k,pr) in enumerate(s.g):
            ds=[f(p) for _,f in pr]; d=ds[0]
            for e in ds[1:]:
                h=np.clip(.5+.5*(e-d)/k,0,1) if k>0 else (e<d)*1.; d=e*(1-(1-h)*0)*0+ (e*(1-h)+d*h if k>0 else np.minimum(e,d))-(k*h*(1-h) if k>0 else 0)
            if best is None: best=d.copy(); gid=np.zeros(d.shape,int); 
            else: m=d<best; best=np.where(m,d,best); gid[m]=gi
            if full:
                w=np.zeros(p.shape[:-1]+(17,),'f4'); mn=np.min(ds,0)
                for (b,_),e in zip(pr,ds): w[...,BI[b]]=np.maximum(w[...,BI[b]],np.exp(-(e-mn)/.018))
                if gi==0: W=w.copy()
                else: W[m]=w[m]
        return (best,gid,W) if full else best
def mesh(m,lo,hi,h,cut,tgt):
    lo,hi=np.array(lo),np.array(hi); n=((hi-lo)/h).astype(int)+1; ax=[lo[i]+np.arange(n[i])*h for i in range(3)]; V=np.empty(n,'f4')
    for x0 in range(0,n[0],24): P=np.stack(np.meshgrid(ax[0][x0:x0+24],ax[1],ax[2],indexing='ij'),-1).astype('f4'); V[x0:x0+24]=np.maximum(m.ev(P),cut(P))
    v,f,_,_=marching_cubes(V,0,spacing=(h,)*3); v=v+lo; f=f[:,::-1] if 0 else f
    if len(f)>tgt: v,f=fast_simplification.simplify(v.astype('f4'),f.astype('i4'),1-tgt/len(f),agg=4)
    return v,f
def build(a):
    name,m,top,bt,ht=a; NK=1.5
    v1,f1=mesh(m,[-.95,-.02,-.4],[.95,NK+.012,.42],.0085,lambda P:P[...,1]-NK,bt); v2,f2=mesh(m,[-m.hw,NK-.02,-m.hz],[m.hw,top,m.hz],.0034,lambda P:NK-.008-P[...,1],ht)
    v=np.concatenate([v1,v2]).astype('f4'); f=np.concatenate([f1,f2+len(v1)]); d,g,W=m.ev(v,True); e=.004; N=np.stack([m.ev(v+np.eye(3,dtype='f4')[i]*e)-m.ev(v-np.eye(3,dtype='f4')[i]*e) for i in range(3)],-1); N/=np.maximum(ln(N)[:,None],1e-6)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); 
    if (np.einsum('ij,ij->i',fn,N[f[:,0]])<0).mean()>.5: f=f[:,::-1]
    ao=np.ones(len(v))
    for s in (.012,.03,.07,.13): ao*=np.clip(.45+.55*m.ev(v+N*s)/s,0,1)
    C=np.stack([m.g[i][0] for i in g])
    if m.eyes:
        X,Y,Z=v[:,0],v[:,1],v[:,2]; fc=(np.array([m.g[i][1] for i in g])==9)&(Y>1.49)&(np.abs(X)<.09); bl=lambda x,y,z,r:np.exp(-((np.abs(X)-x)**2+(Y-y)**2+(Z-z)**2)/r**2)
        red=.30*bl(.043,1.597,.068,.022)+.22*bl(0,1.602,.103,.012)+.22*bl(.079,1.622,-.008,.02); drk=.34*bl(.0312,1.634,.08,.0165)+.12*bl(0,1.55,.075,.02)
        C=np.where(fc[:,None],C*(1-drk[:,None])*np.stack([1+.10*red,1-.42*red,1-.45*red],-1),C)
        if m.stub: C=np.where(fc[:,None],C*(1-(.30*np.clip((1.598-Y)/.02,0,1)*np.clip((Y-1.515)/.02,0,1)*np.clip((Z+.005)/.03,0,1))[:,None]),C)
    C=C*(.3+.7*ao[:,None]); lay=np.array([m.g[i][1] for i in g]); ix=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,ix,1); w/=w.sum(1,keepdims=True)
    if m.eyes:
        ex,ey,ez,ec=m.eyes; ic=hx(ec); av,an,ac,af=[],[],[],[]; nr,na=11,20
        for sd in S:
            b0=len(v)+sum(len(q) for q in av); R=np.array([0,.10,.17,.185,.27,.37,.405,.44,.62,.95,1.35])*1.0; pv=[];pc=[]
            for i,a in enumerate(R):
                for k in range(na):
                    t=k/na*2*np.pi; dv=np.array([np.sin(a)*np.cos(t),np.sin(a)*np.sin(t),np.cos(a)]); yaw=sd*.045; dv=np.array([dv[0]*np.cos(yaw)+dv[2]*np.sin(yaw),dv[1],-dv[0]*np.sin(yaw)+dv[2]*np.cos(yaw)]); pv.append(dv)
                    st=.8+.35*((k*7)%5)/4; c=np.array([.004,.003,.003]) if i<3 else ic*st*.8 if i==3 else ic*st*1.25 if i==4 else ic*st if i==5 else ic*.25 if i==6 else np.array([.42,.37,.34]) if i<9 else np.array([.40,.28,.25]); sh=1-.45*np.clip((dv[1]-.12)/.3,0,1); pc.append(c*sh)
            pv=np.array(pv); av.append(pv*.0158+np.array([sd*ex,ey,ez])); an.append(pv); ac.append(np.array(pc))
            for i in range(nr-1):
                for k in range(na): q=[b0+i*na+k,b0+i*na+(k+1)%na,b0+(i+1)*na+k,b0+(i+1)*na+(k+1)%na]; af+=[[q[0],q[2],q[1]],[q[1],q[2],q[3]]]
        k=sum(len(q) for q in av); v=np.concatenate([v]+av); N=np.concatenate([N]+an); C=np.concatenate([C]+ac); lay=np.concatenate([lay,np.full(k,17)]); ix=np.concatenate([ix,np.tile([4,0,0,0],(k,1))]); w=np.concatenate([w,np.tile([1.,0,0,0],(k,1))]); f=np.concatenate([f,np.array(af)])
    o=[v.astype('<f4').tobytes(),np.concatenate([(N*127).astype('i1'),np.zeros((len(v),1),'i1')],1).tobytes(),np.concatenate([np.sqrt(np.clip(C,0,1))*255,lay[:,None]],1).astype('u1').tobytes(),ix.astype('u1').tobytes(),(w*255).round().astype('u1').tobytes(),f.astype('<u2').tobytes()]
    assert len(v)<65536; print(name,len(v),len(f),flush=True); return name,len(v),len(f),b''.join(o)
S=[-1,1]; bn=lambda b,s:b+('L' if s>0 else 'R')
def sun(k,*fs):
    def f(p):
        d=fs[0](p)
        for g in fs[1:]:
            e=g(p);h=np.clip(.5+.5*(e-d)/k,0,1);d=e*(1-h)+d*h-k*h*(1-h)
        return d
    return f
def nz(q,a,f): return lambda p:q(p)+a*np.sin(p[...,0]*f+p[...,1]*40)*np.sin(p[...,1]*f*.7+p[...,2]*f)
def locks(seed,n,fem=0,f=1.,top=1.0):
    r=np.random.default_rng(seed); o=[]
    for k in range(n):
        u=(k+.5)/n; ph=np.arccos(1-u*(1.12 if fem else 1.02)); th=k*2.39996+r.uniform(-.2,.2); nx,ny,nz_=np.sin(ph)*np.sin(th),np.cos(ph),np.sin(ph)*np.cos(th)
        P=np.array([nx*.079*f,1.681+ny*.102,-.018+nz_*.099])
        if nz_>.30 and P[1]<1.712: continue
        N=np.array([nx,ny,nz_]); D=np.array([.30*np.sign(nx or 1)*abs(nx)+.18,-.65-.5*(1-ny),-.75 if nz_<.45 else .15]) if not fem else np.array([nx*.5+(.10 if nx>0 else -.10),-1.,-.35]); D-=N*(D@N); D/=np.linalg.norm(D)+1e-6; L=r.uniform(.045,.066)*(1.25 if fem else 1); E=P+D*L; c=np.array([0,1.681,-.018]); q=(E-c)/np.array([.079*f,.102,.099]); E=c+(E-c)/np.linalg.norm(q)*r.uniform(1.02,1.075)
        o.append(('head',cap(P,E,.0125*top,.0042)))
    return o
def head(m,skin,hair,fem=0,beard=0,eye='3a2a1c',ears=0,hd=1,old=0,seed=3):
    f=.925 if fem else 1.; EY=1.634; EX=.0312; m.eyes=(EX,EY,.0675,eye)
    side=[]
    for s in S: side+=[ell((s*.037*f,1.605,.046),(.0215,.0185,.0215)),cap((s*.0570*f,1.590,-.004),(s*.0190*f,1.548,.043),.0115,.0110),cap((s*.018,1.6535,.0790),(s*.046*f,1.655,.0610),.0095 if not fem else .0065,.0085 if not fem else .006)]
    base=sun(.026,ell((0,1.681,-.018),(.0765*f,.098,.0965)),ell((0,1.655,.034),(.062*f,.052,.052)),ell((0,1.588,.026),(.0505*f,.062,.052)),ell((0,1.541,.050),(.0225*f if not fem else .0165,.0175,.0215)),cap((0,1.590,.0625),(0,1.568,.0640),.0195,.0190),*side)
    sk=[('head',base),('head',sun(.007,cap((0,1.641,.0835),(0,1.6065,.0985),.0052,.0070 if not fem else .0058),ell((0,1.6030,.0975),(.0080 if not fem else .0068,.0068,.0080)),*[ell((s*.0085,1.6010,.0895),(.0055,.0050,.0078)) for s in S])),('neck',cap((0,1.44,-.02),(0,1.575,-.012),.056 if not fem else .044,.050 if not fem else .040))]+[('head',ell((s*EX,EY,.0675),(.0178,.0172,.0172))) for s in S]
    if not fem: sk+=[('neck',ell((0,1.507,.035),(.011,.013,.012)))]
    ea=[]
    for s in S:
        if ears: ea+=[('head',cap((s*.074*f,1.625,-.006),(s*.112*f,1.688,-.040),.0125,.0026))]
        else: ea+=[('head',sub(ell((s*.0795*f,1.622,-.008),(.0072,.0305,.0185)),ell((s*.0875*f,1.624,-.003),(.0062,.0200,.0110))))]
    slit=[ell((s*EX,EY-.0004,.088),(.0142,.0052 if not fem else .0058,.014)) for s in S]; nost=[ell((s*.0052,1.5965,.0975),(.0024,.0020,.0048)) for s in S]; mo=ell((0,1.5722,.088),(.0235,.0010,.0100))
    cut=un(*slit,*nost,mo); m.add(skin,9,.0085,*[(b,sub(q,cut)) for b,q in sk]); m.add(skin,9,.004,*ea)
    LC={'1':'4a1116'}.get(str(ears),'a06a57' if not fem else 'a8574e'); m.add(LC,9,.004,*[('head',sub(ell((s*.0074,1.5752,.0785),(.0148,.0040,.0088)),mo)) for s in S],('head',sub(ell((0,1.5678,.0780),(.0190,.0050,.0096)),mo)))
    m.add(hair,10,.004,*[('head',cap((s*.0125,1.6585,.0945),(s*.030,1.6632,.0885),.0040,.0044)) for s in S],*[('head',cap((s*.030,1.6632,.0885),(s*.0485*f,1.6570,.0745),.0044,.0026)) for s in S])
    if fem: m.add('1c1210',0,0,*[('head',cap((s*(EX-.013),EY+.0032,.0815),(s*EX,EY+.0068,.0858),.0011,.0013)) for s in S],*[('head',cap((s*EX,EY+.0068,.0858),(s*(EX+.0150),EY+.0030,.0785),.0013,.0010)) for s in S])
    if hd:
        cr=ell((0,1.683,-.020),(.0815*f,.1045,.1015)); face=ell((0,1.600,.115),(.072,.083 if not fem else .090,.088)); hp=[('head',sub(cr,face,pl((0,-1,-.35),-1.590)))]+locks(seed,95 if not fem else 105,fem,f)
        if fem:
            r=np.random.default_rng(seed)
            for k in range(26):
                t=(k/25-.5)*2; a=t*2.05; x,z=np.sin(a)*.080*f,-.020-np.cos(a)*.092; e=r.uniform(-.01,.01); y1=1.40+r.uniform(-.035,.03)-.05*np.cos(a); hp+=[('head',cap((x,1.665,z),(x*1.07+e,1.53,z*1.03-.006),.0165,.0150)),('neck' if abs(t)<.6 else 'head',cap((x*1.07+e,1.53,z*1.03-.006),(x*1.02,y1,z*.98-.022),.0150,.0045))]
            hp+=[('head',cap((s*.012,1.768,.045),(s*.066,1.700,.066),.016,.011)) for s in S]+[('head',cap((s*.066,1.700,.066),(s*.0745,1.610,.034),.011,.0065)) for s in S]
        else: hp+=[('head',cap((s*.073,1.67,.012),(s*.0735,1.612,.013),.0085,.0035)) for s in S]+[('head',cap((-.05+k*.02,1.748-abs(k-2.5)*.004,.062-abs(k-2.5)*.006),(-.030+k*.021,1.728+(k%2)*.006,.083-abs(k-2.6)*.0075),.0125,.0045)) for k in range(6)]
        m.add(hair,10,.0055,*[(b,nz(q,.0011,330)) for b,q in hp])
    if beard:
        r=np.random.default_rng(seed+9); be=[('head',sub(ell((0,1.553,.030),(.0585*f,.043,.0565)),ell((0,1.5710,.10),(.021,.0068,.045)),pl((0,1,.55),1.6225)))]; L=[0,.020,.15][beard]
        for k in range(34 if beard>1 else 26):
            t=(k%17)/16*2-1; a=t*1.35; y0=1.550-(k//17)*.016; x,z=np.sin(a)*.050,.022+np.cos(a)*.056; l=L*(1.15-abs(t)*.75)*r.uniform(.8,1.1); be+=[('head',cap((x,y0,z),(x*(.75 if beard>1 else 1),y0-l-.008,z+.012+(l*.22)),.0115,.0035))]
        be+=[('head',cap((s*.003,1.5815,.0945),(s*.0265,1.5705,.0790),.0048,.0030)) for s in S]
        if beard>1: be+=[('head',cap((s*.018,1.576,.088),(s*.030,1.515,.082),.0060,.0028)) for s in S]
        m.add(hair,10,.006,*[(b,nz(q,.0010,300)) for b,q in be])
def torso(g=0,f=0):
    w=.88 if f else 1; o=[('chest',ell((0,1.30,-.005),(.158*w+g,.17+g,.108+g))),('spine',ell((0,1.10,.0),(.128*w+g,.17+g,.095+g))),('hips',ell((0,.94,0),(.142+(.012 if f else 0)+g,.115+g,.105+g)))]+[('chest',ell((s*.15*w,1.40,-.01),(.065+g,.055+g,.06+g))) for s in S]
    return o+([('chest',ell((s*.062,1.3,.075),(.058+g,.056+g,.05+g))) for s in S] if f else [('chest',ell((s*.07,1.335,.06),(.075+g,.05+g,.045+g))) for s in S])
def arms(g=0,f=0,lo=0,hi=1):
    k=.86 if f else 1; o=[]
    for s in S: o+=[(bn('ua',s),cap((s*.185,1.42,-.01),(s*.46,1.42,-.01),.052*k+g,.041*k+g)),(bn('fa',s),cap((s*.46,1.42,-.01),(s*.54,1.42,-.008),.042*k+g,.043*k+g)),(bn('fa',s),cap((s*.54,1.42,-.008),(s*.70,1.42,0),.043*k+g,.028*k+g))]
    return o
def hnd(g=0):
    o=[]
    for s in S: o+=[(bn('ha',s),ell((s*.765,1.42,.002),(.05+g,.019+g,.04+g)))]+[(bn('ha',s),cap((s*.798,1.418,-.027+i*.0175),(s*(.832-abs(i-1.4)*.004),1.404,-.028+i*.0185),.0092+g,.0083+g)) for i in range(4)]+[(bn('ha',s),cap((s*(.832-abs(i-1.4)*.004),1.404,-.028+i*.0185),(s*(.845-abs(i-1.4)*.006),1.372,-.027+i*.018),.0083+g,.0068+g)) for i in range(4)]+[(bn('ha',s),cap((s*.745,1.415,.034),(s*.795,1.40,.066),.012+g,.009+g))]
    return o
def legs(g=0,f=0):
    o=[]
    for s in S: o+=[(bn('th',s),cap((s*.088,.9,0),(s*.098,.5,.005),.082+g,.052+g)),(bn('sh',s),cap((s*.098,.5,.0),(s*.1,.33,-.012),.05+g,.052+g)),(bn('sh',s),cap((s*.1,.33,-.012),(s*.102,.1,-.01),.05+g,.034+g))]
    return o
def boots(m,c='3a2618',h=.36,g=.012):
    o=[]
    for s in S: o+=[(bn('sh',s),inter(cap((s*.1,.36,-.012),(s*.102,.08,-.012),.055+g,.042+g),yb(0,h))),(bn('ft',s),cap((s*.102,.052,-.02),(s*.108,.045,.115),.048,.042)),(bn('sh',s),inter(cap((s*.1,.36,-.012),(s*.1,.3,-.012),.068+g,.062+g),yb(h-.045,h)))]
    m.add(c,11,.02,*[(b,inter(q,lambda p:.004-p[...,1])) for b,q in o]); return m
def belt(m,y=1.0,c='2e1c12',g=.024,f=0): m.add(c,11,0,('hips',inter(un(*[q for _,q in torso(g,f)]),yb(y-.024,y+.024)))); m.add('b08d4a',8,0,('hips',sub(box((0,y,.118+g*.55),(.03,.028,.01),.006),box((0,y,.12+g),(.016,.015,.05),.002)))); return m
def skirt(y0,y1,r0,r1,bones=('hips','thL','thR'),th=.012,fz=.75,wave=.01,open=0):
    def f(p):
        t=np.clip((y0-p[...,1])/(y0-y1),0,1);a=np.arctan2(p[...,0],p[...,2]);R=r0+(r1-r0)*t+wave*t*np.sin(a*9)+wave*.5*t*np.sin(a*17+1); d=(np.abs(np.hypot(p[...,0],p[...,2]/fz)-R)-th)*.8
        d=np.maximum(d,np.maximum(y1+wave*np.sin(a*5)-p[...,1],p[...,1]-y0)); 
        if open: d=np.maximum(d,.035*open*t+.004-np.where(p[...,2]>0,np.abs(p[...,0]),9))
        return d
    return [(bones[0],f)]+[(b,(lambda s:lambda p:f(p)+np.maximum(0,.1-s*p[...,0])*.25+np.maximum(0,p[...,1]-y0+.12)*.6)(1 if b[-1]=='L' else -1)) for b in bones[1:]]
def sleeve(r,x0=.44,x1=.7,g=.0):
    return [(bn('fa',s),shell(cap((s*x0,1.42,-.01),(s*x1,1.405,-.005),.05,r),.008) if 0 else sub(inter(cap((s*x0,1.42,-.01),(s*x1,1.40,-.008),.052,r),pl((s,0,0),x1)),cap((s*(x0+.1),1.42,-.01),(s*(x1+.06),1.40,-.008),.03,r-.006))) for s in S]
def cape(c,r=.012,w=.2,y1=.32):
    def f(p):
        t=np.clip((1.46-p[...,1])/1.1,0,1); z=-.115-.10*t-.02*t*np.cos(p[...,0]*34)+.55*p[...,0]**2; return np.maximum((np.abs(p[...,2]-z)-r)*.7,np.maximum(np.abs(p[...,0])-w-.09*t,np.maximum(y1+.012*np.sin(p[...,0]*50)-p[...,1],p[...,1]-1.47)))
    return [('chest',f),('spine',lambda p:f(p)+np.maximum(0,p[...,1]-1.15)*.3),('hips',lambda p:f(p)+np.maximum(0,p[...,1]-.95)*.3)]
def player(f,demon):
    m=M(); sk=('c08a6c' if not f else 'c9977d') if not demon else ('7d2c2c' if not f else '8a3a3a'); head(m,sk,('5c2a16' if f else '33221a') if not demon else ('1a1216' if f else '17100f'),f,0,('4d6a4a' if f else '4a3524') if not demon else 'e08a1e',demon,seed=5+f+demon*2); m.stub=0 if f else 1; m.add(sk,9,.012,*hnd()); c=('3d5a4a' if f else '39495e') if not demon else '2b2430'
    m.add('cfc3a8' if not demon else '4b4048',12,.03,*torso(.008,f),*arms(.012,f)); m.add(c,12,.03,*[(b,inter(q,yb(.7,1.43),lambda p:.02-np.where(p[...,1]>1.3,np.abs(p[...,0])*3+ (1.44-p[...,1])*0,9))) for b,q in torso(.02,f)],*[(b,q) for b,q in skirt(1.02,.68,.152,.2,open=1)]); m.add('4c3a2a',12,.03,*legs(.006,f)); boots(m); belt(m,1.02,f=f)
    m.add('4a2f1c',11,.0,*[(bn('fa',s),inter(cap((s*.5,1.42,-.008),(s*.7,1.42,0),.055,.04),pl((-s,0,0),-.53),pl((s,0,0),.69))) for s in S],('chest',inter(un(*[q for _,q in torso(.03,f)]),lambda p:np.abs(p[...,1]-1.24-p[...,0]*1.1)-.017)))
    if demon:
        for s in S:
            pt=[(s*.045,1.735,.04),(s*.085,1.79,.03),(s*.118,1.84,-.01),(s*.125,1.89,-.06),(s*.105,1.93,-.10)]; m.add('201a1c',1,.012,*[('head',(lambda q:lambda p:q(p)+.0015*np.sin(p[...,1]*420))(cap(pt[i],pt[i+1],.022-i*.005,.017-i*.005))) for i in range(4)])
    return m
def dark(m,c=(0,1.665,-.005),r=(.078,.098,.080)): m.add('040405',0,0,('head',ell(c,r)))
def knight():
    m=M(); m.hw=.24; m.hz=.24; dark(m,(0,1.665,-.008),(.086,.108,.098)); m.add('4a4f57',13,.03,*torso(.010),*arms(.010),*legs(.006),('neck',cap((0,1.42,-.012),(0,1.55,-.012),.070,.060)),*skirt(1.0,.66,.148,.19)); P=[]
    m.add('7d8794',8,.010,*[(b,inter(q,yb(1.05,1.445))) for b,q in torso(.027)],*[('chest',cap((0,1.41,.103),(0,1.10,.112),.011))],*[('spine',inter(un(*[q for _,q in torso(.034+.004*k)]),yb(1.055-.028*k,1.092-.028*k))) for k in range(3)])
    for s in S:
        P+=[(bn('ua',s),inter(sub(ell((s*(.205+.044*k),1.452-.026*k,-.01),(.088-.004*k,.068,.094-.005*k)),ell((s*(.205+.044*k),1.436-.026*k,-.01),(.082-.004*k,.060,.087-.005*k))),lambda p,k=k:1.408-.022*k-p[...,1])) for k in range(4)]
        P+=[(bn('fa',s),cap((s*.505,1.42,-.008),(s*.690,1.42,0),.054,.040)),(bn('fa',s),cap((s*.655,1.42,0),(s*.700,1.42,0),.043,.054)),(bn('ua',s),ell((s*.462,1.42,-.022),(.046,.053,.053))),(bn('ha',s),ell((s*.752,1.424,.002),(.040,.024,.043))),(bn('sh',s),cap((s*.1,.44,.004),(s*.102,.12,-.004),.060,.047)),(bn('sh',s),cap((s*.099,.42,.052),(s*.102,.14,.036),.010)),(bn('sh',s),ell((s*.098,.500,.024),(.055,.060,.050))),(bn('th',s),cap((s*.092,.84,.012),(s*.097,.575,.012),.092,.064)),(bn('ft',s),cap((s*.102,.054,-.02),(s*.107,.040,.13),.050,.030)),(bn('th',s),sub(ell((s*.105,.90,.045),(.085,.12,.095)),ell((s*.105,.90,.030),(.080,.13,.092))))]
        P+=[(bn('ha',s),cap((s*.785,1.418,-.026+i*.0175),(s*.826,1.402,-.027+i*.0185),.0118,.0108)) for i in range(4)]+[(bn('ha',s),cap((s*.826,1.402,-.027+i*.0185),(s*.836,1.368,-.026+i*.018),.0108,.0092)) for i in range(4)]
    m.add('87919e',8,.004,*P); m.add('a88440',8,0,('chest',inter(un(*[q for _,q in torso(.033)]),yb(1.432,1.449))),*[(bn('fa',s),tor((s*.700,1.42,0),.0535,.0045,0)) for s in S],*[(bn('ua',s),inter(tor((s*.337,1.374,-.01),.078,.0050,0),lambda p:1.33-p[...,1])) for s in S])
    top=ell((0,1.690,-.014),(.0985,.112,.116)); low=ell((0,1.635,.006),(.092,.125,.106)); sh=un(top,low); slit=un(*[box((s*.036,1.660,.11),(.027,.0052,.06),.002,[[np.cos(s*.16),0,np.sin(s*.16)],[0,1,0],[-np.sin(s*.16),0,np.cos(s*.16)]]) for s in S]); ho=un(*[cap((s*(.018+.013*(k%4)),1.612-.016*(k//4),.05),(s*(.022+.016*(k%4)),1.612-.016*(k//4),.15),.0034) for s in S for k in range(12)])
    m.add('8a94a1',8,.006,('head',sub(sun(.02,top,low,cap((0,1.655,.098),(0,1.575,.112),.012,.010)),ell((0,1.665,-.008),(.086,.112,.098)),slit,ho,pl((0,1,-.12),1.535))),('neck',sub(cap((0,1.545,0),(0,1.47,-.008),.088,.112),cap((0,1.60,0),(0,1.40,-.008),.080,.100),lambda p:1.462-p[...,1]))); m.add('a88440',8,0,('head',cap((0,1.780,.066),(0,1.662,.114),.0055)),('head',inter(shell(grow(sh,.003),.0032),lambda p:np.abs(p[...,1]-1.684+.10*np.maximum(p[...,2],0))-.0055)))
    r=np.random.default_rng(4); pr=[]
    for k in range(30):
        t=k/29; a0=np.array([r.uniform(-.006,.006),1.800+.018*np.sin(t*3.1),.045-.115*t]); l=.10+.15*t; b1=a0+np.array([r.uniform(-.02,.02),.055-.03*t,-.055-.04*t]); c1=b1+np.array([r.uniform(-.012,.012),-l*.75,-.05-.02*t]); pr+=[('head',cap(a0,b1,.011,.013)),('head',cap(b1,c1,.013,.004))]
    m.add('6e1a24',10,.010,*[(b,nz(q,.0012,260)) for b,q in pr]); m.add('8a94a1',8,0,('head',cap((0,1.795,.045),(0,1.785,-.075),.010)))
    tb=lambda p:np.maximum(np.abs(np.min([q(p) for _,q in torso(.045)]+[skirt(1.02,.50,.172,.232,wave=.006)[0][1](p)],0))-.004,np.maximum(np.abs(p[...,0])-.098-.02*np.clip(1.0-p[...,1],0,1),np.maximum(.52+.12*np.abs(p[...,0])-p[...,1],p[...,1]-1.385)))
    m.add('571822',12,0,*[(b,(lambda y:lambda p:tb(p)+np.abs(p[...,1]-y)*.02)(y)) for b,y in (('chest',1.3),('spine',1.1),('hips',.8))]); em=lambda p:np.minimum(np.abs(np.hypot(p[...,0],p[...,1]-1.27)-.042)-.0045,np.minimum(np.maximum(np.abs(p[...,0])-.0045,np.abs(p[...,1]-1.27)-.066),np.maximum(np.abs(p[...,1]-1.27)-.0045,np.abs(p[...,0])-.066)))
    m.add('b8954c',14,0,('chest',lambda p:np.maximum(np.maximum(tb(p)-.0030,em(p)),-p[...,2]))); belt(m,1.02,g=.050); m.add('571822',12,.02,*cape(0,w=.21,y1=.14),*[('chest',ell((s*.13,1.462,-.055),(.075,.026,.055))) for s in S]); return m
def mage(v=0):
    m=M(); m.hw=.24; m.hz=.24; C=['262b47','3b1f4e','5a4a34'][v]; HC=['1f2440','2a1438','4a3a28'][v]; EC=['9fd8ff','d58aff','241a12'][v]; GC=['9a7f3e','b9b4c8','6e5230'][v]; PC=['3b4470','5a2f7a','6d5a3e'][v]; JC=['57b8e8','c060ff','8a6a3a'][v]; BC=['c9c5bb','e6dff0','6b4a2e'][v]; m.eyes=None; dark(m,(0,1.652,-.012),(.092,.118,.092)); m.add(EC,15 if v<2 else 0,0,*[('head',ell((s*.030,1.648,.0790),(.0100,.0042,.0050))) for s in S]); m.add('b08a72',9,.02,*hnd()); m.add(C,12,.04,*torso(.024),*arms(.017),*skirt(1.08,.02,.150,.300,th=.014,wave=.024),*[('chest',ell((s*.16,1.425,-.01),(.075,.050,.075))) for s in S]); m.add(C,12,.0,*sleeve(.108,.42,.72))
    r=np.random.default_rng(7); be=[]
    for k in range(46):
        t=(k%23)/22*2-1; a=t*1.15; x,z=np.sin(a)*.052,.030+np.cos(a)*.052; y0=1.590-(k//23)*.014; l=.30*(1.05-abs(t)**1.6*.62)*r.uniform(.86,1.06); mid=np.array([x*.9,y0-l*.45,z+.050]); be+=[('head',cap((x,y0,z),mid,.0125,.0120)),('head' if l<.2 else 'neck',cap(mid,(x*.35+r.uniform(-.006,.006),y0-l,z+.060),.0120,.0030))]
    m.add(BC,10,.007,*[(b,nz(q,.0012,280)) for b,q in be],*[('head',cap((s*.004,1.606,.092),(s*.040,1.560,.088),.0085,.0035)) for s in S])
    ho=sun(.03,ell((0,1.668,-.028),(.120,.140,.132)),ell((0,1.60,.0),(.112,.110,.120))); op=ell((0,1.632,.150),(.074,.108,.120)); m.add(HC,12,.02,('head',sub(shell(ho,.007),op)),('chest',shell(inter(ell((0,1.415,-.012),(.232,.125,.162)),yb(1.315,1.56)),.008)),('head',cap((0,1.735,-.13),(0,1.60,-.235),.050,.010))); m.add(GC,14,0,('head',inter(shell(ho,.0095),lambda p:np.abs(op(p)-.006)-.0052)),('chest',inter(shell(ell((0,1.415,-.012),(.232,.125,.162)),.0095),lambda p:np.abs(p[...,1]-1.324)-.007)),*[(bn('fa',s),inter(sub(cap((s*.42,1.42,-.01),(s*.72,1.40,-.008),.055,.112),cap((s*.52,1.42,-.01),(s*.78,1.40,-.008),.03,.100)),pl((-s,0,0),-.692),pl((s,0,0),.724))) for s in S])
    fr=skirt(1.09,.02,.156,.306,th=.017,wave=.024)[0][1]; m.add(PC,12,0,('hips',lambda p:np.maximum(np.maximum(fr(p),np.abs(p[...,0])-.050-.045*np.clip(1.05-p[...,1],0,1)),-p[...,2]))); m.add(GC,14,0,('hips',lambda p:np.maximum(np.maximum(fr(p)-.002,np.abs(np.abs(p[...,0])-.054-.045*np.clip(1.05-p[...,1],0,1))-.0065),-p[...,2])),('hips',inter(un(*[q for _,q in torso(.038)]),yb(.985,1.040)))); m.add(JC,15 if v<2 else 8,0,('chest',ell((0,1.318,.160),(.016,.022,.010)))); m.add(GC,8,0,('chest',tor((0,1.318,.156),.022,.004,2))); boots(m); return m
def warden():
    m=M(); m.hw=.24; m.hz=.30; m.add('2a211a',11,.02,*hnd(.004)); m.add('3f382d',12,.04,*torso(.022),*arms(.020),*skirt(1.05,.20,.156,.262,open=1,wave=.022),*[('chest',ell((s*.155,1.425,-.01),(.078,.052,.078))) for s in S]); m.add('241d17',12,.03,*legs(.010),*cape(0,w=.23,y1=.10),('chest',shell(inter(ell((0,1.425,-.015),(.236,.128,.165)),yb(1.285,1.55)),.010)),('neck',tor((0,1.505,-.006),.074,.032)),('neck',tor((0,1.468,-.008),.092,.034)))
    fa=sun(.018,ell((0,1.655,-.014),(.080,.100,.096)),ell((0,1.590,.025),(.056,.055,.060))); bk=sun(.012,cap((0,1.615,.070),(0,1.590,.165),.036,.022),cap((0,1.590,.165),(0,1.545,.248),.022,.004)); m.add('4a3a2a',11,.012,('head',fa),('head',bk)); m.add('8a6c38',8,0,*[('head',tor((s*.034,1.655,.078),.0205,.0052,2)) for s in S],*[('head',ell((s*.0215,1.600-.004*k,.105+.022*k),(.0036,.0036,.0036))) for s in S for k in range(4)]); m.add('ffb545',15,0,*[('head',ell((s*.034,1.655,.0775),(.0165,.0165,.0050))) for s in S]); m.add('2c2118',11,0,('head',inter(shell(grow(fa,.003),.0035),lambda p:np.abs(p[...,1]-1.655)-.010,lambda p:p[...,2]-.055)))
    boots(m,h=.42); belt(m,1.03,g=.036); hat=lambda p:np.maximum(np.abs(p[...,1]-1.722-.30*(p[...,0]**2)+.10*np.maximum(p[...,2],0)-.02)-.0062,np.hypot(p[...,0],p[...,2]+.01)-.212)*.8
    m.add('1f1813',11,.015,('head',hat),('head',cap((0,1.745,-.012),(.004,1.840,-.026),.092,.074))); m.add('6e2a22',12,0,('head',tor((0,1.748,-.012),.095,.0085))); return m
def sailor():
    m=M(); m.hw=.26; m.hz=.26; dark(m,(0,1.655,-.012),(.080,.104,.090)); m.add('c9a07f',9,.012,*hnd(.002)); m.add('24384a',12,.04,*torso(.024),*arms(.021),*skirt(1.05,.42,.156,.250,open=1,wave=.018)); m.add('4a4136',12,.03,*legs(.012)); boots(m,'2a1c12',h=.46)
    fa=sun(.018,ell((0,1.655,-.014),(.078,.100,.094)),ell((0,1.588,.026),(.054,.055,.060))); m.add('b98a6a',9,.01,('head',inter(fa,yb(1.615,1.70)))); m.add('a8332a',12,.012,('head',inter(grow(fa,.007),yb(1.48,1.622))),('neck',tor((0,1.505,-.006),.074,.034)),('neck',tor((0,1.468,-.008),.094,.034)),('chest',cap((.03,1.46,.10),(.07,1.27,.135),.030,.018)))
    m.add('0c0a0a',0,0,*[('head',ell((s*.031,1.640,.074),(.015,.0055,.008))) for s in S]); m.add('f2efe6',15,0,*[('head',ell((s*.031,1.640,.0800),(.0052,.0036,.004))) for s in S])
    hat=lambda p:np.maximum(np.abs(p[...,1]-1.705-.055*np.clip(np.cos(np.arctan2(p[...,0],p[...,2])*3+np.pi)*1.2,0,1)*np.clip(np.hypot(p[...,0],p[...,2])/.17,0,1)**2)-.007-.012*np.clip(np.cos(np.arctan2(p[...,0],p[...,2])*3+np.pi),0,1),np.hypot(p[...,0],p[...,2]+.005)-.170)*.7
    m.add('1d2733',11,.012,('head',hat),('head',inter(ell((0,1.715,-.010),(.092,.085,.104)),lambda p:1.70-p[...,1]))); m.add('c99a3e',14,0,('head',tor((0,1.722,-.010),.094,.0065)))
    m.add('c99a3e',8,0,*[('chest',ell((s*.045,1.36-k*.075,.135-.004*k),(.010,.010,.006))) for s in S for k in range(4)]); belt(m,1.03,g=.038); m.add('c99a3e',14,0,*[(bn('fa',s),tor((s*.655,1.42,0),.052,.007,0)) for s in S]); m.add('24384a',12,0,('chest',shell(inter(ell((0,1.44,-.02),(.205,.10,.145)),yb(1.36,1.53)),.009))); return m
def smith():
    m=M(); m.hw=.24; m.hz=.24; sk='8a5a40'; dark(m,(0,1.660,-.006),(.074,.096,.086)); m.add(sk,9,.022,*[(b,grow(q,.014)) for b,q in arms(.010)],*hnd(.005),('neck',cap((0,1.42,-.012),(0,1.56,-.012),.070,.060)),('head',ell((0,1.672,-.018),(.079,.101,.097)))); m.add('6b5a44',12,.03,*torso(.022),*[('chest',ell((s*.16,1.425,-.01),(.082,.060,.080))) for s in S],*legs(.014)); boots(m,'241810',h=.40)
    ap=lambda p:np.maximum(np.abs(np.min([q(p) for _,q in torso(.036)]+[skirt(1.02,.45,.165,.225,wave=.006)[0][1](p)],0))-.006,np.maximum(np.maximum(np.abs(p[...,0])-.115-.06*np.clip(1.2-p[...,1],0,1),-p[...,2]),np.maximum(.45-p[...,1],p[...,1]-1.40)))
    m.add('3a2517',11,0,*[(b,(lambda y:lambda p:ap(p)+np.abs(p[...,1]-y)*.02)(y)) for b,y in (('chest',1.3),('spine',1.1),('hips',.8))],*[('chest',cap((s*.09,1.39,.12),(s*.10,1.475,-.02),.013)) for s in S],*[(bn('fa',s),inter(cap((s*.5,1.42,-.008),(s*.7,1.42,0),.062,.048),pl((-s,0,0),-.53),pl((s,0,0),.70))) for s in S]); belt(m,1.03,g=.048)
    fm=sun(.02,ell((0,1.640,.012),(.081,.094,.092)),ell((0,1.575,.035),(.054,.046,.058))); sl=un(*[box((s*.034,1.652,.10),(.021,.0070,.06),.002) for s in S]); gr=un(*[box((s*(.006+.013*k),1.585,.10),(.0026,.020,.06),.001) for s in S for k in range(3)])
    m.add('5a5f68',8,.005,('head',sub(inter(shell(fm,.006),lambda p:.012-p[...,2]),sl,gr)),('head',sub(cap((0,1.735,.062),(0,1.615,.106),.007),sl))); m.add('ff9a3a',15,0,*[('head',ell((s*.034,1.652,.070),(.011,.0042,.005))) for s in S]); m.add('a07a3c',8,0,*[('head',ell((s*.070,1.61+.045*k,.055-.006*k),(.0055,.0055,.0055))) for s in S for k in range(3)]); m.add('2a1a10',11,0,('head',inter(shell(grow(ell((0,1.672,-.018),(.079,.101,.097)),.003),.004),lambda p:np.abs(p[...,1]-1.665)-.011,lambda p:p[...,2]-.03)))
    return m
F={1:[(.735,1.42),(.768,1.416),(.803,1.405),(.835,1.385)],-1:[(.735,1.42),(.77,1.423),(.79,1.402),(.772,1.383)]}
def skel(war):
    m=M(); C='b9a98a'; bs=[]; sk=[('head',ell((0,1.685,-.02),(.076,.082,.097))),('head',ell((0,1.625,.045),(.054,.045,.045))),*[('head',cap((s*.066,1.628,.015),(s*.042,1.612,.07),.0125,.013)) for s in S],*[('head',cap((s*.012,1.655,.082),(s*.052,1.66,.066),.012)) for s in S],('head',ell((0,1.59,.06),(.034,.022,.03)))]
    so=un(*[ell((s*.031,1.63,.088),(.0215,.02,.036)) for s in S],ell((0,1.604,.1),(.0095,.016,.022)),*[ell((s*.068,1.60,.02),(.018,.022,.03)) for s in S]); m.add(C,16,.016,*[(b,sub(q,so)) for b,q in sk])
    jw=[('head',cap((s*.058,1.6,.0),(s*.052,1.555,.012),.0095,.01)) for s in S]+[('head',cap((s*.052,1.555,.012),(s*.022,1.532,.072),.011,.011)) for s in S]+[('head',cap((-.022,1.534,.074),(.022,1.534,.074),.013))]; m.add(C,16,.01,*jw); tt=[]
    for y,r in ((1.574,.0062),(1.556,.0058)): tt+=[('head',ell((np.sin(a)*.031,y,.048+np.cos(a)*.036),(.0048,.0095,.0052))) for a in np.linspace(-1.05,1.05,8)]
    m.add('d8cdb0',16,0,*tt); m.add('0d0a08',0,0,*[('head',ell((s*.031,1.63,.052),(.019,.018,.012))) for s in S]); m.add('ff9a2e' if war else '7fe8ff',15,0,*[('head',ell((s*.031,1.63,.0655),(.0062,.0062,.0062))) for s in S])
    v=[(('neck' if y>1.46 else 'chest' if y>1.2 else 'spine' if y>1.02 else 'hips'),un(ell((0,y,-.055+.03*np.sin((y-.95)*5)),(.021,.0165,.02)),cap((0,y,-.07+.03*np.sin((y-.95)*5)),(0,y-.015,-.1+.03*np.sin((y-.95)*5)),.007,.004))) for y in np.arange(.97,1.58,.038)]; m.add(C,16,.006,*v)
    rc=ell((0,1.29,-.005),(.138,.185,.1)); rib=lambda p:np.maximum(np.abs(rc(p))-.0085,np.maximum(np.abs(np.mod(p[...,1]+p[...,2]*.35+.012,.043)-.0215)-.0085,np.maximum(1.135+np.maximum(0,p[...,2])*.9-np.abs(p[...,0])*.35-p[...,1],p[...,1]-1.45)))*.8
    m.add(C,16,.008,('chest',rib),('chest',cap((0,1.41,.085),(0,1.25,.098),.013,.01)),*[('chest',cap((s*.02,1.435,.07),(s*.17,1.45,-.01),.0095,.0105)) for s in S],*[('chest',sub(ell((s*.105,1.35,-.095),(.05,.075,.012)),ell((s*.105,1.35,-.11),(.03,.05,.01)))) for s in S])
    m.add(C,16,.014,*[('hips',sub(ell((s*.075,.965,-.012),(.068,.062,.052)),ell((s*.07,.985,.045),(.05,.055,.045)))) for s in S],('hips',cap((-.05,.905,.03),(.05,.905,.03),.013)),('hips',ell((0,.955,-.05),(.035,.05,.02))))
    lm=lambda b,a,c,r:[(b,cap(a,c,r)),(b,ell(a,(r*1.75,)*3)),(b,ell(c,(r*1.7,)*3))]; o=[]
    for s in S:
        o+=lm(bn('ua',s),(s*.185,1.42,-.01),(s*.452,1.42,-.01),.0125); o+=lm(bn('fa',s),(s*.468,1.432,-.01),(s*.69,1.428,0),.0085)+[(bn('fa',s),cap((s*.47,1.408,-.012),(s*.69,1.412,0),.0075))]; o+=[(bn('ha',s),ell((s*.722,1.42,.0),(.022,.012,.026)))]+[(bn('ha',s),cap((s*F[s][j][0],F[s][j][1],-.024+i*.016),(s*F[s][j+1][0],F[s][j+1][1],-.025+i*.0168),.0054,.0062)) for i in range(4) for j in range(3)]+[(bn('ha',s),cap((s*.73,1.415,.026),(s*.785,1.402,.062),.0062))]
        o+=[(bn('th',s),cap((s*.075,.915,0),(s*.105,.89,0),.013))]+lm(bn('th',s),(s*.105,.885,0),(s*.098,.512,.005),.0155); o+=lm(bn('sh',s),(s*.095,.485,.005),(s*.1,.1,-.012),.0135)+[(bn('sh',s),cap((s*.118,.475,-.008),(s*.12,.1,-.016),.0068)),(bn('th',s),ell((s*.098,.5,.034),(.02,.022,.012)))]; o+=[(bn('ft',s),ell((s*.102,.045,-.04),(.02,.026,.032)))]+[(bn('ft',s),cap((s*(.09+i*.012),.045,-.01),(s*(.078+i*.021),.014,.125-i*.007),.0085,.007)) for i in range(4)]
    m.add(C,16,.006,*o); RG='3d3027'; m.add(RG,12,0,*skirt(.985,.58,.125,.17,wave=.03,th=.007,open=1)); m.add('2e1c12',11,0,('hips',shell(inter(ell((0,.985,-.01),(.135,.09,.1)),yb(.965,1.0)),.01)))
    if war:
        he=ell((0,1.69,-.012),(.095,.105,.115)); m.add('6d675f',8,.004,('head',sub(shell(inter(he,yb(1.6,1.9)),.004),box((0,1.61,.12),(.05,.045,.08),.015))),('head',cap((0,1.70,.105),(0,1.6,.116),.0075,.006)),('head',inter(shell(grow(he,.006),.005),yb(1.665,1.69)))); m.add('b9a98a',16,.01,*[('head',cap(a,b,r,q)) for s in S for a,b,r,q in (((s*.09,1.72,0),(s*.15,1.75,0),.02,.016),((s*.15,1.75,0),(s*.185,1.82,.02),.016,.004))])
        m.add('5f594f',8,0,*[(bn('ua',s),sub(ell((s*(.215+.04*i),1.45-.018*i,-.01),(.08,.055,.085)),ell((s*(.215+.04*i),1.432-.018*i,-.01),(.074,.048,.078)))) for s in S for i in range(2)],('chest',shell(inter(ell((0,1.3,0),(.165,.2,.125)),lambda p:np.abs(p[...,0]*.7+p[...,1]-1.3)-.05),.006)),*[(bn('sh',s),sub(cap((s*.1,.44,.0),(s*.102,.15,-.005),.05,.04),cap((s*.1,.46,-.005),(s*.102,.12,-.01),.043,.033),pl((0,0,-1),.02) if 0 else pl((0,0,1),-.02) if 0 else lambda p:np.full(p.shape[:-1],-9.))) for s in S]); m.add('4a1218',12,0,*cape(0,w=.16,y1=.55))
    else: m.add('4a3a2c',12,0,('chest',shell(inter(ell((0,1.44,-.005),(.2,.07,.13)),lambda p:1.4+.02*np.sin(p[...,0]*60)-p[...,1]),.007)))
    return m
if __name__=='__main__':
    pass
    J=[('m0',player(0,0),1.86,4600,11000),('f0',player(1,0),1.86,4600,12000),('m1',player(0,1),2.0,4600,11500),('f1',player(1,1),2.0,4600,12500),('knight',knight(),1.92,9500,9500),('mage',mage(),1.86,7000,9000),('warden',warden(),1.94,7000,7500),('sailor',sailor(),1.86,7000,8000),('smith',smith(),1.84,7000,8500),('ench',mage(1),1.86,7000,8500),('vil',mage(2),1.86,6000,6500),('sk0',skel(0),1.96,8500,3000),('sk1',skel(1),1.96,9000,3600)]
    if len(sys.argv)>1: J=[j for j in J if j[0] in sys.argv[1:]]
    import os
    pid=os.fork(); mine=J[pid>0::2]
    for j in mine:
        n,v,f,b=build(j); open('out/p_%s.bin'%n,'wb').write(b); json.dump({'v':v,'f':f},open('out/p_%s.json'%n,'w'))
    if pid: os.waitpid(pid,0)
    else: os._exit(0)
