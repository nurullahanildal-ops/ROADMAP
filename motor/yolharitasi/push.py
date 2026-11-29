"""MOT-HRT-33d (F-0026): ana dalı uzak depoya gönder; force hiç yok.

Sınama (`yh push`, salt okur, ağa çıkmaz): uzak depo, ana dal, uzağın bilinen ucuna göre önde / geride commit sayısı.
Kapalı: git yok ya da depo değil, koşu sürüyor, yarım birleştirme, uzak depo yok, ana dal yok, ana dala birleşmemiş
gece dalı var, uzak önde (yerelde olmayan commit), gönderilecek commit yok.
Uygulama (`yh push uygula`): yalnız `git push <uzak> refs/heads/<ana>:refs/heads/<ana>`; refspec'te `+` yok,
`--force` / `--force-with-lease` / `--mirror` / `--delete` yok. Uzak ileri sarılamıyorsa git reddeder; ret Türkçe anlatılır.
Parola sorulmaz (`GIT_TERMINAL_PROMPT=0`): kimlik yoksa hata döner, koşu takılmaz.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass

from . import birlestir
from .ayar import Ayar
from .hata import YhHata

YASAK = ("--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror", "--delete", "-d", "--prune")


@dataclass
class Durum:
    uzak: str = ""
    dal: str = ""
    onde: int = 0
    geride: int = 0
    ilk: bool = False  # uzakta bu dal hiç yok: ilk gönderim
    neden: str = ""

    @property
    def hazir(self) -> bool:
        return not self.neden and self.onde > 0


def _g(ayar: Ayar, *a: str) -> tuple[int, str, str]:
    return birlestir._g(ayar, *a)


def uzak_sec(ayar: Ayar) -> str:
    """`[kos] uzak` ayarı, yoksa `origin`, yoksa ilk uzak; uzak yoksa boş."""
    rc, c, _ = _g(ayar, "remote")
    uzaklar = c.split() if rc == 0 else []
    ad = str(ayar.ham.get("kos", {}).get("uzak") or "")
    for aday in ([ad] if ad else []) + ["origin"]:
        if aday in uzaklar:
            return aday
    return "" if ad else (uzaklar[0] if uzaklar else "")


def _say(ayar: Ayar, aralik: str) -> int:
    rc, c, _ = _g(ayar, "rev-list", "--count", aralik)
    return int(c) if rc == 0 and c.isdigit() else 0


def sina(ayar: Ayar) -> Durum:
    """Salt okur: git'e yazmaz, ağa çıkmaz. Uzağın ucu son `fetch`teki bilinen hâlidir (`refs/remotes/<uzak>/<dal>`)."""
    from . import gonder

    d = Durum()
    if n := gonder._kapali_neden(ayar):
        d.neden = n
        return d
    d.uzak = uzak_sec(ayar)
    if not d.uzak:
        ad = str(ayar.ham.get("kos", {}).get("uzak") or "")
        d.neden = f"`{ad}` adlı uzak depo yok" if ad else "uzak depo yok: önce Özel depo aç"
        return d
    d.dal = birlestir.ana_dal(ayar)
    if not d.dal:
        d.neden = "ana dal (main / master) bulunamadı"
        return d
    if kalan := birlestir.birlesmemis(ayar, d.dal):
        d.neden = f"gece dalı ana dala birleşmedi ({', '.join(kalan)}): önce Ana dala birleştir"
        return d
    iz = f"refs/remotes/{d.uzak}/{d.dal}"
    if birlestir._var(ayar, iz):
        d.onde = _say(ayar, f"{iz}..refs/heads/{d.dal}")
        d.geride = _say(ayar, f"refs/heads/{d.dal}..{iz}")
    else:
        d.ilk = True
        d.onde = _say(ayar, f"refs/heads/{d.dal}")
    if d.geride:
        d.neden = (
            f"uzak depoda ana dalda olmayan {d.geride} commit var: zorla gönderme yapılmaz; "
            f"önce `git pull {d.uzak} {d.dal}` ile al, sonra yeniden dene"
        )
    elif not d.onde:
        d.neden = "gönderilecek commit yok"
    return d


def metin(d: Durum) -> str:
    if d.neden:
        return f"Push kapalı: {d.neden}."
    hedef = f"{d.uzak}/{d.dal}"
    ilk = " (uzakta bu dal yok: ilk gönderim)" if d.ilk else ""
    return (
        f"Hazır: {d.dal} → {hedef}, {d.onde} commit gönderilecek{ilk}. Zorla gönderme yok.\n"
        f"Uygulamak için: yh push uygula"
    )


def komut(d: Durum) -> list[str]:
    """Gönderim komutu; force bayrağı ya da `+` refspec asla girmez (girerse YhHata)."""
    ref = f"refs/heads/{d.dal}"
    k = ["push", "--porcelain", d.uzak, f"{ref}:{ref}"]
    if any(p in YASAK for p in k) or "+" in k[3] or d.uzak.startswith("-") or not d.uzak or not d.dal:
        raise YhHata("push komutunda zorla gönderme izi var: durduruldu")
    return k


def _ret_metni(cikti: str) -> str:
    k = cikti.lower()
    if "non-fast-forward" in k or "fetch first" in k or "rejected" in k:
        return "uzak depo önde, git ileri saramadı: zorla gönderme yapılmaz; önce `git pull` ile al, sonra yeniden dene"
    if "authentication" in k or "permission denied" in k or "could not read username" in k or "403" in k:
        return "kimlik doğrulanamadı: uzak depoya giriş izni yok (parola sorulmaz)"
    if "could not resolve host" in k or "unable to access" in k or "does not appear to be a git repository" in k:
        return "uzak depoya ulaşılamadı: adres ya da ağ"
    ilk = next((s.strip() for s in cikti.splitlines() if s.strip()), "")
    return f"git push başarısız: {ilk[:200]}" if ilk else "git push başarısız"


def uygula(ayar: Ayar) -> str:
    """Kapalı neden varsa hiçbir şey yapılmaz (YhHata). Başarıda uzağın yeni ucu doğrulanır."""
    d = sina(ayar)
    if d.neden:
        raise YhHata(metin(d))
    k = komut(d)
    ortam = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        r = subprocess.run(
            ["git", *k], cwd=ayar.kok, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=180, env=ortam,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise YhHata(f"Push yapılamadı: {e}") from e
    if r.returncode != 0:
        raise YhHata(f"Push yapılamadı: {_ret_metni(r.stderr + chr(10) + r.stdout)}. Hiçbir şey değişmedi.")
    yerel = birlestir._sha(ayar, f"refs/heads/{d.dal}")
    uzak = birlestir._sha(ayar, f"refs/remotes/{d.uzak}/{d.dal}")
    s = [f"Gönderildi: {d.dal} → {d.uzak}/{d.dal}, {d.onde} commit ({yerel[:7]}). Zorla gönderme yapılmadı."]
    if uzak and uzak != yerel:
        s.append("Uyarı: uzağın bilinen ucu yerelle aynı görünmüyor; `git fetch` ile denetle.")
    return "\n".join(s)
