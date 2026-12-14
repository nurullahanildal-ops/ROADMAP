"""Durum değiştiren işlemler: basla, bitti, iptal, ekle, sorun, kapat, alan (TASARIM §6, §7).

Her işlem kilit altında haritayı yeniden okur, yalnız ilgili satırları değiştirir, olay yazar.
"""

from __future__ import annotations

import os
import re
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

from . import adlandir, kalip, olay, sahiplik
from . import kanit as kanit_mod
from .ayar import Ayar
from .bicim import (
    BITMIS,
    Madde,
    Not,
    alan_sil,
    alan_yaz,
    bagimli_ekle,
    kutu_degistir,
    link_adi,
    madde_satiri,
    not_ayristir,
    not_yaz,
)
from .devir import efor_tablo
from .harita import Harita, Sorun
from .hata import YhHata
from .sira import bekleme_nedeni, kapali_faz_hedefi, korunan_kapisi, onayli, plan_kapisi, son_kapisi

SORUN_TURLERI = ("engel", "hata", "karar", "dis", "borc", "guvenlik", "skill")
SKILL_ONCELIK = "P2"  # skill sağlığı (MOT-KOS-64a): yalnız kayıt + kişiye soru maddesi, madde bağlanmaz
BORC_ONCELIK = "P2"  # borç (eski bağımlılık, teknik borç) bloklamaz: çözüm sıraya normal öncelikle girer (MOT-BAS-2f)
# Güvenlik açığı ciddiyeti (MOT-BAS-37a, F-0030): kritik engel + P0; ötekiler yalnız kayıt, çözüm istenirse bu öncelikle.
CIDDIYETLER = ("kritik", "yuksek", "orta", "dusuk")
CIDDIYET_ONCELIK = {"kritik": "P0", "yuksek": "P1", "orta": "P2", "dusuk": "P3"}
ENGELLEYEN_TURLER = ("engel", "dis", "karar")


def ciddiyet_oku(deger: str) -> str:
    """`yüksek` / `Düşük` / `KRİTİK` -> `yuksek` / `dusuk` / `kritik`; tanınmazsa YhHata."""
    d = deger.strip().translate(str.maketrans("İIıüÜşŞöÖçÇğĞ", "iiiuussoocCgg")).lower()
    if d not in CIDDIYETLER:
        raise YhHata(f"--ciddiyet {'|'.join(CIDDIYETLER)}")
    return d


def engelleyen(s: Sorun) -> bool:
    """Açıkken maddeyi `[!]` / `[?]` tutan sorun: engel, dış, karar ve kritik güvenlik açığı."""
    return s.tur in ENGELLEYEN_TURLER or (s.tur == "guvenlik" and s.ciddiyet == "kritik")
HARFLER = "abcdefghijklmnopqrstuvwxyz"
GECERSIZ_AD = re.compile(r'[\\/:*?"<>|#^\[\]]')


def _yukle(ayar: Ayar) -> Harita:
    return Harita.yukle(ayar)


def _olay(ayar: Ayar, ad: str, **veri: Any) -> None:
    kayit = olay.yaz(ayar.durum_dizini, ad, **veri)
    if ad in kalip.KAYNAK_OLAYLAR:
        kalip.isle(ayar, ad, kayit)  # F-0013: tekrar eden ret/sorun nedeni 3. kez görülünce taslak ders


# P02: aşağıdaki oku-değiştir-yaz yardımcıları harita kilidini kendileri alır (tutuluyorsa yeniden almaz) ve notu kilit
# alındıktan SONRA okur. Çağıranın kilitsiz olması (kos._sonraki geri bırakma, _ssh_elle_isaretle, _sinir_genislet ...)
# artık öbür yuvanın `yh bitti` yazısını geri silemez.


def _kutu(ayar: Ayar, kimlik: str, yeni: str) -> None:
    with olay.harita_kilidi(ayar.durum_dizini):
        h = _yukle(ayar)
        m = h.madde(kimlik)
        onceki = m.kutu
        kutu_degistir(m.alan.satirlar, m, yeni)
        not_yaz(m.alan.yol, m.alan.satirlar)
        if onceki in BITMIS and yeni not in BITMIS:
            _ustleri_ac(ayar, m.id)


def _ustleri_ac(ayar: Ayar, kimlik: str) -> None:
    """Biten madde yeniden açılınca `[x]` üstleri de açılır (`_ustleri_kapat`ın tersi); iptal `[-]` üst kalır."""
    neden = f"alt madde yeniden açıldı: {kimlik}"
    with olay.harita_kilidi(ayar.durum_dizini):
        while True:
            u = _yukle(ayar).madde(kimlik).ust
            if u is None:
                return
            if u.kutu == "x":
                kutu_degistir(u.alan.satirlar, u, " ")
                not_yaz(u.alan.yol, u.alan.satirlar)
                _olay(ayar, "yeniden_acildi", id=u.id, neden=neden)
            kimlik = u.id


def _alan(ayar: Ayar, kimlik: str, ad: str, deger: str, coklu: bool = False) -> None:
    with olay.harita_kilidi(ayar.durum_dizini):
        h = _yukle(ayar)
        m = h.madde(kimlik)
        alan_yaz(m.alan.satirlar, m, ad, deger, coklu)
        not_yaz(m.alan.yol, m.alan.satirlar)


def _alan_temizle(ayar: Ayar, kimlik: str, *adlar: str) -> None:
    """Yeni soru eski seçenekleri taşımasın (MOT-HRT-28a)."""
    with olay.harita_kilidi(ayar.durum_dizini):
        for ad in adlar:
            m = _yukle(ayar).madde(kimlik)
            if alan_sil(m.alan.satirlar, m, ad):
                not_yaz(m.alan.yol, m.alan.satirlar)


def _bagimli(ayar: Ayar, kimlik: str, yeni: str) -> None:
    with olay.harita_kilidi(ayar.durum_dizini):
        h = _yukle(ayar)
        m = h.madde(kimlik)
        bagimli_ekle(m.alan.satirlar, m, yeni)
        not_yaz(m.alan.yol, m.alan.satirlar)


def _kanit_bekliyor(m: Madde) -> bool:
    """Kendi `kabul::` ölçütü olan, kanıtsız açık üst madde (MOT-VRM-24)."""
    return bool(m.cocuklar) and m.kutu not in BITMIS and bool(m.deger("kabul")) and not m.deger("kanit")


