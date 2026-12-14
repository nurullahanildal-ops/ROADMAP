"""Hafıza etiketi (P12): `yol-haritasi/hafiza` notlarında her içerik satırı kaynağını söyler.

- `[soylendi]`: kişi söyledi ya da onayladı. Kural okuyucular (`katman.ders_baglari`, `hazirla`) yalnız bunları kural sayar.
- `[tahmin]`: çıkarım; satır sonunda `(kanıt: …; tarih: YYYY-AA-GG)`. Kural sayılmaz, kişi `yh hafiza onayla` ile
  `[soylendi]` yapar (yalnız gerçek terminalde "evet" yazarak; işçi oturumu reddedilir, P09 düzeni).

İçerik satırı: boş olmayan, başlık (`#`), ön bilgi, kod bloğu ve `- Tarih:` üst bilgisi dışındaki satır. Hiç etiket taşımayan
eski not geçiş yapılana kadar eskisi gibi okunur (bütün satırları kural); `yh hafiza gecis` bu satırları tek seferde
`[soylendi]` yapar, özgün notları yedekler, `yh hafiza gecis --geri` geri alır. Etiketli notta etiketsiz satır kural değildir.

`yh hafiza ekle --tahmin "<metin>" --kanit "<kanıt>"` satırı `hafiza/tahminler.md`'ye `H-NNNN` kimliğiyle ekler.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from collections.abc import Callable, Iterator
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

SOYLENDI, TAHMIN = "soylendi", "tahmin"
TAHMIN_DOSYASI = "tahminler.md"
ATLA = {"00_INDEX.md", "MEMORY.md"}
GECIS_KAYDI = "hafiza_gecis.json"
_ETIKET = re.compile(r"^(?P<on>\s*(?:[-*+]\s+|\d+\.\s+)?)\[(?P<tur>soylendi|tahmin)\]\s*")
_KIMLIK = re.compile(r"\s\^h-(\d{4,})\s*$")
_ONAY_RE = re.compile(r"^(?P<dosya>.+?):(?P<satir>\d+)$")


def dizin(ayar: Ayar) -> Path:
    kok = ayar.baglayici("hafiza")
    if kok is None:
        raise YhHata('`.yolharitasi.toml` içinde [baglayicilar] hafiza = "yol-haritasi/hafiza" yok')
    return kok


def etiket(satir: str) -> str | None:
    m = _ETIKET.match(satir)
    return m.group("tur") if m else None


def _icerik_isaretleri(satirlar: list[str]) -> Iterator[tuple[int, bool]]:
    """(satır no, içerik mi) her satır için; ön bilgi ve kod bloğu içerik değildir."""
    on_bilgi = bool(satirlar) and satirlar[0].strip() == "---"
    kod = False
    for i, s in enumerate(satirlar):
        t = s.strip()
        if on_bilgi:
            if i > 0 and t == "---":
                on_bilgi = False
            yield i, False
            continue
        if t.startswith("```"):
            kod = not kod
            yield i, False
            continue
        yield i, bool(t) and not kod and not t.startswith("#") and not re.match(r"^[-*]\s+Tarih:\s", t)


def etiketli_mi(metin: str) -> bool:
    return any(etiket(s) for s in metin.splitlines())


def kural_metni(metin: str) -> str:
    """Kural okuyucunun göreceği metin. Etiketli notta yalnız `[soylendi]` içerik satırları (etiketi atılmış) ve başlıklar
    kalır; `[tahmin]` ve etiketsiz satırlar düşer. Hiç etiketi olmayan eski not olduğu gibi döner (geçiş öncesi)."""
    satirlar = metin.splitlines()
    if not etiketli_mi(metin):
        return metin
    kalan: list[str] = []
    for i, icerik in _icerik_isaretleri(satirlar):
        s = satirlar[i]
        if not icerik:
            if s.strip().startswith("#") or not s.strip():
                kalan.append(s)
            continue
        m = _ETIKET.match(s)
        if m and m.group("tur") == SOYLENDI:
            kalan.append(m.group("on") + s[m.end():])
    return "\n".join(kalan) + ("\n" if metin.endswith("\n") else "")


_EKLER = re.compile(r"(?:\s*\((?:kanıt: [^()]*|onay: \d{4}-\d{2}-\d{2})\))+\s*$")


def sade(satir: str) -> tuple[str, str | None]:
    """Gösterim için: etiketi, kanıt / onay ekini ve `^h-` kimliğini atılmış metin ve etiket (yoksa None)."""
    tur = etiket(satir)
    m = _ETIKET.match(satir)
    govde = satir[m.end():] if m else satir.strip()
    govde = _KIMLIK.sub("", govde)
    return _EKLER.sub("", govde).strip(), tur


def tahmin_satiri(metin: str, kanit: str, gun: str = "") -> str:
    m, k = " ".join(metin.split()), " ".join(kanit.split())
    if not m:
        raise YhHata("hafıza: tahmin metni boş")
    if not k:
        raise YhHata("hafıza: tahmin kanıtsız yazılmaz (--kanit)")
    return f"[tahmin] {m} (kanıt: {k}; tarih: {gun or date.today().isoformat()})"


def _notlar(ayar: Ayar) -> list[Path]:
    kok = dizin(ayar)
    return sorted(p for p in kok.glob("*.md") if p.name not in ATLA) if kok.is_dir() else []


def ekle(ayar: Ayar, metin: str, kanit: str) -> str:
    """`[tahmin]` satırını `tahminler.md`'ye ekler; kimliği (`H-NNNN`) döner."""
    from . import olay
    from .bicim import not_yaz

    satir = tahmin_satiri(metin, kanit)
    yol = dizin(ayar) / TAHMIN_DOSYASI
    eski = yol.read_text(encoding="utf-8").splitlines() if yol.is_file() else ["# Tahminler", "",
                                                                             "Kural sayılmaz; `yh hafiza onayla H-NNNN`.", ""]
    no = max((int(m.group(1)) for s in eski if (m := _KIMLIK.search(s))), default=0) + 1
    kimlik = f"H-{no:04d}"
    not_yaz(yol, [*eski, f"- {satir} ^h-{no:04d}"])
    olay.yaz(ayar.durum_dizini, "hafiza_tahmin", kimlik=kimlik)
    return kimlik


