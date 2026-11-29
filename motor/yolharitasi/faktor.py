"""Faktör planları (F-0031): onaylı bölüm dal maddelerine `kaynak::` olur (MOT-BAS-40c).

Plan dosyası `planlar/<faktör>.md` (mimari, teknoloji, backend, uiux). Onay: ön bilgide `imza:` gövdenin özetine eşit
(`govde_imzasi`; onaydan sonra gövde değişirse plan onaysız sayılır). Onaylı planın dolu `##` bölümleri dal maddelerine
`kaynak:: [[planlar/<faktör>#<bölüm>]]` olarak bağlanır; `yh kaynak` yalnız o bölümü okur (token tasarrufu).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .bicim import on_bilgi
from .metin import kokler

FAKTORLER = ("mimari", "teknoloji", "backend", "uiux")
BAGLANMAZ = ("açık sorular",)  # cevapsız soru onaylı karar değildir: kaynak olarak bağlanmaz, okunabilir


@dataclass
class Bolum:
    faktor: str
    baslik: str
    bas: int  # 1 tabanlı, başlık satırı
    son: int
    govde: str

    @property
    def bag(self) -> str:
        return f"[[planlar/{self.faktor}#{self.baslik}]]"

    @property
    def kisa(self) -> str:
        return f"{self.faktor}#{self.baslik}"


def klasor(ayar: Ayar) -> Path:
    from .bilgi import klasor as bilgi_klasoru

    return bilgi_klasoru(ayar, "plan")


def _ayir(metin: str) -> tuple[dict[str, Any], list[str], int]:
    satirlar = metin.replace("\r\n", "\n").split("\n")
    on, son, _ = on_bilgi(satirlar)
    return on, satirlar, son


def govde_imzasi(metin: str) -> str:
    """Ön bilgi dışındaki gövdenin özeti (boşluk sonu farkı sayılmaz): onay imzası bununla yazılır ve denetlenir."""
    _, satirlar, son = _ayir(metin)
    govde = "\n".join(s.rstrip() for s in satirlar[son:]).strip()
    return hashlib.sha256(govde.encode("utf-8")).hexdigest()[:12]


def plan_yolu(ayar: Ayar, faktor: str) -> Path:
    return klasor(ayar) / f"{faktor}.md"


def durum(ayar: Ayar, faktor: str) -> str:
    """yok | taslak (imza yok) | degisti (imza gövdeyi tutmuyor) | onayli."""
    yol = plan_yolu(ayar, faktor)
    if not yol.is_file():
        return "yok"
    metin = yol.read_text(encoding="utf-8")
    imza = str(_ayir(metin)[0].get("imza") or "").strip()
    if not imza:
        return "taslak"
    return "onayli" if imza == govde_imzasi(metin) else "degisti"


def bolumler(ayar: Ayar, faktor: str) -> list[Bolum]:
    """Planın `##` bölümleri (gövdesi boş olanlar dahil değil); dosya yoksa boş."""
    yol = plan_yolu(ayar, faktor)
    if not yol.is_file():
        return []
    _, satirlar, son = _ayir(yol.read_text(encoding="utf-8"))
    bas = [i for i in range(son, len(satirlar)) if satirlar[i].startswith("## ")]
    sonuc = []
    for n, i in enumerate(bas):
        j = bas[n + 1] if n + 1 < len(bas) else len(satirlar)
        govde = [s for s in satirlar[i + 1 : j] if s.strip() and not s.strip().startswith("<!--")]
        if govde:
            sonuc.append(Bolum(faktor, satirlar[i][3:].strip(), i + 1, j, "\n".join(govde)))
    return sonuc


def planlar(ayar: Ayar) -> dict[str, str]:
    """Var olan faktör planları → durum (FAKTORLER sırasıyla)."""
    return {f: d for f in FAKTORLER if (d := durum(ayar, f)) != "yok"}


def onayli_bolumler(ayar: Ayar) -> list[Bolum]:
    return [b for f, d in planlar(ayar).items() if d == "onayli" for b in bolumler(ayar, f)]


def bul(ayar: Ayar, ad: str, bolum: str) -> tuple[Bolum | None, str]:
    """`[[planlar/<faktör>#<bölüm>]]` (ya da `[[<faktör>#…]]`) → (bölüm, plan durumu). Faktör planı değilse (None, 'yok')."""
    faktor = ad.strip().replace("\\", "/").rsplit("/", 1)[-1]
    if faktor not in FAKTORLER or (d := durum(ayar, faktor)) == "yok":
        return None, "yok"
    hepsi = bolumler(ayar, faktor)
    b = next((x for x in hepsi if bolum and x.baslik.startswith(bolum)), None) or next(
        (x for x in hepsi if bolum and bolum.casefold() in x.baslik.casefold()), None
    )
    return b, d


def eslestir(metin: str, adaylar: list[Bolum]) -> Bolum | None:
    """Madde metnine en çok kök paylaşan onaylı bölüm (en az 1 ortak kök; eşitlikte önce gelen). `Açık sorular` bağlanmaz."""
    km = kokler(metin)
    en: tuple[int, Bolum | None] = (0, None)
    for b in adaylar:
        if b.baslik.casefold() in BAGLANMAZ:
            continue
        puan = len(km & kokler(f"{b.baslik} {b.govde}"))
        if puan > en[0]:
            en = (puan, b)
    return en[1]


def bagla(ayar: Ayar, n: Any, maddeler: list[Any]) -> list[tuple[str, str]]:
    """`kaynak::` taşımayan maddelere en uygun onaylı bölümü yazar (not tek seferde yazılır). Dönüş: (madde kodu, bölüm)."""
    from .bicim import alan_yaz, not_yaz

    adaylar = onayli_bolumler(ayar)
    if not adaylar:
        return []
    bagli = []
    for m in sorted(maddeler, key=lambda x: x.satir, reverse=True):  # alttan yaz: üstteki satır numaraları kaymaz
        if m.deger("kaynak"):
            continue
        b = eslestir(f"{m.baslik} {m.deger('sade') or ''}", adaylar)
        if b is not None:
            alan_yaz(n.satirlar, m, "kaynak", b.bag)
            bagli.append((m.kod, b.kisa))
    if bagli:
        not_yaz(n.yol, n.satirlar)
    return list(reversed(bagli))


def ozet_satiri(ayar: Ayar) -> str:
    """`yh hat maddeler` için: onaylı bölümler ve onaysız planlar; plan yoksa boş."""
    p = planlar(ayar)
    if not p:
        return ""
    onayli = [f"{f}: {', '.join(b.baslik for b in bolumler(ayar, f))}" for f, d in p.items() if d == "onayli"]
    onaysiz = [f"{f} ({d})" for f, d in p.items() if d != "onayli"]
    parca = [f"plan kaynakları (onaylı): {' · '.join(onayli)}"] if onayli else []
    if onaysiz:
        parca.append(f"onaysız plan kaynak olmaz: {', '.join(onaysiz)}")
    return "  " + " ; ".join(parca)
