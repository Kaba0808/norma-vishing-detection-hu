# NORMA – valós idejű csalóhívás-felismerés magyar nyelvű telefonbeszélgetésekben

**N**ormasértés-alapú **O**nline **R**iasztás **M**agyar **A**dathalász-hívásokra · munkanév: HU-VISH
K&H STEM 2026 pályamű · Kárász Barna Kristóf, SZTE TTIK, mérnökinformatikus BSc-hallgató

A NORMA a telefonhívás gépi átiratából megszólalásonként felismeri, **milyen szerepben lép fel a hívó és mit kér**. Egy előre rögzített **szerep–kérés normamátrix** alapján dönt arról, hogy a kérés az adott szereplőtől szokatlan-e. A bank kérheti, hogy az ügyfél menjen be a fiókba, de PIN-kódot soha. A riasztás indokolt: például „a hívó banknak mondja magát, és SMS-kódot kér”.

```
hívás hangja → Whisper ASR (magyar) → huBERT: kérés, taktikák + szerepfelismerő → normamátrix (7 × 17) → sárga / piros riasztás + indoklás
                                                                    ↑ opcionális banki hívóazonosító-jel (hibrid mód)
```

## Eredmények (befagyasztott modell, csak tartalom alapján)

| teszthalmaz | n | AUC [95% CI] | felismerés 5% téves riasztásnál |
|---|---|---|---|
| DEV (ikerpár-csoportos 5-fold CV) | 1000 | 0,965 [0,954–0,975] | 88,4% [83,5–91,7] |
| H-X: más szerző (más LLM-család írta), lepecsételt | 120 | 0,977 [0,953–0,994] | 93,3% [84,1–97,4] |
| H-ADV: kijátszási teszt, a befagyasztás után készült | 40 | 0,978 [0,925–1,000] | 90,0% [69,9–97,2] |
| H-REAL pilot: 24 nyilvános forrású hívás (16 közzétett csalófelvétel, ebből 12 ellenőrizetlen forrású; 2 eljátszott csalás; 6 nem csaló, ebből 2 eljátszott), lepecsételt | 24 | 0,907 [0,722–1,000] | 72,2% [49,1–87,5] |

**Fontos korlátok:**
- A tanítóadat teljesen szintetikus: LLM-ből generált párbeszéd, TTS-hang és szimulált telefonvonal. A DEV, a H-X és a H-ADV is szintetikus.
- Emberi hangfelvételen (nem szintetizált beszéden) csak a 24 hívásos H-REAL pilotmérés készült (4 sajtó/hatósági és 12 valódiként közzétett, ellenőrizetlen forrású csalófelvétel, 2 eljátszott csalójelenet, 4 eredeti és 2 eljátszott nem csaló felvétel); a 6 legit hívás miatt a téves riasztási arány bizonytalansága nagy (1/6, 95% CI 3–56%). Részletek: [`holdout/H-REAL_EREDMENYEK.md`](holdout/H-REAL_EREDMENYEK.md).
- A teljes lánc (beszédfelismeréssel együtt) laptop-CPU-n még nem fér bele az 1,5 s-os késleltetési célba.
- Az Android és az iOS a külső alkalmazásoknak nem ad hozzáférést a telefonhívás hangjához; a reális bevezetési út a telefon gyári híváskezelőjébe épített változat. Telefonon nem mértem.
- A H-X a hamis IT-támogatásos csalásokat nem ismerte fel; a javítás iránya a hívás kezdeményezőjét is figyelembe vevő normamátrix.

A beadott pályázati anyag: [dolgozat (4 oldal)](docs/Karasz_Barna_Kristof_dolgozat.pdf) · [összegzés (2 oldal)](docs/Karasz_Barna_Kristof_osszegzes.pdf).

![A NORMA felépítése](abrak/05_architektura.png)

## A repó szerkezete

