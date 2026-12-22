from sing import *
from letra import L
import re
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../'); 
for d in('audio/media','audio/grave','audio/aguda','pistas/media','pistas/grave','pistas/aguda'): os.makedirs(OUT+d,exist_ok=True)
KEYS={'grave':-3,'media':0,'aguda':3}
FAM='AABBCC'*2+'AABBC'+'LP'
def pro(p):
    o=[]
    for y in p:
        r=y['r'].translate(str.maketrans('àèìòù','áéíóú'))
        if r=='chi': r='ki'
        else:
            r=re.sub(r'qu(?=[aeiouáéíóú])','ku',r); r=re.sub(r'c(?=[eiéí])','ch',r); r=re.sub(r'gn','ñ',r); r=re.sub(r'g(?=[eiéí])','dy',r)
            r=re.sub(r'^z','ts',r); r=re.sub(r'^i(?=[aeou])','y',r); r=r.replace('x','ks'); r=re.sub(r'c(?!h)','k',r)
        o.append(('' if y['w0'] else '-')+r)
    return ' '.join(o).replace(' -','-')
def sil(t): return np.zeros(int(t*SR))
def mp3(x,fn,br='48k',title=None,n=None):
    x=np.tanh(x*1.0); sf.write('t_%d.wav'%os.getpid(),x,SR)
    m=['-metadata',f'title={title}','-metadata','album=Dies irae','-metadata','artist=Práctica de canto llano','-metadata',f'track={n}'] if title else []
    subprocess.run(['ffmpeg','-v','error','-y','-i','t_%d.wav'%os.getpid(),'-ac','1','-ar','24000','-af','volume=5.5dB,alimiter=limit=0.85:level=false','-b:a',br]+m+[OUT+fn],check=True)
def organ(ev,tr,T):
    y=np.zeros(int((T+.3)*SR))
    for e in ev:
        n=int((e['d']+.06)*SR);t=np.arange(n)/SR;f=146.83*2**((e['s']+tr)/12)
        w=sum(a*np.sin(2*np.pi*f*h*t) for h,a in((1,1),(2,.55),(3,.3),(4,.22),(6,.08),(8,.05)))
        en=np.minimum(1,t/.04)*np.minimum(1,(n/SR-t)/.07); a=int(e['t']*SR); m=min(n,len(y)-a); y[a:a+m]+=(w*en*.1)[:m]
    return y
def join(parts):  # [(audio,inicio)]
    N=max(int(s*SR)+len(a) for a,s in parts); y=np.zeros(N)
    for a,s in parts: k=int(s*SR); y[k:k+len(a)]+=a
    return y
def strophe(i,tr,mode):
    """audio seco de la estrofa y tiempos"""
    parts=[];t=0;ph=[]
    for j,p in enumerate(S[i]):
        if mode=='coro': a,ev,T=choir(i,j,tr)
        elif mode=='solo': a,ev,T=sing(i,j,tr)
        else: _,ev,T=sing(i,j,tr); a=organ(ev,tr,T)
        parts.append((a,t)); ph.append(dict(ini=round(t,3),fin=round(t+T+.1,3),n=[[e['k'],round(t+e['t'],3),round(e['d'],3)] for e in ev]))
        t+=T-LEAD+(REST['half']*BEAT if j+1<len(S[i]) else REST['end']*BEAT)
        t+=0.12
    return join(parts),ph,t
def loadmp3(f):
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-af','silenceremove=start_periods=1:start_threshold=-45dB','-ac','1','-ar',str(SR),f+'.wav'],check=True); x,_=sf.read(f+'.wav'); 
    e=np.where(abs(x)>.01)[0]; x=x[:e[-1]+int(.1*SR)]
    r=np.sqrt(np.mean(x[abs(x)>.01]**2)); return x*.1/r
os.makedirs('nar',exist_ok=True)
import hashlib
def say(txt,vo='es-ES-ElviraNeural',rate='-5%'):
    f='nar/'+hashlib.md5((vo+rate+txt).encode()).hexdigest()+'.mp3'
    if not os.path.exists(f):
        for k in range(5):
            try: asyncio.run(edge_tts.Communicate(txt,vo,rate=rate).save(f));break
            except Exception as e: print('reintento',e)
    return loadmp3(f)
