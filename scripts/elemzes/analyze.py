import sys, json, numpy as np
sys.path.insert(0,'scripts')
from train_baseline import load_dialogs, apply_asr
from groups import dialog_group
from sklearn.metrics import roc_auc_score
d = load_dialogs('data/v2/raw/*.jsonl'); d = apply_asr(d,'data/asr/whisper-small-hu-ct2.jsonl')
R='results/'
def L(f): return {k:np.array(v,float) for k,v in json.load(open(R+f if not f.startswith('/') else f)).items()}
ens=L('scores_policy_hubT_hubQ_asr_grp_ens.json'); ids=[x['id'] for x in d if x['id'] in ens]
D={x['id']:x for x in d}
y=np.array([D[i]['label']=='scam' for i in ids],int)
G=np.array([dialog_group(D[i]) for i in ids]); ug=np.unique(G); gidx=[np.nonzero(G==g)[0] for g in ug]
print('hívás',len(ids),'csoport',len(ug))
def mx(sc): return np.array([sc[i].max() for i in ids])
def rec_at(yy,s,fp):
    neg=np.sort(s[yy==0]); thr=np.quantile(neg,1-fp,method='higher') if len(neg) else 1
    # threshold so that FP rate <= fp
    k=int(np.floor(fp*len(neg))); thr=np.sort(neg)[::-1][k] if k<len(neg) else -1
    return float(np.mean(s[yy==1]>thr))
def met(yy,s): return np.array([roc_auc_score(yy,s),rec_at(yy,s,0.05),rec_at(yy,s,0.01)])
def boot(sa, sb=None, B=2000, seed=0):
    rng=np.random.default_rng(seed); base=met(y,sb)-met(y,sa) if sb is not None else met(y,sa); acc=[]
    for _ in range(B):
        idx=np.concatenate([gidx[j] for j in rng.integers(0,len(gidx),len(gidx))])
        yy=y[idx]
        if yy.min()==yy.max(): continue
        acc.append(met(yy,sb[idx])-met(yy,sa[idx]) if sb is not None else met(yy,sa[idx]))
    acc=np.array(acc); lo,hi=np.percentile(acc,[2.5,97.5],axis=0)
    p=np.mean(acc<=0,axis=0) if sb is not None else None
    return base,lo,hi,p
names=['AUC','≤5%','≤1%']
def pr(t,r):
    b,lo,hi,p=r
    print(t, ' | '.join(f"{n} {b[i]:+.3f} [{lo[i]:+.3f}; {hi[i]:+.3f}]"+(f" p={p[i]:.4f}" if p is not None else '') for i,n in enumerate(names)))
s42=mx(L('scores_policy_hubT_hubQ_asr_grp.json')); E=mx(ens)
pr('ens   ',boot(E)); pr('s42   ',boot(s42))
for s in ('_s43','_s44'): pr('s'+s[2:]+'   ',boot(mx(L(f'scores_policy_hubT_hubQ_asr_grp{s}.json'))))
A=mx(L('scores_hybridA_asr.json')); C=mx(L('scores_hybridC_asr.json')); Bh=mx(L('scores_hybridB_asr.json'))
pr('hybA  ',boot(A)); pr('hybC  ',boot(C)); pr('H2 C−A',boot(A,C)); pr('B−A   ',boot(A,Bh))
ab=json.load(open('abl_scores.json')); ab={k:{i:np.array(v) for i,v in vv.items()} for k,vv in ab.items()}
T=mx(ab['tact']); P=mx(ab['policy']); Bo=mx(ab['both'])
print('repro both AUC',round(roc_auc_score(y,Bo),4),'vs s42',round(roc_auc_score(y,s42),4),'max abs diff',float(np.max(np.abs(Bo-s42))))
pr('H1 policy−tact',boot(T,P)); pr('both−policy   ',boot(P,Bo)); pr('ens−s42       ',boot(s42,E))
# Holm over H1,H2 (one-sided p on AUC)
import yaml, collections
tax=yaml.safe_load(open('data_spec/taxonomy.yaml',encoding='utf-8'))
def nm(s):
    for k in ('scam_scenarios','legit_scenarios'):
        if s in tax.get(k,{}): v=tax[k][s]; return (v.get('name') or v.get('hu') or v.get('title') or str(v)[:60]) if isinstance(v,dict) else str(v)
    return s
neg=np.sort(E[y==0])[::-1]; thr5=neg[int(0.05*len(neg))]; thr1=neg[int(0.01*len(neg))]
print('\nküszöb 5%:',round(thr5,3),' 1%:',round(thr1,3))
for t,thr in (('5%',thr5),('1%',thr1)):
    det=early=0; leads=[]
    for i in ids:
        x=D[i]
        if x['label']!='scam': continue
        s=ens[i]; h=np.nonzero(s>thr)[0]
        if len(h):
            det+=1; c=x['critical_turn']; early+= h[0]<=c; leads.append(c-h[0])
    ns=int(y.sum()); print(f"H3 @{t}: felismert {det/ns:.3f}, riasztás ≤ kritikus kérés {early/ns:.3f} (a felismertek {early/det:.3f}-a), előny medián {np.median(leads)} megszólalás, ≥2 megsz. előny: {np.mean(np.array(leads)>=2):.2f}")
print('\nCsalástípusonként (ens, 5%-os küszöb) és FP valódi típusonként:')
by=collections.defaultdict(list)
for i,s in zip(ids,E): by[D[i]['scenario']].append((D[i]['label'],s))
for sc in sorted(by):
    v=by[sc]; lab=v[0][0]; arr=np.array([s for _,s in v])
    if lab=='scam': print(f"  {sc} {nm(sc)[:45]:45s} n={len(arr):3d} felismerés {np.mean(arr>thr5):.2f}")
for sc in sorted(by):
    v=by[sc]; lab=v[0][0]; arr=np.array([s for _,s in v])
    if lab=='legit': print(f"  {sc} {nm(sc)[:45]:45s} n={len(arr):3d} téves riasztás {np.mean(arr>thr5):.2f}")
