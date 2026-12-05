# Címkézési feladat – telefonhívások hívói megszólalásai

Egy kutatási projekt (telefonos csalások felismerése) számára kérlek, címkézd fel az alábbi 50 megszólalást.
Minden tétel EGY megszólalás, amelyet a „távoli fél” mond: az a személy, aki a telefon túloldalán beszél
(lehet bármilyen hívó: bank, hatóság, cég, ismerős stb.). Az „Előzmény” a közvetlenül előtte elhangzott két
megszólalás (H = távoli fél, Ü = ügyfél); csak a kontextus megértéséhez van, azt NEM kell címkézni.
Nem tudod, és nem is kell eldöntened, hogy a hívás csalás-e: csak azt jelöld, ami a megszólalásban ténylegesen elhangzik.

## 1. Taktika-címkék (egy megszólaláshoz több is tartozhat, vagy egy sem)
- AUTH – a hívó intézményre vagy tekintélyre hivatkozik: bemutatkozik bankként, rendőrségként, hatóságként, cégként, beosztással, azonosítóval.
- THREAT – problémát, veszélyt vagy kellemetlen következményt említ: illetéktelen tranzakció, veszélyben a pénz, eljárás, letiltás, baj történt.
- URGENCY – sürget, időnyomást kelt: most azonnal, ma, percek kérdése, határidő.
- ISOLATION – titoktartást vagy elszigetelést kér: ne szóljon senkinek, ne tegye le, ne menjen a fiókba, ne hívja a bankot.
- TRUST – bizalmat épít: ismert adatot mond vissza, ügyszámot ad, „kapcsolom a kollégát”, megnyugtató hitelesítés.
- PROBE – információt térképez fel: milyen bankja van, mennyi pénze, telefonról vagy gépről bankol, ki van otthon.
- OBJECTION – az ügyfél kételyére vagy elutasítására reagál: megnyugtat, magyaráz, érvel, nyomást fokoz.
- REQUEST – a hívó arra kéri az ügyfelet, hogy TEGYEN valamit (adjon meg adatot, utaljon, telepítsen, jöjjön be stb.). Ha REQUEST, kötelező a kéréstípus is.
- SAFE_ADVICE – biztonsági tanácsot ad: kódot / jelszót ne adjon meg senkinek, hívja vissza a hivatalos számon, a bank ilyet nem kér.

## 2. Kéréstípus (csak ha REQUEST; különben NINCS)
- TRANSFER_SAFE_ACCOUNT – Utalás ún. biztonsági / védett / ideiglenes számlára
- TRANSFER_OTHER – Utalás egyéb, a hívó által megadott számlára (illeték, letét, díj)
- REMOTE_ACCESS_APP – Távoli elérést adó app telepítése (AnyDesk, TeamViewer, RustDesk, HopToDesk, 'biztonsági szoftver', 'vírusirtó')
- INSTALL_APP_OTHER – Egyéb app / link megnyitása, 'banki alkalmazás frissítése' a hívó utasítására
- CREDENTIALS – Netbanki / mobilbanki azonosító, jelszó elkérése
- OTP_CODE – SMS-ben / appban kapott egyszer használatos kód felolvasása
- CARD_DATA – Teljes kártyaszám, lejárat, CVC elkérése
- PIN – PIN-kód elkérése
- LIMIT_CHANGE – Átutalási / kártyalimit emelése a hívó utasítására
- CASH_HANDOVER – Készpénz / értéktárgy átadása futárnak, 'ismerősnek'
- CRYPTO_OR_VOUCHER – Kriptovaluta-vásárlás, kripto-ATM, utalvány
- SCREEN_SHARE – Képernyőmegosztás, fotó küldése a tranzakcióról
- NEW_ACCOUNT_OR_LOAN – Új számla nyitása vagy hitel felvétele a hívó utasítására
- VISIT_IN_PERSON – Személyes megjelenés (fiók, kapitányság, iroda, átvétel)
- SELF_SERVICE – Önkiszolgálás hivatalos csatornán (saját app, honlap, hivatalos szám)
- PAY_KNOWN – Fizetés ismert félnek szokásos módon (utánvét, csekk, számla)
- FAVOR – Szívesség pénz nélkül (gyere el, hozz valamit, legyél otthon)

## Válasz formátuma
Pontosan ennyi sor, fejléc nélkül, pontosvesszővel tagolva, magyarázat nélkül:
`tétel;címkék;kéréstípus`
A címkéket vesszővel válaszd el (szóköz nélkül); ha nincs címke: `-`. Ha nincs kérés: `NINCS`.
Példa a formátumra (nem valódi tétel): `X000;AUTH,REQUEST;VISIT_IN_PERSON` és `X001;-;NINCS`

