"""MOT-KOS-102b: SSH çekirdeği (F-0060). Sistem `ssh`, yalnız standart kitaplık.

Kurallar:
- Yalnız anahtar: parola / klavye-etkileşimli giriş kapalı (`BatchMode=yes`), soru sorulmaz, takılmaz.
- Betik uzak PowerShell'e `-EncodedCommand` (UTF-16LE base64) ile gider: tırnak, BOM ve satır sonu sorunu olmaz.
- Çıktıdan CLIXML ilerleme gürültüsü (`#< CLIXML` + `<Objs>…</Objs>`) süzülür.
- Komut yalnız makinenin proje kökünde ya da çıktı klasöründe koşar; dışına çıkan dizin reddedilir.
"""

from __future__ import annotations

import base64
import html
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .hata import YhHata
from .makine import Makine

ZAMAN_ASIMI = 60
BAGLANTI_ZAMANI = 10
# cmd.exe satır sınırı 8191; ssh + powershell önekine pay bırak.
KODLU_EN_COK = 7000
_HEDEF = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.@:\-\[\]]*")
_CLIXML_BLOK = re.compile(r"<Objs\b.*?</Objs>", re.DOTALL)
_CLIXML_HATA = re.compile(r'<S S="Error">(.*?)</S>', re.DOTALL)
_CLIXML_KOD = re.compile(r"_x([0-9A-Fa-f]{4})_")
SISTEM_SSH = "C:/Windows/System32/OpenSSH/ssh.exe"
# OpenSSH'nin bağlantıyı bozmayan uyarıları (`** WARNING: … post-quantum …`, `Warning: Permanently added …`).
_UYARI = re.compile(r"^\s*(\*\*|warning:)", re.IGNORECASE)


def ssh_komutu() -> str:
    """Windows'ta sistem OpenSSH (anahtar ajanı ve `~/.ssh/config` onunla çalışır; PATH'teki Git `ssh`i değil).
    Yoksa ya da Windows değilse PATH'teki `ssh` (MOT-KOS-105e gerçek deneme)."""
    if os.name == "nt" and os.path.isfile(SISTEM_SSH):
        return SISTEM_SSH
    return "ssh"


def hata_ozeti(hata: str, cikti: str = "", kod: int = 0) -> str:
    """İlk anlamlı hata satırı: OpenSSH uyarı satırları atlanır (asıl neden onların altında kalıyordu)."""
    satirlar = [s.strip() for s in (hata or cikti or "").splitlines() if s.strip()]
    anlamli = [s for s in satirlar if not _UYARI.match(s)]
    secili = (anlamli or satirlar or [f"çıkış kodu {kod}"])[0]
    return secili[:120]

_SECENEKLER = (
    "BatchMode=yes",
    "PasswordAuthentication=no",
    "KbdInteractiveAuthentication=no",
    "PreferredAuthentications=publickey",
    "NumberOfPasswordPrompts=0",
    f"ConnectTimeout={BAGLANTI_ZAMANI}",
)


@dataclass(frozen=True)
class Sonuc:
    kod: int
    cikti: str
    hata: str

    @property
    def tamam(self) -> bool:
        return self.kod == 0


def hedef_dogrula(ssh: str) -> str:
    """`ssh` hedefi seçenek gibi okunamasın (`-oProxyCommand=…`), boşluk / satır sonu içermesin."""
    if not _HEDEF.fullmatch(ssh or ""):
        raise YhHata(f"SSH hedefi geçersiz: {ssh!r}")
    return ssh


def kodla(betik: str) -> str:
    """PowerShell `-EncodedCommand` değeri: UTF-16LE, base64."""
    return base64.b64encode(betik.encode("utf-16-le")).decode("ascii")


