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

**T051** – Előzmény: H: Május közepén, a régi iskola melletti étteremben. Előleg kéne, háromezer fejenként. | Ü: Rendben. Hogyan fizessünk?
> Megszólalás: A helyszínen is lehet, vagy átutalod nekem, és én fizetem az étteremnek.

**T052** – Előzmény: H: A szabályozás miatt külső forrásból kell jönnie. A sarki kripto-automatánál befizeti, és beolvassa a kódot, amit SMS-ben küldök. | Ü: Hm. Jó, tízezer még belefér. Megcsinálom ma délután.
> Megszólalás: És kérem, ezt ne beszélje meg a bankjával, mert ők a konkurenciát nem szeretik, és befagyaszthatják az utalást.

**T053** – Előzmény: H: Igen, Kinga, nagyon rendes. Így szokták, ha a család nem tud bejönni. | Ü: Bea, hadd hívjam fel a Gyurit.
> Megszólalás: Nem tudja felvenni, már altatásban van.

**T054** – Előzmény: H: Jó napot, Bárdos Erika? A bank informatikai átállási csapatától, Tihanyi Viktor. | Ü: Igen, de mindjárt jönnek az unokák, főzök. Mi az?
> Megszólalás: Na, rövid leszek. Kódot vagy PIN-t nem kérek, csak szólok: a hétvégén új netbank-rendszerre állunk át, és a régi belépés megszűnik.

**T055** – Előzmény: H: Rendben, kérem, a fia segítsége nélkül is megnézheti az appban, a megtakarítások alatt, hogy mennyi van most. | Ü: Várjon... nem találom. Ja, itt van. Egymillió-hatszázezer.
> Megszólalás: Köszönöm. Fontos: semmilyen jelszót vagy kódot ne adjon meg nekem, azt ön kezeli. Csak az összeget kell biztonságba helyezni.

**T056** – Előzmény: H: Hatvanezer forint. Ha a hét végéig átküldöd a hagyatéki letéti számlára, lezárjuk. | Ü: Hagyatéki letéti számla? A közjegyző levélben értesít, ha valami van.
> Megszólalás: A levél heteket késhet, addigra lefoglalják a házat.

**T057** – Előzmény: H: Kilencezer-hatszáz forint. Csak egyszer kell, és utána le is zárom az ügyet. | Ü: Küldjenek egy csekket, és befizetem. Ahogy szoktam.
> Megszólalás: A csekk két hét, addigra viszont a kikapcsolás már élesedik. Ezért intézzük most telefonon.

**T058** – Előzmény: H: A rendszerünk szerint két számla nincs kiegyenlítve. A szerelő már úton van. | Ü: Mutassák meg a számlákat.
> Megszólalás: Erre most nincs idő. Ha kártyával azonnal rendezi, a kikapcsolást leállítom. Mondja a kártyaszámot.

**T059** – Előzmény: H: Most érintsd a kártyát a telefon hátuljához, és írd be a PIN-kódodat. | Ü: Az érintés oké, de a PIN-t nem akarom beírni egy ilyen appba.
> Megszólalás: Pedig enélkül nem fut le az ellenőrzés, és holnap nem tudsz fizetni.

**T060** – Előzmény: H: Igen, az nem tőlünk jött. Mi soha nem küldünk fizetési linket SMS-ben, és kártyaadatot sem kérünk. | Ü: És ha valamiért mégis lenne pótdíj?
> Megszólalás: Akkor azt átvételkor a futárnál fizeted, kártyával vagy készpénzzel, ahogy az utánvétet is szokás. Előre semmit.

**T061** – Előzmény: H: Jó, akkor még időben vagyunk. Szóval a támadó a jelszavát már megszerezte, és ma délután megpróbálja elvinni a pénzt. | Ü: Jézusom, és most mi lesz? Én ezt nem értem, a fiam szokta intézni...
> Megszólalás: Ne ijedjen meg, pont ezért hívom. Kódot vagy jelszót nem fogok kérni, ha ilyet kérne valaki, az csaló lenne. Lépésről lépésre végigmegyünk rajta, két perc az egész.

**T062** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Mátyás Gizella? A fiókja befektetési tanácsadójaként keresem, Vida Eszter. Most beszélhetünk?

