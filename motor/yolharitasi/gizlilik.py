"""Gizlilik denetimi (YAY-HER-1d, §22.6): yayın paketinde kişiye ait bilgi kalmasın.

Paket = otomasyon dosyaları (`PAKET`); kasa (`yol-haritasi/`) ve tasarım belgesi dışarıda. Denetim dört şeye bakar:

- e-posta adresi (yalnız `noreply@…` ve `example.*` geçer);
- kişisel ev yolu (`C:\\Users\\<ad>`, `/home/<ad>`, `/Users/<ad>`; yer tutucu adlar geçer);
- bu makineden okunan terimler: git `user.name` / `user.email`, ev dizini, projenin durduğu klasör, yer imlerindeki diğer
  projelerin adları, `~/.yolharitasi/gizlilik.txt` (kişinin elle eklediği terimler, satır başına bir tane);
- terim listesi dosyada durmaz: bu modül ve testi de pakettedir, adları kendisi taşımaz.

Test (`tests/test_gizlilik.py`) gerçek pakette 0 bulgu ister; yayından önce test takımıyla birlikte çalışır. Elle: `yh gizlilik`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

PAKET: tuple[str, ...] = (
    ".claude-plugin/",
    ".claude/agents/",
    ".gitattributes",
    ".gitignore",
    "CLAUDE.md",
    "LICENSE",
    "README.md",
    "README.en.md",
    "baglayicilar/",
    "commands/",
    "docs/YAYIN-METNI.md",
    "eklenti/",
    "harita/",
    "hooks/",
    "kur.py",
    "kur_kullanici.py",
    "motor/",
    "pyproject.toml",
    "sablonlar/",
    "skills/",
    "tests/",
    "yh.py",
)

EPOSTA = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EV_YOLU = re.compile(
    r"(?:\b[A-Za-z]:[\\/]{1,2}(?i:Users|Documents and Settings)[\\/]{1,2}|(?<![\w.])/(?:home|Users)/)"
    r"([^\\/\s\"'`<>{}()$%*…]+)"
)
YER_TUTUCU = frozenset(
    {"public", "default", "all users", "ad", "kisi", "kişi", "kullanici", "kullanıcı", "username", "name", "you", "x"}
)
EN_KISA = 4


@dataclass(frozen=True)
class Bulgu:
    dosya: str
    satir: int
    tur: str
    parca: str

    def metin(self) -> str:
        return f"{self.dosya}:{self.satir} [{self.tur}] {self.parca[:80]}"


def _git(kok: Path, *argv: str) -> str | None:
    if shutil.which("git") is None:
        return None
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.stdout if r.returncode == 0 else None


def paket_dosyalari(kok: Path) -> list[str]:
    """Pakete girecek dosyalar: izlenen + henüz eklenmemiş (yoksayılmayan) dosyalar, `PAKET` süzgecinden."""
    cikti = _git(kok, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if cikti is None:
        adlar = [p.relative_to(kok).as_posix() for p in kok.rglob("*") if p.is_file()]
    else:
        adlar = [a for a in cikti.split("\0") if a]
    return sorted({a for a in adlar if _pakette(a) and (kok / a).is_file()})


def _pakette(ad: str) -> bool:
    if "__pycache__/" in ad or ad.endswith(".pyc"):
        return False
    return any(ad == p or (p.endswith("/") and ad.startswith(p)) for p in PAKET)


def _ev_dizinleri() -> list[Path]:
    dizinler = [Path.home() / ".yolharitasi"]
    ev = os.environ.get("YH_EV")
    if ev:
        dizinler.append(Path(ev))
    return dizinler


def _yol_bicimleri(p: Path) -> set[str]:
    s = str(p)
    return {s, s.replace("\\", "/"), s.replace("\\", "\\\\")}


def terimler(kok: Path, ek: tuple[str, ...] = ()) -> set[str]:
    """Bu makineden okunan, pakette geçmemesi gereken terimler (küçük harf)."""
    kok = kok.resolve()
    t: set[str] = set(ek)
    for anahtar in ("user.name", "user.email"):
        d = (_git(kok, "config", "--get", anahtar) or "").strip()
        if d:
            t.add(d)
            t.add(d.split("@")[0])
            t.update(d.split())
    ev = Path.home()
    if len(ev.parts) > 1:
        t.update(_yol_bicimleri(ev))
    ust = kok.parent
    if len(ust.parts) > 1 and ust != ev:
        t.update(_yol_bicimleri(ust))
    kendi = {kok.name.lower()}
    for dizin in _ev_dizinleri():
        yerimi = dizin / "yerimleri.jsonl"
        if yerimi.is_file():
            for s in yerimi.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    k = json.loads(s)
                except ValueError:
                    continue
                if not isinstance(k, dict):
                    continue
                for ad in (str(k.get("proje") or ""), Path(str(k.get("kok") or "")).name):
                    if ad and not ad.lower().startswith("tmp"):
                        t.add(ad)
                if k.get("kok") and Path(str(k["kok"])).resolve() == kok:
                    kendi.add(str(k.get("proje") or "").lower())
        elle = dizin / "gizlilik.txt"
        if elle.is_file():
            for s in elle.read_text(encoding="utf-8", errors="replace").splitlines():
                s = s.strip()
                if s and not s.startswith("#"):
                    t.add(s)
    return {x.lower() for x in t if len(x) >= EN_KISA and x.lower() not in kendi}


def _ev_adi() -> str:
    return Path.home().name


def satir_denetle(satir: str, terim: set[str], ev_adi: str) -> list[tuple[str, str]]:
    bulunan: list[tuple[str, str]] = []
    for m in EPOSTA.finditer(satir):
        adres = m.group(0).lower()
        yerel, alan = adres.split("@", 1)
        if yerel == "noreply" or alan.startswith("example."):
            continue
        bulunan.append(("e-posta", m.group(0)))
    for m in EV_YOLU.finditer(satir):
        if m.group(1).lower() not in YER_TUTUCU:
            bulunan.append(("ev yolu", m.group(0)))
    kucuk = satir.lower()
    for x in sorted(terim):
        if x in kucuk:
            bulunan.append(("terim", x))
    if len(ev_adi) >= 2 and re.search(rf"[\\/]{re.escape(ev_adi)}[\\/]", satir):
        bulunan.append(("ev yolu", ev_adi))
    return bulunan


def denetle(kok: Path, ek: tuple[str, ...] = ()) -> list[Bulgu]:
    """Paketteki her metin dosyasını satır satır tarar; bulgu yoksa boş liste."""
    terim = terimler(kok, ek)
    ev_adi = _ev_adi()
    bulgular: list[Bulgu] = []
    for ad in paket_dosyalari(kok):
        try:
            ham = (kok / ad).read_bytes()
        except OSError:
            continue
        if b"\0" in ham[:4096]:
            continue
        if any(x in ad.lower() for x in terim):
            bulgular.append(Bulgu(ad, 0, "dosya adı", ad))
        for i, satir in enumerate(ham.decode("utf-8", errors="replace").splitlines(), 1):
            for tur, parca in satir_denetle(satir, terim, ev_adi):
                bulgular.append(Bulgu(ad, i, tur, parca))
    return bulgular
