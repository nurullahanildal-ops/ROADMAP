"""Keşif git durumu satırı ve kurulum planı düğmeleri (MOT-BAS-36b, F-0027, K-0134).

Salt okuma: ağ yok (`fetch` yapılmaz; önde / geride yerel izleme dalına göre), projeye yazmaz, hiçbir şey kurmaz.
Düğme = kurulum planındaki seçenekli soru (§22 madde 8): gerçek cevaplar + öneri. Commit, push, araç kurulumu kişiye sorulur.
"""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import is_agaci, koruma, saglayici, sahiplik, toplama_arac
from .git import _git, onek

OTURUM_TAZE_SN = 30 * 60  # bundan yeni yazılmış oturum kaydı "açık olabilir" sayılır


def _cikti(kok: Path, *argv: str) -> str:
    return _git(kok, *argv) or ""


def _altmoduller(kok: Path, tepe: Path) -> dict[str, int]:
    """.gitmodules'taki alt modüller (alt klasör projesinde yalnız o klasörünkiler); `bos` = içi çekilmemiş."""
    if not (tepe / ".gitmodules").is_file():
        return {"sayi": 0, "bos": 0}
    cikti = _cikti(kok, "config", "-f", str(tepe / ".gitmodules"), "-z", "--get-regexp", r"^submodule\..*\.path$")
    on = onek(kok)
    yollar = [k.partition("\n")[2] for k in cikti.split("\0") if "\n" in k]
    yollar = [y for y in yollar if y.startswith(on)]
    return {"sayi": len(yollar), "bos": sum(1 for y in yollar if not (tepe / y / ".git").exists())}


def _lfs(kok: Path, tepe: Path) -> dict[str, Any]:
    """.gitattributes dosyalarındaki `filter=lfs` desen sayısı; desen varsa git-lfs eklentisi çalışıyor mu."""
    liste = _cikti(kok, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ":(glob)**/.gitattributes")
    dosyalar = {tepe / ".gitattributes", *(kok / y for y in liste.split("\0") if y)}
    desen = 0
    for d in dosyalar:
        try:
            satirlar = d.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        desen += sum(1 for s in satirlar if not s.lstrip().startswith("#") and "filter=lfs" in s.split()[1:])
    return {"desen": desen, "arac": bool(desen) and _git(kok, "lfs", "version") is not None}


def _index_kilidi(kok: Path, simdi: float) -> int | None:
    """`index.lock` varsa yaşı (dakika). Silinmez: süren bir git işlemi ya da yarıda kalmış bir kilit olabilir."""
    yol = _cikti(kok, "rev-parse", "--git-path", "index.lock").strip()
    if not yol:
        return None
    try:
        return max(0, int((simdi - (kok / yol).stat().st_mtime) // 60))
    except OSError:
        return None


def _ayni(a: Path, b: Path) -> bool:
    return os.path.normcase(a.resolve()) == os.path.normcase(b.resolve())


def _agaclar(kok: Path, tepe: Path, simdi: float) -> dict[str, int]:
    """Ana ağaç ve bu ağaç dışındaki worktree'ler: `yabanci` (yh'nin açmadığı), `kilitli`, `kayip` (klasörü yok), `canli_is`
    (işareti taze yh iş ağacı: başka bir oturum orada çalışıyor)."""
    s = {"yabanci": 0, "kilitli": 0, "kayip": 0, "canli_is": 0}
    for blok in _cikti(kok, "worktree", "list", "--porcelain").split("\n\n")[1:]:  # ilk blok ana ağaç
        alan = dict(satir.partition(" ")[::2] for satir in blok.splitlines() if satir)
        if "worktree" not in alan:
            continue
        wt = Path(alan["worktree"])
        if _ayni(wt, tepe):
            continue
        yh = alan.get("branch", "").startswith(f"refs/heads/{is_agaci.DAL_ONEK}")
        if not yh:
            s["yabanci"] += 1
            s["kilitli"] += "locked" in alan
            s["kayip"] += not wt.is_dir()
            continue
        isaret = is_agaci.isaret_oku(wt) or {}
        son = isaret.get("son")
        s["canli_is"] += isinstance(son, int | float) and simdi - son < is_agaci.BAYAT_SN
    return s


def _oturumlar(kok: Path, simdi: float) -> int:
    """Bu klasörde son `OTURUM_TAZE_SN` içinde yazılmış, bu oturuma ait olmayan Claude oturum kaydı sayısı.
    Yalnız dosya adı ve değişme zamanı okunur; içerik açılmaz."""
    ad, ben = saglayici.proje_adi(kok.resolve()), sahiplik.kimlik()
    bulunan: set[str] = set()
    for taban in saglayici.kayit_tabanlari():
        try:
            for y in (taban / ad).glob("*.jsonl"):
                if y.stem != ben and simdi - y.stat().st_mtime < OTURUM_TAZE_SN:
                    bulunan.add(y.stem)
        except OSError:
            continue
    return len(bulunan)


def git_durumu(kok: Path, simdi: float | None = None) -> dict[str, Any]:
    """{depo, dal, dal_sayisi, kaydedilmemis, stash, uzaklar, izleme, onde, geride, altmodul, lfs, index_kilidi,
    agaclar, oturum}. Git yoksa `depo` False."""
    if not _cikti(kok, "rev-parse", "--git-dir").strip():
        return {"depo": False}
    simdi = time.time() if simdi is None else simdi
    kilit = _index_kilidi(kok, simdi)  # `status`tan önce: kendi kilidimiz sayılmasın
    tepe = Path(_cikti(kok, "rev-parse", "--show-toplevel").strip() or kok)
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
        "altmodul": _altmoduller(kok, tepe),  # MOT-DVR-6a
        "lfs": _lfs(kok, tepe),
        "index_kilidi": kilit,
        "agaclar": _agaclar(kok, tepe, simdi),
        "oturum": _oturumlar(kok, simdi),
    }


def git_satiri(d: dict[str, Any]) -> str:
    """Keşif satırı: dal, kaydedilmemiş iş, stash, uzak depo durumu; varsa alt modül, LFS, index.lock, yabancı
    worktree ve başka oturum."""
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
    return "**Git:** " + " · ".join([*parca, *_risk_parcalari(d)])


def _risk_parcalari(d: dict[str, Any]) -> list[str]:
    parca: list[str] = []
    alt = d["altmodul"]
    if alt["sayi"]:
        parca.append(f"submodule {alt['sayi']}" + (f" ({alt['bos']} çekilmemiş)" if alt["bos"] else ""))
    if d["lfs"]["desen"]:
        parca.append(f"LFS {d['lfs']['desen']} desen" + ("" if d["lfs"]["arac"] else " (git-lfs yok)"))
    if d["index_kilidi"] is not None:
        parca.append(f"index.lock var ({d['index_kilidi']} dk): süren git işlemi ya da kalıntı, silinmedi")
    a = d["agaclar"]
    if a["yabanci"]:
        ek = [f"{a[k]} {ad}" for k, ad in (("kilitli", "kilitli"), ("kayip", "klasörü yok")) if a[k]]
        parca.append(f"yabancı worktree {a['yabanci']}" + (f" ({', '.join(ek)})" if ek else ""))
    baska = []
    if d["oturum"]:
        baska.append(f"{d['oturum']} Claude kaydı son {OTURUM_TAZE_SN // 60} dk")
    if a["canli_is"]:
        baska.append(f"{a['canli_is']} canlı yh iş ağacı")
    if baska:
        parca.append("başka oturum olabilir: " + ", ".join(baska))
    return parca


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
