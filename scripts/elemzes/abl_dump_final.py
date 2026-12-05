import sys, json, time
sys.path.insert(0, 'scripts')
import train_policy as tp
from train_baseline import load_dialogs, apply_asr
tp.GROUP = True
pre = tp.load_stage1('results/hubert_v2_tags_ens_turn_probs_asr.jsonl')
q, r = tp.load_stage1_extra('results/hubert_v2_req_ens_turn_probs_asr.jsonl')
d = load_dialogs('data/v2/raw/*.jsonl'); d = apply_asr(d, 'data/asr/whisper-small-hu-ct2.jsonl')
d = [x for x in d if x['id'] in pre]
print(len(d))
out = {}
for name, use in (("tact", ("tactic",)), ("policy", ("policy",)), ("both", ("tactic", "policy"))):
    t = time.time()
    sc, _, _ = tp.run_cv(d, pre, use, 42, pre_q=q, pre_r=r)
    out[name] = {k: [float(x) for x in v] for k, v in sc.items()}
    print(name, round(time.time() - t), 's', flush=True)
json.dump(out, open('abl_scores_final.json', 'w'))
