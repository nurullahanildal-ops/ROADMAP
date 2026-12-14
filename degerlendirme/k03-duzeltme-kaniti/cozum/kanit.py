"""Kanıt metninden düzeltme yeri."""

import re

DESEN = re.compile(r"düzeltme:[ \t]*`?([^`\n]+?):(\d+)`?[ \t]*$", re.MULTILINE)


def duzeltme_yeri(metin: str) -> tuple[str, int] | None:
    m = DESEN.search(metin)
    return (m.group(1).strip(), int(m.group(2))) if m else None
