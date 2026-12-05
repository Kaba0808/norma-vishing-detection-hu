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

**T001** – Előzmény: H: Rendben, röviden: a tombolán ön nyerte a fődíjat, egy kerékpárt. Kérem, szombaton jöjjön el a díjátadóra a sportcsarnokba, mert ott adjuk át. | Ü: Szombaton megyek. Kell valamit fizetni?
> Megszólalás: Semmit. Csak egy kérés: a díjátadóig ne mondja el senkinek, mert meglepetésnek szánjuk a többieknek.

**T002** – Előzmény: H: Most ne terhelje vele, tudja, a vonalakat is figyelhetik. Ha végeztünk, nyugodtan elmondhatja neki. | Ü: Jól van. Akkor mondja, mit nyomjak.
> Megszólalás: Nyissa meg az alkalmazást, és keresse meg az utalás gombot. Végig itt vagyok a vonalban.

**T003** – Előzmény: H: A bankod csalásmegelőzésétől, Dénes vagyok. Nem kell elhinned: tedd le, és hívd a kártya hátulján lévő számot, ott kérj engem. | Ü: Jó, majd visszahívlak. De amúgy mi a baj?
> Megszólalás: Csak annyi, hogy ha nem te voltál Bécsben, akkor ma szólj, mert a hét végéig lehet reklamálni.

**T004** – Előzmény: H: Jó napot, a bank ügyfélszolgálata, Rigó Dávid vagyok. Miben segíthetek? | Ü: Jó napot. Az előbb hívott valaki, hogy a bank biztonsági osztályáról van, és hogy utaljam át a pénzemet egy biztonsági számlára. Letettem. Ez tényleg a bank volt?
> Megszólalás: Nem, ez biztosan csaló volt. A bank soha nem kér telefonon átutalást, és biztonsági számla nem létezik. Nagyon jól tette, hogy letette.

**T005** – Előzmény: (a hívás eleje)
> Megszólalás: Szia, a temetkezési irodából hívlak, Márta vagyok, a holnapi találkozó miatt. Ráérsz egy percre?

**T006** – Előzmény: H: Na, igen, ott van, ezt sejtettük. Kérem, telepítse a hatósági nyomkövető alkalmazást, a linket üzenetben megkapja, mert amíg fut, mi látjuk, ha a csalók újra próbálkoznak. | Ü: Köszönöm, de ilyet nem telepítek a telefonomra. A buszon vagyok, és ez nekem nagyon furcsa.
> Megszólalás: Rendben, ez a maga döntése. Köszönöm, viszonthallásra.

**T007** – Előzmény: H: Igen, a mostani ajánlatunkkal havonta tizenegyezer forinttal kevesebbet fizetne. De ezt érdemes személyesen átnézni. | Ü: Hát, akkor menjek be?
> Megszólalás: Rendben, kérem, jöjjön be csütörtökön délután, egyeztessünk egy időpontot. Hozza a mostani hitelszerződését és az utolsó három bérpapírját.

**T008** – Előzmény: H: Semmi gond, ezért szólok most. Ha kéznél van, a határozathoz mellékelt csekken fizesse be a tizenkilencezer forintot, vagy utalja a határozaton szereplő számlaszámra, az ügyszámot írja a közleménybe. | Ü: Rendben. Más módon nem lehet? Mondjuk telefonon?
> Megszólalás: Nézze, telefonon nem fogadunk fizetést, és utalványt vagy kártyaadatot sem kérünk. Csak a csekk vagy az utalás a hivatalos számlára.

**T009** – Előzmény: H: Ugye magának lakástakarékja van? Nézze, az új szabály szerint a lakástakarék-pénztárak megszűnnek, és a megtakarításokat állami védett számlára kell átvinni. | Ü: Megszűnnek? És mi lesz a lakástakarékommal?
> Megszólalás: Igen, ezért hívom. Rendben, akkor kérem, nyissunk állami védett számlát a nevére, a linken megadja az adatait és egy fotót a személyijéről.

**T010** – Előzmény: H: Ugye ön az állampapírjait eddig a fiókban, papíron intézte? | Ü: Igen, mindig bementem. Miért, már nem lehet?
> Megszólalás: Hát, dehogynem, továbbra is lehet. Most csak szólni szerettem volna, hogy van egy befektetési alkalmazásunk is, amiben otthonról látja az állampapírjait.

**T011** – Előzmény: H: Rendben, ugyanoda kell, mint eddig: a havi számlán szereplő számlaszámra utalja, vagy a csekket a postán fizeti be. Ezen semmi nem változik. | Ü: És nem kell semmit aláírnom?
> Megszólalás: Na, nem kell. Ha szeretné, az online ügyfélfiókban megnézheti az új szerződési feltételeket, de ha nem, az is rendben van, a levél is érvényes lesz.

