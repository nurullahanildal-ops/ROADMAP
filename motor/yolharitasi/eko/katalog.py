"""EKO-CKR-1c: makine kaydı.

`yol-haritasi/eko/*.toml` içindeki `[[makine]]` kayıtlarını okur, şemayla (`sema`) doğrular ve ada göre sorgulatır.
Kayıtta yalnız makinenin rolü, işletim sistemi ve yetenekleri durur; SSH hedefi, kök yol ve port gibi makineye özel
değerler kişinin `~/.yolharitasi/makineler.toml` dosyasında kalır (`makine.py`); `birlestir` ikisini ada göre eşler.
Bozuk dosya ya da kayıt yalnız kendini düşürür, kalan kayıtlar yüklenir (istisna atılmaz, `hatalar`a yazılır).
Makine adı, adres, port ya da kişisel yol sabiti yok.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hata import YhHata
from ..makine import Makine
from . import sema

TUR = "makine"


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
    kayitlar: dict[str, MakineKaydi] = {}
    hatalar: list[str] = []
    for kaynak, belge in belgeler:
        ust = [h for h in sema.dogrula(belge) if not h.startswith(("makine #", "makine:"))]
        hatalar.extend(f"{kaynak}: {h}" for h in ust)
        liste = belge.get(TUR) if isinstance(belge, dict) else None
        if not isinstance(liste, list):
            continue
        for i, ham in enumerate(liste, 1):
            kayit_hata = sema.kayit_dogrula(TUR, ham)
            if kayit_hata:
                hatalar.extend(f"{kaynak}: makine #{i}: {h}" for h in kayit_hata)
                continue
            kayit = _kayit(ham)
            if kayit.ad in kayitlar:
                hatalar.append(f"{kaynak}: makine #{i}: yinelenen ad: {kayit.ad}")
                continue
            kayitlar[kayit.ad] = kayit
    return MakineKatalogu(tuple(kayitlar.values()), tuple(hatalar))


def yukle(dizin: Path) -> MakineKatalogu:
    """`dizin/*.toml` dosyalarını ad sırasıyla okur; dizin yoksa boş katalog."""
    if not dizin.is_dir():
        return MakineKatalogu()
    belgeler: list[tuple[str, Any]] = []
    hatalar: list[str] = []
    for yol in sorted(dizin.glob("*.toml")):
        try:
            with yol.open("rb") as f:
                belgeler.append((yol.name, tomllib.load(f)))
        except (OSError, tomllib.TOMLDecodeError) as e:
            hatalar.append(f"{yol.name}: okunamadı: {e}")
    kat = belgelerden(belgeler)
    return MakineKatalogu(kat.makineler, tuple(hatalar) + kat.hatalar)


@dataclass(frozen=True)
class ProjeKaydi:
    ad: str
    tur: str = ""
    aciklama: str = ""
    etiketler: tuple[str, ...] = ()
    durum: str = ""


@dataclass(frozen=True)
class ProjeKatalogu:
    projeler: tuple[ProjeKaydi, ...] = ()
    hatalar: tuple[str, ...] = field(default=())

    def bul(self, ad: str) -> ProjeKaydi | None:
        return next((p for p in self.projeler if p.ad == ad), None)

    def metin(self) -> str:
        """Kısa düz özet: kayıt sayısı, her proje bir satır, varsa hata sayısı."""
        satirlar = [f"{len(self.projeler)} proje kaydı"]
        for p in self.projeler:
            ek = " · ".join(x for x in (p.tur, p.durum) if x)
            satirlar.append(f"- {p.ad}" + (f" ({ek})" if ek else ""))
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
    )


def projeler(dizin: Path) -> ProjeKatalogu:
    """`dizin/*.toml` içindeki `[[proje]]` kayıtlarını okur; bozuk dosya/kayıt hataya düşer, dizin yoksa boş."""
    if not dizin.is_dir():
        return ProjeKatalogu()
    kayitlar: dict[str, ProjeKaydi] = {}
    hatalar: list[str] = []
    for yol in sorted(dizin.glob("*.toml")):
        try:
            with yol.open("rb") as f:
                belge = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            hatalar.append(f"{yol.name}: okunamadı: {e}")
            continue
        hatalar.extend(f"{yol.name}: {h}" for h in sema.dogrula(belge) if not h.startswith(("proje #", "proje:")))
        liste = belge.get("proje") if isinstance(belge, dict) else None
        if not isinstance(liste, list):
            continue
        for i, ham in enumerate(liste, 1):
            kayit_hata = sema.kayit_dogrula("proje", ham)
            if kayit_hata:
                hatalar.extend(f"{yol.name}: proje #{i}: {h}" for h in kayit_hata)
                continue
            kayit = _proje(ham)
            if kayit.ad in kayitlar:
                hatalar.append(f"{yol.name}: proje #{i}: yinelenen ad: {kayit.ad}")
                continue
            kayitlar[kayit.ad] = kayit
    return ProjeKatalogu(tuple(kayitlar.values()), tuple(hatalar))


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
    onceki = yol.read_bytes().decode("utf-8").replace("\r\n", "\n") if yol.is_file() else ""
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
