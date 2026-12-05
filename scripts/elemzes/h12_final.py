exec(open('analyze.py').read().split("names=['AUC'")[0])
names=['AUC','≤5%','≤1%']
def pr(t,r):
    b,lo,hi,p=r
    print(t,' | '.join(f"{n} {b[i]:+.3f} [{lo[i]:+.3f}; {hi[i]:+.3f}]"+(f" p={p[i]:.4f}" if p is not None else '') for i,n in enumerate(names)))
A=mx(L('scores_hybridA_asr.json')); C=mx(L('scores_hybridC_asr.json')); B=mx(L('scores_hybridB_asr.json'))
pr('hybC  ',boot(C)); pr('H2 C−A',boot(A,C)); pr('B−A   ',boot(A,B))
ab=json.load(open('abl_scores_final.json')); ab={k:{i:np.array(v) for i,v in vv.items()} for k,vv in ab.items()}
T=mx(ab['tact']); P=mx(ab['policy']); Bo=mx(ab['both'])
for n,s in (('tact',T),('policy',P),('both',Bo)): pr(n.ljust(6),boot(s))
pr('H1 P−T',boot(T,P)); pr('both−P',boot(P,Bo))
