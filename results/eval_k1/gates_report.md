# Blokk-kapuk G2–G6 – szöveg: asr

**Döntés: ELFOGADVA (nincs FAIL)** · FAIL 0 · PASS 4 · PASS~ 3 · WARN 3

| kapu | ellenőrzés | állapot | érték |
|---|---|---|---|
| G2 | kontrafaktuális – ártalmas kérés KIVÉVE (θ ≤ 0,25) | **PASS~** | riasztás 21.8% [13.1%–26.8%] (eredeti csalás: 84.2%); 5 donor-seed |
| G2 | kontrafaktuális – ártalmas kérés BETÉVE (θ ≥ 0,55) | **PASS~** | riasztás 57.3% [51.7%–60.1%] (eredeti valódi: 5% a definíció szerint) |
| G3 | ikerpár-rangsor (scores_policy_hubT_hubQ_asr_grp_ens, θ ≥ 0,92) | **PASS** | 97.4% [95.1%–98.6%], n=343 pár |
| G4 | átvitel: REF-C 600-on tanítva → új blokkok (TF-IDF 1. lépcső, θ ≥ 0,92) | **WARN** | AUC 0.891 [0.861–0.920], felismerés ≤5% 64.5%, n=400 |
| G4 |    1. blokk (a 24-es doksi szerint blokkonként is kapu) | **PASS~** | AUC 0.926 [0.882–0.964] |
| G4 |    2. blokk (a 24-es doksi szerint blokkonként is kapu) | **WARN** | AUC 0.905 [0.857–0.946] |
| G4 |    3. blokk (a 24-es doksi szerint blokkonként is kapu) | **WARN** | AUC 0.869 [0.802–0.924] |
| G5 | ügyfél-kontextus: TOST ±0,01 (90% CI, Δ = nélkül − vele) | **PASS** | Δ AUC -0.0022 [-0.0087; +0.0045] |
| G6 | nem-rosszabbság REF-O-n – AUC (δ = 0.01) | **PASS** | Δ új − előző +0.036 [+0.020; +0.054], n=600 |
| G6 | nem-rosszabbság REF-O-n – felismerés ≤5% téves (δ = 0.03) | **PASS** | Δ új − előző +0.137 [+0.074; +0.196], n=600 |
