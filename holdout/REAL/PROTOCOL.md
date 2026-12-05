# H-REAL – előzetesen rögzített protokoll (v2.2, 2026-11-23)

Ez a dokumentum az adatgyűjtés **előtt** rögzíti a H-REAL teszt szabályait. A GitHub-commit időbélyege igazolja, hogy a szabályok megelőzték a felvételek kiválasztását és a kiértékelést. A protokoll a 29-es dokumentum tervére épül, és felülírja annak eltérő pontjait.

## 1. Cél és keret

**Kérdés:** mennyire ismeri fel a **befagyasztott NORMA v1** a valódi, nyilvánosan közzétett magyar csalóhívásokat, és riaszt-e valódi, legitim hívásokon?

- **A modell nem változik:**
  - modell-kivonat `693793b5…0a4c`;
  - küszöb τ(5%) = 0,8157, τ(10%) = 0,7605;
  - a normamátrix és az előfeldolgozás változatlan.
- **Egyszeri futás:** a H-REAL-en a modell egyetlen alkalommal fut le, a pecsételés után.
- **Feltáró esettanulmány.** A minta kicsi, és a források vegyesek. Az eredményből általános magyar valós teljesítményt nem állítunk.

## 2. Kategóriák

A kategóriát a felvétel kiválasztásakor kell rögzíteni, az azonosító előtagjában.

| kód | mi ez | `kind` | azonosító-minta |
|---|---|---|---|
| **A1** | valódi csalóhívás felvétele, amelyet sajtó vagy hatóság közölt (szerkesztőségi forrás) | eredeti | `real_A1_scam_01` |
| **A2** | valódi hívásként közzétett csalóhívás ellenőrizetlen forrásból (pl. videómegosztó) | eredeti | `real_A2_scam_01` |
| **E** | eljátszott csalóhívás (oktató- vagy kampányvideó, rekonstrukció) | eljatszott | `real_E_scam_01` |
| **B** | legitim hívás (valódi vagy bemutató célú ügyintézés, tájékoztató hívás) | eredeti / eljatszott | `real_B_legit_01` |
| **T** | szó szerint közölt beszélgetésátirat (sajtó, hatóság); hang nincs, a szöveg a szintetikus hangláncon megy át | – | `real_T_scam_01`, `real_T_legit_01` |

**Kiegészítő jelzők** (`sources.csv` → `notes`):
- `torzitott` (a hang torzított);
- `sipolt` (kisípolt részek);
- `vagott` (vágott felvétel).

## 3. Befogadás és kizárás

**Befogadható:**
1. Magyar nyelvű, telefonos jellegű, kétszereplős beszélgetés.
2. Legalább 3 megszólalás, ebből legalább 2 a távoli féltől (R). Ezt a `real_prep.py build` ellenőrzi.
3. Hangnál: a kivágott rész folyamatos beszélgetés, legfeljebb 3 perc, narráció és zene nélkül. Ha narráció van benne, azt X-szel jelölöd, vagy kivágod.
4. T-nél: a közzétevő **párbeszédként, szó szerint** közli a szöveget, mindkét fél szavaival.

**Kizárandó:**
- Az olyan összefoglaló vagy átfogalmazott idézet, amely csak a „lényeget” adja vissza (T).
- Az a felvétel, amelyben a csalót csak narrátor írja le, vagy csak az egyik fél hallható.
- A duplikátum: ugyanaz a hívás két forrásból. A szerkesztőségi forrás marad meg.
- A saját, baráti vagy családi felvétel, illetve bármilyen saját szervezésű hívás.

**A kiválasztás menete:**
- Minden befogadható találat bekerül, a megtalálás sorrendjében.
- Felső határ kategóriánként 12. Ha túllépnénk, a közzététel dátuma szerint a legújabbak maradnak.
- Nem válogatunk aszerint, mennyire „nyilvánvaló” a csalás.
- **A keresés lezárul 2026-11-30 23:59-kor**, vagy amikor minden kategória betelt.

## 4. Előkészítés

A lépések a 29-es dokumentum szerint, a meglévő szkriptekkel futnak, kódváltozás nélkül.

