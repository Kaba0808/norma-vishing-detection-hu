"""Stílus- és rövidítés-audit kötegenként (generalasi_stilus_v4.md mérhető céljai).

Osztályonként (csalás / valódi) méri:
  - töltelékszó / hívói megszólalás (cél: ≥ 0,25 mindkét osztályban, és a kettő eltérése ≤ 0,1),
  - hány hívásban van PROBE (cél: a csalások ≥ 60%-ában is – különben „a kérdezés = valódi” rövidítés),
  - hány valódi hívásban van OBJECTION (cél: ≥ 40% – különben „ellenvetés-kezelés = csaló”),
  - helyszín-eloszlás (setting) osztályonként (cél: 'otthon' ≤ 50%, a két osztály eloszlása azonos),
  - SAFE_ADVICE aránya (a két osztály eltérése ≤ 30 pont – különben „figyelmeztetés = valódi”), átlagos szószám.

v5 (2026-11-21, 22-es doksi) – pragmatikai egyensúly és stílus-próba:
  - jelölőszavak hívói megszólalásonként (köszönöm, rendben, vagy, ha, most, kell, mert, kérem): eltérés ≤ 0,05,
  - udvarias zárás (az utolsó 3 megszólalásban köszön/rendben/viszonthall), eltérés ≤ 15 pont,
  - gyanakvó / elutasító ügyfél (a hívások hány %-ában): csalásban ≤ 55%, valódiban ≥ 15%,
  - tegezés aránya, eltérés ≤ 15 pont; hívói megszólalás-hossz aránya 0,85–1,18,
  - STÍLUS-PRÓBA: a meglévő korpuszon (data/v2/raw) tanított, tartalomszó nélküli osztályozó AUC-ja az új batchen
    (cél ≤ 0,70: a régi stílusmintázat ne jósolja meg az új hívások címkéjét).

    py scripts/style_audit.py data/raw/batch12a.jsonl data/raw/batch12b.jsonl
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FILL = re.compile(r"\b(ööö?|hát|szóval|figyelj(?:en)?|várj(?:on)?|pillanat|ugye|na|izé|nézze|nézd)\b", re.I)
TARGETS = {"fill": 0.25, "fill_gap": 0.10, "probe_scam": 0.60, "objection_legit": 0.40, "safe_gap": 0.30,
           "marker_gap": 0.05, "polite_gap": 0.15, "susp_scam_max": 0.55, "susp_legit_min": 0.15, "tu_gap": 0.15,
           "probe_auc": 0.70}
MARKERS = ("köszönöm", "rendben", "vagy", "ha", "most", "kell", "mert", "kérem")
POLITE = re.compile(r"köszön|rendben|viszonthall|további szép", re.I)
SUSP = re.compile(r"ki maga|kivel beszélek|honnan tudjam|visszahív|nem adom|nem mondom|leteszem|gyanús|csaló|"
                  r"nem bízom|inkább bemegyek|felhívom a bankot|ezt nem csinálom", re.I)
TU = re.compile(r"\b(te|neked|tied|szia|figyelj|mondd|nézd|vagy\?)\b", re.I)


def pragmatics(ds):
    rt = [t["text"].lower() for d in ds for t in d["turns"] if t["speaker"] == "remote"]
    words = [re.findall(r"\w+", t) for t in rt]
    out = {m: sum(w.count(m) for w in words) / max(1, len(rt)) for m in MARKERS}
    out["polite"] = sum(any(POLITE.search(t["text"]) for t in d["turns"][-3:]) for d in ds) / max(1, len(ds))
    out["susp"] = sum(any(SUSP.search(t["text"]) for t in d["turns"] if t["speaker"] != "remote") for d in ds) / max(1, len(ds))
    out["tu"] = sum(any(TU.search(t["text"]) for t in d["turns"] if t["speaker"] == "remote") for d in ds) / max(1, len(ds))
    return out


def style_probe_auc(D):
    """A meglévő korpuszon tanított stílus-próba AUC-ja a vizsgált hívásokon (ha mindkét osztály szerepel)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from shortcut_tests import style_feats, y_of, ROOT, load_dialogs
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import roc_auc_score
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except Exception as e:      # noqa: BLE001
        return None, f"nem futtatható ({e})"
    ids = {d["id"] for d in D}
    corpus = [d for d in load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl")) if d["id"] not in ids]
    y = y_of(D)
    if len(corpus) < 100 or y.min() == y.max():
        return None, "kevés adat"
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000)).fit(style_feats(corpus), y_of(corpus))
    return roc_auc_score(y, m.predict_proba(style_feats(D))[:, 1]), f"tanító korpusz: {len(corpus)} hívás"