def _ustleri_kapat(ayar: Ayar, kimlik: str) -> list[str]:
    """Çocukların hepsi bitince üst madde kendiliğinden biter (kutucuk yazılır).
    Kanıt bekleyen üst `etkin`de açık sayılır (MOT-VRM-26): günlüğe yazılır, `yh bitti` ile kapanır."""
    kapanan: list[str] = []
    with olay.harita_kilidi(ayar.durum_dizini):
        while True:
            h = _yukle(ayar)
            m = h.madde(kimlik)
            u = m.ust
            if u is None or u.kutu in BITMIS:
                return kapanan
            if h.etkin(u) not in BITMIS:
                if _kanit_bekliyor(u) and all(h.etkin(c) in BITMIS for c in u.cocuklar):
                    _olay(ayar, "kanit_bekliyor", id=u.id)
                return kapanan
            kutu_degistir(u.alan.satirlar, u, "x")
            not_yaz(u.alan.yol, u.alan.satirlar)
            _olay(ayar, "otomatik_bitti", id=u.id)
            kapanan.append(u.kod)
            kimlik = u.id


# --- basla / bitti / iptal ---


def basla(
    ayar: Ayar,
    kimlik: str | None = None,
    otomatik: bool = False,
    zorla: bool = False,
    oturum: str | None = None,
    devral: bool = False,
    cakisma_onayli: bool = False,
) -> Madde:
    """Maddeyi bu oturumun `[/]` işi yapar (EKL-KUR-3d): oturum başına tek `[/]`; başka oturumla aynı alan / dosya
    çakışırsa red; başka oturumun `[/]` maddesi yalnız sahibi kapanınca devralınır (`devral` olayı). `devral`: kişi sahibin
    kapandığını söylüyor (kanca kaçtı, oturum asılı): canlı görünse de devralınır."""
    sid = sahiplik.kimlik() if oturum is None else oturum
    if kimlik is None and not os.environ.get("YH_KOS_SURUCU"):
        from . import kos

        if canli := kos.baska_zincir(ayar):  # MOT-KOS-41c: ID'siz başlatma canlı koşunun sırasını kapar
            raise YhHata(f"canlı koşu sürüyor ({canli}): ID'siz basla sürücünün sırasını alır; seçtiğin iş için: yh ikinci KOD")
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        if kimlik is None:
            secilen, neden = sahiplik.sec(ayar, h, otomatik, sid, devral)
            if secilen is None:
                raise YhHata(neden or "sırada hazır madde yok (yh sira / yh dogrula)")
            m = secilen
        else:
            m = h.madde(kimlik)
        if m.kutu == "/" and (not m.yaprak or sahiplik.devralinacak(ayar, h, m, sid) is None):
            return m
        engel = sahiplik.engel(ayar, h, m, sid, devral=devral, cakisma_onayli=cakisma_onayli)
        if engel:
            raise YhHata(engel)
        if m.kutu == "/":
            _olay(ayar, "devral", id=m.id, oturum=sid, eski=sahiplik.devralinacak(ayar, h, m, sid) or None)
            return m
        neden = bekleme_nedeni(h, m, otomatik, kapilar=not zorla)
        if neden:
            raise YhHata(f"{m.kod} başlatılamaz: {neden}")
        kutu_degistir(m.alan.satirlar, m, "/")
        not_yaz(m.alan.yol, m.alan.satirlar)
        _olay(ayar, "basla", id=m.id, zorla=zorla or None, oturum=sid or None, cakisma_onayli=cakisma_onayli or None)
    if m.deger("sonmadde"):
        from . import sonmadde

        sonmadde.baslarken(ayar, m.id)  # MOT-BAS-39a: son evre maddesinin sorusu başlarken her zaman kişiye
    return _yukle(ayar).madde(m.id)


def kisi_kapisi(m: Madde, turler: list[str]) -> str | None:
    """`kisi::` maddesi bitti'de türüne göre denetlenir (MOT-BAS-9); `[ ]` da `[/]` da (zorla başlatılmış olabilir).

    - `karar` / `onay` / `§8`: kişinin kararı ya da onayı kayıtlı olmalı (`onay::`); kanıt metni tek başına yetmez.
    - `el`: işi kişinin eli yapar; `onay::` ya da kişinin beyanı (`kişi: …` kanıtı) yeter, ajanın test / dosya kanıtı yetmez.
    """
    kisi = str(m.deger("kisi") or "")
    if not kisi or onayli(m):
        return None
    ayarla = f'kişi onaylayınca yh ayarla {m.kod} onay "kişi <tarih>" --neden "…"'
    if kisi == "el":
        if "kişi" in turler:
            return None
        return f'kişi:: el, işi kişi yapar; kanıt kişiden gelir (--kanit "kişi: …") ya da {ayarla}'
    return f"kişi:: {kisi} onaysız kapanmaz (onay:: yok); {ayarla}"


def kanit_sizintisi(kanit: str, kok: Path, kasa: Path | None = None) -> list[str]:
    """Kanıt metninde bekçinin yasakladığı terim (proje adı, kullanıcı adı, ev yolu, e-posta) var mı; yalnız türler döner."""
    from . import gizlilik

    depo = Path(__file__).resolve().parents[2]
    kendi = {kok.name.lower(), (kasa or kok).name.lower(), depo.name.lower(), gizlilik.ana_kok(depo).name.lower()}
    # kendi adı gizli değil; iş ağacında (.yh-is/<kod>) depo adı ana kökten gelir (MOT-KOS-70c)
    terim = gizlilik.proje_adlari(kok) - kendi
    acik = gizlilik.serbest(kok)  # kişinin kapattığı denetimler (depo açık yayınlanmıyor)
    anahtarlar = ("user.name",) if "eposta" in acik else ("user.name", "user.email")
    for anahtar in anahtarlar:  # yalnız makinenin genel kimliği: depo-yerel (test) kimlik sayılmaz
        r = subprocess.run(["git", "config", "--global", "--get", anahtar], capture_output=True, text=True, check=False)
        d = r.stdout.strip() if r.returncode == 0 else ""
        terim |= {x.lower() for x in (d, d.split("@")[0], *d.split()) if len(x) >= gizlilik.EN_KISA}
    ev = Path.home()
    if len(ev.parts) > 1 and "ev_yolu" not in acik:
        terim |= {x.lower() for x in gizlilik._yol_bicimleri(ev)}
    kamu = gizlilik.kamu_kimligi(kok)
    return sorted({t for satir in kanit.splitlines() for t, _ in gizlilik.satir_denetle(satir, terim, "", kamu, acik)})


def _madde_izi(m: Madde) -> str:
    return repr((m.kutu, m.baslik, m.bagimli, m.alanlar.get("dogrulama", [])))