def tahminler(ayar: Ayar) -> list[dict[str, Any]]:
    """Bütün `[tahmin]` satırları: kimlik (`H-…` ya da `<dosya>:<satır>`), dosya, satır no, metin."""
    sonuc = []
    for p in _notlar(ayar):
        for i, s in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if etiket(s) == TAHMIN:
                m = _KIMLIK.search(s)
                kimlik = f"H-{m.group(1)}" if m else f"{p.name}:{i}"
                sonuc.append({"kimlik": kimlik, "dosya": p.name, "satir": i, "metin": s.strip()})
    return sonuc


def _bul(ayar: Ayar, ref: str) -> tuple[Path, int]:
    ref = ref.strip()
    if re.fullmatch(r"[Hh]-\d{4,}", ref):
        for t in tahminler(ayar):
            if t["kimlik"].upper() == ref.upper():
                return dizin(ayar) / t["dosya"], t["satir"]
        raise YhHata(f"hafıza: {ref} yok ya da zaten onaylı")
    if m := _ONAY_RE.match(ref):
        yol = dizin(ayar) / m.group("dosya")
        if yol.parent.resolve() != dizin(ayar).resolve() or not yol.is_file():
            raise YhHata(f"hafıza: not yok: {m.group('dosya')}")
        return yol, int(m.group("satir"))
    raise YhHata("hafıza: satır `H-NNNN` ya da `<not adı>.md:<satır no>` olmalı")


def _etkilesimli() -> bool:
    return sys.stdin is not None and sys.stdin.isatty()


def onayla(
    ayar: Ayar, ref: str, sor: Callable[[str], str] = input, etkilesimli: Callable[[], bool] = _etkilesimli
) -> str:
    """Tahmini `[soylendi]` yapar: işçi oturumu ve etkileşimsiz çağrı reddedilir, kişi "evet" yazmalı."""
    from . import olay
    from .bicim import not_yaz

    if os.environ.get("YH_KOS_SURUCU"):
        raise YhHata("hafıza onayı işçi oturumunda verilmez; kişi kendi terminalinde `yh hafiza onayla` çalıştırır")
    yol, no = _bul(ayar, ref)
    satirlar = yol.read_text(encoding="utf-8").splitlines()
    if not 1 <= no <= len(satirlar) or etiket(satirlar[no - 1]) != TAHMIN:
        raise YhHata(f"hafıza: {ref} bir [tahmin] satırı değil")
    if not etkilesimli():
        raise YhHata("hafıza onayı yalnız etkileşimli terminalde verilir (kişi \"evet\" yazar)")
    s = satirlar[no - 1]
    if sor(f"Bu tahmin kural olsun mu?\n  {s.strip()}\nOnaylamak için evet yaz: ").strip().lower() != "evet":
        return "onaylanmadı"
    m = _ETIKET.match(s)
    assert m is not None
    satirlar[no - 1] = f"{m.group('on')}[soylendi] {s[m.end():].rstrip()} (onay: {date.today().isoformat()})"
    not_yaz(yol, satirlar)
    olay.yaz(ayar.durum_dizini, "hafiza_onay", dosya=yol.name, satir=no)
    return f"onaylandı: {yol.name}:{no} artık [soylendi]"