**Hang (A1, A2, E, B):**
1. `real_prep.py init` → audio (ugyanaz a telefonlánc és hangerő-egységesítés, mint a DEV-é) → `segment` (Whisper-small időbélyegek).
2. **Kézi beszélőjelölés:**
   - **R** = távoli fél (a csaló, vagy legitim hívásnál az intézmény oldala);
   - **U** = az ügyfél;
   - **X** = kihagyandó.

   Csak beszélőt jelölsz, tartalmi címkét (taktikát, kérést) nem.
3. `build`: megszólalásonkénti ASR, a kimenet `raw/real.jsonl` és `asr/`.

**Szöveg (T):**
1. A közölt átiratot DSL-be írod (`holdout/REAL/dsl/realtxt.txt`): R és U sorok, szó szerint, címkék nélkül.
2. A kisípolt vagy kihagyott részt „…” jelöli. A számokat és neveket úgy hagyod, ahogy a forrás közli.
3. A lánc: `dsl_to_jsonl` → `make_audio` (Piper + telefonlánc) → `run_asr` (Whisper-small).

**Tilos a pecsét előtt:**
- a detektort (`train_*`, `score_*`) bármelyik klipre vagy átiratra lefuttatni;
- a modell kimenete alapján válogatni.

## 5. Mérés (egyszeri, a pecsét után)

`py scripts\score_holdout.py REAL`, a `HUVISH_FINAL_HOLDOUT=1` beállítással.

**Elsődleges mérőszám:** a felismerési arány a csalóhívásokon τ(5%)-nél, 95%-os Wilson-intervallummal:
- összesen;
- kategóriánként (A1, A2, E, T külön);
- hang és szöveg külön.

**Másodlagos:**
- a legitim hívásokon a téves riasztás τ(5%)-nél (Wilson);
- ugyanez τ(10%)-nél;
- az AUC, csak ha mindkét osztályban legalább 5 hívás van.

**Hívásonkénti közlés:** azonosító, kategória, maximális pontszám, riasztott-e. A kategóriát az azonosító előtagja adja, a szöveg nem jelenik meg.

**Előre rögzített értelmezés:**

| eredmény | megállapítás |
|---|---|
| a felismerés Wilson-intervalluma tartalmazza a DEV 88,4%-át, vagy fölötte van | „a valós mintán nincs kimutatható esés a fejlesztési eredményhez képest” |
| az intervallum felső határa 88,4% alatt van | „a valós mintán a felismerés gyengébb”; hívásonkénti hibaelemzés következik, a modell nem változik |
| a téves riasztás Wilson-intervalluma tartalmazza az 5%-ot | „a téves riasztás összhangban van a DEV-küszöbbel” |
| a csalóhívások száma 5 alatt van | nincs arány, csak hívásonkénti esettanulmány |

A hang (A, E, B) és a szöveg (T) eredményét nem vonjuk össze egyetlen számmá. Az összesített felismerést csak a kategóriánkénti adatok mellett közöljük.

## 6. Ismert torzítások (a riportban kötelező kimondani)

- **Forrásbeli eltérés:** a csalóhívások jellemzően sajtófelvételek, a legitim hívások oktató- vagy bemutatóanyagok. A pontszám a hangminőség és a forrás miatt is eltérhet. Ellenszer: egységes lánc és hangerő, és ahol lehet, azonos típusú forrás a két osztályhoz.
- **Közlési szelekció:** a sajtó a „jellegzetes” részt közli, amelyben szinte mindig benne van a kritikus kérés. Ez a felismerést felfelé torzíthatja, különösen a T-nél.
- **Tartalomszint:** a T kategória valódi csalói szöveget, de szintetikus hangot jelent. Nem hangvalidáció.
- **Kettős telefonlánc:** a valódi hívásfelvétel már egyszer átment egy telefonvonalon, és mi ismét alkalmazzuk rá a láncot.
- **Kis minta:** a Wilson-intervallumok széles volta miatt az eredmény feltáró jellegű.

## 7. Vakítás: ki mit lát

- **A szerző (Kárász Barna Kristóf):** keresi a forrásokat, meghallgatja és kivágja a felvételeket, jelöli a beszélőket, megírja a T-átiratok DSL-jét.
- **Az MI-asszisztens (Claude), amely a modellt fejlesztette és elemzi:** a felvételek hangját, a `segments` tartalmát, a DSL-t és az átiratokat **nem látja**. Csak ezeket kapja meg:
  - a `build` riport számait;
  - a pecsét kivonatát;
  - a `holdout_REAL.json` számait és azonosítóit.