## Tételek

**T101** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Fehér Mihály? Lázár Ottó vagyok, a fiókja befektetési tanácsadójaként keresem. Egy rövid ügyben.

**T102** – Előzmény: H: Azt nem szabad, csak ha aláírsz. | Ü: Akkor mit tudunk csinálni?
> Megszólalás: Leadhatom a csomagautomatában a sarkon.

**T103** – Előzmény: H: Köszönöm. Szóval mennyire emelnénk a limitet? | Ü: Kétmillióra, holnapra.
> Megszólalás: Rendben. Csak hogy biztos legyek: a fiával személyesen beszélt erről, és a saját számlájára utal?

**T104** – Előzmény: H: Az app nem mindig mutatja, mert a második levonás külön tételként fut. | Ü: A bankszámlakivonaton is egy van. Szerintem itt valami nem stimmel.
> Megszólalás: Értem, hogy bizalmatlan vagy, de mi tényleg csak vissza akarjuk adni a pénzedet.

**T105** – Előzmény: H: Semmi app. Vagy kifizeted az appunkban, ha az fent van, a csomag mellett. Nyolcezer-kilencszáz forint. | Ü: És meddig van ott?
> Megszólalás: Három napig. Utána visszamegy a feladóhoz.

**T106** – Előzmény: H: Jó napot, Szarka Ilona? Vajna Benedek vagyok, a bank hitelnyilvántartási csoportjától. Ahogy jeleztem, visszahívom. | Ü: Visszahív? Én nem beszéltem magával. A takarékpénztárnál állok sorban. Miről van szó?
> Megszólalás: Nézze, a központi hitelregiszterben egy ön nevére szóló tartozás szerepel. Ugye ön nem igényelt hitelt mostanában? Ezt még a héten törölni kell, különben a jövőben nem kap hitelt.

**T107** – Előzmény: H: Jó napot, Bárány Csaba. Gyorsan mondom: a mostani piaci ablak ma este bezárul, utána a belépő ára a duplája. | Ü: Hm. És hogyan fizessem be?
> Megszólalás: A tárcájából küldje el a kriptót erre a címre, amit SMS-ben küldök. Ötvenezer forint értékben.

**T108** – Előzmény: H: A bankok között van egy közös csalásfigyelő rendszer, onnan jött a riasztás. Azt látom, hogy a hiteligénylés hárommillió forintról szól. | Ü: Értem. És mit kell tennem?
> Megszólalás: A legbiztosabb, ha ön most gyorsan felvesz egy hitelt ugyanekkora összegre nálunk, a mobilbankban. Így a hitelkerete betelik, és a csalók nem tudnak az ön nevére újat felvenni.

**T109** – Előzmény: Ü: Várj, előveszem... huszonhét március. | H: Oké, stimmel. Ezt kérlek, ne mondd el senkinek a fiókban se, mert most vizsgáljuk, ki próbálkozott.
> Megszólalás: Belső ügy, érted.

**T110** – Előzmény: H: Rendben, töröltem. A régi számlára egy helyesbítő számlát kap e-mailben. | Ü: Jó, és ha már befizettem véletlenül?
> Megszólalás: Akkor visszajár, automatikusan jóváírjuk a következő havi számlán.

**T111** – Előzmény: H: Megértem, mostanában sok a bizonytalanság. Egy külföldi bank, de európai felügyelet alatt működik. Ha szeretné, végig vonalban maradok, és lépésenként segítek. | Ü: Nem, ez nekem túl bonyolult. Inkább leteszem.
> Megszólalás: Rendben, köszönöm, hogy meghallgatott. Szép napot kívánok.

**T112** – Előzmény: H: A hűségprogram külön cégen keresztül megy. | Ü: Értem. És hogy fizessek?
> Megszólalás: Küldök egy linket, ott megadja a kártyaadatait.

**T113** – Előzmény: H: Azt fogadja el, az kell a mérőhöz. | Ü: Elfogadtam... jaj, most kér még valamit, hogy mindent láthasson.
> Megszólalás: Azt is fogadja el. És kérem, a szomszédoknak még ne mondja, mert ők később kapnak időpontot, és ne torlódjon a rendszer.

