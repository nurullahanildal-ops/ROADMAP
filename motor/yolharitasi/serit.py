"""MOT-BAS-111a: şerit simülasyonu (F-0054). Hiçbir şey başlatmaz, madde durumu değiştirmez.

Açık yaprak maddeler liste zamanlamasıyla yerleştirilir: bir iş, bağımlılıkları bitince ve çalışan hiçbir işle aynı
dosyayı paylaşmıyorsa boş şeride girer; şerit sayısı tavandır. Tavan `yuva.genislik_neden` ile gelir: oto kipte paralel
sınaması geçmeyen projede tavan 1 gösterilir.

Ağırlık: olay günlüğündeki `kos_kaydet` süreleri efor sınıfı (`kademe`) başına medyan, tüm sürelerin medyanına bölünür
(tipik iş = 1). Sınıfın geçmişi yoksa ağırlık 1. Dosya bilgisi olmayan ya da `paralel:: hayir` iş herkesle çakışır.

Çıktı: zaman çizelgesi, dal (kök madde) başına en çok eş zamanlı ajan, hızlanma (seri toplam / bitiş süresi) ve darboğaz
(kritik yol, tavan ya da en çok bekleten dosya).

Toplama önerisi (MOT-BAS-112b): bir dalda en az `toplama_esik` işin dokunduğu dosya (sıcak dosya: komut kaydı, liste, indeks)
için dal sonuna tek toplama maddesi önerilir. O işler sıcak dosyayı bırakır, kabulleri modül düzeyinde yazılır (kendi modülü +
testi); kayıt ve komut testi toplama maddesindedir, toplama maddesi onlara bağımlıdır. Öneri toplamalı planı yeniden simüle
edip önce / sonra hızlanmasını söyler; uygulamaz, maddeye yazmaz. Kalıp mimari planın `Yapı` bölümüne kayıt / parça dosyası
olarak yazılır (şablon `[[faktor]] mimari`)."""

from __future__ import annotations

import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from . import sahiplik
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .hata import YhHata
from .sira import dosyalar

HEPSI = "*"  # dosya bilgisi yok / paralel:: hayir: herkesle çakışır
TOPLAMA_ESIK = 3  # aynı dalda bu kadar iş aynı dosyaya dokunursa toplama önerilir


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
class Toplama:
    """Bir dal için toplama maddesi önerisi. `isler` sıcak dosyaya dokunan işler: toplama onlara bağımlı."""

    dal: str
    dosyalar: list[str]
    isler: list[str]
    once: float  # öneri öncesi hızlanma
    sonra: float  # toplamalı planın hızlanması

    @property
    def kod(self) -> str:
        return f"{self.dal}-toplama"

    @property
    def baslik(self) -> str:
        return f"Toplama: {', '.join(self.dosyalar)} kaydı ({len(self.isler)} işin komut / kayıt satırı tek yerde)"

    @property
    def kabul(self) -> str:
        return f"{', '.join(self.dosyalar)}: {len(self.isler)} işin kaydı ve komut testi burada; bağımlı: {', '.join(self.isler)}"

    @property
    def is_kabul(self) -> str:
        """Sıcak dosyayı bırakan işlerin kabul kalıbı."""
        return f"modül düzeyinde: kendi modülü ve testi; {', '.join(self.dosyalar)} kaydı ve komut testi {self.kod} maddesinde"

    def satirlar(self) -> list[str]:
        d = ", ".join(self.dosyalar)
        return [
            f"toplama önerisi ({self.dal}): {self.baslik} · hızlanma {self.once:.2f}× → {self.sonra:.2f}×",
            f"  dal sonuna {self.kod} · dosyalar:: {d} · kabul:: {self.kabul}",
            f"  {', '.join(self.isler)}: dosyalar:: listesinden {d} çıkar · kabul:: {self.is_kabul}",
            "  kalıp: mimari plan Yapı bölümüne kayıt / parça dosyası (her iş kendi parçasını yazar, kayıt tek yerde)",
        ]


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
    toplama: list[Toplama] = field(default_factory=list)
    kota: str = ""  # MOT-KOS-104e: uzak makine açıksa kota notu
    uzak: dict[int, str] = field(default_factory=dict)  # MOT-KOS-105a: yuva numarası -> uzak makine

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


def simule(isler: list[Is], tavan: int, tavan_neden: str = "", toplama_esik: int = 0) -> Sonuc:
    """Liste zamanlama. Sıra önceliktir: hazır işlerden listede önce gelen, boş şeride önce girer.
    `toplama_esik` > 1 ise sıcak dosyalar için toplama önerisi de hesaplanır (`toplama_onerisi`)."""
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
        toplama=toplama_onerisi(isler, tavan, toplama_esik) if toplama_esik > 1 else [],
    )


