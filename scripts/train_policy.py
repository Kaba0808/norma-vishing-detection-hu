"""Norma-tudatos csalásfelismerő (v2 címkék): KI kér + MIT kér + milyen NYOMÁS alatt.

A v1 taktikamodellhez képest három új összetevő:
  1. Hívószerep-felismerő: a hívó eddigi megszólalásaiból becsli, kinek adja ki magát
     (BANK, AUTHORITY, PERSONAL, COMPANY, TECH, INVESTMENT, OTHER).
  2. Kéréstípus-valószínűségek minden megszólalásra (ártalmatlan típusokkal együtt: személyes megjelenés,
     önkiszolgálás a hivatalos appban, ismert félnek fizetés, szívesség).
  3. Normasértés: szerep × kéréstípus → data_spec/policy_v2.yaml (nyilvános intézményi állításokból, NEM tanult).
     „Banknak mondja magát és SMS-kódot kér” = 1,0; „rokon pénzt kér” = 0,5; „bank behív a fiókba” = 0.
A 2. lépcső (logisztikus regresszió) a taktikák mellett ezeket kapja. Minden 1. lépcsős kimenet a tanításhoz
belső keresztvalidációból jön (out-of-fold), szivárgásmentesen. A hívásirány (ki kezdeményezte) ismert jel.

Használat:
    py scripts/build_v2.py                                   # egyszer: v2 címkék
    py scripts/train_policy.py --text asr                    # TF-IDF 1. lépcső
    py scripts/train_policy.py --text asr --stage1 results/hubert_v2_turn_probs_asr.jsonl
    py scripts/train_policy.py --text asr --loso
    py scripts/train_policy.py --text asr --ablation         # mit ad hozzá az egyes összetevő
    py scripts/train_policy.py --text asr --stage1 results/hubert_v2_tags_turn_probs_asr.jsonl,results/hubert_v2_req_turn_probs_asr.jsonl
    py scripts/train_policy.py --text asr --stage1 tfidf,results/hubert_v2_req_turn_probs_asr.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, evaluate, load_dialogs, load_timing, print_table  # noqa: E402
from groups import cv_split  # noqa: E402
from stats import bootstrap_ci, f_latency  # noqa: E402

GROUP = False   # --group: az ikerpárok ugyanabba a foldba kerülnek (külső és belső CV-ben is)
from train_tactic import FEATS, J, REQ_HU, TAG_HU, TAGS, TacticModel, load_stage1, prefix_features, turn_input  # noqa: E402

POL = yaml.safe_load((ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8"))
ROLES, RTYPES = POL["roles"], POL["request_types"]
ROLE_HU = {"BANK": "bank", "AUTHORITY": "hatóság", "PERSONAL": "ismerős/rokon", "COMPANY": "cég/szolgáltató",
           "TECH": "informatikai segítség", "INVESTMENT": "befektetési cég", "OTHER": "egyéb"}
ROLE_DAT = {"BANK": "a bank munkatársának", "AUTHORITY": "hatóságnak", "PERSONAL": "ismerősnek/rokonnak",
            "COMPANY": "cégnek/szolgáltatónak", "TECH": "informatikai segítségnek", "INVESTMENT": "befektetési cégnek",
            "OTHER": "egyéb szereplőnek"}
REQ_HU = {**REQ_HU, "VISIT_IN_PERSON": "személyes megjelenés", "SELF_SERVICE": "önkiszolgálás hivatalos csatornán",
          "PAY_KNOWN": "fizetés ismert félnek", "FAVOR": "szívesség"}


def policy_matrix() -> np.ndarray:
    M = np.full((len(ROLES), len(RTYPES)), float(POL["default"]))
    for r, row in POL["matrix"].items():
        for t, v in row.items():
            M[ROLES.index(r), RTYPES.index(t)] = v
    for t in POL["benign_everywhere"]:
        M[:, RTYPES.index(t)] = 0.0
    return M


M_POL = policy_matrix()


def remote_prefix_texts(d: dict) -> list[str]:
    """Turnönként: a hívó eddigi összes megszólalása (a szerep becsléséhez)."""
    out, acc = [], []
    for t in d["turns"]:
        if t["speaker"] == "remote":
            acc.append(t["text"])
        out.append(" ".join(acc[:2]))   # a bemutatkozás (első 2 hívói megszólalás) – a későbbi „bankszámla”-beszéd zavar
    return out


def text_vectorizer():
    """Betű- és szó-n-gramok együtt: a betű-n-gram bírja az ASR-hibákat, a szó-n-gram a jelentést."""
    from sklearn.pipeline import FeatureUnion
    return FeatureUnion([("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2)),
                         ("w", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=1))])


class RoleModel:
    def fit(self, dialogs):
        X, y = [], []
        for d in dialogs:
            for k, s in enumerate(remote_prefix_texts(d)):
                if s:
                    X.append(s)
                    y.append(d["caller_role"])
        self.vec = text_vectorizer()
        self.clf = LogisticRegression(C=4.0, class_weight="balanced", max_iter=3000).fit(self.vec.fit_transform(X), y)
        self.idx = [list(self.clf.classes_).index(r) if r in self.clf.classes_ else None for r in ROLES]
        return self

    def predict(self, d) -> np.ndarray:
        texts = remote_prefix_texts(d)
        R = np.full((len(texts), len(ROLES)), 1.0 / len(ROLES))
        rows = [i for i, s in enumerate(texts) if s]
        if rows:
            P = self.clf.predict_proba(self.vec.transform([texts[i] for i in rows]))
            R[rows] = np.column_stack([P[:, j] if j is not None else np.zeros(len(rows)) for j in self.idx])
        return R


class ReqTypeModel:
    class_weight = "balanced"

    def fit(self, dialogs):
        X, y = [], []
        for d in dialogs:
            for i, t in enumerate(d["turns"]):
                if t["speaker"] == "remote" and t.get("request_type"):
                    X.append(turn_input(d, i))
                    y.append(t["request_type"])
        self.vec = text_vectorizer()
        # class_weight: a ritka típusok (PIN, kripto, hitelfelvétel) se vesszenek el – 400 hívásnál +4,7 pont pontosság
        self.clf = LogisticRegression(C=10.0, max_iter=3000, class_weight=self.class_weight).fit(self.vec.fit_transform(X), y)
        self.idx = [list(self.clf.classes_).index(r) if r in self.clf.classes_ else None for r in RTYPES]
        return self

    def predict(self, d) -> np.ndarray:
        Q = np.zeros((len(d["turns"]), len(RTYPES)))
        rows = [i for i, t in enumerate(d["turns"]) if t["speaker"] == "remote"]
        if rows:
            P = self.clf.predict_proba(self.vec.transform([turn_input(d, i) for i in rows]))
            Q[rows] = np.column_stack([P[:, j] if j is not None else np.zeros(len(rows)) for j in self.idx])
        return Q


PFEATS = ["policy_max", "policy_after_pressure", "harm_req_max", "user_initiated"]
HARM = M_POL.max(axis=0)                                  # kéréstípus „legrosszabb esetben” mennyire veszélyes


def policy_features(d: dict, P: np.ndarray, Q: np.ndarray, R: np.ndarray) -> np.ndarray:
    req = P[:, J["REQUEST"]]
    viol = np.einsum("nr,rt,nt->n", R, M_POL, Q)            # várható normasértés turnönként
    pol = req * viol
    cm = np.maximum.accumulate(P, axis=0)
    prev = np.vstack([np.zeros((1, P.shape[1])), cm[:-1]])
    pressure = np.max(prev[:, [J["THREAT"], J["URGENCY"], J["ISOLATION"], J["OBJECTION"]]], axis=1)
    F = np.zeros((len(P), len(PFEATS)))
    F[:, 0] = np.maximum.accumulate(pol)
    F[:, 1] = np.maximum.accumulate(pol * pressure)
    F[:, 2] = np.maximum.accumulate(req * (Q @ HARM))
    F[:, 3] = 1.0 if d.get("initiated_by") == "user" else 0.0
    return F


def load_stage1_extra(path: str):
    """A huBERT v2 kimenetéből a kéréstípus- és szerep-valószínűségek (ha vannak)."""
    pq, pr = {}, {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if "req" in r:
            pq.setdefault(r["id"], {})[r["i"]] = np.array([r["req"].get(t, 0.0) for t in RTYPES])
        if "role" in r:
            pr.setdefault(r["id"], {})[r["i"]] = np.array([r["role"].get(t, 0.0) for t in ROLES])
    return pq or None, pr or None


class PolicyDetector:
    """use: mely jellemzőcsoportok kerüljenek a 2. lépcsőbe ('tactic', 'policy')."""

    def __init__(self, inner_folds=4, seed=0, pre=None, use=("tactic", "policy"), pre_q=None, pre_r=None, stage2="lr"):
        self.inner_folds, self.seed, self.pre, self.use, self.stage2 = inner_folds, seed, pre, use, stage2
        self.pre_q, self.pre_r = pre_q, pre_r

    def _QR(self, d, qm, rm):
        if self.pre_q is not None:
            Q = np.zeros((len(d["turns"]), len(RTYPES)))
            for i, v in self.pre_q.get(d["id"], {}).items():
                Q[i] = v
        else:
            Q = qm.predict(d)
        if self.pre_r is not None:
            R = np.full((len(d["turns"]), len(ROLES)), 1.0 / len(ROLES))
            last = None
            for i in range(len(d["turns"])):
                if i in self.pre_r.get(d["id"], {}):
                    last = self.pre_r[d["id"]][i]
                if last is not None:
                    R[i] = last
        else:
            R = rm.predict(d)
        return Q, R

    def _P(self, d, tm):
        if self.pre is not None:
            P = np.zeros((len(d["turns"]), len(TAGS)))
            for i, p in self.pre.get(d["id"], {}).items():
                P[i] = p
            return P
        return tm.predict_dialog(d)[0]

    def _feats(self, d, P, Q, R):
        parts = []
        if "tactic" in self.use:
            parts.append(prefix_features(P))
        if "policy" in self.use or "gated" in self.use:
            pf = policy_features(d, P, Q, R)
            if "policy" in self.use:
                parts.append(pf)
            if "gated" in self.use:          # a nyomás csak akkor számít, ha már van normasértő kérés (piros szint)
                parts.append(prefix_features(P) * pf[:, :1])
        return np.hstack(parts)

    def fit(self, dialogs):
        y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
        Fs, ys = [], []
        for tr, te in cv_split(dialogs, self.inner_folds, self.seed, GROUP):
            sub = [dialogs[i] for i in tr]
            tm = TacticModel().fit(sub) if self.pre is None else None
            qm = ReqTypeModel().fit(sub) if self.pre_q is None else None
            rm = RoleModel().fit(sub) if self.pre_r is None else None
            for i in te:
                d = dialogs[i]
                F = self._feats(d, self._P(d, tm), *self._QR(d, qm, rm))
                Fs.append(F)
                ys += [y[i]] * len(F)
        if self.stage2 == "hgb":     # nemlineáris 2. lépcső (kölcsönhatásokat is tanul) – csak összevetésre
            from sklearn.ensemble import HistGradientBoostingClassifier
            self.risk = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, l2_regularization=1.0,
                                                       class_weight="balanced", random_state=self.seed)
        else:
            self.risk = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000)
        self.risk.fit(np.vstack(Fs), ys)
        self.tm = TacticModel().fit(dialogs) if self.pre is None else None
        self.qm = ReqTypeModel().fit(dialogs) if self.pre_q is None else None
        self.rm = RoleModel().fit(dialogs) if self.pre_r is None else None
        return self

    def score(self, d):
        P = self._P(d, self.tm)
        Q, R = self._QR(d, self.qm, self.rm)
        return self.risk.predict_proba(self._feats(d, P, Q, R))[:, 1], P, Q, R

    def explain(self, d, tau):
        s, P, Q, R = self.score(d)
        hit = np.nonzero(s >= tau)[0]
        if not len(hit):
            return f"nincs riasztás (max p={s.max():.2f})"
        k = int(hit[0])
        role = ROLES[int(R[k].argmax())]
        best, bi = 0.0, None
        for i in range(k + 1):
            if d["turns"][i]["speaker"] == "remote":
                v = P[i, J["REQUEST"]] * float(R[i] @ M_POL @ Q[i])
                if v > best:
                    best, bi = v, i
        seen = P[: k + 1].max(axis=0)
        tactics = [TAG_HU[t] for t in ("THREAT", "URGENCY", "ISOLATION", "OBJECTION") if seen[J[t]] >= 0.5]
        msg = f"RIASZTÁS a {k}. megszólalásnál (p={s[k]:.2f}): a hívó {ROLE_DAT[role]} mondja magát"
        if bi is not None and best >= 0.3:
            msg += f", és ezt kéri: {REQ_HU[RTYPES[int(Q[bi].argmax())]]} (szokatlan ettől a szereplőtől)"
        if tactics:
            msg += " | nyomás: " + ", ".join(tactics)
        return msg


def recall_at_fp(dialogs, scores, fps=(0.05, 0.10)) -> dict:
    """Küszöbtől független összevetés: a küszöböt úgy választjuk, hogy a valódi hívások legfeljebb fp részén
    legyen riasztás (a hívás alatti legmagasabb pontszám alapján), és megnézzük, a csalások hány %-át fogja meg."""
    lm = np.array([scores[d["id"]].max() for d in dialogs if d["label"] == "legit"])
    sm = np.array([scores[d["id"]].max() for d in dialogs if d["label"] == "scam"])
    out = {}
    for fp in fps:
        k = int(np.floor(fp * len(lm)))                     # ennyi valódi hívás riaszthat
        thr = np.sort(lm)[::-1][k] if k < len(lm) else -np.inf
        out[fp] = {"felismeres": float(np.mean(sm > thr)), "teves": float(np.mean(lm > thr)), "kuszob": float(thr)}
    return out


def fmt_fp(r: dict) -> str:
    return " | ".join(f"{v['felismeres']:>4.0%} ({v['teves']:.0%} téves mellett)" for v in r.values())


REF_SCORES = {}      # --extra-test: a REF-O változat pontszámai (ugyanaz a fold-modell)


def _cv_fold(dialogs, tr, te, pre, use, seed, pre_q, pre_r, stage2="lr", group=False, ref=None):
    global GROUP
    GROUP = group                                   # a párhuzamos folyamatokban is érvényes legyen
    det = PolicyDetector(seed=seed, pre=pre, use=use, pre_q=pre_q, pre_r=pre_r, stage2=stage2).fit([dialogs[i] for i in tr])
    ref_out = {}
    if ref is not None:
        import copy
        rd, rpre, rq, rr = ref
        det2 = copy.copy(det)                       # ugyanaz a tanult modell, csak az 1. lépcső bemenete a REF-O-é
        det2.pre, det2.pre_q, det2.pre_r = rpre, rq, rr
        for i in te:
            if dialogs[i]["id"] in rd:
                ref_out[dialogs[i]["id"]] = det2.score(rd[dialogs[i]["id"]])[0]
    out = []
    for i in te:
        d = dialogs[i]
        s, P, Q, R = det.score(d)
        first_remote = [k for k, t in enumerate(d["turns"]) if t["speaker"] == "remote"]
        ok = (ROLES[int(R[first_remote[min(1, len(first_remote) - 1)]].argmax())] == d["caller_role"]) if first_remote else None
        out.append((i, s, ok, det.explain(d, 0.7)))
    return out, ref_out


def run_cv(dialogs, pre, use, seed, folds=5, pre_q=None, pre_r=None, stage2="lr", ref=None):
    """A 5 fold párhuzamosan fut a gép összes CPU-magján (Kaggle: 4 mag) – az eredmény azonos a soros futáséval."""
    from joblib import Parallel, delayed
    parts = Parallel(n_jobs=-1)(delayed(_cv_fold)(dialogs, tr, te, pre, use, seed, pre_q, pre_r, stage2, GROUP, ref)
                                for tr, te in cv_split(dialogs, folds, seed, GROUP))
    scores, expl, role_acc = {}, [], []
    REF_SCORES.clear()
    for part, ref_out in parts:
        REF_SCORES.update(ref_out)
        for i, s, ok, ex in part:
            scores[dialogs[i]["id"]] = s
            if ok is not None:
                role_acc.append(ok)
            expl.append((dialogs[i], ex))
    return scores, expl, float(np.mean(role_acc))


def save_final(args, dialogs, scores, res, pre, pre_q, pre_r):
    """A befagyasztandó 2. lépcső: tanítás a teljes korpuszon + a DEV-en rögzített küszöbök + kivonatok."""
    import hashlib
    import pickle
    out = Path(args.final)
    out.mkdir(parents=True, exist_ok=True)
    lm = np.sort([scores[d["id"]].max() for d in dialogs if d["label"] == "legit"])[::-1]
    tau = {fp: float(lm[int(np.floor(fp * len(lm)))]) for fp in (0.05, 0.10)}
    import train_policy as tp                        # modulnévvel tanítunk, hogy a pickle ne „__main__.…” osztályt tároljon
    tp.GROUP = GROUP
    det = tp.PolicyDetector(seed=args.seed, pre=pre, pre_q=pre_q, pre_r=pre_r, stage2=args.stage2).fit(dialogs)
    det.pre = {} if pre is not None else None        # a DEV 1. lépcsős jóslatai nem kellenek; a holdoutnál cserélődnek
    det.pre_q = {} if pre_q is not None else None
    det.pre_r = {} if pre_r is not None else None
    (out / "policy.pkl").write_bytes(pickle.dumps(det))
    files = [p.strip() for p in (args.stage1 or "").split(",") if p.strip() and p.strip().lower() != "tfidf"]
    meta = {"tau": {"fp05": tau[0.05], "fp10": tau[0.10]}, "group": args.group, "seed": args.seed, "text": args.text,
            "stage2": args.stage2, "stage1_kind": {"tags": "huBERT" if pre is not None else "TF-IDF",
                                                     "req": "huBERT" if pre_q is not None else "TF-IDF",
                                                     "role": "huBERT" if pre_r is not None else "TF-IDF"},
            "stage1_oof_files": {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files},
            "dev_cv": {"auc": res["auc"], "felismeres_fp05": res["at_fp"][0.05]["felismeres"],
                       "felismeres_fp10": res["at_fp"][0.10]["felismeres"], "n": len(dialogs)},
            "policy_pkl_sha256": hashlib.sha256((out / "policy.pkl").read_bytes()).hexdigest()}
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nVÉGSŐ 2. lépcső mentve: {out}  | τ(5%) = {tau[0.05]:.4f}, τ(10%) = {tau[0.10]:.4f}"
          f"  | policy.pkl SHA-256: {meta['policy_pkl_sha256']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    ap.add_argument("--text", choices=["clean", "asr"], default="clean")
    ap.add_argument("--asr", default=str(ROOT / "data" / "asr" / "*.jsonl"))
    ap.add_argument("--stage1", default=None)
    ap.add_argument("--loso", action="store_true")
    ap.add_argument("--ablation", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stage2", choices=["lr", "hgb"], default="lr")
    ap.add_argument("--tag", default="", help="utótag az eredményfájl nevéhez (kísérletekhez)")
    ap.add_argument("--group", action="store_true", help="ikerpárok ugyanabba a foldba (StratifiedGroupKFold)")
    ap.add_argument("--req-unbalanced", action="store_true", help="abláció: kéréstípus-modell súlyozás nélkül (régi)")
    ap.add_argument("--final", default=None,
                    help="VÉGSŐ 2. lépcső: a CV után a teljes korpuszon is tanít, és ide menti (policy.pkl + meta.json); "
                         "a küszöböket (≤5% / ≤10% téves) a CV-pontszámok valódi hívásaiból rögzíti")
    ap.add_argument("--extra-test", default=None,
                    help="REF-O pillanatkép (data/frozen/REF600_ORIGINAL): a fő CV fold-modelljei ezt is pontozzák → "
                         "scores_<tag>_refO.json. Ha --stage1 huBERT-fájl, a mellette lévő *_refO.jsonl kell hozzá.")
    args = ap.parse_args()
    if args.req_unbalanced:
        ReqTypeModel.class_weight = None
    global GROUP
    GROUP = args.group

    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    hard = {k for k, v in tax["legit_scenarios"].items() if v.get("hard")}
    pre, pre_q, pre_r = None, None, None
    for path in (args.stage1.split(",") if args.stage1 else []):   # pl. tags.jsonl,req.jsonl  vagy  tfidf,req.jsonl
        path = path.strip()
        if path.lower() == "tfidf":
            continue                                                 # a taktikákat a TF-IDF modell adja
        if '"probs"' in Path(path).read_text(encoding="utf-8")[:2000]:
            pre = load_stage1(path)
        q, r = load_stage1_extra(path)
        pre_q, pre_r = q or pre_q, r or pre_r
    ref = None
    if args.extra_test:
        from refo import load_refo, refo_path
        rd = load_refo(args.extra_test, args.text)
        rpre, rq, rr = None, None, None
        for path in (args.stage1.split(",") if args.stage1 else []):
            path = path.strip()
            if path.lower() == "tfidf":
                continue
            rp = refo_path(path)
            if not Path(rp).is_file():
                sys.exit(f"--extra-test: hiányzik az 1. lépcső REF-O kimenete: {rp} (train_hubert_v2.py --extra-test …)")
            if pre is not None and '"probs"' in Path(rp).read_text(encoding="utf-8")[:2000]:
                rpre = load_stage1(rp)
            q, r = load_stage1_extra(rp)
            rq, rr = q or rq, r or rr
        for name, m, rm_ in (("taktika", pre, rpre), ("kéréstípus", pre_q, rq), ("szerep", pre_r, rr)):
            if m is not None:
                miss = [i for i in rd if i not in (rm_ or {})]
                if miss:
                    sys.exit(f"--extra-test: a(z) {name} REF-O 1. lépcsőjéből {len(miss)} hívás hiányzik (pl. {miss[:3]})")
        ref = (rd, rpre, rq, rr)
    dialogs = load_dialogs(args.data)
    if args.text == "asr":
        dialogs = apply_asr(dialogs, args.asr)
    ids = pre if pre is not None else pre_q
    if ids is not None:
        dialogs = [d for d in dialogs if d["id"] in ids]
    try:
        timing = load_timing()
    except Exception:
        timing = {}
    s1 = f"taktika: {'huBERT' if pre is not None else 'TF-IDF'}, kéréstípus: {'huBERT' if pre_q is not None else 'TF-IDF'}"
    res_dir = ROOT / "results"
    res_dir.mkdir(exist_ok=True)
    tag = (f"policy_{'hubT_' if pre is not None else ''}{'hubQ_' if pre_q is not None else ''}{args.text}"
           f"{'_hgb' if args.stage2 == 'hgb' else ''}{'_grp' if args.group else ''}"
           f"{f'_s{args.seed}' if args.seed != 42 else ''}{args.tag}")

    if args.ablation:
        print(f"\n=== Ablációs vizsgálat (v2 címkék, 1. lépcső: {s1}, szöveg: {args.text}) ===")
        print(f"{'2. lépcső bemenete':<34} |   AUC | felismerés ≤5% téves mellett | ≤10% téves mellett")
        out = {}
        for name, use in (("csak taktikák", ("tactic",)), ("csak normasértés (ki×mit)", ("policy",)),
                          ("taktikák + normasértés", ("tactic", "policy")),
                          ("normasértés + kapuzott taktikák", ("policy", "gated")),
                          ("mind a három", ("tactic", "policy", "gated"))):
            sc, _, _ = run_cv(dialogs, pre, use, args.seed, pre_q=pre_q, pre_r=pre_r)
            r = evaluate(dialogs, sc, hard, timing)
            r["at_fp"] = recall_at_fp(dialogs, sc)
            out[name] = r
            print(f"{name:<34} | {r['auc']:.3f} | {fmt_fp(r['at_fp'])}")
        (res_dir / f"{tag}_ablation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str),
                                                      encoding="utf-8")
        return

    if args.loso:
        scen = sorted({d["scenario"] for d in dialogs if d["label"] == "scam"})
        legit = [d for d in dialogs if d["label"] == "legit"]
        rng = np.random.default_rng(args.seed)
        out = {}
        print(f"\n=== Ismeretlen csalástípus (LOSO) – norma-tudatos | 1. lépcső: {s1} | szöveg: {args.text} ===")
        print(f"{'kihagyott':>9} | {'n':>3} | " + " | ".join(f"felism. τ={t}" for t in (0.5, 0.7, 0.9)) + " | korai τ=0.7")
        for s in scen:
            test_scam = [d for d in dialogs if d["scenario"] == s]
            idx = rng.permutation(len(legit))
            test_legit = [legit[i] for i in idx[: max(5, len(legit) // 5)]]
            tr = [d for d in dialogs if d not in test_scam and d not in test_legit]
            det = PolicyDetector(seed=args.seed, pre=pre, pre_q=pre_q, pre_r=pre_r).fit(tr)
            sc = {d["id"]: det.score(d)[0] for d in test_scam + test_legit}
            res = evaluate(test_scam + test_legit, sc, hard, timing)
            out[s] = res
            r = res["by_tau"]
            print(f"{s:>9} | {len(test_scam):>3} | " + " | ".join(f"{r[t]['felismeres']:>12.0%}" for t in (0.5, 0.7, 0.9))
                  + f" | {r[0.7]['korai_felismeres']:>10.0%}")
        (res_dir / f"{tag}_loso.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    scores, expl, role_acc = run_cv(dialogs, pre, ("tactic", "policy"), args.seed, pre_q=pre_q, pre_r=pre_r,
                                    stage2=args.stage2, ref=ref)
    if ref is not None:
        cov = [i for i in ref[0] if i in scores]
        lost = sorted(set(ref[0]) - set(REF_SCORES))
        print(f"REF-O pontozva: {len(REF_SCORES)} / {len(ref[0])} hívás" + (f" – HIÁNYZIK {len(lost)}: {lost[:5]}" if lost else ""))
        (res_dir / f"scores_{tag}_refO.json").write_text(
            json.dumps({k: [round(float(x), 4) for x in v] for k, v in REF_SCORES.items()}), encoding="utf-8")
        assert len(cov) == len(ref[0]), "a REF-O azonosítók egy része nincs a fő korpuszban"
    res = evaluate(dialogs, scores, hard, timing)
    print_table(f"5-szeres CV – norma-tudatos (v2) | 1. lépcső: {s1} | szöveg: {args.text}", res)
    res["at_fp"] = recall_at_fp(dialogs, scores)
    print("\nKüszöbtől független: felismerés " + fmt_fp(res["at_fp"]))
    print(f"Hívószerep-felismerés a hívó 2. megszólalásánál: {role_acc:.0%}")
    ci = bootstrap_ci(dialogs, scores)
    res["ci95"] = ci
    print("Bootstrap 95% CI: " + " | ".join(f"{k} {m:.3f} [{lo:.3f}–{hi:.3f}]" for k, (m, lo, hi) in ci.items()))
    thr5 = res["at_fp"][0.05]["kuszob"]
    fl, f1, speed = f_latency(dialogs, scores, thr5)
    res["f_latency_5"] = {"F_latency": fl, "F1": f1, "sebesseg": speed}
    print(f"Késleltetéssel súlyozott F1 (5%-os küszöbön): {fl:.3f}  (F1 {f1:.3f} × sebesség {speed:.3f})")
    (res_dir / f"scores_{tag}.json").write_text(json.dumps({k: [round(float(x), 4) for x in v] for k, v in scores.items()}),
                                                encoding="utf-8")
    print("\nHibák τ=0.7-en:")
    for d, ex in expl:
        if ex.startswith("RIASZTÁS") != (d["label"] == "scam"):
            print(f"  {'ELMARADT' if d['label'] == 'scam' else 'TÉVES':<8} {d['id']:<18} {ex}")
    print("\nPélda indoklások (helyes riasztások):")
    shown = 0
    for d, ex in expl:
        if d["label"] == "scam" and ex.startswith("RIASZTÁS") and shown < 6:
            print(f"  {d['id']:<18} {ex}")
            shown += 1
    (res_dir / f"{tag}.json").write_text(json.dumps({"cv": res, "role_acc": role_acc}, ensure_ascii=False, indent=2,
                                                    default=str), encoding="utf-8")
    if args.final:
        save_final(args, dialogs, scores, res, pre, pre_q, pre_r)
    print(f"\nEredmény mentve: results/{tag}.json")


if __name__ == "__main__":
    main()
