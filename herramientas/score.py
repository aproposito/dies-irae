import re,unicodedata,sys,os
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'')
SEMI={'a':-5,'b':-3,'c':-2,'d':0,'e':2,'f':3,'g':5,'h':7,'i':9,'j':10,'k':12}  # relativo a re
NAME={'a':'la','b':'si','c':'do','d':'re','e':'mi','f':'fa','g':'sol','h':'la','i':'si','j':'do','k':'re'}
def strip(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
def neume(g):
    out=[];flat=False;i=0;cs=re.sub(r"ix",'~',g)
    for ch in cs:
        if ch=='~': flat=True
        elif ch.lower() in SEMI:
            p=ch.lower();f=flat and p=='i'
            out.append(dict(p=p,s=SEMI[p]-(1 if f else 0),n=NAME[p]+('♭' if f else ''),d=1.0))
        elif ch=='.':
            tgt=[n for n in out if n['d']==1.0]
            if tgt: tgt[-1]['d']=2.0
        elif ch=='_': out[-1]['d']=1.5
    return out
def respell(word):
    """sílabas latinas -> grafía italiana equivalente, una a una"""
    o=[]
    low=[w.lower() for w in word]
    for k,s in enumerate(low):
        s=''.join(c for c in s if c.isalpha() or unicodedata.combining(c))
        s=s.replace('ae','e').replace('oe','e').replace('æ','e').replace('j','i').replace('y','i').replace('ý','í').replace('th','t')
        if strip(''.join(low)).startswith('mihi'): s=['mi','chi'][k]
        else: s=re.sub(r'^h','',s)
        if strip(s)=='ti' and k>0 and k+1<len(low) and strip(low[k+1])[:1] in 'aeiou': s='zi'
        s=s.translate(str.maketrans('áéíóú','àèìòù'))
        o.append(s)
    return o
def load(fn):
    t=open(fn).read().split('%%')[1]
    toks=re.findall(r'([^()]*)\(([^)]*)\)',t)
    st=[];cur=[[]];
    for txt,g in toks:
        if g=='c4': continue
        if g==';': cur.append([]);continue
        if g=='::': st.append(cur);cur=[[]];continue
        new=txt[:1].isspace() or not cur[-1]
        if new: cur[-1].append([])
        cur[-1][-1].append((txt.strip(),neume(g)))
    return st
def strophes():
    st=load(SRC+'c1198.gabc')
    # 18 = Lacrimosa + Judicandus ; 19 = Pie Jesu + Amen
    st=st[:17]+[st[17]+st[18]]+[st[19]+st[20]]
    out=[]
    for i,s in enumerate(st):
        ph=[]
        for p in s:
            syl=[]
            for w in p:
                rs=respell([x[0] for x in w])
                for k,((t,n),r) in enumerate(zip(w,rs)):
                    syl.append(dict(t=t.replace(' ',''),r=r,n=n,w0=k==0))
            ph.append(syl)
        out.append(ph)
    return out
if __name__=='__main__':
    a=load(SRC+'c1198.gabc');b=load(SRC+'c3441.gabc')
    f=lambda x:[[[ [n['s'] for n in y[1]] for w in p for y in w] for p in s] for s in x]
    print('estrofas gabc',len(a),len(b),'alturas idénticas entre ediciones:',f(a)==f(b))
    S=strophes()
    g=lambda s:[[n['s'] for n in y['n']] for p in s for y in p]
    fam='AABBCC'*2+'AABBC'
    ref={'A':0,'B':2,'C':4}
    for i in range(17): 
        same=[n for y in g(S[i]) for n in y]==[n for y in g(S[ref[fam[i]]]) for n in y]
        print(i+1,fam[i],same,end=' | ')
    print()
    for i,s in enumerate(S):
        print(i+1,' / '.join(' '.join(('' if y['w0'] else '-')+y['r'] for y in p) for p in s).replace(' -','-'))
    print('notas',sum(len(y['n']) for s in S for p in s for y in p),'tiempo base',sum(n['d'] for s in S for p in s for y in p for n in y['n']))
