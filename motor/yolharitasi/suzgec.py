"""Soru süzgeci ve karar hafızası (TASARIM §8.3): CEVAP | OTONOM | SOR."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import olay
from .ayar import DIS_EYLEM_TURLERI, TAM_OTONOM, TAM_OTONOM_SOR, Ayar
from .bicim import alan_sil, alan_yaz, kutu_degistir, not_yaz
from .bilgi import Karar, karar_yaz, kararlar
from .harita import Harita
from .hata import YhHata
from .metin import benzerlik, kokler, sade

BENZERLIK_ESIGI = 0.5
ONDEN_KONU = "onden"
# Soru kalıbı sözcükleri: eşleşmede konu sayılmaz (MOT-BEY-7); "nerede dursun" her karara benzemesin.
SORU_GENEL = frozenset(
    kokler("nerede dursun nasıl neden hangi olsun olmalı yapalım yapılsın gerek kendi şimdi sonra var yok mu")
)
ORTAK_KONU_EN_AZ = 2
# Konu değil kategori (/yh-fikir, /yh-soru): eşleşmede konu sayılmaz, sorusu maddesiz sorulabilir (MOT-SRG-22)
MADDESIZ_KONULAR = ("fikir", "teshis")
# Yapıştırılacak komutun satırına karışan Türkçe bağlaç komut sanılır (EKO-GIT-26)
_CMDLET = r"\b[A-Z][a-z]+-[A-Z][A-Za-z]+\b"
_KOMUT = re.compile(_CMDLET + r"|\.ps1\b|(?i:\bpowershell\b)|\b(?:git|yh|py|ssh|uvx) +-{0,2}[a-z]")
_BAGLAC = r"(?i:daha sonra|sonrasında|sonra|ardından|peşinden)"
_KARISIK = re.compile(rf"(?:;|&&) *{_BAGLAC}\b|\b{_BAGLAC}:? +{_CMDLET}")

# MOT-BEY-12c düz dil kapısı: kişi kod bilmez; sırayla aranır, kutu metninde aynı sırayla temizlenir
_UZANTI = r"(?:py|js|ts|md|toml|jsonl?|html|css|ps1|sh|bat|ya?ml|txt|exe)"
_KOD_IZLERI = (
    ("dosya yolu", re.compile(r"(?:\b[A-Za-z]:\\|~/|\.{1,2}/)[\w./\\-]*\w|\b[A-Za-z_][\w.-]*/(?:[\w.-]+/[\w./-]*|[\w-]+\.\w+)")),
    ("dosya adı / uzantı", re.compile(rf"(?<![\w.])[\w.-]*\.{_UZANTI}\b")),
    ("madde / kayıt kodu", re.compile(r"\b(?:[A-Za-zÇĞİÖŞÜ]{2,4}-[A-Za-zÇĞİÖŞÜ]{2,4}-\d+[a-z]?|[KFS]-\d{4})\b")),
    ("komut", _KOMUT),
    ("kod terimi", re.compile(
        r"`|::|\w+\(\)|(?<![\w-])--[a-z][\w-]+|\b[A-Za-z0-9]+_\w+\b"
        r"|(?i:\b(?:commit|push|merge|rebase|branch|stash|worktree|refactor|mypy|ruff)\b)"
    )),
)


def kod_izi(metin: str) -> str | None:
    """Metinde kod bilmeyenin anlamayacağı ilk iz ('madde / kayıt kodu: MOT-BEY-1'); düz dilse None."""
    for ad, desen in _KOD_IZLERI:
        bulunan = desen.search(metin)
        if bulunan:
            return f"{ad}: {bulunan.group().strip()}"
    return None


def duz_metin(metin: str) -> str:
    """Motorun kendi kurduğu sorunun telefon / panel / kutu görünümü: kodlar atılır, dosya adları "bir dosya" olur."""
    if kod_izi(metin) is None:
        return metin
    t = re.sub(r" *\([^()]*::[^()]*\)", "", metin)
    for ad, desen in _KOD_IZLERI:
        if ad.startswith("dosya"):
            t = desen.sub("bir dosya", t)
        elif ad.startswith("madde"):
            t = desen.sub("", t)
    t = re.sub(r"\w+\(\)|::|`", "", t)
    t = re.sub(r"\( *\)", "", t)
    t = re.sub(r" +([,.:;?!])", r"\1", re.sub(r" {2,}", " ", t))
    return t.strip(" :;,") or metin


def _duz_denetle(ayar: Ayar, soru: str, secenekler: list[str], konu: str, m: Any) -> None:
    """Vekil açıkken kişiye giden soru ve seçenekleri düz dilde olmalı. Muaf: motorun kurduğu onay turu ve onaylanan
    şeyin tam metnini taşıyan dış eylem sorusu (MOT-KOS-100c)."""
    from .sira import dis_eylem

    if not ayar.vekil or konu == "onay_turu" or (m is not None and dis_eylem(m)):
        return
    for metin in (soru, *secenekler):
        iz = kod_izi(metin)
        if iz:
            raise YhHata(f"düz dille yaz ({iz}): kişi kod bilmez; ne oluyor, neden ona soruyorsun, seçenekler")


@dataclass
class Sonuc:
    karar: str  # CEVAP | OTONOM | SOR | ARA (P23: ara adım, kişiye gitmedi)
    metin: str
    kaynak: str = ""
    secenekler: list[str] = field(default_factory=list)
    oneri: str = ""


def _her_zaman_sor(ayar: Ayar, soru: str, tur: str) -> str | None:
    s = sade(soru)
    if ayar.profil == TAM_OTONOM and sade(tur).replace("-", "_").replace(" ", "_") in DIS_EYLEM_TURLERI:
        return tur
    for k in ayar.her_zaman_sor:
        if tur and sade(tur) == sade(k):
            return k
        if sade(k) in s:
            return k
    return None


VEKIL = "vekil"
# MOT-BEY-12b: kişiye yalnız amaç / kapsam, para / hesap / dışa yayın, gizli bilgi, geri alınamaz silme ve makine sorusu gider
KRITIK_TURLER = (*DIS_EYLEM_TURLERI, "indirme", "skill_kurulum", "amac", "sablon")
# MOT-KOS-142: işin hangi bilgisayarda yürüyeceği kişinin kararıdır (K-0765)
MAKINE_SOZCUKLERI = (
    "makine_alan", "makine::", "makine sınır", "sahipli", "hangi makine", "hangi bilgisayar",
    "masaüstüne", "masaüstünde", "laptopa", "laptopta", "laptopun",
)
KRITIK_SOZCUKLER = (
    *TAM_OTONOM_SOR,
    *MAKINE_SOZCUKLERI,
    "projenin amac", "amacı değiş", "amaç dışı", "kapsamı değiş", "kapsam dışına",
    # izin denetiminin durdurduğu işe ajanın kendi önerisi onay sayılmaz (MOT-BEY-13)
    "izin denetimi", "izin ver", "açık izin", "gözetimi",
    "ücretli", "hesap aç", "hesabı", "geri alınamaz", "kalıcı olarak sil",
)
# metni madde başlığı / dosya yolu listesi olan iç plan soruları: sözcük aranmaz ("gizlilik.py" gizli bilgi değildir)
IC_TURLER = ("yer", "kapanis")
_YOL = re.compile(r"[\w.\-]*/[\w./\-]*")


def _tur_adi(tur: str) -> str:
    return sade(tur).replace("-", "_").replace(" ", "_")


def _kritik_metin(ayar: Ayar, soru: str, tur: str, konu: str) -> str | None:
    t = _tur_adi(tur)
    if t in KRITIK_TURLER or _tur_adi(konu) in KRITIK_TURLER:
        return tur or konu
    if t in IC_TURLER:
        return None
    if _KOMUT.search(soru):  # kişinin koşacağı komut: sonucunu vekil bilemez
        return "komut"
    s = sade(soru)
    # korunan dosyaya yazım onayı yalnız kişiden gelir; vekil cevabı koşuyu boşuna yeniden denetir (S-0247)
    if _korunan_anar(ayar, soru, s):
        return "korunan yol"
    return _her_zaman_sor(ayar, soru, tur) or next((k for k in KRITIK_SOZCUKLER if sade(k) in s), None)


def _korunan_anar(ayar: Ayar, soru: str, sade_soru: str) -> bool:
    """Metinde "korunan" sözcüğü ya da `[kurallar] korunan_yollar`a uyan bir yol var."""
    from .sira import korunan_mu

    if "korunan" in sade_soru:
        return True
    return any(korunan_mu(y.rstrip("."), ayar.korunan) for y in _YOL.findall(soru.replace("\\", "/")))


def kritik(ayar: Ayar, soru: str, tur: str = "", konu: str = "", m: Any = None) -> str | None:
    """Vekil açıkken bu soru yine kişiye mi gider: gidiyorsa nedeni, vekil cevaplayabiliyorsa None."""
    from . import onaytur
    from .sira import dis_eylem

    if m is not None and dis_eylem(m):
        return "dış eylem"
    neden = _kritik_metin(ayar, soru, tur, konu)
    if neden is None and konu == "onay_turu":  # turda tek kritik konu varsa bütün tur kişinindir
        for _, k in onaytur.bekleyenler(ayar):
            neden = _kritik_metin(ayar, str(k.get("soru", "")), "", str(k.get("suz_konu", "")))
            if neden:
                break
    return neden


def vekil_diyemez(ayar: Ayar, secim: str) -> str:
    """Seçilecek cevabın kendisi kişiye mi ait: "ben yaparım", bekle / hayır ya da kritik içerik. Boş = vekil diyebilir."""
    from .sira import elle_oturum_mu

    if elle_oturum_mu(secim):
        return "cevap işi kişiye bırakıyor"
    if not _onay_mi(secim):
        return "öneri bekle / hayır"
    kritik_iz = _kritik_metin(ayar, secim, "", "")
    return f"kritik cevap: {kritik_iz}" if kritik_iz else ""


def _vekil_karari(
    ayar: Ayar, h: Harita, soru: str, m: Any, secenekler: list[str], oneri: str, tur: str, konu: str
) -> Sonuc | None:
    """Kritik olmayan soru: kişinin proje geneli önceki cevabı, yoksa öneri; `kaynak: vekil` kararı olur ve maddeye
    `karar::` yazılır (madde [?] olmaz). Cevap çıkarılamıyorsa None: soru olağan yoldan gider."""
    kimlik = m.id if m is not None else ""
    secim = oneri or (secenekler[0] if secenekler else "")
    gerekce = "vekil: kritik değil, önerilen seçenek uygulandı"
    # yalnız kişinin proje geneli cevabı: maddeye özgü eski "değiştir" yeni onay turunu sonsuz döndürmesin
    k = onceki_karar(ayar, h, soru, kimlik, konu)
    if k is not None and k.kaynak == "kisi" and k.kapsam in ("proje", "hepsi") and (not secenekler or k.cevap in secenekler):
        secim, gerekce = k.cevap, f"vekil: kişinin önceki kararı {k.id}"
    from .sira import elle_oturum_mu

    if not secim or elle_oturum_mu(secim):  # "ben yaparım" demek kişinin sözüdür
        return None
    kk = karar_yaz(ayar, soru, secim, "madde" if kimlik else "proje", kimlik, konu, VEKIL, secenekler, gerekce)
    if m is not None:
        mm = Harita.yukle(ayar).madde(kimlik)
        alan_yaz(mm.alan.satirlar, mm, "karar", kk.id)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    olay.yaz(ayar.durum_dizini, "vekil_karari", id=kimlik or None, karar=kk.id, tur=tur or None)
    return Sonuc("OTONOM", secim, kaynak=kk.id)


def _kapsar(h: Harita, k: Karar, dugum: str) -> bool:
    if k.kapsam in ("proje", "hepsi"):
        return True
    if not dugum or not k.dugum:
        return False
    if k.kapsam == "madde":
        return k.dugum == dugum
    a, b = h.maddeler.get(k.dugum), h.maddeler.get(dugum)
    return a is not None and b is not None and a.alan is b.alan


def _ortak_konu(a: str, b: str) -> int:
    return len((kokler(a) - SORU_GENEL) & (kokler(b) - SORU_GENEL))


def onceki_karar(ayar: Ayar, h: Harita, soru: str, dugum: str = "", konu: str = "") -> Karar | None:
    en: tuple[float, Karar | None] = (0.0, None)
    for k in kararlar(ayar):
        if not _kapsar(h, k, dugum):
            continue
        if k.konu == ONDEN_KONU and dugum and k.dugum == dugum:  # önceden cevap (MOT-KOS-34b): soru metni aranmaz
            mm = h.maddeler.get(dugum)
            if mm is not None and onden_bayat(k, mm):
                continue  # madde cevaptan sonra değişti (MOT-KOS-34c): yeniden sorulur
            if en[0] < 2.0 or k.id > (en[1].id if en[1] else ""):
                en = (2.0, k)
            continue
        # kategori konu: her fikir / teşhis sorusu aynı karara düşmesin, yalnız soru benzerliği
        ayni_konu = konu and konu not in MADDESIZ_KONULAR and k.konu and sade(konu) == sade(k.konu)
        puan = 1.0 if ayni_konu else benzerlik(soru, k.soru)
        if not ayni_konu and _ortak_konu(soru, k.soru) < ORTAK_KONU_EN_AZ:
            continue  # tek ortak konu sözcüğü (ör. "harita") ilgi sayılmaz
        if puan >= BENZERLIK_ESIGI and puan > en[0]:
            en = (puan, k)
    return en[1]


KALIP_SECENEK = ["Şimdi yap", "Bekle, sonra sor", "Hayır, iptal"]


def _komut_denetle(soru: str) -> None:
    for satir in soru.splitlines():
        k = _KARISIK.search(satir)
        if k and (_KOMUT.search(satir[: k.start()]) or _KOMUT.search(satir[k.start() :])):
            raise YhHata(
                f"komut satırına Türkçe bağlaç karışmış ('{k.group().strip()}'): kişi yapıştırınca kabuk onu komut sanar; "
                "açıklamayı komuttan önce yaz, komutları yalnız ';' ile bağla"
            )


def _soru_denetle(secenekler: list[str], oneri: str) -> None:
    """Kişiye giden her soru en az 2 örnek cevap ve bir öneri taşır (MOT-KOS-35b); soru cümlesini kapı sorusu / göç kurar."""
    if len(secenekler) < 2:
        raise YhHata("kişi sorusu en az 2 seçenek taşır: --secenek ... --secenek ... (önerilen önde)")
    if not oneri:
        raise YhHata("kişi sorusu öneri taşır: --oneri <seçeneklerden biri>")
    if all(x in KALIP_SECENEK for x in secenekler):
        raise YhHata(
            "seçenekler soruya özgü olmalı (MOT-HRT-28b): 'Şimdi yap / Bekle, sonra sor / Hayır, iptal' kalıbı değil, "
            "bu sorunun gerçek cevapları; önerilen önde"
        )


def _kisa(t: str, n: int) -> str:
    t = " ".join(str(t).split()).rstrip(" .;:")
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def kapi_sorusu(m: Any, neden: str) -> tuple[str, list[str], str]:
    """Kişi / korunan yol / kişi kategorisi kapısı sorusu (MOT-HRT-15a, MOT-HRT-28b): soru ve seçenekler maddenin
    kendisinden kurulur (konu, kabul, kapı nedeni); kalıp "Şimdi yap / Bekle / İptal" değil. Onay olmayan seçenekler
    "Bekle" / "Hayır" ile başlar: `_onay_mi` onları ret sayar, kapı açılmaz."""
    from . import onaytur, sira

    if sira.dis_eylem(m):  # MOT-KOS-100c: tam metinli, tek eylemlik onay
        return onaytur.dis_soru(m, KAPI_SORUSU)
    ne = neden.removeprefix("kapı: ")
    konu = _kisa(m.deger("sade") or m.baslik, 90)
    kabul = _kisa(str(m.deger("kabul") or "").split(";")[0], 70)
    if ne.startswith("kişi ("):
        kim = ne[len("kişi (") :].rstrip(")")
        acik, bekle = f"bu iş senin onayını istiyor ({kim})", f"Bekle: önce {_kisa(kim, 50)} işini ben yapayım"
    elif ne.startswith("korunan yol"):
        dosya = ne[ne.find("(") + 1 :].rstrip(")") if "(" in ne else "korunan dosya"
        acik, bekle = f"bu iş korunan dosyaya dokunuyor ({dosya})", f"Bekle: {_kisa(dosya, 40)} için önce planı göster"
    elif ne == "kişi kategorisi":
        acik, bekle = "bu alandaki işler senin onayınla yürür", "Bekle: önce öbür işler bitsin, sonra sor"
    else:
        acik, bekle = f"{ne} gerekiyor", "Bekle: sırası gelince yeniden sor"
    evet = f"Evet, yap: {kabul or _kisa(konu, 60)}"
    hayir = f"Hayır: {_kisa(konu, 50)} yapılmasın"
    soru = f"{m.kod} {konu}: {acik}. Koşu bu işi şimdi yapsın mı; onaylıyor musun? ({KAPI_SORUSU})"
    return soru, [evet, bekle, hayir], evet


def eksik_doldur(ayar: Ayar) -> list[str]:
    """Göç: seçeneksiz / önerisiz açık `[?]` sorulara kalıp seçenek + öneri yazar, soru cümlesine `?` ekler. Kodları döndürür."""
    kodlar = []
    for m0 in list(Harita.yukle(ayar).maddeler.values()):
        if m0.kutu != "?":
            continue
        sec = m0.alanlar.get("secenek", [])
        soru = str(m0.deger("soru") or "")
        if len(sec) >= 2 and m0.deger("oneri") and (not soru or soru.rstrip().endswith("?")):
            continue
        yaz: list[tuple[str, str, bool]] = []
        if soru and not soru.rstrip().endswith("?"):
            yaz.append(("soru", f"{soru.rstrip(' .')}; onaylıyor musun?", False))
        if len(sec) < 2:
            yaz += [("secenek", x, True) for x in KALIP_SECENEK if x not in sec]
        if not m0.deger("oneri"):
            yaz.append(("oneri", sec[0] if sec else KALIP_SECENEK[0], False))
        with olay.harita_kilidi(ayar.durum_dizini):  # P02: kilitten sonra yeniden okunur
            for ad, deger, coklu in yaz:
                mm = Harita.yukle(ayar).madde(m0.id)
                alan_yaz(mm.alan.satirlar, mm, ad, deger, coklu)
                not_yaz(mm.alan.yol, mm.alan.satirlar)
        kodlar.append(m0.kod)
    return kodlar


def soru_alanlari_yaz(ayar: Ayar, kimlik: str, soru: str, secenekler: list[str], oneri: str, tur: str = "") -> None:
    """Maddeye yeni soru: önce eski `secenek::` / `oneri::` satırları silinir (MOT-HRT-28a). Eskiden ekleniyordu: kapı
    sorusunun kalıp seçenekleri ajanın sonraki sorusunun önünde kalıyor, panelde altı karışık cevap çıkıyordu."""
    with olay.harita_kilidi(ayar.durum_dizini):  # P02: kilitten sonra yeniden okunur
        for ad in ("secenek", "oneri"):
            mm = Harita.yukle(ayar).madde(kimlik)
            if alan_sil(mm.alan.satirlar, mm, ad):
                not_yaz(mm.alan.yol, mm.alan.satirlar)
        for ad, deger, coklu in [
            *([("soru", soru, False)] if soru else []),
            *(("secenek", s, True) for s in secenekler),
            *([("oneri", oneri, False)] if oneri else []),
        ]:
            mm = Harita.yukle(ayar).madde(kimlik)
            alan_yaz(mm.alan.satirlar, mm, ad, deger, coklu)
            not_yaz(mm.alan.yol, mm.alan.satirlar)
    kutuya_yaz(ayar, kimlik, soru, secenekler, oneri, tur)


def kutuya_yaz(
    ayar: Ayar, kimlik: str, soru: str, secenekler: list[str], oneri: str, tur: str = ""
) -> dict[str, Any] | None:
    """Maddeye yazılan her kişi sorusunu ortak soru kutusuna da yazar (MOT-KOS-97c): süzgeç, kapı ve koşu durma soruları.
    Kutu tam iki şık ister: öneri + sıradaki ilk başka şık. Soru boşsa (kapı / koşu sorusu sorun başlığında) maddeden kurulur.
    Kutu yazılamazsa soru yine maddede durur; hata soruyu düşürmez, olaya yazılır."""
    from . import kutu

    try:
        m = Harita.yukle(ayar).madde(kimlik)
        sik: list[str] = []
        for x in [oneri, *secenekler]:
            x = x.strip()
            if x and x not in sik:
                sik.append(x)
        if len(sik) < 2:
            return None
        from .sira import dis_eylem

        if not soru.strip() and dis_eylem(m):  # MOT-KOS-100c: telefona onaylanan şeyin tam metni gider
            soru = str(m.deger("soru") or "")
        metin = soru.strip() or f"{m.kod} {_kisa(m.deger('sade') or m.baslik, 90)}: koşu bu işi yapsın mı; onaylıyor musun?"
        sik = sik[:2]
        if ayar.vekil and not dis_eylem(m):  # MOT-BEY-12c: motorun kurduğu soru kutuya düz dille girer
            metin = duz_metin(metin)
            sade_sik = [duz_metin(x) for x in sik]
            sik = sade_sik if len(set(sade_sik)) == 2 else sik
        return kutu.ekle(ayar.kok.name, ayar.kok, metin, sik, sik[0], madde=m.kod, ajan="yh", tur=tur)
    except Exception as e:  # noqa: BLE001  kutu soruyu düşürmez
        olay.yaz(ayar.durum_dizini, "kutu_hata", id=kimlik or None, hata=str(e)[:120])
        return None


def tamamla(secenekler: list[str], oneri: str = "") -> tuple[list[str], str]:
    """Hattın kendi soruları için: seçenek 2'ye, öneri doluya tamamlanır (kişi kendi cevabını yazabilir)."""
    sec = [s for s in secenekler if s]
    for ek in ("Kendi cevabımı yazarım", "Şimdilik atla"):
        if len(sec) < 2 and ek not in sec:
            sec.append(ek)
    return sec, (oneri if oneri in sec else sec[0])


