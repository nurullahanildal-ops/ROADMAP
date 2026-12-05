"""MOT-EKP-8: yh'nin tam çalışması için makinede gerekenler: denetim ve kişi onayıyla kurulum (`kur_kullanici.py`).

Denetlenen: git, Python 3.11+, uv (`uvx`: ruff / mypy tarifleri), GitHub CLI ve girişi (ekip kipi PR'ı), Claude Code,
skill-creator eklentisi (skill üretimi ve ölçümü, K-0319), VS Code ve yh harita paneli, git kimliği. Her eksik için
kurulum komutu yazılır; `kur` her birini ayrı sorar (kurulum kişiye sorulur, CLAUDE.md sınırı). Giriş gerektiren
adım (gh auth login, claude girişi) etkileşimlidir: komutu yazılır, çalıştırılmaz.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

PAZAR = "claude-plugins-official"
PAZAR_KAYNAK = "anthropics/claude-plugins-official"
SKILL_CREATOR = f"skill-creator@{PAZAR}"
ZAMAN = 60


@dataclass
class Bulgu:
    ad: str
    tamam: bool
    ayrinti: str
    komut: list[str] | None = None  # kurulum komutu (kişi onayıyla çalışır); None: elle
    elle: str = ""  # çalıştırılmayan, kişinin yazacağı komut
    zorunlu: bool = True


Calistir = Callable[[list[str], dict[str, str] | None], tuple[int, str]]


def _calistir(komut: list[str], ortam: dict[str, str] | None = None) -> tuple[int, str]:
    yol = shutil.which(komut[0])
    if yol is None:
        return 127, f"{komut[0]} bulunamadı"
    try:
        r = subprocess.run(
            [yol, *komut[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=ZAMAN, env={**os.environ, **(ortam or {})}, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def _surum(cikti: str) -> str:
    m = re.search(r"\d+\.\d+(?:\.\d+)?", cikti)
    return m.group(0) if m else cikti[:40]


def _winget(kimlik: str) -> list[str] | None:
    return ["winget", "install", "--id", kimlik, "-e", "--accept-source-agreements", "--accept-package-agreements"] if (
        os.name == "nt"
    ) else None


def _hesap_ortami(hesap: Path | None) -> dict[str, str] | None:
    if hesap is None or hesap.resolve() == (Path.home() / ".claude").resolve():
        return None
    return {"CLAUDE_CONFIG_DIR": str(hesap)}


def eklenti_kurulu(hesap: Path, ad: str = SKILL_CREATOR) -> bool:
    try:
        d = json.loads((hesap / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return ad in (d.get("plugins", d) if isinstance(d, dict) else {})


def pazar_var(hesap: Path, ad: str = PAZAR) -> bool:
    try:
        d = json.loads((hesap / "plugins" / "known_marketplaces.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and ad in d


def panel_kurulu(ev: Path | None = None) -> bool:
    return any(((ev or Path.home()) / ".vscode" / "extensions").glob("yh.yh-harita-*"))


def denetle(hesap: Path | None = None, calistir: Calistir = _calistir, ev: Path | None = None) -> list[Bulgu]:
    hesap = hesap or Path.home() / ".claude"
    ortam = _hesap_ortami(hesap)
    b: list[Bulgu] = []
    kod, c = calistir(["git", "--version"], None)
    b.append(Bulgu("git", kod == 0, _surum(c) if kod == 0 else "yok", None if kod == 0 else _winget("Git.Git")))
    if kod == 0:
        ad = calistir(["git", "config", "--global", "user.name"], None)[1]
        b.append(Bulgu("git kimliği", bool(ad), ad or "user.name / user.email yok", elle=(
            "" if ad else 'git config --global user.name "Ad Soyad"; git config --global user.email "posta@ornek"'
        )))
    py = sys.version_info >= (3, 11)
    pk, pc = calistir(["py", "-3.12", "--version"], None) if os.name == "nt" else (1, "")
    b.append(Bulgu(
        "Python 3.11+", py or pk == 0, f"{sys.version.split()[0]}" + (f" · py -3.12 {_surum(pc)}" if pk == 0 else ""),
        None if (py or pk == 0) else _winget("Python.Python.3.12"),
    ))
    kod, c = calistir(["uvx", "--version"], None)
    b.append(Bulgu("uv (uvx)", kod == 0, _surum(c) if kod == 0 else "yok (ruff / mypy tarifleri)",
                   None if kod == 0 else _winget("astral-sh.uv"), zorunlu=False))
    kod, c = calistir(["gh", "--version"], None)
    b.append(Bulgu("GitHub CLI", kod == 0, _surum(c) if kod == 0 else "yok (ekip kipinde PR elle açılır)",
                   None if kod == 0 else _winget("GitHub.cli"), zorunlu=False))
    if kod == 0:
        ak, _ = calistir(["gh", "auth", "status"], None)
        b.append(Bulgu("GitHub girişi", ak == 0, "giriş var" if ak == 0 else "giriş yok", elle="" if ak == 0 else
                       "gh auth login", zorunlu=False))
    kod, c = calistir(["claude", "--version"], ortam)
    b.append(Bulgu("Claude Code", kod == 0, _surum(c) if kod == 0 else "yok", elle="" if kod == 0 else (
        "irm https://claude.ai/install.ps1 | iex" if os.name == "nt" else "curl -fsSL https://claude.ai/install.sh | bash"
    )))
    if kod == 0:
        var = eklenti_kurulu(hesap)
        komut: list[str] | None = None
        if not var:
            komut = ["claude", "plugin", "install", SKILL_CREATOR]
        b.append(Bulgu("skill-creator eklentisi", var, "kurulu" if var else f"yok ({hesap.name})", komut))
    kod, c = calistir(["code", "--version"], None)
    b.append(Bulgu("VS Code", kod == 0, _surum(c) if kod == 0 else "yok (harita paneli için)",
                   None if kod == 0 else _winget("Microsoft.VisualStudioCode"), zorunlu=False))
    if kod == 0:
        var = panel_kurulu(ev)
        b.append(Bulgu("yh harita paneli", var, "kurulu" if var else "yok", None if var else ["yh-vsix"], zorunlu=False))
    return b


def metin(bulgular: list[Bulgu]) -> str:
    satirlar = []
    for x in bulgular:
        isaret = "tamam" if x.tamam else ("EKSİK" if x.zorunlu else "eksik (isteğe bağlı)")
        ek = ""
        if not x.tamam:
            if x.komut and x.komut != ["yh-vsix"]:
                ek = " · kur: " + " ".join(x.komut)
            elif x.komut == ["yh-vsix"]:
                ek = " · kur: yh kur --vsix --onay"
            elif x.elle:
                ek = " · elle: " + x.elle
        satirlar.append(f"- {x.ad}: {isaret} · {x.ayrinti}{ek}")
    eksik = sum(1 for x in bulgular if not x.tamam)
    satirlar.append("ortam tamam" if not eksik else f"{eksik} eksik · kurmak için: kur_kullanici.py --eksikleri-kur")
    return "\n".join(satirlar)


def kur(
    bulgular: list[Bulgu],
    sor: Callable[[str], bool],
    hesap: Path | None = None,
    calistir: Calistir = _calistir,
    panel: Callable[[], str] | None = None,
) -> list[str]:
    """Eksikleri kişiye tek tek sorup kurar. Döner: sonuç satırları."""
    hesap = hesap or Path.home() / ".claude"
    ortam = _hesap_ortami(hesap)
    sonuc = []
    for x in bulgular:
        if x.tamam:
            continue
        if not x.komut:
            if x.elle:
                sonuc.append(f"{x.ad}: elle yap: {x.elle}")
            continue
        if x.komut == ["yh-vsix"]:
            if panel and sor("VS Code yh harita paneli kurulsun mu?"):
                sonuc.append(f"{x.ad}: {panel()}")
            continue
        if not sor(f"{x.ad} kurulsun mu? ({' '.join(x.komut)})"):
            sonuc.append(f"{x.ad}: kurulmadı (kişi hayır dedi)")
            continue
        if x.ad == "skill-creator eklentisi" and not pazar_var(hesap):
            k, c = calistir(["claude", "plugin", "marketplace", "add", PAZAR_KAYNAK], ortam)
            if k != 0:
                sonuc.append(f"{x.ad}: pazar eklenemedi: {c[-200:]}")
                continue
        k, c = calistir(x.komut, ortam if x.komut[0] == "claude" else None)
        sonuc.append(f"{x.ad}: " + ("kuruldu" if k == 0 else f"kurulamadı ({c[-200:]})"))
    if any(x.komut and x.komut[0] == "winget" and not x.tamam for x in bulgular):
        sonuc.append("winget ile kurulan programlar için yeni bir terminal aç (PATH yenilensin)")
    return sonuc
