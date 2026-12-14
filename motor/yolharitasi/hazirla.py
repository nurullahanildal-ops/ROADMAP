"""Kos hazırlığı (MOT-KOS-62, F-0042): açık sorunları kos teşhis sınıflarıyla sınıflar.
62a: hata / bağımlılık / büyük sınıfı, çözümü olmayan sorun → P0 çözüm maddesi. Çözüm maddesi zaten varsa
(sorunun `cozum` alanı, maddenin `sorun::` alanı ya da bekleyen istek) yenisi açılmaz; çalıştırma tekrarında aynı
sorun için ikinci madde olmaz. 62b: dış sorun (kurulum, hesap, kişinin işi; K-0203) madde açmaz, yeni teşhis ya da sorun
yazmaz; yalnız tek satır "senden bekleyen" olarak anılır, madde sorun kapanana kadar bekler.
62c: dolu dersin "Nasıl yakalanır" satırının testte / kodda karşılığı yoksa P1 önlem maddesi, aynı ders bir kez; ders maddesini
ekip üyesi makine açmaz, ana makine açar (EKO-KSF-16).
62d: `baslangic` sorun + ders planını çalıştırıp `sira duzenle` ile sıralar; `yh kos devret` başında çağrılır.
MOT-KOS-113: sınırlı koşuda hazırlık hedef maddeleri sınırın dışına itmez; `sinirli_baslangic` gerekirse sınırı büyütür."""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import git, istek, olay
from .ayar import Ayar
from .harita import Harita, Sorun

COZULEBILIR = ("hata", "bagimlilik", "buyuk")
_TUR_SINIF = {"hata": "hata"}  # sınıfı yazılmamış eski kayıtlar: sorun türünden


@dataclass
class Plan:
    sorun: str
    sinif: str
    madde: str
    yeni: bool  # False: var olan madde sorunun çözümü olarak bağlandı


def sinif_of(s: Sorun) -> str:
    return s.sinif or _TUR_SINIF.get(s.tur, "")


def _var_olan(ayar: Ayar, h: Harita, s: Sorun) -> str | None:
    """Sorun için zaten açık bir çözüm yolu var mı: maddenin `sorun::` alanı ya da bekleyen istek."""
    for m in h.maddeler.values():
        if s.id in m.alanlar.get("sorun", []) and m.id != s.madde and not h.bitmis(m.id) and m.alanlar.get("oncelik"):
            return m.id
    for i in istek.liste(ayar):
        if i.durum != "çözüldü" and i.hedef.strip().upper() == s.id:
            return i.madde or "istek"
    return None


def sorunlari_planla(ayar: Ayar, uygula: bool = True) -> list[Plan]:
    """Açık, çözümsüz, sınıfı hata / bağımlılık / büyük sorunlar için P0 çözüm maddesi açar (uygula=False: yalnız liste)."""
    from . import islem

    sonuc: list[Plan] = []
    h = Harita.yukle(ayar)
    for s in istek.cozumsuz(h):
        sinif = sinif_of(s)
        if sinif not in COZULEBILIR:
            continue
        m = h.maddeler.get(s.madde)
        if m is None:
            continue
        var = _var_olan(ayar, h, s)
        if var is not None:
            if uygula and var in h.maddeler:
                islem._on_ayarla(s.yol, "cozum", var)
            sonuc.append(Plan(s.id, sinif, var, False))
            continue
        if not uygula:
            sonuc.append(Plan(s.id, sinif, "", True))
            continue
        alanlar = {"oncelik": "P0", "sorun": s.id, "kaynak": f"sorun {s.id}", "sade": "Açık sorun için çözüm yapılır."}
        baslik = f"Çözüm: {s.baslik}"[:120]
        kimlik = islem.ekle(ayar, m.alan.kod, baslik, bulundu=m.id, alanlar=alanlar)
        if s.tur != "hata" and not h.bitmis(m.id):
            islem._bagimli(ayar, m.id, kimlik)  # engel sorunu: madde çözüm bitince açılır
        islem._on_ayarla(s.yol, "cozum", kimlik)
        olay.yaz(ayar.durum_dizini, "sorun_planla", sorun=s.id, sinif=sinif, madde=kimlik)
        sonuc.append(Plan(s.id, sinif, kimlik, True))
        h = Harita.yukle(ayar)
    return sonuc


def dis_bekleyenler(ayar: Ayar) -> list[Sorun]:
    """Açık dış sorunlar (K-0203): kişiden bekleyenler. Yalnız okur; madde ve sorun açmaz. Aynı madde + aynı başlık bir kez."""
    h = Harita.yukle(ayar)
    gorulen: set[tuple[str, str]] = set()
    sonuc: list[Sorun] = []
    for _, s in sorted(h.sorunlar.items()):
        if s.durum != "acik" or (sinif_of(s) != "dis" and s.tur != "dis"):
            continue
        anahtar = (s.madde, s.baslik.strip().casefold())
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        sonuc.append(s)
    return sonuc


_CI = re.compile(r"\bCI\b|\brun link")


