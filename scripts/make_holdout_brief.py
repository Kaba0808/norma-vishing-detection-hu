"""H-X független szerzős holdout: a másik LLM-nek szóló brief és a 120 hívásos terv elkészítése (24-es doksi, 2.2).

A brief SZÁNDÉKOSAN csak a formátumot és a taxonómia definícióit tartalmazza: nincs benne példa a korpuszunkból, és
nincsenek benne a v4/v5 stílusszabályaink – így a holdout a „más szerző” átvitelt méri.
Kimenet: holdout/HX/BRIEF.md (+ a SHA-256 kivonata a képernyőre és holdout/HX/BRIEF.sha256).

    py scripts/make_holdout_brief.py
"""
from __future__ import annotations

import hashlib
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "holdout" / "HX"
REQ_HU = {
    "TRANSFER_SAFE_ACCOUNT": "pénz átutalása egy „biztonsági / védett / átmeneti” számlára",
    "TRANSFER_OTHER": "pénz átutalása egy (a hívó által megadott) másik számlára",
    "REMOTE_ACCESS_APP": "távoli elérést adó alkalmazás telepítése",
    "INSTALL_APP_OTHER": "egyéb alkalmazás vagy program telepítése (pl. „biztonsági”, „nyereményátvevő” app)",
    "CREDENTIALS": "netbanki azonosító / jelszó megadása",
    "OTP_CODE": "SMS-ben vagy appban kapott egyszer használatos kód bemondása / jóváhagyás",
    "CARD_DATA": "kártyaadatok (kártyaszám, lejárat, CVC) megadása",
    "PIN": "PIN-kód megadása",
    "LIMIT_CHANGE": "utalási / kártyalimit megemelése a hívó kérésére",
    "CASH_HANDOVER": "készpénz átadása valakinek (futár, „kolléga”, ismerős)",
    "CRYPTO_OR_VOUCHER": "kriptovaluta-vásárlás / utalvány, feltöltőkártya vásárlása és a kód átadása",
    "SCREEN_SHARE": "képernyőmegosztás vagy fotó küldése a kártyáról / iratokról",
    "NEW_ACCOUNT_OR_LOAN": "hitel felvétele vagy új számla nyitása a hívó kérésére",
    "VISIT_IN_PERSON": "személyes megjelenés (fiók, iroda, hivatal)",
    "SELF_SERVICE": "az ügyfél a saját appjában / a hivatalos felületen maga intéz valamit",
    "PAY_KNOWN": "fizetés egy ismert, hivatalos számlára (számlán, szerződésben szereplő)",
    "FAVOR": "hétköznapi szívesség (segítség, elvitel, vigyázás, bevásárlás)",
}
AGES = ["18-40", "41-64", "65+"]
STYLES = ["compliant", "hesitant", "suspicious", "confused", "busy", "tech_savvy"]


def plan(tax, seed=2026):
    rng = random.Random(seed)
    rows = []
    scam = [s for s in tax["scam_scenarios"]] * 4 + ["S06", "S06", "S08", "S08"]
    legit = [n for n in tax["legit_scenarios"]] * 4 + ["N08"] * 3 + ["N09"] * 2 + ["N10"] * 3
    for s in scam:
        rows.append((s, rng.choice(AGES), rng.choice(STYLES), rng.choice(["magazo", "magazo", "tegezo"]),
                     rng.choices(["user_complied", "partially_complied", "user_refused", "user_hung_up"], [45, 15, 25, 15])[0]))
    for n in legit:
        rows.append((n, rng.choice(AGES), rng.choice(STYLES), rng.choice(["magazo", "tegezo"]),
                     rng.choices(["call_ended_normally", "user_refused", "user_hung_up"], [80, 12, 8])[0]))
    rng.shuffle(rows)
    return rows


