"""H-REAL előkészítése nyilvános, valódi emberi hangfelvételekből (24-es doksi 2.2; 29-es doksi a protokoll).

A rendszer megszólalásokra bontott párbeszédet vár (ki a távoli fél, ki az ügyfél). Egy letöltött felvételen ez nincs
meg, ezért a folyamat:

  0. Te: a kiválasztott részleteket kivágod ide: holdout/REAL/src/<id>.wav (bármilyen mintavétel, mono vagy sztereó),
     és kitöltöd a holdout/REAL/sources.csv-t (a fejlécet a `init` parancs írja).
  1. py scripts/real_prep.py init        → mappák + sources.csv-sablon
  2. py scripts/real_prep.py audio       → src/*.wav → audio/<id>.wav: ugyanaz a telefonlánc, mint a DEV-é
                                            (300–3400 Hz, 8 kHz, μ-law vagy AMR oda-vissza, 16 kHz), hangerő-normalizálva;
                                            a kodek osztályonként váltakozik, hogy ne legyen címkejel
  3. py scripts/real_prep.py segment     → whisper időbélyegekkel → segments/<id>.csv (start;end;speaker;text)
     Te: minden sor speaker oszlopába R (távoli fél: a hívó csaló / az ügyintéző) vagy U (az ügyfél, akit védünk);
         X = nem kell (pl. bennmaradt narráció). A határokat (start/end) javíthatod, sorokat összevonhatsz.
  4. py scripts/real_prep.py build       → turnönkénti ASR (mint a run_asr) → raw/real.jsonl + asr/*.jsonl + meta.jsonl
                                            + ellenőrző riport (CSAK számok, szöveg nélkül)
  5. py scripts/seal_holdout.py REAL     → pecsét. Ezután semmi nem változhat, és a detektor csak a befagyasztott
                                            modellel, egyszer futhat rá (score_holdout.py REAL).

FONTOS: a detektort (train_*/score_* szkriptek) a pecsét ELŐTT soha ne futtasd ezekre a klipekre – a kiválasztást
nem befolyásolhatja, hogy a modell mit mond rájuk. Ez a szkript csak beszédfelismerést futtat, detektort nem.
A holdout/REAL nem kerül a Kaggle-csomagba és a nyilvános tárolóba sem (csak a kivonatok és az összesített számok).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "holdout" / "REAL"
COLS = ["id", "label", "scenario", "initiated_by", "outcome", "kind", "source", "url", "start", "end", "speakers", "notes"]
HELP = {
    "id": "real_scam_01 … / real_legit_01 … (a src/<id>.wav neve)",
    "label": "scam | legit",
    "scenario": "a taxonómia kódja (S01–S14 / N01–N13), ha egyértelmű; különben S00 / N00",
    "initiated_by": "remote (a távoli fél hívta az ügyfelet) | user (az ügyfél hívott)",
    "outcome": "a hívás kimenete a validate_dialogs OUTCOMES listájából : user_complied | partially_complied | user_refused | user_hung_up | call_ended_normally",
    "kind": "eredeti (valódi hívás felvétele) | eljatszott (szerepjáték, rekonstrukció, oktatóvideó)",
    "source": "a közzétevő (pl. police.hu, MNB, bank, oktatóvideó)",
    "url": "a forrás címe",
    "start": "a kivágott rész eleje (pp:mm)",
    "end": "a kivágott rész vége (pp:mm)",
    "speakers": "hány különböző beszélő hallható",
    "notes": "bármi (pl. zaj, vágás)",
}


def loudnorm_peak(y: np.ndarray, target_dbfs: float = -20.0, peak: float = 0.95) -> np.ndarray:
    """Hangerő-egységesítés: RMS → −20 dBFS, csúcs ≤ 0,95 (a forrásvideók eltérő hangereje ne legyen jel)."""
    rms = float(np.sqrt(np.mean(y ** 2))) or 1e-9
    y = y * (10 ** (target_dbfs / 20) / rms)
    m = float(np.max(np.abs(y))) or 1.0
    return y * (peak / m) if m > peak else y


def taxonomy_codes():
    import yaml
    tax = yaml.safe_load(open(ROOT / "data_spec" / "taxonomy.yaml", encoding="utf-8"))
    return set(tax.get("scam_scenarios", {})) | set(tax.get("legit_scenarios", {}))


def read_sources():
    p = BASE / "sources.csv"
    if not p.exists():
        sys.exit("Nincs holdout/REAL/sources.csv – előbb: py scripts/real_prep.py init")
    with p.open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f, delimiter=";") if (r.get("id") or "").strip() and not r["id"].startswith("#")]
    return rows


def cmd_init(_):
    for sub in ("src", "audio", "segments", "raw", "asr"):
        (BASE / sub).mkdir(parents=True, exist_ok=True)
    p = BASE / "sources.csv"
    if p.exists():
        print("sources.csv már létezik – nem írom felül.")
    else:
        with p.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(COLS)
            w.writerow(["# " + HELP[c] if c == "id" else HELP[c] for c in COLS])
        print(f"Kész: {p}  (pontosvesszővel tagolt; a # kezdetű sor csak magyarázat, maradhat)")
    print("A kivágott hangokat ide tedd: holdout/REAL/src/<id>.wav")


def cmd_audio(_):
    from make_audio import read_wav, telephone, write_wav
    rows = read_sources()
    seen = {"scam": 0, "legit": 0}
    meta = []
    with tempfile.TemporaryDirectory() as td:
        for r in sorted(rows, key=lambda r: r["id"]):
            src = BASE / "src" / f"{r['id']}.wav"
            if not src.exists():
                print(f"HIÁNYZIK: {src}")
                continue
            x, sr = read_wav(str(src))
            codec = ("mulaw", "amr")[seen[r["label"]] % 2]
            seen[r["label"]] += 1
            y = telephone(x, sr, codec, Path(td))
            y = loudnorm_peak(y)
            write_wav(BASE / "audio" / f"{r['id']}.wav", y, 16000)
            meta.append({"id": r["id"], "codec": codec, "duration": round(len(y) / 16000, 2)})
            print(f"{r['id']}: {len(y) / 16000:.1f} mp, {codec}")
    (BASE / "audio" / "meta_codec.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def whisper():
    from faster_whisper import WhisperModel
    from run_asr import default_model
    m = default_model()
    if not m:
        sys.exit("Nincs helyi ASR-modell (models/asr/whisper-*-hu-ct2).")
    return WhisperModel(m, device="cpu", compute_type="int8"), m


def cmd_segment(a):
    from make_audio import read_wav
    model, _ = whisper()
    for r in read_sources():
        wav = BASE / "audio" / f"{r['id']}.wav"
        out = BASE / "segments" / f"{r['id']}.csv"
        if not wav.exists():
            print(f"HIÁNYZIK: {wav} (előbb: audio)")
            continue
        if out.exists() and not a.overwrite:
            print(f"{out.name}: már megvan (felülírás: --overwrite)")
            continue
        x, _ = read_wav(str(wav))
        segs, _ = model.transcribe(x, language="hu", beam_size=1, vad_filter=True, condition_on_previous_text=False)
        with out.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["start", "end", "speaker", "text"])
            n = 0
            for s in segs:
                w.writerow([f"{s.start:.2f}", f"{s.end:.2f}", "", s.text.strip()])
                n += 1
        print(f"{out.name}: {n} szakasz – töltsd ki a speaker oszlopot (R / U / X)")


def merged_turns(rows):
    """Egymást követő azonos beszélős sorok összevonása egy megszólalássá; X-sorok kihagyva."""
    turns = []
    for r in rows:
        sp = (r.get("speaker") or "").strip().upper()
        if sp == "X":
            continue
        if sp not in ("R", "U"):
            raise ValueError(f"érvénytelen speaker: {sp!r} (R / U / X kell)")
        st, en = float(r["start"]), float(r["end"])
        if en <= st:
            raise ValueError(f"end ≤ start ({st}–{en})")
        if turns and turns[-1]["sp"] == sp:
            turns[-1]["end"] = en
        else:
            turns.append({"sp": sp, "start": st, "end": en})
    return turns


def cmd_build(a):
    from make_audio import read_wav
    codes = taxonomy_codes()
    rows = read_sources()
    errs, dialogs, asr_rows, metas = [], [], [], []
    model = model_name = None
    for r in rows:
        rid = r["id"].strip()
        lab = r["label"].strip()
        if lab not in ("scam", "legit"):
            errs.append(f"{rid}: label = scam | legit")
            continue
        sc = r["scenario"].strip()
        if sc not in codes and sc not in ("S00", "N00"):
            errs.append(f"{rid}: ismeretlen forgatókönyv-kód {sc}")
        if (lab == "scam") != sc.startswith("S"):
            errs.append(f"{rid}: a címke és a forgatókönyv-kód betűje ellentmond ({lab} / {sc})")
        if r["initiated_by"].strip() not in ("remote", "user"):
            errs.append(f"{rid}: initiated_by = remote | user")
        from validate_dialogs import OUTCOMES
        if r["outcome"].strip() not in OUTCOMES:
            errs.append(f"{rid}: outcome a következők egyike: {sorted(OUTCOMES)}")
        if r["kind"].strip() not in ("eredeti", "eljatszott"):
            errs.append(f"{rid}: kind = eredeti | eljatszott")
        segf = BASE / "segments" / f"{rid}.csv"
        wav = BASE / "audio" / f"{rid}.wav"
        if not segf.exists() or not wav.exists():
            errs.append(f"{rid}: hiányzik a segments/{rid}.csv vagy az audio/{rid}.wav")
            continue
        with segf.open(encoding="utf-8-sig") as f:
            try:
                turns = merged_turns(list(csv.DictReader(f, delimiter=";")))
            except ValueError as e:
                errs.append(f"{rid}: {e}")
                continue
        nr = sum(t["sp"] == "R" for t in turns)
        if nr < 2 or len(turns) < 3:
            errs.append(f"{rid}: túl kevés megszólalás (összes {len(turns)}, távoli fél {nr}; kell ≥ 3 / ≥ 2)")
            continue
        if model is None:
            model, model_name = whisper()
        x, sr = read_wav(str(wav))
        dt, at = [], []
        for i, t in enumerate(turns):
            seg = x[int(max(0, t["start"] - 0.1) * sr): int((t["end"] + 0.1) * sr)]
            out, _ = model.transcribe(seg, language="hu", beam_size=1, vad_filter=False, condition_on_previous_text=False)
            hyp = " ".join(s.text.strip() for s in out).strip()
            if not hyp:
                errs.append(f"{rid}: a(z) {i}. megszólalás átirata üres ({t['start']:.1f}–{t['end']:.1f} mp) – "
                            f"igazítsd a határokat, vagy jelöld X-szel")
            spk = "remote" if t["sp"] == "R" else "user"
            dt.append({"i": i, "speaker": spk, "text": hyp, "tags": []})
            at.append({"i": i, "speaker": spk, "asr_text": hyp, "wer": None})
        d = {"id": rid, "label": lab, "scenario": sc, "initiated_by": r["initiated_by"].strip(),
             "outcome": r["outcome"].strip(), "variant": {"source_kind": r["kind"].strip(), "source": r["source"].strip()},
             "turns": dt, "critical_turn": None,
             "note": "H-REAL: a 'text' a gépi átirat (nincs kézi referencia), a megszólalás-határok kézzel jelölve"}
        dialogs.append(d)
        asr_rows.append({"id": rid, "model": model_name, "turns": at})
        metas.append({"id": rid, "label": lab, "duration": round(len(x) / sr, 2), "n_turns": len(turns),
                      "words": sum(len(t["text"].split()) for t in dt), "speakers": r["speakers"].strip(),
                      "kind": r["kind"].strip()})
    if errs:
        print("HIBÁK – javítsd, és futtasd újra (semmi nem íródott ki):")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    (BASE / "raw" / "real.jsonl").write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dialogs), encoding="utf-8")
    (BASE / "asr" / f"{Path(model_name).name}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in asr_rows), encoding="utf-8")
    (BASE / "meta.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in metas), encoding="utf-8")
    report(metas)


def report(metas):
    """Csak számok – a hívások szövege nem jelenik meg."""
    by = {"scam": [m for m in metas if m["label"] == "scam"], "legit": [m for m in metas if m["label"] == "legit"]}
    print(f"\nH-REAL: {len(metas)} hívás – csalás {len(by['scam'])}, valódi {len(by['legit'])}")
    for k in ("duration", "words", "n_turns"):
        a = np.mean([m[k] for m in by["scam"]]) if by["scam"] else float("nan")
        b = np.mean([m[k] for m in by["legit"]]) if by["legit"] else float("nan")
        ratio = a / b if b else float("nan")
        flag = "OK" if 0.8 <= ratio <= 1.25 else "ELTÉR > 20% – vágd egységesebbre"
        print(f"  átlagos {k:<9}: csalás {a:7.1f} | valódi {b:7.1f} | arány {ratio:.2f}  {flag}")
    for lab in ("scam", "legit"):
        kinds = {}
        for m in by[lab]:
            kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
        print(f"  forrás-típus ({lab}): {kinds}")
    if any(len(v) < 8 for v in by.values()):
        print("  FIGYELEM: osztályonként legalább 8–10 hívás kell, különben a Wilson-CI használhatatlanul széles.")
    print("Ha minden rendben: py scripts\\seal_holdout.py REAL")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init")
    sp.add_parser("audio")
    s = sp.add_parser("segment")
    s.add_argument("--overwrite", action="store_true")
    sp.add_parser("build")
    a = ap.parse_args()
    {"init": cmd_init, "audio": cmd_audio, "segment": cmd_segment, "build": cmd_build}[a.cmd](a)


if __name__ == "__main__":
    main()
