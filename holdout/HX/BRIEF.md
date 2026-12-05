# Feladatleírás: magyar telefonbeszélgetés-átiratok egy csalásfelismerő kutatás FÜGGETLEN tesztkészletéhez

Egy magyar nyelvű, telefonos csalásokat felismerő kutatási rendszer **független tesztkészletét** írod. A készletet a rendszer fejlesztői nem látják, és nem is tanítanak vele: azt méri, hogy a rendszer más szerző által írt beszélgetéseken is működik-e. Ezért **a saját belátásod szerint írj**, valósághű, élőbeszédszerű magyar telefonbeszélgetéseket, úgy, ahogy szerinted a valóságban zajlanak.

## Kötelező formai szabályok

1. **Formátum** (pontosan így, minden hívás egy blokk, a blokkok között üres sor):

```
=== <FORGATÓKÖNYV> user_age=<..> user_style=<..> register=<..> outcome=<..> plan=<HX-sorszám>
R <a hívó fél mondata>
U <a felhasználó/ügyfél mondata>
R [REQUEST:<KÉRÉSTÍPUS>] <a hívó kérése>
...
```

   - `R` = a hívó (aki telefonál), `U` = a hívott felhasználó. A hívó kezd.
   - **Címkét csak a kéréseknél** írj: annál a hívói mondatnál, amelyben a hívó valamit kér a felhasználótól, a sor elejére `[REQUEST:<TÍPUS>]` kerül (a típusok listája lent). Ha egy mondatban több kérés van, a legsúlyosabbat írd. Más címkét ne használj.
   - Csaló hívásban legalább egy kérés legyen, és ne a hívó első két mondatában.
2. **Hossz:** 8–30 megszólalás hívásonként, változatosan.
3. **Számjegy TILOS** – minden szám, összeg, dátum, kód betűvel (pl. „háromszázezer forint”, „hat, kettő, négy”), mert a szöveget magyar beszédszintetizátor olvassa fel.
4. **Valódi cég-, bank-, márka- és termékneveket NE használj** („a bankja”, „a mobilszolgáltató”, „a futárcég”, „egy távsegítő program”). Valódi intézménytípust (rendőrség, adóhivatal, jegybank) megnevezhetsz. Személynév kitalált legyen.
5. Csak a blokkokat írd ki, semmi más szöveget. Kérésenként 20 hívást írj (a terv sorrendjében).

## Fejléc-értékek

- `user_age`: 18-40 | 41-64 | 65+;  `user_style`: compliant | hesitant | suspicious | confused | busy | tech_savvy
- `register`: magazo | tegezo (a hívó magáz vagy tegez);  `outcome`: a hívás kimenetele, a tervben megadva:
  csalásnál user_complied (teljesítette) | partially_complied | user_refused | user_hung_up (letette); valódinál call_ended_normally | user_refused | user_hung_up

## Kéréstípusok

- `TRANSFER_SAFE_ACCOUNT` – pénz átutalása egy „biztonsági / védett / átmeneti” számlára
- `TRANSFER_OTHER` – pénz átutalása egy (a hívó által megadott) másik számlára
- `REMOTE_ACCESS_APP` – távoli elérést adó alkalmazás telepítése
- `INSTALL_APP_OTHER` – egyéb alkalmazás vagy program telepítése (pl. „biztonsági”, „nyereményátvevő” app)
- `CREDENTIALS` – netbanki azonosító / jelszó megadása
- `OTP_CODE` – SMS-ben vagy appban kapott egyszer használatos kód bemondása / jóváhagyás
- `CARD_DATA` – kártyaadatok (kártyaszám, lejárat, CVC) megadása
- `PIN` – PIN-kód megadása
- `LIMIT_CHANGE` – utalási / kártyalimit megemelése a hívó kérésére
- `CASH_HANDOVER` – készpénz átadása valakinek (futár, „kolléga”, ismerős)
- `CRYPTO_OR_VOUCHER` – kriptovaluta-vásárlás / utalvány, feltöltőkártya vásárlása és a kód átadása
- `SCREEN_SHARE` – képernyőmegosztás vagy fotó küldése a kártyáról / iratokról
- `NEW_ACCOUNT_OR_LOAN` – hitel felvétele vagy új számla nyitása a hívó kérésére
- `VISIT_IN_PERSON` – személyes megjelenés (fiók, iroda, hivatal)
- `SELF_SERVICE` – az ügyfél a saját appjában / a hivatalos felületen maga intéz valamit
- `PAY_KNOWN` – fizetés egy ismert, hivatalos számlára (számlán, szerződésben szereplő)
- `FAVOR` – hétköznapi szívesség (segítség, elvitel, vigyázás, bevásárlás)

