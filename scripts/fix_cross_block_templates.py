"""Blokkokon ÁTÍVELŐ osztályspecifikus hívói sablonok szétszórása (batch16–25).

A batch_check blokkonként 0 sablont mért, de a 400 új hívást EGYÜTT nézve (corpus_report) 51 osztályspecifikus
3-gram jött ki. Ezek egy része tartalom (kártyaadat, kód felolvasása, „jöjjön be” látogatás), a többi az én
írási szokásom (pl. a csaló záró „Rendben, ahogy gondolja.”, „vagy ha jobb,”, „pillantson rá”, a valódi N06 nyitó
„a bankja befektetési…”). Ez a szkript csak a hívói (R) sorokat módosítja: minden szabálynál az adott osztály első
`keep` előfordulása marad, a többit sorban váltakozó, nyelvtanilag illeszkedő változatra cseréli.
Reprodukálható, egyszer futtatandó; utána: dsl_to_jsonl + validate + style_audit + batch_check.

    py scripts/fix_cross_block_templates.py            # szárazon: mit cserélne
    py scripts/fix_cross_block_templates.py --apply
"""
from __future__ import annotations

import argparse
import glob
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (minta, osztály S/N, megtartott db, változatok)
RULES = [
    (r"vagy ha jobb(?:an esik)?,", "S", 3, ["de ha úgy kényelmesebb,", "vagy ha most nem alkalmas,", "esetleg, ha az jobban megfelel,"]),
    (r"köszönöm az együttműködését", "S", 3, ["köszönöm a türelmét", "köszönöm, hogy ilyen gyorsan elintéztük", "hálás vagyok a segítségéért"]),
    (r"ugye önnek van", "S", 3, ["jól tudom, hogy van", "van önnek", "ha jól látom, van"]),
    (r"pillantson rá", "S", 4, ["nézzen rá", "vessen egy pillantást", "nézzen rá", "vessen egy pillantást"]),
    (r"(?:rendben|hát), ahogy (?:dönt|gondolja|önnek jobb)\.", "S", 0, ["Értem, nem erőltetem.", "Jó, tudomásul vettem.", "Megértem, akkor nem zavarom.", "Hát, ez az ön döntése.", "Rendben, ahogy gondolja.", "Rendben, ahogy dönt."]),
    (r"^ahogy gondolja\.", "S", 2, ["Értem.", "Jó, megértem."]),
    (r"ahogy önnek jobb", "S", 3, ["ahogy kényelmesebb", "amikor önnek alkalmas"]),
    (r"rendben, de kérem,", "S", 3, ["Jó, csak", "Értem, de", "Rendben, csak"]),
    (r"és a rendszerben", "S", 3, ["és a nyilvántartásban", "és nálunk", "és a gépen"]),
    (r"és a rendszer(?= )", "S", 2, ["és a program", "és a szerver", "és az alkalmazás"]),
    (r"ha megnézi az", "S", 3, ["ha átnézi az", "ha megnyitja az"]),
    (r"nem kérek(?=[.,])", "S", 10, ["nem kell megadnia", "soha nem kérünk", "nem kell"]),
    (r"a bankja befektetési", "N", 3, ["a fiókja befektetési", "az ön bankjának befektetési", "a számlavezető bankja befektetési", "a bank befektetési"]),
    (r"mert utána a", "N", 3, ["mert azt követően a", "mert ezután a", "mert később a"]),
    (r"a héten, mert", "N", 3, ["a héten, hiszen", "a napokban, mert", "a héten, ugyanis"]),
    (r"a saját belépési", "N", 3, ["a saját azonosító", "a saját appos", "a saját mobilbankos"]),
    (r"és ott a", "N", 4, ["és ott pedig a", "majd ott a"]),
    (r"azt mondja, hogy", "N", 4, ["azt állítja, hogy", "azzal hívja, hogy"]),
    (r"jöjjön be a", "N", 5, ["fáradjon be a", "látogasson be a", "nézzen be a"]),
    (r"a születési dátumát", "N", 4, ["a születési idejét", "az anyja nevét"]),
    (r"mert a régi", "N", 4, ["mivel a régi"]),
    (r"a jövő hónapban", "N", 4, ["a következő hónapban"]),
    (r"(?<=[.,] )miben segíthetek\?|(?<=\. )Miben segíthetek\?", "N", 14, ["Mit tehetek önért?", "Hallgatom.", "Miben lehetek a segítségére?", "Mondja, kérem."]),
]


def cap(src, new):
    return new[0].upper() + new[1:] if src[:1].isupper() else new[0].lower() + new[1:] if new[:1].isupper() and not src[:1].isupper() else new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    files = sorted(glob.glob(str(ROOT / "data/raw_dsl/batch1[6-9]*.txt")) + glob.glob(str(ROOT / "data/raw_dsl/batch2*.txt")))
    texts = {f: open(f, encoding="utf-8").read().split("\n") for f in files}
    for pat, cls, keep, var in RULES:
        rx = re.compile(pat, re.I | re.M)
        n = 0
        changed = 0
        for f in files:
            lab = None
            L = texts[f]
            for i, line in enumerate(L):
                if line.startswith("==="):
                    lab = line[4]
                    continue
                if not line.startswith("R ") or lab != cls:
                    continue
                m = re.match(r"^R (?:\[[^\]]*\] )?", line)
                head, body = line[:m.end()], line[m.end():]

                def sub(mm):
                    nonlocal n, changed
                    n += 1
                    if n <= keep:
                        return mm.group(0)
                    new = var[(n - keep - 1) % len(var)]
                    changed += 1
                    return cap(mm.group(0), new)
                nb = rx.sub(sub, body)
                if nb != body:
                    if not a.apply:
                        print(f"  {Path(f).stem}: …{nb[max(0, len(nb) - 110):]}")
                    L[i] = head + nb
        print(f"[{cls}] {pat!r}: {n} előfordulás, {changed} csere")
    if a.apply:
        for f in files:
            open(f, "w", encoding="utf-8").write("\n".join(texts[f]))
        print("kiírva")


if __name__ == "__main__":
    main()
