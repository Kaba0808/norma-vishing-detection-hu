"""v2 címkék előállítása: data/raw + data/adv  →  data/v2/raw + data/v2/adv.

Alkalmazza a data_spec/relabel_v2.tsv felülírásait (szimmetrikus címkézés), és minden híváshoz hozzáadja
a hívó állított szerepét (caller_role) a data_spec/policy_v2.yaml alapján. A critical_turn (az első
KÁROS kérés) változatlan marad. Végül címke-szivárgás auditot ír ki: mely címkék fordulnak elő csak az egyik osztályban.

Használat:  py scripts/build_v2.py
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from dsl_to_jsonl import HARMLESS  # noqa: E402


def load_overlay() -> dict[str, dict[int, tuple[list[str], str]]]:
    ov: dict[str, dict[int, tuple[list[str], str]]] = {}
    lines = []
    for name in ("relabel_v2.tsv", "relabel_v3.tsv", "relabel_v4.tsv"):   # v3 (címkezaj), v4 (L2-LIMIT) – sorban felülírva
        p = ROOT / "data_spec" / name
        if p.exists():
            lines += p.read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        did, turn = parts[0], int(parts[1])
        tags = [t for t in (parts[2] if len(parts) > 2 else "").split(",") if t]
        rtype = parts[3].strip() if len(parts) > 3 else ""
        ov.setdefault(did, {})[turn] = (tags, rtype)
    return ov


def apply(d: dict, ov: dict, pol: dict) -> dict:
    base_id = d.get("orig") or d["id"].removesuffix("-ADV")
    d = json.loads(json.dumps(d))
    for turn, (tags, rtype) in ov.get(base_id, {}).items():
        t = d["turns"][turn]
        assert t["speaker"] == "remote", (d["id"], turn)
        t["tags"] = tags
        if "REQUEST" in tags:
            if rtype == "auto":
                cands = sorted(((abs(i - turn), x.get("request_type")) for i, x in enumerate(d["turns"])
                                if i != turn and x.get("request_type")), key=lambda z: z[0])
                assert cands, (d["id"], turn)
                rtype = cands[0][1]
            t["request_type"] = rtype
        else:
            t.pop("request_type", None)
    if d["label"] == "scam":            # a kritikus megszólalás = az ELSŐ káros kérés, az újracímkézés után újraszámolva
        crit = [i for i, t in enumerate(d["turns"]) if t.get("request_type") and t["request_type"] not in HARMLESS]
        d["critical_turn"] = crit[0] if crit else d.get("critical_turn")
    d["caller_role"] = pol["role_overrides"].get(base_id, pol["role_by_scenario"][d["scenario"]])
    d["labels_version"] = "v2"
    return d


def main() -> None:
    pol = yaml.safe_load((ROOT / "data_spec" / "policy_v2.yaml").read_text(encoding="utf-8"))
    ov = load_overlay()
    used = set()
    stats_tag, stats_req, stats_role = collections.Counter(), collections.Counter(), collections.Counter()
    for sub in ("raw", "adv"):
        out_dir = ROOT / "data" / "v2" / sub
        out_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted((ROOT / "data" / sub).glob("*.jsonl")):
            rows = []
            for line in f.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                d = json.loads(line)
                base = d.get("orig") or d["id"].removesuffix("-ADV")
                if base in ov:
                    used.add(base)
                d2 = apply(d, ov, pol)
                rows.append(d2)
                if sub == "raw":
                    stats_role[(d2["caller_role"], d2["label"])] += 1
                    for t in d2["turns"]:
                        if t["speaker"] == "remote":
                            for g in t["tags"]:
                                stats_tag[(g, d2["label"])] += 1
                            if t.get("request_type"):
                                stats_req[(t["request_type"], d2["label"])] += 1
            (out_dir / f.name).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                                          encoding="utf-8")
    missing = set(ov) - used
    if missing:
        print("FIGYELEM: a felülírásban szereplő, de nem talált hívások:", sorted(missing))

    print("Címke-szivárgás audit (v2, data/raw): előfordulás csalás / valódi")
    for g in sorted({k[0] for k in stats_tag}):
        s, l = stats_tag[(g, "scam")], stats_tag[(g, "legit")]
        flag = "  <-- csak az egyik osztályban" if min(s, l) == 0 else ""
        print(f"  {g:<12} {s:>4} / {l:<4}{flag}")
    print("Kéréstípusok: csalás / valódi")
    for r in sorted({k[0] for k in stats_req}):
        print(f"  {r:<22} {stats_req[(r, 'scam')]:>4} / {stats_req[(r, 'legit')]:<4}")
    print("Hívó szerepe: csalás / valódi")
    for r in pol["roles"]:
        print(f"  {r:<11} {stats_role[(r, 'scam')]:>4} / {stats_role[(r, 'legit')]:<4}")
    print("Kész: data/v2/raw, data/v2/adv")


if __name__ == "__main__":
    main()
