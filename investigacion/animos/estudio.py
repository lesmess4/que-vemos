"""Estudio de selección y orden de los ánimos (29-dic). Solo lee datos; no escribe en web/ ni cambia producción.
Uso: python3 -I investigacion/animos/estudio.py > investigacion/animos/resultados.txt"""
import os,sys,json,numpy as np
AQ=os.path.dirname(os.path.abspath(__file__)); B=os.path.dirname(os.path.dirname(AQ)); sys.path.insert(0,B+'/semantica')
import animos as A,vectores
an=[a for g in A.leer() for a in g['animos']]; ids=[a['id'] for a in an]; J={i:k for k,i in enumerate(ids)}
vectores.usar('harrier'); pos,X=vectores.cargar()
films={x['slug']:x for x in json.load(open(B+'/data/films.json')).values()}; recs={r['u']:r for r in json.load(open(B+'/web/recs.json'))}
R=[u for u,r in recs.items() if not r.get('cc') and films.get(u,{}).get('tmdb') in pos]; F=[films[u] for u in R]; ix={u:i for i,u in enumerate(R)}
V=X[[pos[f['tmdb']] for f in F]]; G=[set(f.get('genres') or []) for f in F]; T=[set(f.get('themes') or []) for f in F]; con=np.array([bool(t) for t in T])
Q,_=A.consultas(an); S=A.puntuar(an,Q,V,G,T); SEM=A.puntuar([{} for _ in an],Q,V,G,T); GEN=np.isfinite(S)
SEL=[A.elegir(a,S[:,j],R) for j,a in enumerate(an)]
rr=[recs[u] for u in R]; P=np.array([r['p'] for r in rr],float); BASE={'Filmin','Netflix','Amazon Prime Video','Movistar Plus+'}
VIS=np.array([r['va'] is None and r['vb'] is None and bool(set(r['sp'])&BASE) and not r['qa'] and not r['qb'] and min(r['a'],r['b'])>=3 and 'documentary' not in r['g'] for r in rr])
name=lambda i:(rr[i].get('te') or rr[i]['t'])
def pct(v): return (np.argsort(np.argsort(v,kind='stable'),kind='stable'))/max(1,len(v)-1)
def lin(v): a,b=np.percentile(v,[5,95]); return np.clip((v-a)/(b-a),0,1)
def orden(lista,enc,w,f=pct):
    L=np.array(lista); 
    if w is None: k=P[L]
    else: k=w*f(enc[L])+(1-w)*f(P[L])+1e-6*P[L]
    return [int(i) for i in L[np.argsort(-k,kind='stable')] if VIS[i]]
SEIS=['ligera','abrazo','llorar','tension','cabeza','romcom']; W=[('actual',None),('50/50',.5),('65/35',.65),('80/20',.8)]
def tabla(titulo,sel,enc,ani=SEIS,W=W):
    print('\n=====',titulo)
    for a in ani:
        j=J[a]; print(f"\n## {an[j]['texto']}  lista {len(sel[j])}, disponibles {sum(VIS[i] for i in sel[j])}")
        for n,w in W:
            o=orden(sel[j],enc[:,j],w)[:10]; print(f'  {n:7}',' | '.join(f'{name(i)} {P[i]:.1f}' for i in o))
