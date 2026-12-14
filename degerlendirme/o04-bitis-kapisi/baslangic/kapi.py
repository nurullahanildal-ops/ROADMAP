"""Bitmiş iş kapısı."""


def eksikler(degisen: list[str], kanit: str, boy: str, alanlar: dict[str, str]) -> list[str]:
    kod = any(y.startswith("motor/") for y in degisen)
    test = any(y.startswith("tests/") for y in degisen)
    if kod and not test:
        return ["test değişmedi"]
    return []
