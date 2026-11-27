"""Ana dallar (MOT-GOR-5b): projeye göre işlevsel kategoriler; alan → ana dal eşlemesi `.yolharitasi.toml` içinde.

Ajan önerir (`oner`), kişi tek soruda onaylar (`sor`), onay gelince eşleme ayara yazılır (`yaz`).
Eşlemesiz alan `yh dogrula`da uyarıdır.
"""

from __future__ import annotations

from .ayar import AYAR_ADI, AnaDal, Ayar
from .harita import Harita
from .hata import YhHata

# Öneri sırası: ilk eşleşen anahtar kelime kazanır; hiçbiri uymazsa işleyiş.
VARSAYILAN = (
    ("ARAYUZ", "Arayüz", ("görünüm", "arayüz", "ekran", "harita", "kart", "eklenti", "ui")),
    ("KURULUM", "Kurulum", ("kurulum", "yayın", "sürüm", "paket")),
    ("VERI", "Veri", ("bilgi", "hafıza", "veri", "katman", "durum")),
    ("ISLEYIS", "İşleyiş", ()),
)


def alan_kodlari(h: Harita) -> list[str]:
    return [n.kod.upper() for n in h.notlar if n.kod]


def eksik(ayar: Ayar, h: Harita) -> list[str]:
    """Hiçbir ana dala bağlı olmayan alan kodları. Ayarda ana dal yoksa hepsi eksiktir."""
    return [k for k in alan_kodlari(h) if ayar.ana_dal(k) is None]


def fazla(ayar: Ayar, h: Harita) -> list[tuple[str, str]]:
    """Eşlemede olup haritada olmayan alan kodları: (ana dal, alan)."""
    var = set(alan_kodlari(h))
    return [(d.kod, a) for d in ayar.ana_dallar for a in d.alanlar if a not in var]


def oner(ayar: Ayar, h: Harita) -> list[AnaDal]:
    """Eşlemesiz alanlar için ana dal önerisi: varolan eşleme korunur, yeni alanlar başlığına göre dağıtılır."""
    ad_of = {n.kod.upper(): f"{n.yol.stem} {n.kod}".lower() for n in h.notlar if n.kod}
    yeni: dict[str, list[str]] = {}
    for k in eksik(ayar, h):
        metin = ad_of.get(k, k.lower())
        kod = next((d[0] for d in VARSAYILAN if any(w in metin for w in d[2])), "ISLEYIS")
        mevcut = next((d.kod for d in ayar.ana_dallar if d.kod == kod), kod)
        yeni.setdefault(mevcut, []).append(k)
    sonuc: list[AnaDal] = []
    adlar = {d[0]: d[1] for d in VARSAYILAN}
    for d in ayar.ana_dallar:
        sonuc.append(AnaDal(d.kod, d.ad, d.alanlar + tuple(yeni.pop(d.kod, []))))
    for kod, alanlar in yeni.items():
        sonuc.append(AnaDal(kod, adlar.get(kod, kod.title()), tuple(alanlar)))
    return sonuc


def metin(dallar: list[AnaDal]) -> str:
    return "; ".join(f"{d.ad}: {', '.join(d.alanlar)}" for d in dallar if d.alanlar)


def sor(ayar: Ayar, h: Harita | None = None, dugum: str = "") -> str:
    """Önerilen eşlemeyi kişiye TEK soruda sorar (süzgeç). Eksik yoksa soru açılmaz."""
    from . import suzgec

    h = h or Harita.yukle(ayar)
    if not eksik(ayar, h):
        return "eşleme tam: soru yok"
    oneri = "Öneriyi onayla"
    soru = f"Ana dal eşlemesi şöyle olsun mu? {metin(oner(ayar, h))}"
    r = suzgec.suz(ayar, soru, dugum, [oneri, "Elle düzenlerim"], oneri, tur="ana_dal", konu="ana-dal-esleme")
    return f"{r.karar}: {r.metin}"


def yaz(ayar: Ayar, dallar: list[AnaDal]) -> None:
    """Onaylanan eşlemeyi ayar dosyasının sonuna yazar; eski `[[ana_dal]]` blokları yenilenir, başka satıra dokunulmaz."""
    yol = ayar.kok / AYAR_ADI
    satirlar = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    kalan: list[str] = []
    atla = False
    for s in satirlar:
        if s.strip() == "[[ana_dal]]":
            atla = True
            continue
        if atla and s.startswith("["):
            atla = False
        if atla and (not s.strip() or "=" in s or s.startswith(" ")):
            continue
        atla = False
        kalan.append(s)
    govde = "\n".join(kalan).rstrip("\n")
    for d in dallar:
        if not d.alanlar:
            continue
        liste = ", ".join(f'"{a}"' for a in d.alanlar)
        govde += f'\n\n[[ana_dal]]\nkod = "{d.kod}"\nad = "{d.ad}"\nalanlar = [{liste}]'
    yol.write_text(govde + "\n", encoding="utf-8", newline="\n")


def onayla(ayar: Ayar, h: Harita | None = None) -> list[AnaDal]:
    """Kişi önerinin tamamını onayladı: öneri ayara yazılır."""
    h = h or Harita.yukle(ayar)
    dallar = oner(ayar, h)
    if not any(d.alanlar for d in dallar):
        raise YhHata("yazılacak eşleme yok: haritada alan yok")
    yaz(ayar, dallar)
    return dallar
