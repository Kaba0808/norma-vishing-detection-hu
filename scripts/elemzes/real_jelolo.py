"""H-REAL – beszélőjelölő segédprogram (R / U / X), hanglejátszással.

Futtatás a projekt gyökeréből:
    py scripts\\elemzes\\real_jelolo.py                    → a következő befejezetlen fájl
    py scripts\\elemzes\\real_jelolo.py real_A1_scam_03    → egy adott fájl (újranyitás / javítás)

Soronként lejátssza a szakaszt (audio/<id>.wav), kiírja a gépi átiratot, és egy billentyűvel jelölsz:
    r = távoli fél (a hívó csaló / az ügyintéző, a cég oldala)      u = ügyfél (akit védünk)
    x = nem kell (narráció, riporter, zene, hívás utáni rész, érthetetlen, nem szétválasztható keverék)
    Enter / szóköz = ugyanaz, mint az előző sor      h = újrajátszás      v = kettévágás (két beszélő egy sorban)
    b = vissza egy sort      n = a teljes fájl kizárása (indokkal)      q = mentés és kilépés      ? = súgó
Minden billentyű után ment (segments/<id>.csv). A fájl végén rákérdez az initiated_by / outcome / befogadás
adatokra, és a holdout/REAL/jeloles_naplo.csv-be írja. A sources.csv-t NEM módosítja – azt a napló alapján
egy külön lépésben frissítjük. Detektort nem futtat.
"""
from __future__ import annotations
import csv
import datetime as dt
import os
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from real_prep import BASE, read_sources      # noqa: E402
from validate_dialogs import OUTCOMES        # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

WIN = os.name == "nt"
if WIN:
    import msvcrt
    import winsound

NAPLO = BASE / "jeloles_naplo.csv"
NCOLS = ["id", "befogadva", "indok", "initiated_by", "outcome", "R_db", "U_db", "X_db", "megjegyzes", "ido"]
OUT_LIST = ["user_refused", "user_hung_up", "partially_complied", "user_complied", "call_ended_normally"]
assert set(OUT_LIST) == set(OUTCOMES)
MAX_SOR = 60   # v1.9: fájlonként csak az első 60 szakasz kap R/U/X jelölést, a többi automatikusan X
SUGO = __doc__.split("Soronként")[1].split("A fájl végén")[0]


def key(prompt: str = "") -> str:
    print(prompt, end="", flush=True)
    if WIN:
        c = msvcrt.getwch()
        if c in ("\x00", "\xe0"):
            msvcrt.getwch()
            return ""
        print()
        return "\r" if c in ("\r", "\n") else c.lower()
    s = input()
    return s[:1].lower() if s else "\r"


def play(x: np.ndarray, sr: int, a: float, b: float) -> None:
    if not WIN:
        return
    seg = x[int(max(0, a - 0.1) * sr): int((b + 0.1) * sr)]
    fd, p = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        with wave.open(p, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
            wf.writeframes((np.clip(seg, -1, 1) * 32767).astype(np.int16).tobytes())
        winsound.PlaySound(p, winsound.SND_FILENAME)
    finally:
        try:
            os.remove(p)
        except OSError:
            pass


def read_wav(p: Path):
    with wave.open(str(p), "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        x = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    return x, sr


def load_seg(p: Path):
    with p.open(encoding="utf-8-sig") as f:
        return [dict(r) for r in csv.DictReader(f, delimiter=";")]


def save_seg(p: Path, rows) -> None:
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["start", "end", "speaker", "text"])
        for r in rows:
            w.writerow([r["start"], r["end"], r.get("speaker", ""), r.get("text", "")])
    tmp.replace(p)


def load_naplo() -> dict:
    if not NAPLO.exists():
        return {}
    with NAPLO.open(encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f, delimiter=";")}


def save_naplo(entry: dict) -> None:
    d = load_naplo()
    d[entry["id"]] = entry
    tmp = NAPLO.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=NCOLS, delimiter=";")
        w.writeheader()
        for k in sorted(d):
            w.writerow({c: d[k].get(c, "") for c in NCOLS})
    tmp.replace(NAPLO)


