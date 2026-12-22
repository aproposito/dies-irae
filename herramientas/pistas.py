"""Genera voces, pistas y tiempos.js a partir de la grabación de Verbum Gloriae y de las alineaciones (al_*.json)."""
import numpy as np,soundfile as sf,json,os,subprocess,asyncio,hashlib,sys
import edge_tts
from pedalboard import Pedalboard,PitchShift,Reverb
from score import strophes
from letra import L
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/../'; SR=44100
S=strophes(); KEYS={'grave':-3,'media':0,'aguda':3}
def cargar(f): 
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-map','0:a','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True); return np.frombuffer(r.stdout,np.float32).astype(np.float64)
def tiempos(n):
    U=json.load(open(f'al_{n}.json')); T=[]
    for i,s in enumerate(S):
        V=[]
        for j,p in enumerate(s):
            N=[u for u in U if u['tipo']=='n' and u['i']==i and u['j']==j]
            V.append([round(N[0]['a']-.1,2),round(N[-1]['b']+.05,2),[[u['k'],round(u['a'],2)] for u in N]])
        T.append(V)
    F=[v for s in T for v in s]
    for a,b in zip(F,F[1:]):
        if a[1]>b[0]: m=round((a[1]+b[0])/2,2); a[1]=b[0]=m
    F[0][0]=max(0,F[0][0]); return T
def mp3(x,f,ti=None,n=None,br='64k'):
    os.makedirs(os.path.dirname(OUT+f),exist_ok=True); sf.write('t.wav',np.clip(x,-1,1),SR)
    m=['-metadata',f'title={ti}','-metadata','album=Dies irae','-metadata','artist=Verbum Gloriae (CC BY-SA 4.0), adaptado','-metadata',f'track={n}'] if ti else []
    subprocess.run(['ffmpeg','-v','error','-y','-i','t.wav','-ac','1','-ar',str(SR),'-b:a',br]+m+[OUT+f],check=True)
def sil(t): return np.zeros(int(t*SR))
os.makedirs('nar',exist_ok=True)
def say(txt):
    f='nar/'+hashlib.md5(txt.encode()).hexdigest()+'.mp3'
    if not os.path.exists(f): asyncio.run(edge_tts.Communicate(txt,'es-ES-ElviraNeural',rate='-5%').save(f))
    x=cargar(f); w=np.where(abs(x)>.01)[0]; x=x[w[0]:w[-1]+4000]; return x*NIV/np.sqrt(np.mean(x[abs(x)>.01]**2))*.9
def organo(U,a0,b0,tr):
    y=np.zeros(int((b0-a0+.4)*SR))
    for u in U:
        if u['tipo']!='n' or u['a']<a0-.2 or u['b']>b0+.6: continue
        n=int((u['b']-u['a']+.05)*SR); t=np.arange(n)/SR; f=146.83*2**((u['s']+tr)/12)
        w=sum(g*np.sin(2*np.pi*f*h*t+.7*h)*np.exp(-0*t) for h,g in((1,1),(2,.6),(3,.22),(4,.25),(5,.05),(6,.08),(8,.06)))+.35*np.sin(2*np.pi*f*1.0035*t)
        e=np.minimum(1,t/.05)*np.minimum(1,(n/SR-t)/.08); k=max(0,int((u['a']-a0)*SR)); m=min(n,len(y)-k); y[k:k+m]+=(w*e*.075)[:m]
    return Pedalboard([Reverb(room_size=.5,wet_level=.18,dry_level=.8)])(y.astype(np.float32),SR).astype(np.float64)
def corte(x,a,b,c=.03):
    y=x[int(a*SR):int(b*SR)].copy(); n=int(c*SR); y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n); return y
if __name__=='__main__':
    src=cargar(sys.argv[1]); src=src/np.percentile(abs(src),99.95)*.8; NIV=np.sqrt(np.mean(src[abs(src)>.02]**2))
    U=json.load(open('al_vg.json')); T=tiempos('vg')
    open(OUT+'tiempos.js','w').write('const TIEMPOS = '+json.dumps({n:tiempos(n) for n in('vg','cec','org')},separators=(',',':'))+';\n')
    D=json.loads(open(OUT+'datos.js').read()[len('const DATOS = '):-2])
    for d in D:
        d.pop('dur',None)
        for v in d['v']: v.pop('t',None)
    open(OUT+'datos.js','w').write('const DATOS = '+json.dumps(D,ensure_ascii=False,separators=(',',':'))+';\n')
    TR=[('01-melodia-a','Melodía A · estrofas 1 y 2',[0,1],'Melodía A. Escucha cada verso y repítelo en el silencio, dos veces.',2),('02-melodia-b','Melodía B · estrofas 3 y 4',[2,3],'Melodía B. Empieza más arriba.',2),('03-melodia-c','Melodía C · estrofas 5 y 6',[4,5],'Melodía C. Empieza arriba y baja hasta el la grave.',2),('04-final','Final · estrofas 18 y 19',[17,18],'El final. Lacrimosa y Pie Jesu tienen melodía propia.',2),('05-estrofas-7-a-12','Estrofas 7 a 12',list(range(6,12)),'Estrofas siete a doce. Repite cada verso una vez.',1),('06-estrofas-13-a-17','Estrofas 13 a 17',list(range(12,17)),'Estrofas trece a diecisiete. Repite cada verso una vez.',1)]
    for key,tr in KEYS.items():
        x=src if not tr else Pedalboard([PitchShift(semitones=tr)])(src.astype(np.float32),SR).astype(np.float64)
        if len(x)!=len(src): x=np.pad(x,(0,max(0,len(src)-len(x))))[:len(src)]
        mp3(x,f'voces/{key}.mp3','De corrido',8,'80k')
        for n,(f,ti,ids,intro,r) in enumerate(TR,1):
            B=[say(intro),sil(.8)]
            for i in ids:
                B+=[say(f'Estrofa {i+1}.'),sil(.5)]
                for a,b,_ in T[i]:
                    B+=[corte(x,a,b),sil(b-a+.8)]*r
                a,b=T[i][0][0],T[i][-1][1]
                B+=[say('Entera.'),sil(.4),corte(x,a,b),sil(.8),say('Ahora tú, con las notas de apoyo.'),sil(.4),organo(U,a,b,tr),sil(1)]
            mp3(np.concatenate(B),f'pistas/{key}/{f}.mp3',ti,n)
        mp3(organo(U,0,len(src)/SR,tr),f'pistas/{key}/09-canta-tu.mp3','Canta tú, solo notas',9)
        print(key,flush=True)
    B=[say('La letra y su significado. Oyes cada verso cantado y luego en castellano. Al final, la estrofa entera.'),sil(.8)]
    for i in range(19):
        B+=[say(f'Estrofa {i+1}.'),sil(.4)]
        for j,(a,b,_) in enumerate(T[i]): B+=[corte(src,a,b),sil(.4),say(D[i]['v'][j]['es']+'.'),sil(.6)]
        B+=[say(L[i][-1]),sil(.5),corte(src,T[i][0][0],T[i][-1][1]),sil(1.2)]
    mp3(np.concatenate(B),'pistas/07-letra-y-significado.mp3','Letra y significado',7)
