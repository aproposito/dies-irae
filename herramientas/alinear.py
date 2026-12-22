"""Alinea una grabación real con la partitura: Viterbi con duraciones sobre la altura (f0), la energía y el flujo espectral."""
import numpy as np,soundfile as sf,sys,json
from scipy.signal import stft
from score import strophes
S=strophes(); H=0.02
def units():
    U=[]
    for i,s in enumerate(S):
        for j,p in enumerate(s):
            U.append(dict(tipo='r',i=i,j=j,larga=j==0))
            for k,y in enumerate(p):
                for m,n in enumerate(y['n']): U.append(dict(tipo='n',i=i,j=j,k=k,s=n['s'],d=n['d'],sil=m==0))
    U.append(dict(tipo='r',i=99,j=0,larga=True)); return U
def alinear(name,re_,off=None):
    x,sr=sf.read(f'r_{name}.wav'); f=np.load(f'f_{name}.npy')[::2]
    N=min(len(f),int(len(x)/sr/H)); f=f[:N]; s=np.where(f>0,12*np.log2(np.maximum(f,1)/440)+69,np.nan)
    if off is not None: s=s-np.interp(np.arange(N)*H,off[0],off[1])
    hop=int(H*sr); _,_,Z=stft(x,sr,nperseg=1024,noverlap=1024-hop,boundary='zeros'); M=np.log(np.abs(Z[:300])*100+.05)[:, :N]
    M=np.pad(M,((0,0),(0,N-M.shape[1])),'edge')
    fl=np.maximum(M[:,2:]-M[:,:-2],0).mean(0)+0.5*np.maximum(M[:,:-2]-M[:,2:],0).mean(0); fl=np.pad(fl,1); fl=np.clip(fl/np.percentile(fl,95),0,1.3)
    e=np.sqrt(np.convolve(x**2,np.ones(hop*2)/(hop*2),'same'))[::hop][:N]; edb=20*np.log10(e/np.percentile(e,80)+1e-6)
    loud=np.clip((edb+30)/18,0,1)
    U=units(); act=np.where(edb>-22)[0]; t0,t1=act[0],act[-1]
    tot=sum(u['d'] if u['tipo']=='n' else (1.5 if u['larga'] else .8) for u in U); beat=(t1-t0)/tot
    INF=1e9; D=np.full(N+1,INF); D[:t0+100]=np.arange(t0+100)*0.0; back=[]
    pos=t0
    dn=np.arange(6,130)
    for u in U:
        if u['tipo']=='n':
            q=(s-re_-u['s']+6)%12-6; c=np.where(np.isnan(q),.8,np.clip((np.abs(q)-.35)/1.2,0,1.2)); c=c+(1-loud)*.6
            ds=dn; pr=6*np.log(ds/(u['d']*beat))**2*(1 if u['d']==1 else .5); on=-3.0*fl if u['sil'] else -1.0*fl
            pos+=u['d']*beat
        else:
            c=loud*1.1; ds=np.arange(0,260 if u['larga'] else 110); pr=np.zeros(len(ds)); on=np.zeros(N); pos+=(1.5 if u['larga'] else .8)*beat
        C=np.concatenate([[0],np.cumsum(c)]); a=max(0,int(pos-1300)); b=min(N,int(pos+1300))
        E=np.arange(a,b+1)[:,None]-ds[None]; ok=E>=0; E0=np.where(ok,E,0)
        V=np.where(ok,D[E0]-C[E0]+pr+on[np.minimum(E0,N-1)],INF)
        k=V.argmin(1); nD=np.full(N+1,INF); nD[a:b+1]=V[np.arange(len(k)),k]+C[a:b+1]
        bk=np.zeros(N+1,int); bk[a:b+1]=E0[np.arange(len(k)),k]; back.append(bk); D=nD
    end=int(np.argmin(D)); cost=D[end]; t=end
    for u,bk in zip(U[::-1],back[::-1]): u['b']=t; t=bk[t]; u['a']=t
    # calidad: error de altura por nota
    err=[]
    for u in U:
        if u['tipo']!='n': continue
        w=(u['b']-u['a'])//4; q=s[u['a']+w:u['b']-w]; q=q[~np.isnan(q)]
        sg=(np.median(q)-re_-u['s']+6)%12-6 if len(q) else 9; u['sg']=float(sg); u['err']=float(abs(sg)); err.append(u['err'])
    err=np.array(err); print(name,'pulso',round(beat*H,3),'coste',round(cost),'mediana',round(np.median(err),2),'notas >0.8:',int((err>.8).sum()),'de',len(err))
    return [dict(u,a=u['a']*H,b=u['b']*H) for u in U]
if __name__=='__main__':
    for n,r in (('vg',50.05),('mem',50.6),('cec',62.45),('org',51.4)):
        off=None
        for it in range(4):
            U=alinear(n,r,off); I=[u for u in U if u['tipo']=='n']
            tt=np.array([u['a'] for u in I]); g=np.array([u['sg'] for u in I]); o=np.array([np.median(g[max(0,k-20):k+21]) for k in range(len(g))])*H/H
            prev=np.interp(tt/50*1.0/H,off[0],off[1]) if False else (np.interp(tt/1.0,off[0],off[1]) if off else 0)
            off=(tt,prev+o)
        print('  deriva de afinación',np.round(np.array(off[1])[::60],2))
        json.dump(U,open(f'al_{n}.json','w'))
        bad={}
        for u in U:
            if u['tipo']=='n' and u['err']>.8: bad[(u['i']+1,u['j']+1)]=bad.get((u['i']+1,u['j']+1),0)+1
        print('  versos con más dudas',sorted(bad.items(),key=lambda z:-z[1])[:12])
        ini=[round(next(u['a'] for u in U if u['tipo']=='n' and u['i']==i),1) for i in range(19)]; print('  inicio estrofas',ini)