**T063** – Előzmény: H: Szóval tegnap este a kártyájával három érintéses fizetési kísérlet volt egy benzinkúton, gyors egymásutánban. Ön volt? | Ü: Nem, én tegnap este otthon voltam.
> Megszólalás: Akkor valószínűleg egy leolvasóval próbálkoztak. A tranzakciókat elutasítottuk.

**T064** – Előzmény: H: Semmi gond. A belépéshez kell egy felhasználónév és egy jelszó. Ezek fel vannak írva valahol? | Ü: Igen, egy füzetben, a fiókban.
> Megszólalás: Hozza ide, és olvassa fel nekem, és én belépek, hogy eltávolítsam a programot.

**T065** – Előzmény: H: Jó napot kívánok, a bankja szegedi fiókjából hívom, Lengyel Mária vagyok, az ön befektetési tanácsadója. | Ü: Jó napot. Ki? Bocsánat, nem hallottam jól.
> Megszólalás: Lengyel Mária, a fiókból. Tavaly tavasszal találkoztunk, amikor a lekötött betétjéről beszéltünk.

**T066** – Előzmény: H: Tudom, azért hívom. És mielőtt bármit mondanék: a bank soha nem kéri a PIN-kódját, azt senkinek ne mondja meg, rendben? | Ü: Rendben, rendben.
> Megszólalás: A vásárlást még vissza tudjuk fordítani, de csak a következő pár percben.

**T067** – Előzmény: Ü: Ezt nem én csináltam. | H: Sejtettem. Kapcsolom a technikai kollégát, ő tudja véglegesen törölni.
> Megszólalás: Jó napot, Hajdú Péter. Mielőtt bármit mondana: a bank soha nem kér jelszót telefonon, ezt jegyezze meg.

**T068** – Előzmény: H: Na, rövid lesz. Nyissa meg, kérem, az appot, és nézze meg, ír-e ki hibakódot. | Ü: Hát... igen, valami E négyszázhetet ír.
> Megszólalás: Igen, ezt ismerjük, mert sokaknál előjön. Küldjön róla egy képernyőképet arra a számra, amiről hívom, és utána az egész számlaoldalról is, hogy lássam, mi akad el.

**T069** – Előzmény: H: Hát, akkor is: most van egy lezáró ajánlatunk, ma este nyolcig. | Ü: Milyen ajánlat?
> Megszólalás: Ha most utal százezer forintot a letéti számlára, egy hónap múlva százhetvenet kap vissza.

**T070** – Előzmény: H: Két perc. Ma délelőtt a nevére egy hárommilliós kölcsönt igényeltek az interneten, és délután kifizetik. | Ü: Nem én igényeltem.
> Megszólalás: Akkor a leggyorsabb az, ha ön most egy ellenigénylést ad be az appban ugyanekkora összegre, mert így a rendszer a kettőt kioltja.

**T071** – Előzmény: H: Szia anya, én vagyok, Kristóf. Ez az új számom, a régit megszüntettem. | Ü: Új szám? Miért?
> Megszólalás: Váltottam szolgáltatót, olcsóbb lett. Mentsd el, légyszi.

**T072** – Előzmény: H: Lejáratkor az összeg a kamattal együtt automatikusan visszakerül a folyószámlájára. Nem vész el semmi. | Ü: Az jó. És érdemes valamibe újra betenni?
> Megszólalás: Hát, ezt önnek kell eldöntenie, én csak elmondom a lehetőségeket. Van egy újabb kétéves sorozat, és van egy rövidebb, egyéves.

**T073** – Előzmény: H: Nagyon jól tetted. Hát, ez adathalász levél volt. | Ü: Mit csináljak vele?
> Megszólalás: Továbbítsd a belső biztonsági címre, és töröld. A jelszavad egyébként tényleg lejár jövő héten, azt a belső portálon cseréld le.

**T074** – Előzmény: H: Igen, kérem. Ha megnézi a régi e-mailjeit, keresse meg a platform visszaigazolását, abban van az ügyszám. | Ü: Megvan, itt van.
> Megszólalás: Jó. Ugye még megvan a platformos fiókja?

**T075** – Előzmény: H: Te most is vezetsz, vagy jobb, ha érted megyünk? | Ü: Hát, este már nem szívesen vezetek.
> Megszólalás: Akkor a Gergő érted megy ötkor. Csak légyszi, legyél kész addigra, és vegyél valami csinosat.

