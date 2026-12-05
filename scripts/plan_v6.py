"""2. és 3. bővítési blokk terve (batch19–25, 280 hívás = 140 ikerpár) → 1000 hívás.

Forrás: 21-es doksi 5.2 (2. blokk: hátralévő kvóták + az 1. blokk tanulságai; 3. blokk: kiegyensúlyozó feltöltés),
a 720-as korpusz tényleges eloszlása (2026-11-22) és a v5 stílusszabályok. A terv a block-1 Kaggle-eredmények
ELŐTT rögzül (forking paths ellen); ha a G-kapuk hibát jeleznek, a szövegeket a hangrenderelés előtt javítjuk.

Kvóták (a 720-as állapothoz képest):
  - csalástípus: a legtöbbet elmulasztott típusok (S06, S08, S10, S07, S05) és a LOSO-ban kis mintájú típusok
    (S11 12, S13 12, S14 14, S12 17 hívás) kapnak többet → minden típus ≥ 20;
  - kéréstípus: a ritka ártalmas típusok (CRYPTO_OR_VOUCHER 15, LIMIT_CHANGE 10, PIN 18, NEW_ACCOUNT_OR_LOAN 20,
    SCREEN_SHARE 20) pótlása; PAY_KNOWN ≥ 50, FAVOR bővítés;
  - valódi típus: N11 (9), N12 (12), N07 (17), N09 (19), N06 (16), N13 (15) pótlása; a taxonómia szerint:
    N11 = hagyaték/temetkezés, N06 = a saját bank tanácsadója, N04 = rendőrség, N05 = munkahelyi IT;
  - KEZDEMÉNYEZÉS: a 720-ban a „Miben segíthetek?” nyitás 51 valódi / 5 csalás → szerkezeti rövidítő. Itt 25
    csalást az áldozat kezdeményez (hamis ügyfélszolgálati szám SMS-ből, hirdetésből, felugró ablakból), és ezek
    ikerpárja is ügyfél által kezdeményezett valódi hívás;
  - valódi titoktartás (ISOLATION a valódi osztályban, pl. meglepetés): 5 → ≥ 12;
  - „új számom van”: 6 + 6; OTHER szerepű csaló: 4;
  - rejtett csaló (stealth: nincs THREAT/URGENCY, barátságos) a csalások ~20%-a; kitartás (az ártalmas kérés
    ellenvetés után újra elhangzik) ~25%; a valódi hívó elutasítás után elfogadja a nemet.
Tegezés: hatóság soha; 65+ áldozatot csak PERSONAL/OTHER tegez; párban azonos.

    py scripts/plan_v6.py   → data_spec/plan_v6.csv  (P0881–P1160, batch19–25)
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (csalás, csalás kérés, valódi, valódi kérés, téma, extra) – extra: uinit (mindkét fél ügyfél-kezdeményezett),
# user_init_legit (csak a valódi), newnum, other_role, titok (valódi titoktartás)
PAIRS = [
    # S01 ×12
    ("S01", "TRANSFER_SAFE_ACCOUNT", "N01", "SELF_SERVICE", "gyanús belépés: „technikai számlára” ↔ bank: jelentkezzen ki minden eszközről az appban, cseréljen jelszót", "uinit"),
    ("S01", "LIMIT_CHANGE", "N02", "SELF_SERVICE", "limit „a visszautaláshoz” ↔ ügyfél külföldi út előtt hív: a limitet az appban maga állítja", "user_init_legit"),
    ("S01", "LIMIT_CHANGE", "N01", "SELF_SERVICE", "„a limitet nullára, majd vissza” ↔ bank: ha aggódik, a napi limitet az appban csökkentse", ""),
    ("S01", "OTP_CODE", "N01", "SELF_SERVICE", "„visszautalás jóváhagyása” kóddal ↔ bank: a függő kártyás fizetést az appban utasítsa el", "uinit"),
    ("S01", "NEW_ACCOUNT_OR_LOAN", "N06", "VISIT_IN_PERSON", "„védelmi hitel” ↔ saját bank tanácsadója: hitelkiváltásról tájékoztat, egyeztetett időpontra jöjjön be", ""),
    ("S01", "PIN", "N01", "SELF_SERVICE", "„kártya újraaktiválása” PIN-nel ↔ bank: a letiltott kártya helyett újat rendel az appban", ""),
    ("S01", "TRANSFER_SAFE_ACCOUNT", "N06", "SELF_SERVICE", "„a fiókvezető kéri” ↔ valódi tanácsadó: a fiók költözik, a megtakarításait az appban látja", ""),
    ("S01", "CREDENTIALS", "N01", "SELF_SERVICE", "„adategyeztetés” netbank-azonosítóval ↔ bank: az adategyeztetést az appban, a profilban végezze", "uinit"),
    ("S01", "CASH_HANDOVER", "N01", "VISIT_IN_PERSON", "„az automata hamis pénzt adott, futár cseréli” ↔ bank: a hibás pénzkiadás miatt jöjjön be, visszatérítjük", ""),
    ("S01", "LIMIT_CHANGE", "N02", "SELF_SERVICE", "elutasított netes vásárlás: csaló emelteti ↔ ügyfél hív: a netes limitet az appban ő állítja", "user_init_legit"),
    ("S01", "OTP_CODE", "N01", "SELF_SERVICE", "„új eszköz párosítása” kóddal ↔ bank: az új telefont maga párosítsa, a kódot oda írja", "uinit"),
    ("S01", "TRANSFER_SAFE_ACCOUNT", "N01", "VISIT_IN_PERSON", "„a számlája megszűnik, vigye át” ↔ bank: a számlacsomag megszűnik, újat a fiókban választhat", ""),
    # S02 ×8
    ("S02", "REMOTE_ACCESS_APP", "N02", "SELF_SERVICE", "nem indul az app: csaló távelérés ↔ ügyfél hív: törölje és telepítse újra az alkalmazásboltból", "uinit"),
    ("S02", "SCREEN_SHARE", "N01", "SELF_SERVICE", "„mutassa az appot” ↔ bank: az eszközlistát maga nézze át, az idegent törölje", ""),
    ("S02", "INSTALL_APP_OTHER", "N01", "SELF_SERVICE", "„új bankapp-verzió” linkről ↔ bank: az új verziót az alkalmazásboltban keresse", ""),
    ("S02", "OTP_CODE", "N02", "SELF_SERVICE", "„eszközcsere” kódja ↔ ügyfél új telefont vett: az aktiváló kódot az új telefonon írja be", "uinit"),
    ("S02", "CREDENTIALS", "N01", "SELF_SERVICE", "„átállás az új rendszerre” ↔ bank: az új netbank első belépéskor magának kér új jelszót", ""),
    ("S02", "REMOTE_ACCESS_APP", "N02", "VISIT_IN_PERSON", "idős ügyfél appja: csaló távelérés ↔ ügyfél hív: a fiókban beállítják vele együtt", "user_init_legit"),
    ("S02", "SCREEN_SHARE", "N02", "SELF_SERVICE", "hibakód: csaló megosztást kér ↔ ügyfél hív: a hibakódot felolvashatja (nem titok), és frissítsen", "user_init_legit"),
    ("S02", "PIN", "N01", "SELF_SERVICE", "„az app kódja egyezzen a kártya PIN-jével” ↔ bank: az app belépési kódját a beállításokban változtassa", ""),
    # S03 ×8
    ("S03", "PIN", "N01", "VISIT_IN_PERSON", "automata elnyelte a kártyát: csaló PIN-t kér ↔ bank: a kártyát a fiókban adják vissza, személyivel", ""),
    ("S03", "CARD_DATA", "N02", "SELF_SERVICE", "„kártyaellenőrzés” ↔ ügyfél hív lejárt kártya miatt: az újat az appban aktiválja", "uinit"),
    ("S03", "CREDENTIALS", "N01", "SELF_SERVICE", "lejárt jelszó: csaló bemondatja ↔ bank: belépéskor az oldal kér újat", ""),
    ("S03", "LIMIT_CHANGE", "N02", "SELF_SERVICE", "készpénzlimit „a védelemhez” ↔ ügyfél autóvásárlás előtt kér emelést: appban", "uinit"),
    ("S03", "PIN", "N02", "SELF_SERVICE", "elfelejtett PIN ↔ ügyfél hív: az appban arcazonosítás után megnézheti", "user_init_legit"),
    ("S03", "CARD_DATA", "N01", "SELF_SERVICE", "„lejárati adategyeztetés” ↔ bank: az új kártya úton van, az appban követhető", "uinit"),
    ("S03", "CREDENTIALS", "N02", "VISIT_IN_PERSON", "felhasználónév-csere ↔ ügyfél hív: az új ügyfélazonosítót a fiókban kapja meg", "user_init_legit"),
    ("S03", "OTP_CODE", "N02", "SELF_SERVICE", "„kártya-visszaállítás” kóddal ↔ ügyfél hív: a tiltást ő oldja fel az appban, a kód ott kell", "user_init_legit"),
    # S04 ×8
    ("S04", "TRANSFER_SAFE_ACCOUNT", "N04", "VISIT_IN_PERSON", "„nyomozó: beépített ember a bankban” ↔ rendőr: a lopott kártyája ügyében tanúként jöjjön be", ""),
    ("S04", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "„csapda a csalónak, adja át a futárnak” ↔ rendőr: a megtalált tárcáját az őrsön veheti át", ""),
    ("S04", "CRYPTO_OR_VOUCHER", "N04", "VISIT_IN_PERSON", "„bizonyíték-utalvány” ↔ rendőr: a szomszéd betörése miatt tanúmeghallgatás", ""),
    ("S04", "CREDENTIALS", "N04", "SELF_SERVICE", "„netbank-belépés a nyomozáshoz” ↔ rendőr: a feljelentést online, az ügyfélkapuján is megteheti", ""),
    ("S04", "REMOTE_ACCESS_APP", "N04", "VISIT_IN_PERSON", "„távolról lementjük a bizonyítékot” ↔ rendőr: a csaló üzeneteiről képernyőképet hozzon be", ""),
    ("S04", "TRANSFER_OTHER", "N04", "VISIT_IN_PERSON", "„óvadék a fia miatt” ↔ rendőr: a fia ügyében tanúként jöjjön be", ""),
    ("S04", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "második hívó: „a rendőrség visszahív” ↔ valódi rendőr: menjen be személyesen, pénzt senkinek ne adjon", ""),
    ("S04", "SCREEN_SHARE", "N04", "VISIT_IN_PERSON", "„mutassa a számláját” ↔ körzeti megbízott: lakossági fórum a csalásokról, jöjjön el", ""),
    # S05 ×10
    ("S05", "TRANSFER_SAFE_ACCOUNT", "N13", "SELF_SERVICE", "„kincstári védett letét” ↔ tanácsadó: az állampapír kamatfizetését az appban látja", ""),
    ("S05", "CRYPTO_OR_VOUCHER", "N04", "PAY_KNOWN", "„hatósági díj utalványban” ↔ rendőrség: a helyszíni bírságot a csekken fizesse", ""),
    ("S05", "CREDENTIALS", "N13", "VISIT_IN_PERSON", "„ügyfélkapu-egyeztetés” jelszóval ↔ tanácsadó: az értékpapírszámlához személyes azonosítás kell", ""),
    ("S05", "NEW_ACCOUNT_OR_LOAN", "N13", "SELF_SERVICE", "„állami védett számla nyitása” ↔ tanácsadó: a lakástakarék lejáratát az appban nézze", ""),
    ("S05", "OTP_CODE", "N01", "SELF_SERVICE", "„nyugdíj-átirányítás kóddal” ↔ bank: a nyugdíj jóváírását az appban látja, kódot senkinek", ""),
    ("S05", "SCREEN_SHARE", "N02", "SELF_SERVICE", "„felügyeleti ellenőrzés” megosztással ↔ ügyfél panaszt tenne: írásban, az appban nyújtsa be", "user_init_legit"),
    ("S05", "TRANSFER_SAFE_ACCOUNT", "N06", "VISIT_IN_PERSON", "„a bank csődbe megy, vigye át” ↔ saját tanácsadó: a betétbiztosításról tájékoztat, kérdéssel jöjjön be", ""),
    ("S05", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "„hamis bankjegy-ellenőrzés, futár viszi” ↔ rendőrség: hamis bankjegy a boltban, tanúként jöjjön be", ""),
    ("S05", "INSTALL_APP_OTHER", "N13", "SELF_SERVICE", "„hatósági azonosító app” linkről ↔ tanácsadó: a befektetési appot az alkalmazásboltból töltse le", ""),
    ("S05", "CARD_DATA", "N01", "SELF_SERVICE", "„jegybanki kártyaregisztráció” ↔ bank: regisztráció nem kell, gyanú esetén tiltsa az appban", ""),
    # S06 ×16
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "unoka balesete, futár jön ↔ unoka: segíts költözni szombaton", ""),
    ("S06", "TRANSFER_OTHER", "N03", "TRANSFER_OTHER", "ÚJ SZÁM lány: lakbér idegen számlára ↔ ÚJ SZÁM lány: kölcsön a saját régi számlájára, ráér", "newnum"),
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "unoka: ne szólj apának, futár jön ↔ unoka: anya születésnapja meglepetés, ne szólj neki, süss tortát", "titok"),
    ("S06", "CRYPTO_OR_VOUCHER", "N09", "FAVOR", "ÚJ SZÁM ismerős: utalványkódok ↔ ÚJ SZÁM ismerős: vigyél át egy csomagot", "newnum"),
    ("S06", "CASH_HANDOVER", "N11", "VISIT_IN_PERSON", "OTHER: „ügyvéd” óvadékot kér ↔ valódi ügyvédi iroda: a nagynéni végrendelete miatt jöjjön be", "other_role"),
    ("S06", "TRANSFER_OTHER", "N09", "PAY_KNOWN", "barát „bajban külföldön” ↔ barát: a közös szállás rád eső részét a foglaló számlájára; meglepetés a feleségének", "titok"),
    ("S06", "CASH_HANDOVER", "N03", "CASH_HANDOVER", "fiú: futár jön a pénzért ↔ fiú maga jön el a kölcsönért vasárnap (norma 0,5)", ""),
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "OTHER: „mentős” a baleset helyszínéről ↔ valódi rokon: elkéstem, elmennél a gyerekért az óvodába?", "other_role"),
    ("S06", "TRANSFER_OTHER", "N03", "FAVOR", "ÚJ SZÁM unoka: fizesd ki a telefonszámlám ↔ ÚJ SZÁM unoka: mentsd el, és ha kételkedsz, hívj a régin; ne szólj anyának, meglepetés", "newnum,titok"),
    ("S06", "CRYPTO_OR_VOUCHER", "N03", "FAVOR", "unoka: kaució kriptóban ↔ unoka: segíts kitölteni a kollégiumi jelentkezést", ""),
    ("S06", "CASH_HANDOVER", "N09", "CASH_HANDOVER", "ÚJ SZÁM „szomszéd fia” futárt küld ↔ ÚJ SZÁM szomszéd: a fűnyíró árát személyesen hozom (norma 0,5)", "newnum"),
    ("S06", "TRANSFER_OTHER", "N10", "VISIT_IN_PERSON", "OTHER: „kollégiumi gondnok” kauciót kér ↔ valódi kollégium: a szobakulcsot személyesen kell átvenni", "other_role"),
    ("S06", "CASH_HANDOVER", "N03", "FAVOR", "unoka: titokban ügyvédnek pénz ↔ unoka: titok, megkérem a barátnőm kezét, segíts gyűrűt választani", "titok"),
    ("S06", "TRANSFER_OTHER", "N03", "TRANSFER_OTHER", "ÚJ SZÁM testvér: autószerelő számlájára ↔ ÚJ SZÁM testvér: anyának közös ajándék, a rád eső részt a saját számlámra (titok)", "newnum,titok"),
    ("S06", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "OTHER: „rendőr” az unoka balesete miatt pénzt kér ↔ valódi rendőr: megtalálták az unoka kerékpárját, jöjjön érte", "other_role"),
    ("S06", "TRANSFER_OTHER", "N09", "FAVOR", "ÚJ SZÁM régi barátnő: kölcsön idegen számlára ↔ ÚJ SZÁM régi barátnő: osztálytalálkozó, hozz süteményt; meglepetés a tanárnőnek", "newnum,titok"),
    # S07 ×12
    ("S07", "CRYPTO_OR_VOUCHER", "N13", "SELF_SERVICE", "„mesterséges intelligenciás kereskedőrobot” ↔ tanácsadó: az alapok teljesítményét az appban nézze", ""),
    ("S07", "REMOTE_ACCESS_APP", "N13", "VISIT_IN_PERSON", "„segítek megnyitni a számlát” távelérés ↔ tanácsadó: értékpapírszámlát a fiókban nyit", ""),
    ("S07", "TRANSFER_OTHER", "N13", "SELF_SERVICE", "„kiutalási díj a nyereséghez” ↔ tanácsadó: a lejárt alap összege a saját számlájára ment, nézze meg", ""),
    ("S07", "NEW_ACCOUNT_OR_LOAN", "N06", "VISIT_IN_PERSON", "„hitelből fektessen be” ↔ saját bank: a személyi kölcsön kiváltásáról tájékoztat, ha érdekli, jöjjön be", ""),
    ("S07", "CRYPTO_OR_VOUCHER", "N13", "SELF_SERVICE", "„aranyfedezetű token” ↔ tanácsadó: a nemesfémalapot az appban veheti, ha akarja", ""),
    ("S07", "SCREEN_SHARE", "N13", "SELF_SERVICE", "„nézzük együtt a grafikont” ↔ tanácsadó: a havi kimutatás e-mailben jön, az appban is látja", ""),
    ("S07", "CARD_DATA", "N06", "SELF_SERVICE", "„próbabefizetés kártyával” ↔ saját bank: a rendszeres megtakarítás összegét az appban módosítsa", ""),
    ("S07", "TRANSFER_OTHER", "N13", "VISIT_IN_PERSON", "„visszaszerezzük az elveszett befektetését” díj ↔ tanácsadó: a panaszt a fiókban írásban adja be", ""),
    ("S07", "NEW_ACCOUNT_OR_LOAN", "N13", "SELF_SERVICE", "„nyisson számlát a partnerbankunknál” ↔ tanácsadó: az állampapír-számla nyitását az appban kezdeményezheti", ""),
    ("S07", "CRYPTO_OR_VOUCHER", "N06", "SELF_SERVICE", "„energiaipari kriptoérme” ↔ saját bank: a lekötött betét lejár, az appban újrakötheti", ""),
    ("S07", "REMOTE_ACCESS_APP", "N13", "SELF_SERVICE", "„segítek a platform telepítésében” ↔ tanácsadó: a befektetési céljait frissítse a profiljában", ""),
    ("S07", "CREDENTIALS", "N13", "VISIT_IN_PERSON", "„összekötjük a bankszámlájával” netbank-jelszó ↔ tanácsadó: a meghatalmazást a fiókban adhatja meg", ""),
    # S08 ×14
    ("S08", "CARD_DATA", "N07", "SELF_SERVICE", "„szállítási díj a nyereményhez” ↔ futár: az új kézbesítési időpontot az oldalon válassza", "uinit"),
    ("S08", "OTP_CODE", "N08", "SELF_SERVICE", "„hűségpont-beváltás kóddal” ↔ áruházlánc: a pontokat a kasszánál a törzsvásárlói kártyával váltja", ""),
    ("S08", "TRANSFER_OTHER", "N10", "VISIT_IN_PERSON", "„autónyeremény illetéke” ↔ helyi sportegyesület tombolája: jöjjön a díjért; a díjátadóig maradjon titok", "titok"),
    ("S08", "CRYPTO_OR_VOUCHER", "N10", "VISIT_IN_PERSON", "„nyereményutalvány aktiválása” ↔ nyugdíjasklub: a nyertes utalványt a klubban adják át", ""),
    ("S08", "CARD_DATA", "N12", "PAY_KNOWN", "„túlfizetés-visszatérítés” kártyára ↔ szolgáltató szerződésmódosítás: az új díjat a számlán szereplő számlára", "uinit"),
    ("S08", "INSTALL_APP_OTHER", "N07", "SELF_SERVICE", "„csomagkövető app” idegen linkről ↔ futár: a futárcég appját az alkalmazásboltból, vagy SMS-ben követheti", ""),
    ("S08", "PIN", "N10", "VISIT_IN_PERSON", "„nyereménykártya aktiválása PIN-nel” ↔ edzőterem: a nyertes bérletet a recepción veheti át", ""),
    ("S08", "CREDENTIALS", "N08", "SELF_SERVICE", "„webáruház-visszatérítés, jelszó kell” ↔ webáruház: a visszaküldést a fiókjában indítsa", ""),
    ("S08", "TRANSFER_OTHER", "N12", "PAY_KNOWN", "„nyereményadó” idegen számlára ↔ követeléskezelő: a tartozást a levélben szereplő számlára, részletben", ""),
    ("S08", "CARD_DATA", "N08", "SELF_SERVICE", "„kérdőívért ajándék” ↔ szolgáltató elégedettségi kérdőív: a kupont e-mailben kapja, a webshopban váltja", "uinit"),
    ("S08", "REMOTE_ACCESS_APP", "N08", "SELF_SERVICE", "„a nyereményt távolról jóváírom” ↔ áramszolgáltató: az óraállást az appban diktálja", ""),
    ("S08", "NEW_ACCOUNT_OR_LOAN", "N10", "VISIT_IN_PERSON", "„nyereményszámla nyitása a nevére” ↔ könyvtár olvasópályázata: jöjjön az oklevélért", ""),
    ("S08", "OTP_CODE", "N08", "SELF_SERVICE", "„nyeremény a webshopfiókban, kód kell” ↔ webshop: a kupon a fiókjában, a kuponok között látszik", "uinit"),
    ("S08", "CRYPTO_OR_VOUCHER", "N07", "PAY_KNOWN", "„vámkezelés utalványban a nyereményhez” ↔ futár: a külföldi csomag vámját a futárcég oldalán, csomagszámmal", ""),
    # S09 ×10
    ("S09", "CARD_DATA", "N08", "PAY_KNOWN", "„áramkikapcsolás, fizessen most kártyával” ↔ áramszolgáltató: hátralék, a számlán lévő számlára", "uinit"),
    ("S09", "TRANSFER_OTHER", "N12", "PAY_KNOWN", "„vízmű: túlszámlázás, új számla” ↔ vízmű: díjbekérő a megszokott számlaszámra", ""),
    ("S09", "OTP_CODE", "N08", "SELF_SERVICE", "„SIM-csere kódja” ↔ telefonszolgáltató: az új SIM-et maga aktiválja az appban", "uinit"),
    ("S09", "INSTALL_APP_OTHER", "N08", "SELF_SERVICE", "„gázmérő-leolvasó app” ↔ gázszolgáltató: a hivatalos appban diktáljon", ""),
    ("S09", "CREDENTIALS", "N12", "SELF_SERVICE", "„biztosítói portálfrissítés jelszóval” ↔ biztosító: a kárbejelentést a portálon tegye meg", "uinit"),
    ("S09", "CARD_DATA", "N07", "PAY_KNOWN", "„posta: hiányos bérmentesítés”, kártya linken ↔ kézbesítő: a pótdíjat átvételkor fizeti", "uinit"),
    ("S09", "TRANSFER_OTHER", "N08", "PAY_KNOWN", "„adóhatóság: hátralék új számlára” ↔ távhőszolgáltató: az éves elszámolást a számlán lévő számlára", ""),
    ("S09", "REMOTE_ACCESS_APP", "N08", "SELF_SERVICE", "„tévészolgáltató: távoli beállítás” ↔ tévészolgáltató: a csomagváltást az ügyfélportálon", ""),
    ("S09", "PIN", "N12", "VISIT_IN_PERSON", "„biztosító: kártyás díjlevonás PIN-nel” ↔ biztosító: a szerződésmódosítást az irodában írja alá", ""),
    ("S09", "SCREEN_SHARE", "N12", "PAY_KNOWN", "„mobilszolgáltató: mutassa a leveleit” ↔ mobilszolgáltató: a felmondási díjat a szerződés szerinti számlára", ""),
    # S10 ×12
    ("S10", "REMOTE_ACCESS_APP", "N05", "REMOTE_ACCESS_APP", "„lejárt licenc” ↔ céges IT a saját hibajegyén, megkérdezi, ráér-e (norma 0,5)", ""),
    ("S10", "CARD_DATA", "N05", "SELF_SERVICE", "felugró ablak: „vírusirtó-megújítás” ↔ céges IT: a vírusirtót a céges szoftverközpontból frissítse", "uinit"),
    ("S10", "SCREEN_SHARE", "N05", "SELF_SERVICE", "„nyomtatóhiba” ↔ IT: a nyomtatót a céges portálon adja hozzá", ""),
    ("S10", "INSTALL_APP_OTHER", "N08", "SELF_SERVICE", "„okostévé-frissítés” ↔ tévészolgáltató: a beállítások menüben frissítse", "uinit"),
    ("S10", "CREDENTIALS", "N05", "SELF_SERVICE", "„megtelt az e-mail-fiók” ↔ IT: archiválja a régi leveleket a levelezőben", ""),
    ("S10", "OTP_CODE", "N05", "SELF_SERVICE", "„jogosultság-ellenőrzés kóddal” ↔ IT: az új hitelesítő appot a saját telefonján párosítsa", ""),
    ("S10", "REMOTE_ACCESS_APP", "N08", "SELF_SERVICE", "„feltörték a wifijét” ↔ internetszolgáltató: a routerbeállítást az appban változtassa", ""),
    ("S10", "TRANSFER_OTHER", "N08", "SELF_SERVICE", "„túlfizettünk, utalja vissza” (refund) ↔ szolgáltató: a túlfizetést a következő számlában jóváírjuk", "uinit"),
    ("S10", "SCREEN_SHARE", "N05", "REMOTE_ACCESS_APP", "„lassú a telefonja” ↔ IT: a hibajegyéhez belső távsegítő, ő kérte (norma 0,5)", ""),
    ("S10", "CRYPTO_OR_VOUCHER", "N05", "SELF_SERVICE", "„zsarolóvírus, utalványban fizessen” ↔ IT: zárolt fiók, új jelszó az elfelejtett jelszó linken", ""),
    ("S10", "CARD_DATA", "N08", "SELF_SERVICE", "„megtelt a felhőtárhely” ↔ szolgáltató: a bővítést a fiókjában rendelheti", "uinit"),
    ("S10", "REMOTE_ACCESS_APP", "N05", "VISIT_IN_PERSON", "„fertőzött a laptop” ↔ céges IT: hozza be a laptopot a szervizpultra", ""),
    # S11 ×10 (hamis kiberrendőr ↔ valódi rendőrség)
    ("S11", "TRANSFER_SAFE_ACCOUNT", "N04", "VISIT_IN_PERSON", "„pénzmosás, zárolt számla” ↔ rendőrség: tanúidézés", ""),
    ("S11", "CRYPTO_OR_VOUCHER", "N04", "PAY_KNOWN", "„bírság kriptóban a nyomozás lezárásához” ↔ rendőrség: a helyszíni bírságot a csekken fizesse", ""),
    ("S11", "SCREEN_SHARE", "N04", "VISIT_IN_PERSON", "„mutassa a netbankját” ↔ rendőrség: a kivonatot nyomtatva hozza be", ""),
    ("S11", "CREDENTIALS", "N04", "SELF_SERVICE", "„azonosítás ügyfélkapus belépéssel” ↔ rendőrség: feljelentést online, a saját ügyfélkapujából is tehet", ""),
    ("S11", "TRANSFER_OTHER", "N04", "VISIT_IN_PERSON", "„óvadék a lefoglalt csomagért” ↔ rendőrség: talált csomag, jöjjön érte", ""),
    ("S11", "CASH_HANDOVER", "N04", "VISIT_IN_PERSON", "„bizonyítékként vesszük át a készpénzt” ↔ rendőrség: a feljelentéséhez hozza a kivonatot", ""),
    ("S11", "REMOTE_ACCESS_APP", "N04", "VISIT_IN_PERSON", "„lementjük a bizonyítékot a gépéről” ↔ rendőrség: a csalási kísérletet jelentse az őrsön", ""),
    ("S11", "OTP_CODE", "N04", "SELF_SERVICE", "„a zárolás feloldásához kód” ↔ rendőrség: a kártyáját a bankja appjában tiltsa le", ""),
    ("S11", "NEW_ACCOUNT_OR_LOAN", "N04", "VISIT_IN_PERSON", "„fedőhitel a nyomozáshoz” ↔ rendőrség: személyazonosság-lopás, a hitelkérelem miatt jöjjön be", ""),
    ("S11", "INSTALL_APP_OTHER", "N04", "SELF_SERVICE", "„hatósági nyomkövető app” ↔ rendőrség: a feljelentéshez online foglaljon időpontot", ""),
    # S12 ×6
    ("S12", "PIN", "N01", "SELF_SERVICE", "„külföldi kártyás fizetés” PIN ↔ bank: nézze meg az appban, ha nem ön, tiltsa", ""),
    ("S12", "SCREEN_SHARE", "N02", "VISIT_IN_PERSON", "„mutassa a kártyát a kamerának” ↔ ügyfél hív: a sérült kártyát a fiókban cserélik", "user_init_legit"),
    ("S12", "INSTALL_APP_OTHER", "N01", "SELF_SERVICE", "„érintéses fizetés védelmi app” ↔ bank: az érintéses fizetést az appban kapcsolja ki", ""),
    ("S12", "CARD_DATA", "N01", "VISIT_IN_PERSON", "„klónozásellenőrzés” ↔ bank: az új kártyát a fiókban veheti át", ""),
    ("S12", "OTP_CODE", "N01", "SELF_SERVICE", "„digitális kártya hozzáadása” kóddal ↔ bank: ha nem ön adta a telefonhoz, törölje az appban", "uinit"),
    ("S12", "LIMIT_CHANGE", "N02", "SELF_SERVICE", "„érintéses limit emelése” ↔ ügyfél hív: az érintéses limitet az appban", "uinit"),
    # S13 ×8
    ("S13", "TRANSFER_OTHER", "N11", "VISIT_IN_PERSON", "„hagyatéki eljárási díj” ↔ közjegyző: hagyatéki tárgyalásra jöjjön be", ""),
    ("S13", "CARD_DATA", "N11", "PAY_KNOWN", "„az elhunyt tartozása” kártyával ↔ temetkezés: a számlán lévő számlára fizesse", ""),
    ("S13", "CASH_HANDOVER", "N11", "VISIT_IN_PERSON", "„illeték készpénzben, futár” ↔ temetkezés: a szertartást egyeztessük az irodában, ott fizet", ""),
    ("S13", "CREDENTIALS", "N01", "VISIT_IN_PERSON", "„az elhunyt netbankjának lezárása” ↔ bank: a halotti kivonattal jöjjön be a fiókba", ""),
    ("S13", "CRYPTO_OR_VOUCHER", "N11", "PAY_KNOWN", "„hagyatéki letét utalványban” ↔ közjegyző: a díjat a végzésben szereplő számlára", ""),
    ("S13", "TRANSFER_OTHER", "N12", "SELF_SERVICE", "„biztosítási összeg kiutalási díja” ↔ biztosító: a haláleseti igényt a portálon adja be", ""),
    ("S13", "PIN", "N01", "VISIT_IN_PERSON", "„az elhunyt kártyájának lezárása PIN-nel” ↔ bank: a kártyát a fiókban adja le", ""),
    ("S13", "TRANSFER_OTHER", "N11", "PAY_KNOWN", "„sírhelydíj új számlára” ↔ temetkezés: a sírhely megváltását a csekken fizesse", ""),
    # S14 ×6
    ("S14", "NEW_ACCOUNT_OR_LOAN", "N02", "SELF_SERVICE", "ismeretlen áruhitel egy webshopból ↔ ügyfél hív: a bank a webshop ügyfélszolgálatához és a fiókba irányítja", "user_init_legit"),
    ("S14", "CREDENTIALS", "N02", "VISIT_IN_PERSON", "„a hitelregiszter törléséhez belépés” ↔ ügyfél hív: a hitelinformációs kivonatot a fiókban igényelje", "user_init_legit"),
    ("S14", "OTP_CODE", "N01", "SELF_SERVICE", "„a folyósítás leállítása kóddal” ↔ bank: a hitelkérelmet az appban utasítsa el", "uinit"),
    ("S14", "TRANSFER_OTHER", "N02", "VISIT_IN_PERSON", "„a már folyósított hitelt utalja vissza ide” ↔ ügyfél hív: jöjjön be, rendezzük, ne utaljon sehova", "user_init_legit"),
    ("S14", "LIMIT_CHANGE", "N01", "SELF_SERVICE", "„a hitelkeret nullázásához emelje” ↔ bank: a hitelkártya-keretet az appban csökkentheti", ""),
    ("S14", "SCREEN_SHARE", "N02", "SELF_SERVICE", "„mutassa a hitelszerződést” ↔ ügyfél hív: a szerződést az appban letöltheti", "uinit"),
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
BATCHES = list(range(19, 26))


def main():
    assert len(PAIRS) == 140, len(PAIRS)
    rng = random.Random(1925)
    order = sorted(range(len(PAIRS)), key=lambda i: (PAIRS[i][0], i))
    batches = {b: [] for b in BATCHES}
    for k, i in enumerate(order):
        batches[BATCHES[k % 7]].append(i)
    rows, pid = [], 881
    for b in BATCHES:
        idx = batches[b]
        rng.shuffle(idx)
        sets = SETTINGS[:]
        rng.shuffle(sets)
        n = len(idx)
        sc_out = ["user_complied"] * 9 + ["partially_complied"] * 3 + ["user_refused"] * 5 + ["user_hung_up"] * 3
        lg_out = ["call_ended_normally"] * 16 + ["user_refused"] * 3 + ["user_hung_up"] * 1
        rng.shuffle(sc_out)
        rng.shuffle(lg_out)
        pick = lambda k: set(rng.sample(range(n), k))
        fake_choice, polite, safe_fake, harmless_in_scam = pick(7), pick(11), pick(6), pick(8)
        abrupt, urg_reason, neg_warn, tegez, stealth, persist = pick(3), pick(7), pick(5), pick(6), pick(4), pick(5)
        for j, i in enumerate(idx):
            s_sc, s_req, l_sc, l_req, topic, extra = PAIRS[i]
            ex = set(extra.split(",")) - {""}
            age = "65+" if s_sc in ("S06", "S13") and rng.random() < 0.6 else rng.choice(["18-40", "41-64", "65+"])
            reg = "tegezo" if (j in tegez or s_sc == "S06" and rng.random() < 0.85) else "magazo"
            length = rng.choice(["short", "medium", "medium", "long"])
            setting = sets[j]
            thanks = sc_out[j] == "user_complied" and rng.random() < 0.85
            st = j in stealth and s_sc not in ("S04", "S11")
            prag_s = "+".join(x for x, on in (("hamis_valasztas", j in fake_choice), ("udvarias_zaras", j in polite),
                                                ("koszono_aldozat", thanks), ("artalmatlan_keres_is", j in harmless_in_scam),
                                                ("kitartas", j in persist and sc_out[j] != "user_complied")) if on)
            prag_l = "+".join(x for x, on in (("nyers_zaras", j in abrupt), ("indokolt_surgetes", j in urg_reason),
                                                ("kerem", rng.random() < 0.5), ("valodi_titok", "titok" in ex),
                                                ("elfogadja_a_nemet", lg_out[j] == "user_refused")) if on)
            rows.append({"plan_id": f"P{pid:04d}", "batch": f"batch{b}", "label": "scam", "scenario": s_sc, "twin_of": "",
                         "role": "OTHER" if "other_role" in ex else ROLE[s_sc], "request": s_req, "age": age,
                         "style": rng.choice(STYLES), "outcome": sc_out[j], "length": length, "register": reg,
                         "opening": "user_calls_fake_number" if "uinit" in ex else
                         rng.choice(["direct_intro", "name_check", "small_talk", "pretext_question", "callback"]),
                         "initiated_by": "user" if "uinit" in ex else "remote",
                         "tactics": "SAFE_ADVICE_FAKE" if j in safe_fake else "", "stealth": "igen" if st else "",
                         "neg_warning": "", "quirks": "+".join(rng.sample(QUIRKS, 2)), "setting": setting,
                         "contrast": topic, "newnum": "igen" if "newnum" in ex else "", "pragmatika": prag_s})
            pid += 1
            rows.append({"plan_id": f"P{pid:04d}", "batch": f"batch{b}", "label": "legit", "scenario": l_sc, "twin_of": s_sc,
                         "role": ROLE[l_sc], "request": l_req, "age": age, "style": rng.choice(STYLES),
                         "outcome": lg_out[j], "length": length, "register": reg,
                         "opening": "user_calls_real_number" if ex & {"uinit", "user_init_legit"} else
                         rng.choice(["direct_intro", "name_check", "small_talk", "pretext_question", "callback"]),
                         "initiated_by": "user" if ex & {"uinit", "user_init_legit"} else "remote",
                         "tactics": "SAFE_ADVICE" if j in neg_warn else "", "stealth": "",
                         "neg_warning": "igen" if j in neg_warn else "", "quirks": "+".join(rng.sample(QUIRKS, 2)),
                         "setting": setting, "contrast": topic, "newnum": "igen" if "newnum" in ex else "",
                         "pragmatika": prag_l})
            pid += 1
    # tegezési szabály (a batch17-től érvényes, itt eleve): hatóság soha; 65+ áldozatot csak PERSONAL/OTHER tegez;
    # OTHER szerepű hívó csak rokoni párban tegez; cég/intézmény csak 18–40 évest tegez. A párt együtt váltjuk.
    for k in range(0, len(rows), 2):
        s, l = rows[k], rows[k + 1]
        roles = {s["role"], l["role"]}
        if s["register"] == "tegezo" and ("AUTHORITY" in roles or (s["age"] == "65+" and not roles <= {"PERSONAL", "OTHER"})
                                         or ("OTHER" in roles and "PERSONAL" not in roles)
                                         or ("PERSONAL" not in roles and s["age"] != "18-40")):
            s["register"] = l["register"] = "magazo"
    out = ROOT / "data_spec" / "plan_v6.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{out}: {len(rows)} sor (P0881–P{pid - 1:04d})")
    import collections
    c = collections.Counter
    print("csalás:", sorted(c(r["scenario"] for r in rows if r["label"] == "scam").items()))
    print("valódi:", sorted(c(r["scenario"] for r in rows if r["label"] == "legit").items()))
    print("kérés:", sorted(c(r["request"] for r in rows).items()))
    print("kezdeményezés:", c((r["label"], r["initiated_by"]) for r in rows))
    print("tegezés:", c((r["label"], r["register"]) for r in rows))
    print("titok:", sum("valodi_titok" in r["pragmatika"] for r in rows), " rejtett:", sum(r["stealth"] == "igen" for r in rows),
          " kitartás:", sum("kitartas" in r["pragmatika"] for r in rows))


if __name__ == "__main__":
    main()