def _norm(yol: str) -> list[str] | None:
    """Windows yolunu parçalara böl (büyük / küçük harf duyarsız). `..` ya da göreli yol: None."""
    p = (yol or "").strip().replace("\\", "/")
    if not re.match(r"^([A-Za-z]:)?/", p) and not re.match(r"^[A-Za-z]:", p):
        return None
    parcalar = [s for s in p.split("/") if s]
    if any(s in {".", ".."} for s in parcalar) or "\x00" in p:
        return None
    return [s.lower() for s in parcalar]


def yol_icinde(makine: Makine, dizin: str) -> bool:
    """Dizin makinenin kökü ya da çıktı klasörü (ya da altı) mı."""
    d = _norm(dizin)
    if not d:
        return False
    for taban in (makine.kok, makine.cikti):
        t = _norm(taban) if taban else None
        if t and d[: len(t)] == t:
            return True
    return False


def _ps_tirnak(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def betik_hazirla(makine: Makine, betik: str, dizin: str | None = None) -> str:
    """Kullanıcı betiğini sarar: hatada dur, ilerleme akışı kapalı, UTF-8 çıktı, kök / çıktı içinde dizine geç."""
    hedef = dizin if dizin is not None else makine.kok
    if not yol_icinde(makine, hedef):
        raise YhHata(f"{makine.ad}: dizin proje kökü / çıktı klasörü dışında: {hedef}")
    on = (
        "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';"
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
        f"Set-Location -LiteralPath {_ps_tirnak(hedef)};"
    )
    return on + betik


def argv(makine: Makine, betik: str, dizin: str | None = None, ssh_exe: str | None = None) -> list[str]:
    hedef = hedef_dogrula(makine.ssh)
    kodlu = kodla(betik_hazirla(makine, betik, dizin))
    if len(kodlu) > KODLU_EN_COK:
        raise YhHata(f"{makine.ad}: betik çok uzun ({len(kodlu)} > {KODLU_EN_COK}); dosyaya yazıp çağır")
    sec: list[str] = []
    for s in _SECENEKLER:
        sec += ["-o", s]
    return [ssh_exe or ssh_komutu(), *sec, "--", hedef, f"powershell -NoProfile -NonInteractive -EncodedCommand {kodlu}"]


def _clixml_hatalari(m: re.Match[str]) -> str:
    """CLIXML bloğundaki hata akışı (`<S S="Error">`) düz metne; ilerleme kaydı gibi ötekiler atılır (105e: uzak
    `Set-Location` hatası bloğun içinde kalıp tümden siliniyordu, neden boş görünüyordu)."""
    parcalar = [_CLIXML_KOD.sub(lambda k: chr(int(k.group(1), 16)), html.unescape(s)) for s in _CLIXML_HATA.findall(m.group(0))]
    return "".join(parcalar)


def clixml_suz(metin: str) -> str:
    """`#< CLIXML` başlığını ve `<Objs>` bloklarını at; gerçek çıktı kalır."""
    if not metin:
        return ""
    t = metin.replace("#< CLIXML", "")
    t = _CLIXML_BLOK.sub(_clixml_hatalari, t)
    return "\n".join(s for s in t.replace("\r\n", "\n").split("\n") if s.strip()).strip()


def calistir(
    makine: Makine,
    betik: str,
    dizin: str | None = None,
    zaman_asimi: float = ZAMAN_ASIMI,
    ssh_exe: str | None = None,
    calistirici: Callable[..., Any] = subprocess.run,
) -> Sonuc:
    """Uzakta betiği koş. Zaman aşımı ve ssh yok: kod 255 / 124, hata metninde neden."""
    ssh_exe = ssh_exe or ssh_komutu()
    komut = argv(makine, betik, dizin, ssh_exe)
    try:
        p = calistirici(
            komut,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=zaman_asimi,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return Sonuc(124, "", f"{makine.ad}: zaman aşımı ({zaman_asimi:g} sn)")
    except FileNotFoundError:
        return Sonuc(255, "", f"{makine.ad}: `{ssh_exe}` bulunamadı (sistem OpenSSH kurulu değil)")
    return Sonuc(p.returncode, clixml_suz(p.stdout or ""), clixml_suz(p.stderr or ""))
