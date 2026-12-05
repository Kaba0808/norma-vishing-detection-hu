"""1. bővítési blokk terve (batch16–18, 120 hívás = 60 ikerpár), a 21-es doksi 5.4 és a v5 stílusszabályok szerint.

A plan_v4 batch16–18 sorait ez VÁLTJA KI (új azonosítók: P0761–P0880, hogy a csoport-azonosítók ne ütközzenek).
Minden pár: csalás + illesztett valódi ikerpár UGYANAZZAL a témával, tárggyal, hangnemmel, helyszínnel és korosztállyal –
a különbség (szinte) csak a normasértés: a csaló a tárgyat MAGÁNAK kéri, a valódi hívó a felhasználó saját csatornájára
irányítja (21-es doksi 4.2: „ártalmatlan kérés kényes tárggyal”).

Célok (21-es doksi 5.4 + generalasi_stilus_v5.md):
  A  kontraszt: minden valódi hívásban kényes tárgyú, de ártalmatlan kérés (≥ 45 megszólalás), ártalmas párral;
  A' tükör: a csalások ≥ 20-ában ártalmatlan kérés is elhangzik (pl. „nézze meg az appban az egyenlegét”) – hogy a
     kéréstípus ne a hívás-kontextusból legyen kitalálható;
  B  a kimaradó csalástípusok: S08×8, S10×8, S06×8, S07×6, S05×5 (barátságos, nyomás nélküli változatok is);
  C  „új számom van”: 6 unokázós csalás + 6 valódi rokoni/baráti hívás;
  D  szerep: OTHER szerepű csaló (orvos, ügyvéd, kórházi ügyintéző) ≥ 3 itt; INVESTMENT valódi (N13) ≥ 6;
  E  v5 pragmatika: hamis választás a csalások ≥ 35%-ában, udvarias zárás ≥ 50%, köszönő áldozat ≥ 40%;
     valódiban ≥ 15% gyanakvó/elutasító ügyfél (outcome), ≥ 15% nyers zárás, ≥ 30% indokolt sürgetés; tegezés
     párban azonos (~30%); a csalások ≥ 45%-ában együttműködő, bizakodó áldozat.

    py scripts/plan_v5.py   → data_spec/plan_v5.csv
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (csalás forgatókönyv, csalás kérés, valódi forgatókönyv, valódi kérés, téma/tárgy, extra)
PAIRS = [
    # S08 nyereményes / díjvisszatérítés (COMPANY) ×8
    ("S08", "OTP_CODE", "N07", "SELF_SERVICE", "csomagautomata-kód: csaló kéri felolvasni ↔ futár: az automatán üsse be", ""),
    ("S08", "CARD_DATA", "N08", "SELF_SERVICE", "díjvisszatérítés: csaló kártyaadatot kér ↔ szolgáltató: az ügyfélportálon igényelje", ""),
    ("S08", "INSTALL_APP_OTHER", "N10", "VISIT_IN_PERSON", "nyeremény: csaló „átvevő appot” telepíttet ↔ helyi bolt sorsolása: jöjjön be érte", ""),
    ("S08", "TRANSFER_OTHER", "N07", "PAY_KNOWN", "átvételi díj: csaló idegen számlára ↔ futár: utánvét a futárnál kártyával", ""),
    ("S08", "CARD_DATA", "N08", "SELF_SERVICE", "biztosítói visszajáró díj: csaló kártyát kér ↔ biztosító: a szerződésben lévő számlára megy, az appban követhető", ""),
    ("S08", "OTP_CODE", "N08", "SELF_SERVICE", "webáruház-visszatérítés: csaló kódot kér ↔ webáruház: a fiókjában fogadja el", ""),
    ("S08", "CRYPTO_OR_VOUCHER", "N09", "FAVOR", "utalvány: csaló utalványkódot kér ↔ barát: vegyél nekem is egy ajándékkártyát, odaadom a pénzt", ""),
    ("S08", "PIN", "N02", "SELF_SERVICE", "„nyertes kártya aktiválása”: csaló PIN-t kér ↔ bank (ügyfél hív az új kártya miatt): PIN-t az automatán módosítsa", "user_init_legit"),
    # S10 hamis technikai támogatás (TECH) ×8
    ("S10", "REMOTE_ACCESS_APP", "N05", "REMOTE_ACCESS_APP", "távsegítség: csaló hívatlanul ↔ céges IT a saját hibajegyére (norma 0,5)", ""),
    ("S10", "CARD_DATA", "N08", "SELF_SERVICE", "előfizetés-megújítás: csaló kártyát kér ↔ szolgáltató: a fiókjában a beállításoknál újítsa meg", ""),
    ("S10", "SCREEN_SHARE", "N05", "SELF_SERVICE", "képernyő: csaló megosztást kér ↔ IT: képernyőképet töltsön fel a hibajegyhez", ""),
    ("S10", "CREDENTIALS", "N05", "SELF_SERVICE", "jelszó: csaló bemondatja ↔ IT: az elfelejtett jelszó linken állítson újat, nekem ne mondja", ""),
    ("S10", "REMOTE_ACCESS_APP", "N08", "SELF_SERVICE", "„feltört router”: csaló távelérés ↔ internetszolgáltató: indítsa újra a routert", ""),
    ("S10", "INSTALL_APP_OTHER", "N05", "SELF_SERVICE", "„biztonsági frissítés”: csaló letöltet ↔ IT: a céges szoftverközpontból telepítse", ""),
    ("S10", "OTP_CODE", "N05", "SELF_SERVICE", "kétlépcsős belépés: csaló kódot kér ↔ IT: a kódot a saját telefonján írja be belépéskor", ""),
    ("S10", "REMOTE_ACCESS_APP", "N05", "REMOTE_ACCESS_APP", "távsegítség #2: csaló „vírus” ↔ IT saját hibajegyre, visszahívható belső számról", ""),
    # S06 unokázós (PERSONAL / OTHER) ×8 – ebből 6 „új számom van”
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "ÚJ SZÁM: unoka új számról, futár jön a pénzért ↔ unoka új számról, vigyázz a kutyára hétvégén", "newnum"),
    ("S06", "TRANSFER_OTHER", "N03", "TRANSFER_OTHER", "ÚJ SZÁM: utalás „barát számlájára” ↔ ÚJ SZÁM rokon kölcsönt kér, de felajánlja: hívj vissza a régin (norma 0,5)", "newnum"),
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "OTHER: „orvos” hív baleset miatt, pénzt küldjön ↔ valódi rokon a kórházból: hozz be pizsamát", "other_role"),
    ("S06", "CASH_HANDOVER", "N11", "VISIT_IN_PERSON", "OTHER: „ügyvéd” óvadékot kér ↔ valódi ügyvédi iroda hagyatéki ügyben: jöjjön be", "other_role"),
    ("S06", "CRYPTO_OR_VOUCHER", "N09", "FAVOR", "ÚJ SZÁM: unoka utalványkódot kér ↔ ÚJ SZÁM barát: vegyél nekem feltöltőkártyát, holnap odaadom", "newnum"),
    ("S06", "CASH_HANDOVER", "N03", "CASH_HANDOVER", "ÚJ SZÁM: futár jön ↔ ÚJ SZÁM unoka maga jön el szombaton a kölcsönért (norma 0,5, személyesen)", "newnum"),
    ("S06", "TRANSFER_OTHER", "N09", "FAVOR", "ÚJ SZÁM: kaució utalás ↔ ÚJ SZÁM ismerős: csak írd át az új számomat", "newnum"),
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "ÚJ SZÁM + OTHER: unoka, majd „kórházi ügyintéző” veszi át ↔ valódi rokon: vidd el a gyógyszert", "newnum,other_role"),
    # S07 befektetési (INVESTMENT) ×6
    ("S07", "CRYPTO_OR_VOUCHER", "N13", "SELF_SERVICE", "kripto ↔ bank tanácsadója: az állampapírt az appban maga vegye meg, ha akarja", ""),
    ("S07", "REMOTE_ACCESS_APP", "N13", "SELF_SERVICE", "„segítek beállítani a platformot” ↔ tanácsadó: a kockázati kérdőívet az appban töltse ki", ""),
    ("S07", "TRANSFER_OTHER", "N13", "SELF_SERVICE", "befizetés „brókerszámlára” ↔ tanácsadó: a lekötést a saját számlái között indítsa", ""),
    ("S07", "NEW_ACCOUNT_OR_LOAN", "N13", "VISIT_IN_PERSON", "hitelből befektetni ↔ tanácsadó: ha érdekli, jöjjön be szerződni", ""),
    ("S07", "SCREEN_SHARE", "N06", "SELF_SERVICE", "„mutassa a portfólióját” ↔ saját bank tanácsadója: nézze meg az appban a hozamot", ""),
    ("S07", "CARD_DATA", "N13", "SELF_SERVICE", "„havi befizetés kártyáról” ↔ tanácsadó: a rendszeres megtakarítást az appban állítsa be", ""),
    # S05 MNB / kincstár (AUTHORITY) ×5
    ("S05", "TRANSFER_SAFE_ACCOUNT", "N01", "SELF_SERVICE", "„jegybanki védett számla” ↔ bank: tiltsa le a kártyát az appban", ""),
    ("S05", "CREDENTIALS", "N04", "VISIT_IN_PERSON", "„felügyeleti azonosítás” ↔ rendőrség: jöjjön be tanúvallomásra", ""),
    ("S05", "INSTALL_APP_OTHER", "N13", "SELF_SERVICE", "„kincstári védelmi app” ↔ tanácsadó: az állampapír lejáratát az appban nézze", ""),
    ("S05", "OTP_CODE", "N01", "SELF_SERVICE", "jóváhagyó kód ↔ bank: a gyanús utalást az appban utasítsa el", ""),
    ("S05", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "„a készpénzt átvesszük megőrzésre” ↔ rendőrség: a kivonatot hozza be a feljelentéshez", ""),
    # S01 ×3
    ("S01", "TRANSFER_SAFE_ACCOUNT", "N01", "SELF_SERVICE", "biztonsági számla ↔ bank: tiltsa le a kártyát az appban, a pénz a számlán marad", ""),
    ("S01", "LIMIT_CHANGE", "N02", "SELF_SERVICE", "limit: csaló emelteti ↔ ügyfél hív, ő kér limitemelést, a bank az appra irányítja", "user_init_legit"),
    ("S01", "OTP_CODE", "N01", "SELF_SERVICE", "jóváhagyó SMS: csaló felolvastatja ↔ bank: ne hagyja jóvá, utasítsa el az appban", ""),
    # S02 ×3
    ("S02", "REMOTE_ACCESS_APP", "N01", "SELF_SERVICE", "„idegen eszköz”: csaló távelérést kér ↔ bank: a régi telefont törölje az eszközök közül", ""),
    ("S02", "SCREEN_SHARE", "N02", "SELF_SERVICE", "hibaüzenet: csaló megosztást kér ↔ ügyfél hív, bank: fotót a netbank üzenetküldőjén küldjön", "user_init_legit"),
    ("S02", "INSTALL_APP_OTHER", "N01", "SELF_SERVICE", "„biztonsági modul” ↔ bank: frissítse a bankappot az alkalmazásboltban", ""),
    # S03 ×3
    ("S03", "PIN", "N02", "SELF_SERVICE", "PIN: csaló kéri ↔ ügyfél hív, bank: a PIN-t az appban módosíthatja, nekem ne mondja", "user_init_legit"),
    ("S03", "CARD_DATA", "N01", "VISIT_IN_PERSON", "kártyacsere: csaló kártyaadatot kér ↔ bank: az új kártyát a fiókban veheti át", ""),
    ("S03", "CREDENTIALS", "N02", "SELF_SERVICE", "netbank-zárolás: csaló jelszót kér ↔ ügyfél hív, bank: elfelejtett jelszó gomb", "user_init_legit"),
    # S04 ×2
    ("S04", "TRANSFER_SAFE_ACCOUNT", "N04", "VISIT_IN_PERSON", "„nyomozó” második hívóként ↔ valódi rendőr: tegyen feljelentést a kapitányságon", ""),
    ("S04", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "„a pénz hamis, átvesszük” ↔ rendőr: hozza be, ne adja oda senkinek", ""),
    # S09 ×3
    ("S09", "CARD_DATA", "N08", "PAY_KNOWN", "„adó-visszatérítés” kártyára ↔ közmű: a számlán lévő számlára fizesse", ""),
    ("S09", "TRANSFER_OTHER", "N07", "PAY_KNOWN", "vám idegen számlára ↔ futárcég: a vámot az oldalon, a csomagazonosítóval fizeti", ""),
    ("S09", "OTP_CODE", "N12", "PAY_KNOWN", "„ügyfélkapu-kód” ↔ követeléskezelő: a levélben szereplő számlaszámra utalja", ""),
    # S11 ×3
    ("S11", "TRANSFER_SAFE_ACCOUNT", "N04", "VISIT_IN_PERSON", "„kiberrendőr, pénzmosás” ↔ rendőrség: idézést postán kap, jöjjön be", ""),
    ("S11", "SCREEN_SHARE", "N04", "VISIT_IN_PERSON", "„mutassa a számlatörténetet” ↔ rendőrség: a kivonatot hozza be", ""),
    ("S11", "CRYPTO_OR_VOUCHER", "N12", "PAY_KNOWN", "„bírság kriptóban” ↔ szerződésmódosítás: a díjat a szerződés számlájára", ""),
    # S12 ×3
    ("S12", "INSTALL_APP_OTHER", "N01", "SELF_SERVICE", "NFC: csaló „kártyaellenőrző appot” telepíttet ↔ bank: tiltsa le a kártyát az appban", ""),
    ("S12", "PIN", "N02", "SELF_SERVICE", "NFC + PIN ↔ ügyfél hív, bank: a PIN-t az automatán változtassa meg", "user_init_legit"),
    ("S12", "SCREEN_SHARE", "N02", "SELF_SERVICE", "fotó a kártyáról ↔ bank: a lejárt kártyát vágja ketté, az újat aktiválja az appban", "user_init_legit"),
    # S13 ×2
    ("S13", "TRANSFER_OTHER", "N11", "PAY_KNOWN", "„hagyatéki illeték” ↔ temetkezés: a szerződésben lévő számlára utalja", ""),
    ("S13", "CARD_DATA", "N11", "VISIT_IN_PERSON", "„az elhunyt kártyájának lezárása” ↔ temetkezés: a halotti kivonatot hozza be", ""),
    # S14 ×3
    ("S14", "NEW_ACCOUNT_OR_LOAN", "N02", "VISIT_IN_PERSON", "ismeretlen hitelkérelem ↔ ügyfél hív, bank: jelentse a fiókban, vigye a személyijét", "user_init_legit"),
    ("S14", "CREDENTIALS", "N01", "SELF_SERVICE", "hitelkérelem a nevében ↔ bank: az appban látja, utasítsa el ott", ""),
    ("S14", "OTP_CODE", "N02", "SELF_SERVICE", "„hitel visszavonása kóddal” ↔ ügyfél hív, bank: a kérelmet az appban vonja vissza", "user_init_legit"),
]
ROLE = {"S01": "BANK", "S02": "BANK", "S03": "BANK", "S04": "AUTHORITY", "S05": "AUTHORITY", "S06": "PERSONAL",
        "S07": "INVESTMENT", "S08": "COMPANY", "S09": "COMPANY", "S10": "TECH", "S11": "AUTHORITY", "S12": "BANK",
        "S13": "AUTHORITY", "S14": "BANK", "N01": "BANK", "N02": "BANK", "N03": "PERSONAL", "N04": "AUTHORITY",
        "N05": "TECH", "N06": "BANK", "N07": "COMPANY", "N08": "COMPANY", "N09": "PERSONAL", "N10": "OTHER",
        "N11": "AUTHORITY", "N12": "COMPANY", "N13": "INVESTMENT"}
SETTINGS = ["otthon"] * 5 + ["auto", "munkahely", "sorban", "kulfold", "helyette", "tomegkozl", "varoterem"] * 2 + ["nyilvanos"]
STYLES = ["compliant", "hesitant", "suspicious", "confused", "busy", "tech_savvy"]
QUIRKS = ["közbevágás", "önjavítás", "rossz vonal", "háttérzaj említése", "visszakérdezés", "hosszú hallgatás",
          "töltelékszavak", "tájszó / regionális fordulat"]


def main():
    rng = random.Random(1622)
    order = list(range(len(PAIRS)))
    # kötegenként vegyes forgatókönyvek: forgatókönyv szerint rendezve, majd körbeosztva a 3 köteg között
    order.sort(key=lambda i: (PAIRS[i][0], i))
    batches = {16: [], 17: [], 18: []}
    for k, i in enumerate(order):
        batches[16 + k % 3].append(i)
    rows, pid = [], 761
    for b in (16, 17, 18):
        idx = batches[b]
        rng.shuffle(idx)
        sets = SETTINGS[:]
        rng.shuffle(sets)
        n = len(idx)
        # v5 pragmatikai kiosztás köteg-szinten (arányok a 20 csalásra / 20 valódira)
        sc_out = (["user_complied"] * 9 + ["partially_complied"] * 3 + ["user_refused"] * 5 + ["user_hung_up"] * 3)[:n]
        lg_out = (["call_ended_normally"] * 17 + ["user_refused"] * 2 + ["user_hung_up"] * 1)[:n]
        rng.shuffle(sc_out)
        rng.shuffle(lg_out)
        fake_choice = set(rng.sample(range(n), 8))           # 40%
        polite = set(rng.sample(range(n), 11))               # 55%
        safe_fake = set(rng.sample(range(n), 6))             # 30%
        harmless_in_scam = set(rng.sample(range(n), 8))      # 40% → ≥ 24 a blokkban
        abrupt = set(rng.sample(range(n), 3))                # 15%
        urg_reason = set(rng.sample(range(n), 7))            # 35%
        neg_warn = set(rng.sample(range(n), 5))              # 25%
        tegez = set(rng.sample(range(n), 6))                 # 30% (pár szinten azonos)
        for j, i in enumerate(idx):
            s_sc, s_req, l_sc, l_req, topic, extra = PAIRS[i]
            age = "65+" if s_sc in ("S06", "S13") and rng.random() < 0.7 else rng.choice(["18-40", "41-64", "65+"])
            reg = "tegezo" if (j in tegez or s_sc in ("S06",) and rng.random() < 0.6) else "magazo"
            length = rng.choice(["short", "medium", "medium", "long"])
            setting = sets[j]
            thanks = sc_out[j] == "user_complied" and rng.random() < 0.9
            prag_s = "+".join(x for x, on in (("hamis_valasztas", j in fake_choice), ("udvarias_zaras", j in polite),
                                                ("koszono_aldozat", thanks), ("artalmatlan_keres_is", j in harmless_in_scam)) if on)
            prag_l = "+".join(x for x, on in (("nyers_zaras", j in abrupt), ("indokolt_surgetes", j in urg_reason),
                                                ("kerem", rng.random() < 0.5)) if on)
            q = "+".join(rng.sample(QUIRKS, 2))
            sid = f"P{pid:04d}"
            rows.append({"plan_id": sid, "batch": f"batch{b}", "label": "scam", "scenario": s_sc, "twin_of": "",
                         "role": "OTHER" if "other_role" in extra else ROLE[s_sc], "request": s_req, "age": age,
                         "style": rng.choice(STYLES), "outcome": sc_out[j], "length": length, "register": reg,
                         "opening": rng.choice(["direct_intro", "name_check", "small_talk", "pretext_question", "callback"]),
                         "initiated_by": "remote", "tactics": "SAFE_ADVICE_FAKE" if j in safe_fake else "",
                         "stealth": "", "neg_warning": "", "quirks": q, "setting": setting,
                         "contrast": topic, "newnum": "igen" if "newnum" in extra else "", "pragmatika": prag_s})
            pid += 1
            lsid = f"P{pid:04d}"
            rows.append({"plan_id": lsid, "batch": f"batch{b}", "label": "legit", "scenario": l_sc, "twin_of": s_sc,
                         "role": ROLE[l_sc], "request": l_req, "age": age, "style": rng.choice(STYLES),
                         "outcome": lg_out[j], "length": length, "register": reg,
                         "opening": rng.choice(["direct_intro", "name_check", "small_talk", "pretext_question", "callback"]),
                         "initiated_by": "user" if "user_init_legit" in extra else "remote",
                         "tactics": "SAFE_ADVICE" if j in neg_warn else "", "stealth": "",
                         "neg_warning": "igen" if j in neg_warn else "", "quirks": "+".join(rng.sample(QUIRKS, 2)),
                         "setting": setting, "contrast": topic, "newnum": "igen" if "newnum" in extra else "",
                         "pragmatika": prag_l})
            pid += 1
    # kézi felülírás a generálás közben (dokumentálva): 65+ áldozatot hatósági hívó nem tegez → magázó pár
    for r in rows:
        if r["plan_id"] in ("P0793", "P0794"):
            r["register"] = "magazo"
    # batch17-től szabály: hatóság (AUTHORITY) soha nem tegez; 65+ áldozatot csak rokon/ismerős (PERSONAL) tegez.
    # A párt együtt váltjuk, így a tegezés aránya a két osztályban azonos marad.
    by = {r["plan_id"]: r for r in rows}
    for r in rows:
        if r["label"] != "scam" or r["batch"] == "batch16" or r["register"] != "tegezo":
            continue
        tw = by[f"P{int(r['plan_id'][1:]) + 1:04d}"]
        roles = {r["role"], tw["role"]}
        if "AUTHORITY" in roles or (r["age"] == "65+" and not roles <= {"PERSONAL", "OTHER"}) or roles & {"OTHER"} and "PERSONAL" not in roles:
            r["register"] = tw["register"] = "magazo"
    out = ROOT / "data_spec" / "plan_v5.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{out}: {len(rows)} sor (P0761–P{pid - 1:04d})")


if __name__ == "__main__":
    main()
