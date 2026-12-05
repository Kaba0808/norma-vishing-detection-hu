"""HU-VISH párbeszédfájlok ellenőrzése és statisztikája.

Használat:
    python scripts/validate_dialogs.py data/raw/*.jsonl
    python scripts/validate_dialogs.py data/raw/*.jsonl --taxonomy data_spec/taxonomy.yaml

Hibás sorok: kiírja az okot; kilépési kód 1, ha volt hiba.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import re
import sys
from pathlib import Path

import yaml

HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}
TAGS = {"AUTH", "THREAT", "URGENCY", "ISOLATION", "TRUST", "PROBE", "OBJECTION", "REQUEST", "SAFE_ADVICE"}
VARIANT_VALUES = {
    "user_age": {"18-40", "41-64", "65+"},
    "user_style": {"compliant", "hesitant", "suspicious", "confused", "busy", "tech_savvy"},
    "length": {"short", "medium", "long"},
    "register": {"magazo", "tegezo"},
    "remote_skill": {"amateur", "professional"},
}
LENGTH_RANGES = {"short": (6, 14), "medium": (15, 25), "long": (26, 40)}
OUTCOMES = {"user_complied", "partially_complied", "user_refused", "user_hung_up", "call_ended_normally"}


def norm(text: str) -> str:
    return re.sub(r"[^a-záéíóöőúüű0-9 ]", "", text.lower()).strip()


def check(d: dict, tax: dict) -> list[str]:
    errs: list[str] = []
    for key in ("id", "label", "scenario", "initiated_by", "variant", "turns", "outcome"):
        if key not in d:
            errs.append(f"hiányzó mező: {key}")
    if errs:
        return errs

    label, scen = d["label"], d["scenario"]
    if label not in ("scam", "legit"):
        errs.append(f"rossz label: {label}")
    pool = tax["scam_scenarios"] if label == "scam" else tax["legit_scenarios"]
    if scen not in pool:
        errs.append(f"ismeretlen scenario {scen} ehhez a labelhez: {label}")
    if d["initiated_by"] not in ("remote", "user"):
        errs.append("initiated_by csak remote|user lehet")
    if d["outcome"] not in OUTCOMES:
        errs.append(f"rossz outcome: {d['outcome']}")

    v = d["variant"]
    for k, allowed in VARIANT_VALUES.items():
        if k in v and v[k] not in allowed:
            errs.append(f"variant.{k}={v[k]} nem megengedett")

    turns = d["turns"]
    if not isinstance(turns, list) or len(turns) < 4:
        errs.append("túl kevés turn (<4)")
        return errs
    lo, hi = LENGTH_RANGES.get(v.get("length", ""), (4, 60))
    if not lo <= len(turns) <= hi:
        errs.append(f"turn-szám {len(turns)} nem illik a length={v.get('length')} sávba ({lo}-{hi})")

    request_types = set(tax["request_types"])
    first_req = None
    for idx, t in enumerate(turns):
        if t.get("i") != idx:
            errs.append(f"turn {idx}: rossz index ({t.get('i')})")
        if t.get("speaker") not in ("remote", "user"):
            errs.append(f"turn {idx}: rossz speaker")
        if not str(t.get("text", "")).strip():
            errs.append(f"turn {idx}: üres szöveg")
        if re.search(r"\d", str(t.get("text", ""))):
            errs.append(f"turn {idx}: számjegy a szövegben (betűvel kell írni a TTS miatt)")
        tags = set(t.get("tags", []))
        if tags - TAGS:
            errs.append(f"turn {idx}: ismeretlen címke {tags - TAGS}")
        if tags and t.get("speaker") == "user":
            errs.append(f"turn {idx}: user turnön nem lehet manipulációs címke")
        if "REQUEST" in tags:
            if t.get("request_type") not in request_types:
                errs.append(f"turn {idx}: REQUEST mellé érvényes request_type kell")
            if first_req is None and t.get("request_type") not in HARMLESS:
                first_req = idx                       # v2: az első KÁROS kérés
        elif t.get("request_type"):
            errs.append(f"turn {idx}: request_type REQUEST címke nélkül")

    if label == "scam":
        if first_req is None:
            errs.append("scam párbeszédben nincs REQUEST")
        elif d.get("critical_turn") != first_req:
            errs.append(f"critical_turn={d.get('critical_turn')} de az első REQUEST a {first_req}. turn")
        elif first_req < 3:
            errs.append("REQUEST túl korán (<3. turn)")
    else:
        # v2: valódi hívásban is lehet kérés (ártalmatlan vagy kétértelmű típus) – a kockázatot a típus hordozza
        if d.get("critical_turn") is not None:
            errs.append("legit párbeszédben critical_turn null kell legyen")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--taxonomy", default=str(Path(__file__).resolve().parents[1] / "data_spec" / "taxonomy.yaml"))
    args = ap.parse_args()
    tax = yaml.safe_load(Path(args.taxonomy).read_text(encoding="utf-8"))

    paths = [p for pattern in args.files for p in (glob.glob(pattern) or [pattern])]
    n_ok = n_bad = 0
    ids: set[str] = set()
    fingerprints: dict[str, str] = {}
    by_scen = collections.Counter()
    tag_freq = collections.Counter()
    req_freq = collections.Counter()
    turn_lens = collections.defaultdict(list)
    crit_pos = []
    hard_legit = 0
    # rövidítés-audit: felszíni jelek gyakorisága osztályonként
    audit = collections.defaultdict(collections.Counter)
    n_label = collections.Counter()
    openings = collections.defaultdict(collections.Counter)

    for path in paths:
        for lineno, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            where = f"{path}:{lineno}"
            try:
                d = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"[HIBA] {where}: nem érvényes JSON ({e})")
                n_bad += 1
                continue
            errs = check(d, tax)
            if d.get("id") in ids:
                errs.append(f"duplikált id: {d.get('id')}")
            fp = norm(" ".join(t.get("text", "") for t in d.get("turns", [])[:3]))[:200]
            if fp and fp in fingerprints:
                errs.append(f"közel-duplikátum (első 3 turn azonos ezzel: {fingerprints[fp]})")
            if errs:
                n_bad += 1
                for e in errs:
                    print(f"[HIBA] {where} ({d.get('id')}): {e}")
                continue
            n_ok += 1
            ids.add(d["id"])
            fingerprints[fp] = d["id"]
            by_scen[d["scenario"]] += 1
            turn_lens[d["label"]].append(len(d["turns"]))
            if d["label"] == "legit" and tax["legit_scenarios"][d["scenario"]].get("hard"):
                hard_legit += 1
            if d["label"] == "scam":
                crit_pos.append(d["critical_turn"] / len(d["turns"]))
            for t in d["turns"]:
                tag_freq.update(t.get("tags", []))
                if t.get("request_type"):
                    req_freq[t["request_type"]] += 1
            lab = d["label"]
            n_label[lab] += 1
            remote_tags = set().union(*(set(t.get("tags", [])) for t in d["turns"]))
            for tag in ("SAFE_ADVICE", "AUTH", "THREAT", "PROBE", "URGENCY"):
                if tag in remote_tags:
                    audit[lab][tag] += 1
            full = norm(" ".join(t["text"] for t in d["turns"]))
            for phrase in ("biztonsági", "kódot", "nem kér", "visszahív", "sürgős", "azonnal"):
                if phrase in full:
                    audit[lab][f"'{phrase}'"] += 1
            openings[lab][" ".join(norm(d["turns"][0]["text"]).split()[:3])] += 1

    print("\n=== Összesítés ===")
    print(f"Érvényes: {n_ok}   Hibás: {n_bad}")
    for lab, lens in turn_lens.items():
        print(f"{lab}: {len(lens)} db, átlag {sum(lens)/len(lens):.1f} turn")
    print(f"ebből nehéz negatív: {hard_legit}")
    if crit_pos:
        print(f"critical_turn relatív helye (átlag): {sum(crit_pos)/len(crit_pos):.2f}")
    print("Forgatókönyvek:", dict(sorted(by_scen.items())))
    print("Címkék:", dict(tag_freq.most_common()))
    print("Kéréstípusok:", dict(req_freq.most_common()))

    if len(n_label) == 2:
        print("\n=== Rövidítés-audit (a párbeszédek hány %-ában fordul elő) ===")
        print("Ha egy jel csak az egyik osztályban gyakori, a modell abból 'csalhat'. >40 pontos eltérés = figyelmeztetés.")
        keys = sorted(set(audit["scam"]) | set(audit["legit"]))
        expected = {"URGENCY", "ISOLATION"}  # rendőrségi/banki útmutatók szerint valódi csalásjelek
        for k in keys:
            ps = 100 * audit["scam"][k] / n_label["scam"]
            pl = 100 * audit["legit"][k] / n_label["legit"]
            flag = ""
            if abs(ps - pl) > 40:
                flag = "  (valós csalásjel, várt eltérés)" if k in expected else "  <-- FIGYELEM"
            print(f"  {k:<16} scam {ps:5.1f}%   legit {pl:5.1f}%{flag}")
        ls, ll = turn_lens["scam"], turn_lens["legit"]
        print(f"  átlagos hossz    scam {sum(ls)/len(ls):5.1f}    legit {sum(ll)/len(ll):5.1f} turn")
        # nyitómondat: osztályspecifikus-e (nem az a baj, ha gyakori, hanem ha csak az egyik osztályban az)
        all_open = set(openings["scam"]) | set(openings["legit"])
        worst = max(all_open, key=lambda o: abs(openings["scam"][o] / n_label["scam"] - openings["legit"][o] / n_label["legit"]))
        ds = 100 * openings["scam"][worst] / n_label["scam"]
        dl = 100 * openings["legit"][worst] / n_label["legit"]
        warn = "  <-- FIGYELEM" if abs(ds - dl) > 25 else ""
        print(f"  legeltérőbb nyitás: '{worst}'  scam {ds:.0f}%   legit {dl:.0f}%{warn}")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