# EKO-DSK-31 (S-0205): uzak depoya gönderim sorusu. "push kancası / kapısı / izni" kodun kendisidir, gönderim değil.
_PUSH = re.compile(r"\bpush(?!\s*(?:kanca|kapı|izn))|\bgönder", re.I)
_UZAK = re.compile(r"github|gitlab|\buzak|\borigin\b|\bremote\b|\bdepo", re.I)
_GIT_PUSH = re.compile(r"\bgit\s+push\b", re.I)


def _push_sorusu(ayar: Ayar, soru: str, m: Any) -> tuple[Any, str, list[str], str] | None:
    """Push / gönderme soran kişi sorusu dış eylemdir: push kancası yalnız `tur:: dis_eylem` ve onaylı maddede izin
    verir. Tür ve `hedef::` yazılır, eski `onay::` silinir (tam metni görülmeden verilmiş onay push açmaz), soru
    tam metinli dış eylem sorusuna çevrilir. Push sorusu değilse None."""
    from . import onaytur, sira

    if not (_GIT_PUSH.search(soru) or (_PUSH.search(soru) and _UZAK.search(soru))):
        return None
    yaz = {"icerik": " ".join(soru.split()), "hedef": "uzak git deposu (push)"}
    if not sira.dis_eylem(m):
        yaz["tur"] = "dis_eylem"
    for ad in ("hedef", "tur", "icerik", "onay"):
        mm = Harita.yukle(ayar).madde(m.id)
        if ad == "hedef" and mm.deger("hedef"):
            continue
        if ad == "onay" or ad in yaz:
            alan_sil(mm.alan.satirlar, mm, ad)
            not_yaz(mm.alan.yol, mm.alan.satirlar)
        if ad in yaz:
            mm = Harita.yukle(ayar).madde(m.id)
            alan_yaz(mm.alan.satirlar, mm, ad, yaz[ad])
            not_yaz(mm.alan.yol, mm.alan.satirlar)
    m = Harita.yukle(ayar).madde(m.id)
    return (m, *onaytur.dis_soru(m, KAPI_SORUSU))


