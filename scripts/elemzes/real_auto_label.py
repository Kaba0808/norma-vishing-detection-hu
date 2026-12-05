"""H-REAL – automatikus beszélő- és szerepjelölés (hang + gépi átirat), rögzített szabályokkal (protokoll v1.6).

Két lépés, a projekt gyökeréből:
    py scripts\\elemzes\\real_auto_label.py elemez     → jellemzők + beszélőcsoportok + duplikátumkeresés
                                                         (holdout/REAL/auto/<id>.json), a konzolra CSAK számok
    py scripts\\elemzes\\real_auto_label.py alkalmaz   → speaker oszlop (R/U/X) a segments/*.csv-be,
                                                         fájlszintű döntések (auto_naplo.csv), sources.csv frissítése

Mit használ soronként (a segments/<id>.csv VAD-szakaszai):
  1. HANG – ki beszél: WavLM hangazonosító beágyazás (microsoft/wavlm-base-plus-sv) a src/<id>.wav-ból,
     koszinusz-távolságú átlagos láncolású csoportosítás (scipy) → beszélőcsoportok.
  2. HANG – telefonvonal vagy stúdió: a 4–8 kHz-es sáv energiaaránya. A telefonhang ~3,4 kHz fölött üres.
     Sajtóriportban (A1) a szélessávú (stúdió-, riporter-, kamera-) szakaszok X-et kapnak.
  3. SZÖVEG – milyen szerepben beszél: rögzített kulcsszólisták (R_CUES, U_CUES, X_CUES) csoportonkénti
     gyakorisága a gépi átiratban → távoli fél (R), ügyfél (U) vagy narráció/kommentár (X).
Fájlszinten: duplikátum (hangburkoló keresztkorreláció), ≥ 3 megszólalás / ≥ 2 távoli fél, A2-plafon (12),
válogatás kizárása, initiated_by = remote mindenhol (konzervatív: a legit hívást nem teszi könnyebbé).

Detektort nem futtat. Szöveget nem ír a konzolra és az auto/*.json-ba sem (csak darabszámokat).
"""
from __future__ import annotations
import csv
import json
import re
import shutil
import sys
import unicodedata
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from real_prep import BASE, ROOT, COLS, read_sources    # noqa: E402

AUTO = BASE / "auto"
AUX = ROOT / "models" / "aux"
SV_MODEL = "microsoft/wavlm-base-plus-sv"

# ---- rögzített paraméterek (v1.6) ----
MIN_EMB_S = 1.0          # ennél rövidebb szakasz nem vesz részt a csoportosításban, csak hozzárendeljük
CLUSTER_T = 0.30         # koszinusz-távolság küszöb (átlagos láncolás)
MAX_SPK = 4
MIN_SHARE = 0.05         # ennél kisebb beszédidejű csoport a legközelebbihez olvad
HF_WIDE = 0.02           # 4–8 kHz / 0,3–8 kHz energiaarány e fölött: szélessávú (nem telefonvonal)
X_MIN = 0.02             # X-kulcsszó / szó arány e fölött (és ≥ R-arány) → a csoport X
DUP_CORR = 0.80          # hangburkoló-korreláció e fölött: duplikátum
A2_CAP = 12
MIN_CALL_S = 20.0     # v1.7: legalább ennyi R/U beszéd kell (a kényszerített 2 csoport ne „gyártson” hívást)
KIZART_CIM = {"real_B_legit_02": "válogatás (több különálló hívás egy fájlban) – a cím alapján, v1.6"}

R_CUES = ["bank", "biztonsag", "osztaly", "ugyfelszolgalat", "kollega", "munkatars", "azonosit", "ellenoriz",
          "tranzakci", "utalas", "atutal", "kartya", "szamla", "kod", "adja meg", "adjon meg", "megadna",
          "kerem szepen", "kernem", "tajekoztat", "rendszer", "gyanus", "visszael", "letilt", "zarol",
          "alkalmazas", "telepit", "anydesk", "hitel", "kolcson", "ajanlat", "befektet", "tartozas", "behajt",
          "reszlet", "idopont", "mi tortent", "miben segithetek", "parancsoljon", "holgyem", "asszonyom", "uram",
          "jo napot kivanok", "a nevem", "nyomoz", "ugyintez", "regisztr", "szolgaltat", "szerzodes", "befizet",
          "ugyfelunk", "ugyfelazonosito", "biztonsagi", "kerdeznem", "erdeklodnek", "felhivom", "azert keresem",
          "azert hivom"]
