"""Generálási terv (munkalap) a HU-VISH adatkészlet bővítéséhez – a sokféleség előre kiosztva, ellenőrizhetően.

Miért? A puszta mennyiség nem elég: a modell akkor tanul jól, ha minden csalástípus sokféle szereplővel, kéréssel,
nyomásgyakorlással, áldozati személyiséggel, hosszal és kimenetellel szerepel, és minden csalásnak van egy
szerepben/témában illesztett VALÓDI ikerpárja (a modell így nem a témát, hanem a viselkedést tanulja).
Mintául szolgáló irodalom: TeleAntiFraud-28k (valós ASR + LLM-utánzás + többügynökös szimuláció),
COVA (többügynökös generálás + minőségaudit), VishBox v2 (taktika-pályák, áldozati érzelmi állapot).

Kimenet: data_spec/plan_v3.csv – soronként egy megírandó hívás specifikációja, 40-es kötegekben
(20 csalás + 20 valódi, a valódiak 75%-a az adott csalás ikerpárja).

Használat:  py scripts/plan_dialogs.py [--n 760] [--seed 7]
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

SCAM_QUOTA = {"S01": 40, "S02": 25, "S03": 25, "S04": 30, "S05": 20, "S06": 35, "S07": 35, "S08": 25,
              "S09": 25, "S10": 20, "S11": 30, "S12": 25, "S13": 20, "S14": 25}          # = 380
TWIN = {"S01": ["N01"], "S02": ["N01", "N05"], "S03": ["N02", "N01"], "S04": ["N04"], "S05": ["N04", "N06"],
        "S06": ["N03"], "S07": ["N06"], "S08": ["N10", "N07"], "S09": ["N08", "N07"], "S10": ["N05"],
        "S11": ["N04"], "S12": ["N01", "N02"], "S13": ["N11"], "S14": ["N01", "N02"]}
EASY = ["N08", "N09", "N10"]
LEGIT_REQ = {"N01": ["SELF_SERVICE", "VISIT_IN_PERSON", "-"], "N02": ["LIMIT_CHANGE", "SELF_SERVICE", "VISIT_IN_PERSON"],
             "N03": ["TRANSFER_OTHER", "CASH_HANDOVER", "FAVOR"], "N04": ["VISIT_IN_PERSON", "-"],
             "N05": ["REMOTE_ACCESS_APP", "SELF_SERVICE"], "N06": ["VISIT_IN_PERSON", "-"],
             "N07": ["PAY_KNOWN", "FAVOR"], "N08": ["SELF_SERVICE", "PAY_KNOWN", "-"],
             "N09": ["TRANSFER_OTHER", "PAY_KNOWN", "FAVOR"], "N10": ["FAVOR", "VISIT_IN_PERSON", "-"],
             "N11": ["VISIT_IN_PERSON", "PAY_KNOWN"]}
AGE = {"S06": [0.05, 0.15, 0.80], "S07": [0.30, 0.55, 0.15], "S08": [0.50, 0.35, 0.15], "S13": [0.15, 0.45, 0.40],
       "N03": [0.20, 0.35, 0.45]}                       # 18-40 / 41-64 / 65+
STYLES = ["compliant", "hesitant", "suspicious", "confused", "busy", "tech_savvy"]
OPENINGS = ["direct_intro", "name_check", "pretext_question", "small_talk", "callback"]
SCAM_TACTICS = ["THREAT", "URGENCY", "ISOLATION", "TRUST", "OBJECTION", "SAFE_ADVICE_FAKE", "SECOND_CALLER"]
LEGIT_TACTICS = ["BAD_NEWS", "URGENCY", "TRUST", "SAFE_ADVICE", "PROBE"]
LENGTHS = (["short"] * 40) + (["medium"] * 45) + (["long"] * 15)
QUIRKS = ["töltelékszavak", "közbevágás", "félreértés/visszakérdezés", "rossz vonal", "háttérzaj említése",
          "tájszó/ regionális fordulat", "önjavítás", "hosszú hallgatás"]


def pick_age(rng, key):
    w = AGE.get(key, [0.30, 0.40, 0.30])
    return rng.choices(["18-40", "41-64", "65+"], weights=w)[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=760)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--start-batch", type=int, default=7)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    pol = yaml.safe_load((ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8"))

    scams = [s for s, k in SCAM_QUOTA.items() for _ in range(k)]
    rng.shuffle(scams)
    scams = scams[: args.n // 2]
    rows = []
    for k, s in enumerate(scams):
        batch = args.start_batch + k // 20
        initiated = "user" if rng.random() < 0.10 else "remote"
        tactics = rng.sample(SCAM_TACTICS, rng.choice([2, 3, 3, 4]))
        stealth = rng.random() < 0.20
        scam = {
            "batch": f"batch{batch:02d}", "label": "scam", "scenario": s, "twin_of": "",
            "role": pol["role_by_scenario"][s],
            "request": rng.choice(tax["scam_scenarios"][s]["typical_requests"]),
            "age": pick_age(rng, s), "style": rng.choice(STYLES),
            "outcome": rng.choices(["user_complied", "partially_complied", "user_refused", "user_hung_up"],
                                   weights=[40, 15, 30, 15])[0],
            "length": rng.choice(LENGTHS), "register": rng.choice(["magazo", "magazo", "tegezo"]),
            "opening": "callback" if initiated == "user" else rng.choice(OPENINGS[:-1]),
            "initiated_by": initiated, "tactics": "+".join(tactics), "stealth": "igen" if stealth else "",
            "quirks": "+".join(rng.sample(QUIRKS, 2)),
        }
        twin_sc = rng.choice(TWIN[s]) if rng.random() < 0.75 else rng.choice(EASY)
        legit = {
            "batch": scam["batch"], "label": "legit", "scenario": twin_sc,
            "twin_of": s if twin_sc not in EASY else "",
            "role": pol["role_by_scenario"][twin_sc], "request": rng.choice(LEGIT_REQ[twin_sc]),
            "age": pick_age(rng, twin_sc), "style": rng.choice(STYLES), "outcome": "call_ended_normally",
            "length": rng.choice(LENGTHS), "register": rng.choice(["magazo", "magazo", "tegezo"]),
            "opening": rng.choice(OPENINGS), "initiated_by": "user" if twin_sc == "N02" or rng.random() < 0.10 else "remote",
            "tactics": "+".join(rng.sample(LEGIT_TACTICS, rng.choice([0, 1, 2, 2, 3]))), "stealth": "",
            "quirks": "+".join(rng.sample(QUIRKS, 2)),
        }
        rows += [scam, legit]

    out = ROOT / "data_spec" / "plan_v3.csv"
    fields = ["plan_id"] + list(rows[0].keys())
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            w.writerow({"plan_id": f"P{i:04d}", **r})
    print(f"{len(rows)} sor -> {out}  ({len(rows) // 40} köteg, {args.start_batch:02d}-tól)")


if __name__ == "__main__":
    main()
