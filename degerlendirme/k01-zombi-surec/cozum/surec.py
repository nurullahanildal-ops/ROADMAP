"""Süreç durumu yardımcıları."""

OLU = frozenset("ZX")


def durum_harfi(stat: str) -> str:
    """`/proc/<pid>/stat` satırından durum harfi (R, S, D, Z, X ...)."""
    return stat.rpartition(")")[2].split()[0]


def canli_mi(stat: str | None) -> bool:
    """Süreç canlı mı. `stat` None: süreç yok."""
    return stat is not None and durum_harfi(stat) not in OLU
