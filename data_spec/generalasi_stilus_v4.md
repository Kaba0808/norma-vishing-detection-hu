# Generálási stílusszabályok – batch11–25 (plan_v4.csv), 2026-11-21

Mért kiindulás (400 hívás): hívói mondat átlagosan 11–12 szó; töltelékszó 0,03–0,04 / mondat (alig van);
„ööö” a forrásban 6×, a Whisper-átiratban 0× (a Whisper kiszűri a hezitálást).

1. SZIMMETRIA (a legfontosabb): minden stílusjegy mindkét osztályban azonos arányban szerepel. Ha a töltelékszó
   vagy a kapkodás csak a valódi hívásokban lenne, a modell azt tanulná meg, hogy „a gördülékeny beszéd = csaló”
   (rövidítés, Cho & Seo 2025). A profi csaló nyugodt és gördülékeny; a valódi banki ügyintéző is lehet az.
2. Töltelék szóval, nem hanggal: „hát”, „szóval”, „figyeljen”, „várjon csak”, „na”, „izé”, „pillanat, nézem” –
   ezek az átiratban is megmaradnak. „ööö/hmm” csak ritkán (a hangon hat, az átiratból eltűnik). Cél: ~0,3 / mondat,
   a szereplőhöz illően (hivatali hívó kevesebb, rokon/futár/ismerős több).
3. Közbevágás, töredék: a hívott visszakérdez, félbeszakít („Tessék?”, „De hát én nem is utaltam!”), a hívónak
   reagálnia, terelnie kell. Félbehagyott mondat a soron belül „–” jellel; a turnstruktúra változatlan (R/U váltakozik).
4. Szerephez illő regiszter: bank/hatóság (S01–S05, S11–S14, N01–N02, N04, N12–N13) nyugodt, szakmai, magabiztos;
   rokon/ismerős/nyeremény/befektetés (S06–S08, N03, N09–N10) közvetlen, érzelmes vagy hétköznapi. A tervsor `style`
   oszlopa az ÁLDOZAT stílusa (hadaró, bizonytalan, ideges, gyanakvó…).
5. Szókincs-változatosság: a kulcsfogalmak minden hívásban más szóval („biztonsági számla” → védett / ideiglenes /
   elkülönített letéti / technikai / zárolt számla; „AnyDesk” → távsegítő / támogatói / „biztonsági modul”). Egy
   köteg 20 csalásában ugyanaz a kulcskifejezés legfeljebb 3×.
6. Élő, nem tankönyvi utasítás: „nyissa meg most gyorsan az appot, és üsse be, amit diktálok” a „hajtsa végre a
   tranzakciót” helyett – a valódi hívásokban is (pl. „a csekket meg ugyanúgy befizeti, ahogy szokta”).
7. Számok, nevek: számokat betűvel (TTS miatt). Valódi bank- és márkanév nem kerül a szövegbe („a bankja”,
   „a mobilszolgáltatója”), hogy a modell ne márkanevet tanuljon, és ne legyen valódi intézmény megszemélyesítése.
8. Címkézés: a 14-es dokumentum kézikönyve szerint (REQUEST a folytató kéréseken is; SAFE_ADVICE a hamis
   megnyugtatáson is; TRUST a „nyugi, titkosítva van” típusú mondaton).

## Mérhető célok kötegenként (scripts/style_audit.py ellenőrzi) – a batch11 hiányai alapján, a batch12-től
- Töltelékszó a HÍVÓ mondataiban: ≥ 0,25 / megszólalás mindkét osztályban, a két osztály eltérése ≤ 0,1.
- PROBE: a csalások ≥ 60%-ában (melyik bank, mennyi pénz, telefon vagy gép, egyedül van-e).
- OBJECTION: a valódi hívások ≥ 40%-ában (a valódi hívó is kezeli a kételkedést: „Jogos, nézze meg az appban”).
- SAFE_ADVICE: a két osztály aránya legfeljebb 30 ponttal térhet el (csaló hamis megnyugtatása ↔ valódi figyelmeztetés).
- Nyitómondat: egyik fordulat se legyen csak az egyik osztályban gyakori (a validátor rövidítés-auditja jelzi).
- batch12 mért értékei: töltelék 0,40 / 0,43; PROBE 100% / 60%; OBJECTION 80% / 75%; SAFE_ADVICE 55% / 75%.

## Változatosság minden kötegben, a korábbiakhoz képest is (2026-11-21-től, batch13–25)
- Helyszín/szituáció: a plan_v4.csv `setting` oszlopa osztja ki (scripts/plan_settings.py), kötegenként UGYANAZZAL az
  eloszlással a csalásokra és a valódi hívásokra: otthon, autóban kihangosítva, munkahelyen/értekezletről kilépve,
  boltban-postán-piacon sorban, külföldön (roaming), idős szülő/rokon helyett intézve, tömegközlekedésen, rendelőben,
  egyéb nyilvános helyen. A helyszín a szövegben is megjelenik (rövid válasz, zaj, „két percem van”), és a DSL-fejlécbe
  `setting=` kulccsal kerül. A style_audit figyelmeztet, ha az 'otthon' > 50%.
- Élethelyzet és összeg: ne ismétlődjenek a korábbi kötegek kerek összegei és történetei (használt autó eladása
  online hirdetésen, lakáshitel-előleg, adó-visszatérítés, közműtartozás, céges utalás, albérleti kaució, örökség,
  nyaralás előtti pénzváltás). Az összegek legyenek változatosak, nem mindig kerekek (pl. tizenegyezer-hatszáz).
- Ügyfélszemélyiség: a plan `style` oszlopa (gyanakvó, türelmetlen/elfoglalt, zavarodott, udvarias-engedékeny,
  bizonytalan, technikailag jártas) – a reakciók ehhez igazodnak.
- Valódi márkanév (bank, szolgáltató, hirdetési oldal) továbbra sem kerül a szövegbe: „a bankja”, „az áramszolgáltató”,
  „egy használtautós hirdetési oldal”. Ok: a modell ne márkát tanuljon, és a szöveg ne személyesítsen meg valós céget.
- Új köteg előtt: a korábbi kötegek nyitómondatait, történeteit és összegeit nem ismételjük; a validátor
  közel-duplikátum-ellenőrzése (max koszinusz < 0,6 az ÖSSZES korábbi híváshoz) és a nyitómondat-audit ezt méri.
