"""Plan yürütücü (F-0003, MOT-KOS): `yh kos sonraki` iş paketi ya da DUR, `yh kos kaydet <ID>` sonucu doğrular.

Motor yalnız ne yapılacağını söyler ve sonucu kanıttan doğrular; işi orkestratörün başlattığı alt ajan yapar
(`skills/yh/reference/kos.md`). Kapılar `sira.kapi(otomatik=True)` + `bekleme_nedeni`; yeni kapı yazılmaz.
"""

from __future__ import annotations

from .ayar import Ayar
from .bicim import BITMIS, Madde
from .devir import KADEMELER, baglam_oku, efor_sec
from .harita import Harita

PAKET_SINIRI = 2048
DENEME_SINIRI = 2


def esik(ayar: Ayar) -> int:
    return int(ayar.ham.get("kos", {}).get("baglam_esigi", 70))


def denemeler(ayar: Ayar, kimlik: str) -> int:
    from . import olay

    return sum(1 for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "kos_deneme" and k.get("id") == kimlik)


def _dur(neden: str) -> str:
    return f"DUR {neden}"


def _bekleyen_soru(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.kutu == "?")


def model_efor(kademe: str) -> tuple[str, str]:
    """`sonnet-medium` -> (`sonnet`, `medium`)."""
    model, _, efor = kademe.partition("-")
    return model, efor or "medium"


def paket(ayar: Ayar, h: Harita, m: Madde) -> str:
    from .katman import dersler
    from .sira import dosyalar

    e = efor_sec(ayar, h, m)
    model, efor = model_efor(e.kademe)
    st = [
        f"PAKET {m.kod}",
        f"model: {model} · efor: {efor} ({e.neden})",
        f"görev: {m.baslik}",
        f"yer: {h.yol_adi(m)} · not: {m.alan.yol.relative_to(ayar.kok).as_posix()}#^{m.blok or m.id}",
    ]
    if amac := next((s for s in m.alan.satirlar[: m.alan.govde_basi + 3] if s.startswith("Amaç")), ""):
        st.append(amac[:200])
    for ad in ("kabul", "dosyalar", "dogrulama", "kaynak", "plan", "not", "boyut"):
        for v in m.alanlar.get(ad, []):
            st.append(f"{ad}: {v}")
    for d in dersler(ayar, dosyalar(m)):
        st.append(f"ders: {d}")
    tarif = ayar.ham.get("tarif", {})
    if tarif:
        st.append("komutlar: " + " · ".join(f"{k}: {v}" for k, v in tarif.items()))
    n = denemeler(ayar, m.id)
    if n:
        st.append(f"deneme: {n + 1}. (önceki kapanmadı; nedenini çöz)")
    st.append(f'kapanış: yh bitti {m.kod} --kanit "…" (sözleşme: skills/yh/reference/kos.md)')
    metin = "\n".join(st)
    b = metin.encode("utf-8")
    return metin if len(b) <= PAKET_SINIRI else b[: PAKET_SINIRI - 4].decode("utf-8", errors="ignore") + " …"


def sonraki(ayar: Ayar, baslat: bool = True) -> str:
    """Sıradaki maddenin paketi ya da `DUR <neden>`. `baslat` ise madde `[/]` olur."""
    from . import islem
    from .sira import bekleme_nedeni, imlec, kapi

    bag = baglam_oku(ayar)
    if bag is not None and bag >= esik(ayar):
        return _dur(f"bağlam %{bag} ≥ %{esik(ayar)}: yh devir kartı, sonra /clear + /yh-kos")
    h = Harita.yukle(ayar)
    m = imlec(h, otomatik=True)
    if m is None:
        soru = _bekleyen_soru(h)
        acik = sum(1 for x in h.maddeler.values() if x.yaprak and h.etkin(x) not in BITMIS)
        if soru:
            return _dur(f"kişi: {soru} soru bekliyor (yh sor bekleyen_sorular)")
        return _dur("plan bitti" if not acik else f"sırada hazır madde yok ({acik} açık yaprak kapı / bekleme arkasında)")
    neden = kapi(h, m, otomatik=True) or bekleme_nedeni(h, m, otomatik=True)
    if neden:
        return _dur(f"{m.kod}: {neden}")
    if denemeler(ayar, m.id) >= DENEME_SINIRI:
        return _dur(f"{m.kod}: {DENEME_SINIRI} deneme kapanmadı (yh sorunlar)")
    if baslat and m.kutu == " ":
        m = islem.basla(ayar, m.id, otomatik=True)
        h = Harita.yukle(ayar)
        m = h.madde(m.id)
    return paket(ayar, h, m)


def kaydet(ayar: Ayar, kimlik: str, ozet: str = "") -> str:
    """Alt ajanın işini doğrular: madde kanıtla kapandıysa TAMAM. Değilse deneme sayılır; ikinci başarısızlıkta engel sorunu
    açılır (efor sonraki denemede +1, `devir.efor_sec`) ve DUR. Soru açıldıysa ([?]) DUR."""
    from . import islem, olay

    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    ozet = " ".join(ozet.split())[:400]
    durum = h.etkin(m)
    if durum == "x":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="tamam", ozet=ozet or None)
        return f"TAMAM {m.kod} · kanıt: {str(m.deger('kanit') or '-')[:160]}"
    if durum == "-":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="iptal", ozet=ozet or None)
        return f"TAMAM {m.kod} iptal: {m.deger('iptal') or '-'}"
    if m.kutu == "?":
        olay.yaz(ayar.durum_dizini, "kos_kaydet", id=m.id, sonuc="soru", ozet=ozet or None)
        return _dur(f"kişi: {m.kod} soru bekliyor (yh sor bekleyen_sorular)")
    olay.yaz(ayar.durum_dizini, "kos_deneme", id=m.id, ozet=ozet or None)
    n = denemeler(ayar, m.id)
    if n < DENEME_SINIRI:
        e = efor_sec(ayar, h, m)
        i = min(KADEMELER.index(e.kademe) + 1, len(KADEMELER) - 1)
        model, efor = model_efor(KADEMELER[i])
        return f"TEKRAR {m.kod} ({n}. deneme kapanmadı) · model: {model} · efor: {efor}"
    if m.kutu != "!":
        islem.sorun(
            ayar,
            m.id,
            f"yh kos: {n} deneme kapanmadı",
            "engel",
            belirti=ozet or "alt ajan maddeyi kapatamadı",
        )
    return _dur(f"{m.kod}: {n} deneme kapanmadı, sorun açıldı (yh sorunlar)")


def durum_metni(ayar: Ayar) -> str:
    from .sira import imlec

    h = Harita.yukle(ayar)
    bag = baglam_oku(ayar)
    m = imlec(h, otomatik=True)
    return (
        f"kos · bağlam {'%' + str(bag) if bag is not None else 'bilinmiyor'} (eşik %{esik(ayar)}) · "
        f"bekleyen soru {_bekleyen_soru(h)} · sıradaki {m.kod if m else '-'}"
    )