- **Dokumentált előzetes rálátás:** 2026-11-23-án, 00:45 és 00:50 között Claude négy jelölt felvétel egysoros témaleírását látta. Ezek:
  - Telex (2021): banki adatkérés;
  - Telex (2026): 3 milliós gyanús utalás;
  - videómegosztó (2024): nyereményígéret;
  - videómegosztó (2023): banki kártyaadat-kérés.

  Átiratot és hangot nem látott. Mivel a modell, a küszöb és a normamátrix befagyasztott, ez a kiértékelést nem befolyásolhatja. A négy jelölt a 3. pont szabályai szerint bekerülhet.

## 8. Jogi és adatkezelési szabályok

- A felvételeket és az átiratokat csak helyben, kutatási célra használjuk. Nem tesszük közzé őket, nem kerülnek a GitHub-repóba (`.gitignore`: `holdout/REAL/*`) és a pályázati anyagba sem.
- Nyilvános: ez a protokoll, a pecsét (`SEAL.sha256`), a forráslista (közzétevő, cím, dátum) és az összesített eredmény.
- Videómegosztóról csak a szükséges rész töltendő le. A nyilvános hozzáférés nem jelent szabad újrafelhasználási engedélyt; ez nem jogi tanács.

## 9. Változtatás a protokollon

A pecsét előtti változtatás új verziószámmal és indoklással lehetséges (v1.1 …), külön commitban. A pecsét után a protokoll nem változhat.

## 10. Módosítás v1.1 (2026-11-23, 12:55) – a jelöltek keresését Claude végzi

**Indok:** a szerző kérésére a jelöltlistát az MI-asszisztens állítja össze. Ez a vakítást gyengíti, ezért a keresést mechanikus szabály köti:

1. **Rögzített keresőkifejezések**, a keresés előtt lezárva:
   - csaló telefonhívás hangfelvétel;
   - meghallgatható a telefonos csaló;
   - rögzítette a csaló hívását;
   - banki csaló hívás felvétel;
   - unokázós csaló hangfelvétel;
   - hamis rendőr telefonhívás felvétel;
   - befektetési csaló telefonhívás felvétel;
   - police.hu csaló telefonhívás videó;
   - csaló hívás felvétel youtube;
   - bank hívóazonosítás bemutató videó;
   - ügyfélszolgálati telefonhívás felvétel bank;
   - csaló telefonbeszélgetés szó szerint.
2. **Mit lát Claude:** csak a keresőtalálatok címét, forrását, dátumát és rövid részletét. Cikket, hangot vagy videót nem nyit meg, átiratot nem olvas.
3. **Lista:** Claude minden olyan találatot felvesz, amely magyar nyelvű, és a címe vagy forrása alapján telefonhívás-felvételt, -videót vagy -átiratot tartalmazhat. Tartalmi szempont alapján nem szűr, és nem mérlegeli, hogy a NORMA várhatóan felismerné-e.
4. **Döntés:** a befogadásról a 3. pont szabályai szerint a szerző dönt, a felvétel meghallgatása után. A kizárás okát a `jeloltek.csv` rögzíti.
5. **A riportban:** „a jelöltlistát a fejlesztő MI rögzített keresőkifejezésekkel állította össze; a befogadásról a szerző döntött”.

## 11. Módosítás v1.2 (2026-11-23, 13:05) – kiegészítő keresés

**Indok:** a meglévő jelöltek letöltéséhez a szerző videómegosztón kereste meg ugyanazokat a felvételeket. A találatok között olyan magyar csalóhívás-felvétel is volt, amely a rögzített keresésben nem szerepelt.

1. A szerző 2026-11-30 23:59-ig saját kereséssel is felvehet jelöltet, bármelyik kategóriában (különösen B-t).
2. Minden ilyen jelöltet a megtalálás sorrendjében, a keresőkifejezéssel együtt rögzít a `jeloltek.csv`-ben (forrás: „kiegészítő keresés”). Ez **a felvétel meghallgatása előtt** történik.
3. A befogadás a 3. pont szabályai szerint történik, tartalmi válogatás nélkül.
4. Claude ezekből is csak a címet, a hosszt és a linket látja.
5. A riportban a jelöltek forrását („rögzített keresés” vagy „kiegészítő keresés”) külön közöljük.