U_CUES = ["hallo", "tessek", "igen", "ertem", "persze", "miert", "ki beszel", "kivel beszelek", "honnan",
          "nem ertem", "varjon", "aha", "oke", "nem tudom", "nekem", "nincs", "csalo", "hogy hivjak", "honnan tudja",
          "nem adom", "majd", "jol van", "rendben"]
X_CUES = ["a felvetel", "felvetelen", "hangfelvetel", "kozolte", "kiderult", "a csalo", "a csalok", "aldozat",
          "riporter", "hirado", "nyilatkoz", "elmondta", "nyomozok", "orizetbe", "elfogtak", "gyanusitott",
          "feljelent", "kapitanysag", "rendorseg szerint", "sertett", "feliratkoz", "videoban", "csatorna",
          "nezok", "kovetok", "hirek", "tudositonk", "kollegank", "mint kiderult", "a rendorok"]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def cue_hits(text: str, cues) -> int:
    t = " " + norm(text) + " "
    return sum(len(re.findall(r"(?<= )" + re.escape(c), t)) for c in cues)


def read_wav(p: Path):
    with wave.open(str(p), "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        x = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != 16000:
        from scipy.signal import resample_poly
        x = resample_poly(x, 16000, sr).astype(np.float32)
    return x, 16000


def load_seg(p: Path):
    with p.open(encoding="utf-8-sig") as f:
        return [dict(r) for r in csv.DictReader(f, delimiter=";")]


def hf_ratio(seg: np.ndarray, sr: int) -> float:
    if len(seg) < 400:
        return 0.0
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / sr)
    tot = spec[(f >= 300) & (f <= 8000)].sum()
    return float(spec[(f >= 4000) & (f <= 8000)].sum() / tot) if tot > 0 else 0.0


def envelope(x: np.ndarray, sr: int, hop_s: float = 0.05) -> np.ndarray:
    h = int(sr * hop_s)
    n = len(x) // h
    e = np.log(np.square(x[: n * h].reshape(n, h)).mean(1) + 1e-8)
    return (e - e.mean()) / (e.std() + 1e-8)


def max_xcorr(a: np.ndarray, b: np.ndarray) -> float:
    from scipy.signal import fftconvolve
    if len(a) < len(b):
        a, b = b, a
    n = len(b)
    if n < 100:
        return 0.0
    s = (b - b.mean()) / (b.std() + 1e-8)
    num = fftconvolve(a, s[::-1], mode="valid")
    c1, c2 = np.cumsum(np.r_[0, a]), np.cumsum(np.r_[0, a * a])
    m = (c1[n:] - c1[:-n]) / n
    sd = np.sqrt(np.maximum((c2[n:] - c2[:-n]) / n - m * m, 1e-8))
    return float(np.max(num / (n * sd)))