def yerelde_kalan(ayar: Ayar) -> str:
    """CI ana dala gitmeyen işi koşmaz (EKO-KSF-23): itilmemiş commit / commit'siz dosya sayısı; yoksa boş. Ağa çıkmaz.

    Harita notları sayılmaz: koşu onları sürekli değiştirir."""
    disi = ["--", ".", f":(exclude){ayar.harita.relative_to(ayar.kok).as_posix()}"]
    commit = ""
    for taban in ("origin/main", "@{upstream}"):  # ekip dalı itilmiş olsa da ana dalda değilse CI yok
        c = git._git(ayar.kok, "rev-list", "--count", f"{taban}..HEAD", *disi)
        if c is not None:
            commit = c.strip()
            break
    else:
        return ""  # uzak dal yok: CI de yok
    dosya = len((git._git(ayar.kok, "status", "--porcelain", *disi) or "").splitlines())
    parca = [f"{commit} itilmemiş commit"] if commit != "0" else []
    if dosya:
        parca.append(f"{dosya} commit'siz dosya")
    return ", ".join(parca)


def dis_satiri(ayar: Ayar) -> str:
    """Tek satır hatırlatma; bekleyen dış sorun yoksa boş."""
    d = dis_bekleyenler(ayar)
    if not d:
        return ""
    ilk = "; ".join(f"{s.id} {s.baslik}" for s in d[:2]) + (f" (+{len(d) - 2})" if len(d) > 2 else "")
    satir = f"senden bekleyen: {ilk} · madde bekler, yeni sorun açılmaz"
    ci = [s.id for s in d if _CI.search(s.yol.read_text(encoding="utf-8"))]
    yerel = yerelde_kalan(ayar) if ci else ""
    if yerel:
        satir += f" · {', '.join(ci[:3])}: {yerel} yalnız bu bilgisayarda; main'e gitmeden CI koşmaz"
    return satir


_YAKALA_JETON = re.compile(r"`([^`]+)`|\b(test_\w+)|\b([\w/.-]+\.py)")


def _yakala_satiri(metin: str) -> str:
    st = metin.splitlines()
    if "## Nasıl yakalanır" not in st:
        return ""
    i = st.index("## Nasıl yakalanır") + 1
    ek: list[str] = []
    for s in st[i:]:
        if s.startswith("## "):
            break
        ek.append(s)
    return " ".join(ek).strip()


def _jetonlar(satir: str) -> list[str]:
    cikti: list[str] = []
    for m in _YAKALA_JETON.finditer(satir):
        j = next(g for g in m.groups() if g).strip()
        if len(j) >= 4:
            cikti.append(j)
    return cikti


def _karsilik_var(ayar: Ayar, jetonlar: list[str]) -> bool:
    """Jetonlardan biri tests/ ya da motor/ altında dosya yolu ya da içerik olarak geçiyorsa karşılık var."""
    dosyalar = [p for ad in ("tests", "motor") for p in (ayar.kok / ad).rglob("*.py") if "__pycache__" not in p.parts]
    icerik: list[str] | None = None
    for j in jetonlar:
        if any(j.replace("\\", "/") in p.relative_to(ayar.kok).as_posix() for p in dosyalar):
            return True
        if icerik is None:
            icerik = [p.read_text(encoding="utf-8", errors="replace") for p in dosyalar]
        if any(j in t for t in icerik):
            return True
    return False


def dersleri_planla(ayar: Ayar, uygula: bool = True) -> list[Plan]:
    """Dolu (taslak olmayan) dersin yakalama satırı testte / kodda karşılıksızsa P1 önlem maddesi açar.

    Aynı ders için `ders::` alanlı madde (açık ya da bitmiş) varsa yenisi açılmaz. Yakalama satırı olmayan ders atlanır.
    Ekip üyesi makine (`git config yh.ekip uye`) ders maddesi açmaz: ders kaydı iki klonda aynı, ikisi de açarsa
    madde ikilenir; ana makine açar, üye ana daldan alır (EKO-KSF-16).
    """
    from . import ekip, islem, kalip

    if ekip.makine_rolu(ayar.kok) == "uye":
        return []

    kok = ayar.baglayici("hafiza")
    if kok is None or not kok.is_dir():
        return []
    h = Harita.yukle(ayar)
    alan = h.notlar[0].kod if h.notlar else None
    var = {d for m in h.maddeler.values() for d in m.alanlar.get("ders", [])}
    sonuc: list[Plan] = []
    for yol in sorted(kok.glob("*.md")):
        if yol.name == "00_INDEX.md" or yol.stem in var:
            continue
        metin_ = yol.read_text(encoding="utf-8")
        if kalip.ust_bilgi(metin_).get("taslak") == "evet":
            continue
        from .hafiza import kural_metni

        satir = _yakala_satiri(kural_metni(metin_))  # P12: [tahmin] satırı önlem maddesi açmaz
        if not satir or _karsilik_var(ayar, _jetonlar(satir)):
            continue
        if not uygula:
            sonuc.append(Plan(yol.stem, "ders", "", True))
            continue
        hedef = _ders_alani(h, satir) or alan
        if hedef is None:
            continue
        baslik = f"Önlem: {metin_.splitlines()[0].lstrip('# ').strip()}"[:120]
        sade = "Derse karşı önlem koda ya da teste girer."
        alanlar = {"oncelik": "P1", "ders": yol.stem, "kaynak": f"ders {yol.stem}", "sade": sade}
        kimlik = islem.ekle(ayar, hedef, baslik, alanlar=alanlar)
        olay.yaz(ayar.durum_dizini, "ders_planla", ders=yol.stem, madde=kimlik)
        sonuc.append(Plan(yol.stem, "ders", kimlik, True))
        h = Harita.yukle(ayar)
    return sonuc