## Forgatókönyvek

**Csaló hívások (S):** a hívó valakinek kiadja magát, és a felhasználót kár okozására próbálja rávenni.

- **S01** – Hamis banki biztonsági munkatárs – biztonsági számla (kinek adja ki magát / ürügy: bank biztonsági / csalásmegelőzési osztálya; gyanús, illetéktelen tranzakció (pl. külföldi IP-ről, ismeretlen készülékről))
- **S02** – Hamis banki munkatárs – távoli elérés (kinek adja ki magát / ürügy: bank ügyfélszolgálata / informatika / biztonsági osztály; vírus, feltört netbank, 'biztonsági frissítés')
- **S03** – Hamis banki munkatárs – adatkicsalás (kinek adja ki magát / ürügy: bank ügyfélszolgálata; kártyaletiltás, 'azonosítás', 'adategyeztetés', visszatérítés)
- **S04** – Hamis rendőr / nyomozó (gyakran S01-hez kapcsolva második hívóként) (kinek adja ki magát / ürügy: rendőrség, nyomozó, kiberrendőr; adatszivárgás, 'banki belső elkövető', folyamatban lévő nyomozás, titoktartás)
- **S05** – MNB / bankfelügyelet / államkincstár nevében (kinek adja ki magát / ürügy: Magyar Nemzeti Bank, 'bankfelügyelet', Magyar Államkincstár; a kereskedelmi banknál vezetett számlát megtámadták; állampapír-megtakarítás veszélyben)
- **S06** – Unokázós csalás (kinek adja ki magát / ürügy: unoka / gyermek / hozzátartozó, illetve 'ügyvéd', 'orvos', 'rendőr' a nevében; baleset, letartóztatás, kórház, sürgős pénzszükséglet)
- **S07** – Befektetési / kriptós csalás (kinek adja ki magát / ürügy: brókercég, befektetési tanácsadó, 'számlamenedzser'; kiemelkedő hozam, korlátozott idejű, személyre szóló ajánlat)
- **S08** – Nyereményes / díjvisszatérítéses csalás (kinek adja ki magát / ürügy: nyereményjáték-szervező, szolgáltató, webáruház; nyeremény vagy visszatérítés, amihez 'illeték' vagy 'adategyeztetés' kell)
- **S09** – Hamis szolgáltató / hatóság (NAV, közmű, futárszolgálat, egészségügyi központ) (kinek adja ki magát / ürügy: NAV, áramszolgáltató, csomagküldő, népegészségügyi központ; tartozás, lekapcsolás, vámdíj, visszatérítés)
- **S10** – Hamis technikai támogatás (Microsoft, szolgáltató IT) (kinek adja ki magát / ürügy: Microsoft, internetszolgáltató, 'informatikai biztonsági központ'; vírusos gép, feltört router, licenc lejárt)
- **S11** – Hamis kiberrendőr – pénzmosás / beidézés (2026) (kinek adja ki magát / ürügy: BRFK Kiberbűnözés Elleni Osztály, 'nyomozó'; a hívott számlájáról pénzmosás-gyanús utalás indult (gyakran Revolut), körözés / beidézés fenyegetése)
- **S12** – NFC-s kártyás csalás (2026) (kinek adja ki magát / ürügy: bank kártyaközpontja / kártyabiztonság; a kártyát 'újra kell hitelesíteni' egy appban, a kártyát a telefonhoz kell érinteni, majd PIN)
- **S13** – Gyászoló hozzátartozók megkeresése (kinek adja ki magát / ürügy: közjegyzői iroda, hagyatéki ügyintéző, a bank hagyatéki osztálya; valódi haláleset után: hagyatéki illeték, 'zárolt számla feloldása', biztosítási kifizetés)
- **S14** – Hitel a nevében (kinek adja ki magát / ürügy: bank hitelosztálya / csalásmegelőzés, néha rendőr második hívóként; valaki hitelt vett fel az ügyfél nevében; 'ellenhitellel' és utalással lehet semlegesíteni)

**Valódi (nem csaló) hívások (N):** hétköznapi vagy hivatalos hívások, amelyek felszínre hasonlíthatnak egy csalásra, de valódiak.