def bitti(ayar: Ayar, kimlik: str, kanit: str) -> dict[str, Any]:
    """İki aşama (MOT-KOS-67a): doğrulama komutları kilit DIŞINDA koşar; madde arada değiştiyse ret."""
    with olay.Kilit(ayar.durum_dizini):
        m, komutlar, turler, iz = _bitti_kontrol(ayar, kimlik, kanit)
    sonuclar: list[dict[str, Any]] = []
    for komut in komutlar:
        ok, cikti = kanit_mod.komut_calistir(komut.strip().strip("`"), ayar.kod_kok, ayar.zaman_asimi)
        if ok:
            sonuclar.append({"komut": komut, "sayi": kanit_mod.cikti_sayisi(cikti)})
        else:
            with olay.Kilit(ayar.durum_dizini):
                _olay(ayar, "bitti_reddi", id=m.id, neden=f"doğrulama geçmedi: {komut}")
            raise YhHata(f"doğrulama geçmedi, madde kapanmadı: {komut}\n{cikti}")
    _kapanis_denetimi(ayar, m)  # MOT-DVR-19a: büyük iş ikinci gözden geçer (kilit dışında)
    from . import bitis_kapisi

    try:  # P20: bitmiş iş kapısı (git okur, kilit dışında); sert kipte eksik varsa madde açık kalır
        eksik = bitis_kapisi.uygula(ayar, m, kanit)
    except YhHata as e:
        with olay.Kilit(ayar.durum_dizini):
            _olay(ayar, "bitti_reddi", id=m.id, neden=str(e).splitlines()[0])
        raise
    with olay.Kilit(ayar.durum_dizini):
        m2, komutlar2, _t, iz2 = _bitti_kontrol(ayar, kimlik, kanit)
        if iz2 != iz:
            neden = "madde doğrulama sürerken değişti; yeniden dene"
            _olay(ayar, "bitti_reddi", id=m.id, neden=neden)
            raise YhHata(f"{m.kod} kapatılamaz: {neden}")
        m = m2
        r = _bitti_kapat(ayar, m, kanit, turler, komutlar, sonuclar)
        if eksik:  # uyarı kipi: madde kapandı, eksikler kayıtta ve çıktıda
            _olay(ayar, "bitis_eksik", id=m.id, **bitis_kapisi.olay_verisi(eksik))
            r["uyari"] = [*r.get("uyari", []), *(f"bitmiş iş kapısı: {e}" for e in eksik)]
        return r


DENETIM_ETIKETI = "kapanis-denetimi"


def _kapanis_denetimi(ayar: Ayar, m: Madde) -> None:
    """L / XL madde: diff salt okuma denetçiye gider. Güven ≥ 80 bulgu varsa madde açık kalır, sorun açılır;
    denetçi koşamazsa da kapanmaz. Temiz geçişte önceki denetim sorunları kapanır."""
    from . import kos

    if not kos.denetim_gerekli(ayar, m):
        return
    diff = kos.denetim_diff(ayar, m)
    if not diff:
        with olay.Kilit(ayar.durum_dizini):
            _olay(ayar, "denetim_atlandi", id=m.id, neden="incelenecek fark yok")
        return
    kok = kos.denetim_koku(ayar, m.kod)
    rc, cikti = kos.denetci_calistir(ayar, kos.denetim_istemi(m, diff), kok)
    bulgular = kos.denetim_bulgulari(cikti, kok) if rc == 0 else None
    if bulgular is None:
        neden = f"denetçi sonuç vermedi (çıkış {rc}): {cikti.strip()[-200:]}"
        with olay.Kilit(ayar.durum_dizini):
            _olay(ayar, "bitti_reddi", id=m.id, neden=neden)
        raise YhHata(f"{m.kod} kapatılamaz: {neden}\n(kapatmak için ayar: [kos] kapanis_denetimi = false)")
    acik = [
        s for s in _yukle(ayar).sorunlar.values()
        if s.durum == "acik" and s.madde == m.id and s.baslik.startswith(f"{m.kod} {DENETIM_ETIKETI}")
    ]
    if not bulgular:
        for s in acik:
            kapat(ayar, s.id, not_="yeniden denetim temiz")
        with olay.Kilit(ayar.durum_dizini):
            _olay(ayar, "denetim_temiz", id=m.id)
        return
    satirlar = [f"{b['kanit']} (güven {b.get('guven', '-')}): {' '.join(str(b['ozet']).split())}" for b in bulgular]
    if acik:
        sid = acik[0].id
    else:
        sid = sorun(
            ayar, m.id, f"{m.kod} {DENETIM_ETIKETI}: {len(bulgular)} bulgu", "borc",
            belirti=" · ".join(satirlar)[:600], kanit=str(bulgular[0]["kanit"]),
        )["sorun"]
    neden = f"denetçi {len(bulgular)} bulgu verdi ({sid})"
    with olay.Kilit(ayar.durum_dizini):
        _olay(ayar, "bitti_reddi", id=m.id, neden=neden)
    raise YhHata(f"{m.kod} kapatılamaz: {neden}; düzeltip yeniden `yh bitti`\n" + "\n".join(satirlar))


def _bitti_kontrol(ayar: Ayar, kimlik: str, kanit: str) -> tuple[Madde, list[str], list[str], str]:
    h = _yukle(ayar)
    m = h.madde(kimlik)
    if not m.yaprak:
        acik = [c.kod for c in m.cocuklar if h.etkin(c) not in BITMIS]
        if acik or not _kanit_bekliyor(m):
            raise YhHata(f"{m.kod} üst madde; çocukları bitince kendiliğinden biter (açık: {', '.join(acik)})")
    if m.kutu not in " /":
        raise YhHata(f"{m.kod} durumu [{m.kutu}]; bitti yalnız [ ] ya da [/] için")
    for d in m.bagimli:
        if not h.bitmis(d):
            raise YhHata(f"{m.kod} bağımlılığı bitmemiş: {d}")
    if m.kutu == " ":
        kapali = korunan_kapisi(h, m) or plan_kapisi(h, m)
        if kapali:
            raise YhHata(f"{m.kod} kapatılamaz: {kapali}")
    elif kapali := son_kapisi(h, m):  # MOT-KOS-60d: zorla başlamış son evre maddesi de proje bitmeden kapanmaz
        raise YhHata(f"{m.kod} kapatılamaz: {kapali}")
    if m.deger("kapi") == "kod" and not onayli(m):
        raise YhHata(
            f"{m.kod} kapatılamaz: kod kapısını açan madde kişi onayı ister (onay:: yok); "
            f'kişi onaylayınca yh ayarla {m.kod} onay "kişi <tarih>" --neden "…"'
        )
    try:
        from .fikir import kart_bul

        turler = kanit_mod.denetle(kanit, ayar.kok, lambda fid: kart_bul(ayar, fid).durum)
    except YhHata as e:
        _olay(ayar, "bitti_reddi", id=m.id, neden=str(e))
        raise
    sizinti = kanit_sizintisi(kanit, ayar.kok, ayar.kasa)
    if sizinti:  # MOT-BAS-97: özel ad kanıtla olay günlüğüne ve nota sızıp bekçiyi kırmasın
        neden = f"kanıtta özel ad / kişisel yol var ({', '.join(sizinti)}); genel ad yaz (~/.claude-ikinci gibi)"
        _olay(ayar, "bitti_reddi", id=m.id, neden=neden)
        raise YhHata(f"{m.kod} kapatılamaz: {neden}")
    if m.deger("alinti"):  # MOT-BAS-74: sorgu düzeltmesi kaynak düzelmeden kapanmaz
        from .sorgu_uygula import kapanis_engeli

        engel = kapanis_engeli(ayar, m.id, str(m.deger("alinti")), kanit)
        if engel:
            _olay(ayar, "bitti_reddi", id=m.id, neden=engel)
            raise YhHata(f"{m.kod} kapatılamaz: {engel}")
    kisi_red = kisi_kapisi(m, turler)
    if kisi_red:
        _olay(ayar, "bitti_reddi", id=m.id, neden=kisi_red)
        raise YhHata(f"{m.kod} kapatılamaz: {kisi_red}")
    from .uzak_kapi import uzak_kapisi

    uzak_red = uzak_kapisi(h, m, kanit, turler)  # MOT-BAS-151: sahte ssh testi gerçek makine denemesinin yerini tutmaz
    if uzak_red:
        _olay(ayar, "bitti_reddi", id=m.id, neden=uzak_red)
        raise YhHata(f"{m.kod} kapatılamaz: {uzak_red}")
    komutlar = list(m.alanlar.get("dogrulama", []))
    kat = h.not_kategori_kodu(m.alan)
    if kat in ayar.bitti_komut:
        komutlar.append(ayar.bitti_komut[kat])
    dosya_red = kanit_mod.yalniz_dosya_engeli(m.baslik, turler, bool(komutlar))
    if dosya_red:
        _olay(ayar, "bitti_reddi", id=m.id, neden=dosya_red)
        raise YhHata(f"{m.kod} kapatılamaz: {dosya_red}")
    if "dosya" in turler:  # MOT-CEK-19: kanıttaki dosya oto commit dışında kalırsa HEAD kırık kalır (ders: S-0071)
        import os

        from . import koruma

        try:
            disi = koruma.kanit_commit_disi(ayar, m, kanit, surucu=bool(os.environ.get("YH_KOS_SURUCU")))
        except OSError:
            disi = []
        if disi:
            neden = (
                f"kanıttaki dosya oto commit'e girmiyor: {', '.join(disi[:5])}"
                f"{f' (+{len(disi) - 5})' if len(disi) > 5 else ''}; "
                f'maddeye ekle (yh ayarla {m.kod} dosyalar "<yol>" --neden "…") ya da önce commit\'le'
            )
            _olay(ayar, "bitti_reddi", id=m.id, neden=neden)
            raise YhHata(f"{m.kod} kapatılamaz: {neden}")
    return m, komutlar, turler, _madde_izi(m)


