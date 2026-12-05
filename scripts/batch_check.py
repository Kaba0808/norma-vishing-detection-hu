"""Új köteg ellenőrzése a generálás után (a qa_all L0/L3 kötegre szabott része).

  - tervmegfelelés: a plan_v5/plan_v4 sorai szerint forgatókönyv, címke, outcome, register, setting, initiated_by;
  - közel-duplikátum: a hívó szövegének betű-n-gram koszinusza az ÖSSZES korábbi híváshoz (< 0,6);
  - márkanév- és számjegy-tilalom;
  - kontraszt-célok (21-es doksi 5.4): ártalmatlan kérés a valódi hívásokban, ártalmatlan kérés a csalásokban is,
    „új számom van” mindkét osztályban;
  - szerep-felülírás javaslat: ha a tervben OTHER szerep áll, kiírja a policy_v2.yaml role_overrides sorát
    (és hogy már szerepel-e benne);
  - frázis-ismétlés (v5 3. pont): egy hívói 4 szavas fordulat legfeljebb 5 hívásban – a blokk összes fájljával
    hívva a blokkra érvényes;
  - osztályspecifikus hívói fordulat (22-es doksi, generálási mintázat): olyan 3 szavas hívói fordulat, amely
    ≥ 6 hívásban az egyik osztályban szerepel, a másikban legfeljebb ötödannyiszor. A kényes tárgyat megnevező
    fordulat (kód, PIN, jelszó, számla, utalás, link…) „tartalom” → csak tájékoztató; a többi „sablon” → HIBA;
  - névismétlés: a teljes név (két nagybetűs szó) ne forduljon elő a korábbi korpuszban (az ikerpár két tagja
    szándékosan ugyanazt az áldozatnevet használja, ez nem hiba).

    py scripts/batch_check.py data/raw/batch16a.jsonl data/raw/batch16b.jsonl
"""
from __future__ import annotations

import csv
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}
BRANDS = re.compile(r"\b(OTP|K&H|Erste|CIB|MBH|Raiffeisen|UniCredit|Gránit|Magnet|Revolut|Wise|PayPal|Telekom|Yettel|"
                    r"Vodafone|Digi|MVM|E\.ON|ELMŰ|Főgáz|NKM|GLS|DPD|Foxpost|Packeta|Microsoft|Windows|Apple|iPhone|"
                    r"Google|Gmail|Netflix|Facebook|Messenger|WhatsApp|Viber|AnyDesk|TeamViewer|Binance|Coinbase|"
                    r"Allianz|Generali|Groupama|Aegon|Uniqa|eMAG|Alza|Tesco|Lidl|Spar|Aldi|Auchan|MOL|Wizz|Ryanair|"
                    r"Simple|Barion|Jófogás|Hasznaltauto|Magyar Posta|Posta Elszámoló|Kincstári Takarék|Xiaomi|Samsung|Huawei|"
                    r"Android|Telegram|Skype|Zoom|Instagram|TikTok|Amazon|eBay|Wolt|Foodora|Uber|Temu|Shein|Vinted|"
                    r"Visa|Mastercard|Discord|YouTube|Revolut)\b")
NEWNUM = re.compile(r"új (a )?(telefon)?szám|új számom|új számról|ez egy új kártya|új kártyáról hívlak", re.I)


