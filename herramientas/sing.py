import numpy as np,soundfile as sf,pyworld as pw,asyncio,edge_tts,os,subprocess,torch,torchaudio,json,sys
from scipy.signal import fftconvolve,butter,sosfilt
from score import strophes,strip
S=strophes(); SR=24000; FP=5.0; BEAT=0.46; REST={'half':0.75,'end':1.3}
VO='it-IT-DiegoNeural'
FIX={'12_2': 'supplicànti parce dèhus', '18_3': 'ùic ergo parce dèhus', '12_1': 'culpa rubet vultus mèhus', '9_1': 'quod sum càusa tùhe vìhe', '13_2': 'mìchi cuòcue spem dedìsti', '14_0': 'prèces mèhe nòn sùnt dìgne', '17_2': 'gèere cùram mèhi fìnis', '19_1': 'dòna èhis rèqui em', '6_0': 'iùdex èrgo cùm sedèbit', '7_0': 'cuìd sum mìser tunc dictùrus', '11_0': 'iùste iùdecs ulziònis'}
def line(p): return ''.join((' ' if y['w0'] else '')+y['r'] for y in p).strip()
async def tts():
    for i,s in enumerate(S):
        for j,p in enumerate(s):
            f=f'tts/{i+1}_{j}'
            if os.path.exists(f+'.wav'): continue
            for att in range(4):
                try:
                    await edge_tts.Communicate(FIX.get(f'{i+1}_{j}',line(p))+'.',VO,rate='-35%').save(f+'.mp3');break
                except Exception as e: print(e); await asyncio.sleep(2)
            subprocess.run(['ffmpeg','-v','error','-y','-i',f+'.mp3','-ac','1','-ar',str(SR),f+'.wav'],check=True)
B=torchaudio.pipelines.MMS_FA
model=None
def align(x,p):
    global model
    if model is None: model=B.get_model(with_star=False).eval()
    D=B.get_dict(star=None)
    w=torchaudio.functional.resample(torch.tensor(x,dtype=torch.float32)[None],SR,16000)
    with torch.inference_mode(): em,_=model(w)
    chars=[];own=[]
    for k,y in enumerate(p):
        for c in strip(y['r']):
            chars.append(D[c]);own.append(k)
    a,sc=torchaudio.functional.forced_align(em,torch.tensor([chars]),blank=0)
    sp=torchaudio.functional.merge_tokens(a[0],sc[0].exp())
    r=w.shape[1]/em.shape[1]/16000
    return [(q.start*r,q.end*r,q.score) for q in sp],own
def nucleus(r):
    r=strip(r);V='aeiou';idx=[i for i,c in enumerate(r) if c in V]
    for i in idx:
        nx=r[i+1:i+2]
        if r[i]=='u' and i>0 and r[i-1] in 'qg' and nx and nx in V: continue
        if r[i]=='i' and nx and nx in V: continue   # i semiconsonante
        return i
    return idx[0]
def analyse(i,j):
    x,_=sf.read(f'tts/{i+1}_{j}.wav'); p=S[i][j]
    f0,t=pw.harvest(x,SR,f0_floor=60,f0_ceil=300,frame_period=FP); sp=pw.cheaptrick(x,f0,t,SR); ap=pw.d4c(x,f0,t,SR)
    spans,own=align(x,p)
    en=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))
    act=np.where(en>en.max()*0.02)[0]; x0,x1=act[0]/SR,act[-1]/SR
    seg=[];q=0
    for k,y in enumerate(p):
        n=len(strip(y['r']));nu=nucleus(y['r']);ss=spans[q:q+n]
        nxt=spans[q+nu+1][0] if q+nu+1<len(spans) else x1
        on=ss[0][0] if q else min(x0,ss[0][0])
        vs=ss[nu][0]; ve=max(nxt,vs+0.03)
        seg.append(dict(on=on,vs=vs,ve=ve)); q+=n
    for k in range(len(seg)): seg[k]['end']=seg[k+1]['on'] if k+1<len(seg) else max(x1,seg[k]['ve'])
    return dict(f0=f0,sp=sp,ap=ap,seg=seg,score=float(np.mean([s[2] for s in spans])))
CACHE={}
def ana(i,j):
    if (i,j) not in CACHE: CACHE[i,j]=analyse(i,j)
    return CACHE[i,j]
