"""Két futás páros összevetése ugyanazon hívásokon (páros bootstrap, Dror et al. 2018).

    py scripts/compare.py results/scores_A.json results/scores_B.json
Kiírja: B − A különbség, 95% CI, és p = P(B nem jobb). A különbség csak akkor „valódi”, ha a CI nem tartalmazza a 0-t.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats import paired_bootstrap  # noqa: E402
from train_baseline import ROOT, load_dialogs  # noqa: E402

a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3])
ids = set(a) & set(b)
dialogs = [d for d in load_dialogs(str(ROOT / "data" / "v2" / "raw" / "*.jsonl")) if d["id"] in ids]
sa = {k: np.array(v) for k, v in a.items()}
sb = {k: np.array(v) for k, v in b.items()}
print(f"Páros összevetés {len(dialogs)} híváson:  B = {Path(sys.argv[2]).name}  vs  A = {Path(sys.argv[1]).name}")
for k, (d, lo, hi, p) in paired_bootstrap(dialogs, sa, sb).items():
    print(f"  {k:<22} B−A = {d:+.3f}  [{lo:+.3f} – {hi:+.3f}]  p(B nem jobb) = {p:.3f}")
