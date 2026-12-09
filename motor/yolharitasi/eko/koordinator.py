"""EKO-CKR-3a: görev dağıtım kuralı; `sahiplik` ve `sira` üstünde ince katman, yerlerine geçmez.

Bir iş bu makineye verilirse dört koşul birden sağlanır:

1. Bağımlılık: `sira.bekleme_nedeni` (bağımlılar bitmiş, kapılar açık).
2. Makine uygunluğu: `gerek::` yetenekleri bu makinede ya da açık bir uzak makinede var. `makine::` rol sınırı
   `sahiplik.engel` içinde.
3. Ortak dosya ön denetimi: `sahiplik.engel` (yerel `[/]` işler ve uzak sahiplikler).
4. Faz: istenen fazda uygun iş varsa odur; yoksa öbür fazdan sıradaki uygun iş.

Entegrasyon (birleştirme, ana dala itme) yalnız `ana` rolündeki makinede; ekip kipi kapalıysa tek makine her işi yapar.
Makine adı, rolü ve yetenekleri ayardan okunur (K-0403): `[kos.makine.<ad>] yetenek = ["gpu"]`. Yetenek listesi
yazılmamış makinede yetenek bilinmiyor sayılır, iş elenmez.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import ekip, makine, sahiplik, sira, uzak
from ..ayar import Ayar
from ..bicim import Madde
from ..harita import Harita


@dataclass(frozen=True)
class Dagitim:
    madde: Madde | None
    faz_disi: bool = False  # istenen fazda uygun iş yoktu, öbür fazdan verildi
    elenen: tuple[tuple[str, str], ...] = ()  # (madde kodu, neden), sıra düzeninde


def yetenekler(ayar: Ayar) -> set[str] | None:
    """Bu makinenin ayarda yazılı yetenekleri; hiç yazılmamışsa None (bilinmiyor)."""
    kos = ayar.ham.get("kos", {})
    tablolar = kos.get("makine", {}) if isinstance(kos, dict) else {}
    if not isinstance(tablolar, dict) or not tablolar:
        return None  # tablo yoksa git'e makine adı sorulmaz
    t = tablolar.get(ekip.makine_adi(ayar.kok))
    v = t.get("yetenek") if isinstance(t, dict) else None
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list):
        return None
    return {str(x).strip().lower() for x in v if str(x).strip()}


def makine_engeli(ayar: Ayar, m: Madde, uzaklar: dict[str, makine.Makine] | None = None) -> str | None:
    """`gerek::` yetenekleri ne bu makinede ne tek bir uzak makinede varsa neden metni. `uzaklar` verilmezse ayardan."""
    gerek = uzak.gerekler(m.alanlar)
    if not gerek:
        return None
    burada = yetenekler(ayar)
    if burada is None or gerek <= burada:
        return None
    diger = makine.yukle(ayar.ham) if uzaklar is None else uzaklar
    if any(gerek <= {y.lower() for y in x.yetenek} for x in diger.values()):
        return None  # test uzakta koşar (`uzak.test_makinesi`)
    return f"{m.kod} bu makineye uygun değil: gerek:: {', '.join(sorted(gerek - burada))} yok"


def engel(
    ayar: Ayar,
    h: Harita,
    m: Madde,
    oturum: str | None = None,
    sahiplikler: list[ekip.Sahiplik] | None = None,
    uzaklar: dict[str, makine.Makine] | None = None,
) -> str | None:
    """`m` bu makineye verilemiyorsa neden; verilebiliyorsa None."""
    return (
        sira.bekleme_nedeni(h, m, otomatik=True)
        or makine_engeli(ayar, m, uzaklar)
        or sahiplik.engel(ayar, h, m, oturum, uzak=sahiplikler)
    )


def dagit(
    ayar: Ayar,
    h: Harita,
    faz: str = "",
    oturum: str | None = None,
    sahiplikler: list[ekip.Sahiplik] | None = None,
    uzaklar: dict[str, makine.Makine] | None = None,
) -> Dagitim:
    """Sıradaki uygun yeni iş. `faz`: tercih edilen alan ya da kategori kodu (boş = fark etmez).
    Başlamış (`[/]`) iş dağıtılmaz. `[kos] yalniz` kapsamı aynen geçerli."""
    adaylar = [m for m in sira.sirala(h, otomatik=True) if m.yaprak and m.kutu == " "]
    if faz:  # sıralama kararlı: faz içi ve faz dışı kendi sırasını korur
        adaylar.sort(key=lambda m: not sira.dalda_mi(h, m, [faz.upper()]))
    elenen: list[tuple[str, str]] = []
    for m in adaylar:
        neden = engel(ayar, h, m, oturum, sahiplikler, uzaklar)
        if neden is None:
            return Dagitim(m, bool(faz) and not sira.dalda_mi(h, m, [faz.upper()]), tuple(elenen))
        elenen.append((m.kod, neden))
    return Dagitim(None, False, tuple(elenen))


def entegrator_mu(ayar: Ayar) -> bool:
    """Bu makine entegrasyon yapabilir mi."""
    return ekip.entegrator_mu(ayar.kok)