| mappa | tartalom |
|---|---|
| `docs/Karasz_Barna_Kristof_*.pdf` | a beadott pályázati dolgozat és összegzés |
| `abrak/` | a dolgozat ábrái (architektúra, ROC/PR, küszöb, modellfejlődés) |
| `scripts/` | generálás (DSL → JSONL), hang (Piper + telefonos lánc), ASR, tanítás, kiértékelés, befagyasztás, pecsétek |
| `scripts/elemzes/` | utóelemzés: ikerpár-klaszteres bootstrap, H1–H3, abláció, sklearn-kompatibilitás |
| `data_spec/` | taxonómia, címkézési séma, generálási stílus, mintavételi tervek, normamátrix (`policy_v2.yaml`) |
| `data/` | a korpusz: DSL, JSONL, ASR-átiratok, hang-metaadatok; befagyasztott 600-as referencia (`frozen/REF600_ORIGINAL`) |
| `models/final/` | a befagyasztott modell: `FREEZE.json` (ujjlenyomatok), huBERT-konfigurációk, `policy.pkl` |
| `holdout/` | a lepecsételt H-X és H-ADV teszthalmazok (szöveg és átirat), a H-REAL protokollja, pecsétje, forráslistája (`H-REAL_forrasok.csv`) és eredményei, hozzáférési napló |
| `results/` | a Kaggle-futások és a helyi kiértékelések kimenetei, a holdout-vizsga eredménye |

## Ami nincs a repóban (méret vagy licenc miatt)

| fájlok | méret | hogyan állítható elő |
|---|---|---|
| hangfájlok (`*.wav`) | ~2,5 GB | `py scripts\make_audio.py <jsonl>` |
| finomhangolt huBERT-súlyok (`models/final/hubert/*/model.pt`) | 6 × 221 MB | Kaggle-en tanítva (GPU); ujjlenyomatok: `models/final/FREEZE.json` |
| Whisper CT2 (`models/asr/`) | 250–330 MB | `py scripts\get_asr_model.py` |
| Piper-hangok (`models/piper/`) | 3 × 63 MB | `py scripts\download_voices.py` |
| H-X / H-ADV hang (`holdout/*/audio/`) | ~350 MB | `py scripts\make_audio.py` a `holdout/*/raw` fájlokon |

A `freeze_model.py --verify` csak akkor fut le hiba nélkül, ha a súlyfájlok a helyükön vannak. A `seal_holdout.py --verify` csak akkor, ha a holdout-hangok is megvannak, mert a pecsét a hangfájlokat is lefedi. A `.gitattributes` kikapcsolja a sorvég-átalakítást, ezért a szövegfájlok ujjlenyomatai klónozás után is egyeznek.

## Telepítés (Windows, PowerShell)

A gépi tanulási csomagok (onnxruntime, ctranslate2, piper) Python 3.12-n települnek a legmegbízhatóbban.

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id Gyan.FFmpeg          # hangkonverzió, telefonos kodek szimulálása