def _bitti_kapat(
    ayar: Ayar, m: Madde, kanit: str, turler: list[str], komutlar: list[str], sonuclar: list[dict[str, Any]]
) -> dict[str, Any]:
    kutu_degistir(m.alan.satirlar, m, "x")
    not_yaz(m.alan.yol, m.alan.satirlar)
    _alan(ayar, m.id, "kanit", kanit.strip())
    _olay(
        ayar, "bitti", id=m.id, kanit=kanit.strip(), tur=turler, dogrulama=len(komutlar),
        komutlar=komutlar or None, sonuclar=sonuclar or None,
    )
    kapanan = _ustleri_kapat(ayar, m.id)
    sorun_sonuc = _cozum_bitti(ayar, m.id)
    from . import istek

    cozulen = istek.madde_bitti(ayar, m.id, kanit)  # MOT-KOS-37c: maddeden doğan istek çözüldü olur
    if cozulen:
        sorun_sonuc["istek"] = cozulen
    from .kos import canli_madde_kapandi

    canli_madde_kapandi(ayar, m.id)
    from . import ara

    ara.sil(ayar, m.id)  # MOT-KOS-52a: biten maddenin ara kaydı gereksiz
    commit = _elle_commit(ayar, m.id)
    return {"id": m.kod, "tur": turler, "dogrulama": len(komutlar), "ust": kapanan, "commit": commit, **sorun_sonuc}


def _elle_commit(ayar: Ayar, kimlik: str) -> dict[str, Any] | None:
    """MOT-KOS-50e (K-0139): elle kapanan madde kendi dosyalarıyla commit'lenir; sürücünün işçisinde sürücü commit'ler."""
    import os

    from . import koruma

    if os.environ.get("YH_KOS_SURUCU") or not koruma.acik_mi(ayar):
        return None
    try:
        return koruma.elle_commit(ayar, _yukle(ayar).madde(kimlik))
    except (OSError, YhHata):
        return None


def iptal(ayar: Ayar, kimlik: str, neden: str) -> Madde:
    if not neden.strip():
        raise YhHata("iptal için --neden gerekli")
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        m = h.madde(kimlik)
        if m.kutu in BITMIS:
            raise YhHata(f"{m.kod} zaten [{m.kutu}]")
        kutu_degistir(m.alan.satirlar, m, "-")
        not_yaz(m.alan.yol, m.alan.satirlar)
        _alan(ayar, m.id, "iptal", neden.strip())
        _olay(ayar, "iptal", id=m.id, neden=neden.strip())
        _ustleri_kapat(ayar, m.id)
        return _yukle(ayar).madde(m.id)


# --- ekle / alan ---


def kullanilmis_kimlikler(ayar: Ayar, h: Harita) -> set[str]:
    k = set(h.maddeler)
    for kayit in olay.oku(ayar.durum_dizini):
        for anahtar in ("id", "cozum_id"):
            v = kayit.get(anahtar)
            if isinstance(v, str):
                k.add(v)
    return k | _dal_kimlikleri(ayar)


def _dal_kimlikleri(ayar: Ayar) -> set[str]:
    """HEAD'e alınmamış `yh/*` dallarındaki (yerel ve getirilmiş uzak) madde kimlikleri (EKO-KSF-15).

    Ağa çıkmaz: yalnız son `fetch` ile gelen refler. git yoksa ya da depo değilse boş küme.
    """

    def git(*argv: str) -> str:
        try:
            r = subprocess.run(
                ["git", "-C", str(ayar.harita), *argv], capture_output=True, text=True, encoding="utf-8",
                errors="replace", check=False, timeout=30, stdin=subprocess.DEVNULL,
            )
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return r.stdout  # `grep` eşleşme yoksa 1 döner; çıktı zaten boştur

    refler = [
        ref
        for ref in git("for-each-ref", "--no-merged", "HEAD", "--format=%(refname)", "refs/heads", "refs/remotes").split()
        if "/yh/" in ref
    ]
    if not refler:
        return set()
    cikti = git("grep", "-h", "-I", "-E", r"\[id:: [^]]+\]", *refler, "--", ".")
    return set(re.findall(r"\[id:: ([^\]\s]+)\]", cikti))


def _numara(ust: Madde | None, sira: int) -> str:
    if ust is None:
        return str(sira)
    if ust.numara and ust.numara[-1].isdigit():
        s = ""
        n = sira
        while n > 0:
            n, r = divmod(n - 1, len(HARFLER))
            s = HARFLER[r] + s
        return ust.numara + s
    return f"{ust.numara}-{sira}"


