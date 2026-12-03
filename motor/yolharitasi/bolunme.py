"""Bölünme adayı puanı (F-0045): işin metni, dosya ve bağımlılık sayısından 1–10 büyüklük puanı.

Sezgi gannonh/agent-pm `apm_complexity` (MIT) sayısal kısmından uyarlandı; model çağrısı yok (THIRD_PARTY.md).
Saf: aynı girdi aynı çıktı. Eşik `[kos] bolunme_esigi` (varsayılan 6); eşik üstü alt maddesiz açık madde bölünme adayıdır.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .bicim import Madde

ESIK = 6
EN_AZ, EN_COK = 1, 10

# Teknik terim: `kod` parçası, dosya yolu / uzantılı ad, snake_case, CamelCase, noktalı ad (a.b), --bayrak.
_KOD = re.compile(r"`[^`\n]+`")
_TERIM = re.compile(
    r"(?<![\w/.-])("
    r"[\w.-]+/[\w./-]+"  # yol
    r"|[\w-]+\.(?:py|md|toml|json|jsonl|html|js|ts|txt|yml|yaml|sh|ps1)"  # uzantılı dosya
    r"|[a-z0-9]+(?:_[a-z0-9]+)+"  # snake_case
    r"|[a-z]+[A-Z]\w*|[A-Z][a-z0-9]+[A-Z]\w*"  # camelCase / CamelCase
    r"|[A-Za-z_]\w*\.[A-Za-z_]\w*(?:\.\w+)*"  # noktalı ad
    r"|--[a-z][\w-]*"  # bayrak
    r")(?![\w/-])"
)


def teknik_terim_sayisi(metin: str) -> int:
    """Ayrı teknik terim sayısı (tekrar bir kez sayılır)."""
    terimler = {t.strip("`") for t in _KOD.findall(metin)}
    duz = _KOD.sub(" ", metin)
    terimler.update(m.group(1) for m in _TERIM.finditer(duz))
    return len(terimler)


def _basamak(deger: int, sinirlar: tuple[int, ...]) -> int:
    """`deger` kaç sınırı geçiyor (>=)."""
    return sum(1 for s in sinirlar if deger >= s)


def puan(
    metin: str,
    dosya_sayisi: int = 0,
    bagimli_sayisi: int = 0,
    boyut: str | None = None,
    alt_madde_var: bool = False,
) -> int:
    """Büyüklük puanı 1–10. Taban 1; metin uzunluğu, dosya, bağımlılık, boyut, teknik terim ekler; alt maddesi yoksa +1."""
    p = EN_AZ
    p += _basamak(len(metin.strip()), (200, 400, 800))
    p += _basamak(max(0, dosya_sayisi), (3, 6))
    p += _basamak(max(0, bagimli_sayisi), (2, 4))
    p += {"M": 1, "L": 3}.get((boyut or "").strip().upper(), 0)
    p += _basamak(teknik_terim_sayisi(metin), (4, 8))
    if not alt_madde_var:
        p += 1
    return max(EN_AZ, min(EN_COK, p))


def _liste_say(degerler: list[str]) -> int:
    return len({p.strip() for d in degerler for p in d.split(",") if p.strip()})


def madde_puani(m: Madde) -> int:
    """Maddeden girdileri çıkarıp `puan` uygular: başlık + sade + kabul metni, `dosyalar::`, bağımlılık, boyut, alt madde."""
    parcalar = [m.baslik, *m.alanlar.get("sade", []), *m.alanlar.get("kabul", [])]
    return puan(
        "\n".join(parcalar),
        dosya_sayisi=_liste_say(m.alanlar.get("dosyalar", [])),
        bagimli_sayisi=len(set(m.bagimli)),
        boyut=m.deger("boyut"),
        alt_madde_var=bool(m.cocuklar),
    )


def esik(ayar: Any) -> int:
    """`[kos] bolunme_esigi`; yoksa ya da geçersizse 6. Aralık 1–10."""
    ham = getattr(ayar, "ham", {}) or {}
    v = ham.get("kos", {}).get("bolunme_esigi", ESIK)
    try:
        return max(EN_AZ, min(EN_COK, int(v)))
    except (TypeError, ValueError):
        return ESIK


def aday_mi(m: Madde, ayar: Any) -> bool:
    """Açık, alt maddesiz ve puanı eşik üstünde (>) olan madde bölünme adayıdır."""
    return m.kutu not in ("x", "-") and not m.cocuklar and madde_puani(m) > esik(ayar)


def oneri(m: Madde, ayar: Any) -> str:
    """Bölünme adayı için uyarı metni (MOT-CEK-16b); aday değilse boş. Hata değil: kapanışı durdurmaz."""
    if not aday_mi(m, ayar):
        return ""
    return f"bölünmesi önerilir (puan {madde_puani(m)} > eşik {esik(ayar)}): yh plan {m.kod}"
