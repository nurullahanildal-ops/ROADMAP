"""Keşif git durumu satırı ve kurulum planı düğmeleri (MOT-BAS-36b, F-0027, K-0134).

Salt okuma: ağ yok (`fetch` yapılmaz; önde / geride yerel izleme dalına göre), projeye yazmaz, hiçbir şey kurmaz.
Düğme = kurulum planındaki seçenekli soru (§22 madde 8): gerçek cevaplar + öneri. Commit, push, araç kurulumu kişiye sorulur.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import koruma, toplama_arac
from .git import _git


def _cikti(kok: Path, *argv: str) -> str:
    return _git(kok, *argv) or ""


def git_durumu(kok: Path) -> dict[str, Any]:
    """{depo, dal, dal_sayisi, kaydedilmemis, stash, uzaklar, izleme, onde, geride}. Git yoksa `depo` False."""
    if not _cikti(kok, "rev-parse", "--git-dir").strip():
        return {"depo": False}
    dal = _cikti(kok, "rev-parse", "--abbrev-ref", "HEAD").strip()
    dallar = [s for s in _cikti(kok, "branch", "--format=%(refname:short)").splitlines() if s.strip()]
    degisen = [s for s in _cikti(kok, "status", "--porcelain", "-uall").splitlines() if s.strip()]
    stash = [s for s in _cikti(kok, "stash", "list").splitlines() if s.strip()]
    uzaklar = [s.strip() for s in _cikti(kok, "remote").splitlines() if s.strip()]
    izleme = _cikti(kok, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip()
    onde = geride = 0
    if izleme:
        sayi = _cikti(kok, "rev-list", "--left-right", "--count", "@{u}...HEAD").split()
        if len(sayi) == 2 and all(x.isdigit() for x in sayi):
            geride, onde = int(sayi[0]), int(sayi[1])
    return {
        "depo": True,
        "dal": "" if dal == "HEAD" else dal,
        "dal_sayisi": len(dallar),
        "kaydedilmemis": len(degisen),
        "stash": len(stash),
        "uzaklar": uzaklar,
        "izleme": izleme,
        "onde": onde,
        "geride": geride,
        "commit_kurali": koruma.kurulum_sorusu(kok),  # MOT-BAS-128
    }


def git_satiri(d: dict[str, Any]) -> str:
    """Keşif satırı: dal, kaydedilmemiş iş, stash, uzak depo durumu."""
    if not d.get("depo"):
        return "**Git:** depo yok"
    parca = [f"dal {d['dal'] or 'ayrık HEAD'} ({d['dal_sayisi']} dal)", f"kaydedilmemiş {d['kaydedilmemis']}"]
    if d["stash"]:
        parca.append(f"stash {d['stash']}")
    if not d["uzaklar"]:
        parca.append("uzak depo yok")
    elif not d["izleme"]:
        parca.append(f"uzak: {', '.join(d['uzaklar'][:3])} · bu dal izlenmiyor")
    else:
        parca.append(f"uzak: {d['izleme']} · önde {d['onde']} · geride {d['geride']} (son fetch'e göre)")
    return "**Git:** " + " · ".join(parca)


def dugmeler(d: dict[str, Any], araclar: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kurulum planı soruları: {konu, soru, secenekler, oneri}. Hiçbiri kendiliğinden uygulanmaz."""
    sonuc: list[dict[str, Any]] = []
    if d.get("depo"):
        if d["kaydedilmemis"]:
            sonuc.append({
                "konu": "kaydedilmemis",
                "soru": f"{d['kaydedilmemis']} dosyada kaydedilmemiş iş var; kurulumdan önce ne olsun?",
                "secenekler": [
                    "Kurulumdan önce commit'le",
                    "Olduğu gibi bırak, kurulum ayrı commit olsun",
                    "Toplama adımına bırak",
                ],
                "oneri": "Kurulumdan önce commit'le",
            })
        if d["dal_sayisi"] > 1 or d["stash"]:
            sonuc.append({
                "konu": "dallar",
                "soru": f"{d['dal_sayisi']} dal, {d['stash']} stash var; dağınık iş toplansın mı?",
                "secenekler": ["Kurulumdan sonra toplama adımı", "Şimdilik dokunma"],
                "oneri": "Kurulumdan sonra toplama adımı",
            })
        if not d["uzaklar"]:
            sonuc.append({
                "konu": "uzak",
                "soru": "Uzak depo yok; iş yalnız bu makinede. Yedek için uzak depo eklensin mi?",
                "secenekler": ["Ekle (adresi ben veririm)", "Yerel kalsın"],
                "oneri": "Ekle (adresi ben veririm)",
            })
        elif d["onde"]:
            sonuc.append({
                "konu": "push",
                "soru": f"{d['onde']} commit uzak depoya gönderilmemiş; gönderilsin mi?",
                "secenekler": ["Kurulumdan önce gönder", "Sonra, ben gönderirim"],
                "oneri": "Kurulumdan önce gönder",
            })
        if d.get("commit_kurali"):  # MOT-BAS-128: proje kuralı commit'i soruyorsa yh kendiliğinden commit atmaz
            sonuc.append({
                "konu": "oto_commit",
                "soru": f"Proje kuralı commit'i kişiye soruyor ({d['commit_kurali']}); yh biten işi kendisi commit'lesin mi?",
                "secenekler": [
                    "Hayır, commit'i ben yaparım (`[commit] oto = false`)",
                    "Evet, kural yh için gevşesin (`[commit] oto = true`, her_zaman_sor'dan commit çıkar)",
                ],
                "oneri": "Hayır, commit'i ben yaparım (`[commit] oto = false`)",
            })
    eksik = [a for a in araclar if not a["var"]]
    if eksik:
        git_yok = any(a["ad"] == "git" for a in eksik)
        sonuc.append({
            "konu": "arac",
            "soru": "Eksik araç: " + ", ".join(a["ad"] for a in eksik) + ". Kurulsun mu? (onaysız kurulmaz)",
            "secenekler": ["Kur (adımları göster, onayımla)", "Kurma, gerekince sor"],
            "oneri": "Kur (adımları göster, onayımla)" if git_yok else "Kurma, gerekince sor",
            "kurulum": [f"{a['ad']}: {a['kurulum']}" for a in eksik],
        })
    return sonuc