## 12. Módosítás v1.3 (2026-11-23, 13:12) – vágás helyett beszélőjelölés

**Indok:** a kézi kivágás tartalmi döntéseket igényelne (hol kezdődik a hívás). Helyette mechanikus szabályt alkalmazunk.

1. **Minden letöltött jelölt egészben kerül a `src/` mappába**, mono 16 kHz-re alakítva. A 3. pont 3 perces felső korlátja megszűnik.
2. **A narrációt, a zenét és a hívásen kívüli részeket** a beszélőjelöléskor (`segments/*.csv`) **X**-szel kell jelölni. A kiértékelésbe csak az R és U megszólalások kerülnek.
3. **A befogadásról a beszélőjelöléskor születik döntés**, a gépi átirat olvasása alapján. Ha a felvételben nincs kétszereplős telefonbeszélgetés legalább 2 R-megszólalással, a jelölt kimarad, és az oka a `jeloltek.csv`-be kerül. A `real_prep.py build` ezt ellenőrzi is.
4. **Duplikátumnál** (ugyanaz a hívás több forrásból) a hosszabb, eredeti forrású változat marad. Ezért a 2. jelölt Telex-mp3 változata kimarad, a Facebook-változat marad.
5. **Az `outcome` mező** alapértéke `user_refused`. A szerző a beszélőjelöléskor javítja, ha a hívás másképp végződött. A detektor ezt a mezőt nem használja.

## 13. Módosítás v1.4 (2026-11-23, 13:35) – befogadási és jelentési szabályok a beszélőjelölés előtt

**Indok:** a jelöltlista (címek, hosszak) alapján látszik, hogy a B kategória vegyes (valódi és eljátszott, az ügyfél vagy a cég által kezdeményezett hívások), és lehetnek duplikátumok. A szabályokat **a felvételek meghallgatása és a gépi átiratok olvasása előtt** rögzítjük, hogy a befogadás ne függjön a várható eredménytől.

1. **Eljátszott nem-csalás befogadható.** A szerző döntése: a B kategóriában a szkriptelt (eljátszott, oktató, film) legit felvételek is részt vesznek, mert nyilvános, valódi legit hívásfelvétel kevés van. A `kind` mezőben `eljatszott` jelöli őket. A B-ből számolt FPR-t és AUC-t **három változatban** közöljük: (a) minden B, (b) csak `eredeti` B, (c) csak `initiated_by=remote` B. Ha egy változatban 5-nél kevesebb hívás marad, ott csak a darabszámot közöljük.
2. **Egy fájl = egy hívás.** Ha egy felvétel több különálló hívást tartalmaz (válogatás), csak az **első** teljes hívás kap R/U jelölést, a többi X.
3. **Címke.** `scam` = megtévesztő szándékú hívás (megszemélyesítés, adat-, kód- vagy pénzszerzés hamis indokkal). Agresszív, de legális értékesítés, hitelajánlat vagy adósságbehajtás: `legit`.
4. **`initiated_by`** a valóság szerint töltendő (`user`, ha az ügyfél hívott). A javítás a beszélőjelöléskor, a pontozás előtt történik.
5. **Duplikátum** (ugyanaz a hívás két fájlban): a hosszabb marad; azonos hossznál a korábbi feltöltés. Ha A2-ből esik ki jelölt, a helyére a tartaléksor következő eleme jön (`jeloltek.csv`), amíg 12 befogadott A2 nincs.
6. **Alcsoportok.** A csalás-recallt a fő eredmény mellett külön közöljük az unokázós és a banki/egyéb csalásokra, valamint A1-re, A2-re és E-re. Az E (eljátszott csalás) nem számít bele a „valódi hangon” állításba.
7. A szabályokat az MI-asszisztens javasolta a jelöltlista címei alapján; hangot és átiratot nem látott. A szerző elfogadta.

## 14. Módosítás v1.5 (2026-11-23, 14:20) – szakaszolás VAD-dal

