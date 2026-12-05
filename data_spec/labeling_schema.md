# HU-VISH – címkézési séma

## Egy párbeszéd (JSONL-sor)
```json
{
  "id": "S01-0001",
  "label": "scam",                 // "scam" | "legit"
  "scenario": "S01",               // taxonomy.yaml kulcs
  "initiated_by": "remote",        // ki kezdeményezte a hívást: "remote" | "user"
  "variant": {
    "user_age": "65+",             // "18-40" | "41-64" | "65+"
    "user_style": "hesitant",      // "compliant" | "hesitant" | "suspicious" | "confused"
    "remote_skill": "professional",// csak scam: "amateur" | "professional"
    "length": "medium",            // "short" (6-14 turn) | "medium" (15-25) | "long" (26-40)
    "second_caller": false,        // csak scam: bekapcsolnak-e egy második "kollégát"
    "register": "magazo"           // "magazo" | "tegezo"
  },
  "turns": [
    {"i": 0, "speaker": "remote", "text": "...", "tags": ["AUTH"], "request_type": null},
    {"i": 1, "speaker": "user",   "text": "...", "tags": [],       "request_type": null}
  ],
  "critical_turn": 6,              // scam: az első REQUEST-et tartalmazó remote turn indexe; legit: null
  "outcome": "user_refused",       // "user_complied" | "user_refused" | "user_hung_up" | "call_ended_normally"
  "ambiguous": false
}
```

`speaker`: **remote** = a vonal túloldala (a potenciálisan csaló fél), **user** = a védett felhasználó.
Ez ügyfél által kezdeményezett hívásnál (N02) is így marad.

## Manipulációs szakasz-címkék (turn-szintű, több is lehet; csak remote turnön)
| Címke | Jelentés |
|---|---|
| AUTH | tekintélyre hivatkozás: bank, rendőrség, MNB, hatóság bemutatkozása, beosztás, azonosító |
| THREAT | probléma vagy fenyegetés: illetéktelen tranzakció, veszélyben a pénz, eljárás, letartóztatás |
| URGENCY | sürgetés, időnyomás („most azonnal”, „percek kérdése”) |
| ISOLATION | titoktartás, ne tegye le, ne szóljon a banknak / családnak, ne menjen fiókba |
| TRUST | bizalomépítés: valós adatok visszamondása, hamis ügyszám, „kapcsolom a kollégát” |
| PROBE | adatfeltérképezés: milyen bankok, mennyi pénz, telefonról vagy gépről bankol |
| OBJECTION | kételkedés kezelése, megnyugtatás, nyomásfokozás ellenvetésre |
| REQUEST | **kritikus kérés** – kötelező mellé `request_type` (taxonomy.yaml) |
| SAFE_ADVICE | biztonságos gyakorlat: „kódot nem kérünk”, „hívjon vissza a hivatalos számon” (jellemzően legit) |

Legit párbeszédben is lehet AUTH, THREAT (pl. N01: „gyanús tranzakciót láttunk”) vagy PROBE –
**REQUEST viszont soha**. Ez a nehéz negatívok lényege.

A SAFE_ADVICE **csalóban is előfordulhat** (bizalomszerzés: „a bank sosem kér kódot…”, majd mégis kér).
Így a modell nem tanulhatja meg, hogy egy biztonsági mondat elhangzása önmagában legit hívást jelent.

## Kiértékeléshez levezetett mennyiségek
- **Előtag-osztályozás:** a modell minden turn után megkapja az addigi szöveget (`turns[0..k]`), és kockázati pontszámot ad.
- **Korai riasztás:** scam párbeszédnél sikeres, ha a riasztás a `critical_turn`-nél korábbi vagy azzal egyező turnön történik.
- **Idő a riasztásig:** a TTS-sel generált hang turn-hosszaiból másodpercben.
- **Téves riasztás:** legit párbeszédben bármely turnön riasztás → hamis pozitív (külön nehéz és könnyű negatívokra).
