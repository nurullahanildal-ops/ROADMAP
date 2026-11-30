"""Toplama envanteri, git kısmı (MOT-BAS-31a, F-0027): dal, stash, worktree, commit'siz iş.

Salt okuma: yalnız `git` okuma komutları çalışır (for-each-ref, rev-list, diff, log, stash list/show, worktree list, status,
patch-id). Ref, nesne, dosya yazılmaz; tek yazılan yh'nin kendi `_durum/toplama.json`'u (`yaz`), okuma kipinde o da yok.

Her dal için: ana dala göre önde / geride, birleşmiş mi (soy), içeriği ana dalda mı (squash, rebase, cherry-pick: yama
kimliği), uzak izleyiciye göre önde / geride, yaş (uç commit), kendi değiştirdiği dosyalar. Ayrık HEAD hiçbir dalda yoksa
o da dal kalemi olur (kaybolabilecek iş). Kalem no'ları yeniden taramada aynı kalır: kişinin onayı kaybolmaz (TASARIM §28).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata
from .katman import yh_yollari

GIT_TURLER: tuple[str, ...] = ("dal", "stash", "worktree", "commitsiz")
DOSYA_SINIRI = 50  # kalem başına saklanan dosya adı; sayı her zaman tam
_GECERSIZ = re.compile(r"[^A-Za-z0-9._-]+")


def _g(kok: Path, *argv: str, girdi: str | None = None) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), "-c", "core.quotePath=false", *argv],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        input=girdi,
        check=False,
    )
    return r.returncode, r.stdout


def _cikti(kok: Path, *argv: str, girdi: str | None = None) -> str:
    rc, c = _g(kok, *argv, girdi=girdi)
    return c if rc == 0 else ""


def _sayi(kok: Path, aralik: str) -> int:
    c = _cikti(kok, "rev-list", "--count", aralik).strip()
    return int(c) if c.isdigit() else 0


def _ref_var(kok: Path, ref: str) -> bool:
    return _g(kok, "rev-parse", "--verify", "--quiet", ref)[0] == 0


def _yas(zaman: str, simdi: datetime) -> int | None:
    try:
        t = datetime.fromisoformat(zaman.strip())
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=UTC)
    return max(0, (simdi - t).days)


def kalem_no(on: str, ad: str) -> str:
    """Kararlı kalem no: `on.ad`; ad güvenli değilse ya da uzunsa sonuna ad karmasından 6 hane. Desen `[A-Za-z0-9._-]{1,64}`."""
    slug = _GECERSIZ.sub("-", ad).strip("-.") or "x"
    no = f"{on}.{slug}"
    if slug == ad and len(no) <= 64:
        return no
    kar = hashlib.sha1(ad.encode("utf-8")).hexdigest()[:6]
    return f"{on}.{slug[: 64 - len(on) - 8]}.{kar}"


def ana_dal(ayar: Ayar) -> str:
    """Ana dal: `[kos] ana_dal`, yoksa `origin/HEAD`'in gösterdiği, yoksa `main`, `master`, yoksa çalışılan dal."""
    kok = ayar.kok
    ad = str(ayar.ham.get("kos", {}).get("ana_dal") or "")
    if ad and _ref_var(kok, f"refs/heads/{ad}"):
        return ad
    uz = _cikti(kok, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").strip()
    if uz.startswith("origin/") and _ref_var(kok, f"refs/heads/{uz[7:]}"):
        return uz[7:]
    for d in ("main", "master"):
        if _ref_var(kok, f"refs/heads/{d}"):
            return d
    return _cikti(kok, "symbolic-ref", "--quiet", "--short", "HEAD").strip()


def _dosyalar(kok: Path, *argv: str) -> list[str]:
    return [y for y in _cikti(kok, *argv, "-z").split("\0") if y]


def _yama_kimligi(kok: Path, yama: str) -> set[str]:
    if not yama.strip():
        return set()
    return {s.split()[0] for s in _cikti(kok, "patch-id", "--stable", girdi=yama).splitlines() if s.strip()}


def _icerik_anada(kok: Path, ana: str, dal: str, taban: str, dosyalar: list[str]) -> str:
    """Önde commit'i olan dalın işi ana dalda mı (soy dışında): "cherry" (her commit eşi var: rebase / cherry-pick),
    "squash" (dalın toplam yaması ana daldaki bir commit'e eşit), "ayni" (değiştirdiği dosyalar ana dalda birebir aynı);
    hiçbiri değilse ""."""
    cherry = [s for s in _cikti(kok, "cherry", ana, dal).splitlines() if s.strip()]
    if cherry and all(s.startswith("-") for s in cherry):
        return "cherry"
    if taban:
        toplam = _yama_kimligi(kok, _cikti(kok, "diff", "--no-color", "--no-ext-diff", taban, dal))
        if toplam:
            anadaki = _yama_kimligi(kok, _cikti(kok, "log", "-p", "--no-color", "--no-merges", f"{taban}..{ana}"))
            if toplam & anadaki:
                return "squash"
    if dosyalar and _g(kok, "diff", "--quiet", ana, dal, "--", *dosyalar)[0] == 0:
        return "ayni"
    return ""


def _uzak_iz(kok: Path, ad: str, uzak: str) -> dict[str, Any] | None:
    if not uzak or not _ref_var(kok, uzak):
        return None if not uzak else {"ad": uzak, "yok": True}
    return {"ad": uzak, "onde": _sayi(kok, f"{uzak}..{ad}"), "geride": _sayi(kok, f"{ad}..{uzak}")}


def _dal_bilgi(kok: Path, ana: str, ref: str, ad: str, zaman: str, simdi: datetime, uzak: str = "") -> dict[str, Any]:
    onde = _sayi(kok, f"{ana}..{ref}") if ana else 0
    geride = _sayi(kok, f"{ref}..{ana}") if ana else 0
    taban = _cikti(kok, "merge-base", ana, ref).strip() if ana else ""
    dosya = _dosyalar(kok, "diff", "--name-only", taban, ref) if taban else []
    yol = _icerik_anada(kok, ana, ref, taban, dosya) if ana and onde else ""
    if not ana:
        birlesme = ""
    elif onde == 0:
        birlesme = "birlesmis"
    else:
        birlesme = "icerik_anada" if yol else "birlesmemis"
    return {
        "ad": ad,
        "ref": ref,
        "onde": onde,
        "geride": geride,
        "birlesme": birlesme,
        "icerik_yolu": yol,
        "uc": _cikti(kok, "rev-parse", "--short", ref).strip(),
        "zaman": zaman,
        "yas_gun": _yas(zaman, simdi),
        "dosya_sayisi": len(dosya),
        "dosyalar": dosya[:DOSYA_SINIRI],
        "uzak": _uzak_iz(kok, ref, uzak),
    }


def dallar(kok: Path, ana: str, simdi: datetime) -> list[dict[str, Any]]:
    """Ana dal dışındaki yerel dallar, yerel karşılığı olmayan uzak dallar ve hiçbir dalda olmayan ayrık HEAD."""
    sonuc: list[dict[str, Any]] = []
    yerel = _cikti(
        kok, "for-each-ref", "--format=%(refname:short)%09%(committerdate:iso-strict)%09%(upstream:short)", "refs/heads"
    )
    izlenen: set[str] = set()
    for s in yerel.splitlines():
        ad, zaman, uzak = (s.split("\t") + ["", ""])[:3]
        if uzak:
            izlenen.add(uzak)
        if ad and ad != ana:
            sonuc.append(_dal_bilgi(kok, ana, f"refs/heads/{ad}", ad, zaman, simdi, uzak) | {"yer": "yerel"})
    yerel_adlar = {s.split("\t")[0] for s in yerel.splitlines()}
    uzaklar = _cikti(kok, "for-each-ref", "--format=%(refname:short)%09%(committerdate:iso-strict)%09%(symref)", "refs/remotes")
    for s in uzaklar.splitlines():
        ad, zaman, sym = (s.split("\t") + ["", ""])[:3]
        kisa = ad.split("/", 1)[1] if "/" in ad else ad
        if not ad or sym or ad in izlenen or kisa in yerel_adlar:
            continue
        sonuc.append(_dal_bilgi(kok, ana, f"refs/remotes/{ad}", ad, zaman, simdi) | {"yer": "uzak"})
    if _g(kok, "symbolic-ref", "--quiet", "HEAD")[0] != 0 and _ref_var(kok, "HEAD"):
        icinde = _cikti(kok, "for-each-ref", "--contains", "HEAD", "--format=%(refname)", "refs/heads", "refs/remotes")
        if not icinde.strip():
            zaman = _cikti(kok, "log", "-1", "--format=%cI", "HEAD").strip()
            sonuc.append(_dal_bilgi(kok, ana, "HEAD", "(ayrık HEAD)", zaman, simdi) | {"yer": "ayrik"})
    return sonuc


_STASH_DAL = re.compile(r"^(?:WIP on|On) ([^:]+):")


def stashler(kok: Path, ana: str, simdi: datetime) -> list[dict[str, Any]]:
    sonuc: list[dict[str, Any]] = []
    for s in _cikti(kok, "stash", "list", "--format=%gd%x09%H%x09%cI%x09%gs").splitlines():
        ref, sha, zaman, konu = (s.split("\t") + ["", "", ""])[:4]
        if not ref:
            continue
        rc, c = _g(kok, "stash", "show", "--include-untracked", "--name-only", "-z", ref)
        if rc != 0:  # eski git: --include-untracked yok
            c = _cikti(kok, "stash", "show", "--name-only", "-z", ref)
        dosya = [y for y in c.split("\0") if y]
        m = _STASH_DAL.match(konu)
        taban = _cikti(kok, "rev-parse", f"{sha}^1").strip()
        sonuc.append(
            {
                "ad": ref,
                "sha": sha,
                "uc": sha[:7],
                "konu": konu,
                "dal": m.group(1) if m else "",
                "taban_anada": bool(ana and taban and _g(kok, "merge-base", "--is-ancestor", taban, ana)[0] == 0),
                "zaman": zaman,
                "yas_gun": _yas(zaman, simdi),
                "dosya_sayisi": len(dosya),
                "dosyalar": dosya[:DOSYA_SINIRI],
            }
        )
    return sonuc


def _durum(kok: Path, haric: tuple[str, ...] = ()) -> dict[str, list[str]]:
    """`status --porcelain -z`: hazırlanmış, değişmiş, izlenmeyen yollar (ad değişiminde yeni yol); `haric` yollar dışarıda."""
    st: dict[str, list[str]] = {"hazir": [], "degisik": [], "izsiz": []}
    spec = ("--", ".", *(f":(exclude){g}" for g in haric)) if haric else ()
    parca = _cikti(kok, "status", "--porcelain", "-z", "-uall", *spec).split("\0")
    i = 0
    while i < len(parca):
        s = parca[i]
        i += 1
        if len(s) <= 3:
            continue
        x, y, yol = s[0], s[1], s[3:]
        if x in "RC":
            i += 1
        if x == "?":
            st["izsiz"].append(yol)
            continue
        if x not in " !":
            st["hazir"].append(yol)
        if y not in " !":
            st["degisik"].append(yol)
    return st


def worktreeler(kok: Path, ana: str, simdi: datetime) -> list[dict[str, Any]]:
    """Ana çalışma ağacı dışındaki worktree'ler: dal, ayrık mı, kilitli / budanabilir mi, içindeki commit'siz iş."""
    sonuc: list[dict[str, Any]] = []
    bloklar = [b for b in _cikti(kok, "worktree", "list", "--porcelain").replace("\r", "").split("\n\n") if b.strip()]
    for b in bloklar[1:]:  # ilk blok ana çalışma ağacı
        w: dict[str, str] = {}
        for s in b.splitlines():
            k, _, v = s.partition(" ")
            w[k] = v
        yol = w.get("worktree", "")
        dal = w.get("branch", "").removeprefix("refs/heads/")
        var = bool(yol) and Path(yol).is_dir()
        st = _durum(Path(yol)) if var else {"hazir": [], "degisik": [], "izsiz": []}
        tum = sorted(set(st["hazir"]) | set(st["degisik"]) | set(st["izsiz"]))
        zaman = _cikti(kok, "log", "-1", "--format=%cI", w.get("HEAD", "")).strip() if w.get("HEAD") else ""
        sonuc.append(
            {
                "ad": yol,
                "dal": dal,
                "uc": w.get("HEAD", "")[:7],
                "ayrik": "detached" in w,
                "kilitli": "locked" in w,
                "budanabilir": "prunable" in w or not var,
                "onde": _sayi(kok, f"{ana}..{w['HEAD']}") if ana and w.get("HEAD") else 0,
                "zaman": zaman,
                "yas_gun": _yas(zaman, simdi) if zaman else None,
                "commitsiz": len(tum),
                "dosya_sayisi": len(tum),
                "dosyalar": tum[:DOSYA_SINIRI],
            }
        )
    return sonuc


def commitsiz(kok: Path, haric: tuple[str, ...] = ()) -> dict[str, Any]:
    st = _durum(kok, haric)
    tum = sorted(set(st["hazir"]) | set(st["degisik"]) | set(st["izsiz"]))
    return {
        "hazir": len(st["hazir"]),
        "degisik": len(st["degisik"]),
        "izsiz": len(st["izsiz"]),
        "dosya_sayisi": len(tum),
        "dosyalar": tum[:DOSYA_SINIRI],
    }


def envanter(ayar: Ayar, simdi: datetime | None = None) -> dict[str, Any]:
    """Salt okuma git envanteri. Depo değilse ya da git yoksa YhHata."""
    if shutil.which("git") is None:
        raise YhHata("git bulunamadı: envanter çıkarılamaz (yh toplama-arac kurulum adımını söyler)")
    kok = ayar.kok
    if _g(kok, "rev-parse", "--git-dir")[0] != 0:
        raise YhHata(f"git deposu değil: {kok}")
    simdi = simdi or datetime.now(UTC)
    ana = ana_dal(ayar)
    return {
        "ana": ana,
        "dal": dallar(kok, ana, simdi),
        "stash": stashler(kok, ana, simdi),
        "worktree": worktreeler(kok, ana, simdi),
        "commitsiz": commitsiz(kok, tuple(yh_yollari(ayar))),  # MOT-BAS-58: yh'nin kendi dosyaları kişinin işi değil
    }


_BIRLESME = {"birlesmis": "birleşmiş", "icerik_anada": "içeriği ana dalda", "birlesmemis": "birleşmemiş", "": "ana dal yok"}
_ICERIK = {"cherry": "rebase / cherry-pick", "squash": "squash", "ayni": "dosyalar aynı"}


def _yas_metni(g: int | None) -> str:
    return "" if g is None else ("1 günden yeni" if g == 0 else f"{g} gün")


def _dal_ozet(d: dict[str, Any]) -> str:
    p = [f"{d['onde']} önde, {d['geride']} geride", _BIRLESME.get(d["birlesme"], d["birlesme"])]
    if d.get("icerik_yolu"):
        p[-1] += f" ({_ICERIK.get(d['icerik_yolu'], d['icerik_yolu'])})"
    u = d.get("uzak")
    if u:
        p.append(f"uzak {u['ad']} yok" if u.get("yok") else f"uzağa göre {u['onde']} önde, {u['geride']} geride")
    if d.get("yer") == "uzak":
        p.append("yalnız uzakta")
    if d.get("yer") == "ayrik":
        p.append("hiçbir dalda değil")
    p += [_yas_metni(d.get("yas_gun")), f"{d['dosya_sayisi']} dosya"]
    return ", ".join(x for x in p if x)


def kalemler(env: dict[str, Any]) -> list[dict[str, Any]]:
    """Panel kalemleri (TASARIM §28 sözleşmesi). Öneri boş: kalem başına öneri MOT-BAS-33a'nın işi; panel `kisiye` gösterir."""
    k: list[dict[str, Any]] = []
    for d in env["dal"]:
        k.append(
            {
                "id": kalem_no("dal", d["ad"]),
                "tur": "dal",
                "ad": d["ad"],
                "ozet": _dal_ozet(d),
                "oneri": "",
                "neden": "",
                "ayrinti": d,
            }
        )
    for s in env["stash"]:
        ozet = ", ".join(
            x
            for x in [
                f"dal {s['dal']}" if s["dal"] else "",
                _yas_metni(s["yas_gun"]),
                f"{s['dosya_sayisi']} dosya",
                "" if s["taban_anada"] else "tabanı ana dalda değil",
            ]
            if x
        )
        k.append(
            {
                "id": kalem_no("stash", s["uc"]),
                "tur": "stash",
                "ad": f"{s['ad']} {s['konu']}".strip(),
                "ozet": ozet,
                "oneri": "",
                "neden": "",
                "ayrinti": s,
            }
        )
    for w in env["worktree"]:
        ozet = ", ".join(
            x
            for x in [
                f"dal {w['dal']}" if w["dal"] else "ayrık HEAD",
                f"{w['onde']} önde",
                f"{w['commitsiz']} commit'siz dosya",
                "kilitli" if w["kilitli"] else "",
                "klasör yok, budanabilir" if w["budanabilir"] else "",
                _yas_metni(w["yas_gun"]),
            ]
            if x
        )
        k.append(
            {
                "id": kalem_no("wt", Path(w["ad"]).name + "@" + w["ad"]),
                "tur": "worktree",
                "ad": w["ad"],
                "ozet": ozet,
                "oneri": "",
                "neden": "",
                "ayrinti": w,
            }
        )
    c = env["commitsiz"]
    if c["dosya_sayisi"]:
        ozet = f"{c['hazir']} hazırlanmış, {c['degisik']} değişmiş, {c['izsiz']} izlenmeyen; {c['dosya_sayisi']} dosya"
        k.append(
            {"id": "commitsiz", "tur": "commitsiz", "ad": "çalışma ağacı", "ozet": ozet, "oneri": "", "neden": "", "ayrinti": c}
        )
    return k


def sayilar(env: dict[str, Any]) -> dict[str, int]:
    return {
        "dal": len(env["dal"]),
        "stash": len(env["stash"]),
        "worktree": len(env["worktree"]),
        "commitsiz": env["commitsiz"]["dosya_sayisi"],
    }


def yaz(ayar: Ayar, env: dict[str, Any], uretildi: str) -> Path:
    """`_durum/toplama.json`'a git türlerini yazar; öteki türlerin (kopya klasör, ölü / kopya kod) sayı ve kalemi kalır."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama envanteri yazılmaz")
    from . import toplama

    yol = toplama.veri_yolu(ayar)
    eski = toplama._json(yol)
    eski = eski if isinstance(eski, dict) else {}
    e = eski.get("envanter")
    say = {t: v for t, v in (e.items() if isinstance(e, dict) else []) if t not in GIT_TURLER}
    kal = [x for x in eski.get("kalemler") or [] if isinstance(x, dict) and x.get("tur") not in GIT_TURLER]
    veri = dict(eski)
    veri.update({"uretildi": uretildi, "ana_dal": env["ana"], "envanter": sayilar(env) | say, "kalemler": kalemler(env) + kal})
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)
    return yol


def metin(env: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    say = sayilar(env)
    s = [
        f"Ana dal: {env['ana'] or '(bulunamadı)'} · {say['dal']} dal, {say['stash']} stash, {say['worktree']} worktree, "
        f"{say['commitsiz']} commit'siz dosya"
    ]
    s += [f"- {k['tur']} {k['ad']}: {k['ozet']}" for k in kalemler(env)]
    return "\n".join(s)