def sonraki_numara(alan_not: Not, ust: Madde | None, kullanilmis: set[str]) -> str:
    """Numara yeniden kullanılmaz: kullanılmış en büyüğün bir sonrası."""
    if ust is not None and not ust.numara:
        raise YhHata(f"üst maddenin numarası yok: {ust.kod}")
    onek = alan_not.kod.lower() + "-"
    en_buyuk = 0
    for i in range(1, 5000):
        if onek + _numara(ust, i) in kullanilmis:
            en_buyuk = i
    return _numara(ust, en_buyuk + 1)


def alanlari_denetle(ayar: Ayar, alanlar: dict[str, str] | None) -> None:
    """Yanlış değer nota yazılmadan reddedilir; doğru biçim hata iletisinde söylenir. Efor kademeleri ayardan (K-0175)."""
    kurallar = {
        "oncelik": ("P0", "P1", "P2", "P3"),
        "boyut": ("S", "M", "L"),
        "efor": tuple(ayar.kademe.sira),
        "kisi": ("karar", "el", "onay", "§8"),
    }
    if (alanlar or {}).get("sade"):
        from . import sadesatir

        assert alanlar is not None
        alanlar["sade"] = sadesatir.denetle_yaz(alanlar["sade"])
    for ad, izinli in kurallar.items():
        deger = (alanlar or {}).get(ad)
        if deger and deger not in izinli:
            raise YhHata(f"{ad} geçersiz: {deger!r}; olmalı: {' | '.join(izinli)}")


DEVAM_SINIRI = 6 * 1024  # alt madde bu boyutu aşacaksa devam notuna gider; 8 KB uyarısına kanıt / soru alanları için pay


def _bayt(satirlar: list[str]) -> int:
    return sum(len(s.encode("utf-8")) + 1 for s in satirlar)


def _kok_sonu(n: Not) -> int:
    """Notun son kök maddesinin (girintisiz) bittiği satırın sonrası; kök yoksa not sonu (gerekirse boş satırla)."""
    kokler = [m for m in n.maddeler if not m.girinti_ham]
    if kokler:
        return kokler[-1].son_satir + 1
    if n.satirlar and n.satirlar[-1].strip():
        n.satirlar.append("")
    return len(n.satirlar)


def _devam_notu(h: Harita, kaynak: Not, gerek: int) -> Not:
    """Dolu alan notunun devamı (MOT-BAS-7): aynı klasörde aynı kodlu, yeri olan not; yoksa `<ad> N.md` açılır.
    Ön bilgi kaynaktan kopyalanır (tur, kategori, kod, efor); başlık `<ad> (N. parça)`. Alt madde oraya kök olarak
    `ust:: <üst id>` bağıyla yazılır; `Harita.yukle` bağı ağaca çevirir."""
    kardes = [x for x in h.notlar if x.kod.lower() == kaynak.kod.lower() and x.yol.parent == kaynak.yol.parent]
    for x in kardes:
        if x is not kaynak and _bayt(x.satirlar) + gerek <= DEVAM_SINIRI:
            return x
    hat, _, _ = adlandir.ayir(kaynak.yol.stem)
    amac = adlandir.amac_oku(kaynak.satirlar) or next(
        (adlandir.amac_oku(x.satirlar) for x in kardes if adlandir.amac_oku(x.satirlar)), ""
    )
    sira = 2
    while any(adlandir.ayir(p.stem)[:2] == (hat, sira) for p in kaynak.yol.parent.glob("*.md")):
        sira += 1
    yol = kaynak.yol.parent / f"{adlandir.alan_adi(hat, sira, amac)}.md"
    on = kaynak.satirlar[: kaynak.govde_basi] or ["---", "tur: alan", f"kod: {kaynak.kod}", "---"]
    baslik = re.sub(r"\s*\(\d+\. parça\)$", "", kaynak.baslik)
    not_yaz(yol, [*on, f"# {baslik} ({sira}. parça)", ""])
    return not_ayristir(yol)


KARARSIZ_BASLIK = re.compile(r"kararsız|tam testte kalıyor|yarış|flaky", re.IGNORECASE)


def kararsiz_dosya_uyari(baslik: str, dosyalar: str) -> str:
    """MOT-BAS-140 önlem: kararsız / yarışlı test maddesinde `dosyalar::` yalnız test dosyasıysa uyarı metni (yoksa boş).
    Yarışın kökü çoğunlukla kaynak koddadır; sınır yalnız testi kapsarsa işçi kaynağı düzeltince engele düşer."""
    if not KARARSIZ_BASLIK.search(baslik):
        return ""
    yollar = [y.strip().replace("\\", "/") for y in re.split(r"[,;]", dosyalar) if y.strip()]
    if not yollar or not all(y.startswith("tests/") for y in yollar):
        return ""
    return (
        "uyarı: kararsız test maddesinde dosyalar:: yalnız test dosyası; yarışın kökü kaynak kodda olabilir. "
        'Test edilen modülü de ekle (yh ayarla <ID> dosyalar "<test>,<modül>" --neden "…")'
    )