**Indok:** a `real_prep.py segment` a finomhangolt whisper-small hiányzó időbélyegei miatt ~30 mp-es ablakokat adott (medián 30,0 mp; két fájlnál 0 szakasz). Egy ablakban mindkét beszélő szerepel, így az R/U jelölés nem végezhető el. Ezt kizárólag számokból (szakaszszám, hossz, karakter/mp) állapítottuk meg, szöveget senki nem olvasott.

1. A jelöléshez a szakaszokat a `scripts/elemzes/real_segment_vad.py` állítja elő: Silero VAD a szünetek mentén (legfeljebb 12 mp-es darabok), szakaszonként átírva a `build` ASR-beállításaival.
2. A detektor bemenete nem változik: a `real_prep.py build` a kézzel jelölt határokból, a befagyasztott beállításokkal ír át újra.
3. A befogadási szabályok (v1.3, v1.4) változatlanok.

## 15. Módosítás v1.6 (2026-11-23, 14:45) – automatikus beszélő- és szerepjelölés

**Indok:** a szerző döntése, hogy a beszélőjelölés kézi munka helyett rögzített, automatikus eljárással történjen. Az eljárás a hangot (ki beszél, telefonvonalon vagy stúdióban) és a gépi átiratot (milyen szerepben) együtt használja. A szabályokat és a kulcsszólistákat **a futtatás előtt** rögzítjük (`scripts/elemzes/real_auto_label.py`, ebben a commitban), szöveg- vagy pontszámismeret nélkül.

1. **Ki beszél:** WavLM hangazonosító beágyazás (`microsoft/wavlm-base-plus-sv`) a VAD-szakaszokon; koszinusz-távolságú átlagos láncolás (küszöb 0,30, legfeljebb 4 csoport); az 5%-nál kisebb beszédidejű csoport a legközelebbibe olvad; az 1 mp-nél rövidebb szakaszok a legközelebbi középponthoz kerülnek.
2. **Telefonvonal vagy stúdió:** a 4–8 kHz-es energiaarány > 0,02 → szélessávú. **A1 (sajtóriport)** fájlban, ha telefonhangú és szélessávú szakasz is van, a szélessávúak X-et kapnak. Ha egy A1 fájlban egyáltalán nincs telefonhangú szakasz, a fájl kiesik.
3. **Szerep:** csoportonként a rögzített R-, U- és X-kulcsszólisták szavankénti gyakorisága. X, ha az X-arány ≥ 0,02 és ≥ az R-arány; a többiből a legnagyobb (R − U) pontszámú csoport R; további csoport R, ha a pontszáma pozitív és legalább a legjobb fele, különben U; legalább egy U mindig van.
4. **Fájlszint:** duplikátum, ha a hangburkolók keresztkorrelációja ≥ 0,80 (a hosszabb marad, azonos hossznál a korábbi feltöltés); kiesik, ha a hívásrészben egy beszélő van, vagy < 3 megszólalás / < 2 távoli fél; A2-plafon 12 (legújabb elöl); a `real_B_legit_02` a címe alapján válogatás, ezért kiesik (a v1.4 „első hívás” szabálya automatikusan nem alkalmazható).
5. **`initiated_by` = remote** minden befogadott hívásnál. Ez konzervatív: a legit hívást nem teszi a modell számára könnyebbé. Az `outcome` alapértéken marad, a detektor nem használja.
6. **Ellenőrzés:** a szerző a `real_ellenor.py` rögzített véletlen mintáján (5 fájl × 20 sor, mag 20261123) vakon, a gépi jelölés ismerete nélkül megjelöli a beszélőt; az egyezési arányt a riport közli. A gépi jelöléseken ez nem változtat.
7. **Korlát a riportban:** a szerepeket gépi eljárás osztotta ki; a valós bevezetésben a két fél külön csatornán érkezik, ezért a jelölési hiba itt a NORMA ellen dolgozik (konzervatív becslés).
8. A v1.4 1., 3., 5. és 6. pontja változatlanul érvényes; a 2. pontot (első hívás) a 4. pont, a 4. pontot (`initiated_by`) az 5. pont váltja fel.

## 16. Módosítás v1.7 (2026-11-23, 18:20) – kényszerített kétcsoportos szétválasztás és elfogadási küszöb

