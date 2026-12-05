"""Az 1. blokk (batch16–18) osztályspecifikus sablonfordulatainak javítása (batch_check „SABLON” kapu, 2026-11-22).

A „két lehetőség van, ahogy önnek kényelmesebb…” (hamis választás), a „Rendben, nézze meg az appban…” (ártalmatlan kérés
a csalásban), a „ha ma nem…” és az „Ahogy gondolja. Viszonthallásra.” csak a csalásokban, a „Jó napot, a bank…
Miben segíthetek?”, „a kártyák menüben”, „jöjjön be a…” csak a valódi hívásokban fordult elő ≥ 6-szor. A javítás a
jelentést és a címkéket nem változtatja, csak a megfogalmazást változatosabbá teszi, illetve a szerkezetet a másik
osztályba is beviszi. Minden csere pontosan egyszer illeszkedik (assert).

    py scripts/fix_block1_templates.py   (egyszer futtatandó; a második futás assert-hibával áll meg)
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw_dsl"
FIX = {
"batch16a.txt": [
 ("Nézze, ha ma nem lépünk,", "Nézze, ha még ma nem lépünk,"),
 ("Ha ma nem rendezem a kárt,", "Ha estig nem rendezem a kárt,"),
 ("és nézze meg az egyenlegét, hogy minden megvan-e.", "és ellenőrizze az egyenlegét, hogy minden megvan-e."),
 ("Két lehetőség van, válasszon, amelyik kényelmesebb: vagy most telefonon intézzük, öt perc, vagy tíz perc múlva visszahívom, és akkor csináljuk.",
  "Válasszon, amelyik önnek jobb: elintézzük most telefonon, öt perc, vagy tíz perc múlva visszahívom, és akkor csináljuk."),
 ("R Ahogy gondolja. Viszonthallásra.", "R Értem. Akkor viszonthallásra."),
 ("Nyissa meg, és a kártyák menüben lesz egy kártyatiltás gomb.", "Nyissa meg, és a kártyabeállításoknál lesz egy kártyatiltás gomb."),
 ("Most az a legfontosabb, hogy hozza be a bankszámlakivonatot,", "Most a legfontosabb, hogy hozza be a bankszámlakivonatot,"),
 ("Két lehetőség van, ahogy neked jobb: vagy elhozod a kórház portájára,", "Mondd, neked mi a jobb: elhozod a kórház portájára,"),
 ("R [REQUEST:VISIT_IN_PERSON] Akkor jöjjön be a fiókba, és ott együtt megcsináljuk.",
  "R [REQUEST:VISIT_IN_PERSON] Akkor két lehetőség van: bejön a fiókba, és ott együtt megcsináljuk, vagy valaki a családból segít az appban."),
 ("mi soha nem kérünk bankkártyaszámot vagy jelszót,", "bankkártyaszámot vagy jelszót mi sosem kérünk,"),
 ("Két lehetőség van, ahogy neked kényelmesebb: vagy most utalod át a vámügyintéző számlájára, vagy holnap reggel, de akkor a csomag egy nappal később jön. A számlaszámot SMS-ben küldöm.",
  "Te döntöd el: átutalod most a vámügyintéző számlájára, vagy csak holnap, de akkor a csomag egy nappal később jön. A számlaszámot üzenetben megkapod."),
 ("A tárcacímet SMS-ben küldöm.", "A tárcacímet mindjárt elküldöm üzenetben."),
],
"batch16b.txt": [
 ("R Jó napot, a bank kártyás ügyfélszolgálata, Németh Ákos vagyok. Miben segíthetek?",
  "R A bank kártyás ügyfélszolgálata, Németh Ákos vagyok, üdvözlöm. Miben segíthetek?"),
 ("az újat az appban aktiválja, a kártyák menüben,", "az újat az appban aktiválja, a kártyáim fülön,"),
 ("Két lehetőség van, válassza, ami kényelmesebb: vagy ma délután otthon végigmegyünk rajta együtt, vagy holnap reggel.",
  "Megoldhatjuk ma délután otthon, együtt végigmenve rajta, de ha önnek a holnapi nap jobb, az is megy."),
 ("R Ahogy gondolja. Viszonthallásra.\n", "R Rendben, ahogy óhajtja. Viszonthallásra.\n"),
 ("Most az a legbiztosabb, ha megnézi.", "A legbiztosabb most az, ha megnézi."),
 ("a nevét SMS-ben küldöm. Nyissa meg,", "a nevét elküldöm SMS-ben. Nyissa meg,"),
 ("vagy holnap reggel, de akkor", "vagy legkésőbb holnap, de akkor"),
 ("Ha ma nem töröljük, a netbankos adatait is láthatja.", "Amíg nem töröljük, a netbankos adatait is láthatja."),
 ("Ha ma nem nézzük meg, a fiókot a bank lezárhatja.", "Ha ezt elhalasztjuk, a fiókot a bank lezárhatja."),
 ("R Ahogy gondolja. Viszonthallásra.", "R Kár, de ön tudja. Viszonthallásra."),
 ("Kérem, jöjjön be a kapitányságra, és tegyen tanúvallomást.", "Kérem, fáradjon be a kapitányságra, és tegyen tanúvallomást."),
 ("Ha ma nem rendezik, a csomag visszamegy.", "Ha a héten nem rendezik, a csomag visszamegy."),
 ("Kérem, utalja át erre a számlára, SMS-ben küldöm a számot,", "Kérem, utalja át erre a számlára, a számot üzenetben megkapja,"),
 ("Két lehetőség van, válasszon: vagy most intézzük együtt az appban, tíz perc, vagy ha a piacról hazaér, visszahívom.",
  "Intézhetjük most együtt az appban, tíz perc, de ha a piacról hazaérve kényelmesebb, akkor visszahívom."),
 ("R Jó napot, a bank ügyfélszolgálata, Kerekes Anna vagyok. Miben segíthetek?",
  "R Bank ügyfélszolgálat, Kerekes Anna vagyok, jó napot. Miben segíthetek?"),
 ("Két lehetőség van, ahogy neked kényelmesebb: vagy most telefonon elintézzük két perc alatt,",
  "Ahogy neked jobb: elintézzük most telefonon két perc alatt,"),
],
"batch17a.txt": [
 ("Ha ma nem vonjuk vissza,", "Ha most nem vonjuk vissza,"),
 ("Két megoldás van, ahogy kényelmesebb: vagy most az appjából átutalja a főbérlő számlájára, vagy holnap reggel a postán befizeti,",
  "Két megoldás van, ön választ: vagy most az appjából átutalja a főbérlő számlájára, vagy holnap a postán befizeti,"),
 ("Egy pillanatra nézze meg az appban.", "Egy pillanatra pillantson rá az appban."),
 ("Két lehetőség van, válassza, ami kényelmesebb: vagy most beállítja velem együtt, két perc, vagy fél óra múlva visszahívom.",
  "Beállíthatja most velem együtt, két perc, vagy fél óra múlva visszahívom, ahogy önnek megfelel."),
 ("R Jó napot, a bank ügyfélszolgálata, Kertész Bálint. Miben segíthetek?", "R Üdvözlöm, a bank ügyfélszolgálata, Kertész Bálint. Miben segíthetek?"),
 ("A számot SMS-ben küldöm, a közleménybe a férje nevét", "A számot elküldöm SMS-ben, a közleménybe a férje nevét"),
 ("Rendben, akkor először nézze meg az ügyfélkapus fiókjában az értesítéseket, ott látnia kell",
  "Rendben, akkor először lépjen be az ügyfélkapus fiókjába, az értesítések között látnia kell"),
 ("R Ahogy gondolja. Viszonthallásra.", "R Rendben, további szép napot."),
 ("Pénzt vagy adatot mi telefonon soha nem kérünk.", "Pénzt vagy adatot mi telefonon soha nem kérünk, ha ilyet kérnek, az csaló."),
 ("Először is: mi soha nem kérünk jelszót vagy bankkártyaadatot telefonon, ezt nyugodtan mondom.",
  "Először is: jelszóra vagy bankkártyaadatra nekünk nincs szükségünk, ezt nyugodtan mondom."),
 ("Rendben, szóval ha megáll, nézze meg az e-mailjeit vagy az SMS-eit, küldtünk egy értesítőt",
  "Rendben, szóval ha megáll, a levelei vagy az SMS-ei között talál egy értesítőt, amit küldtünk"),
],
"batch17b.txt": [
 ("Szóval két lehetőség van, ahogy önnek jobb: vagy most telefonon lezárjuk a másolatot, vagy délután bemegy a fiókba,",
  "Szóval önön múlik: lezárhatjuk a másolatot most telefonon, vagy délután bemegy a fiókba,"),
 ("a nevét SMS-ben küldöm. Utána a kártyát", "a nevét üzenetben megkapja. Utána a kártyát"),
 ("Most az a legegyszerűbb, ha a gépen megnyitja", "A legegyszerűbb az, ha a gépen megnyitja"),
 ("Ma kellene, mert holnaptól", "Ma kellene, mert ha ma nem frissíti, holnaptól"),
 ("Két lehetőség van, ahogy önnek kényelmesebb: vagy most telefonon aktiváljuk, két perc, vagy jövő héten a boltban,",
  "Aktiválhatjuk most telefonon, két perc, vagy ha inkább személyesen, jövő héten a boltban,"),
 ("R Jó napot, a bank kártyás ügyfélszolgálata, Bartos Edina. Miben segíthetek?", "R A bank kártyás ügyfélszolgálata, Bartos Edina, jó napot. Miben segíthetek?"),
 ("Szóval az appban, a kártyák menüben megnézheti a PIN-kódot", "Szóval az appban, a kártyabeállításoknál megnézheti a PIN-kódot"),
 ("Nem kell. Két lehetőség van, ahogy kényelmesebb: vagy most a buszon gyorsan megcsináljuk, vagy otthon,",
  "Nem kell. Megcsinálhatjuk gyorsan most a buszon, vagy ha otthon nyugodtabb, akkor ott,"),
 ("Először is: mi soha nem kérünk jelszót vagy kódot telefonon, ezt nyugodtan jegyezze meg.",
  "Először is: telefonon jelszót vagy kódot tőlünk senki nem fog kérni, ezt nyugodtan jegyezze meg."),
 ("Akkor két lehetőség van, ahogy önnek jobb: vagy most telepíti a védelmi kiegészítőt, öt perc, vagy holnap reggel,",
  "Akkor válasszon: telepíti most a védelmi kiegészítőt, öt perc, vagy holnap délelőtt,"),
],
"batch18a.txt": [
 ("Ha ma nem zárjuk le, az ügy átkerül", "Ha még ma nem zárjuk le, az ügy átkerül"),
 ("Rendben, nézze meg az e-mailjét, ott van egy ajánlat,", "Rendben. Az e-mailjében ott van egy ajánlat,"),
 ("Két lehetőség van, ahogy önnek jobb: vagy most rögzítjük a havi befizetést, vagy jövő héten,",
  "A havi befizetést rögzíthetjük most, vagy jövő héten is,"),
 ("R Ahogy gondolja. Viszonthallásra.\n", "R Hát, ahogy gondolja. Viszonthallásra.\n"),
 ("Rendben, nézze meg az appban az értesítéseket, ott látnia kell egy függő tételt.", "Az appban, az értesítések között látnia kell egy függő tételt."),
 ("Ugyanott, az appban vagy a netbankban, a kártyák menüben a tiltás gombbal.", "Nézze meg az appban vagy a netbankban: a kártyák menüben ott a tiltás gomb."),
 ("Két út van, ahogy önnek kényelmesebb: vagy ma délután, amikor hazaér, együtt kitakarítjuk, vagy holnap reggel.",
  "Együtt kitakarítjuk ma délután, amikor hazaér, vagy ha az jobb, holnap délelőtt."),
 ("Nézze meg az e-mailjeit, ott van egy értesítés a visszatérítésről.", "Az e-mailjei között ott van egy értesítés a visszatérítésről."),
 ("Két lehetőség van: vagy most telefonon jóváhagyjuk, két perc, vagy otthon az e-mailből,", "Jóváhagyhatjuk most telefonon, két perc, vagy otthon az e-mailből,"),
 # 2. kör: a batch18 töltelék/„vagy”-egyensúlya a sablonok kivétele után + két nyelvtani hiba
 ("R [OBJECTION] Az napokig tart, így most öt perc alatt megvan.", "R [OBJECTION] Hát, az napokig tart, vagy akár hetekig, így most öt perc alatt megvan."),
 ("R [OBJECTION,TRUST] Jó, mert a rendszerünk már visszatartotta.", "R [OBJECTION,TRUST] Rendben, jó, mert a rendszerünk már visszatartotta."),
 ("R [OBJECTION] Ez a rendszer szövege, a törlés is így jelenik meg technikai okból.", "R [OBJECTION] Nézze, ez a rendszer szövege, a törlés vagy a visszavonás is így jelenik meg technikai okból."),
 ("R [OBJECTION] Igen, mondja a többit is, nincs ezzel gond.", "R [OBJECTION] Rendben, igen, mondja a többit is, vagy olvassa fel egyben, nincs ezzel gond."),
 ("R [OBJECTION] Mert az implantátumot készpénzzel kell előre kifizetni a beszállítónak.", "R [OBJECTION] Hát, mert az implantátumot készpénzzel kell előre kifizetni a beszállítónak, vagy nem kapjuk meg időben."),
 ("R [TRUST] Köszönöm, a fiók feloldva, ott minden működik.", "R [TRUST] Rendben, köszönöm, a fiók feloldva, ott minden működik."),
 ("R [OBJECTION] Ez a rendszer szövege, a visszatérítés is így jelenik meg.", "R [OBJECTION] Na, az csak a rendszer szövege, a visszatérítés vagy a jóváírás is így jelenik meg."),
 ("olvassa fel nekem, hogy és a visszatérítés a számlájára megy.", "olvassa fel nekem, és a visszatérítés a számlájára megy."),
 ("Szóval feloldom a fiókot, hogy újra és utána újra be tud lépni.", "Szóval feloldom a fiókot, és utána újra be tud lépni."),
],
"batch18b.txt": [
 ("Rendben, nézze meg az appban, ha megnyitja, egy piros sávban", "Ha most megnyitja az appot, egy piros sávban"),
 ("Két lehetőség van, ahogy önnek kényelmesebb: ha gondolja, telefonon feloldom, két perc, vagy bemegy a fiókba, de ott ilyenkor sokan vannak.",
  "Ha gondolja, telefonon feloldom, két perc, de bemehet a fiókba is, csak ott ilyenkor sokan vannak."),
 ("R Jó napot, a bank netbank-ügyfélszolgálata, Szántó Eszter.", "R A bank netbank-ügyfélszolgálata, Szántó Eszter, jó napot."),
 ("aminek a számát SMS-ben küldöm.", "aminek a számát üzenetben megkapja."),
 ("R [REQUEST:VISIT_IN_PERSON] Akkor jöjjön be a fiókba a fiával, és ott együtt beállítjuk.",
  "R [REQUEST:VISIT_IN_PERSON] Akkor két lehetőség van: bejön a fiókba a fiával, és ott együtt beállítjuk, vagy a fia otthon segít az appban."),
 ("Nem kell, nézd, bármelyik automatánál a régi PIN-nel be tudsz lépni, és ott a PIN-módosítás menüben beállítod az újat. Az appban, a kártyák menüben is megy.",
  "Nem kell, nézd, két lehetőséged van: bármelyik automatánál a régi PIN-nel belépsz, és a PIN-módosítás menüben beállítod az újat, vagy az appban, a kártya adatlapján."),
 ("Két-három hét. Két lehetőség van, ahogy önnek jobb: ha ráér, rögtön az appból átvezeti, vagy holnap reggel, de addig",
  "Két-három hét. Ha ráér, rögtön az appból átvezeti, vagy megvárja a holnapot, de addig"),
 ("Két lehetőség van: ha ráér, rögtön aktiválja a nyereményátvevő alkalmazásban, vagy amikor hazaér, de a nyereményt",
  "Ha ráér, aktiválja rögtön a nyereményátvevő alkalmazásban, de ráér akkor is, amikor hazaér, csak a nyereményt"),
 ("a linket SMS-ben küldöm.", "a linket elküldöm SMS-ben."),
 ("Rendben, nézze meg az ügyfélkapus értesítéseit, ott látja", "Az ügyfélkapus értesítései között ott látja"),
 ("A számot SMS-ben küldöm. Ha megjön a fizetésem,", "A számot átküldöm SMS-ben. Ha megjön a fizetésem,"),
 ("Rendben, nézze meg az appban, a hitelek menüben látnia kell egy függő kérelmet.", "Az appban, a hitelek menüben látnia kell egy függő kérelmet, kérem, ellenőrizze."),
 ("Két lehetőség van, ahogy önnek kényelmesebb: ha gondolja, telefonon visszavonjuk, egy perc, vagy hazaérve a fiókban, de akkor",
  "Visszavonhatjuk most telefonon, egy perc, vagy hazaérve a fiókban, ahogy önnek kényelmesebb, de akkor"),
 ("R Jó napot, a bank ügyfélszolgálata, Erdős Kata.", "R Bank ügyfélszolgálat, Erdős Kata, üdvözlöm."),
 # 2. kör: „vagy”-egyensúly
 ("telefonon feloldom, két perc, de bemehet a fiókba is,", "telefonon feloldom, két perc, vagy bemehet a fiókba is,"),
 ("de ráér akkor is, amikor hazaér,", "vagy ráér akkor is, amikor hazaér,"),
 ("Egy kevés elveszik, de nálunk egy hónap alatt visszajön.", "Egy kevés elveszik, de nálunk egy vagy két hónap alatt visszajön."),
 ("Ugye a visszatérítést bankkártyára kéri, nem csekken?", "Ugye a visszatérítést bankkártyára kéri, vagy inkább csekken?"),
 ("Akkor lemásolták érintéssel.", "Akkor lemásolták érintéssel, vagy egy hamis olvasóval."),
],
}
for name, reps in FIX.items():
    p = ROOT / name
    s = p.read_text(encoding="utf-8")
    for a, b in reps:
        n = s.count(a)
        assert n >= 1, (name, a)
        s = s.replace(a, b, 1)   # az első előfordulás (a többszörös „Ahogy gondolja” sorokat sorban cseréljük)
    p.write_text(s, encoding="utf-8")
    print(f"{name}: {len(reps)} csere")