def ekle(
    ayar: Ayar,
    alan: str | None,
    baslik: str,
    ust: str | None = None,
    bagimli: list[str] | None = None,
    bulundu: str | None = None,
    alanlar: dict[str, str] | None = None,
) -> str:
    baslik = " ".join(baslik.split())
    if not baslik:
        raise YhHata("başlık boş")
    alanlari_denetle(ayar, alanlar)
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        ust_m = h.madde(ust) if ust else None
        if alan:
            n = h.alan_bul(alan)
            if ust_m is not None:
                if ust_m.alan.kod.lower() != n.kod.lower():
                    raise YhHata(f"üst madde {ust_m.kod} başka alanda")
                n = ust_m.alan
        elif ust_m is not None:
            n = ust_m.alan
        else:
            raise YhHata("alan ya da --ust gerekli")
        if not n.kod:
            raise YhHata(f"alan notunda kod yok: {n.yol.name}")
        bag = [b.strip().lower() for b in (bagimli or []) if b.strip()]
        for b in bag:
            h.madde(b)
        if bulundu:
            h.madde(bulundu)
        numara = sonraki_numara(n, ust_m, kullanilmis_kimlikler(ayar, h))
        kimlik = f"{n.kod.lower()}-{numara}"
        if ust_m is not None:
            girinti = ust_m.girinti_ham + ("\t" if "\t" in ust_m.girinti_ham else "  ")
            konum = ust_m.son_satir + 1
        else:
            girinti = ""
            ustler = [m for m in n.maddeler if m.ust is None]
            if ustler:
                konum = ustler[-1].son_satir + 1
            else:
                konum = len(n.satirlar)
                if n.satirlar and n.satirlar[-1].strip():
                    n.satirlar.append("")
                    konum += 1
        yeni = [madde_satiri(girinti, numara, baslik, kimlik, bag)]
        alt = girinti + ("\t" if "\t" in girinti else "  ")
        ek = dict(alanlar or {})
        if not ek.get("efor"):  # Claude yazmadıysa tablo yedeği (MOT-KOS-16)
            ek["efor"] = efor_tablo(ayar, f"{baslik} {n.baslik} {h.kategori_adi(n)}").kademe
        if bulundu:
            ek["bulundu"] = h.madde(bulundu).id
        tasinan = None
        if not ek.get("kilometre") and ek.get("onay") != "havuz" and n.on_str("durum") != "havuz":
            km = h.kilometre(ust_m) if ust_m is not None else link_adi(n.on_str("kilometre"))
            tasinan = kapali_faz_hedefi(h, km)  # bitmiş faz yeniden kilitlenmesin (EKO-KSF-44)
            if tasinan:
                ek["kilometre"] = f"[[{tasinan}]]"
        for ad, deger in ek.items():
            if deger:
                yeni.append(f"{alt}- {ad}:: {deger}")
        if _bayt(n.satirlar) + _bayt(yeni) > DEVAM_SINIRI:
            # Dolu not: madde devam notuna kök olarak gider; üstü varsa `ust::` bağıyla (MOT-BAS-7).
            bag_satiri = [f"  - ust:: {ust_m.id}"] if ust_m is not None else []
            yeni = [madde_satiri("", numara, baslik, kimlik, bag), *bag_satiri, *(f"  {s.lstrip()}" for s in yeni[1:])]
            n = _devam_notu(h, n, _bayt(yeni))
            konum = _kok_sonu(n)
        n.satirlar[konum:konum] = yeni
        not_yaz(n.yol, n.satirlar)
        _olay(ayar, "ekle", id=kimlik, ust=ust_m.id if ust_m else None, bulundu=bulundu)
        if tasinan:
            _olay(ayar, "faz_tasindi", id=kimlik, kilometre=tasinan)
        if ust_m is not None and ust_m.kutu in BITMIS:
            _kutu(ayar, ust_m.id, " ")
            _olay(ayar, "yeniden_acildi", id=ust_m.id, neden=f"yeni alt madde {kimlik}")
        return kimlik


def alan_ac(ayar: Ayar, kod: str, baslik: str, kategori: str, kilometre: str = "", efor: str = "", amac: str = "") -> Path:
    kod = kod.strip().upper()
    if not re.fullmatch(r"[A-Z0-9ÇĞİÖŞÜ]+(-[A-Z0-9ÇĞİÖŞÜ]+)+", kod):
        raise YhHata(f"alan kodu `KAT-ALAN` biçiminde olmalı: {kod}")
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        for n in h.notlar:
            if n.kod.upper() == kod:
                raise YhHata(f"alan kodu kullanılıyor: {kod} ({n.yol.name})")
        kat = next((k for k in ayar.kategoriler if k.kod == kategori or k.ad == kategori), None)
        if kat is None:
            raise YhHata(f"kategori yok: {kategori}")
        kat_not = kategori_not_adi(kat.ad)
        dosya_adi = adlandir.alan_adi(GECERSIZ_AD.sub("", baslik).strip(), 1, amac)
        yol = ayar.harita / "alanlar" / kat_not / f"{dosya_adi}.md"
        if yol.exists():
            raise YhHata(f"not var: {yol}")
        on = ["---", "tur: alan", f'kategori: "[[{kat_not}]]"', f"kod: {kod}"]
        if kilometre:
            on.append(f'kilometre: "[[{kilometre}]]"')
        if efor:
            on.append(f"efor: {efor}")
        on += ["---", f"# {baslik}", ""]
        if amac:
            on += [f"Amaç: {amac}", ""]
        not_yaz(yol, on)
        _olay(ayar, "alan", kod=kod, yol=str(yol.relative_to(ayar.harita)).replace("\\", "/"))
        return yol


def kilometre_adi(ayar: Ayar, ad: str) -> str:
    """`yh ekle --kilometre` (MOT-BAS-21): `kilometre/<ad>.md` notunun adı. Tam ad ya da tekil önek ('M1' → 'M1 Çekirdek');
    not yoksa ya da önek birden çok nota uyuyorsa hata (yanlış taşa bağlanmasın)."""
    a = ad.strip().removeprefix("[[").removesuffix("]]").strip()
    kd = ayar.harita / "kilometre"
    adlar = sorted(p.stem for p in kd.glob("*.md")) if kd.is_dir() else []
    if a in adlar:
        return a
    uyan = [s for s in adlar if s.lower().startswith(a.lower() + " ") or s.lower() == a.lower()]
    if len(uyan) == 1:
        return uyan[0]
    if not uyan:
        raise YhHata(f"kilometre taşı yok: {a} (var: {', '.join(adlar) or 'hiç'}; yh kilometre ile aç)")
    raise YhHata(f"kilometre adı belirsiz: {a} ({', '.join(uyan)})")


def kilometre_ac(
    ayar: Ayar, ad: str, hedef: str, bitti_tanimi: str, sira: int | None = None, kapi: str = "", dogrulama: str = ""
) -> Path:
    """Kilometre taşı notu (§4): bir cümle hedef + bitti tanımı. `sira` + `kapi: sirali` faz kapısı kurar (K-0008).
    `dogrulama`: bitti tanımını sınayan komut; son madde kapanınca kilometre kapıdan geçer (F-0043, `kmkapi`)."""
    ad = GECERSIZ_AD.sub("", " ".join(ad.split())).strip()
    if not ad or not hedef.strip():
        raise YhHata("kilometre: ad ve --hedef gerekli")
    if kapi not in ("", "sirali", "serbest"):
        raise YhHata("kilometre --kapi sirali | serbest")
    if kapi == "sirali" and sira is None:
        raise YhHata("kilometre: sıralı kapı için --sira gerekli")
    with olay.Kilit(ayar.durum_dizini):
        yol = ayar.harita / "kilometre" / f"{ad}.md"
        if yol.exists():
            raise YhHata(f"kilometre var: {yol.name}")
        on = [
            "---",
            "tur: kilometre",
            *([f"sira: {sira}"] if sira is not None else []),
            *([f"kapi: {kapi}"] if kapi else []),
            *([f"dogrulama: {' '.join(dogrulama.split())}"] if dogrulama.strip() else []),
            "---",
        ]
        not_yaz(yol, [*on, f"# {ad}", "", f"Hedef: {hedef.strip()}", "", f"Bitti: {bitti_tanimi.strip() or '—'}", ""])
        _olay(ayar, "kilometre", kilometre=ad, sira=sira, kapi=kapi or None)
        return yol


def kategori_not_adi(ad: str) -> str:
    """`UI / UX` -> `UI-UX` (kategori notunun dosya adı)."""
    return GECERSIZ_AD.sub("", re.sub(r"\s*/\s*", "-", ad)).strip()


# --- sorun akışı (§7) ---