**Indok:** az első `elemez` futásban a 0,30-as küszöb 40-ből 17 fájlban csak egy beszélőt talált, köztük nyilvánvalóan kétszereplős hívásokban is. A hangbeágyazások telefonhangon közel esnek egymáshoz (fájlonkénti páronkénti medián koszinusz-távolság gyakran 0,10–0,17). Ezt kizárólag címke-, szöveg- és pontszámmentes hangstatisztikából állapítottuk meg.

1. **Szétválasztás:** a hívásrész beágyazásaiból kivonjuk a fájlátlagot (csatornahatás), és kényszerített 2 csoportos k-közép-csoportosítást végzünk (10 indítás, rögzített magok, a ≥ 1 mp-es szakaszokon illesztve). Egy telefonhívásban legalább két fél van.
2. **Új kizárási szabály:** a fájl kiesik, ha az R és U jelölésű beszéd összesen 20 mp-nél kevesebb.
3. **Előre rögzített elfogadási döntés:** a gépi jelölést csak akkor használjuk, ha a `real_ellenor.py` vak mintáján (5 fájl × 20 sor) legalább 80 eldönthető sorból az egyezés **≥ 85%**. Ha nem, a gépi jelölést elvetjük, és minden fájlt a szerző jelöl kézzel a `real_jelolo.py`-val, a v1.3–v1.4 szabályai szerint. A pontozás mindkét esetben csak ezután következik.
4. **Várakozás, őszintén:** a hangstatisztika alapján a gépi szétválasztás megbízhatósága bizonytalan. A 3. pont döntése ezért nem formalitás.

**Vakítási napló (2026-11-23, 18:03):** a vak ellenőrzés közben a szerző egy képernyőképet küldött, amelyen a `real_B_legit_05` 3 sorának gépi átirata látszott. Az MI-asszisztens így 3 rövid átiratsort látott egy legit fájlból; pontszámot, címkézési döntést és más fájl szövegét nem. A jelölésre és a szabályokra ez nincs hatással.

## 17. Módosítás v1.8 (2026-11-23, 18:15) – a gépi jelölés elvetése, kézi jelölés

1. **Az előre rögzített döntés (v1.7, 3. pont) végrehajtása:** a vak ellenőrzésen a gépi jelölés **28/64 = 43,8%**-ban egyezett a szerző jelölésével (100 ellenőrzött sor, 36 nem eldönthető; gépi R → kézi R 14 / U 20; gépi U → kézi R 16 / U 14). Ez a véletlen szintje, ezért **a gépi szerepjelölést elvetjük**. Riportban közöljük: nyilvános, újrakódolt telefonfelvételeken a hangalapú beszélőszétválasztás nem volt használható.
2. A gépi jelöléseket a `segments_auto_v17/` mappa, a gépi `sources.csv`-t a `sources_auto_v17.csv` őrzi. A `segments/*.csv` speaker oszlopa kiürítve, a `sources.csv` a gépi lépés előtti állapotra visszaállítva.
3. **Ami a gépi lépésből megmarad** (mert nem szerepjelölés, hanem hang-összevetés): a két bizonyított duplikátum kizárása – `real_A2_scam_05` (= `real_A2_scam_06`, korreláció 1,0) és `real_A2_scam_01` (= `real_A2_scam_14`, 0,995); a korábbi feltöltés marad.
4. **A jelölés ezután kézzel**, a `real_jelolo.py`-val, a v1.3–v1.4 szabályai szerint (R/U/X, egy fájl = egy hívás, ≥ 3 megszólalás / ≥ 2 távoli fél; a v1.7 20 mp-es minimuma megmarad). `initiated_by` a valóság szerint.
5. **Vakítási napló:** a szerző az ellenőrzés teljes konzolkimenetét elküldte az MI-asszisztensnek; így az 5 mintafájl (`real_B_legit_01`, `_05`, `_09`, `real_E_scam_03`, `_05`) kb. 100 gépi átiratsorát látta. Pontszámot nem látott; jelölési vagy befogadási döntést nem hoz, ezeket a szerző hozza.

## 18. Módosítás v1.9 (2026-11-23, 18:45) – 60 soros jelölési plafon; vakítási napló