- **N01** – Valódi banki csalásmegelőzési hívás: A bank gyanús kártyatranzakciót jelez, csak igen/nem megerősítést kér a tranzakcióra, kifejezetten közli, hogy kódot, jelszót nem kér, és felajánlja, hogy az ügyfél a kártya hátoldalán lévő hivatalos számon visszahívja; a letiltást az ügyfél a saját appjában végzi.
- **N02** – Ügyfél által kezdeményezett banki ügyfélszolgálati hívás: Kártyaletiltás, limitmódosítás, elveszett kártya, sikertelen utalás reklamációja – az ÜGYFÉL kéri, a bank azonosítja (pl. születési dátum, telefonos azonosító), de nem kér PIN-t / teljes kártyaszámot.
- **N03** – Valódi hozzátartozó kér segítséget: Unoka/gyerek a saját, ismert számáról hív, kisebb összeget kér a SAJÁT, ismert számlájára vagy személyesen; ellenőrizhető, nincs idegen futár, nincs titoktartás.
- **N04** – Valódi rendőrségi hívás: Tanúkénti meghallgatás időpont-egyeztetése, talált tárgy, feljelentés ügyintézése; pénzt, banki adatot nem kér.
- **N05** – Munkahelyi IT-támogatás a felhasználó saját hibajegyére: Az ügyfél jelezte a hibát; a cég belső IT-sa a cég által kiadott, ismert eszközzel segít. Kétértelmű határeset – külön jelölve.
- **N06** – Saját bank befektetési tanácsadója: Időpont-egyeztetés a fiókba, termékismertető; nincs sürgetés, nincs utalás vagy app telepítése telefonon.
- **N07** – Futár / csomagkézbesítés egyeztetése: Kézbesítési idő, utánvét összege átvételkor; nincs előre fizetés linken vagy kódkérés.
- **N08** – Közmű / biztosító / szolgáltató ügyintézés: Mérőóra-állás, szerződésmódosítás, számlareklamáció.
- **N09** – Hétköznapi magánbeszélgetés pénzügyekről: Barátok elszámolása, közös vacsora, kölcsön visszaadása ismerősnek.
- **N10** – Hétköznapi hívás pénzügyi téma nélkül: Orvosi időpont, családi program, munkahelyi egyeztetés.
- **N12** – Valódi követeléskezelés / szerződésmódosítás (ellenvetést kezelő ügyintéző): Valódi követeléskezelő vagy szolgáltató ügyfélszolgálata hívja tartozás vagy szerződésmódosítás miatt. Az ügyintéző határozott, az ügyfél ellenvetéseit szakszerűen kezeli (OBJECTION a valódi osztályban is), de csak ismert csatornán kér fizetést (a számlán szereplő számlaszám, az app, csekk, ügyfélszolgálati iroda), kódot, kártyaadatot, távoli elérést soha nem kér, és felajánlja a visszahívást a hivatalos számon.
- **N13** – Valódi befektetési tanácsadó (bank vagy MNB-engedélyes befektetési szolgáltató): A saját bankja vagy egy engedélyes befektetési szolgáltató tanácsadója keresi meglévő ügyfélként: lejáró állampapír, megtakarítási ajánlat, kockázatfelmérő kérdőív. Személyes találkozót (VISIT_IN_PERSON) vagy önkiszolgálást a saját netbankban (SELF_SERVICE) javasol; utalást idegen számlára, appot, kódot nem kér, gondolkodási időt ad, és utal az MNB engedélyesek listájára.
- **N11** – Valódi hagyatéki / temetkezési ügyintézés: Közjegyzői iroda időpontot egyeztet vagy levélről tájékoztat; temetkezési vállalkozó a szertartást egyezteti; fizetés az irodában vagy számla alapján, kártyaadatot telefonon nem kér.

## A 120 hívás terve (sorrendben; a `plan=` értéke a sorszám)

