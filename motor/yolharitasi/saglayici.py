"""Sağlayıcı sınırı (MOT-VRM-6b-1): Claude'a bağlı dosya yerleri tek yerde.

Ayar dizini, oturum kaydı yolu ve hesap etiketi burada. Başka modül `~/.claude` ya da `CLAUDE_CONFIG_DIR` bilmez, buraya sorar.
Salt okuma; yalnız standart kitaplık.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

VARSAYILAN_DIZIN = ".claude"


def ayar_dizini() -> Path:
    """Etkin Claude ayar dizini: `CLAUDE_CONFIG_DIR`, yoksa `~/.claude`."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / VARSAYILAN_DIZIN)


def tum_ayar_dizinleri() -> list[Path]:
    """Etkin dizin önde, ardından makinedeki bütün `~/.claude*` dizinleri (ikinci hesap dahil). Tekrarsız."""
    return list(dict.fromkeys([ayar_dizini(), *sorted(Path.home().glob(f"{VARSAYILAN_DIZIN}*"))]))


def proje_adi(kok: Path | str) -> str:
    """Claude'un proje dizin adı: yolun harf-rakam dışı her karakteri `-`."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(kok))


def kayit_tabanlari() -> list[Path]:
    """Oturum kaydı kök dizinleri (`<ayar>/projects`): etkin hesap önde, sonra öteki `~/.claude*` hesapları."""
    ana = ayar_dizini() / "projects"
    return list(dict.fromkeys([ana, *sorted(Path.home().glob(f"{VARSAYILAN_DIZIN}*/projects"))]))


def oturum_kaydi_yolu(kok: Path | str, oturum: str) -> Path | None:
    """Oturum kaydı: önce etkin hesapta proje dizini; yoksa bütün hesaplarda oturum kimliğine göre ara."""
    yol = ayar_dizini() / "projects" / proje_adi(kok) / f"{oturum}.jsonl"
    if yol.is_file():
        return yol
    for taban in kayit_tabanlari():
        try:
            for y in taban.glob(f"*/{oturum}.jsonl"):
                return y
        except OSError:
            continue
    return None


def hesap_etiketi() -> str:
    """Limit kaydının hesap etiketi: dizin adı (`.claude`); `.claude-<ad>-ikinci` gibi adlar `.claude-ikinci`."""
    d = os.environ.get("CLAUDE_CONFIG_DIR")
    return etiket(Path(d).name if d else "")


def etiket(ad: str) -> str:
    return f"{VARSAYILAN_DIZIN}-{ad.rsplit('-', 1)[1]}" if "-" in ad else ad or VARSAYILAN_DIZIN


def kanca_girdisi_oku() -> dict[str, Any]:
    """Claude kancasının stdin JSON'u. Boş, bozuk ya da nesne olmayan girdide `{}`."""
    try:
        ham = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        v = json.loads(ham) if ham.strip() else {}
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def oturum_kimligi(girdi: dict[str, Any], ortamdan: bool = True) -> str:
    """Kanca girdisinin `session_id`'si; `ortamdan` açıksa yoksa `CLAUDE_CODE_SESSION_ID`."""
    if ortamdan:
        return str(girdi.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    return str(girdi.get("session_id", ""))


def alt_oturum_mu() -> bool:
    """Sürücünün `claude -p` alt oturumu mu (`YH_KOS_SURUCU`): ana sohbetin kaydına karışmaz (MOT-KOS-20a)."""
    return bool(os.environ.get("YH_KOS_SURUCU"))


def karsilandi_yolu() -> Path:
    """Karşılama kaydı: etkin Claude ayar dizininde `yh-karsilandi.json`."""
    return ayar_dizini() / "yh-karsilandi.json"
