from sing import *
import warnings;warnings.filterwarnings('ignore')
import sys
m=B.get_model(with_star=False).eval(); lab=B.get_labels(star=None)
def dec(x):
    w=torchaudio.functional.resample(torch.tensor(x,dtype=torch.float32)[None],SR,16000)
    with torch.inference_mode(): e,_=m(w)
    a=torch.unique_consecutive(e[0].argmax(-1)); return ''.join(lab[k] for k in a if k!=0)
def ed(a,b):
    d=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        p,d[0]=d[0],i
        for j,e in enumerate(b,1): p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(c!=e))
    return d[-1]
if __name__=='__main__':
    tot=[0,0,0];bad=0;nn=0;w=[]
    for i,s in enumerate(S):
        for j,p in enumerate(s):
            ref=strip(line(p)).replace(' ','')
            raw,_=sf.read(f'tts/{i+1}_{j}.wav')
            a,ev,T=choir(i,j); r=dec(raw);c=dec(a*3)
            tot[0]+=len(ref);tot[1]+=ed(r,ref);tot[2]+=ed(c,ref); w.append((ed(c,ref)/len(ref),i+1,j,ref,r,c))
            y,ev,T=sing(i,j); f,t=pw.harvest(y,SR,f0_floor=70,f0_ceil=400)
            for e in ev:
                q=(t>e['t']+.08)&(t<e['t']+e['d']-.1)&(f>0); nn+=1
                dv=99 if q.sum()<3 else abs(np.median(12*np.log2(f[q]/146.83))-e['s'])
                if dv>.35: bad+=1; print('nota',i+1,j,p[e['k']]['r'],e['s'],round(dv,2))
    print('letras',tot,'notas',nn,'desviadas',bad)
    for z in sorted(w)[::-1][:12]: print(z)
