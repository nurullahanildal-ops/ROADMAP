"""`yh eko saglik git` — Gitea kurulum sağlık denetimi (EKO-GIT-3c)."""

from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

from ..ayar import eko_oku
from ..hata import YhHata


class SaglikSonucu(NamedTuple):
    servis: str
    http: str
    ssh: str
    surum: str
    temiz: bool


def _servis_durum(isim: str) -> str:
    try:
        c = subprocess.run(
            ["sc.exe", "query", isim],
            capture_output=True, text=True, errors="replace", timeout=5,
        )
        if "RUNNING" in c.stdout:
            return "çalışıyor"
        if "STOPPED" in c.stdout:
            return "durdurulmuş"
        return "bilinmiyor"
    except Exception as e:
        return f"hata: {e}"


def _http_durum(url: str, zaman_asimi: int = 3) -> str:
    try:
        with urllib.request.urlopen(url, timeout=zaman_asimi) as r:
            return f"{r.status} OK"
    except urllib.error.HTTPError as e:
        return f"{e.code} {e.reason}"
    except Exception as e:
        return f"bağlantı hatası: {e}"


def _surum_al(api_url: str, zaman_asimi: int = 3) -> str:
    try:
        with urllib.request.urlopen(api_url, timeout=zaman_asimi) as r:
            d = json.loads(r.read())
            return str(d.get("version", "bilinmiyor"))
    except Exception:
        return "bilinmiyor"


def _ssh_ls_remote(host: str, port: int, zaman_asimi: int = 5) -> str:
    try:
        c = subprocess.run(
            ["git", "ls-remote", f"ssh://git@{host}:{port}/"],
            capture_output=True, text=True, timeout=zaman_asimi,
        )
        if c.returncode == 0 or "repository" in c.stderr.lower():
            return "OK"
        return f"hata: {c.stderr.strip()[:80]}"
    except Exception as e:
        return f"hata: {e}"


def git_saglik(kok: Path) -> SaglikSonucu:
    """Gitea kurulumunu denetler: servis, HTTP 200, SSH ls-remote, sürüm. Adres ve port `[eko]`'dan."""
    eko = eko_oku(kok)
    if eko.gitea_adres is None or eko.ssh_port is None:
        raise YhHata("ekosistem ayarı yok: .yolharitasi.toml [eko] gitea_adres ve ssh_port yaz")
    servis = _servis_durum(eko.gitea_servis) if eko.gitea_servis else "denetlenmiyor"
    http = _http_durum(eko.gitea_adres)
    surum = _surum_al(f"{eko.gitea_adres}/api/v1/version")
    ssh = _ssh_ls_remote(urlsplit(eko.gitea_adres).hostname or "", eko.ssh_port)
    temiz = (
        (eko.gitea_servis is None or servis == "çalışıyor")
        and http.startswith("200")
        and surum != "bilinmiyor"
        and ssh == "OK"
    )
    return SaglikSonucu(servis=servis, http=http, ssh=ssh, surum=surum, temiz=temiz)


def metin(s: SaglikSonucu) -> str:
    satırlar = [
        f"servis: {s.servis}",
        f"http: {s.http}",
        f"ssh: {s.ssh}",
        f"surum: {s.surum}",
    ]
    return "\n".join(satırlar)
