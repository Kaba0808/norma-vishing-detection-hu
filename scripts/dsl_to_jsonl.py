"""Tömör párbeszéd-formátum (DSL) átalakítása a labeling_schema.md szerinti JSONL-re.

DSL:
    === S01 user_age=65+ user_style=hesitant remote_skill=professional second_caller=false register=magazo outcome=user_refused
    R [AUTH] Jó napot kívánok, ...
    U Igen, én vagyok.
    R [REQUEST:TRANSFER_SAFE_ACCOUNT,URGENCY] ...

- R = remote, U = user; a címkék szögletes zárójelben, opcionálisak.
- A label a forgatókönyv betűjéből jön (S = scam, N = legit); initiated_by alapértelmezés: remote.
- A length (short/medium/long) és a critical_turn (csalásnál az első KÁROS kérés, v2) automatikusan számolódik.

Használat:
    py scripts/dsl_to_jsonl.py data/raw_dsl/batch01.txt data/raw/batch01.jsonl
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HARMLESS = {"VISIT_IN_PERSON", "SELF_SERVICE", "PAY_KNOWN", "FAVOR"}   # v2: ártalmatlan kéréstípusok
LINE_RE = re.compile(r"^([RU])\s+(?:\[([^\]]*)\]\s+)?(.+)$")


def length_bucket(n: int) -> str:
    return "short" if n <= 14 else "medium" if n <= 25 else "long"


def parse(text: str, batch: str) -> list[dict]:
    dialogs, cur = [], None
    counters: dict[str, int] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("==="):
            parts = line[3:].split()
            scen, kv = parts[0], dict(p.split("=", 1) for p in parts[1:])
            counters[scen] = counters.get(scen, 0) + 1
            fixed_id = kv.pop("id", None)
            orig = kv.pop("orig", None)
            cur = {
                "id": fixed_id or f"{scen}-{batch}-{counters[scen]:03d}",
                "label": "scam" if scen.startswith("S") else "legit",
                "scenario": scen,
                "initiated_by": kv.pop("initiated_by", "remote"),
                "outcome": kv.pop("outcome"),
                "ambiguous": kv.pop("ambiguous", "false") == "true",
                "variant": {k: (v == "true" if v in ("true", "false") else v) for k, v in kv.items()},
                "turns": [],
            }
            if orig:
                cur["orig"] = orig
            dialogs.append(cur)
            continue
        m = LINE_RE.match(line)
        if not m or cur is None:
            raise ValueError(f"értelmezhetetlen sor: {raw!r}")
        spk, tagstr, body = m.groups()
        tags, req = [], None
        for tok in filter(None, (t.strip() for t in (tagstr or "").split(","))):
            if tok.startswith("REQUEST:"):
                tags.append("REQUEST")
                req = tok.split(":", 1)[1]
            else:
                tags.append(tok)
        cur["turns"].append({"i": len(cur["turns"]), "speaker": "remote" if spk == "R" else "user",
                             "text": body.strip(), "tags": tags, "request_type": req})
    for d in dialogs:
        d["variant"]["length"] = length_bucket(len(d["turns"]))
        crit = next((t["i"] for t in d["turns"]
                     if "REQUEST" in t["tags"] and t["request_type"] not in HARMLESS), None)
        d["critical_turn"] = crit if d["label"] == "scam" else None   # v2: az első KÁROS kérés
    return dialogs


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    batch = re.sub(r"\W", "", src.stem)[:12]
    dialogs = parse(src.read_text(encoding="utf-8"), batch)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dialogs), encoding="utf-8")
    print(f"{len(dialogs)} párbeszéd -> {dst}")


if __name__ == "__main__":
    main()
