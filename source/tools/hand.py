# руки игрока: кисть с пальцами (15 костей), предплечье и рукав. Левая; правую отражаем в игре
import sys; sys.path.insert(0,'tools')
from people import *
def smin(L,k):
    if len(L)==1: return L[0]
    m=np.min(L,0)
    if k<=0: return m
    s=0
    for q in L: s=s+np.exp(-(q-m)/k)
    return m-k*np.log(s)
def rotE(x,y,z): # Euler XYZ как в three
    cx,sx,cy,sy,cz,sz=np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z)
    return np.array([[cy*cz,-cy*sz,sy],[cx*sz+sx*cy*0+sx*sy*cz,cx*cz-sx*sy*sz,-sx*cy],[sx*sz-cx*sy*cz,sx*cz+cx*sy*sz,cx*cy]])
F=[(.0350,.0325,.0088),(.0118,.0365,.0091),(-.0115,.0340,.0087),(-.0336,.0270,.0077)] # y, длина фаланги, толщина: между пальцами остаётся просвет
def fingers(): # отрезки костей
    o=[]
    for i,(y,l,r) in enumerate(F):
        z=-.044
        for k in range(3): L=l*(1-k*.17); o.append((1+i*3+k,(.001,y,z),(.001,y,z-L),r*(1.04-k*.075),r*(1.04-(k+1)*.075))); z-=L
    a=np.array([.012,.036,.012]); d=rotE(.75,-.35,0)@np.array([0,0,-1.]); b=a+d*.034; c=b+d*.032; o+=[(13,tuple(a),tuple(b),.0125,.0112),(14,tuple(b),tuple(c),.0112,.0092)]; return o,d
def out(name,G,lo,hi,h,tgt,nb):
    ax=[np.arange(l,u+h,h,'f4') for l,u in zip(lo,hi)]; sh=[len(a) for a in ax]; vol=np.empty(sh,'f4')
    P=np.stack(np.meshgrid(ax[0],ax[1],ax[2],indexing='ij'),-1)
    def ev(p,full=False):
        ds=[];Ws=[]
        for c,l,k,ps in G:
            q=[f(p) for b,f in ps]; ds.append(smin(q,k))
            if full:
                W=np.zeros((len(p),nb)); m=np.min(q,0)
                for (b,f),d in zip(ps,q): np.maximum.at(W.T,b,np.exp(-(d-m)/(.0045 if nb==1 else .0032)))
                Ws.append(W/W.sum(1,keepdims=True))
        D=np.stack(ds,0); g=D.argmin(0)
        return (D.min(0),g,np.stack(Ws,0)[g,np.arange(len(p))]) if full else D.min(0)
    for i in range(sh[0]): vol[i]=ev(P[i].reshape(-1,3)).reshape(sh[1],sh[2])
    v,f,_,_=marching_cubes(vol,0,spacing=(h,)*3); v=v+np.array(lo,'f4'); v,f=fast_simplification.simplify(v.astype('f4'),f.astype('i4'),target_count=tgt,agg=3); v=v.astype('f4')
    d,g,W=ev(v,True); e=.0007; N=np.stack([ev(v+np.eye(3,dtype='f4')[i]*e)-ev(v-np.eye(3,dtype='f4')[i]*e) for i in range(3)],-1); N/=np.maximum(ln(N)[:,None],1e-6); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    if (np.einsum('ij,ij->i',fn,N[f[:,0]])<0).mean()>.5: f=f[:,::-1]
    ao=np.ones(len(v))
    for s in (.003,.008,.016,.03): ao*=np.clip(.5+.5*ev(v+N*s)/s,0,1)
    C=np.stack([hx(G[i][0]) for i in g])*(.35+.65*ao[:,None]); lay=np.array([G[i][1] for i in g])
    skin=lay==9
    if skin.any() and name[0]=='h': # костяшки и кончики пальцев теплее
        t=np.zeros(len(v)); 
        for b,a,b2,r,q in fingers()[0]: t+=np.exp(-((v-np.array(a))**2).sum(1)/.0075**2)*.5
        t+=np.exp(-((v[:,2]+.128)/.014)**2)*.5; C=np.where(skin[:,None],C*np.stack([1+.05*t,1-.20*t,1-.20*t],-1),C)
    ix=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,ix,1); w/=w.sum(1,keepdims=True)
    o=[v.astype('<f4').tobytes(),np.concatenate([(N*127).astype('i1'),np.zeros((len(v),1),'i1')],1).tobytes(),np.concatenate([np.sqrt(np.clip(C,0,1))*255,lay[:,None]],1).astype('u1').tobytes(),ix.astype('u1').tobytes(),(w*255).round().astype('u1').tobytes(),f.astype('<u2').tobytes()]
    assert len(v)<65536; open('out/p_%s.bin'%name,'wb').write(b''.join(o)); json.dump({'v':len(v),'f':len(f)},open('out/p_%s.json'%name,'w')); print(name,len(v),len(f),flush=True)
