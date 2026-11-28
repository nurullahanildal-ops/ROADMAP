"""Küçük ve yapısal yeniden planlama (TASARIM §7)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import olay
from .ayar import Ayar
from .bicim import ALAN_SATIRI_RE, BAG_ALANLARI, BITMIS, alan_yaz, bagimli_ekle, girinti_olc, kutu_degistir, not_ayristir, not_yaz
from .bilgi import klasor
from .harita import Harita
from .hata import YhHata

YAPISAL = ("iptal", "kategori", "tasi", "elle")


def bagla(ayar: Ayar, kimlik: str, bagimli: str, neden: str) -> None:
    """Küçük: bağımlılık ekler; beyin kendisi yapar, nedenini günlüğe yazar."""
    if not neden.strip():
        raise YhHata("--neden gerekli (günlüğe yazılır)")
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m, d = h.madde(kimlik), h.madde(bagimli)
        if m is d or d in h.atalar(m) or m in h.atalar(d):
            raise YhHata("madde kendine ya da soyuna bağlanamaz")
        kenar = h.kenarlar()
        gorulen, yigin = {d.id}, [d.id]
        while yigin:
            x = yigin.pop()
            if x == m.id:
                raise YhHata(f"döngü oluşurdu: {m.kod} -> {d.kod}; eklenmedi")
            for y in kenar.get(x, []):
                if y not in gorulen:
                    gorulen.add(y)
                    yigin.append(y)
        bagimli_ekle(m.alan.satirlar, m, d.id)
        not_yaz(m.alan.yol, m.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "yeniden_kucuk", id=m.id, islem="bagla", deger=d.id, neden=neden.strip())


def oncelik(ayar: Ayar, kimlik: str, deger: str, neden: str) -> None:
    if deger not in ("P0", "P1", "P2", "P3"):
        raise YhHata("öncelik P0–P3")
    if not neden.strip():
        raise YhHata("--neden gerekli (günlüğe yazılır)")
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        alan_yaz(m.alan.satirlar, m, "oncelik", deger)
        not_yaz(m.alan.yol, m.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "yeniden_kucuk", id=m.id, islem="oncelik", deger=deger, neden=neden.strip())


AYARLANABILIR = frozenset(
    {"kabul", "boyut", "efor", "oncelik", "dosyalar", "dogrulama", "kaynak", "not", "kisi", "onay", "kilometre"}
    | {"secenek", "oneri", "oturum"}
)


def secenek_ayristir(deger: str) -> list[str]:
    """`A | B | C` → 2-3 seçenek (öneri ilkte); az / çok ya da yinelenen seçenek hatadır."""
    sec = [x.strip() for x in deger.split("|") if x.strip()]
    if not 2 <= len(sec) <= 3:
        raise YhHata('secenek: 2-3 seçenek, " | " ile ayrılmış, öneri ilkte')
    if len({x.casefold() for x in sec}) != len(sec):
        raise YhHata("secenek: aynı seçenek iki kez")
    return sec


def ayarla(ayar: Ayar, kimlik: str, ad: str, deger: str, neden: str) -> None:
    """Küçük: madde alanını yazar (tek değerli alan değişir); `kisi` / `onay` kişi kararıdır, günlükte nedeniyle görünür.
    `secenek "A | B | C"` soru seçeneklerinin hepsini değiştirir, `oneri` ilk seçenek olur."""
    if ad not in AYARLANABILIR:
        raise YhHata(f"alan {' | '.join(sorted(AYARLANABILIR))}")
    if not neden.strip():
        raise YhHata("--neden gerekli (günlüğe yazılır)")
    sec = secenek_ayristir(deger) if ad == "secenek" else []
    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        if sec:
            for i in sorted(m.alan_satirlari, reverse=True):
                a = ALAN_SATIRI_RE.match(m.alan.satirlar[i])
                if a and a["ad"].lower() == "secenek":
                    del m.alan.satirlar[i]
            not_yaz(m.alan.yol, m.alan.satirlar)
            for x in sec:
                m = Harita.yukle(ayar).madde(kimlik)
                alan_yaz(m.alan.satirlar, m, "secenek", x, coklu=True)
                not_yaz(m.alan.yol, m.alan.satirlar)
            m = Harita.yukle(ayar).madde(kimlik)
            alan_yaz(m.alan.satirlar, m, "oneri", sec[0])
        else:
            alan_yaz(m.alan.satirlar, m, ad, deger)
        not_yaz(m.alan.yol, m.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "yeniden_kucuk", id=m.id, islem=f"ayarla:{ad}", deger=deger, neden=neden.strip())


def oner(ayar: Ayar, kimlik: str, islem: str, deger: str, gerekce: str, etkilenen: list[str] | None = None) -> Path:
    """Yapısal: öneri notu açar, madde [?] olur; kişi onaylarsa `yh uygula <not>`."""
    if islem not in YAPISAL:
        raise YhHata(f"--islem {' | '.join(YAPISAL)}")
    if not gerekce.strip():
        raise YhHata("--gerekce gerekli")
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        if m.kutu in BITMIS or m.kutu == "?":
            raise YhHata(f"{m.kod} [{m.kutu}]: öneri açılamaz")
        if islem == "tasi":
            h.alan_bul(deger)
        yol = klasor(ayar, "plan") / f"{m.kod}-yeniden-{date.today().isoformat()}.md"
        if yol.exists():
            raise YhHata(f"bugün için öneri var: {yol.name}")
        eski = m.alan.satirlar[m.satir : m.son_satir + 1]
        st = [
            "---",
            "tur: yeniden",
            f"dugum: {m.id}",
            f"islem: {islem}",
            f"deger: {deger}",
            "durum: oneri",
            f"onceki_kutu: '{m.kutu}'",
            f"tarih: {date.today().isoformat()}",
            "---",
            f"# {m.kod} yeniden planlama önerisi",
            "",
            "## Eski hâl",
            "",
            "```",
            *eski,
            "```",
            "",
            "## Önerilen hâl",
            "",
            f"{islem}: {deger}",
            "",
            "## Gerekçe",
            "",
            gerekce.strip(),
            "",
            "## Etkilenen maddeler",
            "",
        ]
        st += [f"- {e}" for e in (etkilenen or [])] or ["- yok"]
        not_yaz(yol, st)
        kutu_degistir(m.alan.satirlar, m, "?")
        not_yaz(m.alan.yol, m.alan.satirlar)
        mm = Harita.yukle(ayar).madde(m.id)
        alan_yaz(mm.alan.satirlar, mm, "soru", f"yapısal değişiklik onayı: [[{yol.stem}]]")
        not_yaz(mm.alan.yol, mm.alan.satirlar)
        olay.yaz(ayar.durum_dizini, "yeniden_oneri", id=m.id, islem=islem, not_=yol.name)
        return yol


def uygula(ayar: Ayar, not_adi: str) -> str:
    with olay.Kilit(ayar.durum_dizini):
        d = klasor(ayar, "plan")
        yol = d / (not_adi if not_adi.endswith(".md") else f"{not_adi}.md")
        if not yol.is_file():
            raise YhHata(f"öneri notu yok: {yol}")
        n = not_ayristir(yol)
        if n.on_str("durum") != "oneri":
            raise YhHata(f"öneri durumu {n.on_str('durum')}")
        islem, deger = n.on_str("islem"), n.on_str("deger")
        h = Harita.yukle(ayar)
        m = h.madde(n.on_str("dugum"))
        onceki = n.on_str("onceki_kutu") or " "
        if islem == "iptal":
            kutu_degistir(m.alan.satirlar, m, "-")
            not_yaz(m.alan.yol, m.alan.satirlar)
            mm = Harita.yukle(ayar).madde(m.id)
            alan_yaz(mm.alan.satirlar, mm, "iptal", f"[[{yol.stem}]]")
            not_yaz(mm.alan.yol, mm.alan.satirlar)
        else:
            kutu_degistir(m.alan.satirlar, m, onceki if onceki in " /!" else " ")
            not_yaz(m.alan.yol, m.alan.satirlar)
            if islem == "kategori":
                _on_degistir(m.alan.yol, "kategori", f'"[[{deger}]]"')
            elif islem == "tasi":
                _tasi(ayar, m.id, deger)
        _on_degistir(yol, "durum", "uygulandi")
        olay.yaz(ayar.durum_dizini, "yeniden_uygulandi", id=m.id, islem=islem, not_=yol.name)
        return f"{m.kod}: {islem} uygulandı" + (" (elle yapılacak iş notta)" if islem == "elle" else "")


def _on_degistir(yol: Path, anahtar: str, deger: str) -> None:
    n = not_ayristir(yol)
    for i in range(1, n.govde_basi - 1):
        if n.satirlar[i].split(":", 1)[0].strip() == anahtar:
            n.satirlar[i] = f"{anahtar}: {deger}"
            break
    else:
        n.satirlar.insert(n.govde_basi - 1, f"{anahtar}: {deger}")
    not_yaz(yol, n.satirlar)


def _tasi(ayar: Ayar, kimlik: str, hedef_alan: str) -> None:
    """Madde alt ağacını başka alana taşır; kimlik değişmez (`tasindi::` ile işaretlenir)."""
    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    hedef = h.alan_bul(hedef_alan)
    if hedef is m.alan:
        return
    blok = m.alan.satirlar[m.satir : m.son_satir + 1]
    taban = girinti_olc(m.girinti_ham)
    yeni = []
    for s in blok:
        ham = s.expandtabs(4)
        yeni.append(ham[taban:] if len(ham) - len(ham.lstrip()) >= taban else ham.lstrip())
    kaynak = m.alan
    del kaynak.satirlar[m.satir : m.son_satir + 1]
    not_yaz(kaynak.yol, kaynak.satirlar)
    ustler = [x for x in hedef.maddeler if x.ust is None]
    konum = ustler[-1].son_satir + 1 if ustler else len(hedef.satirlar)
    hedef.satirlar[konum:konum] = yeni
    not_yaz(hedef.yol, hedef.satirlar)
    mm = Harita.yukle(ayar).madde(kimlik)
    alan_yaz(mm.alan.satirlar, mm, "tasindi", kaynak.kod)
    not_yaz(mm.alan.yol, mm.alan.satirlar)


def _bag_hedefi(ayar: Ayar, h: Harita, ad: str, kimlik: str) -> str | None:
    """Düz kimlik için wikilink; hedef bulunamazsa None."""
    if ad == "bulundu":
        d = h.maddeler.get(kimlik.strip().lower())
        if d is None:
            return None
        return f"[[{d.alan.yol.stem}#^{d.blok or d.id}|{d.kod}]]"
    klasoru = ayar.harita / "sorunlar" if ad == "sorun" else klasor(ayar, "karar")
    if not klasoru.is_dir():
        return None
    for y in sorted(klasoru.glob("*.md")):
        if y.stem == kimlik or y.stem.startswith(kimlik + " "):
            return f"[[{y.stem}]]"
    return None


def yeniden_bagla(ayar: Ayar, uygula: bool = True) -> dict[str, int]:
    """`sorun:: / karar:: / bulundu::` düz kimliklerini wikilinke çevirir (MOT-AG-1b); var olan wikilinke dokunmaz.

    Hedefi bulunamayan değer olduğu gibi kalır (`cozulmedi`). Ayrıştırıcı iki biçimi de okur, bu yüzden güvenle tekrarlanır.
    """
    sonuc = {"cevrildi": 0, "zaten": 0, "cozulmedi": 0}
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        for n in h.notlar:
            degisti = False
            for m in n.maddeler:
                for i in m.alan_satirlari:
                    a = ALAN_SATIRI_RE.match(n.satirlar[i])
                    if not a or a["ad"].lower() not in BAG_ALANLARI:
                        continue
                    ad, deger = a["ad"].lower(), a["deger"].strip()
                    if deger.startswith("[["):
                        sonuc["zaten"] += 1
                        continue
                    hedef = _bag_hedefi(ayar, h, ad, deger)
                    if hedef is None:
                        sonuc["cozulmedi"] += 1
                        continue
                    n.satirlar[i] = f"{a['girinti']}- {ad}:: {hedef}"
                    sonuc["cevrildi"] += 1
                    degisti = True
            if degisti and uygula:
                not_yaz(n.yol, n.satirlar)
        if uygula and sonuc["cevrildi"]:
            olay.yaz(ayar.durum_dizini, "yeniden_bagla", **sonuc)
    return sonuc
