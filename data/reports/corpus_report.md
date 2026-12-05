# Korpuszriport – 1000 hívás (500 csalás / 500 valódi)

| korszak | hívás | csalás | valódi |
|---|---|---|---|
| régi (b01–15) | 600 | 300 | 300 |
| 1. blokk (b16–18) | 120 | 60 | 60 |
| 2. blokk (b19–22) | 160 | 80 | 80 |
| 3. blokk (b23–25) | 120 | 60 | 60 |

## G1a – stílus-próba a teljes korpuszon (csoportos 5-fold CV)

AUC **0.797** [0.771–0.823] · null-sáv (címkepermutáció, n=200): 0.522–0.614 · θ = 0,80

OOF-AUC korszakonként (ugyanazon CV pontszámain):

| korszak | AUC |
|---|---|
| régi (b01–15) | 0.881 |
| 1. blokk (b16–18) | 0.612 |
| 2. blokk (b19–22) | 0.646 |
| 3. blokk (b23–25) | 0.651 |

G1a pálya (kumulatív korpusz; közbenső szabály: nem nőhet):

| korpusz | AUC [95% CI] |
|---|---|
| 600 | 0.909 [0.884–0.931] |
| 720 | 0.856 [0.827–0.882] |
| 880 | 0.825 [0.798–0.853] |
| 1000 | 0.797 [0.770–0.824] |

## G1b (formális) – a blokk előtti teljes DEV-en tanított próba a blokkon, θ = 0,70

| blokk | AUC [95% CI] | állapot |
|---|---|---|
| 1. blokk (b16–18) | 0.471 [0.360–0.583] | PASS |
| 2. blokk (b19–22) | 0.589 [0.507–0.670] | PASS |
| 3. blokk (b23–25) | 0.651 [0.552–0.752] | PASS~ |

## G1b-változat (leíró) – a többi korszakon tanított próba az adott korszakon

| korszak | AUC |
|---|---|
| régi (b01–15) | 0.679 |
| 1. blokk (b16–18) | 0.531 |
| 2. blokk (b19–22) | 0.640 |
| 3. blokk (b23–25) | 0.651 |

A régi 600-on tanított próba az új blokkokon (a régi ujjlenyomat átvitele):

| blokk | AUC |
|---|---|
| 1. blokk (b16–18) | 0.471 |
| 2. blokk (b19–22) | 0.531 |
| 3. blokk (b23–25) | 0.582 |

## Osztályspecifikus hívói sablonfordulat (≥ 6 hívás, ≤ 1/5 a másikban, kényes tárgy nélkül)

| korszak | sablon db | legerősebbek |
|---|---|---|
| régi (b01–15) | 117 | „a bank ügyfélszolgálata” 0/31; „és a születési” 2/28; „ha valaki a” 0/23 |
| 1. blokk (b16–18) | 0 |  |
| 2. blokk (b19–22) | 0 |  |
| 3. blokk (b23–25) | 0 |  |
| **új 400 együtt** | 21 | „lejáratot és a” 10/0; „a lejáratot és” 10/0; „töltse le a” 9/0; „és a hátoldali” 8/0 |
| **teljes 1000** | 204 | „a bank ügyfélszolgálata” 0/35; „és a születési” 3/32; „a hónap végéig” 5/27; „a nevét és” 5/26 |

## Taktika és pragmatika (csalás / valódi, a hívások aránya)

| korszak | PROBE | OBJECTION | SAFE_ADVICE | URGENCY | THREAT | udvarias zárás | gyanakvó ügyfél | ügyfél kezdeményez | valódi titoktartás |
|---|---|---|---|---|---|---|---|---|---|
| régi (b01–15) | 44% / 47% | 61% / 28% | 31% / 49% | 58% / 30% | 70% / 40% | 54% / 66% | 31% / 21% | 5% / 17% | 2% |
| 1. blokk (b16–18) | 77% / 60% | 55% / 60% | 45% / 53% | 78% / 47% | 80% / 38% | 83% / 83% | 37% / 30% | 0% / 15% | 0% |
| 2. blokk (b19–22) | 65% / 84% | 48% / 52% | 30% / 38% | 20% / 42% | 49% / 2% | 86% / 85% | 35% / 22% | 20% / 29% | 4% |
| 3. blokk (b23–25) | 67% / 68% | 37% / 52% | 32% / 33% | 5% / 50% | 43% / 2% | 87% / 83% | 32% / 23% | 15% / 23% | 7% |
| teljes | 54% / 57% | 55% / 38% | 33% / 46% | 48% / 37% | 64% / 29% | 67% / 73% | 33% / 22% | 8% / 20% | 3% |

## Csalástípusok és kéréstípusok (teljes korpusz; zárójelben a régi 600)

N01 98 (64) · N02 58 (31) · N03 52 (38) · N04 50 (23) · N05 32 (18) · N06 22 (15) · N07 21 (14) · N08 50 (30) · N09 23 (16) · N10 32 (26) · N11 15 (6) · N12 19 (10) · N13 28 (9) · S01 51 (36) · S02 34 (23) · S03 32 (21) · S04 32 (22) · S05 39 (24) · S06 59 (35) · S07 48 (30) · S08 47 (25) · S09 33 (20) · S10 40 (20) · S11 22 (9) · S12 23 (14) · S13 20 (10) · S14 20 (11)

Kérés-megszólalások – csalás: CARD_DATA 68 (46) · CASH_HANDOVER 51 (29) · CREDENTIALS 62 (41) · CRYPTO_OR_VOUCHER 34 (15) · FAVOR 8 (0) · INSTALL_APP_OTHER 51 (38) · LIMIT_CHANGE 19 (11) · NEW_ACCOUNT_OR_LOAN 30 (20) · OTP_CODE 67 (45) · PIN 34 (22) · REMOTE_ACCESS_APP 56 (38) · SCREEN_SHARE 48 (28) · SELF_SERVICE 77 (0) · TRANSFER_OTHER 77 (49) · TRANSFER_SAFE_ACCOUNT 58 (43)

Kérés-megszólalások – valódi: CASH_HANDOVER 11 (8) · FAVOR 63 (41) · PAY_KNOWN 69 (46) · REMOTE_ACCESS_APP 15 (11) · SELF_SERVICE 207 (75) · TRANSFER_OTHER 22 (19) · VISIT_IN_PERSON 156 (89)
