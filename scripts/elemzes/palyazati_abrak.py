"""Pályázati ábrák a NORMA-projekthez (300 DPI PNG → abrak/).

Futtatás a projekt gyökeréből, matplotlibbel rendelkező KÜLÖN környezetben (a befagyasztott .venv-be ne telepíts):
    py -m venv .venv_abra && .venv_abra\\Scripts\\pip install numpy matplotlib
    .venv_abra\\Scripts\\python scripts\\elemzes\\palyazati_abrak.py

Csak meglévő, mentett eredményfájlokat olvas; modellt és detektort nem futtat:
  results/eval_final_local/scores_hybridA_asr.json   DEV (1000 hívás) – keresztvalidált, megszólalásonkénti pontszámok
  results/holdout/holdout_{HX,ADV,REAL}.json           a három lepecsételt holdout egyszeri pontozása
A fejlődési görbe értékei a 04–33. kísérleti jegyzőkönyvekből származnak (a forrás soronként jelölve).
"""
from __future__ import annotations
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "abrak"
RES = ROOT / "results"
NAVY, TEAL, ORANGE, RED, GREY, LIGHT = "#1F3A5F", "#2A9D8F", "#E76F51", "#C0392B", "#8D99AE", "#EDF2F4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 11.5,
                     "savefig.dpi": 300, "savefig.bbox": "tight"})


def load(p):
    return json.loads((RES / p).read_text(encoding="utf-8"))


def auc(P, N):
    P, N = np.asarray(P), np.asarray(N)
    return float(((P[:, None] > N[None]).sum() + 0.5 * (P[:, None] == N[None]).sum()) / (len(P) * len(N)))


def roc(P, N):
    th = np.r_[np.inf, np.sort(np.r_[P, N])[::-1]]
    tpr = [(np.asarray(P) >= t).mean() for t in th]
    fpr = [(np.asarray(N) >= t).mean() for t in th]
    return np.array(fpr), np.array(tpr)


def pr(P, N):
    th = np.sort(np.r_[P, N])[::-1]
    prec, rec = [], []
    for t in th:
        tp = (np.asarray(P) >= t).sum(); fp = (np.asarray(N) >= t).sum()
        prec.append(tp / max(tp + fp, 1)); rec.append(tp / len(P))
    return np.array(rec), np.array(prec)


def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0, c - h), min(1, c + h)


def sets():
    dev = load("eval_final_local/scores_hybridA_asr.json")
    out = {"DEV (n=1000, CV)": ([max(v) for k, v in dev.items() if k[0] == "S"],
                                [max(v) for k, v in dev.items() if k[0] == "N"])}
    for name, f, is_scam in [("H-X (n=120)", "holdout/holdout_HX.json", lambda k: k[0] == "S"),
                             ("H-ADV (n=40)", "holdout/holdout_ADV.json", lambda k: k.split("-")[1][0] == "S"),
                             ("H-REAL pilot (n=24)", "holdout/holdout_REAL.json", lambda k: "_scam_" in k)]:
        s = load(f)["call_scores_max"]
        out[name] = ([v for k, v in s.items() if is_scam(k)], [v for k, v in s.items() if not is_scam(k)])
    return dev, out


TAU5, TAU10 = 0.8157, 0.7605
COLORS = {"DEV (n=1000, CV)": NAVY, "H-X (n=120)": TEAL, "H-ADV (n=40)": GREY, "H-REAL pilot (n=24)": ORANGE}


