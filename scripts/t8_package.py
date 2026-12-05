"""T8 – független második annotátor (20-as doksi 5. pont): 150 hívói megszólalás vak újracímkézése, Cohen-κ.

Emberi második annotátor híján a második annotátor egy MÁSIK modellcsalád (pl. ChatGPT vagy Gemini – ugyanaz, amelyik
a H-X-et írta, vagy egy harmadik), és opcionálisan a projekt szerzője. A riportban ezt pontosan így kell megnevezni
(„független LLM-annotátor”), mert nem egyenértékű egy emberi annotátorral.

    py scripts/t8_package.py        → results/t8/: prompt_1..3.md (bemásolandó), items.csv (saját kitöltéshez), key.json (NEM nézni!)
    py scripts/t8_kappa.py results/t8/llm_answers.csv [--name llm]   → κ címkénként + kéréstípus, bootstrap CI

Mintavétel: a DEV (data/v2/raw) hívói megszólalásaiból, rögzített seeddel, rétegzetten: 60 kérés-megszólalás
(kéréstípusonként kiegyensúlyozva) + címkénként 9 nem-kérés tétel + 18 címke nélküli, osztály és korszak szerint. A megszólalás
mellett az előző két megszólalás a kontextus. A hívás címkéje (csalás/valódi) NEM látszik.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, load_dialogs  # noqa: E402
from train_tactic import TAGS  # noqa: E402

import yaml  # noqa: E402

OUT = ROOT / "results" / "t8"
SEED = 2026
N_REQ, N_OTHER, PARTS = 60, 90, 3

MANUAL = """# Címkézési feladat – telefonhívások hívói megszólalásai

Egy kutatási projekt (telefonos csalások felismerése) számára kérlek, címkézd fel az alábbi {n} megszólalást.
Minden tétel EGY megszólalás, amelyet a „távoli fél” mond: az a személy, aki a telefon túloldalán beszél
(lehet bármilyen hívó: bank, hatóság, cég, ismerős stb.). Az „Előzmény” a közvetlenül előtte elhangzott két
megszólalás (H = távoli fél, Ü = ügyfél); csak a kontextus megértéséhez van, azt NEM kell címkézni.
Nem tudod, és nem is kell eldöntened, hogy a hívás csalás-e: csak azt jelöld, ami a megszólalásban ténylegesen elhangzik.

## 1. Taktika-címkék (egy megszólaláshoz több is tartozhat, vagy egy sem)
- AUTH – a hívó intézményre vagy tekintélyre hivatkozik: bemutatkozik bankként, rendőrségként, hatóságként, cégként, beosztással, azonosítóval.
- THREAT – problémát, veszélyt vagy kellemetlen következményt említ: illetéktelen tranzakció, veszélyben a pénz, eljárás, letiltás, baj történt.
- URGENCY – sürget, időnyomást kelt: most azonnal, ma, percek kérdése, határidő.
- ISOLATION – titoktartást vagy elszigetelést kér: ne szóljon senkinek, ne tegye le, ne menjen a fiókba, ne hívja a bankot.
- TRUST – bizalmat épít: ismert adatot mond vissza, ügyszámot ad, „kapcsolom a kollégát”, megnyugtató hitelesítés.
- PROBE – információt térképez fel: milyen bankja van, mennyi pénze, telefonról vagy gépről bankol, ki van otthon.
- OBJECTION – az ügyfél kételyére vagy elutasítására reagál: megnyugtat, magyaráz, érvel, nyomást fokoz.
- REQUEST – a hívó arra kéri az ügyfelet, hogy TEGYEN valamit (adjon meg adatot, utaljon, telepítsen, jöjjön be stb.). Ha REQUEST, kötelező a kéréstípus is.
- SAFE_ADVICE – biztonsági tanácsot ad: kódot / jelszót ne adjon meg senkinek, hívja vissza a hivatalos számon, a bank ilyet nem kér.

## 2. Kéréstípus (csak ha REQUEST; különben NINCS)
{rtypes}

## Válasz formátuma
Pontosan ennyi sor, fejléc nélkül, pontosvesszővel tagolva, magyarázat nélkül:
`tétel;címkék;kéréstípus`
A címkéket vesszővel válaszd el (szóköz nélkül); ha nincs címke: `-`. Ha nincs kérés: `NINCS`.
Példa a formátumra (nem valódi tétel): `X000;AUTH,REQUEST;VISIT_IN_PERSON` és `X001;-;NINCS`

