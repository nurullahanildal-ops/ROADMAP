"""Madde kimliği çözümü."""


def kimlik(maddeler: list[dict[str, str]], anahtar: str) -> str | None:
    """`maddeler`: [{"kimlik": "k1", "kod": "MOT-KOS-12"}, ...]. Kimlik ya da kod verilir; kimlik döner."""
    a = anahtar.strip()
    for m in maddeler:
        if m["kimlik"] == a:
            return m["kimlik"]
    for m in maddeler:
        if m.get("kod", "").lower() == a.lower() and a:
            return m["kimlik"]
    return None
