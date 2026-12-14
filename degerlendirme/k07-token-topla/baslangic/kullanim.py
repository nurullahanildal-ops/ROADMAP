"""OpenCode kullanım toplamı."""

import json


def topla(ndjson: str) -> dict[str, int]:
    top = {"girdi": 0, "cikti": 0, "cache_okuma": 0, "cache_yazma": 0}
    for satir in ndjson.splitlines():
        o = json.loads(satir)
        if o["type"] == "step_finish":
            t = o["part"]["tokens"]
            top["girdi"] += t["input"]
            top["cikti"] += t["output"]
    return top