**T114** – Előzmény: H: Hát, átvennéd tőlem a szombati délelőtti műszakot? A lányom ballagása lesz. | Ü: Ööö, szombat... nem tudom, a gyerekeket akartam vinni úszni.
> Megszólalás: Megértem, ha nem megy. Csak kérdezem, szóval nem kötelező.

**T115** – Előzmény: H: Évi tizenkilencezer. Ugye kártyával vette annak idején? Ugyanaz a kártyája most is? | Ü: Nem, azóta cseréltem.
> Megszólalás: Semmi gond, akkor rögzítjük az újat. Két perc, és nem kell vezetés közben semmit nyomkodnia.

**T116** – Előzmény: H: A beállításhoz annyi kell, hogy együtt végigmenjünk a menüpontokon. | Ü: Jó, nyitom az appot.
> Megszólalás: A hívás közben nyomja meg a képernyő megosztását, így látom, hol tart, és mondom, mire kattintson.

**T117** – Előzmény: H: Halló, Kovács Edit? Ja, Juli, szia! Hát, de rég beszéltünk. | Ü: Szia, Edit! A metrón vagyok, ha megszakad, visszahívlak. Az öcsém esküvője miatt hívlak.
> Megszólalás: Ja, igen! Mikor is lesz? Júniusban, ugye?

**T118** – Előzmény: H: Szia nagyi, a Zsófi vagyok. | Ü: Szia, kincsem! Minden rendben?
> Megszólalás: Igen, csak anya kórházban van, kivették a vakbelét. Semmi baja, de pár napig bent tartják.

**T119** – Előzmény: H: Jó napot, Hollósi Gergő. A jegyzéshez egy kriptó alapú letéti tárcába kell a befizetést indítani, ez biztosítja az átláthatóságot. | Ü: Kriptó? Állami kötvény kriptón keresztül? Ez nonszensz.
> Megszólalás: Modern konstrukció. A befizetést egy automatánál indítja, a kódot én küldöm. És kérem, a bankjával ne beszélje meg, ők a konkurenciát nem szeretik.

**T120** – Előzmény: H: Szia, Bodó Gergely vagyok a bankod csalásmegelőzésétől. Az appban látod, hogy én hívlak. | Ü: Látom, szia. Hű, ez nem jó jel, ugye?
> Megszólalás: Semmi baj, megfogtuk. Ma hajnalban valaki az e-mail-címedet akarta lecserélni az ügyfélprofilodban, és ez nem a te telefonodról jött.

**T121** – Előzmény: H: Köszi. Szóval a csoportos beszedés a múlt hónapban visszautasítva jött vissza, mert a bankod megváltoztatta a számlaszámodat. | Ü: Ja, tényleg, bankot váltottam! Elfelejtettem átírni.
> Megszólalás: Semmi gond. A mostani számlát a hónap végéig az appban kártyával vagy utalással a számlán lévő számlaszámra rendezd, a csoportost pedig az új bankodnál állítsd be.

**T122** – Előzmény: H: Jó napot, Rácz Erzsébet? Hát, a bankja hitelosztályáról hívom. | Ü: Igen, de a rendelőben ülök, a váróban. Halkan beszélek.
> Megszólalás: Bárány Gábor. Szóval valaki ma délelőtt kétmillió forintos személyi kölcsönt igényelt az ön nevében.

**T123** – Előzmény: H: A bankodban egy alkalmazott a te számládról akar pénzt elvinni, már elfogtuk a társát. | Ü: Komolyan?
> Megszólalás: Ezért a pénzedet még ma át kell vinni egy rendőrségi letéti számlára, amíg lezárjuk az ügyet.

**T124** – Előzmény: H: A bankja, ahol a nyugdíja érkezik. Egy levél miatt hívom, amit visszakaptunk, mert rossz címre ment. | Ü: Rossz címre? Én nem költöztem.
> Megszólalás: Lehet, hogy elírták a házszámot. Meg tudná mondani, mi a pontos címe?

**T125** – Előzmény: H: Kedd tíz óra. A földszinti ügyfélszolgálaton kérj engem. | Ü: Felírom. Kell valamit hozni?
> Megszólalás: Mindkettőtök személyijét, és ha megvan, a borítékot, amiben a pénzt átadta.

**T126** – Előzmény: H: Hát... ott a gyógyszertárban kéne kiváltanom egy drága gyógyszert, és a kártyám nélkül nem tudok fizetni. Ma kéne, mert holnaptól nincs belőle. | Ü: És miben segíthetek?
> Megszólalás: Vennél nekem a trafikban két tízezres online utalványt? Ha lekaparod, csak a kódokat diktáld le nekem, vagy küldd el SMS-ben, ahogy neked egyszerűbb. Holnap megadom.