def _sorun_no(ayar: Ayar, h: Harita) -> str:
    en = 0
    from . import bilgi

    dalda = bilgi._dal_dosyalari(ayar.kok, ayar.harita / "sorunlar")  # MOT-EKP-11: birleşmemiş dallardaki sorunlar
    for sid in list(h.sorunlar) + [str(k.get("sorun", "")) for k in olay.oku(ayar.durum_dizini)] + dalda:
        m = re.match(r"S-(\d+)", sid)
        if m:
            en = max(en, int(m.group(1)))
    return f"S-{bilgi.sonraki_no(ayar.kok, en):04d}"


def _on_ayarla(yol: Path, anahtar: str, deger: str) -> None:
    n = not_ayristir(yol)
    s = n.satirlar
    for i in range(1, n.govde_basi - 1):
        if s[i].split(":", 1)[0].strip() == anahtar:
            s[i] = f"{anahtar}: {deger}"
            break
    else:
        s.insert(n.govde_basi - 1, f"{anahtar}: {deger}")
    not_yaz(yol, s)


def sorun(
    ayar: Ayar,
    kimlik: str,
    baslik: str,
    tur: str,
    cozum: str | None = None,
    alan: str | None = None,
    etiket: str = "",
    belirti: str = "",
    kanit: str = "",
    bekle: str = "",
    sinif: str = "",
    ciddiyet: str = "",
) -> dict[str, Any]:
    """Sorun kaydı (§7). `sinif`: kos teşhis turunun neden sınıfı (MOT-KOS-43: kapi, bagimlilik, buyuk, dis, hata);
    kayda `sinif:` olarak, olaya `sinif` alanı olarak yazılır. `guvenlik` türü `ciddiyet` ister (MOT-BAS-37a): kritik açık
    engel gibi davranır (madde `[!]`, çözüm P0, madde ona bağlanır; biten maddede `hata` gibi madde `[x]` kalır), ötekiler
    yalnız kayıttır; `--cozum` verilirse çözüm ciddiyete göre P1 / P2 / P3 olur, madde bağlanmaz."""
    if tur not in SORUN_TURLERI:
        raise YhHata(f"--tur {'|'.join(SORUN_TURLERI)}")
    if tur == "guvenlik":
        if not ciddiyet:
            raise YhHata(f"--tur guvenlik --ciddiyet {'|'.join(CIDDIYETLER)} ister")
        ciddiyet = ciddiyet_oku(ciddiyet)
        if ciddiyet == "kritik" and cozum is None:
            cozum = "yeni"
    elif ciddiyet:
        raise YhHata("--ciddiyet yalnız --tur guvenlik ile")
    if cozum == "fikir":
        raise YhHata("--cozum fikir: fikir hattı Y2'de gelir; şimdilik --cozum yeni")
    if tur == "hata" and cozum is None:
        cozum = "yeni"
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        m = h.madde(kimlik)
        if tur == "hata" and h.etkin(m) != "x":
            raise YhHata("tür `hata` biten maddedeki gerileme içindir; açık madde için `engel`")
        if tur == "dis":
            # K-0203: aynı madde için aynı açık dış sorun ikinci kez açılmaz; var olan döner.
            for v in h.sorunlar.values():
                if v.durum == "acik" and v.tur == "dis" and v.madde == m.id and v.baslik.strip() == baslik.strip():
                    return {"sorun": v.id, "madde": m.kod, "yol": str(v.yol), "var": True}
        sid = _sorun_no(ayar, h)
        kisa = GECERSIZ_AD.sub("", baslik).strip()[:50].strip()
        yol = ayar.harita / "sorunlar" / f"{sid} {kisa}.md"
        satirlar = [
            "---",
            "tur: sorun",
            f"id: {sid}",
            f"madde: {m.id}",
            f"sorun_turu: {tur}",
            "durum: acik",
            f"tarih: {date.today().isoformat()}",
        ]
        if etiket:
            satirlar.append(f"etiket: {etiket}")
        if sinif:
            satirlar.append(f"sinif: {sinif}")
        if ciddiyet:
            satirlar.append(f"ciddiyet: {ciddiyet}")
        satirlar += ["---", f"# {sid} {baslik}", "", f"- Madde: [[{m.alan.yol.stem}#^{m.blok or m.id}|{m.kod}]]"]
        satirlar.append(f"- Belirti: {belirti or baslik}")
        if kanit:
            satirlar.append(f"- Kanıt: {kanit}")
        not_yaz(yol, satirlar)
        sonuc: dict[str, Any] = {"sorun": sid, "madde": m.kod, "yol": str(yol)}

        cozum_id: str | None = None
        bagla = tur not in ("hata", "borc", "guvenlik", "skill")
        if tur == "guvenlik":
            sonuc["ciddiyet"] = ciddiyet
            if ciddiyet == "kritik" and h.etkin(m) != "x":
                _kutu(ayar, m.id, "!")
                _alan(ayar, m.id, "sorun", sid, coklu=True)
                bagla = True
        if tur in ("engel", "dis"):
            _kutu(ayar, m.id, "!")
            _alan(ayar, m.id, "sorun", sid, coklu=True)
            if tur == "dis":
                _alan(ayar, m.id, "bekle", bekle or baslik)
        elif tur == "karar":
            _kutu(ayar, m.id, "?")
            _alan_temizle(ayar, m.id, "secenek", "oneri")
            _alan(ayar, m.id, "soru", baslik)
            _alan(ayar, m.id, "sorun", sid, coklu=True)

        if cozum and tur != "karar":
            oncelik = (
                BORC_ONCELIK if tur == "borc" else SKILL_ONCELIK if tur == "skill"
                else CIDDIYET_ONCELIK[ciddiyet] if tur == "guvenlik" else "P0"
            )
            if cozum == "yeni":
                hedef_alan = alan or m.alan.kod
                cozum_id = _ekle_kilitsiz(ayar, hedef_alan, f"Çözüm: {baslik}", {"oncelik": oncelik, "sorun": sid})
            else:
                cm = _yukle(ayar).madde(cozum)
                cozum_id = cm.id
                _alan(ayar, cozum_id, "oncelik", oncelik)
                _alan(ayar, cozum_id, "sorun", sid, coklu=True)
            # MOT-BAS-125: yarım kurulum düğümünün dependsOn'u yalnız hat adımlarıdır; ona açılan sorunun çözümü
            # (taban / denetim / toplama) bağ olmaz, düğüm sorun kapanınca yine açılır (`_sorun_kapat`).
            if bagla and "yarim:kurulum" not in m.alanlar.get("ice", []):
                _bagimli(ayar, m.id, cozum_id)
            _on_ayarla(yol, "cozum", cozum_id)
            sonuc["cozum"] = _yukle(ayar).madde(cozum_id).kod
            sonuc["oncelik"] = oncelik
        _olay(
            ayar, "sorun", sorun=sid, id=m.id, tur=tur, cozum_id=cozum_id, neden=baslik, sinif=sinif or None,
            ciddiyet=ciddiyet or None,
        )
        return sonuc