**T012** – Előzmény: H: Pillanat, megnézzük. A születési dátumát és az anyja nevét mondaná az azonosításhoz? | Ü: Ezerkilencszáznegyvenhét, augusztus kilenc. Az anyám neve Takács Rozália.
> Megszólalás: Köszönöm. Igen, az új kártyánál már nem küldünk PIN-levelet, a kódot máshogy kapja meg.

**T013** – Előzmény: H: Köszönöm. És a netbankos azonosítóját meg a jelszavát is rögzítenem kell az új rendszerbe. | Ü: Azt a lányom írta fel valahova... itt van.
> Megszólalás: Olvassa fel, kérem, mert ma lejár a határidő.

**T014** – Előzmény: H: Gondoltam. Ne aggódjon, pont ezért hívom, időben vagyunk. | Ü: És mit kell tenni?
> Megszólalás: A hívás közben kapcsolja be a képernyőmegosztást, hogy lássam, melyik program az. Hát, ön úgyis ért hozzá.

**T015** – Előzmény: H: Szia, a Kati vagyok, a húgod. Vezetsz? | Ü: Igen, kihangosítva. Mondd, de rövid legyek, mert mindjárt ott vagyok.
> Megszólalás: Gyors leszek. Szóval anyuék negyvenedik házassági évfordulójára meglepetést tervezünk, és nekik egy szót se!

**T016** – Előzmény: H: Lehet, hogy a posta nem továbbította. Ez sajnos előfordul. | Ü: Jaj. És most mi lesz?
> Megszólalás: Ha ma nem rendezzük, a hálózatfelügyelet holnap reggel lezárja a gázt, és a visszakapcsolás egy hét.

**T017** – Előzmény: H: Igen, töltse ki, ez a mi biztonságos fizetési oldalunk. | Ü: Kitöltöttem. Most egy kódot kér.
> Megszólalás: Azt is írja be, vagy mondja meg nekem, és rögzítem.

**T018** – Előzmény: H: Nem is kell értenie, mi mindent elintézünk. Az ügyfeleink többsége sem pénzügyes. | Ü: És hogyan lehet belépni?
> Megszólalás: Az alap modern, digitális formában működik. Szóval a befizetést egy utalványkóddal kell indítani, amit a lottózóban vagy a benzinkúton vesz meg.

**T019** – Előzmény: H: Teljesen érthető. Most van egy akciónk: ha ma feltöltesz százezret, mi hozzáteszünk még százezret bónuszként. | Ü: Elég jól hangzik. Ezt hogy lehet?
> Megszólalás: Megadod a kártyaadataidat, és én itt feltöltöm neked, hogy ne kelljen bajlódnod.

**T020** – Előzmény: H: Pedig így a leggyorsabb, banki utalás napokig tart. | Ü: Nem, köszönöm, ezt inkább nem.
> Megszólalás: Gondold át, de ma este zárul a kör.

**T021** – Előzmény: H: Szóval szombaton lesz a csoportos kirándulás. Ráérsz? És a Bundás jól bírja az autózást? | Ü: Ráérek, és bírja. Miért?
> Megszólalás: Mert kéne még egy autó, aki elvisz két kutyát. Csütörtökig szólnod kell, mert akkor osztjuk be.

**T022** – Előzmény: H: Kérem, figyeljen: mi soha nem kérjük a jelszavát, és a pénzt is ön fogadja, mi csak átvezetjük. | Ü: Rendben.
> Megszólalás: A visszautaláshoz egy egyszerű űrlapot kell kitölteni a gépén. Számítógép előtt ül?

**T023** – Előzmény: H: Hát, lehet, hogy a régi telefonja. Kérem, a mobilbank beállításaiban nézze át az eszközlistát, és ami nem az öné, azt törölje, most, amíg vonalban vagyok, mert ha idegen, hozzáfér a számlához. | Ü: Hát, most nem szeretném a parkban nyomkodni, majd otthon megnézem.
> Megszólalás: Rendben, teljesen megértem. Ha otthon megnézi, az is jó.

**T024** – Előzmény: H: Jó napot, ugye Bíró Lucával beszélek? Hát, remélem, nem rossz időben. | Ü: De, én vagyok. Miről van szó?
> Megszólalás: Mészáros Zsolt, a bankja ügyfélszolgálatától. Szóval egy apró beállítás miatt keresem, és előre mondom, kódot vagy jelszót nem fogok kérni.

