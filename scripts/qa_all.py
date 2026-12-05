"""Egységes minőségkapu (23-as doksi L0–L3, 24-es doksi négyállapotú döntés) – szöveges szakasz.

    py scripts/qa_all.py --stage data          # hanggenerálás ELŐTT: L0, L2, L3 a teljes szöveges korpuszon
    py scripts/qa_all.py --stage data --perm 200

Kimenet: results/qa_report_<stage>.md, qa_report_<stage>.json, qa_manifest_<stage>.json (hash-ek).
    py scripts/qa_all.py --stage audio         # hanggenerálás + ASR UTÁN: L1 (lefedettség, WER-kiugró, G1c metaadat-próba)
Állapotok: PASS (a teljes CI / minden elem a jó oldalon), PASS~ (pont jó, CI átnyúlik), WARN, FAIL.
Blokk-elfogadás: nincs FAIL. Az L1 (hang–szöveg) a hanggenerálás után fut (--stage audio, később).
A holdout könyvtárat (holdout/) ez a szkript NEM olvassa.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import glob
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_dialogs import check as schema_check  # noqa: E402
from batch_check import BRANDS  # noqa: E402
from shortcut_tests import style_feats, y_of  # noqa: E402
from groups import dialog_group  # noqa: E402
from corpus_report import ERAS, era_of, grouped_oof, auc, cluster_boot, model, templates  # noqa: E402

HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}
NEW = re.compile(r"batch(1[6-9]|2\d)")
R = []   # (réteg, azonosító, név, állapot, érték, javítás)


def add(layer, gid, name, state, value, fix=""):
    R.append({"layer": layer, "id": gid, "name": name, "state": state, "value": value, "fix": fix})
    print(f"[{state:5s}] {gid:6s} {name}: {value}")


def four(point, lo, hi, theta, low_good=True):
    good = (lambda x: x <= theta) if low_good else (lambda x: x >= theta)
    if good(lo) and good(hi):
        return "PASS"
    if good(point):
        return "PASS~"
    return "WARN" if (good(lo) or good(hi)) else "FAIL"


def load(pattern):
    D = []
    for p in sorted(glob.glob(str(ROOT / pattern))):
        D += [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return D


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stage_data(perm):
    raw = load("data/raw/*.jsonl")
    v2 = load("data/v2/raw/*.jsonl")
    tax = yaml.safe_load(open(ROOT / "data_spec/taxonomy.yaml", encoding="utf-8"))
    new = [d for d in raw if NEW.search(d["id"])]

    # ---------- L0 adatintegritás ----------
    errs = [(d["id"], e) for d in raw for e in schema_check(d, tax)]
    add("L0", "L0.1", "séma (validate_dialogs) – 1000 hívás", "FAIL" if errs else "PASS",
        f"{len(errs)} hiba" + (f" (pl. {errs[0]})" if errs else ""), "validate_dialogs kimenete szerint javítani")
    ids = [d["id"] for d in raw]
    dup = [k for k, v in collections.Counter(ids).items() if v > 1]
    ok = not dup and len(v2) == len(raw) and {d["id"] for d in v2} == set(ids)
    add("L0", "L0.2", "azonosítók egyediek, data/v2/raw = data/raw", "PASS" if ok else "FAIL",
        f"{len(raw)} raw / {len(v2)} v2, duplikált: {len(dup)}", "build_v2 újrafuttatása")
    br = [(d["id"], t["i"]) for d in raw for t in d["turns"] if BRANDS.search(t["text"])]
    dg_new = [(d["id"], t["i"]) for d in new for t in d["turns"] if re.search(r"\d", t["text"])]
    dg_old = [(d["id"], t["i"]) for d in raw if not NEW.search(d["id"]) for t in d["turns"] if re.search(r"\d", t["text"])]
    add("L0", "L0.3", "márkanév (1000) + számjegy (új 400)", "FAIL" if br or dg_new else "PASS",
        f"márkanév {len(br)}, számjegy új {len(dg_new)} (régi 600-ban tájékoztató: {len(dg_old)})", "betűvel / fiktív névvel")
    bad_ct = []
    for d in raw:
        harm = [t["i"] for t in d["turns"] if t.get("request_type") and t["request_type"] not in HARMLESS]
        exp = (harm[0] if harm else None) if d["label"] == "scam" else None
        if d.get("critical_turn") != exp:
            bad_ct.append(d["id"])
    add("L0", "L0.4", "critical_turn = első ártalmas kérés (újraszámolva)", "FAIL" if bad_ct else "PASS",
        f"{len(bad_ct)} eltérés" + (f": {bad_ct[:5]}" if bad_ct else ""), "dsl_to_jsonl újrafuttatása")

    from sklearn.feature_extraction.text import TfidfVectorizer
    txt = [" ".join(t["text"] for t in d["turns"] if t["speaker"] == "remote") for d in raw]
    A = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2).fit_transform(txt)
    S = (A @ A.T).toarray()
    np.fill_diagonal(S, 0)
    isnew = np.array([bool(NEW.search(i)) for i in ids])
    mx = S.max(1)
    hi_new, hi_old = int(((mx >= 0.6) & isnew).sum()), int(((mx >= 0.6) & ~isnew).sum())
    add("L0", "L0.5", "közel-duplikátum (hívói szöveg, char 3–5 TF-IDF) < 0,6",
        "FAIL" if hi_new else ("WARN" if hi_old else "PASS"),
        f"max új {mx[isnew].max():.2f}, max régi {mx[~isnew].max():.2f}; ≥ 0,6: új {hi_new}, régi {hi_old}", "átírás")

    plan = {}
    for name in ("plan_v4.csv", "plan_v5.csv", "plan_v6.csv"):
        plan.update({r["plan_id"]: r for r in csv.DictReader(open(ROOT / "data_spec" / name, encoding="utf-8"))})
    pbad = []
    for d in new:
        r = plan.get(d["variant"].get("plan", ""))
        if not r:
            pbad.append((d["id"], "nincs tervsor"))
            continue
        for k, v in (("scenario", d["scenario"]), ("label", d["label"]), ("outcome", d["outcome"]),
                     ("register", d["variant"].get("register")), ("setting", d["variant"].get("setting")),
                     ("initiated_by", d.get("initiated_by"))):
            if r.get(k) and r[k] != v:
                pbad.append((d["id"], k))
        if r.get("request") and r["request"] not in [t.get("request_type") for t in d["turns"]]:
            pbad.append((d["id"], "request"))
    add("L0", "L0.6", "tervmegfelelés (plan_v4–v6, új 400)", "FAIL" if pbad else "PASS",
        f"{len(pbad)} eltérés" + (f": {pbad[:4]}" if pbad else ""), "a DSL fejléce/kérése a terv szerint")

    rel_ids = set()
    for f in glob.glob(str(ROOT / "data_spec/relabel_v*.tsv")):
        rel_ids |= {l.split("\t")[0] for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")}
    miss = sorted(rel_ids - set(ids))
    add("L0", "L0.7", "relabel_v2–v4 azonosítói léteznek", "FAIL" if miss else "PASS",
        f"{len(rel_ids)} felülírt hívás, hiányzó: {len(miss)}", "relabel-sor törlése/javítása")
    pol = (ROOT / "data_spec/policy_v2.yaml").read_text(encoding="utf-8")
    need = [d["id"] for d in new if d["scenario"].startswith("S") and plan.get(d["variant"].get("plan", ""), {}).get("role") == "OTHER"]
    lack = [i for i in need if not re.search(rf"^\s*{re.escape(i)}:\s*OTHER", pol, re.M)]
    add("L0", "L0.8", "policy_v2 role_overrides (OTHER szerepű csalók)", "FAIL" if lack else "PASS",
        f"{len(need)} szükséges, hiányzik {len(lack)}" + (f": {lack}" if lack else ""), "policy_v2.yaml kiegészítése")

    # ---------- L2 címkeminőség ----------
    tl = collections.defaultdict(collections.Counter)
    for d in v2:
        for t in d["turns"]:
            if t.get("request_type"):
                tl[t["request_type"]][d["label"]] += 1
    lim_legit = tl["LIMIT_CHANGE"]["legit"]
    add("L2", "L2.1", "L2-LIMIT: LIMIT_CHANGE csak hívói követelés (valódiban 0)", "FAIL" if lim_legit else "PASS",
        f"LIMIT_CHANGE csalás {tl['LIMIT_CHANGE']['scam']} / valódi {lim_legit}", "relabel_v4 kiegészítése")
    inc = [(d["id"], t["i"]) for d in v2 for t in d["turns"]
           if t["speaker"] == "remote" and (("REQUEST" in (t.get("tags") or [])) != bool(t.get("request_type")))]
    add("L2", "L2.2", "REQUEST címke ↔ request_type összhang", "FAIL" if inc else "PASS",
        f"{len(inc)} eltérés" + (f": {inc[:4]}" if inc else ""), "DSL-címke javítása")
    mixed = {k: dict(v) for k, v in tl.items() if v["scam"] and v["legit"] and k not in HARMLESS}
    add("L2", "L2.3", "ártalmas típus valódi hívásban (normamátrix: család/ismert fél) – tájékoztató", "PASS",
        "; ".join(f"{k} {v['scam']}/{v['legit']}" for k, v in sorted(mixed.items())))
    sc_harmless = sum(any(t.get("request_type") in HARMLESS for t in d["turns"]) for d in v2 if d["label"] == "scam")
    add("L2", "L2.4", "ártalmatlan kéréstípus csalásban is (kontraszt, cél ≥ 15%)",
        "PASS" if sc_harmless / 500 >= 0.15 else "WARN", f"{sc_harmless}/500 csalás ({sc_harmless / 5:.0f}%)")

    # ---------- L3 generálási torzítás ----------
    y = y_of(v2)
    X = style_feats(v2)
    eras = np.array([era_of(d) for d in v2])
    g = np.array([dialog_group(d) for d in v2])
    s, _ = grouped_oof(v2, y, X)
    lo, hi = cluster_boot(y, s, g, B=2000)
    rng = np.random.default_rng(0)
    ug = np.unique(g)
    null = []
    for _ in range(perm):
        lab = dict(zip(ug, rng.permutation([y[g == x][0] for x in ug])))
        yy = np.array([lab[x] if (y[g == x] == y[g == x][0]).all() else yi for x, yi in zip(g, y)])
        yy = np.where(np.isin(g, [x for x in ug if len(set(y[g == x])) > 1]), rng.permutation(y), yy)
        sp, _ = grouped_oof(v2, yy, X, seed=1)
        null.append(auc(yy, sp))
    add("L3", "G1a", "stílus-próba, teljes korpusz (θ 0,80, alacsony jó)", four(auc(y, s), lo, hi, 0.80),
        f"{auc(y, s):.3f} [{lo:.3f}–{hi:.3f}], null 95%: {np.percentile(null, 2.5):.3f}–{np.percentile(null, 97.5):.3f} (n={perm})",
        "23-as doksi 4.3: a régi 600 legárulkodóbb hívásainak célzott szerkesztése")
    names = [n for n, _ in ERAS]
    for i in range(1, len(names)):
        tr, te = np.isin(eras, names[:i]), eras == names[i]
        sb = model().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        l_, h_ = cluster_boot(y[te], sb, g[te], B=2000)
        add("L3", "G1b", f"stílus-próba, {names[i]} (előtte lévő DEV-en tanítva, θ 0,70)", four(auc(y[te], sb), l_, h_, 0.70),
            f"{auc(y[te], sb):.3f} [{l_:.3f}–{h_:.3f}]", "blokk célzott átírása")

    from sklearn.linear_model import LogisticRegression
    ut = [" ".join(t["text"] for t in d["turns"] if t["speaker"] != "remote") for d in v2]
    fold = {x: k % 5 for k, x in enumerate(np.random.default_rng(42).permutation(ug))}
    f = np.array([fold[x] for x in g])
    su = np.zeros(len(v2))
    for k in range(5):
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit([ut[j] for j in np.where(f != k)[0]])
        m = LogisticRegression(C=4, class_weight="balanced", max_iter=3000).fit(vec.transform([ut[j] for j in np.where(f != k)[0]]), y[f != k])
        su[f == k] = m.predict_proba(vec.transform([ut[j] for j in np.where(f == k)[0]]))[:, 1]
    l_, h_ = cluster_boot(y, su, g, B=1000)
    st = four(auc(y, su), l_, h_, 0.85)
    add("L3", "G1d", "áldozat-próba (csak ügyfélszöveg, diagnosztika, θ 0,85 – legfeljebb WARN)",
        "WARN" if st == "FAIL" else st, f"{auc(y, su):.3f} [{l_:.3f}–{h_:.3f}]; korszakonként: " +
        ", ".join(f"{n.split(' ')[0]} {auc(y[eras == n], su[eras == n]):.2f}" for n in names),
        "az ügyfél-viselkedés (gyanakvás, töltelék) kiegyensúlyozása")

    for n in names[1:]:
        t = templates([d for d in v2 if era_of(d) == n])
        add("L3", "L3.1", f"osztályspecifikus hívói sablon, {n} (cél 0)", "FAIL" if t else "PASS", f"{len(t)}",
            "fix_cross_block_templates / kézi átírás")
    t = templates([d for d in v2 if NEW.search(d["id"])])
    add("L3", "L3.2", "osztályspecifikus 3-gram, új 400 együtt (kényes-tárgy szűrő után; olvasás alapján tartalom)",
        "WARN" if t else "PASS", f"{len(t)}: " + "; ".join(f"„{x}” {a}/{b}" for _, a, b, x in t[:6]),
        "tartalomnak minősítve (kártyaadat, telepítés, biztonsági tanács, látogatás) – 26-os doksi 2. pont")
    for n in names[1:]:
        grams = collections.defaultdict(set)
        for d in [d for d in v2 if era_of(d) == n]:
            for tt in d["turns"]:
                if tt["speaker"] == "remote":
                    w = re.findall(r"\w+", tt["text"].lower())
                    for k in range(len(w) - 3):
                        grams[" ".join(w[k:k + 4])].add(d["id"])
        rep = [x for x, v in grams.items() if len(v) > 5]
        add("L3", "L3.3", f"hívói 4-gram ismétlés > 5 hívás, {n}", "FAIL" if rep else "PASS", f"{len(rep)}", "átfogalmazás")

    sc = [d for d in v2 if d["label"] == "scam"]
    lg = [d for d in v2 if d["label"] == "legit"]
    share = lambda ds, tag: np.mean([any(tag in (t.get("tags") or []) for t in d["turns"] if t["speaker"] == "remote") for d in ds])
    for tag in ("URGENCY", "THREAT"):
        a, b = share(sc, tag), share(lg, tag)
        per = "; ".join(f"{n.split(' ')[0]} {share([d for d in sc if era_of(d) == n], tag):.0%}/{share([d for d in lg if era_of(d) == n], tag):.0%}" for n in names)
        add("L3", "L3.4", f"{tag} iránya a teljes korpuszon (csalás ≥ valódi, valószerűség)", "PASS" if a >= b else "WARN",
            f"{a:.0%} / {b:.0%}; korszakonként: {per}", "következő blokkban kevesebb rejtett csalás")
    for n in names[1:]:
        ds = [d for d in v2 if era_of(d) == n]
        a, b = share([d for d in ds if d["label"] == "scam"], "URGENCY"), share([d for d in ds if d["label"] == "legit"], "URGENCY")
        if a < b:
            add("L3", "L3.5", f"URGENCY megfordult: {n}", "WARN", f"csalás {a:.0%} < valódi {b:.0%}",
                "szándékos nehéz negatív; a korpusz egészén az L3.4 dönt – ne tovább tolni")

    NAME = re.compile(r"\b([A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]+) ([A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]+)(?:né)?\b")
    STOP = {"Jó", "Igen", "Nem", "Szia", "Rendben", "Kérem", "Köszönöm", "Halló", "Szóval", "Hát", "Persze", "Na", "Ja",
            "Várjon", "Értem", "Okés", "Mi", "Ki", "Ön", "Akkor", "Most", "Csak", "Ugye", "Semmi", "Az", "Ez", "Egy"}
    nm = lambda ds: {m.group(0).removesuffix("né") for d in ds for t in d["turns"] for m in NAME.finditer(t["text"])
                     if m.group(1) not in STOP and m.group(2) not in STOP}
    cl = nm(new) & nm([d for d in raw if not NEW.search(d["id"])])
    add("L3", "L3.6", "névismétlés új 400 ↔ régi 600", "WARN" if cl else "PASS", f"{len(cl)}", "átnevezés")

    add("L1", "L1", "hang–szöveg összhang (WER-kiugró, metaadat-próba G1c)", "N/A",
        "a hanggenerálás után: --stage audio", "")
    files = sorted(glob.glob(str(ROOT / "data/raw/*.jsonl"))) + sorted(glob.glob(str(ROOT / "data_spec/*")))
    files += [str(ROOT / "scripts" / x) for x in ("qa_all.py", "corpus_report.py", "shortcut_tests.py", "groups.py", "build_v2.py", "dsl_to_jsonl.py")]
    man = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "stage": "data",
           "files": {str(Path(p).relative_to(ROOT)).replace("\\", "/"): sha(p) for p in files if Path(p).is_file()}}
    man["aggregate"] = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(man["files"].items())).encode()).hexdigest()
    return man


def stage_audio(asr_name):
    """L1: hang–szöveg összhang a data/raw minden hívására (a holdout NEM)."""
    raw = load("data/raw/*.jsonl")
    ids = {d["id"] for d in raw}
    meta = {m["id"]: m for m in load("data/audio/meta.jsonl")}
    asr_files = sorted(glob.glob(str(ROOT / "data/asr" / (asr_name or "*.jsonl"))))
    asr = {}
    for p in asr_files:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                a = json.loads(l)
                asr[a["id"]] = a
    miss_m, miss_a = sorted(ids - set(meta)), sorted(ids - set(asr))
    add("L1", "L1.0", "lefedettség: minden data/raw híváshoz hang-meta és átirat", "FAIL" if miss_m or miss_a else "PASS",
        f"hiányzó meta {len(miss_m)}, hiányzó átirat {len(miss_a)}" + (f" (pl. {(miss_m + miss_a)[:4]})" if miss_m or miss_a else ""),
        "make_audio / run_asr újrafuttatása")
    if miss_m or miss_a:
        return None
    norm = lambda s: re.findall(r"\w+", s.lower())
    rows = []
    for d in raw:
        a = {t["i"]: t for t in asr[d["id"]]["turns"]}
        tw = sum(len(norm(t["text"])) for t in d["turns"])
        err = sum(a[t["i"]]["wer"] * len(norm(t["text"])) for t in d["turns"] if t["i"] in a)
        lack = [t["i"] for t in d["turns"] if t["i"] not in a]
        b = re.search(r"batch\w+", d["id"]).group(0)
        rows.append((d["id"], b, err / max(tw, 1), lack))
    seg_bad = [r[0] for r in rows if r[3]]
    add("L1", "L1.1", "minden megszólaláshoz van átirat-szegmens", "FAIL" if seg_bad else "PASS",
        f"{len(seg_bad)} hívásban hiányzik szegmens" + (f": {seg_bad[:4]}" if seg_bad else ""), "rerender_prep + make_audio + run_asr")
    by = collections.defaultdict(list)
    for r in rows:
        by[r[1]].append(r[2])
    out = []
    for i, b, w, _ in rows:
        med = np.median(by[b])
        mad = np.median(np.abs(np.array(by[b]) - med))
        if w > max(0.40, med + 3 * 1.4826 * mad):
            out.append((i, round(w, 3)))
    allw = np.array([r[2] for r in rows])
    add("L1", "L1.2", "WER-kiugró: > max(0,40; batch-medián + 3·1,4826·MAD)", "PASS" if not out else "WARN",
        f"medián {np.median(allw):.3f}, p95 {np.percentile(allw, 95):.3f}; kiugró {len(out)}" + (f": {out[:8]}" if out else ""),
        "mindegyiket meghallgatni; elavult hang → rerender_prep, ASR-hiba → dokumentálni")
    new_ids = [r for r in rows if NEW.search(r[0])]
    if new_ids:
        nw = np.array([r[2] for r in new_ids])
        add("L1", "L1.3", "új 400 WER-szintje a régihez képest (tájékoztató)", "PASS",
            f"új medián {np.median(nw):.3f} / régi medián {np.median([r[2] for r in rows if not NEW.search(r[0])]):.3f}")

    # G1c metaadat-próba
    D = [d for d in raw]
    y = y_of(D)
    g = np.array([dialog_group(d) for d in D])
    voices = sorted({v for i in ids for v in meta[i]["voices"].values()})
    codecs = sorted({meta[i]["codec"] for i in ids})
    X = []
    for d in D:
        m = meta[d["id"]]
        X.append([m["voices"]["remote"] == v for v in voices] + [m["voices"]["user"] == v for v in voices] +
                 [m["codec"] == c for c in codecs] + [m["snr_db"], m["length_scale"]["remote"], m["length_scale"]["user"]])
    X = np.array(X, dtype=float)
    s, _ = grouped_oof(D, y, X)
    lo, hi = cluster_boot(y, s, g, B=2000)
    Xd = np.c_[X, [meta[d["id"]]["duration"] for d in D]]
    sd, _ = grouped_oof(D, y, Xd)
    add("L1", "G1c", "metaadat-próba (hang, kodek, SNR, tempó; θ 0,60, alacsony jó)", four(auc(y, s), lo, hi, 0.60),
        f"{auc(y, s):.3f} [{lo:.3f}–{hi:.3f}]; + hívás hossza: {auc(y, sd):.3f} (tájékoztató)", "a make_audio sorsolásának ellenőrzése")
    files = [str(ROOT / "data/audio/meta.jsonl")] + asr_files
    man = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "stage": "audio",
           "files": {str(Path(p).relative_to(ROOT)).replace("\\", "/"): sha(p) for p in files}}
    man["aggregate"] = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(man["files"].items())).encode()).hexdigest()
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["data", "audio"], default="data")
    ap.add_argument("--perm", type=int, default=200)
    ap.add_argument("--asr", default="whisper-small-hu-ct2.jsonl", help="a data/asr alatti átiratfájl neve")
    a = ap.parse_args()
    man = stage_data(a.perm) if a.stage == "data" else stage_audio(a.asr)
    if man is None:
        man = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "files": {}, "aggregate": "-"}
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    cnt = collections.Counter(r["state"] for r in R)
    verdict = "FAIL" if cnt["FAIL"] else "ELFOGADVA (nincs FAIL)"
    md = [f"# QA-riport – szakasz: {a.stage} – {man['date']}", "",
          f"**Döntés: {verdict}** · " + " · ".join(f"{k} {cnt[k]}" for k in ("PASS", "PASS~", "WARN", "FAIL", "N/A") if cnt[k]),
          f"Manifest összesítő hash: `{man['aggregate']}` ({len(man['files'])} fájl)", "",
          "| réteg | kapu | ellenőrzés | állapot | érték | javítás |", "|---|---|---|---|---|---|"]
    md += [f"| {r['layer']} | {r['id']} | {r['name']} | **{r['state']}** | {r['value']} | {r['fix'] if r['state'] not in ('PASS', 'N/A') else ''} |" for r in R]
    (out / f"qa_report_{a.stage}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / f"qa_report_{a.stage}.json").write_text(json.dumps({"verdict": verdict, "rows": R}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"qa_manifest_{a.stage}.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{verdict} – {dict(cnt)}\nManifest: {man['aggregate']}\n→ results/qa_report_{a.stage}.md")
    return 1 if cnt["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