def handG(dem,cap_=cap):
    fs,td=fingers(); K='8a2a26' if dem else 'c98f6c'
    palm=[(0,ell((-.001,.006,-.004),(.0175,.041,.050))),(0,ell((.0,-.012,.004),(.0165,.034,.046))),(0,ell((.010,.024,.020),(.0155,.019,.032))),(0,ell((.009,-.024,.018),(.0135,.0175,.034))),(0,cap((0,.002,.030),(0,.001,.085),.0235,.0225))]
    for i,(y,l,r) in enumerate(F): palm.append((0,cap((-.006,y*.55,.022),(-.0055,y,-.040),.0052,.0070)))   # сухожилия
    for y in (.0234,.0001,-.0226): palm.append((0,ell((.003,y,-.043),(.0085,.0088,.0075))))              # перепонки у основания, двигаются с ладонью
    # каждый палец отдельным телом: свои кости, рядом стоящий палец на него не влияет
    G=[(K,9,.0020,palm)]
    for i in range(5):
        p=[]
        for b,a,c,r,q in (fs[i*3:i*3+3] if i<4 else fs[12:]):
            a_,c_=np.array(a),np.array(c); p.append((b,cap(a,c,r,q)))
            if i<4: k=b-1-i*3; p.append((b,ell(tuple(a_+np.array([-.0016,0,0])),(r*(1.02 if k==0 else 1.07),r*(1.0 if k==0 else 1.05),r*1.0)))); p.append((b,ell(tuple(a_*.42+c_*.58+np.array([r*.26,0,0])),(r*.84,r*.88,abs(a[2]-c[2])*.40))))   # сустав и подушечка
            else: p.append((b,ell(tuple(a_),(r*1.05,r*1.05,r*1.0))))
        root=[(0,cap(tuple(np.array(fs[i*3][1])+np.array([-.0005,0,.014])),fs[i*3][1],fs[i*3][3]*.98,fs[i*3][3]*.98))] if i<4 else [(0,ell((.010,.024,.020),(.0140,.0175,.028)))]
        G.append((K,9,.0013,root+p))
    tips=[f for f in fs if f[0] in (3,6,9,12)]+[fs[-1]]
    if dem:
        for b,a,c,r,q in tips: G.append(('16100f',16,0,[(b,cap(tuple(np.array(c)*.8+np.array(a)*.2+np.array([-.003,0,0])),tuple(np.array(c)+(np.array(c)-np.array(a))/np.linalg.norm(np.array(c)-np.array(a))*.024+np.array([.007,0,0])),.0062,.0007))]))
    else:
        for b,a,c,r,q in tips:
            a,c=np.array(a),np.array(c); d=(c-a)/np.linalg.norm(c-a); up=np.array([-1.,0,0]) if b<13 else np.array([-.75,.45,-.2]); up=up-d*(up@d); up/=np.linalg.norm(up); ct=c-d*.0015+up*q*.80; Rm=np.stack([np.cross(up,d),up,d],1); G.append(('dcae94',11,0,[(b,(lambda ct,Rm,q:lambda p:(lambda u:ell((0,0,0),(q*.70,.0022,q*.98))(u))((p-ct)@Rm))(ct.astype('f4'),Rm.astype('f4'),q))]))
    # перчатка без пальцев: ладонь и отдельная гильза на каждый палец
    L='2c1a18' if dem else '4a2f1e'; cut=lambda f:inter(f,pl((0,0,-1),.0485),pl((0,0,1),.064)); G.append((L,11,0,[(0,cut(grow(lambda p:smin([f(p) for b,f in palm],.0024),.0034)))]))
    for i in range(4): b=1+i*3; b0,a,c,r,q=fs[i*3]; a_=np.array(a); G.append((L,11,.0010,[(0,inter(cap(tuple(a_+np.array([0,0,.012])),a,r+.0032,r+.0034),pl((0,0,1),a[2]+.012))),(b,inter(cap(a,tuple(a_+np.array([0,0,-.012])),r+.0034,r+.0031),pl((0,0,-1),-a[2]+.0125)))]))
    a,c=np.array(fs[12][1]),np.array(fs[12][2]); G.append((L,11,0,[(13,inter(cap(tuple(a),tuple(a+td*.017),.0156,.0142),lambda p,n=td.astype('f4'),k=float(td@(a+td*.018)):p@n-k))]))
    G.append(('191010' if dem else '2c1b11',11,0,[(0,tor((0,.001,.058),.0278,.0034,2)),(0,tor((0,.001,.067),.0276,.0030,2))]))
    G.append(('b08d4a',8,0,[(0,box((-.0285,.002,.0625),(.0028,.0085,.0085),.0015))]+[(0,ell((-.0195,y*.80,-.028),(.0026,.0036,.0036))) for y,_,_ in F]))
    G.append(('6e1518' if dem else '6a4a2c',11,0,[(0,inter(grow(palm[0][1],.0044),lambda p:np.abs(p[...,1]-.004)-.017-(.012-p[...,2]*.0)*.0+np.maximum(0,p[...,2]-.010)*.9,pl((0,0,-1),.026),pl((1,0,0),-.006)))]))
    return G