def _ara_adim(ayar: Ayar, soru: str, dugum: str, secenekler: list[str], oneri: str) -> Sonuc:
    """P23: ara adım kişiye gitmez. Madde [?] olmaz; ara kayda not düşer, işçi makul varsayılanla sürer (ARA)."""
    from . import kanal

    if not dugum:
        raise YhHata("ara adım sorusu bir maddeye bağlanır: --dugum <ID>")
    m = Harita.yukle(ayar).madde(dugum)
    secim = oneri.strip() or (secenekler[0] if secenekler else "")
    kanal.ara_adim_notu(ayar, soru, m.id, secim)
    return Sonuc("ARA", secim or "makul varsayılanı seç", kaynak="ara_adim: karar notuna gerekçe yaz",
                 secenekler=secenekler, oneri=oneri)


def suz(
    ayar: Ayar,
    soru: str,
    dugum: str = "",
    secenekler: list[str] | None = None,
    oneri: str = "",
    tur: str = "",
    konu: str = "",
    geri_donussuz: bool = False,
    soru_turu: str = "",
) -> Sonuc:
    """Claude kişiye sormadan önce çağırır. SOR ise madde [?] olur, iş başka maddeyle sürer.

    P23 `soru_turu`: `ara_adim` kişiye gitmez (ARA döner, maddenin ara kaydına "makul varsayılanı seç" notu düşer);
    `geri_alinamaz` her zaman kişiye gider (önceki karar, otonom ve vekil cevaplamaz); `bitmis_hal` açıkça verilirse en az
    iki seçenek ve bir öneri ister. Boş: eski davranış (kayıt türü `bitmis_hal`, `geri_donussuz` ise `geri_alinamaz`)."""
    from . import kutu

    _komut_denetle(soru)
    acik_tur = soru_turu.strip()
    soru_turu = kutu.tur_coz(acik_tur)
    secenekler = [s.strip() for s in (secenekler or []) if s.strip()]
    if soru_turu == kutu.TUR_ARA:
        return _ara_adim(ayar, soru, dugum, secenekler, oneri)
    if acik_tur == kutu.TUR_BITMIS and (len(secenekler) < 2 or not oneri.strip()):
        raise YhHata("bitmiş hâl sorusu en az iki seçenek ve bir öneri ister (--secenek A --secenek B --oneri A)")
    if soru_turu == kutu.TUR_GERI:
        geri_donussuz = True
    if len(secenekler) > 3:
        raise YhHata("en çok 3 seçenek (önerilen önde)")
    if oneri and secenekler and oneri not in secenekler:
        raise YhHata("öneri seçeneklerden biri olmalı")
    if oneri and secenekler and secenekler[0] != oneri:
        secenekler.remove(oneri)
        secenekler.insert(0, oneri)
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = h.madde(dugum) if dugum else None
        kimlik = m.id if m else ""
        if m is not None and m.kutu != "x" and konu != "onay_turu":
            push = _push_sorusu(ayar, soru, m)
            if push is not None:
                m, soru, secenekler, oneri = push
                h, geri_donussuz = Harita.yukle(ayar), True  # önceki karar / otonom kapsam cevaplayamaz
        zorunlu = _her_zaman_sor(ayar, soru, tur)
        if zorunlu is None and not geri_donussuz:
            k = onceki_karar(ayar, h, soru, kimlik, konu)
            if k is not None:
                olay.yaz(ayar.durum_dizini, "suzgec", sonuc="CEVAP", id=kimlik or None, karar=k.id)
                return Sonuc("CEVAP", k.cevap, kaynak=f"{k.id} ({k.tarih})")
            from .sira import dis_eylem

            # tam otonom (MOT-KOS-101b): iç sorunun türü sorulmaz, öneri uygulanır; dış eylem maddesi yine kişiye
            otonom = ayar.profil == TAM_OTONOM and bool(oneri or secenekler) and not (m is not None and dis_eylem(m))
            if otonom or (tur and tur in ayar.otonom_kapsam):
                secim = oneri or (secenekler[0] if secenekler else "")
                if not secim:
                    raise YhHata("otonom karar için --oneri ya da seçenek gerekli")
                kk = karar_yaz(
                    ayar,
                    soru,
                    secim,
                    "madde" if kimlik else "proje",
                    kimlik,
                    konu,
                    "operator",
                    secenekler,
                    f"profil: {TAM_OTONOM}" if otonom else f"otonom kapsam: {tur}",
                )
                olay.yaz(ayar.durum_dizini, "operator_karari", id=kimlik or None, karar=kk.id, tur=tur)
                return Sonuc("OTONOM", secim, kaynak=kk.id)
        if ayar.vekil and (m is not None or (not dugum and konu in MADDESIZ_KONULAR)):
            if m is not None and m.kutu == "x":
                raise YhHata(f"{m.kod} bitmiş; soru için yeni madde ya da sorun açın")
            # [?] madde başka bir cevabı bekliyor: `karar::` yazmak onu cevaplanmış gösterirdi
            if (m is None or m.kutu != "?") and kritik(ayar, soru, tur, konu, m) is None:
                v = _vekil_karari(ayar, h, soru.strip(), m, secenekler, oneri, tur, konu)
                if v is not None:
                    return v
        from . import onaytur

        toplanan = onaytur.etkin()
        if m is not None and toplanan is not None:
            # yarım hat zinciri (MOT-BAS-26c): soru maddeye [?] düşmez, tek onay turuna ertelenir; zincir sürer
            if m.kutu == "x":
                raise YhHata(f"{m.kod} bitmiş; soru için yeni madde ya da sorun açın")
            _soru_denetle(secenekler, oneri)
            onaytur.ertele(ayar, toplanan.konu, soru, secenekler, oneri, m.id, konu)
            olay.yaz(ayar.durum_dizini, "soru", id=m.id, neden="onay turuna ertelendi")
            return Sonuc("SOR", soru.strip(), kaynak="onay turu", secenekler=secenekler, oneri=oneri)
        if m is None and toplanan is not None and not dugum:
            # MOT-BAS-46: amaç adımı ağaçtan önce, düğüm henüz yok; soru proje düzeyinde ertelenir, `isaretle` kuruluma bağlar
            _soru_denetle(secenekler, oneri)
            onaytur.ertele(ayar, toplanan.konu, soru, secenekler, oneri, "", konu)
            olay.yaz(ayar.durum_dizini, "soru", id=None, neden="onay turuna ertelendi (düğümsüz)")
            return Sonuc("SOR", soru.strip(), kaynak="onay turu", secenekler=secenekler, oneri=oneri)
        if m is None and konu in MADDESIZ_KONULAR and not dugum:
            _soru_denetle(secenekler, oneri)
            _duz_denetle(ayar, soru, secenekler, konu, None)
            # /yh-fikir, /yh-soru: madde yok; soru aynı turda kişiye sorulur, cevap `yh karar … --konu <konu>` olur
            olay.yaz(ayar.durum_dizini, "soru", id=None, neden=f"{konu}: maddesiz, aynı turda")
            return Sonuc("SOR", soru.strip(), secenekler=secenekler, oneri=oneri)
        if m is None:
            raise YhHata("kişiye sorulacak soru bir maddeye bağlanmalı: --dugum <ID> (maddesiz: --konu fikir | teshis)")
        if m.kutu == "x":
            raise YhHata(f"{m.kod} bitmiş; soru için yeni madde ya da sorun açın")
        _soru_denetle(secenekler, oneri)
        _duz_denetle(ayar, soru, secenekler, konu, m)
        satirlar = m.alan.satirlar
        kutu_degistir(satirlar, m, "?")
        not_yaz(m.alan.yol, satirlar)
        soru_alanlari_yaz(ayar, m.id, soru.strip(), secenekler, oneri, kutu.TUR_GERI if geri_donussuz else soru_turu)
        # EKP-16: ekip kipinde soruyu soran makineyi işaretle (cevap yalnız bu makinede karara dönüşür)
        from . import ekip as _ekip
        if _ekip.makine_rolu(ayar.kok):
            mm = Harita.yukle(ayar).madde(m.id)
            alan_yaz(mm.alan.satirlar, mm, "soru_makine", _ekip.makine_adi(ayar.kok))
            not_yaz(mm.alan.yol, mm.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "soru", id=m.id, neden=f"her_zaman_sor: {zorunlu}" if zorunlu else "kapsam dışı")
        return Sonuc("SOR", soru.strip(), secenekler=secenekler, oneri=oneri)