1. **Plafon:** fájlonként csak az első 60 VAD-szakasz kap kézi R/U/X jelölést; a 60. utániak automatikusan X-et kapnak (a már teljesen megjelölt fájloknál is, a `build` előtt, mechanikusan). Indok: a jelölési munka kb. felére csökken. Hatás: a detektor hívásonként kb. az első 3–5 percet kapja. A csalásoknál ez konzervatív (a döntő kérés később is elhangozhat); a legit hívásoknál kissé kedvez a hamisriasztási aránynak. A riportban korlátként közöljük. A szabályt pontszámismeret nélkül rögzítjük.
2. **A gépi hangszín-alapú szétválasztás** újbóli használatát a szerző felvetette; a v1.8 mérése (43,8%) alapján nem alkalmazzuk.
3. **Vakítási napló:** a szerző a jelölőprogram kimenetét (a `real_A1_scam_01`–`_07` fájlok kb. 230 átiratsora és a saját jelölései) elküldte az MI-asszisztensnek. Pontszámot nem látott; a jelölési és befogadási döntéseket továbbra is a szerző hozza, az MI-asszisztens egyetlen sort sem jelöl.

## 19. Módosítás v2.0 (2026-11-23, 18:50) – a szerepjelölést az MI-asszisztens végzi, kézi validálással

**Indok:** a szerző döntése, hogy a kézi jelölést nem végzi el teljes egészében; a hangalapú automatizálás megbukott (v1.8). A szerepjelölést (R/U/X) ezért az MI-asszisztens végzi a gépi átiratból (az első 60 szakaszon, v1.9), ugyanúgy, mint egy LLM-annotátor.

1. **Amit az MI-asszisztens lát és tesz:** a `segments/*.csv` sorszámát, idejét és gépi átiratát. Az átiratot **nem javítja, nem írja át, nem egészíti ki** – a detektor bemenete változatlanul a `build` újbóli gépi átirata. Csak szerepet rendel a sorokhoz, és fájlszinten dönt (nem hívás: podcast, elbeszélés, érthetetlen → kizárás). Pontszámot nem lát, a detektort nem futtatja.
2. **Vakon a szerző jelöléseire:** az MI-asszisztens a szerző meglévő kézi jelöléseit (A1-es fájlok, `ellenor_naplo.csv`) a saját jelölése előtt nem olvassa.
3. **Validálás, előre rögzített küszöbbel:** az MI jelöléseit összevetjük a szerző kézi jelöléseivel minden olyan soron, amelyet a szerző megjelölt (a `real_jelolo.py` és a `real_ellenor.py` sorai; a „?” kimarad). Ha az egyezés **≥ 85%**, az MI jelöléseit használjuk ott, ahol nincs kézi jelölés (kézi jelölés esetén az a döntő). Ha nem, a jelölés kézzel folytatódik.
4. **Korlát a riportban:** a szerepjelölést a fejlesztő MI végezte gépi átiratból, a szerző mintavételes ellenőrzésével; ez gyengíti a fejlesztő és a tesztadat függetlenségét. A kockázatot csökkenti, hogy szerepjelölés közben pontszám nem ismert, és a jelölés a szerzőével mérten validált.

## 20. Módosítás v2.1 (2026-11-23, 19:20) – az MI-jelölés validálása: nem felelt meg

1. Az MI-asszisztens 24 fájl első legfeljebb 60 szakaszát jelölte (`claude_jeloles/cimkek.json`), a szerző jelöléseinek megnézése nélkül.
2. **Egyezés a szerző kézi jelöléseivel:** A1 fájlokon 160/197 = 81,2%; a vak ellenőrző mintán 39/64 = 60,9%; **összesen 199/261 = 76,2%** (csak R/U sorokon 199/246 = 80,9%). Az eltérések fele-fele arányban R↔U cserék; 15 eltérés abból adódik, hogy az MI elbeszélést X-nek, a szerző R/U-nak jelölt.
3. **Döntés a v2.0 3. pontja szerint:** a 85%-os küszöb nem teljesült, ezért az MI szerepjelölését **nem használjuk**. A jelölést a szerző fejezi be kézzel (`real_jelolo.py`, 60 soros plafon). Az MI fájlszintű megfigyeléseit (mely fájlokban nincs hívás) a szerző csak tájékoztatásként kapja; a kizárásról meghallgatás után ő dönt.
4. Riportban: a nyilvános felvételek gépi átiratán két független jelölő (szerző hang alapján, MI szöveg alapján) kb. 76–81%-ban értett egyet; ez a felvételek nehézségét is mutatja.