if __name__=='__main__':
    print('candidatas',len(R),'sin temáticas',(~con).sum()); print('disponibles por ánimo',{ids[j]:int(sum(VIS[i] for i in s)) for j,s in enumerate(SEL)})
    tabla('1. ORDEN (misma lista actual)',SEL,S)
    print('\nResumen de las 10 primeras, media de los 33 ánimos')
    for n,w in W:
        o=[orden(s,S[:,j],w)[:10] for j,s in enumerate(SEL)]; b=[orden(s,S[:,j],None)[:10] for j,s in enumerate(SEL)]; l=[orden(s,S[:,j],w,lin)[:10] for j,s in enumerate(SEL)]
        e=[pct(S[np.array(s),j]) for j,s in enumerate(SEL)]; ep=np.mean([np.mean([e[j][SEL[j].index(i)] for i in q]) for j,q in enumerate(o)])
        print(f"  {n}: nota media {np.mean([P[i] for q in o for i in q]):.2f}, percentil de encaje {ep:.2f}, comunes con el actual {np.mean([len(set(x)&set(y)) for x,y in zip(o,b)]):.1f}/10, comunes con escala lineal {np.mean([len(set(x)&set(y)) for x,y in zip(o,l)]):.1f}/10, por ánimo distinto {len({i for q in o for i in q})}")
    # 2 sin temáticas
    print('\n===== 2. SIN TEMÁTICAS'); nr=np.array([f.get('n_ratings') or 0 for f in F]); print('mediana de notas LB: con',np.median(nr[con]),'sin',np.median(nr[~con]),'| disponibles',int((VIS&con).sum()),int((VIS&~con).sum()))
    SEL2,S2=[],S.copy(); pa,pb,ra,rb,na,nb=[],[],[],[],0,0; va=vb=0
    for j,a in enumerate(an):
        s=np.array(SEL[j]); c=s[con[s]]; thr=np.median(SEM[c,j]); fu=set(a.get('fuera',[]))
        ad=[i for i in np.where(~con&GEN[:,j]&(SEM[:,j]>=thr))[0] if R[i] not in fu]
        cs=np.sort(SEM[c,j]); ts=np.sort(S[c,j])          # misma escala: percentil semántico -> encaje equivalente
        S2[ad,j]=np.interp(np.searchsorted(cs,SEM[ad,j])/len(cs),np.linspace(0,1,len(ts)),ts)
        SEL2.append(list(c)+[int(i) for i in ad]); old=[i for i in s if not con[i]]
        na+=len(old); nb+=len(ad); va+=sum(VIS[i] for i in old); vb+=sum(VIS[i] for i in ad)
        cut=S[s,j].min(); m=con&GEN[:,j]; real=np.zeros(len(R),bool); real[c]=True
        for th,p,r in((cut,pa,ra),(thr,pb,rb)):
            q=m&(SEM[:,j]>=th); 
            if q.sum(): p.append(real[q].mean())
            r.append(real[q].sum()/max(1,real.sum()))
    print(f'entradas sin temáticas (suma de ánimos): actual {na} (disponibles {va}) -> regla {nb} (disponibles {vb})')
    print(f'contraste ocultando temáticas: actual precisión {np.mean(pa):.2f} recuperadas {np.mean(ra):.2f} | regla precisión {np.mean(pb):.2f} recuperadas {np.mean(rb):.2f}')
    for a in SEIS:
        j=J[a]; q=[i for i in SEL2[j] if not con[i]]; q.sort(key=lambda i:-SEM[i,j]); azar=np.random.default_rng(1).permutation(q)
        print(f"## {an[j]['texto']}: sin temáticas {sum(not con[i] for i in SEL[j])} -> {len(q)}; disponibles {sum(VIS[i] for i in SEL[j])} -> {sum(VIS[i] for i in SEL2[j])}")
        print('   nuevas disponibles:',' | '.join(f'{name(i)} ({rr[i]["y"]}) {P[i]:.1f}' for i in q if VIS[i])[:900]); print('   al azar:',' | '.join(f'{name(i)} ({rr[i]["y"]})' for i in azar[:12]))
    tabla('2b. Orden 50/50 y 65/35 con la regla sin temáticas',SEL2,S2,W=W[1:3])
    # 3 ligera
    print('\n===== 3. COMEDIA LIGERA'); j=J['ligera']; a=an[j]; mas,men=set(a['temas']),set(a['sin_temas']); dr=np.array(['drama' in g for g in G]); nt=np.array([len(t&men) for t in T])
    bs=S[:,j]+1.5*(nt>0); var={'S0 actual':S[:,j],'S1 tristes':bs-np.minimum(1.5*nt,3),'S2 +drama .75':bs-np.minimum(1.5*nt,3)-.75*dr,'S3 +drama 1.5':bs-np.minimum(1.5*nt,3)-1.5*dr}; l0=set(SEL[j])
    for n,y in var.items():
        l=A.elegir(a,y,R); sv=A.elegir({**a,'fuera':[]},y,R); rk={R[i]:k+1 for k,i in enumerate(sv)}
        print(f"\n{n}: lista {len(l)}, dramas {sum(dr[i] for i in l)}, con temática triste {sum(nt[i]>0 for i in l)}, disponibles {sum(VIS[i] for i in l)}; puesto de encaje: apartment {rk.get('the-apartment')}, toni {rk.get('toni-erdmann')}, king {rk.get('the-king-of-comedy')}")
        print('   salen:',' | '.join(f'{name(i)}{"*" if VIS[i] else ""}' for i in sorted(l0-set(l),key=lambda i:-P[i]))); print('   entran:',' | '.join(f'{name(i)}{"*" if VIS[i] else ""}' for i in sorted(set(l)-l0,key=lambda i:-P[i]))[:900])
        for w in (None,.5,.65): print(f'   top10 {w}:',' | '.join(f'{name(i)} {P[i]:.1f}' for i in orden(l,y,w)[:10]))
    # 4 referencias
    print('\n===== 4. REFERENCIAS'); E=json.load(open(AQ+'/etiquetas.json')); por={}
    for f in films.values(): por[f"{f['name']} ({f['year']})"]=f
    mu=np.stack([X[k] for k in pos.values()]); rng=np.random.default_rng(29)
    def auc(p,n): return np.mean([(x>y)+.5*(x==y) for x in p for y in n])
    for m in ('ligera','abrazo','cabeza'):
        j=J[m]; a=an[j]; L=[]; fal=[]
        for y,k in((1,'pos'),(0,'neg')):
            for t in E[m][k]:
                f=por.get(t); (L.append((f,y)) if f and f.get('tmdb') in pos else fal.append(t))
        Xf=X[[pos[f['tmdb']] for f,_ in L]]; y=np.array([v for _,v in L]); D=[set(f.get('directors') or []) for f,_ in L]
        def esc(fn): c=fn(V); return lambda Z:(fn(Z)-c.mean())/c.std()
        cs=V@Q.T; qm,qs=cs.mean(0),cs.std(0); hub=lambda Z:(lambda z:z[:,j]-z.mean(1))((Z@Q.T-qm)/qs); hs=hub(V); fr=lambda Z:hub(Z)/hs.std()
        th=np.array([min(len(set(f.get('themes') or [])&set(a['temas'])),2)-1.5*bool(set(f.get('themes') or [])&set(a.get('sin_temas',[]))) for f,_ in L])
        res=[]; 
        for _ in range(200):
            p=rng.permutation(np.where(y==1)[0])[:8]; n=rng.permutation(np.where(y==0)[0])[:8]; ref=set(p)|set(n); dd=set().union(*(D[i] for i in ref)); te=[i for i in range(len(L)) if i not in ref and not D[i]&dd]
            tp=[i for i in te if y[i]]; tn=[i for i in te if not y[i]]; r=esc(lambda Z:Z@(Xf[p].mean(0)-Xf[n].mean(0)))(Xf); f0=fr(Xf)
            res.append([auc(s[tp],s[tn]) for s in (f0,r,(f0+r)/2,f0+th,(f0+r)/2+th)])
        res=np.array(res); d=res[:,4]-res[:,3]
        print(f"## {a['texto']}: etiquetadas {y.sum()}+{(1-y).sum()}, no encontradas {fal}\n   AUC medio: frases {res[:,0].mean():.2f} | referencias {res[:,1].mean():.2f} | frases+ref {res[:,2].mean():.2f} | frases+temáticas (actual) {res[:,3].mean():.2f} | todo {res[:,4].mean():.2f}; todo−actual {d.mean():+.3f}, repartos p10–p90 {np.percentile(d,10):+.2f}..{np.percentile(d,90):+.2f}")
        p=[i for i in range(len(L)) if y[i]]; n=[i for i in range(len(L)) if not y[i]]; full=esc(lambda Z:Z@(Xf[p].mean(0)-Xf[n].mean(0)))(V); mix=(SEM[:,j]+full)/2+(S[:,j]-SEM[:,j]); mix[~GEN[:,j]]=-np.inf
        etiq={f['slug'] for f,_ in L}; l=[i for i in A.elegir(a,mix,R) if R[i] not in etiq]; l0=[i for i in SEL[j] if R[i] not in etiq]
        print('   salen:',' | '.join(name(i) for i in sorted(set(l0)-set(l),key=lambda i:S[i,j])[:14])); print('   entran:',' | '.join(name(i) for i in sorted(set(l)-set(l0),key=lambda i:-mix[i])[:14]))
    # 5 añadidos DESPUÉS de ver lo anterior (exploratorio)
    print('\n===== 5. POSTERIOR: umbral más exigente y ligera con etiquetas')
    por={f"{f['name']} ({f['year']})":f for f in films.values()}; E=json.load(open(AQ+'/etiquetas.json'))
    for q in (50,75,90):
        pr,nn,vv,det=[],0,0,{}
        for j,a in enumerate(an):
            s=np.array(SEL[j]); c=s[con[s]]; thr=np.percentile(SEM[c,j],q); m=con&GEN[:,j]&(SEM[:,j]>=thr); real=np.zeros(len(R),bool); real[c]=True; fu=set(a.get('fuera',[]))
            ad=[i for i in np.where(~con&GEN[:,j]&(SEM[:,j]>=thr))[0] if R[i] not in fu]; pr.append(real[m].mean()); nn+=len(ad); vv+=sum(VIS[i] for i in ad); det[ids[j]]=(round(float(pr[-1]),2),len(ad),int(sum(VIS[i] for i in ad)))
        print(f'  umbral p{q}: precisión {np.mean(pr):.2f} (mín {min(pr):.2f}), entradas {nn}, disponibles {vv}; '+str({k:det[k] for k in SEIS}))
        if q==75: print('   peores',sorted(det.items(),key=lambda x:x[1][0])[:6]); 
        if q==75:
            for m in SEIS:
                j=J[m]; s=np.array(SEL[j]); thr=np.percentile(SEM[s[con[s]],j],75); print('   ',m,' | '.join(f'{name(i)} ({rr[i]["y"]})' for i in np.where(~con&GEN[:,j]&(SEM[:,j]>=thr)&VIS)[0]))
    lp=[ix[por[t]['slug']] for t in E['ligera']['pos'] if t in por and por[t]['slug'] in ix]; ln=[ix[por[t]['slug']] for t in E['ligera']['neg'] if t in por and por[t]['slug'] in ix]
    lp=[i for i in lp if GEN[i,J['ligera']]]; ln=[i for i in ln if GEN[i,J['ligera']]]
    for n,y in var.items(): l=set(A.elegir({**an[J['ligera']],'fuera':[]},y,R)); print(f'  {n}: AUC {auc(y[lp],y[ln]):.2f}; dentro {sum(i in l for i in lp)}/{len(lp)} ligeras y {sum(i in l for i in ln)}/{len(ln)} no ligeras', [name(i) for i in ln if i in l])