def kutu_bayat_kapat(ayar: Ayar) -> int:
    """Bu projenin ortak kutudaki (telefon) kayıtlarından maddesi artık soru beklemeyenler (`[?]` değil) kapanır:
    kişi haritadan cevap verince ya da madde başka yoldan kapanınca kayıt bayat kalıyordu (2026-12-08: masaüstü
    kutusunda 126 bayat soru). Haritada bulunmayan madde kodu (fikir sürücüsü kaydı) dokunulmaz. Döner: kapanan sayı."""
    from . import kutu

    h = Harita.yukle(ayar)
    anahtar, kapanan = kutu._anahtar(ayar.kok), 0
    for k in kutu.bekleyenler():
        kod = str(k.get("madde", ""))
        if not kod or kutu._anahtar(str(k.get("kok", ""))) != anahtar:
            continue
        m = h.maddeler.get(kod.strip().lower())
        if m is None or m.kutu == "?":
            continue
        try:
            kutu.kapat(str(k["kimlik"]), f"harita: {m.kod} artık soru beklemiyor [{m.kutu}]", kaynak="harita")
            kapanan += 1
        except YhHata:
            pass
    return kapanan


def _kutuyu_kapat(ayar: Ayar, kod: str, metin: str, atla: str = "") -> None:
    """Cevaplanan maddenin ortak kutudaki (telefon) kaydı da kapanır (vekil ya da kişi); kutu hatası cevabı bozmaz."""
    from . import kutu

    try:
        for k in kutu.bekleyenler():
            ayni_kok = kutu._anahtar(str(k.get("kok", ""))) == kutu._anahtar(ayar.kok)
            if k.get("madde") == kod and k.get("kimlik") != atla and ayni_kok:
                kutu.kapat(str(k["kimlik"]), metin, kaynak="harita")
    except (OSError, YhHata) as e:
        olay.yaz(ayar.durum_dizini, "kutu_hata", id=kod, hata=str(e)[:120])


