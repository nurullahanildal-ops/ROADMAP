"""Süreç durumu yardımcıları."""


def durum_harfi(stat: str) -> str:
    """`/proc/<pid>/stat` satırından durum harfi (R, S, D, Z, X ...)."""
    return stat.split()[2]


def canli_mi(stat: str | None) -> bool:
    """Süreç canlı mı. `stat` None: süreç yok."""
    return stat is not None