def turn_counts(rows):
    """A build-del azonos összevonás: egymást követő azonos R/U sorok = egy megszólalás, X kihagyva."""
    seq = [r["speaker"].strip().upper() for r in rows if r.get("speaker", "").strip().upper() in ("R", "U")]
    merged = [s for i, s in enumerate(seq) if i == 0 or s != seq[i - 1]]
    nx = sum(r.get("speaker", "").strip().upper() == "X" for r in rows)
    return merged.count("R"), merged.count("U"), nx


def finish(rid: str, src: dict, rows, excluded_reason: str | None = None) -> None:
    nr, nu, nx = turn_counts(rows)
    print(f"\n=== {rid} vége: {nr} távoli (R) és {nu} ügyfél (U) megszólalás, {nx} X-sor ===")
    if excluded_reason is not None:
        e = {"id": rid, "befogadva": "nem", "indok": excluded_reason, "initiated_by": "", "outcome": "",
             "R_db": nr, "U_db": nu, "X_db": nx, "megjegyzes": "", "ido": dt.datetime.now().isoformat(timespec="minutes")}
        save_naplo(e)
        print("Naplózva: kizárva.")
        return
    if nr < 2 or nr + nu < 3:
        print("A szabály szerint (≥ 3 megszólalás, ebből ≥ 2 távoli fél) ez a fájl KIESIK.")
        e = {"id": rid, "befogadva": "nem", "indok": f"túl kevés megszólalás ({nr + nu}, R={nr})", "initiated_by": "",
             "outcome": "", "R_db": nr, "U_db": nu, "X_db": nx, "megjegyzes": "",
             "ido": dt.datetime.now().isoformat(timespec="minutes")}
        save_naplo(e)
        return
    ib0 = (src.get("initiated_by") or "remote").strip()
    while True:
        k = key(f"Ki kezdeményezte a hívást? [r] távoli fél / [u] ügyfél (Enter = {ib0}): ")
        if k in ("r", "u", "\r"):
            ib = {"r": "remote", "u": "user", "\r": ib0}[k]
            break
    print("Hogyan végződött a hívás?")
    for i, o in enumerate(OUT_LIST, 1):
        print(f"  {i} = {o}")
    oc0 = (src.get("outcome") or "").strip() or ("user_refused" if src.get("label") == "scam" else "call_ended_normally")
    while True:
        k = key(f"Szám (Enter = {oc0}): ")
        if k == "\r":
            oc = oc0
            break
        if k.isdigit() and 1 <= int(k) <= len(OUT_LIST):
            oc = OUT_LIST[int(k) - 1]
            break
    while True:
        k = key("Befogadod (valódi/eljátszott kétszereplős telefonhívás, a protokoll szerint)? [i] igen / [n] nem: ")
        if k in ("i", "n"):
            break
    indok = "" if k == "i" else input("A kizárás oka (pl. duplikátum: real_A2_scam_06; elfogási videó, nincs hívás): ").strip()
    megj = input("Megjegyzés (pl. zajos, sípolt nevek; Enter = semmi): ").strip()
    save_naplo({"id": rid, "befogadva": "igen" if k == "i" else "nem", "indok": indok, "initiated_by": ib,
                "outcome": oc, "R_db": nr, "U_db": nu, "X_db": nx, "megjegyzes": megj,
                "ido": dt.datetime.now().isoformat(timespec="minutes")})
    print("Naplózva.")


