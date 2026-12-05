"""Ikerpár-csoportok a szivárgásmentes keresztvalidációhoz (StratifiedGroupKFold).

A generálási terv (plan_v3.csv, plan_v4.csv) a hívásokat párban írja: egy csalás, utána a hozzá illesztett valódi
hívás (twin_of = a csalás forgatókönyve). Ha a pár két tagja különböző foldba kerül, a modell a tanításkor látja
ugyanannak a helyzetnek a párját – ez enyhe, de valódi szivárgási út. Csoportosítva a pár mindig együtt van a
tanító- vagy a teszthalmazban. A terv előtti hívások (batch01–06) és az EASY valódi hívások saját csoportot alkotnak.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]


def plan_groups() -> dict[str, str]:
    """plan_id → csoport (a pár csalásának plan_id-ja)."""
    out = {}
    for name in ("plan_v3.csv", "plan_v4.csv", "plan_v5.csv", "plan_v6.csv"):
        p = ROOT / "data_spec" / name
        if not p.exists():
            continue
        rows = list(csv.DictReader(p.open(encoding="utf-8")))
        for k, r in enumerate(rows):
            out.setdefault(r["plan_id"], r["plan_id"])
            if r["label"] == "legit" and r.get("twin_of") and k > 0 and rows[k - 1]["label"] == "scam":
                out[r["plan_id"]] = rows[k - 1]["plan_id"]
    return out


_PG = None


def dialog_group(d: dict) -> str:
    global _PG
    if _PG is None:
        _PG = plan_groups()
    pid = (d.get("variant") or {}).get("plan")
    return _PG.get(pid, d["id"]) if pid else d["id"]


def cv_split(dialogs, k: int, seed: int, group: bool):
    y = np.array([d["label"] == "scam" for d in dialogs], dtype=int)
    if group:
        g = np.array([dialog_group(d) for d in dialogs])
        return list(StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed).split(np.zeros(len(y)), y, g))
    return list(StratifiedKFold(n_splits=k, shuffle=True, random_state=seed).split(np.zeros(len(y)), y))
