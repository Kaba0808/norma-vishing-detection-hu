"""Generálási terv a 400 → 1000 hívásos bővítéshez (batch11–25, 600 hívás), KVÓTÁKKAL.

A plan_v3.csv (batch07–25) első 160 sora már elkészült (batch07–10). Ez a terv a maradék 600-at váltja ki úgy,
hogy a 400-as diagnosztika (14-es dokumentum) hiányait célzottan pótolja:

  1. Kéréstípus-minimum: minden káros típusból ≥ 30, a könnyen összetéveszthető ártalmatlanokból
     (FAVOR, PAY_KNOWN) ≥ 50 a teljes 1000-ben. A 400-asban a ≤ 15 példás típusok felidézése 0–21% volt,
     a ≥ 28 példásoké 68–90%. A kérést a forgatókönyv tipikus kérései közül a HIÁNY arányában sorsoljuk.
  2. Kontrasztpárok (Cho & Seo 2025: a negatív minta a csalás témáját tükrözze, különben a modell rövidítést tanul):
       - PAY_KNOWN „számlaszámra utald” szóhasználattal (díjbekérő, közös költség) ↔ csaló TRANSFER_OTHER;
       - valódi figyelmeztetés, amely KIMONDJA a káros cselekvést („soha ne utaljon…”, „ne telepítsen AnyDesket”)
         a valódi hívások ~25%-ában (neg_warning) ↔ csaló hamis megnyugtatása (SAFE_ADVICE_FAKE).
  3. Az egyik osztályban sem hiányozhat viselkedés: N12 (valódi követeléskezelő/szerződésmódosítás, OBJECTION),
     N13 (valódi befektetési tanácsadó, INVESTMENT szerep), valódi titoktartás (meglepetés, ISOLATION).
  4. Változatlan: 75% ikerpár, 10% visszahívásos csaló, 20% rejtett csaló, hossz 40/45/15%, stílusok.

    py scripts/plan_v4.py            → data_spec/plan_v4.csv  (P0161–P0760, batch11–25)
"""
from __future__ import annotations

import collections
import csv
import json
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
import sys  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from plan_dialogs import EASY, LEGIT_REQ, LENGTHS, OPENINGS, QUIRKS, SCAM_TACTICS, STYLES, TWIN, pick_age  # noqa: E402

TARGET = 30                     # káros típusonként
TARGET_BENIGN = {"FAVOR": 50, "PAY_KNOWN": 50}
LEGIT_REQ = {**LEGIT_REQ, "N12": ["PAY_KNOWN", "SELF_SERVICE", "VISIT_IN_PERSON"],
             "N13": ["VISIT_IN_PERSON", "SELF_SERVICE"],
             "N09": ["PAY_KNOWN", "FAVOR", "TRANSFER_OTHER"], "N10": ["FAVOR", "VISIT_IN_PERSON", "PAY_KNOWN"]}
TWIN = {**TWIN, "S07": ["N13", "N06"], "S08": ["N10", "N07", "N12"], "S09": ["N08", "N12"]}
LEGIT_TACTICS = ["BAD_NEWS", "URGENCY", "TRUST", "SAFE_ADVICE", "PROBE"]
SPECIAL = {"N12": 20, "N13": 18, "ISOLATION_LEGIT": 15}     # a 13-as dokumentum 1000-es megjegyzése szerint


def current_counts():
    c = collections.Counter()
    for f in (ROOT / "data" / "v2" / "raw").glob("*.jsonl"):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                # hívásonként az első kérés típusa (a terv is hívásonként egy fő kérést ad)
                first = next((t["request_type"] for t in d["turns"] if t.get("request_type")), None)
                if first:
                    c[first] += 1
    return c