def fig1_fejlodes():
    # (címke, AUC, ≤5% felismerés vagy None, korpusz, forrás) – csak tartalom alapú detektor, saját CV-n
    steps = [
        ("kulcsszavas\nalapmodell", 0.855, None, "80", "04"),
        ("TF-IDF\ntaktikák", 0.878, None, "160", "05/06"),
        ("huBERT\ntaktikák", 0.933, None, "160", "06"),
        ("+ normasértés\n(két huBERT)", 0.930, 0.72, "240", "12"),
        ("bővítés\n400", 0.919, 0.725, "400", "15"),
        ("bővítés\n600", 0.926, 0.733, "600", "21"),
        ("1000 hívás,\n3 seed", 0.960, 0.858, "1000", "32"),
        ("befagyasztott\nmodell", 0.965, 0.884, "1000", "33"),
    ]
    x = np.arange(len(steps))
    fig, ax = plt.subplots(figsize=(9.2, 4.2))
    a = [s[1] for s in steps]
    ax.plot(x, a, "-o", color=NAVY, lw=2.2, ms=7, label="AUC (DEV, keresztvalidáció)")
    for i, s in enumerate(steps):
        ax.annotate(f"{s[1]:.3f}".replace(".", ","), (i, s[1]), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=8.5, color=NAVY)
    ax.set_ylim(0.80, 1.0); ax.set_ylabel("AUC")
    ax2 = ax.twinx(); ax2.spines["top"].set_visible(False)
    xr = [i for i, s in enumerate(steps) if s[2]]
    ax2.plot(xr, [steps[i][2] * 100 for i in xr], "--s", color=ORANGE, lw=1.8, ms=6, label="felismerés ≤5% téves riasztásnál")
    for i in xr:
        ax2.annotate(f"{steps[i][2]*100:.1f}%".replace(".", ","), (i, steps[i][2] * 100), textcoords="offset points",
                     xytext=(0, -15), ha="center", fontsize=8.5, color=ORANGE)
    ax2.set_ylim(40, 100); ax2.set_ylabel("felismerés (%)")
    ax.set_xticks(x); ax.set_xticklabels([f"{s[0]}\n({s[3]} hívás)" for s in steps], fontsize=8)
    ax.set_title("A detektor fejlődése iterációról iterációra (csak tartalom alapú változat)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="lower right", frameon=False, fontsize=8.5)
    fig.text(0.01, -0.09, "Az iterációk egyre nagyobb korpuszon, saját keresztvalidációval mérve – a pontok nem ugyanazon a tesztkészleten "
             "készültek. Forrás: 04–33. kísérleti jegyzőkönyv.", fontsize=7.5, color=GREY)
    fig.savefig(OUT / "01_modell_fejlodes.png"); plt.close(fig)


def fig2_roc_pr(S):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.4))
    for name, (P, N) in S.items():
        f, t = roc(P, N); r, p = pr(P, N)
        lw = 2.6 if "REAL" in name else 1.8
        a1.plot(f, t, color=COLORS[name], lw=lw, label=f"{name}: AUC {auc(P, N):.3f}".replace(".", ","),
                drawstyle="steps-post")
        a2.plot(r, p, color=COLORS[name], lw=lw, label=name)
    a1.plot([0, 1], [0, 1], ":", color=GREY, lw=1)
    a1.axvline(0.05, color=RED, ls="--", lw=1); a1.text(0.06, 0.05, "5% téves riasztás", color=RED, fontsize=8)
    a1.set_xlabel("téves riasztási arány"); a1.set_ylabel("felismerési arány"); a1.set_title("ROC-görbék")
    a1.legend(loc="lower right", fontsize=8, frameon=False)
    a2.set_xlabel("felismerés (recall)"); a2.set_ylabel("pontosság (precision)"); a2.set_ylim(0.4, 1.02)
    a2.set_title("Pontosság–felismerés görbék"); a2.legend(loc="lower left", fontsize=8, frameon=False)
    fig.suptitle("Befagyasztott modell: fejlesztési halmaz, két szigorú holdout és a valós hangú pilot", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "02_roc_pr.png"); plt.close(fig)


