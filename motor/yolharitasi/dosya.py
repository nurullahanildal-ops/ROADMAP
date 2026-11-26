"""Dosya yeri: tek karar noktası (TASARIM §10). Yerleşik motor (sqlite3 + hashlib) ve dış komut adaptörü."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import tomllib
from pathlib import Path
from typing import Any, Protocol

from . import olay
from .ayar import Ayar
from .hata import YhHata

KATMANLAR = ("gecici", "arastirma", "is", "cikti", "vendor", "indirme")
ONAYLI_TURLER = frozenset({"para", "fiziksel", "dis"})


class DosyaMotoru(Protocol):
    kok: Path

    def yer(self, katman: str, kimlik: str, ek: str = "") -> Path: ...

    def yayinla(self, dosya: Path, kimlik: str, tur: str, ad: str = "", onay: bool = False) -> Path: ...

    def ara(self, metin: str) -> list[dict[str, Any]]: ...


def veri_koku(ayar: Ayar) -> Path:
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
    return Path.home() / ".yolharitasi" / "veri" / (ayar.kod or ayar.ad)


class Yerlesik:
    def __init__(self, ayar: Ayar) -> None:
        self.ayar = ayar
        self.kok = veri_koku(ayar)
        self.proje = (ayar.kod or ayar.ad).lower()

    def yer(self, katman: str, kimlik: str, ek: str = "") -> Path:
        if katman not in KATMANLAR:
            raise YhHata(f"katman {' | '.join(KATMANLAR)}")
        k = kimlik.strip()
        if katman == "gecici":
            return self.kok / "80-gecici" / k
        if katman == "arastirma":
            yol = self.kok / "80-gecici" / k
            if ek:
                if not re.fullmatch(r"\w[\w.-]*/\w[\w.-]*", ek) or ".." in ek:
                    raise YhHata("depo `sahip/ad` biçiminde olmalı")
                yol = yol / "depolar" / ek.replace("/", "__")
            return yol
        if katman == "is":
            return self.kok / "10-projeler" / self.proje / "is" / (ek or "claude") / k
        if katman == "indirme":
            # başlangıç hattının onaylı indirmeleri (MOT-BAS-1d): kalıcı, madde başına kendi boş klasörü
            return self.kok / "10-projeler" / self.proje / "indirilen" / k
        if katman == "vendor":
            return self.ayar.kok / str(self.ayar.ham.get("dosya", {}).get("vendor", "vendor"))
        return self.kok / "20-ciktilar" / (ek or "genel") / self.proje

    def _katalog(self) -> sqlite3.Connection:
        self.kok.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.kok / "yh-katalog.sqlite")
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
        if not (self.kok / "yh-katalog.sqlite").is_file():
            return []
        db = self._katalog()
        try:
            q = f"%{metin}%"
            satirlar = db.execute(
                "SELECT yol, gorev, tur FROM dosya WHERE yol LIKE ? OR gorev LIKE ? ORDER BY zaman DESC LIMIT 20", (q, q)
            ).fetchall()
        finally:
            db.close()
        return [{"yol": y, "gorev": g, "tur": t} for y, g, t in satirlar]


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
