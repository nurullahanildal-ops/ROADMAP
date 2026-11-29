"""Ekleme önerisi (EKL-KUR-6c): hat aşamalarına skill adayı ve proje yapısına uygun skill / MCP.

Salt okuma: dosya yazılmaz, ağ açılmaz, kurulum yapılmaz. Dış arama yalnız komut metni olarak verilir
(`[arastirma] ag`: kapali = verilmez, izinli = çalıştırılır, sor = önce kişiye); kurulum her zaman kişiye sorulur.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import arac
from .ayar import Ayar

# yapı işareti -> (tür, ad, neden)
YAPI = {
    "web": ("mcp", "playwright", "web arayüzü var, tarayıcıda deneme için"),
    "github": ("mcp", "github", "proje GitHub'da, sorun ve çekme isteği işleri için"),
}


@dataclass(frozen=True)
class Oneri:
    tur: str  # "skill" | "mcp"
    ad: str
    neden: str


def hat_adaylari(ayar: Ayar, kurulu: list[str] | None = None) -> list[Oneri]:
    """Hat aşaması başına kurulu skill'i olmayan aşama = yazılacak skill adayı (`kapanis` sabit, aday değil).

    `kurulu`: verilmezse skill kökleri taranır; eşleşme `hat.skill_puani` ile (aşama başlığı ↔ skill adı + açıklaması).
    """
    from . import hat

    skiller = hat.kurulu_skiller(hat.skill_kokleri(ayar)) if kurulu is None else None
    metinler = [f"{s.ad} {s.ad.replace('-', ' ')} {s.aciklama}" for s in skiller] if skiller is not None else list(kurulu or [])
    sonuc = []
    for kod, baslik in hat.asamalar(ayar):
        if kod == "kapanis":
            continue
        if not any(hat.skill_puani(baslik, m) > 0 for m in metinler):
            sonuc.append(Oneri("skill", kod, f"hat aşaması «{baslik}» için kurulu skill yok"))
    return sonuc


def yapi_isaretleri(ayar: Ayar) -> set[str]:
    isaret = {"web"} if arac._altyapi(ayar) else set()
    if (ayar.kok / ".github").is_dir() or _github_uzak(ayar.kok):
        isaret.add("github")
    return isaret


def _github_uzak(kok: Path) -> bool:
    try:
        return "github.com" in (kok / ".git" / "config").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def yapi_onerileri(ayar: Ayar) -> list[Oneri]:
    """Yapıya uyan ama projede zaten açık olmayan skill / MCP. Kurulu olanı yeniden önermez."""
    mevcut = {ad.lower().split("@")[0] for _, ad in arac._projedeki(ayar)}
    return [Oneri(t, a, n) for k in sorted(yapi_isaretleri(ayar)) for t, a, n in [YAPI[k]] if a not in mevcut]


def arama_satiri(ayar: Ayar, sorgu: str) -> str:
    ag = str(ayar.ham.get("arastirma", {}).get("ag", "sor"))
    if ag == "kapali" or not sorgu.strip():
        return "dış arama: ağ kapalı ([arastirma] ag = kapali); yalnız yerel öneriler" if ag == "kapali" else ""
    once = "çalıştır" if ag == "izinli" else "önce kişiye sor (ağ + npx indirir), sonra çalıştır"
    return f'dış arama: npx skills find "{sorgu[:80]}"  ({once})'


def metin(ayar: Ayar, kurulu: list[str] | None = None) -> str:
    hat_o, yapi_o = hat_adaylari(ayar, kurulu), yapi_onerileri(ayar)
    if not hat_o and not yapi_o:
        return "ekleme önerisi: yok"
    st = [f"ekleme önerisi: {len(hat_o)} hat skill adayı, {len(yapi_o)} yapıya uygun araç"]
    st += [f"  skill adayı {o.ad}: {o.neden}" for o in hat_o]
    st += [f"  {o.tur} {o.ad}: {o.neden}" for o in yapi_o]
    sorgu = " ".join(o.ad for o in yapi_o) or " ".join(o.ad for o in hat_o[:3])
    if (a := arama_satiri(ayar, sorgu)):
        st.append(a)
    st.append("kurulum kişiye: yazılmaz, hiçbiri kendiliğinden kurulmaz; kişi onaylarsa kendisi kurar")
    return "\n".join(st)