def fig3_palya(dev):
    sc = [k for k, v in dev.items() if k.startswith("S01") and len(v) >= 8 and v[0] < 0.6 and max(v) > 0.95]
    lg = [k for k, v in dev.items() if k.startswith("N01") and len(v) >= 8 and max(v) < TAU10]
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    for k, col, lab in [(sorted(sc)[0], RED, "banki megszemélyesítéses csalás (S01)"),
                        (sorted(lg)[0], TEAL, "valódi banki ügyfélszolgálati hívás (N01)")]:
        v = np.asarray(dev[k]); i = np.arange(1, len(v) + 1)
        ax.plot(i, v, "-o", color=col, lw=2, ms=5, label=lab)
        hit = np.where(v >= TAU5)[0]
        if len(hit):
            ax.annotate("riasztás", (hit[0] + 1, v[hit[0]]), xytext=(hit[0] + 1.8, v[hit[0]] - 0.18), color=RED,
                        arrowprops=dict(arrowstyle="->", color=RED), fontsize=9, fontweight="bold")
    ax.axhline(TAU5, color=RED, ls="--", lw=1); ax.text(0.6, TAU5 + 0.012, "τ (5% téves riasztás) = 0,816", color=RED, fontsize=8)
    ax.axhline(TAU10, color=ORANGE, ls=":", lw=1); ax.text(0.6, TAU10 - 0.045, "τ (10%) = 0,761", color=ORANGE, fontsize=8)
    ax.set_ylim(0, 1.02); ax.set_xlabel("a hívás előrehaladása (pontozott megszólalás sorszáma)"); ax.set_ylabel("csalási valószínűség")
    ax.set_title("Hívás közbeni kockázati pálya – megszólalásról megszólalásra")
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.text(0.01, -0.03, "Két szintetikus DEV-hívás (személyes adat nélkül), keresztvalidált pontszámokkal.", fontsize=7.5, color=GREY)
    fig.savefig(OUT / "03_kockazati_palya.png"); plt.close(fig)


def fig4_matrix(S):
    names = ["H-X (n=120)", "H-ADV (n=40)", "H-REAL pilot (n=24)"]
    fig, axs = plt.subplots(1, 4, figsize=(12.5, 3.6), gridspec_kw={"width_ratios": [1, 1, 1, 1.6]})
    for ax, name in zip(axs[:3], names):
        P, N = map(np.asarray, S[name])
        m = np.array([[(P >= TAU5).sum(), (P < TAU5).sum()], [(N >= TAU5).sum(), (N < TAU5).sum()]])
        ax.imshow(m / m.sum(1, keepdims=True), cmap="Blues", vmin=0, vmax=1)
        for (i, j), v in np.ndenumerate(m):
            ax.text(j, i, str(v), ha="center", va="center", fontsize=13, fontweight="bold",
                    color="white" if m[i, j] / m[i].sum() > 0.5 else NAVY)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["riaszt", "nem riaszt"]); ax.set_yticks([0, 1])
        ax.set_yticklabels(["csalás", "legit"]); ax.set_title(name, fontsize=10)
        for s in ax.spines.values(): s.set_visible(False)
    ax = axs[3]; y = 0
    for name in names:
        P, N = map(np.asarray, S[name])
        for t, lab, mk in [(TAU5, "τ5%", "o"), (TAU10, "τ10%", "s")]:
            r = wilson(int((P >= t).sum()), len(P)); f = wilson(int((N >= t).sum()), len(N))
            ax.errorbar(r[0] * 100, y, xerr=[[100 * (r[0] - r[1])], [100 * (r[2] - r[0])]], fmt=mk, color=COLORS[name], capsize=3)
            ax.errorbar(f[0] * 100, y - 0.32, xerr=[[100 * (f[0] - f[1])], [100 * (f[2] - f[0])]], fmt=mk, color=COLORS[name],
                        mfc="white", capsize=3)
            ax.text(101, y - 0.16, f"{name.split(' ')[0]} {lab}", fontsize=7.5, va="center")
            y -= 1
    ax.axvline(88.4, color=NAVY, ls=":", lw=1); ax.text(88.4, y + 0.55, "DEV 88,4%", fontsize=7.5, color=NAVY, ha="center")
    ax.set_xlim(0, 100); ax.set_yticks([]); ax.set_xlabel("% (Wilson 95% CI) – teli: felismerés, üres: téves riasztás")
    ax.set_title("Felismerés és téves riasztás a DEV-küszöbökön", fontsize=10)
    fig.suptitle("Konfúziós mátrixok τ(5%) = 0,816 küszöbnél és küszöbérzékenység", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "04_konfuzio_kuszob.png"); plt.close(fig)


