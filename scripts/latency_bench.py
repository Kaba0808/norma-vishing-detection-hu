"""T10 – késleltetés: „a megszólalás vége → döntés” a laptop CPU-ján (20-as doksi 5. pont: cél ≤ 1 s, elfogadás ≤ 1,5 s).

A huBERT futásideje a súlyok értékétől független, ezért a mérés a végső modell előtt is érvényes: az alap huBERT-tel
(SZTAKI-HLT/hubert-base-cc) fut, véletlen fejekkel, azonos architektúrával.

Két ASR-üzemmód, megszólalásonként, a DEV hangjából (data/audio, a meta.jsonl szegmenshatárai szerint):
  offline   – a teljes megszólalás átírása CSAK a megszólalás vége után (az 1. mérés így futott: ~4,5 s);
  stream    – valós idejű, szakaszos átírás: beszéd KÖZBEN minden kész --chunk mp-es szakaszt átír, így a megszólalás
              végén csak az utolsó, rövid szakasz marad hátra. Két feltétel:
                (1) lépést tart-e: minden szakasz átírása rövidebb, mint a szakasz hossza (valós idejű tényező < 1);
                (2) mennyit ront a szakaszolás a WER-en (a szavak a szakaszhatáron elvághatók) – a kézi referenciához mérve.
Utána: huBERT taktika + kéréstípus (2 előrehaladás; 3 seedes együttesnél 6), majd a 2. lépcső pontozza az addigi párbeszédet.

    py scripts\\latency_bench.py                         # stream, 2 mp-es szakasz, 6 ASR-szál (mint a run_asr)
    py scripts\\latency_bench.py --mode both --calls 20  # offline is, összevetéshez
    py scripts\\latency_bench.py --chunk 1.5

Kimenet: results/latency_<mód>.json + táblázat (p50 / p95 / max, ms). Nem érinti a holdoutot.
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baseline import ROOT, apply_asr, load_dialogs  # noqa: E402


def pct(v, scale=1000):
    v = np.array(v) * scale
    return {"p50": round(float(np.percentile(v, 50)), 1), "p95": round(float(np.percentile(v, 95)), 1),
            "max": round(float(v.max()), 1), "n": int(len(v))}


def chunks(n_samples, sr, chunk):
    """Fix hosszú szakaszhatárok; a 0,5 mp-nél rövidebb maradékot az előző szakaszhoz csapjuk."""
    step = int(chunk * sr)
    b = list(range(0, n_samples, step)) + [n_samples]
    if len(b) > 2 and (b[-1] - b[-2]) < 0.5 * sr:
        b.pop(-2)
    return list(zip(b[:-1], b[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=40)
    ap.add_argument("--mode", choices=["stream", "offline", "both"], default="stream")
    ap.add_argument("--chunk", type=float, default=2.0, help="stream: szakaszhossz mp-ben")
    ap.add_argument("--asr-threads", type=int, default=6, help="whisper CPU-szálak (a run_asr is 6-ot használ)")
    ap.add_argument("--threads", type=int, default=0, help="torch szálak (0 = alapértelmezett)")
    ap.add_argument("--asr-model", default=None,
                    help="ASR-modell mappája (alap: models/asr első modellje, small); pl. models/asr/whisper-base-hu-ct2")
    ap.add_argument("--asr-window", type=int, default=0,
                    help="a Whisper bemeneti ablaka mp-ben (alap 30: minden bemenetet 30 mp-re egészít ki, ez a fix "
                         "költség). Pl. 10: a megszólalások >95%-a belefér, a kódoló ~3× kevesebbet számol.")
    ap.add_argument("--model", default="SZTAKI-HLT/hubert-base-cc")
    a = ap.parse_args()
    import torch
    from faster_whisper import WhisperModel
    from transformers import AutoTokenizer
    from make_audio import read_wav
    from run_asr import default_model, edit_distance, norm_words
    import train_policy
    from train_policy import PolicyDetector
    from train_hubert_v2 import build_model

    if a.threads:
        torch.set_num_threads(a.threads)
    rnd = random.Random(7)
    meta = {m["id"]: m for m in (json.loads(l) for l in open(ROOT / "data/audio/meta.jsonl", encoding="utf-8") if l.strip())}
    ref = {d["id"]: d for d in load_dialogs(str(ROOT / "data/v2/raw/*.jsonl"))}      # kézi referencia a WER-hez
    D = apply_asr(load_dialogs(str(ROOT / "data/v2/raw/*.jsonl")), str(ROOT / "data/asr/*.jsonl"))
    D = [d for d in D if d["id"] in meta and (ROOT / "data/audio" / f"{d['id']}.wav").exists()]
    sc = [d for d in D if d["label"] == "scam"]
    lg = [d for d in D if d["label"] == "legit"]
    test = rnd.sample(sc, a.calls // 2) + rnd.sample(lg, a.calls - a.calls // 2)
    test_ids = {d["id"] for d in test}
    train = [d for d in D if d["id"] not in test_ids]
    train_policy.GROUP = True
    print("2. lépcső tanítása (TF-IDF, a futásidő méréséhez)…", flush=True)
    det = PolicyDetector(seed=0).fit(rnd.sample(train, min(300, len(train))))
    print(f"huBERT ({a.model}) – azonos architektúra, mint a végső modellé; a futásidő nem függ a súlyoktól.")
    tok = AutoTokenizer.from_pretrained(a.model)
    hub = build_model(a.model).eval()
    asr_path = a.asr_model or default_model()
    asr_model = WhisperModel(asr_path, device="cpu", compute_type="int8", cpu_threads=a.asr_threads)
    print(f"ASR-modell: {Path(asr_path).name}")
    kw = {"chunk_length": a.asr_window} if a.asr_window else {}
    try:
        list(asr_model.transcribe(np.zeros(16000, dtype=np.float32), language="hu", **kw)[0])
    except TypeError:
        sys.exit("Ez a faster-whisper verzió nem ismeri a chunk_length paramétert: py -m pip install -U faster-whisper")
    tr = lambda seg: " ".join(o.text.strip() for o in asr_model.transcribe(
        seg, language="hu", beam_size=1, vad_filter=False, condition_on_previous_text=False, **kw)[0]).strip()

    modes = ["offline", "stream"] if a.mode == "both" else [a.mode]
    for mode in modes:
        T = {"asr_after_end": [], "hubert_1seed": [], "policy": [], "total_1seed": [], "total_3seed": []}
        rtf_chunk, dur, err, nref = [], [], 0, 0
        with torch.no_grad():
            hub(**tok(["Jó napot kívánok."], ["Halló?"], return_tensors="pt"))   # bemelegítés
            tr(np.zeros(16000, dtype=np.float32))
            for d in test:
                x, sr = read_wav(str(ROOT / "data/audio" / f"{d['id']}.wav"))
                segs = {s["i"]: s for s in meta[d["id"]]["segments"]}
                for i, t in enumerate(d["turns"]):
                    if t["speaker"] != "remote" or i not in segs:
                        continue
                    s = segs[i]
                    seg = x[int(s["start"] * sr): int(s["end"] * sr)]
                    dur.append(len(seg) / sr)
                    if mode == "offline":
                        t0 = time.perf_counter()
                        hyp = tr(seg)
                        t1 = time.perf_counter()
                    else:
                        parts, cs = [], chunks(len(seg), sr, a.chunk)
                        for k, (b0, b1) in enumerate(cs):
                            c0 = time.perf_counter()
                            parts.append(tr(seg[b0:b1]))
                            c1 = time.perf_counter()
                            if k < len(cs) - 1:              # beszéd közben futó szakaszok: lépést tartanak-e?
                                rtf_chunk.append((c1 - c0) / ((b1 - b0) / sr))
                        hyp = " ".join(p for p in parts if p)
                        t0, t1 = c0, c1                      # a megszólalás vége után csak az utolsó szakasz fut
                    rw = norm_words(ref[d["id"]]["turns"][i]["text"])
                    err += edit_distance(rw, norm_words(hyp))
                    nref += len(rw)
                    prev = d["turns"][i - 1]["text"] if i > 0 and d["turns"][i - 1]["speaker"] == "user" else ""
                    xx = tok([hyp or t["text"]], [prev], truncation="longest_first", max_length=160, return_tensors="pt")
                    h0 = time.perf_counter()
                    hub(**xx)                                # taktika-modell
                    hub(**xx)                                # kéréstípus-modell (külön modell, azonos méret)
                    h1 = time.perf_counter()
                    det.score(dict(d, turns=d["turns"][:i + 1]))
                    h2 = time.perf_counter()
                    T["asr_after_end"].append(t1 - t0)
                    T["hubert_1seed"].append(h1 - h0)
                    T["policy"].append(h2 - h1)
                    T["total_1seed"].append((t1 - t0) + (h1 - h0) + (h2 - h1))
                    T["total_3seed"].append((t1 - t0) + 3 * (h1 - h0) + (h2 - h1))
        res = {k: pct(v) for k, v in T.items()}
        res["utterance_sec"] = {k: (v / 1000 if k != "n" else v) for k, v in pct(dur).items()}
        res["wer"] = round(err / max(nref, 1), 4)
        if rtf_chunk:
            res["chunk_rtf"] = {k: (v / 1000 if k != "n" else v) for k, v in pct(rtf_chunk).items()}
        res["env"] = {"mode": mode, "chunk_sec": a.chunk if mode == "stream" else None, "asr_window": a.asr_window or 30, "cpu": platform.processor(),
                      "torch_threads": torch.get_num_threads(), "asr_threads": a.asr_threads,
                      "asr_model": Path(asr_path).name, "hubert": a.model}
        (ROOT / "results").mkdir(exist_ok=True)
        sfx = (f"_w{a.asr_window}" if a.asr_window else "") + ("_" + Path(asr_path).name if a.asr_model else "")
        (ROOT / "results" / f"latency_{mode}{sfx}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        title = ("OFFLINE (átírás a megszólalás vége után)" if mode == "offline" else f"STREAM ({a.chunk} mp-es szakaszok)") \
            + f", Whisper-ablak {a.asr_window or 30} mp"
        print(f"\n=== T10 – {title} – {res['utterance_sec']['n']} hívói megszólalás | ASR {a.asr_threads} szál, "
              f"torch {torch.get_num_threads()} szál ===")
        print(f"megszólalás hossza: medián {res['utterance_sec']['p50']:.2f} mp, p95 {res['utterance_sec']['p95']:.2f} mp"
              f" | WER a kézi referenciához: {res['wer']:.1%}")
        if rtf_chunk:
            ok_rt = res["chunk_rtf"]["p95"] < 1
            print(f"beszéd közbeni szakaszok valós idejű tényezője: medián {res['chunk_rtf']['p50']:.2f}, "
                  f"p95 {res['chunk_rtf']['p95']:.2f} → {'lépést tart' if ok_rt else 'NEM tart lépést'}")
        print(f"{'lépés':<38} {'p50':>8} {'p95':>8} {'max':>8}  (ms)")
        names = {"asr_after_end": "ASR a megszólalás vége után", "hubert_1seed": "huBERT taktika + kérés (1 seed)",
                 "policy": "2. lépcső (normamátrix)", "total_1seed": "ÖSSZESEN, 1 seed",
                 "total_3seed": "ÖSSZESEN, 3 seedes együttes"}
        for k, n in names.items():
            print(f"{n:<38} {res[k]['p50']:>8} {res[k]['p95']:>8} {res[k]['max']:>8}")
        print(f"Elfogadás (p95 ≤ 1500 ms): 1 seed {'IGEN' if res['total_1seed']['p95'] <= 1500 else 'NEM'}, "
              f"3 seed {'IGEN' if res['total_3seed']['p95'] <= 1500 else 'NEM'} | cél (≤ 1000 ms): "
              f"1 seed {'IGEN' if res['total_1seed']['p95'] <= 1000 else 'NEM'}")
        print(f"→ results/latency_{mode}{sfx}.json")


if __name__ == "__main__":
    main()
