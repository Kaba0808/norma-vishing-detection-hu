# QA-riport – szakasz: audio – 2026-11-22T14:13:17

**Döntés: ELFOGADVA (nincs FAIL)** · PASS 4 · WARN 1
Manifest összesítő hash: `70a8f3aaae94f09fbf3ad372925770866ca5e75ad22957b68a8f8c49d18c127a` (2 fájl)

| réteg | kapu | ellenőrzés | állapot | érték | javítás |
|---|---|---|---|---|---|
| L1 | L1.0 | lefedettség: minden data/raw híváshoz hang-meta és átirat | **PASS** | hiányzó meta 0, hiányzó átirat 0 |  |
| L1 | L1.1 | minden megszólaláshoz van átirat-szegmens | **PASS** | 0 hívásban hiányzik szegmens |  |
| L1 | L1.2 | WER-kiugró: > max(0,40; batch-medián + 3·1,4826·MAD) | **WARN** | medián 0.190, p95 0.314; kiugró 3: [('N05-batch04-005', 0.54), ('S08-batch05-001', 0.443), ('S08-batch24a-002', 0.406)] | mindegyiket meghallgatni; elavult hang → rerender_prep, ASR-hiba → dokumentálni |
| L1 | L1.3 | új 400 WER-szintje a régihez képest (tájékoztató) | **PASS** | új medián 0.191 / régi medián 0.189 |  |
| L1 | G1c | metaadat-próba (hang, kodek, SNR, tempó; θ 0,60, alacsony jó) | **PASS** | 0.480 [0.444–0.515]; + hívás hossza: 0.579 (tájékoztató) |  |
