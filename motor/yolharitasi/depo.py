"""MOT-HRT-33e (F-0026): GitHub'da gizli (private) depo aç ve uzak bağlantı kur; gh yoksa Türkçe adımlar.

Sınama (`yh depo`, salt okur, ağa çıkmaz): git deposu mu, koşu sürüyor mu, uzak zaten var mı, `gh` kurulu mu, depo adı.
Uygulama (`yh depo ac`): yalnız `gh repo create <ad> --private --source <kök> --remote <uzak>`; `--public` /
`--internal` / `--push` hiç yok. Commit gönderilmez: gönderim ayrı iş (`yh push`). Soru sorulmaz (`GH_PROMPT_DISABLED=1`,
`GIT_TERMINAL_PROMPT=0`): giriş yoksa hata döner, koşu takılmaz. Başarıda uzağın eklendiği git'ten doğrulanır.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass

from .ayar import Ayar
from .hata import YhHata

AD_DESEN = re.compile(r"^(?:[A-Za-z0-9-]{1,39}/)?[A-Za-z0-9._-]{1,100}$")
YASAK = ("--public", "--internal", "--push", "--clone", "-c")
_TR = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")

ADIMLAR = (
    "GitHub CLI (gh) bulunamadı. Gizli depoyu elle açmak için:\n"
    "1. gh kur: https://cli.github.com (Windows: `winget install --id GitHub.cli`), sonra terminali yeniden aç.\n"
    "2. Giriş yap: `gh auth login` (GitHub.com, HTTPS, tarayıcıyla).\n"
    "3. Yeniden dene: Özel depo aç düğmesi ya da `yh depo ac`.\n"
    "gh kurmadan: github.com/new sayfasında depoyu Private seçerek aç (README ekleme), sonra bu klasörde\n"
    "   `git remote add {uzak} https://github.com/<kullanıcı>/{ad}.git`"
)


@dataclass
class Durum:
    ad: str = ""
    uzak: str = "origin"
    gh: str = ""  # gh yolu; boşsa kurulu değil
    var: str = ""  # zaten var olan uzak adı
    neden: str = ""

    @property
    def hazir(self) -> bool:
        return not self.neden and bool(self.gh)


def gh_yolu() -> str:
    """Kurulu GitHub CLI yolu; yoksa boş."""
    return shutil.which("gh") or ""


def ad_uret(ham: str) -> str:
    """Klasör adından GitHub depo adı: Türkçe harf sadeleşir, izin dışı karakter `-` olur."""
    s = ham.translate(_TR)
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-.")
    s = re.sub(r"-{2,}", "-", s)
    return s[:100] or "proje"


def _g(ayar: Ayar, *a: str) -> tuple[int, str, str]:
    from . import birlestir

    return birlestir._g(ayar, *a)


def sina(ayar: Ayar, ad: str = "") -> Durum:
    """Salt okur: git'e yazmaz, gh çağırmaz, ağa çıkmaz."""
    from . import gonder

    kos = ayar.ham.get("kos", {})
    d = Durum(uzak=str(kos.get("uzak") or "origin"))
    if n := gonder._kapali_neden(ayar):
        d.neden = n
        return d
    rc, c, _ = _g(ayar, "remote")
    uzaklar = c.split() if rc == 0 else []
    if uzaklar:
        d.var = d.uzak if d.uzak in uzaklar else uzaklar[0]
        rc, url, _ = _g(ayar, "remote", "get-url", d.var)
        d.neden = f"uzak depo zaten var ({d.var}{': ' + url if rc == 0 and url else ''})"
        return d
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,60}", d.uzak) or d.uzak.startswith("-"):
        d.neden = f"`[kos] uzak` adı geçersiz: {d.uzak!r}"
        return d
    d.ad = ad.strip() or str(kos.get("depo_ad") or "") or ad_uret(ayar.kok.name)
    if not AD_DESEN.fullmatch(d.ad) or d.ad.startswith(("-", ".")):
        d.neden = f"depo adı geçersiz: {d.ad!r} (yalnız harf, rakam, `.`, `_`, `-`)"
        return d
    d.gh = gh_yolu()
    return d


def adimlar(d: Durum) -> str:
    return ADIMLAR.format(uzak=d.uzak, ad=d.ad.split("/")[-1] or "<depo>")


def metin(d: Durum) -> str:
    if d.neden:
        return f"Özel depo kapalı: {d.neden}."
    if not d.gh:
        return adimlar(d)
    return (
        f"Hazır: GitHub'da gizli depo `{d.ad}` açılacak, bu klasöre `{d.uzak}` adıyla bağlanacak.\n"
        f"Herkese açık depo açılmaz; commit gönderilmez (sonra Push et).\n"
        f"Uygulamak için: yh depo ac"
    )


def komut(d: Durum, kok: str) -> list[str]:
    """gh komutu; `--private` hep var, açık depo ya da gönderim bayrağı asla girmez (girerse YhHata)."""
    k = ["repo", "create", d.ad, "--private", "--source", kok, "--remote", d.uzak]
    if (
        any(p in YASAK for p in k) or k.count("--private") != 1 or not AD_DESEN.fullmatch(d.ad)
        or d.ad.startswith("-") or d.uzak.startswith("-")
    ):
        raise YhHata("gh komutunda açık depo ya da gönderim izi var: durduruldu")
    return k


def _ret_metni(cikti: str) -> str:
    k = cikti.lower()
    if "gh auth login" in k or "not logged" in k or "authentication" in k or "401" in k:
        return "GitHub'a giriş yok: terminalde `gh auth login` ile giriş yap, sonra yeniden dene"
    if "name already exists" in k or "already exists" in k:
        return "GitHub hesabında bu adda depo zaten var: başka ad ver (`yh depo ac --ad <ad>`)"
    if "could not resolve" in k or "connect" in k or "timeout" in k or "network" in k:
        return "GitHub'a ulaşılamadı: ağ bağlantısını denetle"
    ilk = next((s.strip() for s in cikti.splitlines() if s.strip()), "")
    return f"gh repo create başarısız: {ilk[:200]}" if ilk else "gh repo create başarısız"


def uygula(ayar: Ayar, ad: str = "") -> str:
    """Kapalı neden varsa ya da gh yoksa hiçbir şey yapılmaz (YhHata). Başarıda uzak git'ten doğrulanır."""
    d = sina(ayar, ad)
    if d.neden:
        raise YhHata(metin(d))
    if not d.gh:
        raise YhHata(adimlar(d))
    k = komut(d, str(ayar.kok))
    ortam = {**os.environ, "GH_PROMPT_DISABLED": "1", "GIT_TERMINAL_PROMPT": "0", "NO_COLOR": "1"}
    try:
        r = subprocess.run(
            [d.gh, *k], cwd=ayar.kok, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120, env=ortam,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise YhHata(f"Özel depo açılamadı: {e}") from e
    if r.returncode != 0:
        raise YhHata(f"Özel depo açılamadı: {_ret_metni(r.stderr + chr(10) + r.stdout)}.")
    rc, url, _ = _g(ayar, "remote", "get-url", d.uzak)
    if rc != 0 or not url:
        raise YhHata(
            f"gh depoyu açtı ama `{d.uzak}` uzak bağlantısı görünmüyor: "
            f"`git remote add {d.uzak} <adres>` ile elle ekle ({(r.stdout or r.stderr).strip()[:200]})"
        )
    return f"Gizli depo açıldı: {d.ad} → {d.uzak} ({url}). Commit gönderilmedi: sıradaki adım Push et."