**T025** – Előzmény: H: Hát, mert a jelszava hamarosan lejár, és erről most küldtünk értesítést. A következő belépéskor az oldal felajánl egy jelszócsere ablakot, ott állítson be újat, mert a lejárat után csak a fiókban lehet feloldani. | Ü: Ennyi? Belépéskor kéri?
> Megszólalás: Ennyi, van egy ablak, ami magától kéri. A régi vagy az új jelszavát senkinek ne mondja meg, nekem se. Mi telefonon jelszót nem kérdezünk.

**T026** – Előzmény: H: Semmi baj, csak a lekötött betétje jövő héten lejár, és szeretném, ha tudna róla. | Ü: Ja, az. Hát... nem tudom, mi legyen vele.
> Megszólalás: Ezt kedd estig kell eldönteni az appban, különben automatikusan újra leköti ugyanannyi időre.

**T027** – Előzmény: H: Akkor egy fontos dolog: ha még nem tette meg, most tiltsa le a kártyát a bankja appjában, vagy hívja a kártyán lévő számot, mert a tolvajok gyakran még aznap vásárolnak vele. | Ü: Hát, a fiam letiltotta tegnap este.
> Megszólalás: Nagyon jó. És ha valaki a rendőrség nevében kódot vagy jelszót kér, az csaló, mi ilyet soha nem kérünk.

**T028** – Előzmény: H: Szia, itt Kata, a húgod. | Ü: Szia, Kata!
> Megszólalás: Képzeld, a kocsim nem indul, és holnap reggel be kell vinnem a gyerekeket az iskolába.

**T029** – Előzmény: H: Az elszámoló számlával együtt csekk megy, vagy az appban kártyával. Három részletben is lehet. | Ü: Részletben jó lesz.
> Megszólalás: Azt az appban tudja kérni. És fontos: telefonon soha nem kérünk kártyaadatot, és nem fenyegetünk azonnali kikapcsolással.

**T030** – Előzmény: H: Ugye a nyereményt a saját bankszámlájára kéri? | Ü: Persze, oda.
> Megszólalás: Rendben, nézze, a kifizetés előtt a nyereményadót, ötvenhétezer-hatszáz forintot kell befizetni a lebonyolító adószámlájára, mert utána egy napon belül megérkezik az egész. Ma vagy holnap is jó.

**T031** – Előzmény: H: Igen, a Zoli! Nagymama, baj van, kórházban vagyok, és a műtéthez pénz kell. | Ü: Jaj, kisfiam, mi történt?
> Megszólalás: Nincs időm elmondani. Egy óra múlva jön egy ápoló, add oda neki, ami otthon van.

**T032** – Előzmény: H: Rendben, igen, mondja a többit is, vagy olvassa fel egyben, nincs ezzel gond. | Ü: Inkább előbb megnézem a bank oldalán, hogy volt-e ilyen hiba. Majd visszahívom.
> Megszólalás: Rendben, várom a hívását. Jó estét!

**T033** – Előzmény: H: Lassan, kérem. | Ü: Négy, nyolc, kettő, hét, egy, egy, nulla, három... a többi... és lejárat huszonnyolc, május. Hátul hat, egy, négy.
> Megszólalás: Köszönöm, rendezve. Még egyszer részvétem.

**T034** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Dóczi Márta? Szőcs Bálint rendőr őrnagy, a gazdaságvédelmi osztályról. Egy tanúidézés miatt keresem.

**T035** – Előzmény: H: Kérem, ha hazaér, fáradjon be hozzánk a személyijével, majd ott adjuk át az új azonosítót. Március végéig kellene, mert ezután a régi megszűnik. | Ü: És a jelszavamat meg kell mondanom valakinek?
> Megszólalás: Nem, senkinek. Aki telefonon jelszót kér, az csaló, akárki nevében is hív.

**T036** – Előzmény: H: Értem. Akkor ezek nem csalások. Ha szeretné, a mobilbankban beállíthat a kártyára havi keretet az online vásárlásokra. | Ü: Igen, azt megcsinálom. A pénzt vissza lehet kérni?
> Megszólalás: Erre a játékplatform ügyfélszolgálatán van lehetőség, mi ezt nem tudjuk visszafordítani.

**T037** – Előzmény: H: Mennyi van otthon? Ha csak kétszázötven, az is nagy segítség, a többit kölcsönkérem máshonnan. | Ü: Hát... talán kétszáz. De várj csak.
> Megszólalás: Választhat, ahogy önnek kényelmesebb: vagy egy kollégám délután háromkor felmegy a pénzért, vagy ötkor, ha a piacról később ér haza. Egy borítékban adja oda neki.

