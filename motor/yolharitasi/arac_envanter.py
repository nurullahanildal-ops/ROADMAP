"""Araç envanteri (MOT-BAS-71b, F-0037): kurulu kanca, MCP, eklenti, skill ve ajanların listesi.

İki kapsam okunur: proje (`.claude/settings.json`, `.claude/settings.local.json`, `.mcp.json`, `.claude/skills/`,
`.claude/agents/`) ve kullanıcı düzeyi (`~/.claude/settings.json`, `~/.claude.json`, `~/.claude/skills/`,
`~/.claude/agents/`). Bu modül hiçbir dosyaya yazmaz. Kullanıcı düzeyi kalem yalnız öneri olur (K-0108): kapatma
adayına dönüşürse kapsamı `kullanici` olur, `arac_uygula` onu yazmaz, kişiye nereden kapatacağını söyler.
"""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .arac_sinyal import TABLO
from .arac_uygula import TURLER as YAZILABILIR_TUR
from .arac_uygula import Aday

TURLER = ("kanca", "mcp", "eklenti", "skill", "ajan")
YORUMLAYICI = frozenset({"py", "python", "python3", "node", "bash", "sh", "pwsh", "powershell", "uvx", "npx", "uv", "cmd"})


@dataclass(frozen=True)
class Kalem:
    """Kurulu araç: tür, ad, kapsam (`proje` | `kullanici`), bulunduğu dosya ve kısa ayrıntı."""

    tur: str
    ad: str
    kapsam: str
    kaynak: Path
    ayrinti: str = ""

    @property
    def salt_okunur(self) -> bool:
        return self.kapsam == "kullanici"


def _json(yol: Path) -> dict[str, Any]:
    try:
        v = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def kanca_adi(komut: str) -> str:
    """Komuttan kısa ad: ilk program (yorumlayıcıysa ardındaki ilk betik / araç), uzantısız taban adı."""
    for parca in re.findall(r'"[^"]*"|\'[^\']*\'|\S+', komut):
        p = parca.strip("\"'")
        if not p or p.startswith("-"):
            continue
        ad = re.split(r"[\\/]", p)[-1]
        ad = ad.rsplit(".", 1)[0] if "." in ad[1:] else ad
        if ad.lower() in YORUMLAYICI:
            continue
        return ad
    return komut.strip()[:40]


def _kancalar(veri: dict[str, Any], kapsam: str, kaynak: Path) -> list[Kalem]:
    sonuc: list[Kalem] = []
    kancalar = veri.get("hooks")
    if not isinstance(kancalar, dict):
        return sonuc
    for olay, kumeler in kancalar.items():
        for kume in kumeler if isinstance(kumeler, list) else []:
            ic = kume.get("hooks") if isinstance(kume, dict) else None
            for h in ic if isinstance(ic, list) else []:
                komut = str(h.get("command", "")) if isinstance(h, dict) else ""
                if komut.strip():
                    sonuc.append(Kalem("kanca", kanca_adi(komut), kapsam, kaynak, f"{olay}: {komut[:80]}"))
    return sonuc


def _ayar(yol: Path, kapsam: str) -> list[Kalem]:
    veri = _json(yol)
    sonuc = _kancalar(veri, kapsam, yol)
    eklentiler = veri.get("enabledPlugins")
    if isinstance(eklentiler, dict):
        sonuc += [Kalem("eklenti", str(ad), kapsam, yol) for ad, acik in eklentiler.items() if acik is True]
    return sonuc


def _mcp(yol: Path, kapsam: str, kapali: set[str]) -> list[Kalem]:
    sunucular = _json(yol).get("mcpServers")
    if not isinstance(sunucular, dict):
        return []
    return [Kalem("mcp", str(ad), kapsam, yol) for ad in sunucular if ad not in kapali]