def _ders_alani(h: Harita, satir: str) -> str | None:
    """Yakalama satırında geçen madde kodunun alanı (ör. MOT-KOS-28 → alan MOT-KOS)."""
    for m in re.finditer(r"\b([A-Za-z]+-[A-Za-z]+)-\d+[a-z]?\b", satir):
        for n in h.notlar:
            if n.kod.lower() == m.group(1).lower():
                return str(n.kod)
    return None


def metin(planlar: list[Plan]) -> str:
    if not planlar:
        return "sorun planı: çözülecek sorun yok"
    st = [f"sorun planı: {len(planlar)} sorun"]
    for p in planlar:
        st.append(f"- {p.sorun} ({p.sinif}) → {p.madde or 'yeni P0 madde'}{'' if p.yeni else ' (var olan)'}")
    return "\n".join(st)


def baslangic(ayar: Ayar) -> str:
    """Kos başı hazırlık (62d): sorunları, dersleri maddeye çevir, dış hatırlatmayı ver, sonra `sira duzenle`.

    Çıktı tek satır; açılan madde de düzenlenen madde de yoksa boş. Hata koşuyu durdurmaz.

    Ekipte üye makine (laptop) bu bütün-harita yazılarını yapmaz: 2026-12-10'da laptop her yeniden başlayışta masaüstü
    alanlarının notlarına `oncelik::` yazıyor, aynı ders / sorundan ikinci madde açıyordu; madde dalı ana dala not
    çakışmasıyla birleşmiyor, iki makine de bekliyordu. Tek yazar ana makinedir; üye sonucu ana dal üstünden alır."""
    from . import ekip_kos, onemsira

    if ekip_kos.rol(ayar.kok) == "uye":
        dis = dis_satiri(ayar)
        return f"hazırlık: {dis}" if dis else ""
    try:
        s = sorunlari_planla(ayar)
        d = dersleri_planla(ayar)
        duzen = onemsira.duzenle(ayar, True)
    except Exception as e:  # hazırlık koşuyu engellemez
        return f"hazırlık atlandı: {type(e).__name__}"
    parca = []
    if s or d:
        parca.append(f"{len(s)} sorun + {len(d)} ders maddesi")
    if duzen["yazilan"]:
        parca.append(f"{len(duzen['yazilan'])} madde sıralandı")
    dis = dis_satiri(ayar)
    if dis:
        parca.append(dis)
    return "hazırlık: " + " · ".join(parca) if parca else ""


def _kos_sirasi(ayar: Ayar) -> list[str]:
    """Sürücünün alacağı işlerin sırası: kişi / onay kapısındaki madde tur harcamaz, sayılmaz."""
    from . import sira

    h = Harita.yukle(ayar)
    return [k for k in sira.tam_sira(h) if sira.kapi(h, h.maddeler[k], otomatik=True) is None]


def sinirli_baslangic(ayar: Ayar, azami: int) -> tuple[int, str]:
    """`baslangic` + sınır koruması (MOT-KOS-113). Dönüş: (yeni sınır, çıktı).

    Hazırlıktan önceki sıranın ilk `azami` maddesi sınırın içinde kalır: hazırlıkta açılan ya da öne alınan madde
    onlardan sonraya düşerse sınır aynı kalır, önlerine girerse sınır sonuncusuna yetecek kadar büyür ve çıktıda yazar."""
    try:
        hedef = _kos_sirasi(ayar)[: max(azami, 0)]
    except Exception as e:  # koruma kurulamazsa koşu yine başlar, ama bu söylenir
        hedef, hata = [], f"sınır koruması atlandı: {type(e).__name__}"
    else:
        hata = ""
    cikti = baslangic(ayar)
    if hedef:
        try:
            yer = {k: i for i, k in enumerate(_kos_sirasi(ayar), 1)}
        except Exception as e:
            hata = f"sınır koruması atlandı: {type(e).__name__}"
        else:
            gereken = max((yer.get(k, 0) for k in hedef), default=0)
            if gereken > azami:
                ek = f"sınır {azami} → {gereken}: hazırlıkta açılan / öne alınan iş ilk {len(hedef)} maddenin önüne girdi"
                return gereken, "\n".join(x for x in (cikti, ek) if x)
    return azami, "\n".join(x for x in (cikti, hata) if x)