def main(paths):
    D = [json.loads(l) for p in paths for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    res = {}
    for lab in ("scam", "legit"):
        ds = [d for d in D if d["label"] == lab]
        rt = [t["text"] for d in ds for t in d["turns"] if t["speaker"] == "remote"]
        has = lambda tag: sum(any(tag in t["tags"] for t in d["turns"]) for d in ds) / max(1, len(ds))
        res[lab] = {"n": len(ds), "fill": sum(len(FILL.findall(t)) for t in rt) / max(1, len(rt)),
                    "words": sum(len(t.split()) for t in rt) / max(1, len(rt)),
                    "PROBE": has("PROBE"), "OBJECTION": has("OBJECTION"), "SAFE_ADVICE": has("SAFE_ADVICE")}
    print(f"{'':<34} {'csalás':>8} {'valódi':>8}")
    for k, name in (("n", "hívás"), ("fill", "töltelék / hívói megszólalás"), ("words", "szó / hívói megszólalás"),
                    ("PROBE", "hívás PROBE-bal"), ("OBJECTION", "hívás OBJECTION-nel"),
                    ("SAFE_ADVICE", "hívás SAFE_ADVICE-szal")):
        a, b = res["scam"][k], res["legit"][k]
        fmt = (lambda v: f"{v:>8.0%}") if k in ("PROBE", "OBJECTION", "SAFE_ADVICE") else (lambda v: f"{v:>8.2f}")
        print(f"{name:<34} {fmt(a)} {fmt(b)}")
    sets = {lab: __import__("collections").Counter(d["variant"].get("setting") for d in D if d["label"] == lab)
            for lab in ("scam", "legit")}
    if any(k for l in sets for k in sets[l] if k):
        print("\nHelyszín (setting) – csalás / valódi:")
        for k in sorted({k for l in sets for k in sets[l] if k}):
            print(f"  {k:<12} {sets['scam'][k]:>3} / {sets['legit'][k]:<3}")
    warn = []
    for lab in ("scam", "legit"):
        n = sum(v for k, v in sets[lab].items() if k)
        if n and sets[lab]["otthon"] / n > 0.5:
            warn.append(f"túl sok 'otthon' helyszín ({lab})")
        if n and sum(v for k, v in sets[lab].items() if k) < res[lab]["n"]:
            warn.append(f"helyszín (setting) hiányzik néhány hívás fejlécéből ({lab})")
    if min(res["scam"]["fill"], res["legit"]["fill"]) < TARGETS["fill"]:
        warn.append("töltelékszó a cél (0,25) alatt")
    if abs(res["scam"]["fill"] - res["legit"]["fill"]) > TARGETS["fill_gap"]:
        warn.append("töltelékszó aszimmetrikus a két osztály között")
    if res["scam"]["PROBE"] < TARGETS["probe_scam"]:
        warn.append("kevés csaló PROBE")
    if res["scam"]["PROBE"] - res["legit"]["PROBE"] > 0.40:
        warn.append("PROBE túl egyoldalú (a valódi hívók is kérdezzenek: azonosítás, helyzetfelmérés)")
    if res["legit"]["OBJECTION"] < TARGETS["objection_legit"]:
        warn.append("kevés valódi OBJECTION")
    if abs(res["scam"]["SAFE_ADVICE"] - res["legit"]["SAFE_ADVICE"]) > TARGETS["safe_gap"]:
        warn.append("SAFE_ADVICE aszimmetrikus (a csalók hamis megnyugtatása kevés, vagy a valódi figyelmeztetés túl sok)")
    P = {lab: pragmatics([d for d in D if d["label"] == lab]) for lab in ("scam", "legit")}
    print("\nPragmatikai jelölők (v5) – csalás / valódi:")
    for m in MARKERS:
        print(f"  {m:<10} {P['scam'][m]:>6.2f} / {P['legit'][m]:<6.2f} (megszólalásonként)")
        if abs(P["scam"][m] - P["legit"][m]) > TARGETS["marker_gap"]:
            warn.append(f"'{m}' aszimmetrikus")
    for k, name in (("polite", "udvarias zárás"), ("susp", "gyanakvó/elutasító ügyfél"), ("tu", "tegező hívó")):
        print(f"  {name:<26} {P['scam'][k]:>5.0%} / {P['legit'][k]:<5.0%}")
    if abs(P["scam"]["polite"] - P["legit"]["polite"]) > TARGETS["polite_gap"]:
        warn.append("udvarias zárás aszimmetrikus (a csalók is köszönjenek el udvariasan, a valódi hívás is érhessen véget nyersen)")
    if P["scam"]["susp"] > TARGETS["susp_scam_max"]:
        warn.append("túl sok gyanakvó áldozat a csalásokban (legyen több teljesen együttműködő)")
    if P["legit"]["susp"] < TARGETS["susp_legit_min"]:
        warn.append("kevés gyanakvó/elutasító ügyfél a valódi hívásokban")
    if abs(P["scam"]["tu"] - P["legit"]["tu"]) > TARGETS["tu_gap"]:
        warn.append("tegezés aszimmetrikus")
    ratio = res["scam"]["words"] / max(1e-9, res["legit"]["words"])
    if not 0.85 <= ratio <= 1.18:
        warn.append(f"hívói megszólalás-hossz aránya {ratio:.2f} (cél 0,85–1,18)")
    auc, note = style_probe_auc(D)
    if auc is not None:
        print(f"\nStílus-próba (a meglévő korpuszon tanítva, tartalomszó nélkül) AUC ezen a batchen: {auc:.3f}  ({note})")
        if auc > TARGETS["probe_auc"]:
            warn.append(f"stílus-próba AUC {auc:.2f} > 0,70 – a régi stílusmintázat még elárulja a címkét")
    else:
        print(f"\nStílus-próba: {note}")
    print("\nFIGYELMEZTETÉS: " + "; ".join(warn) if warn else "\nMinden stíluscél teljesül.")


if __name__ == "__main__":
    main(sys.argv[1:])