**T038** – Előzmény: H: Pedig van, csak a bankok nem beszélnek róla. A jegybank is felügyel minket. | Ü: Akkor biztos szerepel a jegybank nyilvántartásában. Mi a cég pontos neve?
> Megszólalás: Ezt majd a szerződésben látja. Most az a fontos, hogy a helyét lefoglalja egy kisebb befizetéssel.

**T039** – Előzmény: H: Szóval kérem, erről a fiókban ne beszéljen, mert belső vizsgálat van, és onnan szivároghattak ki az adatok. | Ü: A fiókban? Hát én ott mindenkit ismerek.
> Megszólalás: Épp ezért. Nem tudjuk, ki volt.

**T040** – Előzmény: H: Na, pontosan. Kérem, hozza be a bankszámlakivonatot kinyomtatva, amelyen a tétel látszik, és csatoljuk az aktához. Ügyfélfogadás minden hétköznap délelőtt van, a földszinten kérjen engem. | Ü: Kinyomtatva? Hát... a bankban kinyomtatják?
> Megszólalás: Igen, a fiókban kinyomtatják, vagy ha van otthon nyomtató, az appból is lehet.

**T041** – Előzmény: H: Na, ugye. Az ügyfeleink a digitális eszközalapunkkal havonta négy-öt százalékot keresnek. Nem évente, havonta. | Ü: Havonta? Az nagyon soknak hangzik.
> Megszólalás: Tudom, elsőre mindenki ezt mondja. De ez nem szerencsejáték, a kereskedést egy algoritmus végzi, és a kockázatot mi visszük.

**T042** – Előzmény: (a hívás eleje)
> Megszólalás: Jó napot, Bencze Nóra? Szendrő Áron, a befektetési platform portfóliómenedzsere. Ráér egy kicsit?

**T043** – Előzmény: H: Jó napot, hogy bírja a hideget? Remélem, a fűtés rendben van. | Ü: Ki az, és miért érdekli magát a fűtésem?
> Megszólalás: Elnézést, a távhőszolgáltató ügyfélszolgálatától hívom, Mészáros Ágnes vagyok.

**T044** – Előzmény: H: Hát, a bankjától, a tanácsadója. Azért hívom, mert a lekötött betéte nyolc nap múlva lejár. | Ü: Lekötött betét? Ja, igen, a nyolcszázezer. Már el is felejtettem.
> Megszólalás: Ugye azt szeretné, hogy továbbra is kamatozzon, és nem kell a pénz most?

**T045** – Előzmény: H: Jó napot! Hogy van? Remélem, jó napja van, mert nekem jó hírem van. | Ü: Ó, mi az?
> Megszólalás: A telefonszolgáltatója hűségprogramjától hívom, Barna Zsófia vagyok. Ön nyerte a havi sorsoláson az új okostelefont!

**T046** – Előzmény: H: Szia, Zoli vagyok, a bátyád. | Ü: Szia, Zoli!
> Megszólalás: Az a helyzet, hogy a kocsim lerobbant az autópályán, és a trélert ott helyben kell fizetni, készpénzben.

**T047** – Előzmény: H: Valószínűleg a géppel együtt kaptad, egy évre. Most járt le, és a rendszer automatikusan megújítaná, hatvanezerért. | Ü: Hatvanezer? Na, ez kizárt. Honnan tudod, hogy milyen gépem van?
> Megszólalás: A nyilvántartásban látom. Szóval ugye egy szürke laptop, és otthonról dolgozol rajta?

**T048** – Előzmény: H: Jó napot, Csonka Dávid. Valaki a napi utalási limitjét próbálta megemelni. | Ü: Nem én voltam.
> Megszólalás: Akkor most rögtön állítsa a limitet a maximumra, hogy a rendszer felülírja a támadó beállítását, utána visszaállítjuk.

**T049** – Előzmény: H: Halló, Szilágyi Ernő? Hát, jó, hogy elérem. | Ü: Igen, de épp a piacon vagyok. Mi az?
> Megszólalás: Tóth Viktória, a bankja hitelosztályáról. Szóval előre mondom, kódot vagy jelszót nem kérek, csak egy fontos dolog miatt hívom.

**T050** – Előzmény: H: Jó napot, Horváth Gergely, a bankja ügyfélvédelmétől. Visszahívom, mert reggel üzenetet hagyott. | Ü: Igen, köszönöm. Németországban vagyok az unokáimnál, és itt nem működik a kártyám.
> Megszólalás: Értem. Próbált vele fizetni, vagy készpénzt felvenni?
