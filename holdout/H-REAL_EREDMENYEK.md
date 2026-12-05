
---

# H-REAL – eredmények (a pecsét után, 2026-11-23)

> Ez a szakasz a `holdout/REAL/PROTOCOL.md` lepecsételt változata **után** készült, és csak a dokumentációs példányban szerepel. A protokoll szövege a pecsét óta nem változott.

**Futás:** pecsét `f456a548…` (356 fájl), modell `693793b5…` (`freeze_model --verify`: RENDBEN), egyetlen `score_holdout.py REAL` futás. Küszöbök a DEV-ből: τ(5%) = 0,8157, τ(10%) = 0,7605. Nyers kimenet: `results/holdout/holdout_REAL.json`; bontás: `results/holdout/holdout_REAL_bontas.json`.

## Fő eredmény (n = 24: 18 csalás, 6 legit)

| mérőszám | érték [95% CI] |
|---|---|
| AUC | **0,907** [0,722–1,000] |
| felismerés τ(5%) | 13/18 = **72,2%** [49,1–87,5] |
| téves riasztás τ(5%) | 1/6 = 16,7% [3,0–56,4] |
| felismerés τ(10%) | 14/18 = **77,8%** [54,8–91,0] |
| téves riasztás τ(10%) | 1/6 = 16,7% [3,0–56,4] |

## Csalás-felismerés kategóriánként (Wilson-CI)

| csoport | τ(5%) | τ(10%) |
|---|---|---|
| A1 – sajtó/hatóság (n = 4) | 3/4 = 75% [30–95] | 3/4 = 75% [30–95] |
| A2 – ellenőrizetlen feltöltés (n = 12) | 9/12 = 75% [47–91] | 10/12 = 83% [55–95] |
| **valódi felvétel, A1+A2 (n = 16)** | **12/16 = 75% [51–90]** | **13/16 = 81% [57–93]** |
| E – eljátszott (n = 2) | 1/2 | 1/2 |
| unokázós (n = 2: A1_06, E_03) | 1/2 | 1/2 |
| banki/egyéb (n = 16) | 12/16 = 75% [51–90] | 13/16 = 81% [57–93] |

## B (legit): a v1.4 szerinti három változat (τ(5%))

| változat | téves riasztás | AUC vs. összes csalás | AUC vs. valódi csalás |
|---|---|---|---|
| (a) minden B (n = 6) | 1/6 = 16,7% [3–56] | 0,907 [0,72–1,00] | **0,927** [0,75–1,00] |
| (b) csak eredeti B (n = 4: B_01, 05, 06, 09) | 1/4 – *n < 5, csak tájékoztató* | (0,875) | (0,891) |
| (c) csak remote kezdeményezésű B (n = 5) | 1/5 = 20% [4–62] | 0,889 [0,68–1,00] | 0,912 [0,73–1,00] |

AUC-CI: osztályon belül rétegzett bootstrap (4000 ismétlés).

## Értelmezés az előre rögzített szabály szerint (§5)

- **Valódi felvételek (A1+A2):** a felismerés CI-je [51–90%] tartalmazza a DEV 88,4%-át → **nincs kimutatható esés**.
- **Mind a 18 csalás:** a CI felső határa (87,5%) épp a DEV 88,4% alatt van → **kismértékű, éppen kimutatható esés**. Ennek része, hogy a 2 eljátszott (E) hívás közül az egyik paródia.
- **Legit oldal:** n = 6, ezért csak tájékoztató; az egyetlen téves riasztás (B_06) agresszív, sürgető befektetési hideghívás (bróker), azaz a normamátrix szempontjából „nehéz negatív”.

## Hibaelemzés (τ(5%) alatt maradt csalások)

| hívás | pontszám | megjegyzés |
|---|---|---|
| A1_07 | 0,662 | kétlépcsős, profi „OTP-ügyintéző → biztonsági szakértő” hívás; az első 60 szakaszban (v1.9 plafon) még csak a tranzakciós kikérdezés zajlik, kód- vagy telepítéskérés nincs benne |
| A2_04 | 0,675 | csalóbaiter-hívás; a hívott fél hosszan beszél, a csaló egy alkalmazás nevét betűzi |
| A2_09 | 0,790 | rövid, erősen torz átirat (τ(10%)-nél felismerve) |
| A2_12 | 0,663 | szinte csak a hívott fél hallható (3 csaló-megszólalás) |
| E_03 | 0,576 | paródia-jelenet, nem valódi csalóhívás |

## Korlátok (a riportban kötelező)

- Kis minta (18/6); a legit CI-k szélesek.
- A beszélőjelölés hang+szöveg egyezéses automatikával készült (v2.2: mért pontosság 91,8%, lefedés 67%), a szerző 4 fájlt kézzel jelölt; csak az egyezően azonosított részek kerültek a detektorhoz.
- Hívásonként legfeljebb az első 60 VAD-szakasz (v1.9); csalásnál konzervatív, legitnél enyhén kedvező.
- Nyilvános, többször újrakódolt felvételek, gépi átirat (whisper-small); a jelöltlistát és a szerepjelölés szöveges felét a fejlesztő MI készítette (v1.1, v2.0–v2.2).
