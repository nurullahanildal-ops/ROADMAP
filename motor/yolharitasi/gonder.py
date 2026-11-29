"""MOT-HRT-33a (F-0026): commit önerisi. Salt okuma: git'e yazmaz, olay yazmaz.

Commit'lenmemiş yollar maddelere `dosyalar::` ile bağlanır; her madde bir grup, iletisi oto commit ile aynı biçimde.
Hiçbir maddeye bağlanmayan yollar "sahipsiz" gruptur (yalnız kişi derse commit'lenir, 33b). Gizli dosya (ad ya da içerik
gizlilik denetimine takılan) hiçbir gruba girmez; engel olarak nedeniyle listelenir. Harita kasasındaki notlar ayrı grup.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import gizlilik, koruma
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .sira import dosyalar

ICERIK_EN_COK = 1_000_000  # bundan büyük dosyanın içeriği taranmaz


@dataclass
class Grup:
    kod: str  # madde kodu
    baslik: str
    yollar: list[str] = field(default_factory=list)
    mesaj: str = ""


@dataclass
class Oneri:
    gruplar: list[Grup] = field(default_factory=list)
    kasa: Grup | None = None
    sahipsiz: list[str] = field(default_factory=list)
    gizli: list[tuple[str, str]] = field(default_factory=list)  # (yol, neden)

    @property
    def bos(self) -> bool:
        return not (self.gruplar or self.kasa or self.sahipsiz or self.gizli)


def _eslesir(yol: str, desen: str) -> int:
    """Desen yola uyuyorsa desen uzunluğu (daha özgül = daha uzun), uymuyorsa 0."""
    d = desen.rstrip("/")
    return len(d) if d and (yol == d or yol.startswith(d + "/")) else 0


def _oncelik(h: Harita, m: Madde) -> int:
    """Aynı yolu birden çok madde istiyorsa: kapanmış kanıtlı > yapılan `[/]` > diğerleri."""
    if h.etkin(m) == "x" and m.deger("kanit"):
        return 2
    return 1 if m.kutu == "/" else 0


def _sahip(h: Harita, yol: str, adaylar: list[tuple[Madde, list[str]]]) -> Madde | None:
    en = (0, 0, 0)
    bulunan: Madde | None = None
    for sira, (m, desenler) in enumerate(adaylar):
        uzun = max((_eslesir(yol, d) for d in desenler), default=0)
        if not uzun:
            continue
        puan = (_oncelik(h, m), uzun, -sira)
        if bulunan is None or puan > en:
            en, bulunan = puan, m
    return bulunan


def gizli_neden(kok: Path, yol: str, terim: set[str], ev_adi: str, kamu: set[str]) -> str:
    """Yol commit'e girmemeli mi: neden metni; girebilirse boş."""
    if koruma.gizli_mi(yol):
        return "gizli dosya adı"
    p = kok / yol
    try:
        if not p.is_file() or p.stat().st_size > ICERIK_EN_COK:
            return ""
        ham = p.read_bytes()
    except OSError:
        return ""
    if b"\0" in ham[:4096]:
        return ""
    if any(x in yol.lower() for x in terim):
        return "dosya adında kişisel bilgi"
    for i, satir in enumerate(ham.decode("utf-8", errors="replace").splitlines(), 1):
        for tur, _parca in gizlilik.satir_denetle(satir, terim, ev_adi, kamu):
            return f"içerik: {tur} (satır {i})"
    return ""


def oner(ayar: Ayar, h: Harita, degisen: list[str] | None = None) -> Oneri:
    """Commit'lenmemiş yolları gruplar; hiçbir şeye yazmaz. `degisen` verilmezse git durumundan okunur."""
    yollar = sorted({y for y in (koruma.degisenler(ayar) if degisen is None else degisen) if not koruma._disarida(y)})
    o = Oneri()
    if not yollar:
        return o
    terim = gizlilik.terimler(ayar.kok)
    kamu = gizlilik.kamu_kimligi(ayar.kok)
    ev_adi = gizlilik._ev_adi()
    adaylar = [(m, dosyalar(m)) for m in h.maddeler.values() if dosyalar(m)]
    kasa = koruma._kasa(ayar)
    kasa_var = bool(kasa) and kasa != "./"
    gruplar: dict[str, Grup] = {}
    kasa_g = Grup("kasa", "harita notları")
    for y in yollar:
        neden = gizli_neden(ayar.kok, y, terim, ev_adi, kamu)
        if neden:
            o.gizli.append((y, neden))
        elif kasa_var and y.startswith(kasa):
            kasa_g.yollar.append(y)
        elif (m := _sahip(h, y, adaylar)) is not None:
            g = gruplar.setdefault(m.id, Grup(m.kod, m.baslik, mesaj=koruma.madde_mesaji(m)))
            g.yollar.append(y)
        else:
            o.sahipsiz.append(y)
    o.gruplar = sorted(gruplar.values(), key=lambda g: g.kod)
    if kasa_g.yollar:
        kasa_g.mesaj = "yh: harita notları\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
        o.kasa = kasa_g
    return o


def _liste(yollar: list[str], en_cok: int = 8) -> list[str]:
    s = [f"    {y}" for y in yollar[:en_cok]]
    if len(yollar) > en_cok:
        s.append(f"    … +{len(yollar) - en_cok} dosya")
    return s


def metin(o: Oneri) -> str:
    """`yh commit` (öneri) çıktısı: düz Türkçe, neyin hangi işle kaydedileceği."""
    if o.bos:
        return "Commit'lenecek bir şey yok: değişiklik görünmüyor."
    s = ["Commit önerisi (salt okuma; hiçbir şey kaydedilmedi):"]
    for g in o.gruplar:
        s.append(f"- {g.kod} {g.baslik[:70]}: {len(g.yollar)} dosya")
        s += _liste(g.yollar)
        s.append(f"    ileti: {g.mesaj.splitlines()[0]}")
    if o.kasa:
        s.append(f"- harita notları: {len(o.kasa.yollar)} dosya")
        s += _liste(o.kasa.yollar, 4)
    if o.sahipsiz:
        s.append(f"- SAHİPSİZ: {len(o.sahipsiz)} dosya, hiçbir işe bağlı değil; yalnız sen dersen commit'lenir")
        s += _liste(o.sahipsiz)
    if o.gizli:
        s.append(f"- ENGELLENDİ: {len(o.gizli)} gizli dosya commit'e girmez")
        s += [f"    {y} ({n})" for y, n in o.gizli[:8]]
    n = sum(len(g.yollar) for g in o.gruplar) + (len(o.kasa.yollar) if o.kasa else 0)
    s.append(f"Toplam {len(o.gruplar) + (1 if o.kasa else 0)} commit, {n} dosya. Uygula: yh commit uygula")
    return "\n".join(s)