def box(ax, x, y, w, h, txt, fc, ec=NAVY, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal",
            color=NAVY, wrap=True)


def arrow(ax, x1, y1, x2, y2, col=NAVY):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.4))


def fig5_arch():
    fig, ax = plt.subplots(figsize=(11, 5.2)); ax.set_xlim(0, 11); ax.set_ylim(0, 5.4); ax.axis("off")
    ax.text(0.1, 5.15, "TANÍTÁS – csak szintetikus adat", fontsize=10, fontweight="bold", color=TEAL)
    box(ax, 0.1, 3.6, 2.0, 1.2, "27 forgatókönyv\n7 szerep × 17 kérés\nnormamátrix", "#E8F6F3")
    box(ax, 2.5, 3.6, 2.0, 1.2, "1000 szintetikus\nmagyar hívás\n(TTS + telefonlánc)", "#E8F6F3")
    box(ax, 4.9, 3.6, 2.0, 1.2, "Whisper ASR\n(magyar, CT2)\nzajos átirat", "#E8F6F3")
    box(ax, 7.3, 3.6, 2.2, 1.2, "két huBERT-fej\ntaktika + kérés\n+ normasértés-jel", "#E8F6F3")
    for a, b in [(2.1, 2.5), (4.5, 4.9), (6.9, 7.3)]:
        arrow(ax, a, 4.2, b, 4.2)
    box(ax, 9.75, 3.45, 1.15, 1.5, "BEFAGYASZTOTT\nMODELL\nSHA-256\n693793b5…\nτ a DEV-ből", "#FDEBD0", ec=ORANGE, fs=7.5, bold=True)
    arrow(ax, 9.5, 4.2, 9.75, 4.2, ORANGE)
    ax.plot([0.05, 9.6], [3.38, 3.38], color=GREY, ls="--", lw=1)
    ax.text(5.5, 3.22, "zéró szivárgás: a holdoutok lepecsételve (SHA-256), egyszeri pontozás, a modell a pecsét után nem változhat",
            ha="center", fontsize=8, color=GREY, style="italic")
    ax.text(0.1, 2.68, "KIÉRTÉKELÉS – egyszeri, lepecsételt holdoutok", fontsize=10, fontweight="bold", color=ORANGE)
    box(ax, 0.1, 1.0, 2.3, 1.3, "H-X\n120 hívás, független\nszerzői stílus", "#FEF5E7", ec=ORANGE)
    box(ax, 2.7, 1.0, 2.3, 1.3, "H-ADV\n40 kijátszási\nkísérlet", "#FEF5E7", ec=ORANGE)
    box(ax, 5.3, 1.0, 2.6, 1.3, "H-REAL pilot\n24 nyilvános valódi hívás\nVAD + Whisper + szereprendelés", "#FEF5E7", ec=ORANGE)
    box(ax, 8.3, 1.0, 2.6, 1.3, "kimenet: hívás közbeni\nkockázati pontszám\n→ figyelmeztetés az ügyfélnek", "#FADBD8", ec=RED)
    ax.plot([10.32, 10.32], [3.45, 2.48], color=ORANGE, lw=1.4)
    ax.plot([1.25, 10.32], [2.48, 2.48], color=ORANGE, lw=1.4)
    for xx in (1.25, 3.85, 6.6, 9.6):
        arrow(ax, xx, 2.48, xx, 2.3, ORANGE)
    ax.text(0.1, 0.45, "Valódi ügyfélhívás egyetlen másodperce sem került a tanítóadatba – a banki adatvédelmi (GDPR) korlát "
            "így nem akadálya a fejlesztésnek.", fontsize=8.5, color=NAVY)
    fig.savefig(OUT / "05_architektura.png"); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dev, S = sets()
    for name, (P, N) in S.items():
        print(f"{name}: {len(P)} csalás / {len(N)} legit, AUC {auc(P, N):.3f}")
    fig1_fejlodes(); fig2_roc_pr(S); fig3_palya(dev); fig4_matrix(S); fig5_arch()
    print("Kész:", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
