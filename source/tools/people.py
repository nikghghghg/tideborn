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
    def __init__(s): s.g=[]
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
    name,m,top,bt,ht=a; NK=1.47
    v1,f1=mesh(m,[-.95,-.02,-.4],[.95,NK+.012,.42],.0085,lambda P:P[...,1]-NK,bt); v2,f2=mesh(m,[-.36,NK-.02,-.34],[.36,top,.36],.0048,lambda P:NK-.008-P[...,1],ht)
    v=np.concatenate([v1,v2]).astype('f4'); f=np.concatenate([f1,f2+len(v1)]); d,g,W=m.ev(v,True); e=.004; N=np.stack([m.ev(v+np.eye(3,dtype='f4')[i]*e)-m.ev(v-np.eye(3,dtype='f4')[i]*e) for i in range(3)],-1); N/=np.maximum(ln(N)[:,None],1e-6)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); 
    if (np.einsum('ij,ij->i',fn,N[f[:,0]])<0).mean()>.5: f=f[:,::-1]
    ao=np.ones(len(v))
    for s in (.012,.03,.07,.13): ao*=np.clip(.45+.55*m.ev(v+N*s)/s,0,1)
    C=np.stack([m.g[i][0] for i in g])*(.3+.7*ao[:,None]); lay=np.array([m.g[i][1] for i in g]); ix=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,ix,1); w/=w.sum(1,keepdims=True)
    o=[v.astype('<f4').tobytes(),np.concatenate([(N*127).astype('i1'),np.zeros((len(v),1),'i1')],1).tobytes(),np.concatenate([np.sqrt(np.clip(C,0,1))*255,lay[:,None]],1).astype('u1').tobytes(),ix.astype('u1').tobytes(),(w*255).round().astype('u1').tobytes(),f.astype('<u2').tobytes()]
    print(name,len(v),len(f),flush=True); return name,len(v),len(f),b''.join(o)
S=[-1,1]; bn=lambda b,s:b+('L' if s>0 else 'R')
def head(m,skin,hair,fem=0,beard=0,eye='3a2a1c',ears=0,hd=1):
    f=.93 if fem else 1; sk=[('head',ell((0,1.668,-.012),(.076*f,.1,.097))),('head',ell((0,1.60,.022),(.061*f,.085,.068))),('head',ell((0,1.545,.045),(.036*f,.026,.036))),('head',cap((0,1.632,.092),(0,1.6,.112),.0075,.0125 if not fem else .010)),('neck',cap((0,1.44,-.015),(0,1.57,-.005),.056 if not fem else .046,.05 if not fem else .042))]
    for s in S: sk+=[('head',ell((s*.041,1.592,.058),(.024,.022,.026))),('head',cap((s*.014,1.65,.092),(s*.05,1.652,.072),.0105 if not fem else .007)),('head',cap((s*.072*f,1.555,.0),(s*.03,1.538,.05),.016,.014)),('head',ell((s*.079*f,1.612,-.008),(.009,.03,.018)))]
    if ears: sk+=[('head',cap((s*.08,1.62,-.01),(s*.12,1.675,-.045),.013,.003)) for s in S]
    sock=un(*[ell((s*.032,1.628,.098),(.019,.0125,.02)) for s in S],ell((0,1.5655,.098),(.02,.0022,.012))); m.add(skin,9,.022,*[(b,sub(q,sock)) for b,q in sk])
    m.add('8d4a3c' if not ears else '4a0f16',9,.008,('head',ell((0,1.5705,.0825),(.021,.0058,.009))),('head',ell((0,1.5605,.0815),(.018,.0065,.009)))); m.add('b9ae9c',0,0,*[('head',ell((s*.032,1.628,.073),(.0155,.0155,.0155))) for s in S]); m.add(eye,0,0,*[('head',ell((s*.0315,1.628,.0835),(.0085,.0085,.006))) for s in S])
    m.add(hair,10,.006,*[('head',cap((s*.016,1.6545,.1015),(s*.052,1.659,.0785),.0042,.0028)) for s in S])
    if hd:
        cr=ell((0,1.676,-.02),(.086*f,.108,.103)); face=ell((0,1.60,.115),(.074,.075 if fem else .068,.085)); hp=[('head',sub(cr,face)),('head',cap((-.045,1.745,.055),(.05,1.755,.045),.022,.018))]
        if fem: hp+=[('head',cap((0,1.66,-.08),(0,1.5,-.085),.066,.05)),('chest',cap((0,1.5,-.085),(.01,1.27,-.125),.05,.02))]+[('head',cap((s*.077,1.69,.03),(s*.082,1.5,.028),.02,.011)) for s in S]
        else: hp+=[('head',cap((s*.075,1.67,.01),(s*.075,1.6,.012),.013,.007)) for s in S]
        m.add(hair,10,.02,*[(b,(lambda q:lambda p:q(p)+.0028*np.sin(p[...,0]*260+p[...,1]*40)*np.sin(p[...,1]*30))(q)) for b,q in hp])
    if beard:
        L=[0,.045,.2][beard]; be=[('head',sub(ell((0,1.552,.035),(.066,.05,.066)),ell((0,1.566,.11),(.027,.011,.04)),pl((0,1,.4),1.606)))]; 
        if beard>1: be+=[('head',cap((0,1.53,.07),(0,1.36,.125),.042,.012))]
        m.add(hair,10,.02,*[(b,(lambda q:lambda p:q(p)+.003*np.sin(p[...,0]*300+p[...,1]*50))(q)) for b,q in be],*[('head',cap((s*.004,1.584,.106),(s*.036,1.568,.084),.0085,.005)) for s in S])