def dugme_satirlari(dg: list[dict[str, Any]]) -> list[str]:
    if not dg:
        return ["**Kurulum düğmeleri:** — (git temiz, araçlar tam)"]
    st = ["**Kurulum düğmeleri** (plan sorusu; seçilmeden bir şey yapılmaz):"]
    for s in dg:
        sec = " · ".join(f"[{x}]" for x in s["secenekler"])
        st.append(f"- {s['soru']} {sec} · öneri: {s['oneri']}")
    return st


def kesif_satirlari(kok: Path, bul: Callable[[str], str | None] = shutil.which) -> list[str]:
    d = git_durumu(kok)
    return [git_satiri(d), *dugme_satirlari(dugmeler(d, toplama_arac.denetle(bul)))]


OZET_OLAYI = "kosu_sonu_bir_kez"


def sonu_ozeti_bir_kez(ayar: Any, an: str) -> list[str]:
    """Koşu sonu özeti bir kez (MOT-BAS-36c): `an` = "kurulum" (yh init sonrası) ya da "ilk_kosu" (ilk koşu sonu).
    Aynı an için ikinci çağrı boş döner; özet `kos.sonu_ozeti` + `kos.sonu_bolumleri` ile aynı satırlar. Boş özette
    bile an işaretlenir (gösterilecek bir şey yoktu, yine bir kez). Satır yoksa liste boş."""
    from . import kos, olay

    if any(k.get("olay") == OZET_OLAYI and k.get("an") == an for k in olay.oku(ayar.durum_dizini)):
        return []
    satirlar = kos.sonu_bolumleri(kos.sonu_ozeti(ayar))
    olay.yaz(ayar.durum_dizini, OZET_OLAYI, an=an, satir=sum(1 for s in satirlar if s.startswith("- ")))
    if not satirlar:
        return []
    bas = "Kurulum sonrası özet" if an == "kurulum" else "İlk koşu sonu özeti"
    return [f"# {bas} (bir kez gösterilir)", *satirlar]


def ilk_kosu_mu(ayar: Any) -> bool:
    """İlk koşu bitti ve ikincisi bitmedi mi? `kos_sur_bitti` sayılır; motor değişince yeniden başlama sayılmaz."""
    from . import olay

    biten = [
        k for k in olay.oku(ayar.durum_dizini)
        if k.get("olay") == "kos_sur_bitti" and not str(k.get("neden") or "").startswith("motor kodu değişti")
    ]
    return len(biten) == 1