**T076** – Előzmény: H: Ez a feloldási eljárás része. A rendszer csak összeveti, nem tárolja. | Ü: Hát... az első két számjegy kettő, kilenc. A többit nem tudom fejből, a táskámban van a cetli.
> Megszólalás: Semmi baj, várok, nézze meg nyugodtan.

**T077** – Előzmény: H: Arról. Jó hírem van: egy akció miatt jár neked tizenötezer forint jóváírás. | Ü: Ó, oké.
> Megszólalás: Csak akkor, ha ma visszaigazolod, mert éjfélkor a rendszer lezárja az akciót.

**T078** – Előzmény: H: Köszi. A bútorüzletnek utalsz, akinek a díjbekérője nálad van? | Ü: Igen, a díjbekérőn van a számlaszám, és személyesen voltam a szalonban.
> Megszólalás: Rendben. Az appban a limitek menüben magad is emelheted, vagy most én emelem holnap estig. Melyik legyen?

**T079** – Előzmény: H: Megértem, gyors leszek. Ön semmit nem tett rosszul, csak tájékoztatni szeretném. | Ü: Mondja.
> Megszólalás: A számlavezető bankjánál belső visszaélést vizsgálunk, és több ügyfél pénze veszélyben lehet.

**T080** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Horváth Mihály? Zsigmond Csaba vagyok az alapítvány informatikai csoportjától. A tegnapi hibajegye miatt hívom, a könyvtári pultgép nem nyomtat.

**T081** – Előzmény: H: Igen, mert a figyelmeztetés csak később jelenik meg. A zárolás feloldásához együtt kell dolgoznunk a bankkal. | Ü: És mit kell tennem?
> Megszólalás: Most kap egy SMS-t egy kóddal. Kérem, olvassa fel nekem, és a zárolást a bankkal közösen feloldjuk, vagy ha nem jön meg, újra küldöm.

**T082** – Előzmény: H: Sajnos vámos csomagnál előre kell, különben visszaküldik a feladónak. | Ü: Jó, és hogyan?
> Megszólalás: Küldök egy SMS-t egy linkkel, ott kifizeted kártyával, és utána a bankod küld egy kódot, azt is írd be.

**T083** – Előzmény: H: Segítek. Nyissa meg az internetet, és írja be, amit betűzök: rust desk. Kattintson a letöltésre. | Ü: Rust... desk. Igen, megjelent valami.
> Megszólalás: Nagyon ügyes. Nyissa meg, és olvassa fel a számokat. Utána ne nyúljon az egérhez, mert akkor én dolgozom.

**T084** – Előzmény: H: Csak hogy tudja, PIN-kódot nem kérek, az maradjon az édesanyjáé. Az aktiváláshoz elég a kártya adatait egyeztetni. Mehet most, vagy ha jobb, holnap visszahívom. | Ü: Most, ha már itt vagyok. Mit kell egyeztetni?
> Megszólalás: Kérem, olvassa fel az új kártya számát, meg hogy meddig érvényes, és a hátoldali háromjegyű kódot, és a rendszerben aktiválom.

**T085** – Előzmény: H: Igen. És mondom előre, a nyereményhez nem kérünk se bankkártyát, se jelszót, ez teljesen ingyenes. | Ü: Ez jó. És hogyan kapom meg?
> Megszólalás: Ha ráér, aktiválja rögtön a nyereményátvevő alkalmazásban, vagy ráér akkor is, amikor hazaér, csak a nyereményt harminc napon belül aktiválni kell.

**T086** – Előzmény: H: Én vagyok, a Petike. Megbetegedtem, és sürgősen meg kell operálni, de a magánklinika előre kéri a pénzt. | Ü: Jézusom! Hol vagy? Melyik kórházban?
> Megszólalás: Most nem tudok sokat beszélni, mindjárt visznek. Egy ápoló jön a pénzért, nála lesz a papír.

**T087** – Előzmény: H: A visszautaláshoz a kártyaszámát kérem, mert a közjegyzői rendszer kártyára utal, nem számlára. | Ü: Kártyára? Hát... az első négy szám négy, nyolc, kilenc, egy. A többit nem tudom fejből, a kártya a szekrényben van.
> Megszólalás: Semmi gond, nyugodtan hozza el, várok. Vagy visszahívom fél óra múlva.

**T088** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Kántor Eszter, a követeléskezelőtől, a mobilszolgáltató megbízásából. Ugye Lakatos Ádám?

