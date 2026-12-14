"""Tasarım dili sürümü + madde bağı (F-0032, MOT-BAS-44a).

Sürüm, tasarım dilinin içeriğinden çıkar: `tokens.json` (yh üretim tarihi hariç, anahtar sıralı) + `theme.css` (yh imza
yorumu hariç) SHA-256'nın ilk 12 hanesi. Aynı içerik aynı sürümü verir; yeniden üretim tarih değişse de sürümü değiştirmez.
`.yolharitasi.toml` `[tasarim]` bölümüne `brandkit = "<yol>"` ve `surum = "<sürüm>"` yazılır (üretim ya da doğrulama geçince).
Arayüz maddeleri `brandkit:: <sürüm>` alanıyla bu sürüme bağlanır: hangi tasarım diliyle yapıldıkları görünür (44b bunu
karşılaştırıp gözden geçir maddesi açar).

Gözden geçir (MOT-BAS-44b): üretim ya da doğrulama sonunda `brandkit::` değeri ayardaki sürümden farklı her madde için (iptal
olanlar hariç) aynı alana `Gözden geçir: <başlık>` maddesi açılır; `bulundu::` eski maddeye, `brandkit_gozden::` yeni sürüme
bakar. Aynı madde + sürüm için açık ya da kapalı bir gözden geçir maddesi varsa yenisi açılmaz. Bakıldıktan sonra eski madde
`yh hat kararlar bagla <ID>` ile yeni sürüme bağlanır.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .ayar import Ayar
from .hata import YhHata

SURUM_DOSYALARI = ("tokens.json", "theme.css")
ALAN = "brandkit"
GOZDEN = "brandkit_gozden"
GOZDEN_SADE = "Tasarım dili değişti; bu arayüz işi yeni renk ve yazıyla yeniden bakılır."


def surum_hesapla(dizin: Path) -> str:
    """Tasarım dilinin içerik sürümü (12 hane). Dosya yoksa hata."""
    from .brandkit import IMZA

    ozet = hashlib.sha256()
    bulunan = 0
    for ad in SURUM_DOSYALARI:
        p = dizin / ad
        if not p.is_file():
            continue
        bulunan += 1
        metin = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        if ad == "tokens.json":
            try:
                veri = json.loads(metin)
            except json.JSONDecodeError:
                pass
            else:
                yh = veri.get("$extensions", {}).get("yh") if isinstance(veri, dict) else None
                if isinstance(yh, dict):
                    yh.pop("tarih", None)
                metin = json.dumps(veri, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        else:
            metin = "\n".join(s.rstrip() for s in metin.split("\n") if f"/* {IMZA}:" not in s).strip()
        ozet.update(f"{ad}\0{metin}\0".encode())
    if not bulunan:
        raise YhHata(f"sürüm çıkmaz: {dizin} içinde {' / '.join(SURUM_DOSYALARI)} yok")
    return ozet.hexdigest()[:12]


def ayarli(ayar: Ayar) -> tuple[str, str]:
    """`[tasarim]` bölümündeki (yol, sürüm); yoksa boş."""
    t = ayar.ham.get("tasarim", {})
    return str(t.get("brandkit", "") or ""), str(t.get("surum", "") or "")


def ayar_yaz(ayar: Ayar, dizin: Path) -> tuple[str, str]:
    """`[tasarim] brandkit` + `surum` yazar. Dönüş (yeni sürüm, eski sürüm; eski yoksa boş)."""
    from .hat import _toml_bolum_yaz

    kok = ayar.kok.resolve()
    dizin = dizin.resolve()
    if not dizin.is_relative_to(kok):
        raise YhHata(f"tasarım dili proje dışında: {dizin}")
    surum = surum_hesapla(dizin)
    eski_yol, eski = ayarli(ayar)
    goreli = dizin.relative_to(kok).as_posix() or "."
    if (eski_yol, eski) != (goreli, surum):
        _toml_bolum_yaz(ayar, "tasarim", {"brandkit": goreli, "surum": surum})
        from . import olay

        olay.yaz(ayar.durum_dizini, "brandkit_surum", yol=goreli, surum=surum, eski=eski)
    return surum, eski


def gozden_gecir(ayar: Ayar, surum: str) -> list[str]:
    """Eski sürüme bağlı maddelere gözden geçir maddesi açar; açılanların kimlikleri. Varsa yinelemez."""
    from . import islem, olay
    from .harita import Harita

    h = Harita.yukle(ayar)
    var = {
        ((m.deger("bulundu") or "").strip().lower(), (m.deger(GOZDEN) or "").strip())
        for m in h.maddeler.values()
        if m.deger(GOZDEN)
    }
    eskiler = [
        m
        for m in h.maddeler.values()
        if (b := (m.deger(ALAN) or "").strip()) and b != surum and m.kutu != "-" and (m.id, surum) not in var
    ]
    acilan: list[str] = []
    for m in eskiler:
        baslik = f"Gözden geçir: {m.baslik} (tasarım dili {m.deger(ALAN)} → {surum})"
        alanlar = {"sade": GOZDEN_SADE, GOZDEN: surum}
        acilan.append(islem.ekle(ayar, m.alan.kod, baslik, bulundu=m.id, alanlar=alanlar).split()[0])
    if acilan:
        olay.yaz(ayar.durum_dizini, "brandkit_gozden", surum=surum, madde=",".join(m.id for m in eskiler))
    return acilan


def surum_satiri(surum: str, eski: str, acilan: list[str] | None = None) -> str:
    if acilan:
        return (
            f"  sürüm: {eski or '?'} → {surum} · eski sürüme bağlı {len(acilan)} arayüz maddesi için gözden geçir açıldı: "
            + ", ".join(acilan)
            + " (bakınca: yh hat kararlar bagla <ID>)"
        )
    if eski and eski != surum:
        return f"  sürüm: {eski} → {surum} ([tasarim] güncellendi) · eski sürüme bağlı arayüz maddesi yok"
    if eski == surum:
        return f"  sürüm: {surum} (değişmedi)"
    return f"  sürüm: {surum} ([tasarim] brandkit + surum yazıldı) · arayüz maddelerini bağla: yh hat kararlar bagla <ID>…"


def bagla(ayar: Ayar, kimlikler: list[str]) -> str:
    """Maddelere `brandkit:: <sürüm>` yazar (tek değerli: varsa güncellenir). `[tasarim] surum` yoksa hata."""
    from . import olay
    from .bicim import alan_yaz, not_yaz
    from .harita import Harita

    if not kimlikler:
        raise YhHata("madde ver: yh hat kararlar bagla <ID> [<ID> …]")
    yol, surum = ayarli(ayar)
    if not surum:
        raise YhHata("[tasarim] surum yok: önce yh hat kararlar brandkit … ya da yh hat kararlar dogrula")
    satirlar: list[str] = []
    for kimlik in kimlikler:
        with olay.harita_kilidi(ayar.durum_dizini):  # P02: kilitten sonra okunur
            m = Harita.yukle(ayar).madde(kimlik)  # her yazımdan sonra yeniden: satır numaraları kayar
            onceki = m.deger(ALAN)
            alan_yaz(m.alan.satirlar, m, ALAN, surum)
            not_yaz(m.alan.yol, m.alan.satirlar)
        durum = "zaten bağlı" if onceki == surum else (f"{onceki} → {surum}" if onceki else "bağlandı")
        satirlar.append(f"  {m.kod} {durum}")
    from . import olay

    olay.yaz(ayar.durum_dizini, "brandkit_bagla", surum=surum, madde=",".join(k.strip().lower() for k in kimlikler))
    return "\n".join([f"brandkit {yol} sürüm {surum}: {len(kimlikler)} madde", *satirlar])
