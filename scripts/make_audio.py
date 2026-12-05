"""Párbeszédek felolvasása (Piper) + telefonos degradáció (zaj, sávszűrés, 8 kHz, G.711 / AMR-NB).

Kimenet:
    data/audio/<id>.wav      16 kHz mono, telefonminőségű teljes hívás
    data/audio/meta.jsonl    hangok, sebesség, kodek, SNR, turn-határok (mp) dialógusonként

Használat:
    py scripts/make_audio.py data/raw/batch01.jsonl
    py scripts/make_audio.py data/raw/*.jsonl --limit 5        # gyors próba
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import random
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VOICES_DIR = ROOT / "models" / "piper"
OUT_SR = 16000
VOICE_SEX = {"anna": "f", "berta": "f", "imre": "m"}


# ---------------------------------------------------------------- Piper
def ascii_espeak_dir() -> Path | None:
    """Az espeak-ng Windowson nem tud ékezetes elérési útból olvasni (pl. '...\\K&H STEM Pályázat\\.venv').
    Ilyenkor a csomag espeak-ng-data mappáját egyszer átmásoljuk egy ASCII útvonalra."""
    try:
        from piper.phonemize_espeak import ESPEAK_DATA_DIR
    except ImportError:
        return None
    src = Path(ESPEAK_DATA_DIR)
    if str(src).isascii():
        return src
    candidates = [Path.home() / ".cache" / "hu-vish" / "espeak-ng-data", Path("C:/hu-vish-cache/espeak-ng-data")]
    for dst in candidates:
        if not str(dst).isascii():
            continue
        if not (dst / "phontab").exists():
            print(f"espeak-ng adatok másolása ékezet nélküli útvonalra: {dst}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, dirs_exist_ok=True)
        return dst
    raise SystemExit("Nem találtam ékezet nélküli útvonalat az espeak-ng adatoknak.")


class Synth:
    """Piper-hangok betöltése; a régi (<=1.2) és az új (>=1.3) Python API-t is kezeli."""

    def __init__(self, voices_dir: Path):
        from piper import PiperVoice  # noqa: WPS433

        espeak_dir = ascii_espeak_dir()
        self.voices = {}
        for onnx in sorted(voices_dir.glob("hu_HU-*-medium.onnx")):
            name = onnx.name.split("-")[1]
            try:
                self.voices[name] = PiperVoice.load(str(onnx), espeak_data_dir=espeak_dir) if espeak_dir \
                    else PiperVoice.load(str(onnx))
            except TypeError:  # régi API: nincs espeak_data_dir paraméter
                self.voices[name] = PiperVoice.load(str(onnx))
        if not self.voices:
            raise SystemExit(f"Nincs hang a {voices_dir} mappában. Futtasd: py scripts/download_voices.py")

    def __call__(self, voice: str, text: str, length_scale: float) -> tuple[np.ndarray, int]:
        v = self.voices[voice]
        try:  # új API
            from piper import SynthesisConfig

            cfg = SynthesisConfig(length_scale=length_scale)
            chunks = list(v.synthesize(text, syn_config=cfg))
            audio = np.concatenate([c.audio_int16_array for c in chunks])
            return audio.astype(np.float32) / 32768.0, chunks[0].sample_rate
        except ImportError:  # régi API
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                v.synthesize(text, wf, length_scale=length_scale)
            buf.seek(0)
            return read_wav(buf)


# ---------------------------------------------------------------- hang-segédek
def read_wav(f) -> tuple[np.ndarray, int]:
    with wave.open(f, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        x = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def write_wav(path: Path, x: np.ndarray, sr: int) -> None:
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def resample(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return x
    t_out = np.arange(int(len(x) * sr_out / sr_in)) / sr_out
    return np.interp(t_out, np.arange(len(x)) / sr_in, x).astype(np.float32)


def add_noise(x: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    white = rng.standard_normal(len(x)).astype(np.float32)
    brown = np.cumsum(white)
    brown -= np.convolve(brown, np.ones(400) / 400, mode="same")  # drift eltávolítása
    brown /= np.abs(brown).max() + 1e-9
    noise = 0.5 * white / (np.abs(white).max() + 1e-9) + 0.5 * brown
    p_sig = np.mean(x[np.abs(x) > 1e-4] ** 2) if np.any(np.abs(x) > 1e-4) else 1e-6
    p_noise = np.mean(noise**2) + 1e-12
    return x + noise * np.sqrt(p_sig / (p_noise * 10 ** (snr_db / 10)))


def ffmpeg_has_amr() -> bool:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    return "libopencore_amrnb" in out


def telephone(x: np.ndarray, sr: int, codec: str, tmp: Path) -> np.ndarray:
    """Sávszűrés 300–3400 Hz, 8 kHz, kodek oda-vissza, majd 16 kHz-re vissza."""
    src, enc, dec = tmp / "src.wav", tmp / ("enc.amr" if codec == "amr" else "enc.wav"), tmp / "dec.wav"
    write_wav(src, x, sr)
    codec_args = ["-c:a", "libopencore_amrnb", "-b:a", "12.2k"] if codec == "amr" else ["-c:a", "pcm_mulaw"]
    run = lambda args: subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)  # noqa: E731
    run(["-i", str(src), "-af", "highpass=f=300,lowpass=f=3400", "-ar", "8000", "-ac", "1", *codec_args, str(enc)])
    run(["-i", str(enc), "-ar", str(OUT_SR), "-ac", "1", "-c:a", "pcm_s16le", str(dec)])
    y, _ = read_wav(str(dec))
    return y


# ---------------------------------------------------------------- fő logika
def tts_text(text: str) -> str:
    """A Piper a '...' jelet 'pont pont pont'-nak olvassa: szünetet jelölő vesszőre cseréljük."""
    import re
    t = re.sub(r"\s*(\.\.\.|…)\s*", ", ", text)
    t = re.sub(r",\s*([?!.])", r"\1", t)          # '..., ?' -> '?'
    t = re.sub(r"^,\s*", "", t).strip(" ,")
    return t or text
def pick_voices(rng: random.Random, names: list[str]) -> tuple[str, str]:
    remote = rng.choice(names)
    others = [n for n in names if n != remote] or names
    return remote, rng.choice(others)


def render_dialog(d: dict, synth, rng: random.Random, nrng: np.random.Generator, codecs: list[str], tmp: Path):
    names = list(synth.voices) if hasattr(synth, "voices") else ["anna", "imre"]
    v_remote, v_user = pick_voices(rng, names)
    old = d.get("variant", {}).get("user_age") == "65+"
    ls = {"remote": rng.uniform(0.88, 1.08), "user": rng.uniform(1.05, 1.25) if old else rng.uniform(0.92, 1.12)}
    voice = {"remote": v_remote, "user": v_user}

    pieces, segs, t, sr0 = [], [], 0.0, None
    for turn in d["turns"]:
        audio, sr = synth(voice[turn["speaker"]], tts_text(turn["text"]), ls[turn["speaker"]])
        audio = resample(audio, sr, OUT_SR)
        gap = rng.uniform(0.25, 0.9)
        pieces.append(np.zeros(int(gap * OUT_SR), dtype=np.float32))
        t += gap
        segs.append({"i": turn["i"], "speaker": turn["speaker"], "start": round(t, 3), "end": round(t + len(audio) / OUT_SR, 3)})
        pieces.append(audio * rng.uniform(0.6, 1.0))
        t += len(audio) / OUT_SR
    pieces.append(np.zeros(int(0.5 * OUT_SR), dtype=np.float32))
    clean = np.concatenate(pieces)

    snr = rng.uniform(12, 30)
    codec = rng.choice(codecs)
    noisy = add_noise(clean, snr, nrng)
    noisy *= rng.uniform(0.5, 0.9) / max(np.abs(noisy).max(), 1e-6)  # változó, de nem vágódó hangerő
    phone = telephone(noisy, OUT_SR, codec, tmp)
    meta = {"id": d["id"], "label": d["label"], "scenario": d["scenario"], "voices": voice,
            "length_scale": {k: round(v, 3) for k, v in ls.items()}, "codec": codec, "snr_db": round(snr, 1),
            "duration": round(len(phone) / OUT_SR, 2), "segments": segs}
    return phone, meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "data" / "audio"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("Nincs ffmpeg a PATH-on. Telepítés: winget install -e --id Gyan.FFmpeg, majd új PowerShell ablak.")
    codecs = ["mulaw", "amr"] if ffmpeg_has_amr() else ["mulaw"]
    print(f"Kodekek: {codecs}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meta_path = out / "meta.jsonl"
    done = set()
    if args.overwrite and meta_path.exists():
        meta_path.unlink()  # új futás: a régi metaadatok törlése (különben duplikált sorok)
    if meta_path.exists():
        done = {json.loads(l)["id"] for l in meta_path.read_text(encoding="utf-8").splitlines() if l.strip()}

    dialogs = [json.loads(l) for p in args.files for f in (glob.glob(p) or [p])
               for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
    todo = [d for d in dialogs if d["id"] not in done]
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(dialogs)} párbeszéd, ebből elkészítendő: {len(todo)}")

    synth = Synth(VOICES_DIR)
    rng, nrng = random.Random(args.seed), np.random.default_rng(args.seed)
    total = 0.0
    with tempfile.TemporaryDirectory() as td, meta_path.open("a", encoding="utf-8") as mf:
        for k, d in enumerate(todo, 1):
            phone, meta = render_dialog(d, synth, rng, nrng, codecs, Path(td))
            write_wav(out / f"{d['id']}.wav", phone, OUT_SR)
            mf.write(json.dumps(meta, ensure_ascii=False) + "\n")
            mf.flush()
            total += meta["duration"]
            print(f"[{k}/{len(todo)}] {d['id']}  {meta['duration']:.1f} mp  {meta['codec']}  SNR {meta['snr_db']} dB")
    print(f"\nKész: {total/60:.1f} perc hang -> {out}")


if __name__ == "__main__":
    main()