def sicak_dosyalar(isler: list[Is], esik: int = TOPLAMA_ESIK) -> dict[str, dict[str, list[str]]]:
    """Dal -> sıcak dosya -> ona dokunan işler (sırayla). Sıcak: dalda en az `esik` (en az 2) işin dokunduğu dosya;
    dosya bilgisi olmayan iş (`*`) sayılmaz, onun çaresi dar `dosyalar::`."""
    dallar: dict[str, dict[str, list[str]]] = {}
    for i in isler:
        for p in dict.fromkeys(_norm(p) for p in i.dosyalar if p != HEPSI):
            dallar.setdefault(i.dal, {}).setdefault(p, []).append(i.kod)
    sonuc: dict[str, dict[str, list[str]]] = {}
    for d, yollar in dallar.items():
        sicak = {p: k for p, k in yollar.items() if len(k) >= max(2, esik)}
        if sicak:
            sonuc[d] = sicak
    return sonuc


def toplama_onerisi(isler: list[Is], tavan: int, esik: int = TOPLAMA_ESIK) -> list[Toplama]:
    """Her dalın sıcak dosyaları tek toplama işinde: dokunan işler o dosyaları bırakır (yalnız sıcak dosyası olan iş kendi
    parça dosyasına düşer), dal sonuna toplama işi eklenir ve onlara bağımlı olur. Önce / sonra hızlanma bütün plan yeniden
    simüle edilerek ölçülür; her dalın önerisi ötekilerden bağımsız ölçülür."""
    once = simule(isler, tavan).hizlanma
    oneriler: list[Toplama] = []
    for d, sicak in sicak_dosyalar(isler, esik).items():
        dokunan = list(dict.fromkeys(k for kodlar in sicak.values() for k in kodlar))
        dokunan.sort(key=[i.kod for i in isler].index)
        t = Toplama(d, list(sicak), dokunan, once, 0.0)
        yeni: list[Is] = []
        for i in isler:
            dos = list(i.dosyalar)
            if i.kod in dokunan:
                dos = [p for p in dos if _norm(p) not in sicak] or [f"{i.kod}/parca"]
            yeni.append(Is(i.kod, i.dal, i.agirlik, list(i.bagimli), dos))
        son = max(n for n, i in enumerate(isler) if i.dal == d)
        yeni.insert(son + 1, Is(t.kod, d, 1.0, list(dokunan), list(sicak)))
        t.sonra = simule(yeni, tavan).hizlanma
        oneriler.append(t)
    return oneriler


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


def toplama_esigi(ayar: Ayar) -> int:
    """`[paralel] toplama_esik` (varsayılan 3); 0 ya da 1 öneriyi kapatır."""
    try:
        return int(ayar.ham.get("paralel", {}).get("toplama_esik", TOPLAMA_ESIK))
    except (TypeError, ValueError, AttributeError):
        return TOPLAMA_ESIK


def hesapla(ayar: Ayar, h: Harita, tavan: int | None = None) -> Sonuc:
    from . import olay, yuva

    if tavan is None:
        tavan, neden = yuva.genislik_taban(ayar)
    else:
        neden = "elle"
    agirlik = efor_agirliklari(olay.oku(ayar.durum_dizini))
    isler = harita_isleri(h, agirlik, sahiplik.ortak_dosyalar(ayar))
    s = simule(isler, tavan, neden, toplama_esigi(ayar))
    s.kota = yuva.kota_notu(ayar)
    s.uzak = uzak_yuvalar(ayar)
    return s


def uzak_yuvalar(ayar: Ayar) -> dict[int, str]:
    """MOT-KOS-105a: yuva numarası -> açık uzak makine (`uzak_yuva.dagit`); özellik kapalıysa ya da makine ayarı bozuksa
    boş (hatayı koşu açılışı verir)."""
    from . import uzak_yuva

    try:
        return {k: m.ad for k, m in uzak_yuva.dagit(ayar).items()}
    except (YhHata, OSError):
        return {}