def _sahibine_ilet(ayar: Ayar, kimlik: str, metin: str, kapsam: str, konu: str, kutu_kimlik: str) -> dict[str, Any] | None:
    """Ekip kipinde soru başka makineninse kişinin cevabı ona iletilir (`ekip_cevap`); kararı sahibi yazar. Soru bu
    makineninse None. Ağ işi olduğu için durum kilidi dışında çalışır."""
    from . import ekip, ekip_cevap

    m = Harita.yukle(ayar).madde(kimlik)
    sahip = str(m.deger("soru_makine") or "")
    if m.kutu != "?" or not sahip or not ekip.makine_rolu(ayar.kok) or sahip == ekip.makine_adi(ayar.kok):
        return None
    ekip_cevap.gonder(ayar, m.id, m.kod, m.deger("soru") or m.baslik, metin, sahip, kapsam, konu)
    _kutuyu_kapat(ayar, m.kod, metin, kutu_kimlik)
    return {"karar": "", "madde": m.kod, "kapanan_sorun": [], "ayni_soru": [], "acildi": False, "iletildi": sahip}


def cevap(
    ayar: Ayar,
    kimlik: str,
    cevap_metni: str,
    kapsam: str = "madde",
    konu: str = "",
    kaynak: str = "kisi",
    gerekce: str = "",
    kutu_kimlik: str = "",
) -> dict[str, Any]:
    """Kişinin cevabı: karar notu olur, madde [?] -> [ ], açık `karar` sorunu kapanır. `kaynak` vekil ise (MOT-BEY-13)
    yalnız bu madde açılır; kişi kapısı açılmaz (`kapi_cevabi_uygula` yalnız kişi kararına bakar)."""
    from .islem import _sorun_kapat, engelleyen
    from .sira import elle_oturum_mu

    if kaynak == "kisi" and (uzak := _sahibine_ilet(ayar, kimlik, cevap_metni, kapsam, konu, kutu_kimlik)):
        return uzak
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        if m.kutu != "?":
            raise YhHata(f"{m.kod} kişi kararı beklemiyor [{m.kutu}]")
        # EKP-16: ekip kipinde sorunun sahibi makine değilse karar açılmaz (kişinin cevabı yukarıda sahibine iletildi)
        soru_mak = str(m.deger("soru_makine") or "")
        if soru_mak:
            from . import ekip as _ekip
            if _ekip.makine_rolu(ayar.kok) and soru_mak != _ekip.makine_adi(ayar.kok):
                olay.yaz(ayar.durum_dizini, "cevap_atla", id=m.id, soru_makine=soru_mak)
                raise YhHata(f"{m.kod} sorusunun sahibi {soru_mak}; bu makinede karar açılmaz (ekip kipi)")
        soru = m.deger("soru") or m.baslik
        konu = konu or str(m.deger("konu") or "")
        k = karar_yaz(ayar, soru, cevap_metni, kapsam, m.id, konu, kaynak, m.alanlar.get("secenek", []), gerekce)
        # aynı soru başka maddelerde de bekliyorsa tek cevapla hepsi kapanır (MOT-AG-1d)
        ayni = [x.id for x in h.maddeler.values() if x.kutu == "?" and x.id != m.id and (x.deger("soru") or x.baslik) == soru]
        if kaynak == VEKIL:  # her madde kendi ölçütünden geçer
            ayni = []
        kapanan: list[str] = []
        if not _onay_mi(cevap_metni):
            # bekle / hayır / ret: karar kaydı yazılır, madde [?] kalır, açık engel sorunu kapanmaz (MOT-CEK-12)
            olay.yaz(ayar.durum_dizini, "cevap", id=m.id, karar=k.id, ret=True)
            return {"karar": k.id, "madde": m.kod, "kapanan_sorun": [], "ayni_soru": [], "acildi": False}
        engelli: set[str] = set()
        for mid in [m.id, *ayni]:
            hh = Harita.yukle(ayar)
            mm = hh.madde(mid)
            # MOT-KOS-145: açık dış / engel sorunu varken karar cevabı maddeyi koşuya geri açmaz
            if any(s.durum == "acik" and s.madde == mid and s.tur != "karar" and engelleyen(s)
                   for s in hh.sorunlar.values()):
                engelli.add(mid)
            alan_yaz(mm.alan.satirlar, mm, "karar", k.id)
            kutu_degistir(mm.alan.satirlar, mm, "!" if mid in engelli else " ")
            not_yaz(mm.alan.yol, mm.alan.satirlar)
            if elle_oturum_mu(cevap_metni):  # MOT-KOS-128e: işi kişi yapacak; kutu açılsa da sürücü almaz
                mm = Harita.yukle(ayar).madde(mid)  # üstteki yazma satır numaralarını kaydırdı
                alan_yaz(mm.alan.satirlar, mm, "oturum", "elle")
                not_yaz(mm.alan.yol, mm.alan.satirlar)
            h = Harita.yukle(ayar)
            for s in list(h.sorunlar.values()):
                if s.durum == "acik" and s.madde == mid and s.tur == "karar":
                    _sorun_kapat(ayar, h, s, f"karar {k.id}", "")
                    kapanan.append(s.id)
                    h = Harita.yukle(ayar)
        olay.yaz(ayar.durum_dizini, "cevap", id=m.id, karar=k.id, ayni=ayni or None)
        kodlar = [Harita.yukle(ayar).madde(i).kod for i in ayni]
    _kutuyu_kapat(ayar, m.kod, cevap_metni, kutu_kimlik)  # kutudan gelen cevap kendi kaydını kendisi kapatır
    kapi_cevabi_uygula(ayar, {m.id, *ayni})
    sonuc: dict[str, Any] = {"karar": k.id, "madde": m.kod, "kapanan_sorun": kapanan, "ayni_soru": kodlar}
    if m.id in engelli:
        sonuc["acildi"] = False
    from . import onaytur

    if m.deger("hat") == "yarim" and m.deger("asama") == onaytur.ASAMA:
        sonuc["onay_turu"] = onaytur.cevapla(ayar, m.id)  # tek onay turu: cevap konulara dağılır, zincir sürer
    return sonuc