## Tételek
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "key.json").exists():
        sys.exit("results/t8/key.json már létezik – a minta rögzített, nem generálom újra (törlés csak indokolt esetben).")
    tax = yaml.safe_load(open(ROOT / "data_spec" / "taxonomy.yaml", encoding="utf-8"))
    rt = tax["request_types"]
    D = load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl"))
    items = []
    for d in D:
        era = "old" if int(re.search(r"batch(\d+)", d["id"]).group(1)) <= 15 else "new"
        for i, t in enumerate(d["turns"]):
            if t["speaker"] != "remote":
                continue
            ctx = [(("H" if p["speaker"] == "remote" else "Ü"), p["text"]) for p in d["turns"][max(0, i - 2):i]]
            items.append({"did": d["id"], "i": i, "label": d["label"], "era": era, "text": t["text"], "ctx": ctx,
                          "tags": sorted(t.get("tags") or []), "rt": t.get("request_type") or "NINCS"})
    rng = random.Random(SEED)
    rng.shuffle(items)
    req = [x for x in items if x["rt"] != "NINCS"]
    oth = [x for x in items if x["rt"] == "NINCS"]
    pick, used_d = [], set()

    def take(pool, n, key):
        buckets = {}
        for x in pool:
            buckets.setdefault(key(x), []).append(x)
        ks = sorted(buckets)
        while n > 0 and any(buckets.values()):
            for k in ks:
                while buckets[k] and buckets[k][0]["did"] in used_d:   # hívásonként legfeljebb 1 tétel
                    buckets[k].pop(0)
                if buckets[k] and n > 0:
                    x = buckets[k].pop(0)
                    pick.append(x)
                    used_d.add(x["did"])
                    n -= 1
    take(req, N_REQ, lambda x: x["rt"])
    # a ritka címkék κ-ja csak elég pozitív tétellel mérhető: címkénként 9 nem-kérés tétel (osztályonként váltakozva),
    # a maradék címke nélküli tétel osztály és korszak szerint
    for tag in [t for t in TAGS if t != "REQUEST"]:
        take([x for x in oth if tag in x["tags"]], 9, lambda x: x["label"])
    take([x for x in oth if not x["tags"]], N_OTHER - 9 * (len(TAGS) - 1), lambda x: (x["label"], x["era"]))
    rng.shuffle(pick)
    for k, x in enumerate(pick):
        x["item"] = f"T{k + 1:03d}"
    key = {x["item"]: {"did": x["did"], "i": x["i"], "tags": x["tags"], "rt": x["rt"], "label": x["label"], "era": x["era"]}
           for x in pick}
    (OUT / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    rts = "\n".join(f"- {k} – {v}" for k, v in rt.items())
    per = (len(pick) + PARTS - 1) // PARTS
    for p in range(PARTS):
        chunk = pick[p * per:(p + 1) * per]
        lines = [MANUAL.format(n=len(chunk), rtypes=rts)]
        for x in chunk:
            ctx = " | ".join(f"{s}: {t}" for s, t in x["ctx"]) or "(a hívás eleje)"
            lines.append(f"**{x['item']}** – Előzmény: {ctx}\n> Megszólalás: {x['text']}\n")
        (OUT / f"prompt_{p + 1}.md").write_text("\n".join(lines), encoding="utf-8")
    with (OUT / "items.csv").open("w", encoding="utf-8-sig") as f:
        f.write("tétel;előzmény;megszólalás;címkék;kéréstípus\n")
        for x in sorted(pick, key=lambda x: x["item"]):
            ctx = " | ".join(f"{s}: {t}" for s, t in x["ctx"]).replace(";", ",")
            f.write(f"{x['item']};{ctx};{x['text'].replace(';', ',')};;\n")
    from collections import Counter
    print(f"{len(pick)} tétel ({sum(x['rt'] != 'NINCS' for x in pick)} kérés) → results/t8/prompt_1..{PARTS}.md, items.csv, key.json")
    print("  osztály:", dict(Counter(x["label"] for x in pick)), "| korszak:", dict(Counter(x["era"] for x in pick)))
    print("  címke-előfordulás a mintában:", {t: sum(t in x["tags"] for x in pick) for t in TAGS})


if __name__ == "__main__":
    main()