def recita(i,j): return loadmp3(f'tts/{i+1}_{j}.mp3')
def track(name,ids,intro,tr,reps=2,full=True):
    P=[say(intro),sil(.8)]
    for i in ids:
        P+=[say(f'Estrofa {i+1}.'),sil(.4)]
        for j in range(len(S[i])):
            a,ev,T=sing(i,j,tr); r=reverb(a,.12,1.0); g=sil(max(.1,T-LEAD+1.0))
            if reps==2: P+=[recita(i,j),sil(.5)]
            for _ in range(reps): P+=[r[:int((T+.6)*SR)],g]
        if full:
            c,ph,t=strophe(i,tr,'coro'); P+=[say('Entera.'),sil(.3),reverb(c)[:int((t+1)*SR)]]
            o,ph,t=strophe(i,tr,'nota'); P+=[say('Ahora tú, con las notas de apoyo.'),sil(.3),reverb(o,.12,1.0)[:int((t+1)*SR)]]
    return np.concatenate(P)
if __name__=='__main__':
    asyncio.run(tts())
    data=[]
    TR=[('01-melodia-a','Melodía A · estrofas 1 y 2',[0,1],'Melodía A. Primero oyes el verso recitado. Después lo canto y te dejo un silencio para repetirlo, dos veces.',2),
        ('02-melodia-b','Melodía B · estrofas 3 y 4',[2,3],'Melodía B. Empieza en la, más arriba, y sube hasta el do.',2),
        ('03-melodia-c','Melodía C · estrofas 5 y 6',[4,5],'Melodía C. Empieza en la y baja hasta el la grave.',2),
        ('04-final','Final · estrofas 18 y 19',[17,18],'El final. Lacrimosa y Pie Jesu tienen melodía propia.',2),
        ('05-estrofas-7-a-12','Estrofas 7 a 12',list(range(6,12)),'Estrofas siete a doce. Las melodías A, B y C ya las conoces. Repite cada verso una vez.',1),
        ('06-estrofas-13-a-17','Estrofas 13 a 17',list(range(12,17)),'Estrofas trece a diecisiete. Repite cada verso una vez.',1)]
    pistas=[]
    for key,tr in KEYS.items():
        whole=[];org=[];t0=0
        for i in range(19):
            c,ph,t=strophe(i,tr,'coro'); y=reverb(c); mp3(y[:int((t+1.2)*SR)],f'audio/{key}/{i+1:02d}.mp3','40k')
            if key=='media':
                syl=[[dict(t=y['t'].replace('DI','Di'),p=y['w0'],n=[[n['p'],n['n'],n['d']] for n in y['n']]) for y in p] for p in S[i]]
                tx=[]
                for j,p in enumerate(S[i]):
                    tr_,gl=L[i][min(j,len(L[i])-2)].split('|') if not(i==18 and j==2) else ('Amén','Amen=así sea')
                    if i==18 and j==1: tr_='dales el descanso';gl=';'.join(gl.split(';')[:3])
                    tx.append(dict(es=tr_,gl=[g.split('=') for g in gl.split(';')],pr=pro(p)))
                data.append(dict(n=i+1,f=FAM[i],sen=L[i][-1],dur=round(t,2),v=[dict(s=syl[j],t=ph[j],**tx[j]) for j in range(len(S[i]))]))
            whole.append((c,t0)); o,_,_=strophe(i,tr,'nota'); org.append((o,t0)); t0+=t
        mp3(reverb(join(whole)),f'pistas/{key}/08-de-corrido.mp3',title='De corrido, con voces',n=8)
        mp3(reverb(join(org),.12,1.0),f'pistas/{key}/09-canta-tu.mp3',title='Canta tú, solo notas',n=9)
        for n,(f,ti,ids,intro,r) in enumerate(TR,1): mp3(track(f,ids,intro,tr,r),f'pistas/{key}/{f}.mp3',title=ti,n=n)
        print(key,flush=True)
    P=[say('La letra y su significado. Oyes cada verso en latín, luego en castellano, y al final la estrofa entera en latín para que la digas a la vez.'),sil(.8)]
    for i in range(19):
        P+=[say(f'Estrofa {i+1}.'),sil(.4)]
        for j in range(len(S[i])): P+=[recita(i,j),sil(.5),say(data[i]['v'][j]['es']+'.'),sil(.7)]
        P+=[say(L[i][-1]),sil(.5)]
        for j in range(len(S[i])): P+=[recita(i,j),sil(.35)]
        P+=[sil(1.2)]
    mp3(np.concatenate(P),'pistas/07-letra-y-significado.mp3',title='Letra y significado',n=7)
    open(OUT+'datos.js','w').write('const DATOS = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
