"""MOT-BAS-111a: şerit simülasyonu (F-0054). Hiçbir şey başlatmaz, madde durumu değiştirmez.

Açık yaprak maddeler liste zamanlamasıyla yerleştirilir: bir iş, bağımlılıkları bitince ve çalışan hiçbir işle aynı
dosyayı paylaşmıyorsa boş şeride girer; şerit sayısı tavandır. Tavan `yuva.genislik_neden` ile gelir: oto kipte paralel
sınaması geçmeyen projede tavan 1 gösterilir.

Ağırlık: olay günlüğündeki `kos_kaydet` süreleri efor sınıfı (`kademe`) başına medyan, tüm sürelerin medyanına bölünür
(tipik iş = 1). Sınıfın geçmişi yoksa ağırlık 1. Dosya bilgisi olmayan ya da `paralel:: hayir` iş herkesle çakışır.

Çıktı: zaman çizelgesi, dal (kök madde) başına en çok eş zamanlı ajan, hızlanma (seri toplam / bitiş süresi) ve darboğaz
(kritik yol, tavan ya da en çok bekleten dosya)."""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from . import sahiplik
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .sira import dosyalar

HEPSI = "*"  # dosya bilgisi yok / paralel:: hayir: herkesle çakışır


@dataclass
class Is:
    kod: str
    dal: str
    agirlik: float = 1.0
    bagimli: list[str] = field(default_factory=list)
    dosyalar: list[str] = field(default_factory=list)


@dataclass
class Yerlesim:
    kod: str
    dal: str
    serit: int
    basla: float
    bitis: float


@dataclass
class Sonuc:
    tavan: int
    tavan_neden: str
    yerlesim: list[Yerlesim]
    bitis: float
    seri: float
    kritik_yol: float
    kritik: list[str]
    dal_ajan: dict[str, int]
    dosya_bekletme: dict[str, int]
    cozulmeyen: list[str]

    @property
    def hizlanma(self) -> float:
        return self.seri / self.bitis if self.bitis > 0 else 1.0

    @property
    def darbogaz(self) -> str:
        if self.cozulmeyen:
            return f"çözülmeyen bağımlılık ({', '.join(self.cozulmeyen[:3])})"
        if not self.yerlesim:
            return "iş yok"
        if self.tavan <= 1:
            return "tavan 1"
        if self.bitis <= self.kritik_yol + 1e-9:
            return f"kritik yol ({' > '.join(self.kritik[:4])}{' …' if len(self.kritik) > 4 else ''})"
        if self.dosya_bekletme:
            yol, n = max(self.dosya_bekletme.items(), key=lambda x: (x[1], x[0]))
            if yol == HEPSI:
                return f"dosya bilgisi yok / paralel:: hayir ({n} bekletme)"
            return f"ortak dosya ({yol}, {n} bekletme)"
        return f"tavan {self.tavan}"


def _norm(p: str) -> str:
    return p.strip().replace("\\", "/").strip("/").removeprefix("./")


def _cakisan(a: list[str], b: list[str]) -> str | None:
    if HEPSI in a or HEPSI in b:
        return HEPSI
    return sahiplik._ortak_yol(a, b)


def _kritik(isler: dict[str, Is]) -> tuple[float, list[str]]:
    """Bağımlılık zincirinde en uzun ağırlıklı yol (döngüdeki işler atlanır)."""
    bellek: dict[str, tuple[float, list[str]]] = {}
    yolda: set[str] = set()

    def uz(k: str) -> tuple[float, list[str]]:
        if k in bellek:
            return bellek[k]
        if k in yolda:
            return 0.0, []
        yolda.add(k)
        en: tuple[float, list[str]] = (0.0, [])
        for d in isler[k].bagimli:
            if d in isler:
                v = uz(d)
                if v[0] > en[0]:
                    en = v
        yolda.discard(k)
        bellek[k] = (en[0] + isler[k].agirlik, [*en[1], k])
        return bellek[k]

    return max((uz(k) for k in isler), key=lambda v: v[0], default=(0.0, []))