def label_file(rid: str, src: dict) -> bool:
    """True = folytatható a következő fájllal, False = kilépés."""
    segp = BASE / "segments" / f"{rid}.csv"
    wavp = BASE / "audio" / f"{rid}.wav"
    if not segp.exists() or not wavp.exists():
        print(f"{rid}: hiányzik a segments/ vagy az audio/ fájl – kihagyva")
        return True
    rows = load_seg(segp)
    x, sr = read_wav(wavp)
    print(f"\n##### {rid}  ({src.get('label')}, {src.get('kind')}, {len(x) / sr:.0f} mp, {len(rows)} sor) #####")
    print("Súgó: ? | r = távoli fél, u = ügyfél, x = nem kell, Enter = mint előbb, h = újra, v = vágás, "
          "b = vissza, n = fájl kizárása, q = kilépés")
    i = next((j for j, r in enumerate(rows) if not r.get("speaker", "").strip()), len(rows))
    while i < len(rows):
        if i >= MAX_SOR:
            for rr in rows[MAX_SOR:]:
                rr["speaker"] = "X"
            save_seg(segp, rows)
            print(f"\n(A {MAX_SOR}. sor után a többi automatikusan X – protokoll v1.9)")
            break
        r = rows[i]
        a, b = float(r["start"]), float(r["end"])
        prev = rows[i - 1]["speaker"].strip().upper() if i > 0 else ""
        print(f"\n[{i + 1}/{len(rows)}] {a:.1f}–{b:.1f} mp  (előző: {prev or '–'})")
        print(f"   {r.get('text', '')}")
        play(x, sr, a, b)
        while True:
            k = key("> ")
            if k in ("r", "u", "x"):
                r["speaker"] = k.upper(); save_seg(segp, rows); i += 1; break
            if k in ("\r", " "):
                if not prev:
                    print("   (nincs előző jelölés – r / u / x)"); continue
                r["speaker"] = prev; save_seg(segp, rows); i += 1; break
            if k == "h":
                play(x, sr, a, b); continue
            if k == "b":
                if i > 0:
                    i -= 1; rows[i]["speaker"] = ""; save_seg(segp, rows)
                break
            if k == "v":
                s = input(f"   Hol váltanak a beszélők? (mp, {a:.1f} és {b:.1f} között, pl. {(a + b) / 2:.1f}): ").strip()
                try:
                    t = float(s.replace(",", "."))
                except ValueError:
                    print("   érvénytelen szám"); continue
                if not a + 0.2 < t < b - 0.2:
                    print("   a vágási pontnak a szakaszon belül kell lennie"); continue
                txt = r.get("text", "")
                rows[i:i + 1] = [{"start": f"{a:.2f}", "end": f"{t:.2f}", "speaker": "", "text": txt + " [1. fele]"},
                                 {"start": f"{t:.2f}", "end": f"{b:.2f}", "speaker": "", "text": txt + " [2. fele]"}]
                save_seg(segp, rows)
                print("   Kettévágva – most jelöld külön a két felét (a szöveg csak tájékoztató, a build újra átírja).")
                break
            if k == "n":
                ok = key("   Biztosan kizárod az EGÉSZ fájlt? [i/n] ")
                if ok == "i":
                    reason = input("   Indok (pl. elfogási videó, nincs telefonhívás; duplikátum: real_A2_scam_06): ").strip()
                    for rr in rows:
                        if not rr.get("speaker", "").strip():
                            rr["speaker"] = "X"
                    save_seg(segp, rows)
                    finish(rid, src, rows, excluded_reason=reason or "kizárva")
                    return True
                continue
            if k == "q":
                print("Mentve. Folytatás: ugyanezzel a paranccsal.")
                return False
            if k == "?":
                print(SUGO); continue
    finish(rid, src, rows)
    return True


def main():
    srcs = {r["id"].strip(): r for r in read_sources()}
    if len(sys.argv) > 1:
        rid = sys.argv[1].strip()
        if rid not in srcs:
            sys.exit(f"Nincs ilyen azonosító a sources.csv-ben: {rid}")
        label_file(rid, srcs[rid])
        return
    naplo = load_naplo()
    for rid in sorted(srcs):
        if rid in naplo:
            continue
        if not label_file(rid, srcs[rid]):
            return
        k = key("\nJöhet a következő fájl? [Enter] igen / [q] kilépés: ")
        if k == "q":
            return
    print("Minden fájl naplózva van a jeloles_naplo.csv-ben.")


if __name__ == "__main__":
    main()
