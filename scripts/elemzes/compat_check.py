import sys, json, pickle, hashlib, numpy as np, sklearn
sys.path.insert(0, 'scripts')
import train_policy as tp
from train_baseline import load_dialogs, apply_asr
from train_tactic import load_stage1
POL = sys.argv[1] if len(sys.argv) > 1 else 'models/final/policy/policy.pkl'
det = pickle.loads(open(POL, 'rb').read())
pre = load_stage1('results/hubert_v2_tags_ens_turn_probs_asr.jsonl')
q, r = tp.load_stage1_extra('results/hubert_v2_req_ens_turn_probs_asr.jsonl')
if det.pre is not None: det.pre = pre
if det.pre_q is not None: det.pre_q = q
D = apply_asr(load_dialogs('data/v2/raw/*.jsonl'), 'data/asr/*.jsonl')
D = sorted([d for d in D if d['id'] in pre], key=lambda d: d['id'])[:300]
S = {d['id']: [round(float(x), 6) for x in det.score(d)[0]] for d in D}
h = hashlib.sha256(json.dumps(S, sort_keys=True).encode()).hexdigest()
v = np.array([max(s) for s in S.values()])
print('sklearn', sklearn.__version__, '| hívás', len(S), '| max-pontszám átlag', round(float(v.mean()), 6), '| ujjlenyomat', h[:16])
json.dump(S, open(f'compat_scores_{sklearn.__version__}.json', 'w'))