cd norma-vishing-detection-hu
py -3.12 -m venv .venv
# ha az Activate hibát dob: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
pip install -r requirements.txt
py -m pip install transformers torch --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
```

Ellenőrzés:
```powershell
py scripts\validate_dialogs.py data\samples\sample_dialogs.jsonl     # elvárt: Érvényes: 2   Hibás: 0
```

## A lánc futtatása

```powershell
py scripts\dsl_to_jsonl.py data\raw_dsl\batch01.txt data\raw\batch01.jsonl   # DSL -> JSONL
py scripts\download_voices.py                                               # magyar Piper-hangok
py scripts\make_audio.py data\raw\batch01.jsonl --limit 3                   # TTS + telefonos lánc (próba)
py scripts\get_asr_model.py                                                 # magyar Whisper small -> CT2 int8
py scripts\run_asr.py --model models\asr\whisper-small-hu-ct2 --limit 3     # ASR, WER + RTF
```

- **`make_audio.py`:** felolvasás → zaj (SNR 12–30 dB) → 300–3400 Hz sáv → 8 kHz → G.711 µ-law vagy AMR-NB → 16 kHz WAV + `meta.jsonl` (a megszólalások határai).
- **`run_asr.py`:** a megszólalásokat külön írja át, ez modellezi a valós idejű feldolgozást.
- **Tanítás és kiértékelés:** a GPU-igényes lépések (huBERT-finomhangolás, 3 seed, csoportos CV) Kaggle-ön futottak.

## Integritás

| elem | SHA-256 | ellenőrzés |
|---|---|---|
| végső modell (32 fájl) | `693793b50be39204d669170469997884afc35216469d2681786955a67bfc0a4c` | `py scripts\freeze_model.py --verify` |
| H-X pecsét | `3b6422d168663c73d0cb3a4c0e8a8eeeec0a5a9a39ac6ebf6d0df2dc2d3b7f64` | `py scripts\seal_holdout.py HX --verify` |
| H-ADV pecsét | `6e727a0c173f23e3e0e00be77a782118158dbbee93f415dcc70a369229c580f2` | `py scripts\seal_holdout.py ADV --verify` |
| REF600-ORIGINAL | `a813ee5d456ce5b7f26a71edd464015b85c38aa8034e1740536e478380961984` | `data\frozen\REF600_ORIGINAL\MANIFEST.sha256` |

A befagyasztás (2026-11-22, 22:40) óta a modell, a küszöb (τ(5%) = 0,8157) és a normamátrix nem változott. A H-X és a H-ADV vizsgája egyszer futott (`holdout/ACCESS_LOG.txt`). A H-REAL egyetlen futását (2026-11-23, 21:38, a pecsételés után) a pecsét és a modell ujjlenyomatával a [`holdout/H-REAL_EREDMENYEK.md`](holdout/H-REAL_EREDMENYEK.md) és a `results/holdout/holdout_REAL.json` dokumentálja.

## MI-használat

A kutatás tervezése, a normamátrix és a kísérleti protokoll kidolgozása, a rendszer megvalósítása, a programkód (a folyamat-, elemző- és ábrageneráló szkriptek) megírása, a hibakeresés és a szakmai döntések a saját munkám.

Nagy nyelvi modelleket (köztük a Claude MI-asszisztenst) eszközként használtam:
- a szintetikus párbeszédek (tanítóadat, H-X, H-ADV) szövegének generálására; a H-X-et egy másik LLM-család írta,
- a címkék vak ellenőrzésére és a H-REAL szerepjelölésének szöveges előkészítésére,
- a kiértékelések és utóelemzések futtatásának egyszerűsítésére és gyorsítására (MI-ügynökkel),
- a dolgozat és az összegzés helyesírásának ellenőrzésére.

A felhasznált nyilvános modellek: huBERT, Whisper, WavLM, Piper. Minden kimenetet ellenőriztem és jóváhagytam.

Ez a nyilatkozat tartalmilag megegyezik a beadott dolgozatban és összegzésben szereplő MI-nyilatkozattal.

### A dokumentáció keletkezéséről

Ez a repó a végleges állapot pillanatképe. A fejlesztés munkanaplóját és a H-REAL protokoll szövegét munka közben MI-asszisztenssel (Claude) fogalmaztam meg, a saját döntéseim és méréseim rövid összefoglalásaként; a munkanapló nem része ennek a repónak. A protokoll változatainak eredeti időbélyegei (az előzetes regisztrációtól a pecsételésig) a fejlesztés során használt, nem nyilvános repóban megvannak, és kérésre bemutatom őket.

A protokollban szereplő „fejlesztő MI” kifejezés túlzó: a fejlesztést én végeztem, az asszisztenst a fenti feladatokra használtam. A lepecsételt protokoll szövegén a pecsét után nem változtattam, ezért ez a megfogalmazás ott változatlanul maradt.

## Licenc

Még nincs megadva. Licenc nélkül a tartalom felhasználási joga a szerzőnél marad.