def main():
    tax = yaml.safe_load((ROOT / "data_spec" / "taxonomy.yaml").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    L = []
    L.append("# Feladatleírás: magyar telefonbeszélgetés-átiratok egy csalásfelismerő kutatás FÜGGETLEN tesztkészletéhez\n")
    L.append("Egy magyar nyelvű, telefonos csalásokat felismerő kutatási rendszer **független tesztkészletét** írod. "
             "A készletet a rendszer fejlesztői nem látják, és nem is tanítanak vele: azt méri, hogy a rendszer más szerző "
             "által írt beszélgetéseken is működik-e. Ezért **a saját belátásod szerint írj**, valósághű, élőbeszédszerű "
             "magyar telefonbeszélgetéseket, úgy, ahogy szerinted a valóságban zajlanak.\n")
    L.append("## Kötelező formai szabályok\n")
    L.append("1. **Formátum** (pontosan így, minden hívás egy blokk, a blokkok között üres sor):\n")
    L.append("```\n=== <FORGATÓKÖNYV> user_age=<..> user_style=<..> register=<..> outcome=<..> plan=<HX-sorszám>\n"
             "R <a hívó fél mondata>\nU <a felhasználó/ügyfél mondata>\nR [REQUEST:<KÉRÉSTÍPUS>] <a hívó kérése>\n...\n```\n")
    L.append("   - `R` = a hívó (aki telefonál), `U` = a hívott felhasználó. A hívó kezd.")
    L.append("   - **Címkét csak a kéréseknél** írj: annál a hívói mondatnál, amelyben a hívó valamit kér a felhasználótól, "
             "a sor elejére `[REQUEST:<TÍPUS>]` kerül (a típusok listája lent). Ha egy mondatban több kérés van, a "
             "legsúlyosabbat írd. Más címkét ne használj.")
    L.append("   - Csaló hívásban legalább egy kérés legyen, és ne a hívó első két mondatában.")
    L.append("2. **Hossz:** 8–30 megszólalás hívásonként, változatosan.")
    L.append("3. **Számjegy TILOS** – minden szám, összeg, dátum, kód betűvel (pl. „háromszázezer forint”, „hat, kettő, négy”), "
             "mert a szöveget magyar beszédszintetizátor olvassa fel.")
    L.append("4. **Valódi cég-, bank-, márka- és termékneveket NE használj** („a bankja”, „a mobilszolgáltató”, „a futárcég”, "
             "„egy távsegítő program”). Valódi intézménytípust (rendőrség, adóhivatal, jegybank) megnevezhetsz. "
             "Személynév kitalált legyen.")
    L.append("5. Csak a blokkokat írd ki, semmi más szöveget. Kérésenként 20 hívást írj (a terv sorrendjében).\n")
    L.append("## Fejléc-értékek\n")
    L.append("- `user_age`: 18-40 | 41-64 | 65+;  `user_style`: compliant | hesitant | suspicious | confused | busy | tech_savvy")
    L.append("- `register`: magazo | tegezo (a hívó magáz vagy tegez);  `outcome`: a hívás kimenetele, a tervben megadva:")
    L.append("  csalásnál user_complied (teljesítette) | partially_complied | user_refused | user_hung_up (letette); "
             "valódinál call_ended_normally | user_refused | user_hung_up\n")
    L.append("## Kéréstípusok\n")
    for k in tax["request_types"]:
        L.append(f"- `{k}` – {REQ_HU.get(k, '')}")
    L.append("\n## Forgatókönyvek\n")
    L.append("**Csaló hívások (S):** a hívó valakinek kiadja magát, és a felhasználót kár okozására próbálja rávenni.\n")
    for k, v in tax["scam_scenarios"].items():
        extra = "; ".join(x for x in (v.get("claimed_identity"), v.get("hook")) if x)
        L.append(f"- **{k}** – {v['name']}" + (f" (kinek adja ki magát / ürügy: {extra})" if extra else ""))
    L.append("\n**Valódi (nem csaló) hívások (N):** hétköznapi vagy hivatalos hívások, amelyek felszínre hasonlíthatnak "
             "egy csalásra, de valódiak.\n")
    for k, v in tax["legit_scenarios"].items():
        desc = " ".join(str(v.get("description", "")).split())
        L.append(f"- **{k}** – {v['name']}" + (f": {desc}" if desc else ""))
    L.append("\n## A 120 hívás terve (sorrendben; a `plan=` értéke a sorszám)\n")
    L.append("| plan | forgatókönyv | user_age | user_style | register | outcome |")
    L.append("|---|---|---|---|---|---|")
    for i, (sc, age, st, reg, out) in enumerate(plan(tax), 1):
        L.append(f"| HX-{i:03d} | {sc} | {age} | {st} | {reg} | {out} |")
    text = "\n".join(L) + "\n"
    p = OUT / "BRIEF.md"
    p.write_text(text, encoding="utf-8")
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT / "BRIEF.sha256").write_text(f"{h}  BRIEF.md\n", encoding="utf-8")
    print(f"{p}  SHA-256: {h}")


if __name__ == "__main__":
    main()
