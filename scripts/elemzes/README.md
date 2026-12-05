# scripts\elemzes – utóelemző szkriptek

A szkriptek a Kaggle-ről letöltött eredményfájlokon futottak. A bemeneti és kimeneti fájlokat az aktuális mappában keresik; helyi futtatáshoz a `results\...` mappából indítsd őket, vagy írd át az útvonalakat.

| fájl | mit csinál | eredménye a dokumentációban |
|---|---|---|
| `analyze.py` | Kaggle 1: ikerpár-klaszteres bootstrap (2000 ismétlés), H1–H3, Holm-korrekció | 32-es dok. |
| `analyze_final.py` | ugyanez a befagyasztott (3 seed, OOF-átlagos) konfigurációra | 33-as dok. |
| `h12_final.py` | H1 (normasértés kontra taktikák) és H2 különbség-CI a végső konfigurációra | 33-as dok. |
| `abl_dump.py`, `abl_dump_final.py` | hívásonkénti ablációs pontszámok kiírása a bootstraphoz | 32-es, 33-as dok. |
| `compat_check.py` | a `policy.pkl` pontozása 300 DEV-híváson, ujjlenyomattal (sklearn 1.6.1 kontra 1.9.1) | 35-ös dok. |
| `compat_scores_1.9.1.json` | a fenti futás eredménye 1.9.1-gyel (ujjlenyomat `85f32b5dba98cf11`, a Kaggle 1.6.1-gyel azonos) | 35-ös dok. |

- `real_segment_vad.py` – H-REAL: beszédszakaszolás a beszélőjelöléshez VAD-szünetek mentén (a `real_prep.py segment` ~30 mp-es ablakai helyett). Csak jelölési segédlet; a detektor bemenetét a `real_prep.py build` állítja elő.
- `real_jelolo.py` – H-REAL: beszélőjelölő segédprogram (R/U/X billentyűvel, hanglejátszással); a fájlszintű döntéseket a `holdout/REAL/jeloles_naplo.csv`-be írja.
- `real_auto_label.py` – H-REAL: automatikus beszélő- és szerepjelölés (WavLM-hangcsoportok + telefonsáv + rögzített kulcsszólisták), duplikátumkeresés, fájlszintű szabályok (v1.6).
- `real_ellenor.py` – H-REAL: a gépi szerepjelölés vak kézi ellenőrzése rögzített véletlen mintán (5 fájl × 20 sor).
