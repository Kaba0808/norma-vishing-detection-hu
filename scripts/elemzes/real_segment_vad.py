"""H-REAL – szakaszolás a beszélőjelöléshez, VAD-szünetek mentén (a real_prep.py segment helyett).

Miért kell: a magyarra finomhangolt whisper-small nem ad használható időbélyeget, ezért a `real_prep.py segment`
~30 mp-es ablakokat ír ki (medián szakaszhossz 30,0 mp). Egy ilyen sorban mindkét beszélő benne van, így az R/U
jelölés nem lehetséges, és a hosszú ablakokon szövegvesztés is fellép.

Mit csinál: a Silero VAD (faster-whisper beépített) a szünetek mentén rövid beszédszakaszokra bontja az
audio/<id>.wav-ot, és minden szakaszt külön ír át, PONTOSAN azokkal a beállításokkal, amelyekkel a
`real_prep.py build` és a `run_asr.py` dolgozik (language=hu, beam_size=1, vad_filter=False,
condition_on_previous_text=False). A kimenet formátuma azonos: segments/<id>.csv (start;end;speaker;text).

Ez csak a jelölést segítő előfeldolgozás: a detektor bemenetét továbbra is a `real_prep.py build` állítja elő
a kézzel jelölt határokból, a befagyasztott ASR-beállításokkal. A szkript a scripts/elemzes mappában van, ezért
a `freeze_model --verify` hash-ét nem érinti. Detektort nem futtat, és szöveget nem ír a konzolra.

Futtatás (a projekt gyökeréből):  py scripts\\elemzes\\real_segment_vad.py [--forditva] [--szalak N]
Csak azokat a fájlokat írja felül, amelyekben a speaker oszlop még teljesen üres, és kihagyja a már VAD-dal
szakaszolt fájlokat (minden szakasz ≤ 12,5 mp). Két ablakban párhuzamosan is futtatható: az egyik elölről,
a másik --forditva hátulról halad.
"""
from __future__ import annotations
import argparse
import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from real_prep import BASE, read_sources                   # noqa: E402
from run_asr import default_model                           # noqa: E402
from make_audio import read_wav                              # noqa: E402
from faster_whisper.vad import VadOptions, get_speech_timestamps   # noqa: E402

VAD = VadOptions(threshold=0.4, min_speech_duration_ms=250, max_speech_duration_s=12.0,
                 min_silence_duration_ms=350, speech_pad_ms=120)


def untouched(p: Path) -> bool:
    if not p.exists():
        return True
    with p.open(encoding="utf-8-sig") as f:
        return all(not (r.get("speaker") or "").strip() for r in csv.DictReader(f, delimiter=";"))


def vad_done(p: Path) -> bool:
    if not p.exists():
        return False
    with p.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    return bool(rows) and max(float(r["end"]) - float(r["start"]) for r in rows) <= 12.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forditva", action="store_true", help="hátulról elölre (második ablakhoz)")
    ap.add_argument("--szalak", type=int, default=max(1, (os.cpu_count() or 4) // 2))
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    name = default_model()
    if not name:
        sys.exit("Nincs helyi ASR-modell (models/asr/whisper-*-hu-ct2).")
    model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=a.szalak)
    print(f"ASR: {Path(name).name}; szálak: {a.szalak}; irány: {'hátulról' if a.forditva else 'elölről'}; VAD: {VAD}")
    srcs = read_sources()
    for r in (reversed(srcs) if a.forditva else srcs):
        rid = r["id"].strip()
        wav = BASE / "audio" / f"{rid}.wav"
        out = BASE / "segments" / f"{rid}.csv"
        if not wav.exists():
            print(f"{rid}: HIÁNYZIK az audio/{rid}.wav")
            continue
        if not untouched(out):
            print(f"{rid}: kihagyva – már van benne beszélőjelölés")
            continue
        if vad_done(out):
            print(f"{rid}: kihagyva – már szakaszolva")
            continue
        x, sr = read_wav(str(wav))
        chunks = get_speech_timestamps(x, vad_options=VAD, sampling_rate=sr)
        rows, empty = [], 0
        for c in chunks:
            a = x[c["start"]:c["end"]]
            segs, _ = model.transcribe(a, language="hu", beam_size=1, vad_filter=False,
                                       condition_on_previous_text=False)
            hyp = " ".join(s.text.strip() for s in segs).strip()
            if not hyp:
                empty += 1
                continue
            rows.append([f"{c['start'] / sr:.2f}", f"{c['end'] / sr:.2f}", "", hyp])
        tmp = out.with_suffix(f".{os.getpid()}.tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["start", "end", "speaker", "text"])
            w.writerows(rows)
        tmp.replace(out)
        cov = sum(float(b) - float(a) for a, b, _, _ in rows)
        med = sorted(float(b) - float(a) for a, b, _, _ in rows)[len(rows) // 2] if rows else 0.0
        print(f"{rid}: {len(rows)} szakasz, medián {med:.1f} mp, lefedett {cov:.0f}/{len(x) / sr:.0f} mp, "
              f"üres átiratú (elhagyva) {empty}")


if __name__ == "__main__":
    main()
