"""Araç karar kuralı (MOT-BAS-71d, F-0037, K-0194): kurulu kalem başına koru / kapat.

Kural: proje analizinde gerekli → koru (kullanılmasa da); gerekli değil ve kullanılmıyor → kapat; öteki her durum
(gereklilik bilinmiyor, kullanım ölçülemedi, kullanılıyor) → koru. Takvim sınırı yok; kullanım `arac_kullanim` sayısıdır.

Gereklilik sinyal tablosundan (`arac_sinyal.TABLO`) gelir: kalemin adı (ya da kancanın komutu) bir sinyale uyarsa o
sinyalin koşulu profile uyuyor mu bakılır. Hiçbir sinyal kalemi tanımıyorsa gereklilik bilinmez (`None`): belirsiz → koru.
Bu modül yazmaz; kapat kararı yalnız aday / öneri üretir, uygulama kişi onayıyla `arac_uygula`dadır.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from .arac_envanter import Kalem, aday, oneri_metni
from .arac_sinyal import TABLO, Profil, Sinyal
from .arac_uygula import Aday

KORU = "koru"
KAPAT = "kapat"


@dataclass(frozen=True)
class Karar:
    """Bir kalemin kararı: `koru` | `kapat`, düz neden, gereklilik (`None` = bilinmiyor), kullanım (`None` = ölçülemedi)."""

    kalem: Kalem
    karar: str
    neden: str
    gerekli: bool | None
    kullanim: int | None

    @property
    def aday(self) -> Aday | None:
        """Kapat kararında `arac_uygula` adayı (kullanıcı düzeyi salt okunur kapsamla); koruda ya da ajanda None."""
        return aday(self.kalem, self.neden) if self.karar == KAPAT else None

    @property
    def oneri(self) -> str:
        """Kapat kararında kişiye tek satır öneri; koruda boş."""
        return oneri_metni(self.kalem, self.neden) if self.karar == KAPAT else ""


def _kok(ad: str) -> str:
    """`ad@pazar`, `eklenti:skill`, `plugin_<eklenti>_<sunucu>` biçimlerinden yalın ad (küçük harf)."""
    a = ad.strip().lower()
    if a.startswith("plugin_"):
        a = a[len("plugin_") :].split("_", 1)[0]
    return re.split(r"[@:]", a, maxsplit=1)[0]


def eslesen_sinyaller(kalem: Kalem) -> list[Sinyal]:
    """Kalemi tanıyan sinyaller: yalın ad eşit; kancada komut (ayrıntı) sinyal adını kelime olarak içeriyorsa da."""
    ad = _kok(kalem.ad)
    komut = kalem.ayrinti.lower() if kalem.tur == "kanca" else ""

    def _komutta(s: Sinyal) -> bool:
        return s.tur == "kanca" and bool(komut) and re.search(rf"(?<![\w-]){re.escape(s.ad)}(?![\w-])", komut) is not None

    return [s for s in TABLO if s.ad == ad or _komutta(s)]


def gerekli(kalem: Kalem, profil: Profil) -> bool | None:
    """Tanıyan sinyallerden biri profile uyuyorsa True, tanıyan var ama hiçbiri uymuyorsa False, tanıyan yoksa None."""
    sinyaller = eslesen_sinyaller(kalem)
    if not sinyaller:
        return None
    return any(s.kosul(profil) for s in sinyaller)


def karar_ver(kalem: Kalem, gerek: bool | None, kullanim: int | None) -> Karar:
    """K-0194 kuralı. Yalnız `gerek is False` ve `kullanim == 0` kapatır; öteki her durum korur."""
    if gerek is True:
        neden = "proje gerektiriyor" + ("" if kullanim else ", kullanılmasa da")
        return Karar(kalem, KORU, neden, gerek, kullanim)
    if gerek is None:
        return Karar(kalem, KORU, "belirsiz: proje analizi bu aracı tanımıyor", gerek, kullanim)
    if kullanim is None:
        return Karar(kalem, KORU, "belirsiz: kullanım ölçülemedi (oturum kaydı yok)", gerek, kullanim)
    if kullanim > 0:
        return Karar(kalem, KORU, f"gerekli değil ama kullanılıyor ({kullanim} kez)", gerek, kullanim)
    return Karar(kalem, KAPAT, "proje gerektirmiyor ve hiç kullanılmamış", gerek, kullanim)


def karar_listesi(sayimlar: Iterable[tuple[Kalem, int | None]], profil: Profil) -> list[Karar]:
    """`arac_kullanim.kullanim(...)` çıktısı + profil → kalem başına karar (sıra korunur)."""
    return [karar_ver(k, gerekli(k, profil), n) for k, n in sayimlar]


def kapat_adaylari(kararlar: Iterable[Karar]) -> list[Aday]:
    """Kapat kararlarının yazılabilir adayları (ajan atlanır)."""
    return [a for k in kararlar if (a := k.aday) is not None]
