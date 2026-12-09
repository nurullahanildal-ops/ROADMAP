"""EKO-CKR-1c: makine kaydı.

`yol-haritasi/eko/*.toml` içindeki `[[makine]]` kayıtlarını okur, şemayla (`sema`) doğrular ve ada göre sorgulatır.
Kayıtta yalnız makinenin rolü, işletim sistemi ve yetenekleri durur; SSH hedefi, kök yol ve port gibi makineye özel
değerler kişinin `~/.yolharitasi/makineler.toml` dosyasında kalır (`makine.py`); `birlestir` ikisini ada göre eşler.
Bozuk dosya ya da kayıt yalnız kendini düşürür, kalan kayıtlar yüklenir (istisna atılmaz, `hatalar`a yazılır).
EKO-CKR-1d: bir türün bozuk kaydı öteki türün kataloğuna sızmaz; hatalar olay günlüğüne `eko_hata` olarak düşer.
Makine adı, adres, port ya da kişisel yol sabiti yok.
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from .. import olay
from ..hata import YhHata
from ..makine import Makine
from . import sema

TUR = "makine"
OLAY = "eko_hata"
OLAY_SINIR = 20  # olay satırına giren en çok hata
K = TypeVar("K")


@dataclass(frozen=True)
class MakineKaydi:
    ad: str
    rol: str = ""
    isletim: str = ""
    yetenekler: tuple[str, ...] = ()
    aciklama: str = ""


@dataclass(frozen=True)
class MakineKatalogu:
    makineler: tuple[MakineKaydi, ...] = ()
    hatalar: tuple[str, ...] = field(default=())

    def bul(self, ad: str) -> MakineKaydi | None:
        return next((m for m in self.makineler if m.ad == ad), None)

    def yetenekliler(self, yetenek: str) -> tuple[MakineKaydi, ...]:
        return tuple(m for m in self.makineler if yetenek in m.yetenekler)


def _kayit(ham: dict[str, Any]) -> MakineKaydi:
    return MakineKaydi(
        ad=ham["ad"].strip(),
        rol=ham.get("rol", ""),
        isletim=ham.get("isletim", ""),
        yetenekler=tuple(ham.get("yetenekler", ())),
        aciklama=ham.get("aciklama", ""),
    )


def belgelerden(belgeler: Iterable[tuple[str, Any]]) -> MakineKatalogu:
    """(kaynak adı, ayrıştırılmış belge) çiftlerinden katalog; kaynak adı hata iletisinde görünür."""
    kayitlar, hatalar = _kayitlar(TUR, belgeler, _kayit)
    return MakineKatalogu(tuple(kayitlar), tuple(hatalar))


def yukle(dizin: Path) -> MakineKatalogu:
    """`dizin/*.toml` dosyalarını ad sırasıyla okur; dizin yoksa boş katalog."""
    if not dizin.is_dir():
        return MakineKatalogu()
    belgeler, okuma = _oku(dizin)
    kat = belgelerden(belgeler)
    hatalar = tuple(okuma) + kat.hatalar
    _gunluge(dizin, TUR, list(hatalar))
    return MakineKatalogu(kat.makineler, hatalar)


def _oku(dizin: Path) -> tuple[list[tuple[str, Any]], list[str]]:
    """`dizin/*.toml` → (ad, belge) listesi ve okunamayan dosyaların hataları."""
    belgeler: list[tuple[str, Any]] = []
    hatalar: list[str] = []
    for yol in sorted(dizin.glob("*.toml")):
        try:
            with yol.open("rb") as f:
                belgeler.append((yol.name, tomllib.load(f)))
        except OSError as e:  # ileti tam yolu taşır; günlüğe yalnız neden girer
            hatalar.append(f"{yol.name}: okunamadı: {e.strerror or type(e).__name__}")
        except Exception as e:  # bozuk sözdizimi, kodlama, aşırı iç içe yapı: yalnız bu dosya düşer
            hatalar.append(f"{yol.name}: okunamadı: {e}")
    return belgeler, hatalar


def _belge_hatalari(tur: str, belge: Any) -> list[str]:
    """Belge düzeyindeki hatalar ve `tur` tablosunun biçimi; başka türlerin hataları kendi modülünde kalır."""
    baska = tuple(on for t in sema.TURLER for on in (f"{t} #", f"{t}: "))
    hatalar = [h for h in sema.dogrula(belge) if not h.startswith(baska)]
    if isinstance(belge, dict) and tur in belge and not isinstance(belge[tur], list):
        hatalar.append(f"{tur}: kayıt listesi olmalı ([[{tur}]])")
    return hatalar


def _kayitlar(
    tur: str, belgeler: Iterable[tuple[str, Any]], kur: Callable[[dict[str, Any]], K]
) -> tuple[list[K], list[str]]:
    """`tur` kayıtlarını kurar; bir kayıttaki ya da belgedeki beklenmedik hata yalnız onu düşürür."""
    kayitlar: dict[str, K] = {}
    hatalar: list[str] = []
    for kaynak, belge in belgeler:
        try:
            hatalar.extend(f"{kaynak}: {h}" for h in _belge_hatalari(tur, belge))
            liste = belge.get(tur) if isinstance(belge, dict) else None
        except Exception as e:
            hatalar.append(f"{kaynak}: işlenemedi: {type(e).__name__}: {e}")
            continue
        if not isinstance(liste, list):
            continue
        for i, ham in enumerate(liste, 1):
            yer = f"{kaynak}: {tur} #{i}"
            try:
                kayit_hata = sema.kayit_dogrula(tur, ham)
                if kayit_hata:
                    hatalar.extend(f"{yer}: {h}" for h in kayit_hata)
                    continue
                kayit = kur(ham)
            except Exception as e:
                hatalar.append(f"{yer}: işlenemedi: {type(e).__name__}: {e}")
                continue
            ad = ham["ad"].strip()
            if ad in kayitlar:
                hatalar.append(f"{yer}: yinelenen ad: {ad}")
                continue
            kayitlar[ad] = kayit
    return list(kayitlar.values()), hatalar


def _gunluge(dizin: Path, modul: str, hatalar: list[str]) -> None:
    """Hataları yanındaki `_durum` olay günlüğüne `eko_hata` yazar; aynı liste yeniden yazılmaz.

    `_durum` yoksa (harita dışı klasör) yazılmaz; günlük hatası kataloğu düşürmez.
    """
    durum = dizin.parent / "_durum"
    if not durum.is_dir():
        return
    try:
        onceki = olay.oku_son(
            durum,
            lambda olaylar: next(
                (o for o in reversed(olaylar) if o.get("olay") == OLAY and o.get("modul") == modul), None
            ),
        )
        son = onceki.get("hatalar", []) if onceki else []
        if hatalar[:OLAY_SINIR] != son:  # boş liste de yazılır: düzelip yeniden bozulan kayıt görünsün
            olay.yaz(durum, OLAY, modul=modul, hatalar=hatalar[:OLAY_SINIR])
    except (OSError, ValueError, YhHata):
        pass


@dataclass(frozen=True)
class ProjeKaydi:
    ad: str
    tur: str = ""
    aciklama: str = ""
    etiketler: tuple[str, ...] = ()
    durum: str = ""
    gorunen: str = ""


@dataclass(frozen=True)
class ProjeKatalogu:
    projeler: tuple[ProjeKaydi, ...] = ()
    hatalar: tuple[str, ...] = field(default=())

    def bul(self, ad: str) -> ProjeKaydi | None:
        return next((p for p in self.projeler if p.ad == ad), None)

    def metin(self) -> str:
        """Kısa düz özet: kayıt sayısı, her proje bir satır (varsa görünen adıyla), varsa hata sayısı."""
        satirlar = [f"{len(self.projeler)} proje kaydı"]
        for p in self.projeler:
            ek = " · ".join(x for x in (p.tur, p.durum) if x)
            ad = f"{p.ad} — {p.gorunen}" if p.gorunen and p.gorunen != p.ad else p.ad
            satirlar.append(f"- {ad}" + (f" ({ek})" if ek else ""))
        if self.hatalar:
            satirlar.append(f"{len(self.hatalar)} hata")
            satirlar.extend(f"  ! {h}" for h in self.hatalar)
        return "\n".join(satirlar)


def _proje(ham: dict[str, Any]) -> ProjeKaydi:
    return ProjeKaydi(
        ad=ham["ad"].strip(),
        tur=ham.get("tur", ""),
        aciklama=ham.get("aciklama", ""),
        etiketler=tuple(ham.get("etiketler", ())),
        durum=ham.get("durum", ""),
        gorunen=ham.get("gorunen", "").strip(),
    )


def projeler(dizin: Path) -> ProjeKatalogu:
    """`dizin/*.toml` içindeki `[[proje]]` kayıtlarını okur; bozuk dosya/kayıt hataya düşer, dizin yoksa boş."""
    if not dizin.is_dir():
        return ProjeKatalogu()
    belgeler, okuma = _oku(dizin)
    kayitlar, hatalar = _kayitlar("proje", belgeler, _proje)
    _gunluge(dizin, "proje", okuma + hatalar)
    return ProjeKatalogu(tuple(kayitlar), tuple(okuma + hatalar))


_KACIS = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def _toml_metin(d: str) -> str:
    """TOML temel dizgisi: ters bölü, tırnak ve denetim karakterleri kaçışlanır."""
    out = []
    for c in d:
        if c in _KACIS:
            out.append(_KACIS[c])
        elif ord(c) < 0x20 or ord(c) == 0x7F:
            out.append(f"\\u{ord(c):04x}")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def _toml_deger(v: Any) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(_toml_metin(x) for x in v) + "]"
    return _toml_metin(v)


def proje_ekle(dizin: Path, kayit: dict[str, Any]) -> Path:
    """Proje kaydını `dizin/projeler.toml` dosyasına LF ile ekler; geçersiz kayıt / aynı ad (harf duyarsız) YhHata."""
    hata = sema.kayit_dogrula("proje", kayit)
    if hata:
        raise YhHata("geçersiz proje kaydı: " + "; ".join(hata))
    ad = kayit["ad"].strip()
    if not ad:
        raise YhHata("geçersiz proje kaydı: ad boş")
    for p in projeler(dizin).projeler:
        if p.ad.casefold() == ad.casefold():
            raise YhHata(f"proje zaten kayıtlı: {p.ad}")
    yol = dizin / "projeler.toml"
    try:
        onceki = yol.read_bytes().decode("utf-8").replace("\r\n", "\n") if yol.is_file() else ""
    except (OSError, UnicodeDecodeError) as e:
        raise YhHata(f"proje kaydı yazılamadı: {yol.name} okunamadı ({type(e).__name__})") from e
    if not onceki.strip():
        onceki = f"bicim = {sema.BICIM}\n"
    elif not onceki.endswith("\n"):
        onceki += "\n"
    satirlar = ["", "[[proje]]", f"ad = {_toml_metin(ad)}"]
    for alan in ("tur", "aciklama", "etiketler", "durum"):
        if alan in kayit:
            satirlar.append(f"{alan} = {_toml_deger(kayit[alan])}")
    yeni = onceki + "\n".join(satirlar) + "\n"
    try:
        tomllib.loads(yeni)
    except tomllib.TOMLDecodeError as e:
        raise YhHata(f"proje kaydı yazılamadı: {e}") from e
    dizin.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(yeni.encode("utf-8"))
    return yol


def birlestir(kat: MakineKatalogu, yerel: Iterable[Makine]) -> tuple[tuple[MakineKaydi, Makine | None], ...]:
    """Her katalog kaydını, aynı adlı yerel makine ayarıyla eşler (yoksa None: bu makinede tanımsız)."""
    ada = {m.ad: m for m in yerel}
    return tuple((k, ada.get(k.ad)) for k in kat.makineler)