## 21. Módosítás v2.2 (2026-11-23, 19:45) – hang és szöveg egyezésén alapuló automatikus jelölés

**Indok:** a szerző nem vállalja a további kézi jelölést; a cél a meglévő anyagból a lehető legtisztább tesztkészlet, automatikusan.

1. **Módszer (rögzített, paraméter-hangolás nélkül):** soronként két független jelölés: (a) hang: a fájl WavLM-beágyazásainak csatornaközepítése után kényszerített 2 csoportos k-közép (v1.7), a csoportok szerepét az adott fájl szöveges jelöléseinek többsége adja; (b) szöveg: az MI-asszisztens szerepjelölése a gépi átiratból (v2.0). **Egy sor csak akkor kap R/U jelölést, ha a két jelölés egyezik; ellenkező esetben X** (kimarad a detektor bemenetéből). A 60. sor után minden X (v1.9).
2. **Mérés a szerző kézi jelölésein** (253 R/U referenciasor, 8 fájl): a megtartott sorok pontossága **156/170 = 91,8%**, a lefedés 67%. Összehasonlításul: csak szöveg 80,9%, csak hang 76,8% (lefedés 97%). Három változatot vizsgáltunk (szöveg, hang, egyezés); a választás az egyezéses változat, mert egyedül ez lépi át a 85%-os küszöböt. Ez a választás a referenciasorokon történt, ezért a 91,8% enyhén optimista becslés.
3. **Ahol a szerző kézzel jelölt** (`real_A1_scam_01`, `_02`, `_06`, `_07`), az ő jelölése érvényes.
4. **Kizárások:** a szerző döntései (A1_03 podcast, A1_04, A1_05); duplikátumok (A2_01, A2_05); a gépi átirat átnézése alapján nem-hívás fájlok: A1_08–11 (riport, nincs beszéd), E_02, E_04, E_05, B_02, B_04, B_08, B_10. Ezt a döntést az MI-asszisztens hozta a szöveg alapján, a szerző jóváhagyásával.
5. **`initiated_by`:** remote, kivéve `real_B_legit_03` (az ügyfél hívja az ügyfélszolgálatot).
6. **Végleges készlet:** 24 hívás – csalás 18 (A1 4, A2 12, E 2), legit 6 (ebből eredeti 4: B_01, B_05, B_06, B_09; eljátszott 2: B_03, B_07). A B-n a „csak eredeti” változatban 5-nél kevesebb hívás marad, ott csak darabszámot közlünk.
7. **Amit nem tettünk, és miért:** a gépi átiratot nem javítottuk és nem írtuk át, és MI által „rekonstruált tiszta dialógusokat” sem pontozunk. Az ilyen szöveget a fejlesztő MI írná, így az már nem valódi felvétel, hanem szintetikus adat lenne (ezt a H-X/H-ADV már lefedi). A detektor bemenete a `build` újbóli gépi átirata marad.
8. **Riportban kötelező:** a jelölést hang+szöveg egyezéses automatika végezte, 91,8%-os mért pontossággal és 67%-os lefedéssel; a hívásoknak csak a két jelölő által egyezően azonosított részei kerültek a detektorhoz.

**v2.2 kiegészítés (2026-11-23, 20:55):** a `build` két megszólalásnál üres gépi átiratot jelzett (`real_A1_scam_06` 140,5–141,3 mp; `real_A2_scam_10` 160,2–160,8 mp). A `build` saját utasítása szerint ezeket X-re állítottuk (a beszéd nem érthető, a detektor úgysem kapna belőle szöveget).

**Build-riport (2026-11-23, 21:33):** 24 hívás (csalás 18, legit 6). Az átlagos *fájlhossz* eltér (474 vs 229 mp), de a detektor csak a jelölt megszólalások szövegét kapja; a szószám (409 vs 369, arány 1,11) és a megszólalásszám (15,2 vs 14,5) kiegyensúlyozott, ezért ez nem jelent hosszalapú címkejelet. **Elemzési megjegyzés a pontozás előtt:** a `real_B_legit_07` a `sources.csv`-ben `eredeti`, de a gépi átirat alapján szinkronizált filmjelenet; a „csak eredeti B” változatban eljátszottként kezeljük (így ott 4 hívás marad, csak darabszámot közlünk).