# --- tek seferlik geçiş --------------------------------------------------------------------------------------------------


def _gecis_dizini(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "hafiza_gecis"


def gecis(ayar: Ayar, simdi: datetime | None = None) -> str:
    """Etiketsiz notların içerik satırlarını `[soylendi]` yapar. Özgün notlar `_durum/hafiza_gecis/<zaman>/`'a yedeklenir;
    geçiş kaydı varsa ikinci kez yapılmaz (önce `--geri`)."""
    from . import olay
    from .bicim import not_yaz

    kayit_yolu = ayar.durum_dizini / GECIS_KAYDI
    if kayit_yolu.is_file():
        raise YhHata("hafıza geçişi zaten yapıldı; geri almak için: yh hafiza gecis --geri")
    zaman = (simdi or datetime.now()).strftime("%Y%m%d-%H%M%S")
    yedek = _gecis_dizini(ayar) / zaman
    degisen: dict[str, str] = {}
    satir_sayisi = 0
    for p in _notlar(ayar):
        metin = p.read_text(encoding="utf-8")
        if etiketli_mi(metin):
            continue
        satirlar = metin.splitlines()
        yeni = list(satirlar)
        n = 0
        for i, icerik in _icerik_isaretleri(satirlar):
            if icerik:
                m = re.match(r"^(\s*(?:[-*+]\s+|\d+\.\s+)?)", satirlar[i])
                on = m.group(1) if m else ""
                yeni[i] = f"{on}[soylendi] {satirlar[i][len(on):]}"
                n += 1
        if not n:
            continue
        yedek.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, yedek / p.name)
        not_yaz(p, yeni)
        degisen[p.name] = p.read_text(encoding="utf-8")
        satir_sayisi += n
    kayit = {"zaman": zaman, "yedek": str(yedek), "notlar": {ad: len(m) for ad, m in degisen.items()}}
    kayit_yolu.parent.mkdir(parents=True, exist_ok=True)
    kayit_yolu.write_text(json.dumps(kayit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    olay.yaz(ayar.durum_dizini, "hafiza_gecis", notlar=len(degisen), satir=satir_sayisi)
    return f"hafıza geçişi: {len(degisen)} not, {satir_sayisi} satır [soylendi] oldu · geri almak için: yh hafiza gecis --geri"


def geri_al(ayar: Ayar) -> str:
    """Geçişi geri alır: yedekteki özgün notlar yerine konur. Geçişten sonra elle değişmiş not üstüne yazılmaz, bildirilir."""
    from . import olay

    kayit_yolu = ayar.durum_dizini / GECIS_KAYDI
    try:
        kayit = json.loads(kayit_yolu.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise YhHata("geri alınacak hafıza geçişi yok") from e
    yedek = Path(kayit["yedek"])
    donen, atlanan = 0, []
    for ad, boyut in kayit.get("notlar", {}).items():
        hedef, kaynak = dizin(ayar) / ad, yedek / ad
        if not kaynak.is_file():
            atlanan.append(f"{ad} (yedek yok)")
            continue
        if hedef.is_file() and len(hedef.read_text(encoding="utf-8")) != boyut:
            atlanan.append(f"{ad} (geçişten sonra değişmiş)")
            continue
        shutil.copy2(kaynak, hedef)
        donen += 1
    kayit_yolu.unlink()
    olay.yaz(ayar.durum_dizini, "hafiza_gecis_geri", not_=donen, atlanan=len(atlanan))
    return f"hafıza geçişi geri alındı: {donen} not" + (f" · dokunulmadı: {', '.join(atlanan)}" if atlanan else "")


def liste_metni(ayar: Ayar) -> str:
    t = tahminler(ayar)
    if not t:
        return "hafıza: onay bekleyen tahmin yok"
    return "\n".join([f"hafıza: {len(t)} tahmin (kural sayılmaz; yh hafiza onayla <kimlik>)",
                      *(f"  {x['kimlik']} · {x['metin'][:160]}" for x in t)])