def yuva_satiri(s: Sonuc) -> str:
    """Şerit N = yuva N+1: her yuvanın yeri ve simülasyonda ona düşen iş sayısı. Uzak yuva tavanı büyütmez (K-0261);
    tavanın dışında kalan uzak yuva ayrıca söylenir. Uzak makine yoksa boş."""
    if not s.uzak:
        return ""
    sayi = Counter(y.serit + 1 for y in s.yerlesim)
    parca = [f"{k} {s.uzak.get(k, 'yerel')} ({sayi[k]} iş)" for k in range(1, s.tavan + 1)]
    disarida = [f"{k} {ad}" for k, ad in sorted(s.uzak.items()) if k > s.tavan]
    if disarida:
        parca.append(f"tavan dışı: {', '.join(disarida)}")
    return "yuvalar: " + " · ".join(parca)


def metin(s: Sonuc) -> str:
    satir = [
        f"tavan {s.tavan}" + (f" ({s.tavan_neden})" if s.tavan_neden else ""),
        f"{len(s.yerlesim)} iş · seri {s.seri:.1f} · bitiş {s.bitis:.1f} · hızlanma {s.hizlanma:.2f}×"
        f" · kritik yol {s.kritik_yol:.1f}",
        f"darboğaz: {s.darbogaz}",
        "dal başına ajan: " + (", ".join(f"{d} {n}" for d, n in sorted(s.dal_ajan.items())) or "yok"),
    ]
    if s.kota:
        satir.insert(1, f"kota: {s.kota}")
    if yuvalar := yuva_satiri(s):
        satir.insert(1, yuvalar)
    for t in s.toplama:
        satir += t.satirlar()
    return "\n".join(satir)


def _fikir_mi(hedef: str) -> bool:
    return bool(re.fullmatch(r"F-\d+", hedef.strip(), re.IGNORECASE))


def kapsam(h: Harita, hedef: str) -> tuple[dict[str, str], str]:
    """MOT-BAS-111b: kapsamdaki madde kodu -> dal. Boş hedef: bütün harita (dal = kök madde). Madde kodu: altındaki
    maddeler, dal = hedefin doğrudan çocuğu (yaprak hedefte kendisi). Fikir kodu (F-xxxx): kendisinde ya da atasında
    `kaynak::` o fikri gösteren maddeler, dal = fikre bağlanan en üst madde."""
    if not hedef.strip():
        return {}, "bütün harita"
    if _fikir_mi(hedef):
        fid = hedef.strip().upper()
        desen = re.compile(rf"\b{re.escape(fid)}\b", re.IGNORECASE)
        kume: dict[str, str] = {}
        for m in h.maddeler.values():
            bagli = [x for x in [m, *h.atalar(m)] if desen.search(" ".join(x.alanlar.get("kaynak", [])))]
            if bagli:
                kume[m.kod] = bagli[-1].kod
        if not kume:
            raise YhHata(f"{fid}: bu fikre bağlı madde yok (kaynak:: ile)")
        return kume, f"fikir {fid}"
    k = h.madde(hedef)
    kume = {k.kod: k.kod}

    def soy(m: Madde, dal: str) -> None:
        for c in m.cocuklar:
            kume[c.kod] = dal
            soy(c, dal)

    for c in k.cocuklar:
        kume[c.kod] = c.kod
        soy(c, c.kod)
    return kume, f"dal {k.kod}"


def hesapla_kapsam(ayar: Ayar, h: Harita, hedef: str = "", tavan: int | None = None) -> tuple[Sonuc, str]:
    """Kuru dalganın simülasyon kipi (MOT-BAS-111b): bütün harita, bir dal ya da bir fikrin maddeleri."""
    if not hedef.strip():
        return hesapla(ayar, h, tavan), "bütün harita"
    from . import olay, yuva

    kume, ad = kapsam(h, hedef)
    if tavan is None:
        tavan, neden = yuva.genislik_taban(ayar)
    else:
        neden = "elle"
    agirlik = efor_agirliklari(olay.oku(ayar.durum_dizini))
    isler = [i for i in harita_isleri(h, agirlik, sahiplik.ortak_dosyalar(ayar)) if i.kod in kume]
    for i in isler:
        i.dal = kume[i.kod]
        i.bagimli = [b for b in i.bagimli if b in kume]  # kapsam dışı bağımlılık simülasyonda beklenmez
    s = simule(isler, tavan, neden, toplama_esigi(ayar))
    s.kota = yuva.kota_notu(ayar)
    s.uzak = uzak_yuvalar(ayar)
    return s, ad


def calistir(ayar: Ayar, hedef: str = "", tavan: int | None = None) -> str:
    s, ad = hesapla_kapsam(ayar, Harita.yukle(ayar), hedef, tavan)
    return f"şerit simülasyonu · {ad} · hiçbir şey başlatılmadı\n" + metin(s)
