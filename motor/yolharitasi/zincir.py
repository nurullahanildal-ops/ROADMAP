"""Yarım hat zincir kaydı (MOT-BAS-26a): her adım girdi, çıktı ve özetini `_durum/yarim.json`a yazar, sonraki oradan okur.

Kayıt `{"derinlik": profil, "adimlar": {kod: {girdi, cikti, ozet, imza, zaman, basla, oturum, bayat, head, yollar, bilinmeyen}}}`.
Bir adım DEĞİŞEN çıktıyla yeniden yazılırsa (imza farklı) kanonik sırada ondan sonraki kayıtlı adımlar `bayat` olur;
`siradaki` ilk eksik ya da bayat adımı verir, yani bayat adım yeniden sıraya girer. Amaç değişince mimari, boşluk ve
yeni sıra da böyle bayatlar.
`head` adım koşarken projenin HEAD sha'sı (git yoksa boş), `yollar` adımın okuduğu proje yolları (MOT-DVR-11a):
`.` bütün proje, `/` ile biten klasör, ötekiler dosya; boş liste proje dosyası okumayan adım.
HEAD ilerleyip `head..HEAD` farkındaki dosyalar adımın yollarıyla kesişirse yalnız o adım `bayat` olur ve kayda
`degisen` (kesişen dosyalar) yazılır (MOT-DVR-11b). Harita klasörü proje dosyası sayılmaz; commit'lenmemiş iş bakılmaz.
`bilinmeyen` adımın cevaplayamadığı şeyler (MOT-DVR-12a): çıktısındaki `bilinmeyen: …` satırları; yoksa alan yazılmaz.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from . import git
from .ayar import AYAR_ADI, Ayar

DOSYA = "yarim.json"
SURE_BASI = time.time()  # bu komutun başlangıcı: adımın token penceresi buradan açılır (MOT-BAS-26f)
OZET_SINIR = 400
DEGISEN_SINIR = 20  # kayda yazılan kesişen dosya sayısı
BILINMEYEN_SINIR = 20  # adım başına kayda yazılan bilinmeyen sayısı
BILINMEYEN_UZUNLUK = 160
_BILINMEYEN = re.compile(r"^[ \t]*(?:[-*][ \t]+)?[Bb]ilinmeyen:[ \t]*(\S.*)$", re.MULTILINE)
TABAN_YOK = "taban testi yok"  # amaç adımının bilinmeyeni; taban sonucu gelince düşer
ESLEME = {  # `yh yarim <eylem>` -> SIRA kodu (agac: eylem verilmezse)
    "amac": "MOT-BAS-2b",
    "agac": "MOT-BAS-2d",
    "taban": "MOT-BAS-2c",
    "mimari": "MOT-BAS-10a",
    "backend": "MOT-BAS-10b",
    "yapi": "MOT-BAS-10c",
    "bulgular": "MOT-BAS-10d",
    "bosluk": "MOT-BAS-2e",
    "topla": "MOT-BAS-36a",
    "ayikla": "MOT-BAS-2f",
    "sira": "MOT-BAS-2g",
    "tur": "MOT-BAS-26c",
}
SORGU = {  # `yh sorgula <eylem> --tur` -> SIRA kodu (MOT-BAS-26d)
    "tara": "MOT-SRG-1b",
    "paket": "MOT-SRG-1c",
    "bulgu": "MOT-BAS-26d",
    "uygula": "MOT-SRG-1e",
}
KONU_ADIM = {"sorgu": SORGU["uygula"], "arac": "MOT-BAS-26e"}  # onay turu konusu -> cevabı uygulanınca yeniden yazılan adım


AMAC_ADIMI = ESLEME["amac"]  # girdisi belge ve manifest; ötekiler (aşağıdaki hariç) bütün projeyi okur
PROJE_OKUMAYAN = (ESLEME["sira"], ESLEME["tur"])  # yalnız harita ve onay kayıtlarından çalışır


def okunan_yollar(kod: str) -> list[str]:
    """Adımın okuduğu proje yolları (köke göreli)."""
    if kod in PROJE_OKUMAYAN:
        return []
    if kod != AMAC_ADIMI:
        return ["."]
    from .amac import NOT_ADLARI, README_ADLARI

    manifest = ("pyproject.toml", "package.json", "Cargo.toml")
    return [AYAR_ADI, *README_ADLARI, *manifest, *NOT_ADLARI, "ROADMAP.md", "TODO.md", "PLAN.md", "docs/"]


def _head(ayar: Ayar) -> str:
    kok = getattr(ayar, "kod_kok", None)
    return (git._git(kok, "rev-parse", "HEAD") or "").strip() if kok else ""


def _fark(ayar: Ayar, eski: str) -> list[str] | None:
    """`eski..HEAD` arasında değişen proje dosyaları (köke göreli, harita klasörü hariç); sha bulunamıyorsa None."""
    c = git._git(ayar.kod_kok, "diff", "--name-only", "--no-renames", "--relative", "-z", eski, "HEAD")
    if c is None:
        return None
    harita = ayar.harita.relative_to(ayar.kok).as_posix() + "/" if ayar.harita.is_relative_to(ayar.kok) else ""
    return [y for y in c.split("\0") if y and not (harita not in ("", "./") and y.startswith(harita))]


def _kesisen(dosyalar: list[str], yollar: list[str]) -> list[str]:
    return [d for d in dosyalar if any(y == "." or d == y or (y.endswith("/") and d.startswith(y)) for y in yollar)]


def kod_bayatlari(ayar: Ayar) -> dict[str, list[str]]:
    """Kod değiştiği için bayat adımlar (kanonik sırada) ve kesişen dosyalar; kayda yazmaz. Daha önce işaretlenenler de
    döner. Kayıttaki sha depoda yoksa (geçmiş yeniden yazılmış) adım doğrulanamaz: bayat sayılır, dosya listesi boş."""
    adimlar = oku(ayar)["adimlar"]
    simdi = _head(ayar)
    farklar: dict[str, list[str] | None] = {}
    sonuc: dict[str, list[str]] = {}
    for k in _kodlar():
        a = adimlar.get(k)
        if a is None:
            continue
        if a.get("bayat"):
            if "degisen" in a:
                sonuc[k] = list(a["degisen"])
            continue
        eski, yollar = a.get("head"), a.get("yollar")
        if not simdi or not eski or not yollar or eski == simdi:
            continue
        if eski not in farklar:
            farklar[eski] = _fark(ayar, eski)
        dosyalar = farklar[eski]
        if dosyalar is None:
            sonuc[k] = []
        elif kesisen := _kesisen(dosyalar, yollar):
            sonuc[k] = kesisen
    return sonuc


def tazele(ayar: Ayar) -> dict[str, list[str]]:
    """`kod_bayatlari` sonucunu kayda işler. Sonraki adımlar zincirleme bayatlamaz: yeniden koşan adımın çıktısı
    değişirse `kaydet` bunu zaten yapar."""
    bayat = kod_bayatlari(ayar)
    v = oku(ayar)
    yeni = [k for k in bayat if not v["adimlar"][k].get("bayat")]
    for k in yeni:
        v["adimlar"][k].update(bayat=True, degisen=bayat[k][:DEGISEN_SINIR])
    if yeni:
        yaz(ayar, v)
    return bayat


def adim_kodu(konu: str) -> str:
    """Onay konusunun zincir adımı (yarım eylemi ya da sorgu)."""
    return ESLEME.get(konu) or KONU_ADIM.get(konu, "")


def duz_adim(eylem: str) -> bool:
    """Hat komutu bayraksız (`yh yarim <eylem>`) olan adım: düz çalışınca da kaydolur (MOT-BAS-28: mimari, backend, yapı).
    Yoksa skill'deki komut kayıt yazmaz, bitiş kartı bu adımları 'Eksik' sayar."""
    from .yarim import SIRA

    kod = ESLEME.get(eylem)
    return any(k == kod and komut.strip() == f"yh yarim {eylem}" for k, komut, _ in SIRA)


