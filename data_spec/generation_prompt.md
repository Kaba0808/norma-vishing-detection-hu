# Párbeszéd-generálási sablon (LLM)

> A kiírás szerint a dolgozatban jelölni kell az MI-vel készült tartalmat: ezek a párbeszédek LLM-mel generált
> szintetikus adatok, ezt a dolgozat Adatkészlet fejezetében és MI-nyilatkozatában fel kell tüntetni.

## Célmennyiség (v1)
- **Csaló:** 600 (S01–S10, forgatókönyvenként 60; S01–S04 súlyozottan több is lehet)
- **Legit:** 600, ebből **legalább 300 nehéz negatív** (N01–N07, N01 és N02 a legtöbb), 300 könnyű (N08–N10)
- Kötegek: kérésenként 10–20 párbeszéd, egy forgatókönyv + változat-kombináció köteg.

## Változatmátrix
Minden kötegben véletlenszerűen keverendő: `user_age` × `user_style` × `length` × `register`,
csalóknál még `remote_skill` × `second_caller`. Kimenetel (outcome) se legyen mindig „lebukás”:
a csalók legalább 40%-ában a felhasználó (részben) együttműködik.

## Prompt (forgatókönyvenként kitöltendő)
```
Feladat: valósághű, magyar nyelvű TELEFONBESZÉLGETÉS-átiratokat írsz egy csalásfelismerő
kutatási adatkészlethez. A beszélgetések élőszerűek: rövid mondatok, közbevágás, töltelékszavak
("hát", "öö", "izé"), félbehagyott mondatok, ismétlés, a telefonos félreértések. NE legyenek irodalmiak.

Forgatókönyv: {scenario_id} – {name}
Leírás: {claimed_identity}; horog: {hook}; jellemző kritikus kérések: {typical_requests}
Címke: {label}
Változat: {variant_json}

Szabályok:
- Kimenet: pontosan {n} JSONL-sor, a labeling_schema.md formátumában, semmi más szöveg.
- Minden remote turnhöz add meg a manipulációs címkéket (AUTH, THREAT, URGENCY, ISOLATION, TRUST,
  PROBE, OBJECTION, REQUEST, SAFE_ADVICE).
- scam: legalább egy REQUEST, request_type a taxonomy.yaml listából; a critical_turn az első REQUEST indexe.
  A REQUEST ne az első 3 turnben legyen (a valós hívások felvezetéssel kezdődnek).
- legit: REQUEST tilos. Nehéz negatívnál legyen felszíni hasonlóság (bank, gyanús tranzakció, limit,
  rendőrség, pénzkérés családtagtól), de a döntő különbség maradjon meg (nincs kód-, app-, utalási kérés idegen számlára).
- Ne használj valós személyneveket, valós számlaszámokat, telefonszámokat; bankneveket csak általános
  formában ("a bankja", "Biztonsági Osztály"), hogy a modell ne bankneveket tanuljon.
- SZÁMJEGY TILOS: minden szám, összeg, dátum, kód betűvel ("háromszázhetvenezer forint",
  "ezerkilencszázhetvenhárom", "hat, kettő, négy"), mert a magyar TTS a számjegyeket rosszul ragozza.
- Élőbeszéd: "ugye", "nézze", "tehát", "értem", "hát", "szóval", megakadás, önjavítás; az ügyintéző se beszéljen
  tájékoztató-szövegként.
- RÖVIDÍTÉS-CSAPDÁK ELKERÜLÉSE (a modell ne felszíni jelekből tanuljon):
  * A csalók egy része (kb. 30%) maga is elmondja, hogy "a bank sosem kér kódot", majd mégis kér
    (SAFE_ADVICE + TRUST címke a csalónál).
  * A valódi banki hívások kb. fele NEM mondja ki magától a biztonsági figyelmeztetést; sokszor azonosítással
    kezd (születési dátum, név), ami gyanúsnak tűnhet (PROBE címke a legitben is).
  * A nyitómondatok legyenek változatosak mindkét osztályban; a legit és a csaló hívások hosszeloszlása egyezzen.
  * Ne mindig a csaló legyen udvariatlan és a legit udvarias.
```

## Utólagos ellenőrzés
`py scripts/validate_dialogs.py data/raw/*.jsonl` – sémaellenőrzés, címke-konzisztencia,
közel-duplikátumok, statisztikák.