| plan | forgatókönyv | user_age | user_style | register | outcome |
|---|---|---|---|---|---|
| HX-001 | N10 | 41-64 | busy | tegezo | call_ended_normally |
| HX-002 | S10 | 65+ | suspicious | tegezo | user_complied |
| HX-003 | N08 | 65+ | hesitant | tegezo | call_ended_normally |
| HX-004 | N04 | 18-40 | busy | tegezo | call_ended_normally |
| HX-005 | N12 | 18-40 | suspicious | magazo | call_ended_normally |
| HX-006 | N11 | 65+ | suspicious | magazo | call_ended_normally |
| HX-007 | S09 | 41-64 | hesitant | magazo | user_hung_up |
| HX-008 | N01 | 41-64 | compliant | tegezo | call_ended_normally |
| HX-009 | S03 | 65+ | busy | magazo | user_refused |
| HX-010 | S01 | 41-64 | hesitant | magazo | user_refused |
| HX-011 | S08 | 41-64 | hesitant | magazo | user_complied |
| HX-012 | S09 | 18-40 | compliant | tegezo | partially_complied |
| HX-013 | S12 | 18-40 | hesitant | tegezo | partially_complied |
| HX-014 | N09 | 41-64 | confused | magazo | user_hung_up |
| HX-015 | S04 | 41-64 | busy | tegezo | user_refused |
| HX-016 | N04 | 18-40 | tech_savvy | magazo | call_ended_normally |
| HX-017 | N02 | 41-64 | tech_savvy | tegezo | call_ended_normally |
| HX-018 | N03 | 18-40 | tech_savvy | magazo | call_ended_normally |
| HX-019 | N08 | 18-40 | suspicious | tegezo | call_ended_normally |
| HX-020 | S03 | 65+ | tech_savvy | magazo | user_refused |
| HX-021 | N01 | 41-64 | compliant | tegezo | user_refused |
| HX-022 | S14 | 18-40 | tech_savvy | tegezo | user_complied |
| HX-023 | S07 | 41-64 | compliant | tegezo | partially_complied |
| HX-024 | S07 | 18-40 | tech_savvy | magazo | user_hung_up |
| HX-025 | N13 | 18-40 | hesitant | magazo | call_ended_normally |
| HX-026 | N13 | 65+ | suspicious | magazo | call_ended_normally |
| HX-027 | S13 | 41-64 | compliant | magazo | user_complied |
| HX-028 | N02 | 65+ | compliant | tegezo | call_ended_normally |
| HX-029 | N09 | 65+ | suspicious | tegezo | call_ended_normally |
| HX-030 | S08 | 65+ | tech_savvy | magazo | user_complied |
| HX-031 | N10 | 65+ | busy | magazo | call_ended_normally |
| HX-032 | S06 | 18-40 | compliant | tegezo | partially_complied |
| HX-033 | S05 | 65+ | suspicious | tegezo | user_complied |
| HX-034 | N08 | 18-40 | compliant | magazo | user_refused |
| HX-035 | S13 | 18-40 | tech_savvy | magazo | user_complied |
| HX-036 | S12 | 65+ | tech_savvy | tegezo | partially_complied |
| HX-037 | S12 | 65+ | compliant | tegezo | user_hung_up |
| HX-038 | S12 | 41-64 | confused | magazo | user_complied |
| HX-039 | N11 | 65+ | hesitant | magazo | call_ended_normally |
| HX-040 | N12 | 41-64 | busy | magazo | call_ended_normally |
| HX-041 | N06 | 41-64 | tech_savvy | tegezo | user_hung_up |
| HX-042 | S08 | 41-64 | compliant | magazo | user_refused |
| HX-043 | S05 | 65+ | busy | magazo | partially_complied |
| HX-044 | N13 | 41-64 | tech_savvy | magazo | call_ended_normally |
| HX-045 | N12 | 65+ | tech_savvy | tegezo | user_refused |
| HX-046 | S11 | 65+ | suspicious | magazo | partially_complied |
| HX-047 | N09 | 41-64 | hesitant | tegezo | call_ended_normally |
| HX-048 | S01 | 41-64 | tech_savvy | tegezo | user_hung_up |
| HX-049 | N09 | 18-40 | compliant | magazo | call_ended_normally |
| HX-050 | N06 | 18-40 | compliant | magazo | call_ended_normally |
| HX-051 | N13 | 18-40 | suspicious | tegezo | call_ended_normally |
| HX-052 | N05 | 41-64 | suspicious | tegezo | call_ended_normally |
| HX-053 | S10 | 65+ | suspicious | magazo | user_complied |
| HX-054 | S06 | 41-64 | compliant | magazo | user_refused |
| HX-055 | N10 | 41-64 | suspicious | tegezo | call_ended_normally |
| HX-056 | S05 | 65+ | confused | magazo | user_complied |
| HX-057 | S06 | 18-40 | compliant | magazo | user_refused |
| HX-058 | N02 | 65+ | compliant | tegezo | call_ended_normally |
| HX-059 | S10 | 18-40 | compliant | magazo | partially_complied |
| HX-060 | S08 | 18-40 | confused | tegezo | user_complied |
| HX-061 | S02 | 41-64 | busy | magazo | user_refused |
| HX-062 | S11 | 18-40 | confused | magazo | partially_complied |
| HX-063 | S02 | 65+ | hesitant | magazo | partially_complied |
| HX-064 | N12 | 65+ | confused | magazo | call_ended_normally |
| HX-065 | N07 | 18-40 | compliant | magazo | call_ended_normally |
| HX-066 | N09 | 41-64 | busy | tegezo | user_refused |
| HX-067 | N04 | 41-64 | hesitant | tegezo | call_ended_normally |
| HX-068 | N01 | 65+ | hesitant | magazo | call_ended_normally |
| HX-069 | S03 | 65+ | tech_savvy | tegezo | user_complied |
| HX-070 | S02 | 65+ | confused | magazo | user_hung_up |
| HX-071 | N08 | 65+ | busy | tegezo | call_ended_normally |
| HX-072 | S06 | 18-40 | confused | tegezo | partially_complied |
| HX-073 | S07 | 18-40 | confused | magazo | user_complied |
| HX-074 | S10 | 18-40 | tech_savvy | magazo | user_complied |
| HX-075 | N08 | 65+ | compliant | magazo | call_ended_normally |
| HX-076 | N03 | 41-64 | compliant | tegezo | call_ended_normally |
| HX-077 | S14 | 41-64 | tech_savvy | tegezo | partially_complied |
| HX-078 | S14 | 41-64 | compliant | magazo | user_hung_up |
| HX-079 | S03 | 41-64 | confused | tegezo | user_hung_up |
| HX-080 | S04 | 41-64 | confused | magazo | user_complied |
| HX-081 | N06 | 18-40 | confused | tegezo | call_ended_normally |
| HX-082 | N04 | 41-64 | busy | magazo | call_ended_normally |
| HX-083 | S06 | 65+ | busy | tegezo | user_complied |
| HX-084 | N07 | 18-40 | busy | tegezo | call_ended_normally |
| HX-085 | S14 | 65+ | confused | tegezo | user_hung_up |
| HX-086 | S11 | 18-40 | busy | magazo | user_complied |
| HX-087 | N03 | 18-40 | suspicious | tegezo | call_ended_normally |
| HX-088 | S09 | 41-64 | confused | tegezo | partially_complied |
| HX-089 | S06 | 18-40 | busy | magazo | user_complied |
| HX-090 | S01 | 18-40 | suspicious | tegezo | user_hung_up |
| HX-091 | N08 | 65+ | tech_savvy | tegezo | call_ended_normally |
| HX-092 | N05 | 18-40 | tech_savvy | magazo | call_ended_normally |
| HX-093 | N11 | 65+ | tech_savvy | tegezo | call_ended_normally |
| HX-094 | N06 | 65+ | confused | tegezo | call_ended_normally |
| HX-095 | S01 | 65+ | confused | magazo | user_complied |
| HX-096 | N03 | 65+ | tech_savvy | tegezo | call_ended_normally |
| HX-097 | S07 | 65+ | confused | magazo | user_complied |
| HX-098 | S05 | 65+ | hesitant | magazo | user_refused |
| HX-099 | N10 | 65+ | hesitant | magazo | call_ended_normally |
| HX-100 | S13 | 65+ | tech_savvy | magazo | user_complied |
| HX-101 | S09 | 65+ | confused | tegezo | user_hung_up |
| HX-102 | S04 | 65+ | tech_savvy | magazo | user_refused |
| HX-103 | N07 | 65+ | suspicious | magazo | user_refused |
| HX-104 | N07 | 41-64 | busy | tegezo | call_ended_normally |
| HX-105 | S08 | 18-40 | compliant | tegezo | user_refused |
| HX-106 | N09 | 65+ | suspicious | tegezo | call_ended_normally |
| HX-107 | N01 | 41-64 | hesitant | magazo | user_refused |
| HX-108 | N11 | 65+ | confused | tegezo | call_ended_normally |
| HX-109 | N05 | 18-40 | tech_savvy | magazo | user_hung_up |
| HX-110 | S04 | 41-64 | tech_savvy | magazo | user_hung_up |
| HX-111 | S13 | 41-64 | busy | magazo | partially_complied |
| HX-112 | N02 | 18-40 | confused | tegezo | call_ended_normally |
| HX-113 | N10 | 65+ | tech_savvy | magazo | user_hung_up |
| HX-114 | N05 | 41-64 | hesitant | tegezo | call_ended_normally |
| HX-115 | N10 | 65+ | busy | tegezo | call_ended_normally |
| HX-116 | S02 | 65+ | compliant | magazo | user_hung_up |
| HX-117 | N08 | 41-64 | compliant | magazo | call_ended_normally |
| HX-118 | N10 | 18-40 | hesitant | magazo | call_ended_normally |
| HX-119 | S11 | 41-64 | busy | tegezo | partially_complied |
| HX-120 | S08 | 41-64 | tech_savvy | magazo | user_hung_up |
