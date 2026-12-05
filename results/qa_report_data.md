# QA-riport – szakasz: data – 2026-11-22T14:13:09

**Döntés: ELFOGADVA (nincs FAIL)** · PASS 23 · PASS~ 2 · WARN 4 · N/A 1
Manifest összesítő hash: `c1131121bbfb2bd2a87ab71ce627a4bc944e2130f76e5c0d6988d5f6e34027f1` (64 fájl)

| réteg | kapu | ellenőrzés | állapot | érték | javítás |
|---|---|---|---|---|---|
| L0 | L0.1 | séma (validate_dialogs) – 1000 hívás | **PASS** | 0 hiba |  |
| L0 | L0.2 | azonosítók egyediek, data/v2/raw = data/raw | **PASS** | 1000 raw / 1000 v2, duplikált: 0 |  |
| L0 | L0.3 | márkanév (1000) + számjegy (új 400) | **PASS** | márkanév 0, számjegy új 0 (régi 600-ban tájékoztató: 0) |  |
| L0 | L0.4 | critical_turn = első ártalmas kérés (újraszámolva) | **PASS** | 0 eltérés |  |
| L0 | L0.5 | közel-duplikátum (hívói szöveg, char 3–5 TF-IDF) < 0,6 | **PASS** | max új 0.49, max régi 0.56; ≥ 0,6: új 0, régi 0 |  |
| L0 | L0.6 | tervmegfelelés (plan_v4–v6, új 400) | **PASS** | 0 eltérés |  |
| L0 | L0.7 | relabel_v2–v4 azonosítói léteznek | **PASS** | 194 felülírt hívás, hiányzó: 0 |  |
| L0 | L0.8 | policy_v2 role_overrides (OTHER szerepű csalók) | **PASS** | 7 szükséges, hiányzik 0 |  |
| L2 | L2.1 | L2-LIMIT: LIMIT_CHANGE csak hívói követelés (valódiban 0) | **PASS** | LIMIT_CHANGE csalás 19 / valódi 0 |  |
| L2 | L2.2 | REQUEST címke ↔ request_type összhang | **PASS** | 0 eltérés |  |
| L2 | L2.3 | ártalmas típus valódi hívásban (normamátrix: család/ismert fél) – tájékoztató | **PASS** | CASH_HANDOVER 51/11; REMOTE_ACCESS_APP 56/15; TRANSFER_OTHER 77/22 |  |
| L2 | L2.4 | ártalmatlan kéréstípus csalásban is (kontraszt, cél ≥ 15%) | **PASS** | 85/500 csalás (17%) |  |
| L3 | G1a | stílus-próba, teljes korpusz (θ 0,80, alacsony jó) | **PASS~** | 0.797 [0.770–0.824], null 95%: 0.499–0.589 (n=200) | 23-as doksi 4.3: a régi 600 legárulkodóbb hívásainak célzott szerkesztése |
| L3 | G1b | stílus-próba, 1. blokk (b16–18) (előtte lévő DEV-en tanítva, θ 0,70) | **PASS** | 0.471 [0.361–0.583] |  |
| L3 | G1b | stílus-próba, 2. blokk (b19–22) (előtte lévő DEV-en tanítva, θ 0,70) | **PASS** | 0.589 [0.507–0.671] |  |
| L3 | G1b | stílus-próba, 3. blokk (b23–25) (előtte lévő DEV-en tanítva, θ 0,70) | **PASS~** | 0.651 [0.552–0.752] | blokk célzott átírása |
| L3 | G1d | áldozat-próba (csak ügyfélszöveg, diagnosztika, θ 0,85 – legfeljebb WARN) | **WARN** | 0.970 [0.961–0.978]; korszakonként: régi 0.97, 1. 0.97, 2. 0.98, 3. 0.95 | az ügyfél-viselkedés (gyanakvás, töltelék) kiegyensúlyozása |
| L3 | L3.1 | osztályspecifikus hívói sablon, 1. blokk (b16–18) (cél 0) | **PASS** | 0 |  |
| L3 | L3.1 | osztályspecifikus hívói sablon, 2. blokk (b19–22) (cél 0) | **PASS** | 0 |  |
| L3 | L3.1 | osztályspecifikus hívói sablon, 3. blokk (b23–25) (cél 0) | **PASS** | 0 |  |
| L3 | L3.2 | osztályspecifikus 3-gram, új 400 együtt (kényes-tárgy szűrő után; olvasás alapján tartalom) | **WARN** | 21: „lejáratot és a” 10/0; „a lejáratot és” 10/0; „töltse le a” 9/0; „és a hátoldali” 8/0; „senkinek ne mondja” 1/8; „az új kártyát” 1/8 | tartalomnak minősítve (kártyaadat, telepítés, biztonsági tanács, látogatás) – 26-os doksi 2. pont |
| L3 | L3.3 | hívói 4-gram ismétlés > 5 hívás, 1. blokk (b16–18) | **PASS** | 0 |  |
| L3 | L3.3 | hívói 4-gram ismétlés > 5 hívás, 2. blokk (b19–22) | **PASS** | 0 |  |
| L3 | L3.3 | hívói 4-gram ismétlés > 5 hívás, 3. blokk (b23–25) | **PASS** | 0 |  |
| L3 | L3.4 | URGENCY iránya a teljes korpuszon (csalás ≥ valódi, valószerűség) | **PASS** | 48% / 37%; korszakonként: régi 58%/30%; 1. 78%/47%; 2. 20%/42%; 3. 5%/50% |  |
| L3 | L3.4 | THREAT iránya a teljes korpuszon (csalás ≥ valódi, valószerűség) | **PASS** | 64% / 29%; korszakonként: régi 70%/40%; 1. 80%/38%; 2. 49%/2%; 3. 43%/2% |  |
| L3 | L3.5 | URGENCY megfordult: 2. blokk (b19–22) | **WARN** | csalás 20% < valódi 42% | szándékos nehéz negatív; a korpusz egészén az L3.4 dönt – ne tovább tolni |
| L3 | L3.5 | URGENCY megfordult: 3. blokk (b23–25) | **WARN** | csalás 5% < valódi 50% | szándékos nehéz negatív; a korpusz egészén az L3.4 dönt – ne tovább tolni |
| L3 | L3.6 | névismétlés új 400 ↔ régi 600 | **PASS** | 0 |  |
| L1 | L1 | hang–szöveg összhang (WER-kiugró, metaadat-próba G1c) | **N/A** | a hanggenerálás után: --stage audio |  |