def _yol(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def oku(ayar: Ayar) -> dict[str, Any]:
    """Kayıt sözlüğü; dosya yok ya da bozuksa boş kayıt."""
    try:
        v = json.loads(_yol(ayar).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"adimlar": {}}
    if not isinstance(v, dict) or not isinstance(v.get("adimlar"), dict):
        return {"adimlar": {}}
    return v


def _kodlar() -> list[str]:
    from .yarim import SIRA

    return [k for k, _, _ in SIRA]


def _imza(cikti: str) -> str:
    return hashlib.sha1(cikti.encode("utf-8")).hexdigest()[:12]


def yaz(ayar: Ayar, v: dict[str, Any]) -> None:
    """Kaydı bütün yazar (geçici dosya + yer değiştirme)."""
    p = _yol(ayar)
    p.parent.mkdir(parents=True, exist_ok=True)
    gecici = p.with_suffix(".tmp")
    gecici.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    gecici.replace(p)


def ozet_cikar(cikti: str, kirpik: bool = False) -> str:
    """Çıktının ilk içerik satırı: markdown başlığı (`# …`) ve boş satır atlanır, `**` işareti düşer (MOT-BAS-53).
    İçerik satırı yoksa başlık metni (`#` olmadan). `kirpik`: çıktının başı kırpılmış, ilk (yarım) satır atlanır."""
    satirlar = cikti.strip().splitlines()[1 if kirpik else 0 :]
    temiz = [" ".join(x.replace("**", "").split()) for x in satirlar]
    icerik = [x for x in temiz if x and not x.startswith("#")]
    if icerik:
        return icerik[0]
    return next((x.lstrip("#").strip() for x in temiz if x.lstrip("#").strip()), "")


def bilinmeyen_cikar(cikti: str) -> list[str]:
    """Çıktıdaki `bilinmeyen: …` satırlarının metinleri (yinelenen bir kez)."""
    bulunan = (" ".join(m.split())[:BILINMEYEN_UZUNLUK] for m in _BILINMEYEN.findall(cikti))
    return list(dict.fromkeys(bulunan))[:BILINMEYEN_SINIR]


def bilinmeyenler(ayar: Ayar) -> list[tuple[str, str]]:
    """Kayıtlı bilinmeyenler `(adım kodu, metin)`, kanonik sırada; aynı metin ilk adımında bir kez. Bayat adımınki de
    kalır (adım yeniden koşunca yenilenir). Taban sonradan koştuysa "taban testi yok" artık sayılmaz."""
    from . import taban

    adimlar = oku(ayar)["adimlar"]
    taban_var = bool(taban.oku(ayar).get("sonuc"))
    sonuc: dict[str, str] = {}
    for k in _kodlar():
        for m in adimlar.get(k, {}).get("bilinmeyen", []):
            if not (taban_var and m.startswith(TABAN_YOK)):
                sonuc.setdefault(m, k)
    return [(k, m) for m, k in sonuc.items()]


def kaydet(
    ayar: Ayar, kod: str, girdi: str, cikti: str, ozet: str = "", bekliyor: bool = False, basla: float | None = None
) -> list[str]:
    """Adımı yazar. Çıktı öncekinden farklıysa sonraki kayıtlı adımlar bayatlar; bayatlayanların kodlarını döndürür.
    `bekliyor`: adımın kişi sorusu onay turuna ertelendi (MOT-BAS-26c); cevap uygulanınca yeniden yazılır, işaret düşer.
    `basla` (yoksa komutun başlangıcı) ve Claude Code oturumu da yazılır: bitiş kartı harcanan tokenı buradan ölçer.
    Onay cevabının yeniden yazdığı kayıt (`girdi` "onay turu …") projeyi yeniden okumaz: eski `head` ve bilinmeyenler
    korunur."""
    kodlar = _kodlar()
    if kod not in kodlar:
        raise ValueError(f"bilinmeyen yarım adım: {kod}")
    v = oku(ayar)
    adimlar: dict[str, Any] = v["adimlar"]
    onceki = adimlar.get(kod)
    imza = _imza(cikti)
    degisti = onceki is not None and onceki.get("imza") != imza
    bayatlayan: list[str] = []
    if degisti:
        for k in kodlar[kodlar.index(kod) + 1 :]:
            if k in adimlar and not adimlar[k].get("bayat"):
                adimlar[k]["bayat"] = True
                bayatlayan.append(k)
    cevap = girdi.startswith("onay turu") and onceki is not None and "head" in onceki
    mechul = bilinmeyen_cikar(cikti)
    if cevap and onceki:
        mechul = list(dict.fromkeys([*onceki.get("bilinmeyen", []), *mechul]))[:BILINMEYEN_SINIR]
    adimlar[kod] = {
        "girdi": girdi,
        "cikti": cikti[-OZET_SINIR * 4 :],
        "ozet": (ozet or ozet_cikar(cikti))[:OZET_SINIR],
        "imza": imza,
        "zaman": int(time.time()),
        "basla": int(SURE_BASI if basla is None else basla),
        **({"oturum": sid} if (sid := os.environ.get("CLAUDE_CODE_SESSION_ID", "")) else {}),
        "bayat": False,
        "head": onceki["head"] if cevap and onceki else _head(ayar),
        "yollar": okunan_yollar(kod),
        **({"bilinmeyen": mechul} if mechul else {}),
        **({"onay": "bekliyor"} if bekliyor else {}),
    }
    yaz(ayar, v)
    return bayatlayan


def onceki(ayar: Ayar, kod: str) -> dict[str, Any] | None:
    """`kod` adımından hemen önce kaydı olan, bayat olmayan adımın kaydı (sonraki adım girdisi); yoksa None."""
    kodlar = _kodlar()
    adimlar = oku(ayar)["adimlar"]
    for k in reversed(kodlar[: kodlar.index(kod)]):
        a = adimlar.get(k)
        if a and not a.get("bayat"):
            return {"kod": k, **a}
    return None


def profil_kodlari(v: dict[str, Any]) -> list[str]:
    """Kayıttaki derinlik profilinin (`derinlik`, MOT-DVR-13a) adımları, kanonik sırada; profil yoksa hepsi."""
    from .yarim import PROFILLER

    return list(PROFILLER.get(str(v.get("derinlik") or ""), _kodlar()))


def siradaki(ayar: Ayar) -> str | None:
    """Profilin kanonik sırasında ilk eksik ya da bayat adımın kodu; hepsi tamsa None."""
    v = oku(ayar)
    adimlar = v["adimlar"]
    for k in profil_kodlari(v):
        a = adimlar.get(k)
        if a is None or a.get("bayat"):
            return k
    return None


def onay_bekleyenler(ayar: Ayar) -> list[str]:
    """Kişi sorusu onay turunda bekleyen adımlar (kanonik sırada)."""
    adimlar = oku(ayar)["adimlar"]
    return [k for k in _kodlar() if adimlar.get(k, {}).get("onay") == "bekliyor"]


def bayatlar(ayar: Ayar) -> list[str]:
    adimlar = oku(ayar)["adimlar"]
    return [k for k in _kodlar() if adimlar.get(k, {}).get("bayat")]
