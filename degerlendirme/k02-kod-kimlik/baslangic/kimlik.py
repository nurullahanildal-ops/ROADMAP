"""Madde kimliği çözümü."""


def kimlik(maddeler: list[dict[str, str]], anahtar: str) -> str | None:
    """`maddeler`: [{"kimlik": "k1", "kod": "MOT-KOS-12"}, ...]. Kimlik ya da kod verilir; kimlik döner."""
    for m in maddeler:
        if m["kimlik"] == anahtar:
            return m["kimlik"]
    return None