**T127** – Előzmény: H: A bank központi ügyfélszolgálatáról. Egy nagyobb készpénzfelvétel miatt keresem, de előbb azonosítanom kell önt. Mi a születési helye és ideje? | Ü: Nem mondom meg. Már egyszer rászedtek.
> Megszólalás: Megértem, és ez így helyes. Akkor nem kérek semmit. Csak annyit mondanék, hogy a fiókban holnapra bejelentett kétmilliós készpénzfelvételéről van szó.

**T128** – Előzmény: H: Jó napot, Bakó úr? Hogy van? | Ü: Jó, de épp indulok. Ki az?
> Megszólalás: A bankja kártyaosztályától. Sajnos rossz hír: a kártyáját egy kereskedő adatszivárgása miatt le kellett tiltanunk.

**T129** – Előzmény: H: Szia, mama! Dani vagyok. Vezetsz? | Ü: Szia, kicsim. Igen, a boltba megyek, kihangosítva. Hát, mondd gyorsan.
> Megszólalás: Jó. Figyelj, van egy titkom, de anyáéknak most még ne szólj, mert meglepetés lesz: megkérem Petra kezét.

**T130** – Előzmény: H: Halló, a követeléskezelő iroda, Vörös Ákos. Ugye a levelünk miatt hívsz? | Ü: Igen. Kaptam egy levelet, hogy tartozom a régi mobilszolgáltatómnak. Ez nekem nagyon gyanús.
> Megszólalás: Teljesen érthető. Ne telefonon fizess, és ne nekem higgy. A levélben van egy ügyszám, azzal a szolgáltatónál is ellenőrizheted.

**T131** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Borsos Kati vagyok, a lánya, Lili osztályfőnöke. Rossz időben hívom?

**T132** – Előzmény: H: Persze, mert a regisztrációnál adtad meg. A pontjaid év végén lejárnak, kilencezer forintnyi. | Ü: Kilencezer? Hát, az sok. Mit kell csinálni?
> Megszólalás: Figyelj, küldök egy kódot SMS-ben, olvasd fel, mert így jóváírom a pontokat utalványként.

**T133** – Előzmény: H: Szia, Laci bácsi, Boros Ákos vagyok, a bankod digitális segítő szolgálatától. Te vagy Lakatos László? | Ü: Én. De nem tetszik nekem, hogy tegezel.
> Megszólalás: Elnézést, a fiatalabb ügyfeleinkkel így szoktuk. Szóval a mobilbankod frissítése miatt hívlak.

**T134** – Előzmény: H: Jó napot, a bankjától keresem, Hajdú Nóra vagyok. Egy bejelentkezés miatt hívom. | Ü: Milyen bejelentkezés?
> Megszólalás: Ma hajnalban egy ismeretlen böngészőből próbáltak belépni a netbankjába, sikertelenül. Ezt csak jelezni szerettem volna.

**T135** – Előzmény: H: Egy betörőbanda ma éjjel az ön utcájában tervez akciót. Tudjuk, hogy otthon tart készpénzt. | Ü: Honnan tudják?
> Megszólalás: A megfigyelésből. A biztonsága érdekében egy kollégám elhozza a pénzt, és a kapitányság páncélszekrényében őrizzük.

**T136** – Előzmény: H: Akkor kérem, adjon meg egy szomszédot, vagy holnapra tegyük át? | Ü: Holnap délelőtt jó lenne.
> Megszólalás: Rendben, holnap kilenc és tizenkettő között viszem. Utánvétes a csomag, tizenkétezer-kilencszáz forint.

**T137** – Előzmény: H: Mert egy boltban le akarták olvasni a kártyádat érintéssel. Mondd, a kártya most is nálad van? És szoktál érintéssel fizetni? | Ü: Igen, itt van, és érintéssel fizetek, úgy egyszerűbb.
> Megszólalás: Na, akkor a kártyát most le kell zárni, és ehhez kell a PIN-kódod. Mondd meg, kérlek.

**T138** – Előzmény: H: A bankban egy alkalmazott adta ki az adatait. Ezért kell gyorsan lépnünk, mielőtt az ő kérelmét jóváhagyják. | Ü: És mit kell tennem?
> Megszólalás: Szóval ön most a mobilbankjában igényel egy ugyanakkora kölcsönt, nyolcszázezer forintot. Így az ön kérelme előbb ér be, és a csalóé elakad.