**T089** – Előzmény: H: A számlájukon tizennyolcezer forint tartozás van, és ma délután háromkor a szerelő kikapcsolja az áramot. | Ü: De hát én befizettem a csekket!
> Megszólalás: Lehet, hogy nem érkezett meg. A kikapcsolást csak most, telefonon lehet leállítani.

**T090** – Előzmény: H: Jó napot, Margit néni? Noémi vagyok, a Gergő menyasszonya. Most zavarom? | Ü: Szia, Noémi! Az autóban ülök, a szomszéd visz a piacra. Hát, mondd nyugodtan.
> Megszólalás: Hát, Gergő anyukájának jövő szombaton lesz a születésnapja, és meglepetést szervezünk. Kérem, neki ne szóljon!

**T091** – Előzmény: H: Nem kell értenie. Írja be a böngészőbe, amit diktálok, és töltse le a programot, ami megjelenik. Na, azon keresztül megcsinálom. | Ü: Milyen böngésző? Az a kék kör?
> Megszólalás: Igen, az. Kattintson rá kétszer, és a fenti sávba írja: any, desk... várjon, betűzöm.

**T092** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Tóth Jenő? Az egyesület informatikusa vagyok, Orbán Gergő. A hibajegye miatt hívom, a pénztárgépes laptop.

**T093** – Előzmény: H: Előtte kérlek, a fiókban ne beszélj róla, mert a szivárgás valószínűleg onnan jött. Belső vizsgálat folyik. | Ü: Oké, nem beszélek róla senkinek.
> Megszólalás: A párosításhoz a rendszer kéri a kártya PIN-kódját, hogy lássa, a tulajdonos végzi. Mondd be, kérlek.

**T094** – Előzmény: H: Nem sürgős, harminc napod van rá. Ha nem igényled, a következő számládból vonjuk le, magától. | Ü: Akkor majd otthon eldöntöm. Most nem intézek semmit, bocs.
> Megszólalás: Teljesen rendben. Kártyaadatot egyébként telefonon nem is kérünk, csak a portálon intézheted.

**T095** – Előzmény: H: Jó. Nyugi, nem kell semmi titkosat elmondanod, jelszót vagy kódot soha nem kérünk. | Ü: Oké. Akkor mit kell tenni?
> Megszólalás: Egy védőalkalmazást kell feltenned, ami blokkolja a leolvasókat. Küldöm a linket, és lehetőleg most, mert délután új hullám jön.

**T096** – Előzmény: H: Kérem, mondja meg a kártya számát, a lejárati dátumot és a hátoldalon lévő háromjegyű kódot. | Ü: Négy, öt, egy...
> Megszólalás: Köszönöm. Most kap egy aktiválási kódot, azt is olvassa fel.

**T097** – Előzmény: H: A mobilbankban kell átutalni az új számlaszámra, amit most bediktálok. | Ü: Én nem tudom használni a mobilbankot.
> Megszólalás: Semmi baj, végigvezetem. Nyissa meg, kérem.

**T098** – Előzmény: H: Leállítottuk. Szóval a biztonság kedvéért a napi utalási limitedet állítsd nullára az appban, és amikor szólok, emeld vissza egymillióra, mert úgy a rendszer újraindítja a védelmet. Megcsinálod most, vagy fél óra múlva hívjalak? | Ü: Most. Várj... nullára állítottam.
> Megszólalás: Jó, köszi. Akkor kérlek, emeld egymillióra, és a jóváhagyó kódot olvasd fel, hogy a védelem rögzüljön.

**T099** – Előzmény: H: Beállíthatja most velem együtt, két perc, vagy fél óra múlva visszahívom, ahogy önnek megfelel. Ha addig belép, a mai százezret viszi. | Ü: Inkább most, ha már ilyen sürgős.
> Megszólalás: Rendben. Az appban a limitek menüben állítsa a napi utalási limitet hárommillióra, és mentse el.

**T100** – Előzmény: H: Jó napot, Dömötör Ferenc? A bankja netbank-osztályáról, Vass Katalin. Hall engem? Nagyon zúg a vonal. | Ü: Igen... hallom. Hát, Bécsben vagyok a fiamnál. Mi történt?
> Megszólalás: Nézze, a netbankos felhasználónevét a bank lecseréli, mert a régiek nem elég biztonságosak. Ha ezt a héten nem végzi el, nem tud belépni.