def kutu_cevap(kimlik: str, girdi: str, kanal: str = "") -> dict[str, Any]:
    """Kutudaki soruya cevap (MOT-KOS-98b): şık numarası ya da serbest metin; cevap sorunun KENDİ projesinin köküne
    gider (başka projenin sorusu da olur), madde açılır, kutu kaydı kapanır. Madde artık kişi beklemiyorsa
    (başka yoldan cevaplanmış) kutu yine kapanır, madde bozulmaz."""
    from . import ayar as ayarmod
    from . import kutu

    k = kutu.bul(kimlik)
    if k is None:
        raise YhHata(f"kutu: {kimlik} yok")
    if k.get("durum") != kutu.DURUM_BEKLIYOR:
        if k.get("kaynak") == "harita":  # haritadan cevaplanıp kapanmıştı: geç gelen telefon cevabı hata değil
            return {"kimlik": kimlik, "cevap": str(k.get("cevap", "")), "kok": str(k.get("kok", "")), "kanal": kanal,
                    "zaten": True}
        raise YhHata(f"kutu: {kimlik} zaten kapalı")
    metin = kutu.coz(k, girdi)
    kok = Path(str(k.get("kok", "")))
    if not (kok / ayarmod.AYAR_ADI).is_file():
        raise YhHata(f"kutu: {kimlik} projesi bulunamadı: {kok}")
    sonuc: dict[str, Any] = {"kimlik": kimlik, "cevap": metin, "kok": str(kok), "kanal": kanal}
    madde = str(k.get("madde", ""))
    ayar = ayarmod.yukle(kok)
    # sürücü sorusunun `madde`si sürücü kimliğidir (FS-…, haritada yok, MOT-BAS-136c): cevap yalnız kutuya yazılır
    if madde and not re.fullmatch(r"FS-\d+", madde) and Harita.yukle(ayar).madde(madde).kutu == "?":
        rc = cevap(ayar, madde, metin, kutu_kimlik=kimlik)
        sonuc.update(rc)
        sonuc["acildi"] = bool(rc.get("acildi", True))
    olay.yaz(ayar.durum_dizini, "kutu_cevap", id=madde or None, kutu=kimlik, kanal=kanal or None)
    if (son := kutu.bul(kimlik)) is not None and son.get("durum") == kutu.DURUM_BEKLIYOR:  # cevap() kapatmış olabilir
        kutu.kapat(kimlik, metin)
    return sonuc


