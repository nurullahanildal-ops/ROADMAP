"""Dosya yeri: tek karar noktası (TASARIM §10). Yerleşik motor (sqlite3 + hashlib) ve dış komut adaptörü."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any, Protocol

from . import olay
from .ayar import Ayar
from .hata import YhHata

KATMANLAR = ("gecici", "arastirma", "is", "cikti", "vendor", "indirme")
ONAYLI_TURLER = frozenset({"para", "fiziksel", "dis"})


def gecici_sil(yol: str | os.PathLike[str]) -> None:
    """Geçici klasörü siler, hata yükseltmez. git nesne dosyaları salt okunurdur; Windows'ta
    rmtree(ignore_errors=True) onları sessizce bırakır ve TEMP dolar."""

    def yazilabilir_yap(islev: Any, p: str, _hata: object) -> None:
        with contextlib.suppress(OSError):
            os.chmod(p, 0o700)
            islev(p)

    if sys.version_info >= (3, 12):
        shutil.rmtree(yol, onexc=yazilabilir_yap)
    else:
        shutil.rmtree(yol, onerror=yazilabilir_yap)


class DosyaMotoru(Protocol):
    kok: Path

    def yer(self, katman: str, kimlik: str, ek: str = "") -> Path: ...

    def yayinla(self, dosya: Path, kimlik: str, tur: str, ad: str = "", onay: bool = False) -> Path: ...

    def ara(self, metin: str) -> list[dict[str, Any]]: ...


ISARET = ".yh-kimlik.json"
KATALOG = "yh-katalog.sqlite"
ESKI_OKUNUR = frozenset({"gecici", "arastirma", "is", "indirme"})


def _ad(ayar: Ayar) -> str:
    return (ayar.kod or ayar.ad).lower()


def proje_kimligi(ayar: Ayar) -> str:
    """Veri alanı kimliği (R-20): `<kod>-<özet>`; özet = proje yolu + ayardaki kod / ad. `[dosya] kimlik` verilirse o."""
    acik = str(ayar.ham.get("dosya", {}).get("kimlik", "")).strip()
    if acik:
        if not re.fullmatch(r"\w[\w.-]*", acik) or ".." in acik:
            raise YhHata("[dosya] kimlik yalnız harf, rakam, `.` ve `-` olur")
        return acik
    try:
        yol = ayar.kok.resolve()
    except OSError:
        yol = ayar.kok
    ozet = hashlib.sha256(f"{os.path.normcase(str(yol))}\n{ayar.kod}\n{ayar.ad}".encode()).hexdigest()[:10]
    onek = re.sub(r"[^\w-]+", "-", _ad(ayar)).strip("-") or "proje"
    return f"{onek}-{ozet}"


def _acik_kok(ayar: Ayar) -> Path | None:
    d = ayar.ham.get("dosya", {})
    if d.get("kok"):
        p = Path(str(d["kok"]))
        return p if p.is_absolute() else ayar.kok / p
    if d.get("kok_kaynagi"):
        kaynak = ayar.kok / str(d["kok_kaynagi"])
        try:
            with kaynak.open("rb") as f:
                kok = str(tomllib.load(f).get("veri", {}).get("root", ""))
        except OSError as e:
            raise YhHata(f"veri kökü kaynağı okunamadı: {kaynak}") from e
        if kok:
            return Path(kok)
    return None


def _veri_dizini() -> Path:
    return Path.home() / ".yolharitasi" / "veri"


def veri_koku(ayar: Ayar) -> Path:
    """Ayarda kök yoksa her proje kendi klasörü: `~/.yolharitasi/veri/<kimlik>`; aynı kodlu iki proje çakışmaz (R-20)."""
    return _acik_kok(ayar) or _veri_dizini() / proje_kimligi(ayar)


def isaret_oku(klasor: Path) -> dict[str, Any]:
    try:
        veri = json.loads((klasor / ISARET).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return veri if isinstance(veri, dict) else {}


def _isaret_yaz(klasor: Path, ayar: Ayar, kimlik: str) -> None:
    if (klasor / ISARET).is_file():
        return
    klasor.mkdir(parents=True, exist_ok=True)
    veri = {"kimlik": kimlik, "kok": str(ayar.kok), "kod": ayar.kod, "ad": ayar.ad, "zaman": olay.simdi()}
    (klasor / ISARET).write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")


def eski_veri_koku(ayar: Ayar) -> Path | None:
    """Kimlikten önceki `~/.yolharitasi/veri/<kod>`: yalnız okunur. Başka kimlik işaretlemişse bu projenin değil."""
    if _acik_kok(ayar) is not None:
        return None
    eski = _veri_dizini() / (ayar.kod or ayar.ad)
    if not eski.is_dir() or eski == veri_koku(ayar):
        return None
    sahip = isaret_oku(eski).get("kimlik")
    return None if sahip and sahip != proje_kimligi(ayar) else eski


def eslesme_tablosu(ayar: Ayar) -> list[dict[str, Any]]:
    """Taşıma önerisi (eski → yeni): eski kod klasörü ve proje yolu değişmiş eski kimlik klasörleri. Yalnız okur."""
    yeni = veri_koku(ayar)
    adaylar: list[tuple[Path, str]] = []
    eski = eski_veri_koku(ayar)
    if eski is not None:
        adaylar.append((eski, "eski kod klasörü"))
    if _acik_kok(ayar) is None and _veri_dizini().is_dir():
        for k in sorted(_veri_dizini().iterdir()):
            i = isaret_oku(k)
            if k == yeni or not i or i.get("kimlik") == proje_kimligi(ayar):
                continue
            if i.get("kod") == ayar.kod and i.get("ad") == ayar.ad and i.get("kok") != str(ayar.kok):
                adaylar.append((k, f"proje yolu değişmiş: {i.get('kok')}"))
    tablo = []
    for k, neden in adaylar:
        dosyalar = [p for p in k.rglob("*") if p.is_file() and p.name not in (ISARET, KATALOG)]
        cakisan = sum(1 for p in dosyalar if (yeni / p.relative_to(k)).exists())
        tablo.append({"eski": str(k), "yeni": str(yeni), "neden": neden, "dosya": len(dosyalar), "cakisan": cakisan})
    return tablo


def tasi(ayar: Ayar, onay: bool = False) -> list[dict[str, Any]]:
    """Eşleme tablosundaki eski veriyi yeni yere KOPYALAR: silme yok, üstüne yazmaz. Kişi onayı şart."""
    if not onay:
        raise YhHata("taşıma kişiye sorulur: önce eşleme tablosu gösterilir, kişi onayıyla onay=True")
    tablo = eslesme_tablosu(ayar)
    for satir in tablo:
        kaynak, hedef = Path(satir["eski"]), Path(satir["yeni"])
        kopya = 0
        for p in sorted(kaynak.rglob("*")):
            h = hedef / p.relative_to(kaynak)
            if not p.is_file() or p.name in (ISARET, KATALOG) or h.exists():  # eski katalog yerinde okunur
                continue
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, h)
            kopya += 1
        satir["kopyalanan"] = kopya
    if tablo:
        olay.yaz(ayar.durum_dizini, "veri_tasima", satir=len(tablo), kopya=sum(s["kopyalanan"] for s in tablo))
    return tablo


class Yerlesik:
    def __init__(self, ayar: Ayar) -> None:
        self.ayar = ayar
        self.kimlik = proje_kimligi(ayar)
        self.kok = veri_koku(ayar)
        self.eski_kok = eski_veri_koku(ayar)
        self.acik = _acik_kok(ayar) is not None
        self.proje = _ad(ayar)
        if self.acik:
            # ortak kökte `10-projeler/<kod>` başka kimliğe aitse bu proje kendi kimlik klasörüne geçer (R-20)
            sahip = isaret_oku(self.kok / "10-projeler" / self.proje).get("kimlik")
            if sahip and sahip != self.kimlik:
                self.proje = self.kimlik

    def _isaretle(self) -> None:
        _isaret_yaz(self.kok / "10-projeler" / self.proje if self.acik else self.kok, self.ayar, self.kimlik)

    def yer(self, katman: str, kimlik: str, ek: str = "") -> Path:
        yol = self._yer(self.kok, katman, kimlik, ek)
        if katman == "vendor":
            return yol
        self._isaretle()
        if katman in ESKI_OKUNUR and self.eski_kok is not None and not yol.exists():
            eski = self._yer(self.eski_kok, katman, kimlik, ek)
            if eski.exists():
                return eski  # eski veri yerinde okunur; taşıma yalnız kişi onayıyla (tasi)
        return yol

    def _yer(self, kok: Path, katman: str, kimlik: str, ek: str = "") -> Path:
        if katman not in KATMANLAR:
            raise YhHata(f"katman {' | '.join(KATMANLAR)}")
        k = kimlik.strip()
        if katman == "gecici":
            return kok / "80-gecici" / k
        if katman == "arastirma":
            yol = kok / "80-gecici" / k
            if ek:
                if not re.fullmatch(r"\w[\w.-]*/\w[\w.-]*", ek) or ".." in ek:
                    raise YhHata("depo `sahip/ad` biçiminde olmalı")
                yol = yol / "depolar" / ek.replace("/", "__")
            return yol
        if katman == "is":
            return kok / "10-projeler" / self.proje / "is" / (ek or "claude") / k
        if katman == "indirme":
            # başlangıç hattının onaylı indirmeleri (MOT-BAS-1d): kalıcı, madde başına kendi boş klasörü
            return kok / "10-projeler" / self.proje / "indirilen" / k
        if katman == "vendor":
            return self.ayar.kok / str(self.ayar.ham.get("dosya", {}).get("vendor", "vendor"))
        return kok / "20-ciktilar" / (ek or "genel") / self.proje

    def _katalog(self) -> sqlite3.Connection:
        self.kok.mkdir(parents=True, exist_ok=True)
        self._isaretle()
        db = sqlite3.connect(self.kok / KATALOG)
        db.execute(
            "CREATE TABLE IF NOT EXISTS dosya (yol TEXT PRIMARY KEY, gorev TEXT, tur TEXT, katman TEXT, sha256 TEXT, zaman TEXT)"
        )
        return db

    def yayinla(self, dosya: Path, kimlik: str, tur: str, ad: str = "", onay: bool = False) -> Path:
        if tur in ONAYLI_TURLER and not onay:
            raise YhHata(f"tür `{tur}` her zaman kişiye sorulur: kişi onayıyla --onay")
        if not dosya.is_file():
            raise YhHata(f"dosya yok: {dosya}")
        klasor = self.yer("cikti", kimlik, tur)
        klasor.mkdir(parents=True, exist_ok=True)
        ad = re.sub(r"[^\w-]+", "-", ad or dosya.stem).strip("-").lower()
        n = 1
        for y in klasor.glob(f"{self.proje}_{ad}_v*"):
            m = re.search(r"_v(\d{3})", y.name)
            if m:
                n = max(n, int(m.group(1)) + 1)
        hedef = klasor / f"{self.proje}_{ad}_v{n:03d}{dosya.suffix}"
        if hedef.exists():
            raise YhHata(f"üstüne yazılmaz: {hedef}")
        shutil.copy2(dosya, hedef)
        sha = hashlib.sha256(hedef.read_bytes()).hexdigest()
        kayit = {"gorev": kimlik, "kaynak": str(dosya), "tur": tur, "sha256": sha, "zaman": olay.simdi()}
        hedef.with_name(hedef.name + ".kayit.json").write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
        with self._katalog() as db:
            db.execute(
                "INSERT OR REPLACE INTO dosya VALUES (?,?,?,?,?,?)", (str(hedef), kimlik, tur, "cikti", sha, kayit["zaman"])
            )
        db.close()
        olay.yaz(self.ayar.durum_dizini, "yayin", id=kimlik.lower(), yol=str(hedef), tur=tur)
        return hedef

    def ara(self, metin: str) -> list[dict[str, Any]]:
        sonuc: list[dict[str, Any]] = []
        gorulen: set[str] = set()
        for kok, eski in ((self.kok, False), (self.eski_kok, True)):
            if kok is None or not (kok / KATALOG).is_file():
                continue
            # eski katalog salt okunur açılır: ona yazılmaz (R-20)
            db = sqlite3.connect(f"{(kok / KATALOG).as_uri()}?mode=ro", uri=True) if eski else self._katalog()
            try:
                q = f"%{metin}%"
                satirlar = db.execute(
                    "SELECT yol, gorev, tur FROM dosya WHERE yol LIKE ? OR gorev LIKE ? ORDER BY zaman DESC LIMIT 20", (q, q)
                ).fetchall()
            finally:
                db.close()
            for y, g, t in satirlar:
                if y not in gorulen:
                    gorulen.add(y)
                    sonuc.append({"yol": y, "gorev": g, "tur": t, **({"eski": True} if eski else {})})
        return sonuc[:20]


class KomutAdaptor(Yerlesik):
    """Dış komut: `[dosya] komut = [...]` çağrılır (§10); proje kendi dosya katmanını bağlar. Yerler aynı düzen."""

    def _komut(self) -> list[str]:
        k = self.ayar.ham.get("dosya", {}).get("komut")
        if not isinstance(k, list) or not k or not all(isinstance(x, str) for x in k):
            raise YhHata('[dosya] motor = "komut" için `komut = ["python", "-m", "modül"]` gerekir')
        return list(k)

    def _cagir(self, *argv: str) -> str:
        r = subprocess.run(
            [*self._komut(), *argv],
            cwd=self.ayar.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if r.returncode != 0:
            raise YhHata(f"dosya komutu {argv[0]} başarısız: {(r.stderr or r.stdout).strip()[-300:]}")
        return r.stdout

    def yayinla(self, dosya: Path, kimlik: str, tur: str, ad: str = "", onay: bool = False) -> Path:
        if tur in ONAYLI_TURLER and not onay:
            raise YhHata(f"tür `{tur}` her zaman kişiye sorulur: kişi onayıyla --onay")
        cikti = self._cagir("yayinla", kimlik, str(dosya), "--tur", tur, "--proje", self.proje, "--ad", ad)
        olay.yaz(self.ayar.durum_dizini, "yayin", id=kimlik.lower(), tur=tur, cikti=cikti.strip()[-200:])
        yol = cikti.strip().splitlines()[-1] if cikti.strip() else ""
        return Path(yol.split()[-1]) if yol else self.yer("cikti", kimlik, tur)

    def ara(self, metin: str) -> list[dict[str, Any]]:
        try:
            veri = json.loads(self._cagir("ara", metin, "--json"))
        except (YhHata, json.JSONDecodeError):
            return []
        liste = veri if isinstance(veri, list) else veri.get("sonuc", []) if isinstance(veri, dict) else []
        return [dict(x) for x in liste if isinstance(x, dict)]


def motor(ayar: Ayar) -> DosyaMotoru:
    tur = str(ayar.ham.get("dosya", {}).get("motor", "yerlesik"))
    if tur == "komut":
        return KomutAdaptor(ayar)
    if tur != "yerlesik":
        raise YhHata(f"[dosya] motor yerlesik | komut ({tur})")
    return Yerlesik(ayar)