def _on_bilgi_ad(yol: Path) -> str:
    """Markdown ön bilgisindeki `name:`; yoksa boş."""
    with contextlib.suppress(OSError, UnicodeDecodeError):
        metin = yol.read_text(encoding="utf-8")
        if metin.startswith("---"):
            for satir in metin.split("\n")[1:40]:
                if satir.strip() == "---":
                    break
                m = re.match(r"name:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", satir)
                if m:
                    return m.group(1).strip()
    return ""


def _skilller(dizin: Path, kapsam: str) -> list[Kalem]:
    sonuc: list[Kalem] = []
    with contextlib.suppress(OSError):
        for alt in sorted(dizin.iterdir()):
            belge = alt / "SKILL.md"
            if alt.is_dir() and belge.is_file():
                sonuc.append(Kalem("skill", _on_bilgi_ad(belge) or alt.name, kapsam, belge))
    return sonuc


def _ajanlar(dizin: Path, kapsam: str) -> list[Kalem]:
    sonuc: list[Kalem] = []
    with contextlib.suppress(OSError):
        for belge in sorted(dizin.glob("*.md")):
            sonuc.append(Kalem("ajan", _on_bilgi_ad(belge) or belge.stem, kapsam, belge))
    return sonuc


def proje(kok: Path) -> list[Kalem]:
    claude = kok / ".claude"
    ayar = _json(claude / "settings.json")
    kapali = {str(a) for a in ayar.get("disabledMcpjsonServers") or []}
    kapali |= {str(a) for a in _json(claude / "settings.local.json").get("disabledMcpjsonServers") or []}
    return (
        _ayar(claude / "settings.json", "proje")
        + _ayar(claude / "settings.local.json", "proje")
        + _mcp(kok / ".mcp.json", "proje", kapali)
        + _skilller(claude / "skills", "proje")
        + _ajanlar(claude / "agents", "proje")
    )


def kullanici(ev: Path) -> list[Kalem]:
    """Kullanıcı düzeyi (salt okunur): `ev` kullanıcının ev dizini."""
    claude = ev / ".claude"
    return (
        _ayar(claude / "settings.json", "kullanici")
        + _mcp(ev / ".claude.json", "kullanici", set())
        + _skilller(claude / "skills", "kullanici")
        + _ajanlar(claude / "agents", "kullanici")
    )


def envanter(kok: Path, ev: Path | None = None) -> list[Kalem]:
    """Proje + kullanıcı düzeyi kalemleri. `ev=None` ise kullanıcının ev dizini; dosya yazılmaz."""
    return proje(kok) + kullanici(Path.home() if ev is None else ev)


def kurulu_adlar(kalemler: Iterable[Kalem]) -> set[str]:
    """`arac_sinyal.oner(kurulu=…)` için adlar: kalem adı + komutunda sinyal tablosu kanca adı geçen kancalar."""
    tablo_kanca = {s.ad for s in TABLO if s.tur == "kanca"}
    sonuc: set[str] = set()
    for k in kalemler:
        sonuc.add(k.ad.lower())
        if k.tur == "kanca":
            sonuc |= {ad for ad in tablo_kanca if ad in k.ayrinti.lower()}
    return sonuc


def aday(kalem: Kalem, neden: str) -> Aday | None:
    """Kapat adayı. Kullanıcı düzeyi `kullanici` kapsamlı aday olur (yazılmaz, yalnız öneri). Ajan yazılamaz: None."""
    if kalem.tur not in YAZILABILIR_TUR:
        return None
    return Aday(kalem.tur, kalem.ad, neden, kalem.kapsam)


def oneri_metni(kalem: Kalem, neden: str) -> str:
    """Kişiye tek satır: kullanıcı düzeyi kalem için nereden kapatılacağı; yh oraya yazmaz."""
    yer = f"{kalem.tur} {kalem.ad} ({neden})"
    if kalem.salt_okunur:
        return f"{yer}: kullanıcı düzeyinde, yh yazmaz; istersen sen kapat: {kalem.kaynak}"
    return f"{yer}: proje ayarında, onayınla yedekli kapatılır: {kalem.kaynak}"