# Koşunun kişi kapısı sorusunun eki (kos.askiya_al); bu ekli soruya onay cevabı maddeye `onay::` yazar
KAPI_SORUSU = "verilirse maddeye `onay:: kisi` yazılır"


def kapi_cevabi_uygula(ayar: Ayar, kimlikler: set[str] | None = None) -> list[str]:
    """Kişi kapısı sorusuna gelen onay cevabını maddeye `onay::` olarak yazar (kapı açılır). `cevap` yalnız `karar::`
    yazıyordu: madde bir daha sorulmuyor ama kapı da açılmıyordu. Sürücü her madde öncesi de çağırır (eski takılı
    cevaplar onarılır). Ret kapıyı açmaz. Uygulanan madde kodlarını döndürür."""
    from . import onaytur
    from .sira import kapi, onayli
    from .yeniden import ayarla

    son: dict[str, Karar] = {}
    for k in kararlar(ayar):
        if k.kaynak != "kisi" or k.kapsam != "madde" or not k.dugum or KAPI_SORUSU not in k.soru:
            continue
        if kimlikler is not None and k.dugum not in kimlikler:
            continue
        if k.dugum not in son or k.id > son[k.dugum].id:
            son[k.dugum] = k
    uygulanan: list[str] = []
    olumsuz = son_olumsuz_kararlar(ayar)
    for kimlik, k in son.items():
        h = Harita.yukle(ayar)
        m = h.maddeler.get(kimlik)
        if m is None or m.kutu not in " /" or onayli(m) or not _onay_mi(k.cevap) or _sonra_olumsuz(olumsuz, kimlik, k):
            continue
        if k.id in m.alanlar.get(onaytur.DIS_KULLANILDI, []):  # MOT-KOS-100c: harcanan onay geri gelmez
            continue
        if k.id in m.alanlar.get(onaytur.DIS_KULLANILDI, []):  # MOT-KOS-100c: harcanan onay geri gelmez
            continue
        neden = kapi(h, m, otomatik=True)
        if not neden or not neden.startswith(("kapı: kişi", "kapı: korunan")):
            continue
        ayarla(ayar, m.id, "onay", f"kişi {k.tarih}: {k.cevap} ({k.id})", f"kapı cevabı {k.id}")
        olay.yaz(ayar.durum_dizini, "kapi_onay", id=m.id, karar=k.id)
        uygulanan.append(m.kod)
    return uygulanan


# Sistemin kendi yazdığı alanlar madde içeriği değişikliği sayılmaz (cevap / onay yazmak imzayı bozmasın)
_IMZA_DISI = {"onay", "onay_kullanildi", "karar", "soru", "oneri", "secenek", "kanit", "sade", "efor", "soru_makine"}


def madde_imza(m: Any) -> str:
    """Maddenin içerik imzası (MOT-KOS-34c): başlık + sistemin yazmadığı alanlar. Ön cevap bu imzayla birlikte yazılır."""
    parca = [m.baslik.strip()]
    for ad in sorted(m.alanlar):
        if ad not in _IMZA_DISI:
            parca.append(f"{ad}={'|'.join(m.alanlar[ad])}")
    return hashlib.sha1("\n".join(parca).encode("utf-8")).hexdigest()[:12]


