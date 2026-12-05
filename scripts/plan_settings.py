"""Helyszín/szituáció oszlop a plan_v4.csv-hez (batch13-tól), SZIMMETRIKUSAN a két osztályra.

Miért? A batch11–12 hívásainak nagy része „otthon, nyugodt helyzetben” játszódik. A valódi hívások vezetés közben,
értekezletről kilépve, sorban állva, külföldön (roaming) vagy egy idős rokon helyett intézve is jönnek – ez más
mondatszerkezetet (rövidebb válasz, félbeszakítás, zaj említése) és más átirathibát hoz. Minden kötegben a csalások és
a valódi hívások UGYANAZT a helyszín-eloszlást kapják, hogy a helyszín ne lehessen rövidítés.

    py scripts/plan_settings.py      → a data_spec/plan_v4.csv kap egy 'setting' oszlopot (a batch13 a tényleges értékekkel)
"""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {"otthon": 5, "auto": 2, "munkahely": 2, "sorban": 2, "kulfold": 2, "helyette": 2,
            "tomegkozl": 2, "varoterem": 2, "nyilvanos": 1}            # súlyok 20-as osztályonkénti kvótához
HU = {"otthon": "otthon", "auto": "autóban, kihangosítva", "munkahely": "munkahelyen / értekezletről kilépve",
      "sorban": "boltban, postán, piacon sorban állva", "kulfold": "külföldön nyaralva (roaming)",
      "helyette": "egy idős szülő/rokon ügyét intézi helyette", "tomegkozl": "tömegközlekedésen",
      "varoterem": "rendelőben, váróteremben", "nyilvanos": "egyéb nyilvános hely (könyvtár, edzőterem)"}
BATCH13 = {  # a batch13a ténylegesen megírt helyszínei + a batch13b kiosztása
    "P0241": "sorban", "P0242": "otthon", "P0243": "munkahely", "P0244": "sorban", "P0245": "otthon", "P0246": "otthon",
    "P0247": "otthon", "P0248": "otthon", "P0249": "munkahely", "P0250": "auto", "P0251": "auto", "P0252": "otthon",
    "P0253": "otthon", "P0254": "otthon", "P0255": "kulfold", "P0256": "varoterem", "P0257": "sorban", "P0258": "tomegkozl",
    "P0259": "munkahely", "P0260": "nyilvanos",
    "P0261": "helyette", "P0262": "helyette", "P0263": "tomegkozl", "P0264": "kulfold", "P0265": "varoterem",
    "P0266": "munkahely", "P0267": "kulfold", "P0268": "munkahely", "P0269": "otthon", "P0270": "auto",
    "P0271": "otthon", "P0272": "sorban", "P0273": "auto", "P0274": "otthon", "P0275": "sorban", "P0276": "otthon",
    "P0277": "nyilvanos", "P0278": "tomegkozl", "P0279": "munkahely", "P0280": "varoterem"}


def main():
    path = ROOT / "data_spec" / "plan_v4.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    rng = random.Random(13)
    pool = [s for s, w in SETTINGS.items() for _ in range(w)]          # 20 elem = egy osztály egy kötegben
    for b in sorted({r["batch"] for r in rows}):
        n = int(b[5:])
        for lab in ("scam", "legit"):
            rs = [r for r in rows if r["batch"] == b and r["label"] == lab]
            if n < 13:
                for r in rs:
                    r["setting"] = ""
            elif n == 13:
                for r in rs:
                    r["setting"] = BATCH13[r["plan_id"]]
            else:
                p = pool[:]
                rng.shuffle(p)
                for r, s in zip(rs, p):
                    r["setting"] = s
    fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("setting oszlop kész:", path)


if __name__ == "__main__":
    main()