def torso(g=0,f=0):
    w=.88 if f else 1; o=[('chest',ell((0,1.30,-.005),(.158*w+g,.17+g,.108+g))),('spine',ell((0,1.10,.0),(.128*w+g,.17+g,.095+g))),('hips',ell((0,.94,0),(.142+(.012 if f else 0)+g,.115+g,.105+g)))]+[('chest',ell((s*.15*w,1.40,-.01),(.065+g,.055+g,.06+g))) for s in S]
    return o+([('chest',ell((s*.062,1.3,.075),(.058+g,.056+g,.05+g))) for s in S] if f else [('chest',ell((s*.07,1.335,.06),(.075+g,.05+g,.045+g))) for s in S])
def arms(g=0,f=0,lo=0,hi=1):
    k=.86 if f else 1; o=[]
    for s in S: o+=[(bn('ua',s),cap((s*.185,1.42,-.01),(s*.46,1.42,-.01),.052*k+g,.041*k+g)),(bn('fa',s),cap((s*.46,1.42,-.01),(s*.54,1.42,-.008),.042*k+g,.043*k+g)),(bn('fa',s),cap((s*.54,1.42,-.008),(s*.70,1.42,0),.043*k+g,.028*k+g))]
    return o
def hnd(g=0):
    o=[]
    for s in S: o+=[(bn('ha',s),ell((s*.765,1.42,.002),(.05+g,.019+g,.04+g)))]+[(bn('ha',s),cap((s*.8,1.418,-.026+i*.0175),(s*(.868-abs(i-1.4)*.008),1.405,-.03+i*.02),.0092+g,.0072+g)) for i in range(4)]+[(bn('ha',s),cap((s*.745,1.415,.034),(s*.795,1.40,.066),.012+g,.009+g))]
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
    m=M(); sk='c99070' if not demon else '7c1f22'; head(m,sk,('6b2f16' if f else '3b2415') if not demon else '15100f',f,0,'3a2a1c' if not demon else 'ffb12e',demon); m.add(sk,9,.02,*hnd()); c=('3d5a4a' if f else '39495e') if not demon else '2b2430'
    m.add('cfc3a8' if not demon else '4b4048',12,.03,*torso(.008,f),*arms(.012,f)); m.add(c,12,.03,*[(b,inter(q,yb(.7,1.43),lambda p:.02-np.where(p[...,1]>1.3,np.abs(p[...,0])*3+ (1.44-p[...,1])*0,9))) for b,q in torso(.02,f)],*[(b,q) for b,q in skirt(1.02,.68,.152,.2,open=1)]); m.add('4c3a2a',12,.03,*legs(.006,f)); boots(m); belt(m,1.02,f=f)
    m.add('4a2f1c',11,.0,*[(bn('fa',s),inter(cap((s*.5,1.42,-.008),(s*.7,1.42,0),.055,.04),pl((-s,0,0),-.53),pl((s,0,0),.69))) for s in S],('chest',inter(un(*[q for _,q in torso(.03,f)]),lambda p:np.abs(p[...,1]-1.24-p[...,0]*1.1)-.017)))
    if demon:
        for s in S:
            pt=[(s*.045,1.735,.04),(s*.085,1.79,.03),(s*.118,1.84,-.01),(s*.125,1.89,-.06),(s*.105,1.93,-.10)]; m.add('201a1c',1,.012,*[('head',(lambda q:lambda p:q(p)+.0015*np.sin(p[...,1]*420))(cap(pt[i],pt[i+1],.022-i*.005,.017-i*.005))) for i in range(4)])
    return m
