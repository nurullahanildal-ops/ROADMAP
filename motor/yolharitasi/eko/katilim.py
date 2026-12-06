"""EKO-GIT-7b: laptop katılım devir kartı şablonu.

`katilim_karti` yalnız metin üretir: dosya, ağ ve komut yok. Verilmeyen değer kartta `<…>` olarak kalır; gerçek
değerlerle kartı EKO-KTL-1b üretir. Kimlik ve adres adımları TASARIM §32 "Hesap ve SSH", denetim `ortam.katilim_denetle`.
Karta parola, token ya da özel anahtar yazılmaz.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from yolharitasi.ortam import GITEA_HOST, GITEA_PORT, KATILIM_MAKINE

BASLIK = "LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT."


@dataclass(frozen=True)
class KatilimDegerleri:
    gitea_ip: str = "<masaüstü LAN IP>"
    kullanici: str = "<Gitea kullanıcısı>"
    git_ad: str = "<git adı>"
    git_eposta: str = "<git e-postası>"
    depo: str = "yol-haritasi"
    klasor: str = r"C:\Projeler\yol-haritasi"
    makine: str = KATILIM_MAKINE
    ilk_gorevler: Sequence[str] = ("EKO-KTL-2a", "EKO-KTL-2b", "EKO-KTL-3a")


def katilim_karti(d: KatilimDegerleri | None = None) -> str:
    """Devir kartını md olarak döndürür; ilk satır `BASLIK`."""
    d = d or KatilimDegerleri()
    anahtar = f"id_gitea_{d.makine}"
    gorevler = ", ".join(d.ilk_gorevler)
    return f"""{BASLIK}

Adımlar sırayla, laptopta PowerShell ile uygulanır.

## Bilgiler

- Gitea adresi: `http://{d.gitea_ip}:3000` (web), SSH portu {GITEA_PORT}
- Depo: `git@{GITEA_HOST}:{d.kullanici}/{d.depo}.git`
- Makine adı: `{d.makine}` · rol: `uye` (masaüstü `ana`)
- Git kimliği: {d.git_ad} · {d.git_eposta}

## 1. Kurulumlar

Windows 11, Git, OpenSSH istemcisi, Python 3.11+, Claude Code ve VS Code gerekir. yh'yi kur, eksikleri denetle
(her kurulum tek tek sorulur):

    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME\\.yol-haritasi"; py -3 "$HOME\\.yol-haritasi\\kur.py"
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
        Port {GITEA_PORT}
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

Klon zaten varsa yeniden klonlama: `git remote set-url origin git@{GITEA_HOST}:{d.kullanici}/{d.depo}.git`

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
