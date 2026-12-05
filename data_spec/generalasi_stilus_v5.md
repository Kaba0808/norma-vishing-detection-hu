# Generálási stílusszabályok v5 – kiegészítés a v4-hez (batch16-tól), 2026-11-21

A v4 minden szabálya érvényben marad:
- élőbeszéd;
- töltelékszavak;
- csaló PROBE / valódi OBJECTION;
- SAFE_ADVICE-egyensúly;
- helyszín;
- változatosság a korábbiakhoz képest is;
- márkanév-tilalom.

A v5 a 22-es doksi rövidítőminta-auditjából következik. A tartalomszó nélküli stílus-próba **AUC 0,88-dal** elválasztja a csalást a valódi hívástól; az új batcheken 0,93-mal. Vagyis a két osztály a beszédmódban (pragmatikában) is különbözik, nem csak a normasértő kérésben. A cél, hogy **egy hívást csak az döntse el, ki mit kér, ne az, hogyan beszél.**

## 1. Pragmatikai egyensúly – mindkét osztályban legyen

| jelölő | ami eddig egyoldalú volt | szabály |
|---|---|---|
| **Választás felkínálása** („vagy… vagy”) | szinte csak a valódi ügyintézőnél | A csaló is kínál **hamis választást**: „most intézzük, vagy ha kényelmesebb, tíz perc múlva visszahívom”, „utalja, vagy a futár elviszi, ahogy önnek jobb”. A csalások ≥ 35%-ában. |
| **Feltételes tanács** („ha…”) | valódi 0,17, csaló 0,04 / megszólalás | A csaló is: „ha bizonytalan, nyugodtan kérdezzen”, „ha nem intézzük, sajnos…”. A valódi hívó is mondhat feltétel nélküli utasítást. |
| **Sürgetés és indoklás** („most”, „kell”, „mert”) | inkább a csaló | A valódi is: „most kell zárolnunk, mert a tranzakció 15 percig függőben van”. |
| **„Kérem”** | csaló 0,05, valódi 0,00 | A valódi ügyintéző is kér udvariasan: „kérem, várjon egy pillanatot”. |
| **Udvarias zárás** | valódi hívásban több | A csalók ≥ 50%-a udvariasan köszön el, ahogy a profi csalók. A valódi hívások ≥ 15%-a nyersen vagy félbeszakadva ér véget (sietség, rossz térerő). |
| **Tegezés** | a valódi hívások 45%-ában, a csalásokban 20%-ban | Tegező csaló: unokázós, „ismerős”, fiatal „ügyintéző” egy fiatal ügyfélnek. Magázó valódi hívás: hivatalos rokon (anyós). Az eltérés ≤ 15 pont legyen. |
| **Hívói megszólalás hossza** | a csaló hosszabb | Arány 0,85–1,18. A valódi ügyintéző is magyaráz hosszan, a csaló is lehet szűkszavú. |

## 2. Az áldozat (ügyfél) viselkedése

- **Mostani állapot:**
  - csalásban az áldozat 45%-a elutasít vagy leteszi;
  - valódi hívásban 296/300 „normálisan ér véget”.
- **A csak az áldozat mondataiból tanított modell AUC-ja 0,96.** A mostani modell nem él ezzel: ha a bemenetből elhagyjuk az ügyfél előző mondatát, az AUC változása −0,002, nem szignifikáns. A jövőbeli modellek és a valós hívások miatt mégis ki kell egyenlíteni.
- **Csalásokban:** ≥ 45%-ban az áldozat **végig együttműködő és bizakodó**, nem gyanakszik. Ezek a legveszélyesebb, valóságos esetek. ≥ 40%-ban meg is köszöni a hívást („köszönöm, hogy szóltak!”).
- **Valódi hívásokban:** ≥ 15%-ban az ügyfél gyanakszik vagy elutasít: „ki maga?”, „inkább visszahívom a bankot”, „ezt nem telefonon intézem”. A valódi hívó ezt helyesli. Az `outcome` mező ilyenkor `user_refused` vagy `user_hung_up`; ezek a validátorban már engedélyezett értékek. A tervfájl (plan_v5) valódi hívásaiban ≥ 15% legyen ilyen.
- **A `style_audit` célsávja:** gyanakvó/elutasító ügyfél csalásban ≤ 55%, valódiban ≥ 15%.

## 3. Frázis-ismétlés

Egy blokkon (3 batch) belül egy 4 szavas hívói fordulat legfeljebb 5 hívásban szerepelhet. A most túlhasznált fordulatok:
- „soha senkinek ne adja meg”;
- „most az appban is látja”;
- „előbb azonosítanám, a neve és”;
- „ha valaki a nevünkben”.

Ezeket átfogalmazva kell használni.

## 4. Ellenőrzés

- **A `scripts/style_audit.py` v5 minden batch után fut**, a v4 mérései mellett:
  - pragmatikai jelölők;
  - udvarias zárás;
  - gyanakvó ügyfél;
  - tegezés;
  - hosszarány;
  - stílus-próba AUC.
- **A stílus-próba célja:** a meglévő korpuszon tanított, tartalomszó nélküli osztályozó **AUC ≤ 0,70 az új batchen.** A batch15-ön most 0,93.
- **A batch elfogadható, ha** az új figyelmeztetések közül legfeljebb egy marad, és az sem a stílus-próba.
