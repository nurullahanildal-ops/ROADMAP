"""MOT-BEY-13: kutuda bekleyen (`[?]`) soruları vekil cevaplar (F-0084). Sıfır token: model çağrılmaz.

Süzgeç (`suzgec.suz`) yalnız yeni soruyu görür; vekil açılmadan önce sorulmuş ya da motorun kendi yazdığı sorular
`[?]` kalıyordu. Sürücü her madde seçiminde `surucu_gecisi` çağırır, kişi `yh vekil` ile elle koşar.

Kişiye kalan: kritik soru (`suzgec.kritik`), kişi / korunan yol kapısı (`onay::` yalnız kişiden gelir), izin denetiminin
durdurduğu iş, "ben yaparım" cevabı, hat aşaması onayı, önerisiz soru, aynı maddede vekilin bir kez cevapladığı soru.
Ekip kipinde soruyu sahibi cevaplar (MOT-EKP-16): işaretsiz soru ana makinenindir.
"""

from __future__ import annotations

from typing import Any

from . import olay, suzgec
from .ayar import KISI_AYAR_ADI, Ayar, kisi_vekil
from .bilgi import kararlar
from .harita import Harita
from .hata import YhHata

YER_SORUSU = "Yeni maddelerde yer / sıra"
YER_KALSIN = "Maddeler böyle kalsın"


def ac() -> str:
    """`yh vekil ac`: bu makinede kişi ayarını açar. Var olan `[vekil]` bölümüne dokunmaz, yoksa sona ekler."""
    from . import kutu

    if kisi_vekil():
        return "vekil bu makinede zaten açık"
    yol = kutu.dizin() / KISI_AYAR_ADI
    eski = yol.read_text(encoding="utf-8-sig") if yol.is_file() else ""
    if "[vekil]" in eski:
        raise YhHata(f"{yol} içinde [vekil] kapalı yazılmış; açmak için orada `acik = true` yap")
    yol.parent.mkdir(parents=True, exist_ok=True)
    ayrac = "\n" if eski and not eski.endswith("\n") else ""
    yol.write_text(f"{eski}{ayrac}[vekil]\nacik = true\n", encoding="utf-8", newline="\n")
    return f"vekil açıldı ({yol}); kritik olmayan soruları yh cevaplar"


def _bizim(ayar: Ayar, m: Any) -> bool:
    from . import ekip

    rol = ekip.makine_rolu(ayar.kok)
    if not rol:
        return True
    sahip = str(m.deger("soru_makine") or "")
    return sahip == ekip.makine_adi(ayar.kok) if sahip else rol == "ana"


def _sec(ayar: Ayar, h: Harita, m: Any) -> tuple[str, str]:
    """(cevap, "") ya da ("", kişiye kalma nedeni)."""
    from .sira import kapi

    soru = str(m.deger("soru") or "")
    secenekler = [str(x) for x in m.alanlar.get("secenek", [])]
    neden = kapi(h, m, otomatik=True) or ""
    if suzgec.KAPI_SORUSU in soru or neden.startswith(("kapı: kişi", "kapı: korunan")):
        return "", "kişi onayı kapısı"
    if m.deger("hat"):
        return "", "hat aşaması onayı"
    if not soru:
        return "", "soru metni yok"
    tur, secim = "", str(m.deger("oneri") or (secenekler[0] if secenekler else ""))
    if soru.startswith(YER_SORUSU):  # vekil taşıma yapmaz: "yapılsın" yazıp yapmamak yanlış kayıt olur (fikir.kapi)
        tur, secim = "yer", YER_KALSIN if YER_KALSIN in secenekler else ""
    if not secim:
        return "", "öneri yok"
    if kritik := suzgec.kritik(ayar, soru, tur, str(m.deger("konu") or ""), m):
        return "", f"kritik: {kritik}"
    if engel := suzgec.vekil_diyemez(ayar, secim):
        return "", engel
    if any(k.kaynak == suzgec.VEKIL and k.dugum == m.id and k.soru == soru for k in kararlar(ayar)):
        return "", "vekil bir kez cevapladı, soru yeniden geldi"
    return secim, ""


def gecis(ayar: Ayar) -> dict[str, list[tuple[str, str]]]:
    """Bekleyen soruların tek geçişi. Döner: `cevaplanan` (kod, karar · cevap), `kalan` (kod, neden)."""
    sonuc: dict[str, list[tuple[str, str]]] = {"cevaplanan": [], "kalan": []}
    if not ayar.vekil:
        return sonuc
    for kimlik in [m.id for m in Harita.yukle(ayar).maddeler.values() if m.kutu == "?"]:
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        if not _bizim(ayar, m):
            sonuc["kalan"].append((m.kod, "öteki makinenin sorusu"))
            continue
        secim, neden = _sec(ayar, h, m)
        if neden:
            sonuc["kalan"].append((m.kod, neden))
            continue
        r = suzgec.cevap(ayar, kimlik, secim, kaynak=suzgec.VEKIL, gerekce="vekil: kritik değil, önerilen seçenek uygulandı")
        olay.yaz(ayar.durum_dizini, "vekil_karari", id=kimlik, karar=r["karar"], bekleyen=True, token=0)
        sonuc["cevaplanan"].append((m.kod, f"{r['karar']} · {secim}"))
    return sonuc


def surucu_gecisi(ayar: Ayar) -> None:
    """Sürücünün her seçimde çağırdığı geçiş: hata koşuyu düşürmez, olaya yazılır."""
    try:
        gecis(ayar)
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "vekil_hata", hata=f"{type(e).__name__}: {e}"[:300])


def komut(ayar: Ayar) -> str:
    if not ayar.vekil:
        return "vekil bu makinede kapalı; açmak için: yh vekil ac"
    s = gecis(ayar)
    return "\n".join([
        f"vekil: {len(s['cevaplanan'])} soru cevaplandı, {len(s['kalan'])} soru kaldı",
        *(f"- {kod}: {ne}" for kod, ne in s["cevaplanan"]),
        *(f"- {kod} kişide: {ne}" for kod, ne in s["kalan"]),
    ])
