"""EKO-GIT-7b: laptop katılım devir kartı şablonu.

`katilim_karti` yalnız metin üretir: dosya, ağ ve komut yok. Verilmeyen değer kartta `<…>` olarak kalır; kişiye
özel değerleri `degerler_oku` `.yolharitasi.toml` `[eko]` bölümünden alır.
Kimlik ve adres adımları TASARIM §32 "Hesap ve SSH", denetim `ortam.katilim_denetle`.
Karta parola, token ya da özel anahtar yazılmaz.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from yolharitasi.ayar import AYAR_ADI, eko_oku
from yolharitasi.hata import YhHata
from yolharitasi.ortam import GITEA_HOST

BASLIK = "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT."


@dataclass(frozen=True)
class KatilimDegerleri:
    gitea_ip: str = "<masaüstü LAN IP>"
    kullanici: str = "<Gitea kullanıcısı>"
    git_ad: str = "<git adı>"
    git_eposta: str = "<git e-postası>"
    depo: str = "yol-haritasi"
    klasor: str = "<klon klasörü>"
    yh_adres: str = "<yh deposunun adresi>"
    makine: str = "<makine adı>"
    web_port: str = "<web portu>"
    ssh_port: str = "<SSH portu>"
    ilk_gorevler: Sequence[str] = ("<ilk görevler>",)


# Değerler karttaki PowerShell komutlarına yazılır: tırnak, `$`, ters tırnak ve satır sonu geçemez.
_BICIMLER = {
    "lan_ip": r"[A-Za-z0-9][A-Za-z0-9.-]*",
    "klon_klasoru": r"[A-Za-z]:\\[^\"'`$<>|*?\r\n]+",
    "yh_adres": r"https://[A-Za-z0-9][A-Za-z0-9./_-]*",
    "ilk_gorevler": r"[A-Za-z0-9][A-Za-z0-9_-]*",
}


def degerler_oku(kok: Path) -> KatilimDegerleri:
    """`kok` ayarındaki `[eko]` → kart değerleri; yazılmayan değer yer tutucu kalır. Kimlik alanları okunmaz."""
    eko = eko_oku(kok)
    try:
        with (kok / AYAR_ADI).open("rb") as f:
            ham = tomllib.load(f).get("eko", {})
    except FileNotFoundError:
        ham = {}

    def denetle(anahtar: str, deger: object) -> str:
        if not (isinstance(deger, str) and re.fullmatch(_BICIMLER[anahtar], deger)):
            raise YhHata(f"[eko] {anahtar} geçersiz")
        return deger

    d: dict[str, Any] = {}
    for anahtar, alan in (("lan_ip", "gitea_ip"), ("klon_klasoru", "klasor"), ("yh_adres", "yh_adres")):
        if anahtar in ham:
            d[alan] = denetle(anahtar, ham[anahtar])
    if "ilk_gorevler" in ham:
        gorevler = ham["ilk_gorevler"]
        if not (isinstance(gorevler, list) and gorevler):
            raise YhHata("[eko] ilk_gorevler dolu bir liste olmalı")
        d["ilk_gorevler"] = tuple(denetle("ilk_gorevler", g) for g in gorevler)
    if eko.katilim_makine is not None:
        d["makine"] = eko.katilim_makine
    if eko.ssh_port is not None:
        d["ssh_port"] = str(eko.ssh_port)
    if eko.gitea_adres is not None:
        adres = urlsplit(eko.gitea_adres)
        d["web_port"] = str(adres.port or (443 if adres.scheme == "https" else 80))
    return replace(KatilimDegerleri(), **d)


def katilim_karti(d: KatilimDegerleri | None = None) -> str:
    """Devir kartını md olarak döndürür; ilk satır `BASLIK`."""
    d = d or KatilimDegerleri()
    anahtar = f"id_gitea_{d.makine}"
    gorevler = ", ".join(d.ilk_gorevler)
    return f"""{BASLIK}

Adımlar sırayla, laptopta PowerShell ile uygulanır.

## Bilgiler

- Gitea adresi: `http://{d.gitea_ip}:{d.web_port}` (web), SSH portu {d.ssh_port}
- Depo: `git@{GITEA_HOST}:{d.kullanici}/{d.depo}.git`
- Makine adı: `{d.makine}` · rol: `uye` (masaüstü `ana`)
- Git kimliği: {d.git_ad} · {d.git_eposta}

## 1. Kurulumlar

Windows 11, Git, OpenSSH istemcisi, Python 3.11+, Claude Code ve VS Code gerekir. yh'yi kur, eksikleri denetle
(her kurulum tek tek sorulur):

    git clone {d.yh_adres} "$HOME\\.yol-haritasi"; py -3 "$HOME\\.yol-haritasi\\kur.py"
    py -3 "$HOME\\.yol-haritasi\\kur_kullanici.py" --eksikleri-kur

## 2. SSH anahtarı

    New-Item -ItemType Directory -Force "$HOME\\.ssh"
    ssh-keygen -t ed25519 -f "$HOME\\.ssh\\{anahtar}" -C gitea-{d.makine}
    Get-Content "$HOME\\.ssh\\{anahtar}.pub"

Yalnız `.pub` içeriğini Gitea › Settings › SSH Keys'e ekle; özel anahtar makineden çıkmaz.
Anahtara parola verirsen `ssh-add` ile ssh-agent'a ekle; yoksa `BatchMode` yüzünden git bağlanamaz.
`$HOME\\.ssh\\config` dosyasına:

    Host {GITEA_HOST}
        HostName {d.gitea_ip}
        Port {d.ssh_port}
        User git
        BatchMode yes
        IdentityFile ~/.ssh/{anahtar}

Sına (ilk bağlantıda parmak izini doğrula; masaüstü açık ve aynı ağda olmalı):

    ssh -T -o BatchMode=no {GITEA_HOST}

## 3. Klon

    git clone git@{GITEA_HOST}:{d.kullanici}/{d.depo}.git "{d.klasor}"
    cd "{d.klasor}"
    git config user.name "{d.git_ad}"
    git config user.email "{d.git_eposta}"

Klon zaten varsa yeniden klonlama ve taşıma (K-0342): `git remote set-url origin git@{GITEA_HOST}:{d.kullanici}/{d.depo}.git`

## 4. Makine adı ve rol

Klonun içinde:

    git config yh.makine {d.makine}
    py -3 yh.py ekip kip uye
    py -3 kur_kullanici.py --katilim

## 5. Test

    py -3 -m unittest discover -s tests -t .
    uvx ruff check .
    uvx --python 3.12 mypy motor

## 6. Başlat

Klonda Claude Code'u aç, `/yh-kos` yaz. İlk görevler: {gorevler}.
"""