def onden_bayat(k: Karar, m: Any) -> bool:
    """Ön cevaptan sonra madde değiştiyse bayat: cevap sayılmaz, madde yeniden sorulur. İmzasız eski cevap bayat sayılmaz."""
    return bool(k.imza) and k.imza != madde_imza(m)


def onden_soru(m: Any) -> str:
    """Panelin Önceden satırıyla aynı soru metni (haritaveri._onden)."""
    return str(m.deger("soru") or f"{m.kod} sırası gelince kişi onayı gerekecek; şimdi onaylansın mı?")


def onden_yaz(ayar: Ayar, kimlik: str, cevap_metni: str) -> dict[str, Any]:
    """Sırası gelmemiş maddenin kişi kapısına ön cevap (MOT-KOS-34b): karar notu (konu `onden`, kapsam madde).
    Sırası gelince süzgeç CEVAP verir (`onceki_karar`), sürücü kapıyı kendisi açar (`onden_uygula`)."""
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        if m.kutu not in " /":
            raise YhHata(f"{m.kod} [{m.kutu}]: önceden cevap yalnız açık maddeye yazılır")
        k = karar_yaz(
            ayar, onden_soru(m), cevap_metni, "madde", m.id, ONDEN_KONU, "kisi", m.alanlar.get("secenek", []), imza=madde_imza(m)
        )
        olay.yaz(ayar.durum_dizini, "onden_cevap", id=m.id, karar=k.id)
        return {"karar": k.id, "madde": m.kod}


def _onay_mi(cevap_metni: str) -> bool:
    from .sira import onay_cevabi_mi

    return onay_cevabi_mi(cevap_metni)


def onden_uygula(ayar: Ayar) -> list[str]:
    """Kişi kapısı olan, ön cevabı onay olan maddelere `onay::` yazar; madde beklemeye (kişi sorunu) düşmez.
    Ret ön cevabı kapıyı açmaz. Uygulanan madde kodlarını döndürür."""
    from .sira import dis_eylem, kapi, onayli
    from .yeniden import ayarla

    son: dict[str, Karar] = {}
    for k in kararlar(ayar):
        if k.konu == ONDEN_KONU and k.kapsam == "madde" and k.dugum and (k.dugum not in son or k.id > son[k.dugum].id):
            son[k.dugum] = k
    if not son:
        return []
    uygulanan: list[str] = []
    olumsuz = son_olumsuz_kararlar(ayar)
    for kimlik, k in son.items():
        h = Harita.yukle(ayar)
        m = h.maddeler.get(kimlik)
        if (
            m is None
            or m.kutu not in " /"
            or dis_eylem(m)  # MOT-KOS-100c: dış eylem önceden onaylanmaz, tam metin sorulur
            or onayli(m)
            or not _onay_mi(k.cevap)
            or onden_bayat(k, m)
            or _sonra_olumsuz(olumsuz, kimlik, k)
        ):
            continue
        neden = kapi(h, m, otomatik=True)
        if not neden or not neden.startswith(("kapı: kişi", "kapı: korunan")):
            continue
        ayarla(ayar, m.id, "onay", f"kişi {k.tarih} önceden: {k.cevap} ({k.id})", f"süzgeç CEVAP: ön cevap {k.id}")
        olay.yaz(ayar.durum_dizini, "suzgec", sonuc="CEVAP", id=m.id, karar=k.id)
        uygulanan.append(m.kod)
    return uygulanan


def _karar_no(kid: str) -> int:
    m = re.search(r"K-(\d+)", kid or "")
    return int(m.group(1)) if m else -1


def son_olumsuz_kararlar(ayar: Ayar) -> dict[str, Karar]:
    """Maddenin kişiden gelen SON cevabı olumsuzsa o karar (madde kimliği → karar). Olumlu son cevaplı madde yoktur."""
    son: dict[str, Karar] = {}
    for k in kararlar(ayar):
        if k.kaynak != "kisi" or k.kapsam != "madde" or not k.dugum or not k.cevap.strip():
            continue
        if k.dugum not in son or _karar_no(k.id) > _karar_no(son[k.dugum].id):
            son[k.dugum] = k
    return {d: k for d, k in son.items() if not _onay_mi(k.cevap)}


def _sonra_olumsuz(olumsuz: dict[str, Karar], kimlik: str, k: Karar) -> bool:
    """Bu onay cevabından sonra kişi olumsuz cevap verdiyse eski onay uygulanmaz (MOT-KOS-40)."""
    o = olumsuz.get(kimlik)
    return o is not None and _karar_no(o.id) > _karar_no(k.id)


def olumsuz_cevap_uygula(ayar: Ayar) -> list[str]:
    """MOT-KOS-40: maddede eski onay (ör. "Şimdi yap") var ama kişinin sonraki cevabı olumsuz ("Düzende sorun var"):
    onay geri çekilir (`onay:: ret …`), madde yeniden sorulur (`[?]`, soru olumsuz cevabı anar). Koşu maddeyi eski
    onayla yeniden almaz. Uygulanan madde kodlarını döndürür."""
    from . import islem
    from .sira import onayli
    from .yeniden import ayarla

    olumsuz = son_olumsuz_kararlar(ayar)
    if not olumsuz:
        return []
    uygulanan: list[str] = []
    for kimlik, k in olumsuz.items():
        m = Harita.yukle(ayar).maddeler.get(kimlik)
        if m is None or m.kutu not in " /" or not onayli(m):
            continue
        onay_kaynak = _karar_no(str(m.deger("onay") or ""))
        if onay_kaynak >= _karar_no(k.id):  # onay olumsuz cevaptan sonra verildi: geçerli
            continue
        ayarla(ayar, m.id, "onay", f"ret: kişi {k.tarih}: {k.cevap} ({k.id})", f"son cevap olumsuz {k.id}: eski onay geçmez")
        konu = _kisa(m.deger("sade") or m.baslik, 90)
        soru = (
            f"{m.kod} {konu}: son cevabın '{_kisa(k.cevap, 60)}' oldu, eski onay geçersiz. Sorun ne; düzeldiyse koşu bu"
            f" işi şimdi yapsın mı? ({KAPI_SORUSU})"
        )
        islem.sorun(ayar, m.id, soru, "karar", belirti=f"son kişi cevabı olumsuz ({k.id}); koşu eski onayla almadı")
        evet = f"Evet, sorun giderildi; yap: {_kisa(konu, 50)}"
        soru_alanlari_yaz(ayar, m.id, "", [evet, "Bekle: sorunu yazdım, önce o çözülsün", "Hayır: bu iş yapılmasın"], evet)
        olay.yaz(ayar.durum_dizini, "kos_olumsuz_cevap", id=m.id, karar=k.id)
        uygulanan.append(m.kod)
    return uygulanan