def embedder():
    import torch
    from transformers import AutoFeatureExtractor, WavLMForXVector
    AUX.mkdir(parents=True, exist_ok=True)
    fe = AutoFeatureExtractor.from_pretrained(SV_MODEL, cache_dir=str(AUX))
    m = WavLMForXVector.from_pretrained(SV_MODEL, cache_dir=str(AUX)).eval()
    torch.set_num_threads(max(1, (torch.get_num_threads() or 4)))

    def emb(seg: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            inp = fe(seg, sampling_rate=16000, return_tensors="pt")
            e = m(**inp).embeddings[0].numpy()
        return e / (np.linalg.norm(e) + 1e-8)
    return emb


def cluster(E: np.ndarray, dur: np.ndarray, use: np.ndarray):
    """Csoportosítás a hosszú szakaszokon, a rövidek a legközelebbi középponthoz."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import pdist
    idx = np.where(use)[0]
    if len(idx) < 2:
        return np.zeros(len(E), dtype=int), 1, []
    Z = linkage(pdist(E[idx], "cosine"), "average")
    lab = fcluster(Z, t=CLUSTER_T, criterion="distance")
    if lab.max() > MAX_SPK:
        lab = fcluster(Z, t=MAX_SPK, criterion="maxclust")
    lab = lab - 1
    k = lab.max() + 1
    cents = np.stack([E[idx][lab == j].mean(0) for j in range(k)])
    share = np.array([dur[idx][lab == j].sum() for j in range(k)]) / dur[idx].sum()
    keep = np.where(share >= MIN_SHARE)[0]
    if len(keep) == 0:
        keep = np.array([int(share.argmax())])
    cents = cents[keep] / np.linalg.norm(cents[keep], axis=1, keepdims=True)
    allab = np.argmax(E @ cents.T, axis=1)
    cd = [float(1 - cents[i] @ cents[j]) for i in range(len(cents)) for j in range(i + 1, len(cents))]
    return allab, len(cents), cd


def cmd_elemez():
    AUTO.mkdir(exist_ok=True)
    emb = None
    envs = {}
    print("id                  sorok telefon% csop  csop.táv(min)  részesedés")
    for r in read_sources():
        rid = r["id"].strip()
        segp, srcp = BASE / "segments" / f"{rid}.csv", BASE / "src" / f"{rid}.wav"
        if not segp.exists() or not srcp.exists():
            print(f"{rid}: HIÁNYZIK segments/ vagy src/")
            continue
        rows = load_seg(segp)
        x, sr = read_wav(srcp)
        envs[rid] = envelope(x, sr)
        if emb is None:
            emb = embedder()
        st = np.array([float(q["start"]) for q in rows])
        en = np.array([float(q["end"]) for q in rows])
        dur = en - st
        hf = np.array([hf_ratio(x[int(a * sr):int(b * sr)], sr) for a, b in zip(st, en)])
        wide = hf > HF_WIDE
        a1 = rid.startswith("real_A1_")
        call = ~wide if (a1 and wide.any() and (~wide).any()) else np.ones(len(rows), bool)
        if a1 and not (~wide).any():
            call = np.zeros(len(rows), bool)           # A1, de egyáltalán nincs telefonhangú szakasz
        E = np.stack([emb(x[int(a * sr):int(b * sr)]) for a, b in zip(st, en)]) if len(rows) else np.zeros((0, 512))
        labs = np.full(len(rows), -1)
        k, cd = 0, []
        ci = np.where(call)[0]
        if len(ci):
            sub, k, cd = cluster(E[ci], dur[ci], dur[ci] >= MIN_EMB_S)
            labs[ci] = sub
        info = {"id": rid, "n": len(rows), "k": int(k), "centroid_dist": cd,
                "rows": [{"cl": int(labs[i]), "call": bool(call[i]), "hf": round(float(hf[i]), 4),
                          "dur": round(float(dur[i]), 2), "words": len(rows[i].get("text", "").split()),
                          "r": cue_hits(rows[i].get("text", ""), R_CUES), "u": cue_hits(rows[i].get("text", ""), U_CUES),
                          "x": cue_hits(rows[i].get("text", ""), X_CUES)} for i in range(len(rows))]}
        (AUTO / f"{rid}.json").write_text(json.dumps(info), encoding="utf-8")
        np.save(AUTO / f"{rid}_emb.npy", E.astype(np.float32))      # csak hangbeágyazás, szöveg nincs benne
        sh = [round(float(dur[labs == j].sum() / max(dur[call].sum(), 1e-6)), 2) for j in range(k)]
        print(f"{rid:20s} {len(rows):5d} {100 * call.mean() if len(rows) else 0:7.0f} {k:4d} "
              f"{min(cd) if cd else float('nan'):13.2f}  {sh}")
    ids = sorted(envs)
    dups = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            c = max_xcorr(envs[ids[i]], envs[ids[j]])
            if c >= 0.5:
                dups.append((ids[i], ids[j], round(c, 3)))
    (AUTO / "duplikatumok.json").write_text(json.dumps(dups), encoding="utf-8")
    print("\nHang-hasonlóság ≥ 0,5 (duplikátumgyanú ≥ %.2f):" % DUP_CORR)
    for a, b, c in dups:
        print(f"  {a} ~ {b}: {c}")
    if not dups:
        print("  nincs")


def recluster_v17(rid: str, info: dict) -> dict:
    """v1.7: a telefonhangon a beágyazások közel esnek egymáshoz, a 0,30-as küszöb sok kétszereplős hívást egy
    beszélőnek vett. Helyette: a hívásrész beágyazásaiból kivonjuk a fájlátlagot (csatorna), és kényszerített
    2 csoportos k-közép (10 indítás, rögzített magok) – egy telefonhívásban legalább két fél van."""
    from scipy.cluster.vq import kmeans2
    E = np.load(AUTO / f"{rid}_emb.npy")
    rows = info["rows"]
    ci = np.array([i for i, q in enumerate(rows) if q["call"]], dtype=int)
    for q in rows:
        q["cl"] = -1
    if len(ci) < 4:
        info["k"] = 1 if len(ci) else 0
        return info
    X = E[ci] / np.linalg.norm(E[ci], axis=1, keepdims=True)
    X = X - X.mean(0)
    X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-8)
    dur = np.array([rows[i]["dur"] for i in ci])
    fit = X[dur >= MIN_EMB_S] if (dur >= MIN_EMB_S).sum() >= 4 else X
    best = None
    for s in range(10):
        c, l = kmeans2(fit, 2, minit="++", seed=s)
        sse = sum(((fit[l == j] - c[j]) ** 2).sum() for j in range(2))
        if best is None or sse < best[0]:
            best = (sse, c)
    lab = np.argmin(((X[:, None, :] - best[1][None]) ** 2).sum(-1), axis=1)
    for i, l in zip(ci, lab):
        rows[i]["cl"] = int(l)
    info["k"] = int(len(set(lab.tolist())))
    return info


def roles(info) -> list[str]:
    rows = info["rows"]
    out = ["X"] * len(rows)
    k = info["k"]
    if k < 2:
        return out
    st = []
    for j in range(k):
        rr = [q for q in rows if q["cl"] == j and q["call"]]
        w = max(1, sum(q["words"] for q in rr))
        st.append({"j": j, "x": sum(q["x"] for q in rr) / w, "r": sum(q["r"] for q in rr) / w,
                   "u": sum(q["u"] for q in rr) / w, "t": sum(q["dur"] for q in rr)})
    role = {}
    for s in st:
        if s["x"] >= X_MIN and s["x"] >= s["r"]:
            role[s["j"]] = "X"
    rest = sorted([s for s in st if s["j"] not in role], key=lambda s: (s["r"] - s["u"], s["t"]), reverse=True)
    if len(rest) < 2:
        return out
    top = rest[0]["r"] - rest[0]["u"]
    role[rest[0]["j"]] = "R"
    for s in rest[1:]:
        sc = s["r"] - s["u"]
        role[s["j"]] = "R" if (top > 0 and sc > 0 and sc >= 0.5 * top) else "U"
    if "U" not in role.values():
        role[rest[-1]["j"]] = "U"
    for i, q in enumerate(rows):
        if q["call"] and q["cl"] >= 0:
            out[i] = role.get(q["cl"], "X")
    return out


def merged(sp):
    seq = [s for s in sp if s in ("R", "U")]
    m = [s for i, s in enumerate(seq) if i == 0 or s != seq[i - 1]]
    return m.count("R"), m.count("U")


def cmd_alkalmaz():
    srcs = read_sources()
    dups = json.loads((AUTO / "duplikatumok.json").read_text(encoding="utf-8"))
    dur = {}
    for r in srcs:
        with wave.open(str(BASE / "src" / f"{r['id'].strip()}.wav"), "rb") as wf:
            dur[r["id"].strip()] = wf.getnframes() / wf.getframerate()
    datum = {}
    az = BASE / "azonositok.csv"
    if az.exists():
        for row in csv.DictReader(az.open(encoding="utf-8-sig"), delimiter=";"):
            datum[row["id"]] = row.get("datum", "")
    dup_out = {}
    for a, b, c in dups:
        if c < DUP_CORR:
            continue
        # a hosszabb marad; azonos hossznál (±1 mp) a korábbi feltöltés
        if abs(dur[a] - dur[b]) > 1:
            drop, keep = (a, b) if dur[a] < dur[b] else (b, a)
        else:
            drop, keep = (a, b) if (datum.get(a) or "9") > (datum.get(b) or "9") else (b, a)
        dup_out[drop] = f"duplikátum: {keep} (hang-korreláció {c})"
    napl, keep_ids = [], []
    for r in srcs:
        rid = r["id"].strip()
        segp = BASE / "segments" / f"{rid}.csv"
        info = recluster_v17(rid, json.loads((AUTO / f"{rid}.json").read_text(encoding="utf-8")))
        rows = load_seg(segp)
        if any((q.get("speaker") or "").strip() for q in rows):
            sp = [(q.get("speaker") or "").strip().upper() for q in rows]
            forras = "kézi (meglévő jelölés megtartva)"
        else:
            sp = roles(info)
            for q, s in zip(rows, sp):
                q["speaker"] = s
            tmp = segp.with_suffix(".tmp")
            with tmp.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["start", "end", "speaker", "text"])
                for q in rows:
                    w.writerow([q["start"], q["end"], q["speaker"], q.get("text", "")])
            tmp.replace(segp)
            forras = "automatikus"
        nr, nu = merged(sp)
        nx = sp.count("X")
        indok = ""
        if rid in KIZART_CIM:
            indok = KIZART_CIM[rid]
        elif rid in dup_out:
            indok = dup_out[rid]
        elif info["k"] < 2:
            indok = "a hívásrészben nem található két beszélő (gépi szétválasztás)"
        elif sum(q["dur"] for q, s in zip(info["rows"], sp) if s in ("R", "U")) < MIN_CALL_S:
            indok = f"kevesebb mint {MIN_CALL_S:.0f} mp hívásbeszéd"
        elif nr < 2 or nr + nu < 3:
            indok = f"túl kevés megszólalás ({nr + nu}, R={nr})"
        napl.append({"id": rid, "befogadva": "nem" if indok else "igen", "indok": indok, "forras": forras,
                     "csoportok": info["k"], "R_db": nr, "U_db": nu, "X_sor": nx, "sor": len(sp)})
    a2 = [n for n in napl if n["id"].startswith("real_A2_") and n["befogadva"] == "igen"]
    for n in sorted(a2, key=lambda n: n["id"])[A2_CAP:]:
        n["befogadva"], n["indok"] = "nem", f"A2-plafon ({A2_CAP} megvan, legújabb elöl)"
    with (BASE / "auto_naplo.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(napl[0]), delimiter=";")
        w.writeheader()
        w.writerows(napl)
    sp = BASE / "sources.csv"
    bak = BASE / "sources_auto_elott.csv"
    if not bak.exists():
        shutil.copy2(sp, bak)
    lines = sp.read_text(encoding="utf-8-sig").splitlines()
    inc = {n["id"] for n in napl if n["befogadva"] == "igen"}
    out = []
    for ln in lines:
        rid = ln.split(";", 1)[0].strip()
        if rid == "id" or rid.startswith("#"):
            out.append(ln)
            continue
        if rid in inc:
            c = next(csv.reader([ln], delimiter=";"))
            c[COLS.index("initiated_by")] = "remote"
            out.append(";".join(c))
    sp.write_text("\r\n".join(out) + "\r\n", encoding="utf-8-sig")
    print("id                  befog.  csop  R   U   X-sor  indok")
    for n in napl:
        print(f"{n['id']:20s} {n['befogadva']:6s} {n['csoportok']:4d} {n['R_db']:3d} {n['U_db']:3d} {n['X_sor']:6d}  {n['indok']}")
    cats = {}
    for n in napl:
        if n["befogadva"] == "igen":
            c = n["id"].split("_")[1]
            cats[c] = cats.get(c, 0) + 1
    print("\nBefogadva kategóriánként:", cats, "| összesen", sum(cats.values()))
    print("A sources.csv frissítve (a régi: sources_auto_elott.csv). Következő: py scripts\\real_prep.py build")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("elemez", "alkalmaz"):
        sys.exit("Használat: py scripts\\elemzes\\real_auto_label.py elemez | alkalmaz")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    {"elemez": cmd_elemez, "alkalmaz": cmd_alkalmaz}[sys.argv[1]]()
