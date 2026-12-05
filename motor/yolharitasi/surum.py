"""`yh surum`: yerel sürüm katmanları (F-0066, EKL-KUR-7a).

Dört katman: motor (sürüm + kısa sha + commit tarihi), depo (`origin/main`'e göre önde / geride), kullanıcı skill /
komutları (yh-kurulum.json + içerik farkı), VS Code paneli (kaynak.json özeti). Salt okuma, ağ yok (`fetch`
yapılmaz), proje gerekmez. Her katman: {durum: guncel | eski | yok | bilinmiyor, ayrinti, yap}.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
from types import ModuleType
from typing import Any

from . import __version__, vsix
from .git import _git

DEPO = Path(__file__).resolve().parents[2]
DAL = "origin/main"
ADLAR = {"depo": "depo", "kullanici": "skill / komutlar", "vsix": "VS Code paneli"}


def _katman(durum: str, ayrinti: str, yap: str = "") -> dict[str, str]:
    return {"durum": durum, "ayrinti": ayrinti, "yap": yap}


def motor(depo: Path = DEPO) -> dict[str, str]:
    """{surum, sha, tarih}; git deposu değilse sha ve tarih boş."""
    sha, _, tarih = (_git(depo, "log", "-1", "--format=%h%x09%cs") or "").strip().partition("\t")
    return {"surum": __version__, "sha": sha, "tarih": tarih}


def depo_katmani(depo: Path = DEPO) -> dict[str, str]:
    """Yerel HEAD'in `origin/main`'e göre durumu (son fetch'e göre)."""
    if not (_git(depo, "rev-parse", "--git-dir") or "").strip():
        return _katman("bilinmiyor", "git deposu değil")
    sayi = (_git(depo, "rev-list", "--left-right", "--count", f"{DAL}...HEAD") or "").split()
    if len(sayi) != 2:
        return _katman("bilinmiyor", f"{DAL} yok")
    geride, onde = int(sayi[0]), int(sayi[1])
    ayrinti = f"{DAL}: önde {onde} · geride {geride} (son fetch'e göre)"
    if geride:
        return _katman("eski", ayrinti, f'git -C "{depo.as_posix()}" pull --ff-only')
    return _katman("guncel", ayrinti)


def _kur_kullanici(depo: Path) -> ModuleType | None:
    """Depo kökündeki `kur_kullanici.py` (paket dışı); yoksa None."""
    yol = depo / "kur_kullanici.py"
    if not yol.is_file():
        return None
    spec = importlib.util.spec_from_file_location("yh_kur_kullanici", yol)
    if spec is None or spec.loader is None:
        return None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def kullanici_katmani(depo: Path = DEPO, cl: Path | None = None) -> dict[str, str]:
    """Kurulu skill / komutlar depodakiyle aynı mı (`CLAUDE_CONFIG_DIR`, yoksa `~/.claude`)."""
    cl = cl or Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    kk = _kur_kullanici(depo)
    if kk is None:
        return _katman("bilinmiyor", "kur_kullanici.py yok")
    komut = f'{kk.baslatici()} "{(depo / "kur_kullanici.py").as_posix()}"'
    if not ((cl / "commands" / "yh.md").is_file() or (cl / "skills" / "yh").is_dir()):
        return _katman("yok", f"kurulu değil ({cl.as_posix()})", komut)
    kayit = kk.kayit_oku(cl)
    kayitli = f"kayıt: sürüm {kayit.get('surum', '?')}" if kayit else "kurulum kaydı yok"
    try:
        eksik, eski, fazla = kk.durum(depo, cl)
    except (OSError, ValueError) as e:
        return _katman("bilinmiyor", f"{kayitli} · karşılaştırılamadı: {e}")
    if eksik or eski or fazla:
        ayrinti = f"{kayitli} · {len(eksik)} eksik, {len(eski)} eski, {len(fazla)} fazla"
        return _katman("eski", ayrinti, f"{komut} --guncelle")
    return _katman("guncel", kayitli)


def vsix_katmani(depo: Path = DEPO, ev: Path | None = None) -> dict[str, str]:
    """Kurulu yh-harita panelinin kaynak.json özeti depodaki panel dosyalarıyla aynı mı."""
    kurulu = sorted(((ev or Path.home()) / ".vscode" / "extensions").glob("yh.yh-harita-*"))
    if not kurulu:
        return _katman("yok", "kurulu değil")
    ad = kurulu[-1].name
    kaynak = depo / "eklenti" / "yh-harita"
    if not (kaynak / "package.json").is_file():
        return _katman("bilinmiyor", f"{ad} · depoda panel kaynağı yok")
    try:
        bilgi = json.loads((kurulu[-1] / "kaynak.json").read_text(encoding="utf-8"))
        kurulu_ozet = bilgi["ozet"]
    except (OSError, ValueError, KeyError, TypeError):
        kurulu_ozet = None
    yap = f'yh --kok "{depo.as_posix()}" kur --vsix --onay'
    if kurulu_ozet is None:
        return _katman("eski", f"{ad} · kaynak.json okunamadı", yap)
    if kurulu_ozet != vsix.ozet(kaynak):
        return _katman("eski", f"{ad} · panel dosyaları depodan farklı", yap)
    return _katman("guncel", ad)


def denetle(depo: Path = DEPO, cl: Path | None = None, ev: Path | None = None) -> dict[str, Any]:
    """{motor, katmanlar: {depo, kullanici, vsix}, eski}."""
    katmanlar = {
        "depo": depo_katmani(depo),
        "kullanici": kullanici_katmani(depo, cl),
        "vsix": vsix_katmani(depo, ev),
    }
    return {"motor": motor(depo), "katmanlar": katmanlar, "eski": any(k["durum"] == "eski" for k in katmanlar.values())}


def metin(d: dict[str, Any]) -> str:
    m = d["motor"]
    git = f" · {m['sha']} · {m['tarih']}" if m["sha"] else " · commit bilinmiyor"
    satirlar = [f"motor: {m['surum']}{git}"]
    for anahtar, k in d["katmanlar"].items():
        durum = {"guncel": "güncel", "yok": "yok", "bilinmiyor": "bilinmiyor"}.get(k["durum"], k["durum"])
        satir = f"{ADLAR[anahtar]}: {durum} ({k['ayrinti']})"
        if k["yap"]:
            satir += f" → {k['yap']}"
        satirlar.append(satir)
    return "\n".join(satirlar)


def komut(json_ciktisi: bool = False) -> str:
    d = denetle()
    return json.dumps(d, ensure_ascii=False) if json_ciktisi else metin(d)
