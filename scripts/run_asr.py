"""Turn-szintű beszédfelismerés a telefonminőségű hangon (faster-whisper).

Minden turnt a meta.jsonl-ben rögzített határok szerint vág ki, és külön írja át
(ez modellezi a valós idejű, megszólalásonkénti feldolgozást).

Kimenet: data/asr/<modellnév>.jsonl  –  dialógusonként a turnök ASR-szövege, WER/CER és valós idejű tényező (RTF)

Használat (laptop, CPU):
    py scripts/run_asr.py --limit 5
    py scripts/run_asr.py --model models/asr/whisper-base-hu-ct2
Kaggle (GPU):
    python scripts/run_asr.py --device cuda --compute-type float16
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")  # lejárt mentett token ne okozzon 401-et
ASR_DIR = ROOT / "models" / "asr"


def default_model() -> str | None:
    """Az első helyben konvertált modell: small > base > turbo."""
    for size in ("small", "base", "turbo"):
        p = ASR_DIR / f"whisper-{size}-hu-ct2"
        if (p / "model.bin").exists():
            return str(p)
    return None


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x, sr


def norm_words(s: str) -> list[str]:
    s = re.sub(r"[^\wáéíóöőúüű ]", " ", s.lower())
    return s.split()


def edit_distance(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default=str(ROOT / "data" / "audio" / "meta.jsonl"))
    ap.add_argument("--dialogs", default=f"{ROOT / 'data' / 'raw' / '*.jsonl'};{ROOT / 'data' / 'adv' / '*.jsonl'}",
                    help="párbeszédfájlok mintái ';'-vel elválasztva")
    ap.add_argument("--model", default=None,
                    help="helyi CT2-mappa (alapból a models/asr alatti első) vagy Hugging Face repo")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--beam", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out-dir", default=str(ROOT / "data" / "asr"),
                    help="az átirat-fájl mappája (holdoutnál: holdout/HX/asr – a data/ mappán kívül)")
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    if args.model is None:
        args.model = default_model()
        if args.model is None:
            raise SystemExit("Nincs még ASR-modell. Futtasd előbb: py scripts\\get_asr_model.py")

    refs = {}
    for f in [f for pat in args.dialogs.split(";") for f in glob.glob(pat)]:
        for l in Path(f).read_text(encoding="utf-8").splitlines():
            if l.strip():
                d = json.loads(l)
                refs[d["id"]] = d
    metas = [json.loads(l) for l in Path(args.meta).read_text(encoding="utf-8").splitlines() if l.strip()]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / (Path(args.model).name.replace("/", "__") + ".jsonl")
    done = set()
    if out_path.exists():
        done = {json.loads(l)["id"] for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()}
    todo = [m for m in metas if m["id"] not in done]
    if args.limit:
        todo = todo[: args.limit]

    print(f"Modell betöltése: {args.model} ({args.device}, {args.compute_type})")
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type, cpu_threads=args.threads)

    tot_audio = tot_proc = 0.0
    tot_err_w = tot_ref_w = tot_err_c = tot_ref_c = 0
    with out_path.open("a", encoding="utf-8") as fo:
        for k, m in enumerate(todo, 1):
            x, sr = read_wav(Path(args.meta).parent / f"{m['id']}.wav")   # a hang a meta.jsonl mellett
            ref_turns = refs[m["id"]]["turns"]
            turns = []
            for seg in m["segments"]:
                a = x[int(max(0, seg["start"] - 0.1) * sr): int((seg["end"] + 0.1) * sr)]
                t0 = time.perf_counter()
                segments, _ = model.transcribe(a, language="hu", beam_size=args.beam, vad_filter=False,
                                               condition_on_previous_text=False)
                hyp = " ".join(s.text.strip() for s in segments).strip()
                proc = time.perf_counter() - t0
                ref = ref_turns[seg["i"]]["text"]
                rw, hw = norm_words(ref), norm_words(hyp)
                ew = edit_distance(rw, hw)
                ec = edit_distance(list(" ".join(rw)), list(" ".join(hw)))
                tot_err_w += ew
                tot_ref_w += len(rw)
                tot_err_c += ec
                tot_ref_c += len(" ".join(rw))
                tot_audio += len(a) / sr
                tot_proc += proc
                turns.append({"i": seg["i"], "speaker": seg["speaker"], "asr_text": hyp,
                              "wer": round(ew / max(1, len(rw)), 3), "proc_s": round(proc, 3)})
            fo.write(json.dumps({"id": m["id"], "model": args.model, "turns": turns}, ensure_ascii=False) + "\n")
            fo.flush()
            print(f"[{k}/{len(todo)}] {m['id']}  WER eddig {100*tot_err_w/max(1,tot_ref_w):.1f}%  "
                  f"RTF {tot_proc/max(1e-9,tot_audio):.2f}")

    if tot_audio:
        print("\n=== ASR összesítés ===")
        print(f"WER: {100*tot_err_w/tot_ref_w:.1f}%   CER: {100*tot_err_c/tot_ref_c:.1f}%")
        print(f"Valós idejű tényező (RTF): {tot_proc/tot_audio:.2f}  (<1 = gyorsabb a valós időnél)")
        print("Megj.: a WER-t felfelé torzítja, hogy a Whisper számjegyet ír ott, ahol a referencia betűvel írja.")
    print(f"Kimenet: {out_path}")


if __name__ == "__main__":
    main()