def _ekle_kilitsiz(ayar: Ayar, alan: str, baslik: str, alanlar: dict[str, str]) -> str:
    """`ekle`nin kilit almayan iç hali (sorun akışı zaten kilit altında)."""
    h = _yukle(ayar)
    n = h.alan_bul(alan)
    numara = sonraki_numara(n, None, kullanilmis_kimlikler(ayar, h))
    kimlik = f"{n.kod.lower()}-{numara}"
    ustler = [m for m in n.maddeler if m.ust is None]
    konum = ustler[-1].son_satir + 1 if ustler else len(n.satirlar)
    yeni = [madde_satiri("", numara, baslik, kimlik, [])] + [f"  - {a}:: {d}" for a, d in alanlar.items()]
    n.satirlar[konum:konum] = yeni
    not_yaz(n.yol, n.satirlar)
    _olay(ayar, "ekle", id=kimlik, sorun=alanlar.get("sorun"))
    return kimlik


def _cozum_bitti(ayar: Ayar, kimlik: str) -> dict[str, Any]:
    h = _yukle(ayar)
    sonuc: dict[str, Any] = {}
    for s in h.sorunlar.values():
        if s.durum == "acik" and s.cozum == kimlik:
            try:
                uyarilar = _sorun_kapat(ayar, h, s, not_=f"çözüm maddesi bitti: {kimlik}", ders="")
                sonuc.setdefault("kapanan_sorun", []).append(s.id)
                sonuc.setdefault("uyari", []).extend(uyarilar)
            except YhHata as e:
                sonuc.setdefault("uyari", []).append(str(e))
            h = _yukle(ayar)
    return sonuc


def cozulenleri_kapat(ayar: Ayar) -> dict[str, Any]:
    """Çözüm maddesi bitmiş ama açık kalmış sorunları yeniden kapatmayı dener. `yh bitti` anındaki kapanış bir
    nedenle (ör. taslak ders henüz dolmamıştı) düşünce sorun panelde sonsuza dek açık kalıyordu; ders sonradan dolunca
    bu tarama onu kapatır. Kapanmayanların nedeni `kapanmadi` altında döner."""
    sonuc: dict[str, Any] = {"kapanan_sorun": [], "kapanmadi": {}}
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        for s in sorted(h.sorunlar.values(), key=lambda x: x.id):
            m = h.maddeler.get(s.cozum) if s.cozum else None
            if s.durum != "acik" or m is None or h.etkin(m) != "x":  # iptal edilen çözüm sorunu çözmez
                continue
            try:
                _sorun_kapat(ayar, h, s, not_=f"çözüm maddesi bitti: {s.cozum}", ders="")
                sonuc["kapanan_sorun"].append(s.id)
            except YhHata as e:
                sonuc["kapanmadi"][s.id] = str(e)
            h = _yukle(ayar)
    return sonuc


def _ders_uyarilari(h: Harita, s: Sorun, ders: str) -> list[str]:
    """Dersiz kapanışta uyarı; aynı tür 2. kez kapanıyorsa ders önerisi (MOT-BEY-6d). Engellemez."""
    if ders:
        return []
    uyarilar = [f"{s.id}: ders yazılmadan kapandı; ders gerekiyorsa: yh ders ekle, sonra yh kapat ile bağla"]
    onceki = [x.id for x in h.sorunlar.values() if x is not s and x.durum == "kapali" and x.tur == s.tur]
    if onceki:
        uyarilar.append(
            f"{s.id}: '{s.tur}' türü {len(onceki) + 1}. kez kapanıyor (önceki: {', '.join(onceki[:3])}); "
            "tekrar eden sorun ders olmalı: yh ders ekle"
        )
    return uyarilar


def _sorun_kapat(ayar: Ayar, h: Harita, s: Sorun, not_: str, ders: str) -> list[str]:
    if s.etiket and not ders:
        ayni = [x.id for x in h.sorunlar.values() if x is not s and x.etiket == s.etiket]
        if ayni:
            raise YhHata(
                f"{s.id}: aynı etiketli ({s.etiket}) önceki sorun var ({', '.join(ayni)}); ders notu yazılmadan "
                f"kapanmaz: yh kapat {s.id} --ders <not yolu>"
            )
    taslak, bekliyor = kalip.sorun_dersi(ayar, s.tur, s.baslik, s.sinif)
    if taslak and bekliyor and not ders and s.tur == "engel":
        raise YhHata(
            f"{s.id}: taslak ders dolmadan engel kapanmaz ({taslak}); sebep ve çözümü biliyorsan: "
            f'yh ders doldur {taslak} --sebep "…" --cozum "…"'
        )
    if taslak and not bekliyor and not ders:
        hafiza = ayar.baglayici("hafiza")
        if hafiza is not None and (hafiza / f"{taslak}.md").is_file():
            ders = str(hafiza / f"{taslak}.md")  # çözüm dersi doldurduysa kapanış kendiliğinden bağlar
    if ders and not Path(ders).expanduser().exists() and not (ayar.kok / ders).exists():
        raise YhHata(f"ders notu yok: {ders}")
    _on_ayarla(s.yol, "durum", "kapali")
    _on_ayarla(s.yol, "kapanis", date.today().isoformat())
    if ders:
        _on_ayarla(s.yol, "ders", ders)
    m = h.maddeler.get(s.madde)
    if m is not None and m.kutu in "!?":
        acik_baska = [
            x
            for x in h.sorunlar.values()
            if x is not s and x.durum == "acik" and x.madde == m.id and engelleyen(x)
        ]
        if not acik_baska:
            _kutu(ayar, m.id, " ")
    _olay(ayar, "sorun_kapandi", sorun=s.id, id=s.madde, not_=not_ or None, ders=ders or None)
    uyarilar = _ders_uyarilari(h, s, ders)
    oneri = kalip.tekrar_onerisi(ayar, s.tur, s.baslik, s.sinif)
    if oneri:
        uyarilar.append(f"{s.id}: {oneri}")
    return uyarilar


def kapat(ayar: Ayar, sorun_id: str, not_: str = "", ders: str = "") -> str:
    return kapat_uyarili(ayar, sorun_id, not_, ders)[0]


def kapat_uyarili(ayar: Ayar, sorun_id: str, not_: str = "", ders: str = "") -> tuple[str, list[str]]:
    with olay.Kilit(ayar.durum_dizini):
        h = _yukle(ayar)
        s = h.sorunlar.get(sorun_id.upper())
        if s is None:
            raise YhHata(f"sorun yok: {sorun_id}")
        if s.durum != "acik":
            raise YhHata(f"{s.id} zaten {s.durum}")
        if s.cozum and not h.bitmis(s.cozum):
            raise YhHata(f"{s.id} çözüm maddesi bitmedi: {s.cozum}")
        return s.id, _sorun_kapat(ayar, h, s, not_, ders)
