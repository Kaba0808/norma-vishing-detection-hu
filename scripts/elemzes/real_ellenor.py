"""H-REAL – a gépi szerepjelölés pontosságának ellenőrzése vak kézi mintán (protokoll v1.6).

Futtatás a projekt gyökeréből, az `real_auto_label.py alkalmaz` UTÁN és a `build` ELŐTT vagy után (a pecsét előtt):
    py scripts\\elemzes\\real_ellenor.py
Rögzített véletlen mag (20261123) alapján 5 befogadott fájlból fájlonként 20 sort választ. Minden sort lejátszik,
kiírja a gépi átiratot, de a GÉPI JELÖLÉST NEM mutatja – te mondod meg: r / u / x (? = nem eldönthető, h = újra,
q = kilépés; folytatáskor a már megválaszoltakat kihagyja). A végén kiírja az egyezési arányt (csak számok);
az eredmény a holdout/REAL/ellenor_naplo.csv-be kerül, és a riportban közöljük. A jelöléseken NEM változtat.
"""
from __future__ import annotations
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from real_prep import BASE                                   # noqa: E402
from real_jelolo import key, play, read_wav, load_seg       # noqa: E402

SEED, NFILES, NROWS = 20261123, 5, 20
LOG = BASE / "ellenor_naplo.csv"


def main():
    nap = list(csv.DictReader((BASE / "auto_naplo.csv").open(encoding="utf-8-sig"), delimiter=";"))
    inc = sorted(n["id"] for n in nap if n["befogadva"] == "igen")
    rnd = random.Random(SEED)
    files = sorted(rnd.sample(inc, min(NFILES, len(inc))))
    done = {}
    if LOG.exists():
        for r in csv.DictReader(LOG.open(encoding="utf-8-sig"), delimiter=";"):
            done[(r["id"], r["sor"])] = r
    new = not LOG.exists()
    with LOG.open("a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if new:
            w.writerow(["id", "sor", "gepi", "kezi"])
        for rid in files:
            rows = load_seg(BASE / "segments" / f"{rid}.csv")
            x, sr = read_wav(BASE / "audio" / f"{rid}.wav")
            pick = sorted(rnd.sample(range(len(rows)), min(NROWS, len(rows))))
            for i in pick:
                if (rid, str(i)) in done:
                    continue
                r = rows[i]
                a, b = float(r["start"]), float(r["end"])
                print(f"\n{rid}  sor {i + 1}/{len(rows)}  {a:.1f}–{b:.1f} mp\n   {r.get('text', '')}")
                play(x, sr, a, b)
                while True:
                    k = key("Ki beszél? r = távoli fél, u = ügyfél, x = nem hívásrész, ? = nem eldönthető, h = újra, q = kilépés > ")
                    if k == "h":
                        play(x, sr, a, b); continue
                    if k == "q":
                        print("Mentve, folytatás ugyanezzel a paranccsal."); return
                    if k in ("r", "u", "x", "?"):
                        w.writerow([rid, i, r["speaker"].strip().upper(), k.upper()]); f.flush()
                        done[(rid, str(i))] = {"gepi": r["speaker"].strip().upper(), "kezi": k.upper()}
                        break
    ok = [d for d in done.values() if d["kezi"] != "?"]
    agree = sum(d["gepi"] == d["kezi"] for d in ok)
    print(f"\nEllenőrzött sorok: {len(done)} (ebből eldönthető {len(ok)}); egyezés: {agree}/{len(ok)}"
          f" = {100 * agree / max(1, len(ok)):.1f}%")
    acc = agree / max(1, len(ok))
    print("DÖNTÉS (v1.7, előre rögzítve):", "MEGFELEL (≥ 85%) – mehet a build" if acc >= 0.85 and len(ok) >= 80
          else "NEM FELEL MEG – a gépi jelölés nem használható, kézi jelölés következik (real_jelolo.py)")
    for g in "RUX":
        print("  gépi", g, "→ kézi:", {k: sum(1 for d in ok if d['gepi'] == g and d['kezi'] == k) for k in "RUX"})


if __name__ == "__main__":
    main()
