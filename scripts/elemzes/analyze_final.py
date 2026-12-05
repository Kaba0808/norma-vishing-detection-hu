import sys, json, numpy as np, collections, yaml
sys.path.insert(0,'scripts')
exec(open('analyze.py').read().split("names=['AUC'")[0].replace("ens=L('scores_policy_hubT_hubQ_asr_grp_ens.json')","ens=L('scores_policy_hubT_hubQ_asr_grp_final.json')"))
names=['AUC','≤5%','≤1%']
def pr(t,r):
    b,lo,hi,p=r
    print(t,' | '.join(f"{n} {b[i]:.3f} [{lo[i]:.3f}; {hi[i]:.3f}]"+(f" p={p[i]:.4f}" if p is not None else '') for i,n in enumerate(names)))
E=mx(ens); pr('FINAL ',boot(E))
# fixed DEV threshold tau5 from meta
tau5,tau10=0.8157,0.7605
for t,thr in (('τ5',tau5),('τ10',tau10)):
    det=early=0; leads=[]; fp=0
    for i in ids:
        x=D[i]; s=ens[i]; h=np.nonzero(s>=thr)[0]
        if x['label']=='scam':
            if len(h): det+=1; c=x['critical_turn']; early+=h[0]<=c; leads.append(c-h[0])
        else: fp+= len(h)>0
    ns=int(y.sum()); nl=len(ids)-ns
    print(f"{t}={thr}: felismerés {det/ns:.3f}, téves {fp/nl:.3f}, ≤krit {early/ns:.3f} (felismertek {early/det:.3f}), előny medián {np.median(leads)}, ≥1 megsz. előny {np.mean(np.array(leads)>=1):.2f}")
tax=yaml.safe_load(open('data_spec/taxonomy.yaml',encoding='utf-8'))
by=collections.defaultdict(list)
for i,s in zip(ids,E): by[D[i]['scenario']].append((D[i]['label'],s))
print('típusonként @τ5:')
print('  '+' · '.join(f"{sc} {np.mean(np.array([s for _,s in v])>=tau5):.2f}" for sc,v in sorted(by.items()) if v[0][0]=='scam'))
print('  '+' · '.join(f"{sc} {np.mean(np.array([s for _,s in v])>=tau5):.2f}" for sc,v in sorted(by.items()) if v[0][0]=='legit'))
# G6-style: final REF-O vs previous model on REF-O
fo=L('scores_policy_hubT_hubQ_asr_grp_final_refO.json'); pv=L('prev/scores_policy_hubT_hubQ_asr_grp_600_v3.json')
rid=[i for i in ids if i in fo and i in pv]; print('REF-O közös',len(rid))
sel=np.array([i in fo and i in pv for i in ids])
yy=y[sel]; Gs=G[sel]; a=np.array([pv[i].max() for i in np.array(ids)[sel]]); b=np.array([fo[i].max() for i in np.array(ids)[sel]])
gi=[np.nonzero(Gs==g)[0] for g in np.unique(Gs)]
rng=np.random.default_rng(0); base=met(yy,b)-met(yy,a); acc=[]
for _ in range(2000):
    idx=np.concatenate([gi[j] for j in rng.integers(0,len(gi),len(gi))]); 
    acc.append(met(yy[idx],b[idx])-met(yy[idx],a[idx]))
acc=np.array(acc); lo,hi=np.percentile(acc,[2.5,97.5],axis=0)
print('végső − előző (REF-O):',' | '.join(f"{n} {base[k]:+.3f} [{lo[k]:+.3f}; {hi[k]:+.3f}]" for k,n in enumerate(names)), '| előző AUC',round(met(yy,a)[0],3),'végső',round(met(yy,b)[0],3))
