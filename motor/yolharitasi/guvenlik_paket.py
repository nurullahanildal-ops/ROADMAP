"""Genel denetim istemi: `yh guvenlik paket [--cikti DIZIN]` (MOT-BAS-39c, F-0030).

Son evre denetim maddesi (`guvenlik-denetim`, MOT-BAS-39a) kapsamı cevaplanınca denetim aracına (security-audit skill,
39b) verilecek tek istemi kurar:
- **Kapsam:** `tam` = kayıtlı açıklar + tam denetim, `kayitli` = yalnız kayıtlılar doğrulanır. `atla` paket vermez. Araç
  kurulmadıysa ve kişi "kurma" dediyse istem araçsızdır ve kapsam `kayitli`ya iner.
- **Kayıtlı açıklar = önceki kanıt:** `guvenlik` sorunlarının kimliği, ciddiyeti, durumu, başlığı ve belirtisi (yer). Gizli
  değer kayda zaten yazılmaz; belirtide değer biçimi görülürse istemde maskelenir.
- **Çıktı dizini repo dışı:** varsayılan `~/security-audit-skill/<REPO>/run-N` (N = sıradaki numara); `--cikti` ile başka
  yer verilir, repo içi reddedilir. yh dizini açmaz; findings.json oraya yazılır, `yh guvenlik al` (39d) oradan okur.
- **Yalnız kişinin kendi kodu:** kapsam proje kökü; üçüncü taraf dizinleri (bağımlılık, sanal ortam, derleme çıktısı, git alt
  modülü) dışarıda bırakılır.

İstem `_durum/guvenlik_paket.md`ye yazılır; maddeye `cikti::` alanı düşer, `guvenlik_paket` olayı kaydedilir.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import olay, sonmadde
from .ayar import Ayar
from .bicim import BITMIS
from .guvenlik import DURUM_ADI, acikler
from .harita import Harita, Sorun
from .hata import YhHata

PAKET_DOSYA = "guvenlik_paket.md"
PAKET_OLAY = "guvenlik_paket"
CIKTI_KOK = "security-audit-skill"  # ~/security-audit-skill/<REPO>/run-N (skill'in kendi düzeni)
DOGRULANACAK = ("acik", "duzeldi")
UCUNCU_TARAF = (
    "node_modules",
    "vendor",
    "third_party",
    "third-party",
    "external",
    ".venv",
    "venv",
    "site-packages",
    "dist",
    "build",
    "target",
    "coverage",
    "__pycache__",
    ".tox",
    "bower_components",
    "Pods",
)
_GIZLI_RE = re.compile(r"(?i)\b(parola|password|passwd|secret|token|api[_-]?key|anahtar)\s*[:=]\s*\S+")
_ANAHTAR_RE = re.compile(r"\b(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|xox[abpr]-[A-Za-z0-9-]{10,})\b")


def maskele(metin: str) -> str:
    """Belirtide değer biçimi (`parola=…`, bilinen anahtar biçimi) görülürse `***` yapar; ad ve yer kalır."""
    metin = _GIZLI_RE.sub(lambda a: f"{a.group(1)}=***", metin)
    return _ANAHTAR_RE.sub("***", metin)


def belirti(s: Sorun) -> str:
    """Sorun notunun `- Belirti:` satırı (yoksa boş)."""
    try:
        satirlar = s.yol.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for st in satirlar:
        if st.startswith("- Belirti:"):
            return maskele(st.split(":", 1)[1].strip())
    return ""


def _icinde(yol: Path, kok: Path) -> bool:
    try:
        yol.resolve().relative_to(kok.resolve())
    except ValueError:
        return False
    return True


def cikti_dizini(ayar: Ayar, cikti: str = "") -> Path:
    """Repo dışı çıktı dizini: verilen yol (repo içiyse hata) ya da `~/security-audit-skill/<REPO>/run-N`."""
    if cikti:
        p = Path(cikti).expanduser()
        if not p.is_absolute():
            raise YhHata(f"--cikti mutlak yol olmalı (repo dışı): {cikti}")
        if _icinde(p, ayar.kok):
            raise YhHata(f"--cikti repo içinde olmaz: {p} (denetim çıktısı kişinin koduna karışmaz)")
        return p
    taban = Path.home() / CIKTI_KOK / ayar.kok.resolve().name
    if _icinde(taban, ayar.kok):  # ev dizini repo içindeyse (olağan değil) yine dışarı çıkılamaz
        raise YhHata(f"varsayılan çıktı dizini repo içinde kalıyor: {taban}; --cikti <repo dışı yol> ver")
    sayilar = [int(a[1]) for d in (taban.iterdir() if taban.is_dir() else []) if (a := re.fullmatch(r"run-(\d+)", d.name))]
    return taban / f"run-{max(sayilar, default=0) + 1}"


def ucuncu_taraf(kok: Path) -> list[str]:
    """Kökte (ve bir alt düzeyde) bulunan üçüncü taraf dizinleri + `.gitmodules` alt modülleri; göreli, sıralı."""
    bulunan: set[str] = set()
    adaylar = [kok, *(d for d in kok.iterdir() if d.is_dir() and not d.name.startswith(".git"))] if kok.is_dir() else []
    for d in adaylar:
        for ad in UCUNCU_TARAF:
            if (d / ad).is_dir():
                bulunan.add((d / ad).relative_to(kok).as_posix())
    gm = kok / ".gitmodules"
    if gm.is_file():
        for st in gm.read_text(encoding="utf-8", errors="replace").splitlines():
            a = re.match(r"\s*path\s*=\s*(.+?)\s*$", st)
            if a:
                bulunan.add(a.group(1).strip("/"))
    return sorted(bulunan)


def _arac(ayar: Ayar, m: Any, t: sonmadde.Tanim | None, k: str) -> tuple[str, str]:
    """Döner: (araç satırı, kapsam). Araç kurulu değilse: kişi "kurma" dediyse araçsız + `kayitli`; yoksa hata."""
    if t is None or not t.skill:
        return "araç: yok (kayıtlı açıklar elle doğrulanır)", "kayitli"
    yer = sonmadde.skill_yeri(ayar, t.skill)
    if yer is not None:
        return f"araç: {t.skill} skill ({yer[0]}: {yer[1]})", k
    secim = sonmadde.kurulum_secimi(sonmadde.kurulum_cevabi(ayar, m))
    if secim == "kurma":
        return f"araç: yok, kişi {t.skill} skill'ini kurmadı ({m.deger('karar')}); kayıtlı açıklar araçsız doğrulanır", "kayitli"
    durum = sonmadde.arac_durumu(ayar, m, t)
    raise YhHata(f"{m.kod}: denetim aracı hazır değil, istem verilmez\n{durum}")


def _acik_satirlari(h: Harita) -> tuple[list[str], int]:
    st: list[str] = []
    dogrulanacak = 0
    for d, liste_ in acikler(h).items():
        for s in liste_:
            m = h.maddeler.get(s.madde)
            b = belirti(s)
            isaret = "doğrula" if d in DOGRULANACAK else "önceki denetim"
            dogrulanacak += d in DOGRULANACAK
            st.append(
                f"- {s.id} [{s.ciddiyet or '?'}] {DURUM_ADI[d].lower()} ({isaret}) · {s.baslik}"
                + (f" · yer: {b}" if b and b != s.baslik else "")
                + (f" · madde {m.kod}" if m else "")
            )
    return st, dogrulanacak


def istem(ayar: Ayar, h: Harita, m: Any, kapsam: str, arac: str, cikti: Path) -> str:
    kok = ayar.kok.resolve()
    acik_st, dogrulanacak = _acik_satirlari(h)
    disari = ucuncu_taraf(kok)
    hedef = (
        "kayıtlı açıklar doğrulanır + tam denetim (yeni açık avı)"
        if kapsam == "tam"
        else "yalnız kayıtlı açıklar doğrulanır (yeni açık avı yok)"
    )
    st = [
        f"# Genel güvenlik denetimi istemi ({m.kod})",
        "",
        f"- kapsam: {hedef}",
        f"- {arac}",
        f"- proje kökü: {kok.as_posix()}",
        f"- çıktı dizini (repo dışı): {cikti.as_posix()}",
        f"- sonuç dosyası: {(cikti / 'findings.json').as_posix()}",
        "",
        "## Kurallar",
        "",
        "- Yalnız kişinin kendi kodu denetlenir: proje kökü altındaki, kişinin yazdığı dosyalar. Üçüncü taraf kodu,"
        " bağımlılıklar ve proje dışı yollar denetlenmez, istismar denenmez.",
        "- Çıktı (notlar, findings.json, rapor) yalnız çıktı dizinine yazılır; proje deposuna dosya yazılmaz, depo"
        " değiştirilmez.",
        "- Gizli değer (anahtar, parola, belirteç) çıktıya yazılmaz: yalnız tür ve dosya:satır.",
        "- Kayıtlı açıklar önceki kanıttır: her biri için doğrulandı (hâlâ var) ya da çürütüldü (yok / gerçek değil)"
        " kararı ve kanıtı findings.json'a yazılır; kayıt kimliği (S-…) bulguya eklenir.",
    ]
    if kapsam == "tam":
        st.append("- Kayıtlı açıklar doğrulandıktan sonra kişinin kodunda yeni açık aranır; yeni bulgu kimliksiz yazılır.")
    st += ["", "## Dışarıda bırakılan (üçüncü taraf)", ""]
    st += [f"- {d}/" for d in disari] if disari else ["- yok (kökte bağımlılık / derleme / alt modül dizini bulunmadı)"]
    st += ["", f"## Kayıtlı açıklar ({len(acik_st)}, doğrulanacak {dogrulanacak})", ""]
    st += acik_st if acik_st else ["- kayıtlı güvenlik açığı yok"]
    st += [
        "",
        "## Bitince",
        "",
        f"- `yh guvenlik al {(cikti / 'findings.json').as_posix()}`: bulgular eşlenir, yeni açık sorun olarak açılır.",
    ]
    return "\n".join(st) + "\n"


def paket(ayar: Ayar, cikti: str = "") -> str:
    """`yh guvenlik paket [--cikti DIZIN]`: kapsamı cevaplanmış denetim maddesi için tek istem (kayıtlı açıklar + kapsam +
    repo dışı çıktı dizini + yalnız kişinin kodu). Dosya `_durum/guvenlik_paket.md`; maddeye `cikti::` yazılır."""
    from .bicim import alan_yaz, not_yaz

    h = Harita.yukle(ayar)
    m = sonmadde.bul(h, sonmadde.DENETIM)
    if m is None:
        raise YhHata("genel güvenlik denetimi maddesi yok: yh guvenlik denetim --alan <KAT-ALAN>")
    if h.etkin(m) in BITMIS:
        raise YhHata(f"{m.kod} kapandı: istem verilmez")
    if kapali := sonmadde.kapi_kapali(h, m):  # MOT-KOS-60d: denetim proje bitmeden koşmaz
        raise YhHata(f"{m.kod}: istem verilmez: {kapali}")
    cevap = sonmadde.cevabi(ayar, m)
    if not cevap:
        raise YhHata(f"{m.kod}: kapsam cevapsız; başlarken kapsam kişiye sorulur (yh basla {m.kod})")
    k = sonmadde.kapsam(cevap)
    if k == "atla":
        raise YhHata(f"{m.kod}: kişi denetimi atladı ({cevap}); istem yok, kapanış: yh guvenlik denetim")
    if not k:
        raise YhHata(f"{m.kod}: kapsam cevabı tanınmadı ({cevap}); tam denetim | yalnız kayıtlılar | atla")
    arac, k = _arac(ayar, m, sonmadde.tanim(ayar, sonmadde.DENETIM), k)
    dizin = cikti_dizini(ayar, cikti)
    metin = istem(ayar, h, m, k, arac, dizin)
    yol = ayar.durum_dizini / PAKET_DOSYA
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8", newline="\n")
    alan_yaz(m.alan.satirlar, m, "cikti", dizin.as_posix())
    not_yaz(m.alan.yol, m.alan.satirlar)
    sayi = sum(len(v) for v in acikler(h).values())
    olay.yaz(ayar.durum_dizini, PAKET_OLAY, dugum=m.id, kapsam=k, acik=sayi, cikti=dizin.as_posix())
    goreli = yol.relative_to(ayar.kok).as_posix()
    return (
        f"{m.kod} denetim istemi: {goreli} · kapsam {k} · kayıtlı açık {sayi} · çıktı {dizin.as_posix()}\n"
        f"sıradaki: istemi denetim aracına ver; bitince yh guvenlik al {(dizin / 'findings.json').as_posix()}"
    )