LEAD=0.22;PA=0.20;PB=0.60
def sing(i,j,tr=0,seed=0,cents=0,beat=BEAT):
    """devuelve audio (empieza LEAD s antes de la primera nota) y eventos"""
    A=ana(i,j);p=S[i][j];seg=A['seg'];rng=np.random.default_rng(seed+100*i+j)
    # tiempos de nota
    t=LEAD;ev=[];st=[]
    for k,y in enumerate(p):
        st.append(t)
        for n in y['n']: ev.append(dict(k=k,s=n['s'],t=t,d=n['d']*beat));t+=n['d']*beat
    T=t; tail=0.28
    # mapa tiempo salida->entrada; vocal cae en el pulso
    xo=[0.0];xi=[max(0,seg[0]['vs']-LEAD) if seg[0]['vs']-seg[0]['on']<LEAD else seg[0]['on']]
    for k,g in enumerate(seg):
        e=st[k+1] if k+1<len(seg) else T
        jit=rng.normal(0,0.008) if seed else 0
        L=g['ve']-g['vs']; a=min(0.05,L*0.25); b=min(0.05,L*0.25)
        nxon=(seg[k+1]['vs']-g['ve']) if k+1<len(seg) else min(g['end']-g['ve'],0.24)
        cons=min(max(nxon,0),0.26, 0.55*(e-st[k])) if k+1<len(seg) else 0
        A0,A1=PA*L,(1-PB)*L; av=e-cons-st[k]; q=min(1,0.8*av/(A0+(L-A1)))
        xo+= [st[k]+jit, st[k]+jit+A0*q, e-cons-(L-A1)*q, e-cons]; xi+=[g['vs'],g['vs']+A0,g['vs']+A1,g['ve']]
        if k+1==len(seg): xo.append(e+max(nxon,0.05)); xi.append(g['ve']+max(nxon,0.05))
    xo=np.maximum.accumulate(np.array(xo)+np.arange(len(xo))*1e-6);xi=np.maximum.accumulate(xi)
    N=int((T+tail)/(FP/1000)); to=np.arange(N)*FP/1000
    src=np.interp(to,xo,xi)/(FP/1000)
    m=len(A['f0'])-1; src=np.clip(src,0,m); a0=np.floor(src).astype(int);a1=np.minimum(a0+1,m);w=(src-a0)[:,None]
    sp=np.exp((1-w)*np.log(A['sp'][a0]+1e-16)+w*np.log(A['sp'][a1]+1e-16)); ap=(1-w)*A['ap'][a0]+w*A['ap'][a1]
    v=A['f0'][np.round(src).astype(int)]>0
    for k,g in enumerate(seg):
        q=(to>=st[k]+0.02)&(to<(st[k+1] if k+1<len(seg) else T)-0.1*0)&(src*FP/1000>=g['vs'])&(src*FP/1000<=g['ve'])
        v=v|q; ap[q]=np.minimum(ap[q],0.35*np.ones_like(ap[q])+0.4*np.linspace(0,1,ap.shape[1])**0.7)
    # melodía
    semi=np.full(N,float(ev[0]['s']))
    for e in ev: semi[to>=e['t']-0.03]=e['s']
    ker=np.hanning(15);ker/=ker.sum(); semi=np.convolve(np.pad(semi,7,'edge'),ker,'valid')
    drift=np.convolve(rng.normal(0,1,N+200),np.hanning(201)/np.hanning(201).sum()**.5/3,'valid')[:N]*0.04
    vib=np.zeros(N)
    for e in ev:
        if e['d']>0.8*1.0:
            q=(to>e['t']+0.3)&(to<e['t']+e['d']); vib[q]=0.12*np.sin(2*np.pi*4.8*(to[q]-e['t']-0.3))*np.minimum(1,(to[q]-e['t']-0.3)/0.3)
    f=146.83*2**((semi+tr+drift+vib+cents/100)/12); f0=np.where(v,f,0.0)
    y=pw.synthesize(f0.astype(np.float64),np.ascontiguousarray(sp),np.ascontiguousarray(np.clip(ap,0,1)),SR,FP)
    # nivel por sílaba
    env=np.ones(len(y)); r=np.sqrt(np.convolve(y**2,np.ones(2400)/2400,'same'))+1e-5
    ref=np.percentile(r,75); g=np.clip((ref/r)**0.45,0.5,1.8); y=y*np.convolve(g,np.hanning(2400)/np.hanning(2400).sum(),'same')
    fo=int(0.12*SR); y[-fo:]*=np.linspace(1,0,fo)
    return y*0.12/ref,ev,T
def reverb(x,wet=0.22,rt=1.9,seed=3):
    n=int(rt*SR);r=np.random.default_rng(seed).normal(0,1,n)*np.exp(-6.9*np.arange(n)/n); r[:int(.018*SR)]=0
    r=sosfilt(butter(2,[180,3800],'band',fs=SR,output='sos'),r); r/=np.sqrt((r**2).sum())
    return np.pad(x,(0,n-1))+wet*fftconvolve(x,r)
def choir(i,j,tr=0):
    a,ev,T=sing(i,j,tr); 
    for sd,c,g in((1,7,.45),(2,-8,.45)):
        b,_,_=sing(i,j,tr,sd,c); n=min(len(a),len(b)); a[:n]+=g*b[:n]
    return a/1.35,ev,T
if __name__=='__main__':
    asyncio.run(tts())
    sc=[]
    for i,s in enumerate(S):
        for j,_ in enumerate(s):
            A=ana(i,j); sc.append((round(A['score'],2),i+1,j,line(S[i][j])))
    print('peor alineación',sorted(sc)[:8])
    out=[]
    for j in range(3):
        a,_,T=choir(0,j); out+= [a[:int((T+.28)*SR)],np.zeros(int(.3*SR))]
    y=reverb(np.concatenate(out)); sf.write('proto.wav',y/abs(y).max()*.85,SR); print(len(y)/SR)