def armG(kind): # от запястья (z=0) к локтю (z=.25)
    if kind=='a0': c1,c2,c3,mt='5a3a24','33404e','b08d4a',11
    elif kind=='a1': c1,c2,c3,mt='2b1a1a','4a1a1c','c0502a',11
    else: c1,c2,c3,mt='7a828c','2f3640','b08d4a',8
    b=cap((0,0,-.005),(0,0,.17),.0325,.0455); wv=lambda p:.0014*np.sin(np.arctan2(p[...,1],p[...,0])*4+p[...,2]*60)
    G=[(c1,mt,0,[(0,inter(shell(b,.0035),pl((0,0,-1),-.004),pl((0,0,1),.165)))]),(c2,12,0,[(0,lambda p:inter(cap((0,0,.12),(0,0,.27),.044,.053),pl((0,0,1),.262))(p)+wv(p)*1.6)]),(c3,8 if kind!='a0' else 11,0,[(0,(lambda z:inter(lambda p:np.abs(b(p)-.0045)-.0022,lambda p:np.abs(p[...,2]-z)-.0055))(z)) for z in (.018,.085,.148)]),('c9ced6' if kind!='a1' else '1a1010',8 if kind!='a1' else 16,0,[(0,inter(lambda p:np.abs(b(p)-.0075)-.0028,lambda p:np.abs(p[...,1])-.017+np.abs(p[...,2]-.075)*.16,pl((1,0,0),0),pl((0,0,-1),-.026),pl((0,0,1),.135)))]),('d8b05c',8,0,[(0,ell((-.0325-.0135*z/.17-.0125,y,z),(.0028,.0032,.0032))) for z in (.018,.085,.148) for y in (-.014,.014)])]
    return G
def upG(kind): # плечо: z=0 локоть, z=.27 плечо
    c={'u0':'33404e','u1':'4a1a1c','u2':'2f3640'}[kind]; wv=lambda p:.0030*np.sin(p[...,2]*95+np.arctan2(p[...,1],p[...,0])*2)+.0016*np.sin(np.arctan2(p[...,1],p[...,0])*5+p[...,2]*30)
    G=[(c,12,0,[(0,lambda p:cap((0,0,.0),(0,0,.27),.052,.066)(p)+wv(p))])]
    if kind=='u2': G.append(('7a828c',8,0,[(0,shell(inter(ell((0,0,0),(.066,.066,.070)),pl((.4,0,.0),.0)),.004))]))
    return G
if __name__=='__main__':
    A=sys.argv[1:] or ['h0','h1','a0','a1','a2','u0','u1','u2']
    for n in A:
        if n[0]=='h': out(n,handG(n=='h1'),(-.040,-.062,-.172),(.050,.094,.080),.00095,8200,15)
        elif n[0]=='a': out(n,armG(n),(-.062,-.062,-.012),(.062,.062,.275),.0022,2200,1)
        else: out(n,upG(n),(-.078,-.078,-.07),(.078,.078,.35),.0036,1200,1)
