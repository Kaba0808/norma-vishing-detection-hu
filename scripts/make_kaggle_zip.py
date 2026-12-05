"""Kaggle-feltöltéshez csomag → hu_vish_kaggle.zip (a projekt gyökerében).

Tartalom:
  scripts/*.py, data_spec/*, data/v2/**/*.jsonl, data/asr/*.jsonl, data/audio/meta.jsonl (időbélyegek),
  data/frozen/REF600_ORIGINAL/ (REF-O: v2_raw, raw, asr, audio_meta, spec, ids, MANIFEST – a wav/ NÉLKÜL),
  results/prev/*.json (G6: az előző, 600-as modell pontszámai a REF-O-n),
  ZIP_MANIFEST.json (minden becsomagolt fájl SHA-256-ja + a REF-O MANIFEST kivonata).
NEM kerül bele: hangfájl, holdout/ (a holdout a data/-n kívül van, és a szkript ezt külön is ellenőrzi), *.bak.

Csomagolás előtti ellenőrzések (bármelyik hibája → leáll, zip nem készül):
  1. data/raw ↔ data/v2/raw: ugyanazok az azonosítók (build_v2 friss-e);
  2. minden data/raw híváshoz van átirat és hang-meta (make_audio + run_asr lefutott-e);
  3. a REF-O pillanatkép sértetlen (freeze_reference --verify logika, a hangfájlokkal együtt);
  4. egyetlen becsomagolt útvonal sem tartalmaz „holdout”-ot.

    py scripts\\build_v2.py
    py scripts\\make_kaggle_zip.py
    py scripts\\make_kaggle_zip.py --no-verify-audio   # a 600 hangfájl kivonatának ellenőrzése nélkül (gyorsabb)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "data" / "frozen" / "REF600_ORIGINAL"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ids_of(paths):
    out = set()
    for f in paths:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.add(json.loads(line)["id"])
    return out


def verify_ref(check_audio: bool) -> list[str]:
    man = REF / "MANIFEST.sha256"
    if not man.exists():
        return ["nincs data/frozen/REF600_ORIGINAL/MANIFEST.sha256 (a REF-O nincs befagyasztva?)"]
    bad = []
    for line in man.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, rel = line.split("  ", 1)
        if rel.startswith("audio/"):
            if not check_audio:
                continue
            saved = REF / "wav" / Path(rel).name
            p = saved if saved.exists() else ROOT / "data" / rel
        else:
            p = REF / rel
        if not p.exists() or sha(p) != h:
            bad.append(rel)
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-verify-audio", action="store_true")
    a = ap.parse_args()
    errs = []
    raw_ids = ids_of(sorted((ROOT / "data" / "raw").glob("*.jsonl")))
    v2_ids = ids_of(sorted((ROOT / "data" / "v2" / "raw").glob("*.jsonl")))
    if raw_ids != v2_ids:
        errs.append(f"data/raw ({len(raw_ids)}) ≠ data/v2/raw ({len(v2_ids)}) → py scripts\\build_v2.py")
    asr_ids = ids_of(sorted((ROOT / "data" / "asr").glob("*.jsonl")))
    meta = ROOT / "data" / "audio" / "meta.jsonl"
    meta_ids = ids_of([meta]) if meta.exists() else set()
    if raw_ids - asr_ids:
        errs.append(f"{len(raw_ids - asr_ids)} hívásnak nincs átirata (pl. {sorted(raw_ids - asr_ids)[:3]}) → run_asr")
    if raw_ids - meta_ids:
        errs.append(f"{len(raw_ids - meta_ids)} hívásnak nincs hang-metája (pl. {sorted(raw_ids - meta_ids)[:3]}) → make_audio")
    bad = verify_ref(not a.no_verify_audio)
    if bad:
        errs.append(f"REF-O eltér a befagyasztott állapottól: {len(bad)} fájl, pl. {bad[:4]}")
    files = (sorted((ROOT / "scripts").glob("*.py")) + sorted(p for p in (ROOT / "data_spec").glob("*") if p.is_file())
             + sorted((ROOT / "data" / "v2").rglob("*.jsonl")) + sorted((ROOT / "data" / "asr").glob("*.jsonl"))
             + [meta] + sorted(p for p in REF.rglob("*") if p.is_file() and "wav" not in p.relative_to(REF).parts)
             + sorted((ROOT / "results" / "prev").glob("*.json")))     # G6: az előző modell REF-O pontszámai
    files = [f for f in files if f.is_file() and "__pycache__" not in f.parts and not f.name.endswith(".bak")]
    leak = [f for f in files if any(part.lower() == "holdout" or part.lower().startswith("holdout_")
                                    for part in f.relative_to(ROOT).parts[:-1])]   # könyvtárnév, nem fájlnév
    if leak:
        errs.append(f"holdout-útvonal a csomagban: {[str(f) for f in leak[:3]]}")
    if errs:
        print("NEM készült csomag:")
        for e in errs:
            print("  -", e)
        sys.exit(1)

    out = ROOT / "hu_vish_kaggle.zip"
    manifest = {"files": {}, "ref_o_manifest_sha256": sha(REF / "MANIFEST.sha256"),
                "n_dialogs": len(raw_ids), "n_ref_o": len((REF / "ids.txt").read_text(encoding="utf-8").split())}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            manifest["files"][rel] = sha(f)
            z.write(f, rel)
        agg = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(manifest["files"].items())).encode()).hexdigest()
        manifest["aggregate"] = agg
        z.writestr("ZIP_MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"Kész: {out}  ({out.stat().st_size / 1e6:.1f} MB, {len(files)} fájl)")
    print(f"Hívás: {len(raw_ids)} (átirat és hang-meta mindegyikhez) | REF-O: {manifest['n_ref_o']} hívás, "
          f"MANIFEST {manifest['ref_o_manifest_sha256'][:12]}… ({'hanggal' if not a.no_verify_audio else 'hang nélkül'} ellenőrizve)")
    print(f"Csomag-kivonat (ZIP_MANIFEST aggregate): {agg}")


if __name__ == "__main__":
    main()
