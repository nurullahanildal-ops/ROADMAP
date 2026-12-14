"""unittest çıktısı özeti."""

import re


def ozet(cikti: str) -> dict[str, object] | None:
    m = re.search(r"Ran (\d+) tests", cikti)
    if not m:
        return None
    return {"kosan": int(m.group(1)), "basarili": "OK" in cikti, "dusen": 0}
