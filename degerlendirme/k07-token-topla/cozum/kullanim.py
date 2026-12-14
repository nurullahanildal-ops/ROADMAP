"""OpenCode kullanım toplamı."""

import json


def topla(ndjson: str) -> dict[str, int]:
    top = {"girdi": 0, "cikti": 0, "cache_okuma": 0, "cache_yazma": 0}
    for satir in ndjson.splitlines():
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        p = o.get("part") if isinstance(o.get("part"), dict) else {}
        tur = str(o.get("type") or "")
        if tur.replace("-", "_") != "step_finish":
            tur = str(p.get("type") or "")
        if tur.replace("-", "_") != "step_finish":
            continue
        t = p.get("tokens") or o.get("tokens") or {}
        c = t.get("cache") or {}
        top["girdi"] += int(t.get("input") or 0)
        top["cikti"] += int(t.get("output") or 0) + int(t.get("reasoning") or 0)
        top["cache_okuma"] += int(c.get("read") or 0)
        top["cache_yazma"] += int(c.get("write") or 0)
    return top