def main():
    rng = random.Random(11)
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    pol = yaml.safe_load((ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8"))
    v3 = list(csv.DictReader((ROOT / "data_spec" / "plan_v3.csv").open(encoding="utf-8")))
    scams = [r["scenario"] for r in v3 if int(r["batch"][5:]) >= 11 and r["label"] == "scam"]   # 300, a v3 sorrendjében
    have = current_counts()
    need = collections.Counter({t: max(0, TARGET - have[t]) for s in tax["scam_scenarios"].values()
                                for t in s["typical_requests"]})
    for t, n in TARGET_BENIGN.items():
        need[t] = max(0, n - have[t])

    # különleges valódi hívások helyei (a batch-ek között egyenletesen)
    legit_slots = list(range(300))
    rng.shuffle(legit_slots)
    special = {}
    for kind, n in SPECIAL.items():
        for _ in range(n):
            special[legit_slots.pop()] = kind

    rows = []
    for k, s in enumerate(scams):
        batch = 11 + k // 20
        initiated = "user" if rng.random() < 0.10 else "remote"
        opts = tax["scam_scenarios"][s]["typical_requests"]
        w = [max(0, need[t]) ** 2 + 1 for t in opts]                         # hiány-arányos sorsolás
        req = rng.choices(opts, weights=w)[0]
        need[req] -= 1
        tactics = rng.sample(SCAM_TACTICS, rng.choice([2, 3, 3, 4]))
        scam = {"batch": f"batch{batch:02d}", "label": "scam", "scenario": s, "twin_of": "",
                "role": pol["role_by_scenario"][s], "request": req, "age": pick_age(rng, s),
                "style": rng.choice(STYLES),
                "outcome": rng.choices(["user_complied", "partially_complied", "user_refused", "user_hung_up"],
                                       weights=[40, 15, 30, 15])[0],
                "length": rng.choice(LENGTHS), "register": rng.choice(["magazo", "magazo", "tegezo"]),
                "opening": "callback" if initiated == "user" else rng.choice(OPENINGS[:-1]),
                "initiated_by": initiated, "tactics": "+".join(tactics),
                "stealth": "igen" if rng.random() < 0.20 else "", "neg_warning": "",
                "quirks": "+".join(rng.sample(QUIRKS, 2))}
        kind = special.get(k)
        if kind in ("N12", "N13"):
            sc, twin = kind, (s if kind == "N13" and s == "S07" else "")
        elif kind == "ISOLATION_LEGIT":
            sc, twin = rng.choice(["N03", "N09", "N10"]), ""
        else:
            sc = rng.choice(TWIN[s]) if rng.random() < 0.75 else rng.choice(EASY)
            twin = s if sc not in EASY else ""
        lopts = LEGIT_REQ[sc]
        lreq = rng.choices(lopts, weights=[max(0, need.get(t, 0)) ** 2 + 1 for t in lopts])[0]
        if lreq in need:
            need[lreq] -= 1
        ltac = rng.sample(LEGIT_TACTICS, rng.choice([0, 1, 2, 2, 3]))
        if kind == "N12":
            ltac = sorted(set(ltac) | {"OBJECTION"})
        if kind == "ISOLATION_LEGIT":
            ltac = sorted(set(ltac) | {"ISOLATION"})
        legit = {"batch": scam["batch"], "label": "legit", "scenario": sc, "twin_of": twin,
                 "role": pol["role_by_scenario"][sc], "request": lreq, "age": pick_age(rng, sc),
                 "style": rng.choice(STYLES), "outcome": "call_ended_normally", "length": rng.choice(LENGTHS),
                 "register": rng.choice(["magazo", "magazo", "tegezo"]), "opening": rng.choice(OPENINGS),
                 "initiated_by": "user" if sc == "N02" or rng.random() < 0.10 else "remote",
                 "tactics": "+".join(ltac), "stealth": "",
                 "neg_warning": "igen" if rng.random() < 0.25 else "",
                 "quirks": "+".join(rng.sample(QUIRKS, 2))}
        rows += [scam, legit]

    out = ROOT / "data_spec" / "plan_v4.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["plan_id"] + list(rows[0].keys()))
        w.writeheader()
        for i, r in enumerate(rows, 161):
            w.writerow({"plan_id": f"P{i:04d}", **r})
    tot = collections.Counter(have)
    for r in rows:
        if r["request"] != "-":
            tot[r["request"]] += 1
    print(f"{len(rows)} sor -> {out}")
    print("Várható hívásonkénti fő kéréstípus az 1000-ben (most + terv):")
    for t in sorted(tot, key=lambda t: tot[t]):
        flag = "  <-- kevés" if tot[t] < (TARGET_BENIGN.get(t, TARGET)) else ""
        print(f"  {t:<22} {have[t]:>3} + {tot[t] - have[t]:>3} = {tot[t]:>4}{flag}")
    sc = collections.Counter(r["scenario"] for r in rows if r["label"] == "legit")
    print("Valódi forgatókönyvek:", dict(sorted(sc.items())))
    print("neg_warning valódi hívás:", sum(r["neg_warning"] == "igen" for r in rows),
          "| valódi OBJECTION:", sum("OBJECTION" in r["tactics"] for r in rows if r["label"] == "legit"),
          "| valódi ISOLATION:", sum("ISOLATION" in r["tactics"] for r in rows if r["label"] == "legit"))


if __name__ == "__main__":
    main()