def knight():
    m=M(); head(m,'bd8765','4a3524',0,1,hd=0); m.add('5e636b',13,.03,*torso(.012),*arms(.012),*legs(.008),('neck',cap((0,1.42,-.01),(0,1.52,-.01),.075,.062)),*skirt(1.0,.70,.15,.2)); P=[]
    m.add('8f98a5',8,.012,*[(b,inter(q,yb(1.06,1.44))) for b,q in torso(.028)],*[('chest',cap((0,1.4,.105),(0,1.12,.115),.012))])
    for s in S: P+=[(bn('ua',s),sub(ell((s*(.215+.045*i),1.45-.022*i,-.01),(.082,.062,.088)),ell((s*(.215+.045*i),1.43-.022*i,-.01),(.076,.054,.08)),pl((0,1,0),1.415-.02*i) if 0 else lambda p:np.full(p.shape[:-1],-9.))) for i in range(3)]+[(bn('fa',s),cap((s*.5,1.42,-.008),(s*.69,1.42,0),.056,.042)),(bn('ua',s),ell((s*.46,1.42,-.02),(.05,.055,.055))),(bn('ha',s),ell((s*.765,1.42,.002),(.056,.027,.047))),(bn('sh',s),cap((s*.1,.45,.0),(s*.102,.12,-.005),.062,.05)),(bn('sh',s),ell((s*.098,.5,.02),(.06,.062,.055))),(bn('th',s),cap((s*.092,.82,.01),(s*.097,.58,.01),.092,.066)),(bn('ft',s),cap((s*.102,.052,-.02),(s*.108,.045,.115),.052,.044))]
    m.add('9aa3b0',8,0,*P); m.add('b58f45',8,0,*[(bn('ua',s),tor((s*.302,1.40,-.01),.075,.0055,0)) for s in S],('chest',inter(un(*[q for _,q in torso(.034)]),yb(1.425,1.44))))
    he=ell((0,1.675,-.012),(.1,.118,.118)); m.add('8f98a5',8,.004,('head',sub(shell(inter(he,yb(1.52,1.9)),.004),box((0,1.60,.12),(.046,.062,.08),.02),pl((0,1,0),1.5))),('head',cap((0,1.79,.055),(0,1.72,-.12),.012,.01)),('head',cap((0,1.70,.115),(0,1.63,.128),.007,.006))); m.add('b58f45',8,0,('head',inter(shell(grow(he,.006),.004),yb(1.665,1.683))))
    m.add('5b1620',12,.02,*cape(0),('chest',tor((0,1.455,-.02),.115,.03,1,1.1))); belt(m,1.03,g=.04); return m
def mage():
    m=M(); head(m,'c49a80','b9b4ab',0,2,'35506b',hd=0); m.add('c49a80',9,.02,*hnd()); C='2b3050'; m.add(C,12,.04,*torso(.022),*arms(.016),*skirt(1.06,.03,.15,.33,th=.014,wave=.022)); m.add(C,12,.0,*sleeve(.115,.42,.72)); m.add('8a7440',14,0,*[(bn('fa',s),inter(sub(cap((s*.42,1.42,-.01),(s*.72,1.40,-.008),.055,.119),cap((s*.52,1.42,-.01),(s*.78,1.40,-.008),.03,.108)),pl((-s,0,0),-.692),pl((s,0,0),.724))) for s in S],('hips',inter(un(*[q for _,q in torso(.034)]),yb(.985,1.035))),('hips',inter(skirt(1.05,.03,.157,.338,th=.016,wave=.022)[0][1],lambda p:np.abs(np.abs(p[...,0])-.035)-.012,lambda p:-p[...,2])))
    ho=ell((0,1.655,-.03),(.118,.142,.13)); m.add('242844',12,.02,('head',sub(shell(ho,.008),ell((0,1.625,.13),(.078,.115,.12)))),('chest',shell(inter(ell((0,1.42,-.012),(.215,.115,.15)),yb(1.33,1.55)),.008)),('head',cap((0,1.72,-.13),(0,1.6,-.2),.05,.012))); m.add('4fa8c8',15,0,('chest',ell((0,1.335,.142),(.02,.026,.012)))); boots(m); return m
def warden():
    m=M(); head(m,'b0825f','7b7064',0,1,hd=0); m.add('4a3423',11,.02,*hnd(.003)); m.add('4d4436',12,.04,*torso(.02),*arms(.018),*skirt(1.04,.34,.155,.26,open=1,wave=.02)); m.add('33291f',12,.03,*legs(.01),*cape(0,w=.22,y1=.25),('chest',shell(inter(ell((0,1.425,-.015),(.22,.12,.155)),yb(1.31,1.5)),.01)),('neck',tor((0,1.49,-.01),.075,.03))); boots(m,h=.42); belt(m,1.02,g=.032); hat=lambda p:np.maximum(np.abs(p[...,1]-1.708-.10*(p[...,0]**2)*4+.12*np.maximum(p[...,2],0)-.02)-.006,np.hypot(p[...,0],p[...,2]+.01)-.205)*.8
    m.add('2c2018',11,.015,('head',hat),('head',cap((0,1.73,-.012),(.012,1.80,-.03),.093,.07))); m.add('6e5a35',11,0,('head',tor((0,1.728,-.012),.095,.007))); return m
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
    J=[('m0',player(0,0),1.96,4200,4200),('f0',player(1,0),1.96,4200,4600),('m1',player(0,1),2.0,4200,4600),('f1',player(1,1),2.0,4200,5000),('knight',knight(),1.96,6000,4200),('mage',mage(),1.96,5200,4400),('warden',warden(),1.96,5200,4000),('sk0',skel(0),1.96,8500,3000),('sk1',skel(1),1.96,9000,3600)]
    if len(sys.argv)>1: J=[j for j in J if j[0] in sys.argv[1:]]
    import os
    pid=os.fork(); mine=J[pid>0::2]
    for j in mine:
        n,v,f,b=build(j); open('out/p_%s.bin'%n,'wb').write(b); json.dump({'v':v,'f':f},open('out/p_%s.json'%n,'w'))
    if pid: os.waitpid(pid,0)
    else: os._exit(0)