def load(paths):
    return [json.loads(l) for p in paths for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def main(paths):
    new = load(paths)
    new_ids = {d["id"] for d in new}
    old = [d for d in load(sorted(glob.glob(str(ROOT / "data" / "raw" / "*.jsonl")))) if d["id"] not in new_ids]
    plan = {}
    for name in ("plan_v4.csv", "plan_v5.csv", "plan_v6.csv"):
        p = ROOT / "data_spec" / name
        if p.exists():
            plan.update({r["plan_id"]: r for r in csv.DictReader(p.open(encoding="utf-8"))})
    bad = []
    for d in new:
        r = plan.get(d["variant"].get("plan", ""))
        if not r:
            bad.append(f"{d['id']}: nincs tervsor ({d['variant'].get('plan')})")
            continue
        for k, v in (("scenario", d["scenario"]), ("label", d["label"]), ("outcome", d["outcome"]),
                     ("register", d["variant"].get("register")), ("setting", d["variant"].get("setting")),
                     ("initiated_by", d.get("initiated_by"))):
            if r.get(k) and r[k] != v:
                bad.append(f"{d['id']} ({r['plan_id']}): {k} = {v}, a terv szerint {r[k]}")
        reqs = [t.get("request_type") for t in d["turns"] if t.get("request_type")]
        if r.get("request") and r["request"] not in reqs:
            bad.append(f"{d['id']} ({r['plan_id']}): a tervezett kérés ({r['request']}) nem szerepel")
        for t in d["turns"]:
            if BRANDS.search(t["text"]):
                bad.append(f"{d['id']} t{t['i']}: márkanév: {BRANDS.search(t['text']).group(0)}")
            if re.search(r"\d", t["text"]):
                bad.append(f"{d['id']} t{t['i']}: számjegy")
    print(f"Tervmegfelelés, márkanév, számjegy: {'RENDBEN' if not bad else str(len(bad)) + ' eltérés'}")
    for b in bad:
        print("   ", b)

    txt = lambda d: " ".join(t["text"] for t in d["turns"] if t["speaker"] == "remote")
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2).fit([txt(d) for d in old + new])
    A, B = vec.transform([txt(d) for d in new]), vec.transform([txt(d) for d in old])
    S_old = (A @ B.T).toarray().max(1)
    S_new = (A @ A.T).toarray()
    np.fill_diagonal(S_new, 0)
    mx = np.maximum(S_old, S_new.max(1))
    print(f"Közel-duplikátum (hívói szöveg): max {mx.max():.2f}, medián {np.median(mx):.2f} | ≥ 0,6: {int((mx >= 0.6).sum())}")
    for i in np.argsort(-mx)[:3]:
        print(f"    {new[i]['id']}: {mx[i]:.2f}")

    lg, sc = [d for d in new if d["label"] == "legit"], [d for d in new if d["label"] == "scam"]
    harmless_legit = sum(1 for d in lg for t in d["turns"] if t.get("request_type") in HARMLESS)
    harmless_scam_calls = sum(any(t.get("request_type") in HARMLESS for t in d["turns"]) for d in sc)
    nn = {lab: sum(any(NEWNUM.search(t["text"]) for t in d["turns"]) for d in ds) for lab, ds in (("scam", sc), ("legit", lg))}
    print(f"Kontraszt: ártalmatlan kérés-megszólalás a valódi hívásokban: {harmless_legit} | "
          f"csalás ártalmatlan kéréssel is: {harmless_scam_calls}/{len(sc)} | „új szám”: csalás {nn['scam']}, valódi {nn['legit']}")
    ov = [(d["id"], plan[d["variant"]["plan"]]["role"]) for d in new
          if d["variant"].get("plan") in plan and plan[d["variant"]["plan"]].get("role") == "OTHER" and d["scenario"].startswith("S")]
    if ov:
        pol = (ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8")
        print("policy_v2.yaml role_overrides (OTHER szerepű csalók):")
        for i, r in ov:
            print(f"  {i}: OTHER   {'megvan' if re.search(rf'^\s*{re.escape(i)}:\s*OTHER', pol, re.M) else 'HIÁNYZIK'}")

    # frázis-ismétlés: hívói 4-gramok, hívásonként egyszer számolva
    grams = {}
    for d in new:
        seen = set()
        for t in d["turns"]:
            if t["speaker"] != "remote":
                continue
            w = re.findall(r"\w+", t["text"].lower())
            seen.update(" ".join(w[k:k + 4]) for k in range(len(w) - 3))
        for g in seen:
            grams.setdefault(g, set()).add(d["id"])
    rep = sorted(((len(v), g) for g, v in grams.items() if len(v) > 5), reverse=True)
    print(f"Frázis-ismétlés (hívói 4 szavas fordulat > 5 hívásban): {len(rep)}")
    for n, g in rep[:8]:
        print(f"    {n}× „{g}”")

    # osztályspecifikus hívói fordulatok (3-gram, hívásonként egyszer)
    SENS = re.compile(r"kód|pin|jelsz|számla|utal|futár|link|letölt|telepít|távol|képernyő|készpénz|hitel|limit|"
                      r"kártya|sms|azonosító|pénz|forint|appot|alkalmaz|mondja meg|mondd meg|olvassa fel|diktál")
    cls = {"scam": {}, "legit": {}}
    for d in new:
        seen = set()
        for t in d["turns"]:
            if t["speaker"] == "remote":
                w = re.findall(r"\w+", t["text"].lower())
                seen.update(" ".join(w[k:k + 3]) for k in range(len(w) - 2))
        for g in seen:
            cls[d["label"]].setdefault(g, []).append(d["id"])
    spec = []
    for g in set(cls["scam"]) | set(cls["legit"]):
        a, b = len(cls["scam"].get(g, [])), len(cls["legit"].get(g, []))
        if max(a, b) >= 6 and min(a, b) <= max(a, b) / 5:
            spec.append((max(a, b), a, b, g, "tartalom" if SENS.search(g) else "SABLON"))
    spec.sort(reverse=True)
    tmpl = [x for x in spec if x[4] == "SABLON"]
    print(f"Osztályspecifikus hívói fordulat: sablon {len(tmpl)} (cél 0), tartalom {len(spec) - len(tmpl)} (tájékoztató)")
    for n, a, b, g, k in (spec if "-v" in sys.argv else spec[:12]):
        print(f"    {k:8s} csalás {a:2d} / valódi {b:2d}  „{g}”")

    # névismétlés a korábbi korpusszal
    NAME = re.compile(r"\b([A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]+) ([A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]+)(?:né)?\b")
    STOP = {"Jó", "Igen", "Nem", "Szia", "Rendben", "Kérem", "Köszönöm", "Halló", "Szóval", "Hát", "Persze", "Na", "Ja",
            "Várjon", "Értem", "Okés", "Mi", "Ki", "Ön", "Akkor", "Most", "Csak", "Ugye", "Semmi", "Az", "Ez", "Egy"}
    names = lambda ds: {m.group(0).removesuffix("né") for d in ds for t in d["turns"] for m in NAME.finditer(t["text"])
                        if m.group(1) not in STOP and m.group(2) not in STOP}
    clash = sorted(names(new) & names(old))
    print(f"Névismétlés a korábbi korpusszal: {len(clash)}" + (f" – {', '.join(clash[:12])}" if clash else ""))


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a != "-v"])