def simule(isler: list[Is], tavan: int, tavan_neden: str = "") -> Sonuc:
    """Liste zamanlama. Sıra önceliktir: hazır işlerden listede önce gelen, boş şeride önce girer."""
    tavan = max(1, tavan)
    tum = {
        i.kod: Is(
            i.kod,
            i.dal,
            max(0.0, i.agirlik),
            [d for d in i.bagimli if d != i.kod],
            [_norm(p) if p != HEPSI else HEPSI for p in i.dosyalar] or [HEPSI],
        )
        for i in isler
    }
    sira = [i.kod for i in isler]
    bitti: dict[str, float] = {}
    calisan: dict[str, tuple[int, float]] = {}  # kod -> (şerit, bitiş)
    yerlesim: list[Yerlesim] = []
    bekletme: Counter[str] = Counter()
    t = 0.0
    while True:
        bos = [s for s in range(tavan) if s not in {v[0] for v in calisan.values()}]
        for k in sira:
            if not bos:
                break
            if k in bitti or k in calisan:
                continue
            i = tum[k]
            if any(d in tum and d not in bitti for d in i.bagimli):
                continue
            engel = next((o for c in calisan if (o := _cakisan(i.dosyalar, tum[c].dosyalar))), None)
            if engel:
                bekletme[engel] += 1
                continue
            s = bos.pop(0)
            calisan[k] = (s, t + i.agirlik)
            yerlesim.append(Yerlesim(k, i.dal, s, t, t + i.agirlik))
        if not calisan:
            break
        t = min(v[1] for v in calisan.values())
        for k in [k for k, v in calisan.items() if v[1] <= t]:
            bitti[k] = t
            del calisan[k]
    dal_ajan: dict[str, int] = {}
    for y in yerlesim:
        es = sum(1 for z in yerlesim if z.dal == y.dal and z.basla <= y.basla < z.bitis)
        dal_ajan[y.dal] = max(dal_ajan.get(y.dal, 0), es)
    kritik_yol, kritik = _kritik(tum)
    return Sonuc(
        tavan=tavan,
        tavan_neden=tavan_neden,
        yerlesim=yerlesim,
        bitis=t,
        seri=sum(i.agirlik for i in tum.values()),
        kritik_yol=kritik_yol,
        kritik=kritik,
        dal_ajan=dal_ajan,
        dosya_bekletme=dict(bekletme),
        cozulmeyen=[k for k in sira if k not in bitti],
    )


def efor_agirliklari(olaylar: list[dict[str, Any]]) -> dict[str, float]:
    """Efor sınıfı -> göreli ağırlık (sınıf medyanı / genel medyan). Süre yoksa boş sözlük."""
    gruplar: dict[str, list[float]] = {}
    for o in olaylar:
        s = o.get("sure")
        if o.get("olay") != "kos_kaydet" or not o.get("kademe") or not isinstance(s, int | float) or s <= 0:
            continue
        gruplar.setdefault(str(o["kademe"]), []).append(float(s))
    if not gruplar:
        return {}
    genel = statistics.median([s for g in gruplar.values() for s in g])
    return {k: statistics.median(g) / genel for k, g in gruplar.items()}


def _dal(h: Harita, m: Madde) -> str:
    atalar = h.atalar(m)
    return (atalar[-1] if atalar else m).kod


def _efor(m: Madde) -> str:
    """Madde `efor::`, yoksa alan notunun `efor`."""
    return m.deger("efor") or (m.alan.on_str("efor") if m.not_ is not None else "")


def harita_isleri(h: Harita, agirlik: dict[str, float], ortak: list[str] | None = None) -> list[Is]:
    """Açık yaprak maddeler harita sırasıyla. Atanın bağımlılığı da sayılır; kapalı maddeye bağımlılık düşer."""
    skip = {_norm(p) for p in ortak or []}
    acik = [m for m in h.maddeler.values() if m.yaprak and m.kutu in (" ", "/")]
    acik_id = {m.id for m in acik}
    sonuc: list[Is] = []
    for m in acik:
        bag = sorted({h.maddeler[d].kod for x in [m, *h.atalar(m)] for d in x.bagimli if d in acik_id and d != m.id})
        dos = [p for p in dosyalar(m) if _norm(p) not in skip]
        if not dos or sahiplik.paralel_hayir(m):
            dos = [HEPSI]
        sonuc.append(Is(m.kod, _dal(h, m), agirlik.get(_efor(m), 1.0), bag, dos))
    return sonuc


def hesapla(ayar: Ayar, h: Harita, tavan: int | None = None) -> Sonuc:
    from . import olay, yuva

    if tavan is None:
        tavan, neden = yuva.genislik_neden(ayar)
    else:
        neden = "elle"
    agirlik = efor_agirliklari(olay.oku(ayar.durum_dizini))
    return simule(harita_isleri(h, agirlik, sahiplik.ortak_dosyalar(ayar)), tavan, neden)


def metin(s: Sonuc) -> str:
    satir = [
        f"tavan {s.tavan}" + (f" ({s.tavan_neden})" if s.tavan_neden else ""),
        f"{len(s.yerlesim)} iş · seri {s.seri:.1f} · bitiş {s.bitis:.1f} · hızlanma {s.hizlanma:.2f}×"
        f" · kritik yol {s.kritik_yol:.1f}",
        f"darboğaz: {s.darbogaz}",
        "dal başına ajan: " + (", ".join(f"{d} {n}" for d, n in sorted(s.dal_ajan.items())) or "yok"),
    ]
    return "\n".join(satir)