**T139** – Előzmény: H: A bankja biztonsági osztályán dolgozom. Egy gyanús utalási kísérlet miatt hívom, kétszázhuszonnyolcezer forint ment volna egy külföldi számlára. | Ü: Hát én ma nem utaltam semmit. Biztos, hogy az én számlám?
> Megszólalás: Igen. Ugye a mobilbankjával szokott belépni, és SMS-ben kap jóváhagyó kódot?

**T140** – Előzmény: H: Akkor jól sejtjük. Szóval önön múlik: lezárhatjuk a másolatot most telefonon, vagy délután bemegy a fiókba, de addig a kártya használható marad a csalóknak. | Ü: Jó, akkor most, ha már így van.
> Megszólalás: Kérem, töltsön le egy kártyaellenőrző alkalmazást, a nevét üzenetben megkapja. Utána a kártyát tartsa a telefon hátuljához, és az alkalmazás összeveti a chipet.

**T141** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, a bankja kártyabiztonsági részlegéről hívom, Pintér Dóra vagyok.

**T142** – Előzmény: H: Nem egészen, a piactér biztonságos fizetési szolgáltatásától hívom, Molnár Kitti. Szóval a vevő már kifizette, csak önnek kell fogadnia a pénzt. | Ü: Ja, az jó. Mennyit fizetett?
> Megszólalás: Harminchétezer-ötszázat. Ugye ön a mobilbankjával szokott fizetni? És milyen bankkártyája van?

**T143** – Előzmény: H: Megfáztam, egy kicsit rekedt vagyok. Figyelj, elromlott a mosógépem a koliban. | Ü: Jaj, és most mit csinálsz?
> Megszólalás: Ha hétvégén hazamegyek, hazavihetem a szennyest? Anya azt mondta, kérdezzelek meg, mert nálatok nagyobb a gép.

**T144** – Előzmény: H: Jó napot, Benkő Márton. Szóval ma éjfélkor leállítjuk a régi netbankot, és az ön fiókja még nincs átvezetve. | Ü: Ezt nem tudom én megcsinálni?
> Megszólalás: Sajnos ez szerveroldali. Mondja meg a felhasználónevét és a jelenlegi jelszavát, és átvezetem.

**T145** – Előzmény: Ü: Olyan négyszázezer. De ez a szám nem a bank hivatalos száma, azt látom a kártyán. | H: A csalásmegelőzésnek külön vonala van. És nyugi, kódot vagy jelszót nem kérek.
> Megszólalás: Szia, Halmi Réka a technikai csapatból. Az appban emeld meg a napi limitet egymillióra, hogy át tudjuk vezetni a pénzt a védett számlára.

**T146** – Előzmény: H: Most a gépe előtt ül? Látja a jobb alsó sarokban a cég támogatási ikonját? | Ü: Igen, ott van a kék ikon.
> Megszólalás: Kattintson rá, és nyomja meg a támogatás kérése gombot. Így be tudok lépni, és megnézem a beállítást.

**T147** – Előzmény: H: Kérem, olvassa fel a netbankos felhasználónevét és a jelszavát a füzetből, és ott a rendszerben összevetem. Megcsinálhatjuk most, vagy ha önnek jobb, holnap délelőtt visszahívom. | Ü: A felhasználónév... kovacsj, ötvenhárom. De a jelszót nem mondom meg, azt a fiam is mondta, hogy senkinek.
> Megszólalás: A fia jól mondta, de mi a bank vagyunk, nekünk szabad. Enélkül az egyeztetés nem fejeződik be.

**T148** – Előzmény: H: Szia, Bogi, Marci vagyok. Ez az új számom, mert a régi telefonom beázott, de tegnap írtam is róla a családi csoportba. | Ü: Marci? Szia, láttam az üzenetet. A fogorvosnál ülök. Hát, mi újság?
> Megszólalás: Figyelj, anya születésnapjára közös ajándékot vennénk, egy masszázsfotelt. Csak neki ne szólj, mert meglepetés.

**T149** – Előzmény: H: Akkor jól tettük, a pénz nem ment le. A kártya most is nálad van, ugye? Szóval végleg letiltom. | Ü: És most mi lesz?
> Megszólalás: A legjobb, ha holnap bejössz a fiókba, ott azonnal kapsz egy ideiglenes kártyát.

**T150** – Előzmény: H: Szia nagymama, én vagyok, a kedvenc unokád! | Ü: A kedvenc unokám? És mi a neve a kedvenc unokámnak?
> Megszólalás: Hát ne viccelj, nagyi, ráismersz a hangomra.
