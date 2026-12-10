"""Not dosya adları (MOT-HRT-10): işin amacı adda okunur, kod bilmeyen de bulur.

- Alan notu: `<hat> — <amaç cümlesi>`; parça notu: `<hat> <n> — <amaç>`.
- Karar / fikir notu: `K-0026 <düz Türkçe soru>` / `F-0012 <düz Türkçe başlık>` (başta kimlik).
  Karar adında soruda anılan kimlikler kalır (silinince ad boşalır, MOT-SRG-25); fikir ve alan adında madde kodu yok.
- Kesme kelime sınırında; sonda yarım parantez, bağlaç ya da noktalama kalmaz; yol Windows sınırı içinde.
- Yeniden adlandırma tek yoldan geçer (`yh adlandir`): `git mv` (geçmiş korunur), `[[bağlantı]]` ve yol metni güncelleme.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .ayar import Ayar
from .bicim import not_ayristir
from .hata import YhHata

AD_SINIRI = 70  # amaç / başlık kısmı (karakter)
YOL_SINIRI = 240  # Windows 260 sınırının altında pay
KOD_RE = re.compile(r"\b(?:[A-ZÇĞİÖŞÜ]{2,}(?:-[A-Za-z0-9]+)+|[KFS]-\d{3,4})\b")
GECERSIZ = re.compile(r'[\\/:*?"<>|#^\[\]`]')
BAGLAC = frozenset("ve ile bir bu şu da de ki mi mı mu mü için gibi ya veya ama her".split())  # noqa: SIM905
ONAY_RE = re.compile(r"^([A-ZÇĞİÖŞÜ]{2,}(?:-[A-Za-z0-9]+)+)\s+kişi onayı bekliyor\b")
AD_RE = re.compile(r"^(?P<hat>.*?)(?: (?P<n>\d+))?(?: — (?P<amac>.*))?$")
LINK_RE = re.compile(r"\[\[([^\]|#]*)((?:#[^\]|]*)?)((?:\|[^\]]*)?)\]\]")


def temizle(metin: str, kod_kalsin: bool = False) -> str:
    """Kodları (`kod_kalsin` değilse) ve dosya adında geçmeyen karakterleri at; boşlukları sıkıştır."""
    t = re.sub(r"\([^()]*§[^()]*\)", " ", metin)  # (TASARIM §16 Y1) gibi belge göndermeleri
    if not kod_kalsin:
        t = KOD_RE.sub(" ", t)
    t = re.sub(r"[?!](?=\s|$)", ".", t)  # soru işareti cümle sonu sayılır, adda kalmaz
    t = GECERSIZ.sub(" ", t)
    t = re.sub(r"\(\s*\)", " ", t)
    return re.sub(r"\s+", " ", t).strip(" ,;-–—.")


def kes(metin: str, sinir: int = AD_SINIRI) -> str:
    """Kelime sınırında kes; sonda yarım parantez, bağlaç, noktalama bırakma."""
    t = metin.strip()
    ilk = re.search(r"(?<!\d)[.?!] ", t)
    if ilk and 20 <= ilk.start() <= sinir:  # ilk cümle yeter
        t = t[: ilk.start()]
    if len(t) > sinir:
        t = t[:sinir]
        if not metin[sinir].isspace():  # kelimenin ortasındayız: son boşluğa geri çekil
            bosluk = t.rfind(" ")
            t = t[:bosluk] if bosluk > 0 else t
        ayrac = max(t.rfind("; "), t.rfind(", "))  # uzun cümlede son tam yan cümlede dur
        if ayrac >= 30:
            t = t[:ayrac]
    while True:
        onceki = t
        if t.count("(") > t.count(")"):
            t = t[: t.rfind("(")]
        elif t.count(")") > t.count("("):
            derin = 0
            for i, c in enumerate(t):
                derin += (c == "(") - (c == ")")
                if derin < 0:
                    t = t[:i]
                    break
        t = t.rstrip(" ,;:-–—.(+&")
        son = t.rsplit(" ", 1)
        if len(son) == 2 and (son[1].casefold() in BAGLAC or son[1][:1] in "'\""):
            t = son[0]
        acik = list(re.finditer(r"(?<!\w)['‘“]", t))
        if acik and not re.search("['’”]", t[acik[-1].end() :]):  # kesilen alıntının yetim tırnağı
            t = t[: acik[-1].start()]
        if t == onceki:
            return t


def ayir(stem: str) -> tuple[str, int, str]:
    """`Harita 3 — amaç` -> (`Harita`, 3, `amaç`). Parça yoksa 1, amaç yoksa ''."""
    m = AD_RE.match(stem)
    assert m is not None
    return m["hat"], int(m["n"]) if m["n"] else 1, m["amac"] or ""


def hat_adi(stem: str) -> str:
    return ayir(stem)[0]


def alan_adi(hat: str, parca: int, amac: str) -> str:
    on = f"{hat} {parca}" if parca > 1 else hat
    a = kes(temizle(amac))
    return f"{on} — {a}" if a else on


def amac_oku(n_satirlar: list[str]) -> str:
    for s in n_satirlar:
        if s.startswith("Amaç:"):
            return s.split(":", 1)[1].strip()
    return ""


def _soru(yol: Path) -> str:
    n = not_ayristir(yol)
    for s in n.satirlar[n.govde_basi :]:
        if s.startswith("- Soru:"):
            return s.split(":", 1)[1].strip()
    return n.baslik


def _baslik_govde(yol: Path, kimlik: str) -> str:
    b = not_ayristir(yol).baslik
    return b[len(kimlik) :].strip() if b.startswith(kimlik) else b


def karar_adi(kimlik: str, soru: str, madde_basligi: str = "") -> str:
    """`K-0026 <düz Türkçe>`. `<KOD> kişi onayı bekliyor (kapı …)` -> `<madde başlığı> için kişi onayı bekliyor`."""
    if ONAY_RE.match(soru) and madde_basligi:
        govde = f"Kişi onayı bekliyor — {kes(temizle(madde_basligi), 45)}"
    else:
        govde = kes(temizle(soru, kod_kalsin=True))
    return f"{kimlik} {govde}".strip()


def fikir_adi(kimlik: str, baslik: str) -> str:
    return f"{kimlik} {kes(temizle(baslik))}".strip()


def yeni_alan_adi(ayar: Ayar, yol: Path, kardes_amaci: str = "") -> str:
    n = not_ayristir(yol)
    hat, parca, _ = ayir(yol.stem)
    amac = amac_oku(n.satirlar) or kardes_amaci
    return alan_adi(hat, parca, amac)


def madde_basligi(ayar: Ayar, kod: str) -> str:
    """Kişi kapısı kararının adı için madde başlığı (sade satır varsa o); yoksa ''."""
    from .harita import Harita

    try:
        m = Harita.yukle(ayar).madde(kod.lower())
    except YhHata:
        return ""
    return str(m.deger("sade") or m.baslik)


# --- yeniden adlandırma ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Tasima:
    eski: Path
    yeni: Path


def _git_mv(kok: Path, eski: Path, yeni: Path) -> None:
    if shutil.which("git") is not None:
        r = subprocess.run(["git", "-C", str(kok), "mv", str(eski), str(yeni)], capture_output=True, text=True, check=False)
        if r.returncode == 0:
            return
    eski.rename(yeni)  # git yok ya da izlenmeyen dosya


def _metin_dosyalari(ayar: Ayar) -> list[Path]:
    return [p for p in ayar.harita.rglob("*.md") if p.is_file()]


def baglantilari_guncelle(ayar: Ayar, harita: dict[str, str]) -> int:
    """`[[eski]]`, `[[eski#bölüm|ad]]` ve `alanlar/…/eski.md` yol metinlerini yeni ada çevirir. Dönen: değişen dosya sayısı."""
    degisen = 0
    yollar = harita

    def duz(m: re.Match[str]) -> str:
        hedef = m[1]
        son = hedef.rsplit("/", 1)[-1].strip()
        if son in yollar:
            on = hedef[: len(hedef) - len(hedef.rsplit("/", 1)[-1])]
            return f"[[{on}{yollar[son]}{m[2]}{m[3]}]]"
        return m[0]

    for p in _metin_dosyalari(ayar):
        metin = p.read_bytes().decode("utf-8")
        yeni = LINK_RE.sub(duz, metin)
        if yeni != metin:
            p.write_bytes(yeni.encode("utf-8"))  # satır sonu korunur
            degisen += 1
    return degisen


def _yol_metinleri(ayar: Ayar, hepsi: list[Tasima]) -> None:
    """Görünüm dosyalarındaki (canvas) yol metinleri: yenilenemiyorsa doğrudan çevir."""
    kok = ayar.kok.resolve()
    harita = ayar.harita.resolve()
    ciftler = []
    for t in hepsi:
        for taban in (kok, harita):
            try:
                e, y = t.eski.resolve().relative_to(taban), t.yeni.resolve().relative_to(taban)
            except ValueError:
                continue
            ciftler.append((e.as_posix(), y.as_posix()))
    for ad in ("Harita.canvas",):
        p = ayar.harita / ad
        if not p.is_file():
            continue
        metin = p.read_bytes().decode("utf-8")
        yeni = metin
        for e_yol, y_yol in ciftler:
            yeni = yeni.replace(e_yol, y_yol)
        if yeni != metin:
            p.write_bytes(yeni.encode("utf-8"))


def uygula(ayar: Ayar, liste: list[Tasima]) -> dict[str, int]:
    """Taşımaları tek seferde yapar: çakışma / yol sınırı denetimi, `git mv`, bağlantı güncelleme, görünümleri yenileme."""
    liste = [t for t in liste if t.eski != t.yeni]
    hedefler: set[Path] = set()
    for t in liste:
        if not t.eski.is_file():
            raise YhHata(f"not yok: {t.eski}")
        if len(str(t.yeni.resolve())) > YOL_SINIRI:
            raise YhHata(f"yol Windows sınırını aşar ({len(str(t.yeni.resolve()))}): {t.yeni.name}")
        if t.yeni in hedefler or (t.yeni.exists() and not any(x.eski == t.yeni for x in liste)):
            raise YhHata(f"hedef ad çakışıyor: {t.yeni.name}")
        hedefler.add(t.yeni)
    # iki aşama: önce geçici ad (kendi içinde zincirleme / takas çakışmasın)
    gecici = []
    for i, t in enumerate(liste):
        g = t.eski.with_name(f"~yh-adlandir-{i}.tmp")
        _git_mv(ayar.kok, t.eski, g)
        gecici.append((g, t))
    for g, t in gecici:
        _git_mv(ayar.kok, g, t.yeni)
    harita = {t.eski.stem: t.yeni.stem for t in liste}
    dosya = baglantilari_guncelle(ayar, harita) if harita else 0
    if liste:
        _yol_metinleri(ayar, liste)
    return {"tasinan": len(liste), "baglanti_dosyasi": dosya}


def tekil(ayar: Ayar, eski_ad: str, yeni_ad: str) -> dict[str, int]:
    """`yh adlandir <eski> <yeni>`: not adı (uzantısız ya da `.md`'li) ya da alan kodu."""
    from .harita import Harita

    ad = eski_ad.removesuffix(".md")
    adaylar = [p for k in ("alanlar", "kararlar", "fikirler") for p in (ayar.harita / k).rglob("*.md") if p.stem == ad]
    if not adaylar:
        n = Harita.yukle(ayar).alan_bul(ad)
        adaylar = [n.yol]
    if len(adaylar) > 1:
        raise YhHata(f"ad belirsiz: {ad}")
    yeni = temizle(yeni_ad.removesuffix(".md"), kod_kalsin=adaylar[0].stem.startswith("K-"))
    if not yeni:
        raise YhHata("yeni ad boş")
    return uygula(ayar, [Tasima(adaylar[0], adaylar[0].with_name(f"{yeni}.md"))])


def toplu_plan(ayar: Ayar) -> list[Tasima]:
    """Var olan alan / karar / fikir notlarının yeni adları (yalnız adı değişenler)."""
    from .bilgi import _kimliksiz
    from .harita import Harita

    plan: list[Tasima] = []
    h = Harita.yukle(ayar)
    ilk_amac: dict[tuple[Path, str], str] = {}
    for n in h.notlar:
        hat, parca, _ = ayir(n.yol.stem)
        a = amac_oku(n.satirlar)
        if a and parca == 1:
            ilk_amac[(n.yol.parent, hat)] = a
    for n in h.notlar:
        hat, _, _ = ayir(n.yol.stem)
        ad = yeni_alan_adi(ayar, n.yol, ilk_amac.get((n.yol.parent, hat), ""))
        plan.append(Tasima(n.yol, n.yol.with_name(f"{ad}.md")))
    kd = ayar.harita / "kararlar"
    for y in sorted(kd.glob("K-*.md")) if kd.is_dir() else []:
        kimlik = not_ayristir(y).on_str("id") or y.stem.split(" ", 1)[0]
        soru = _soru(y)
        mb = ""
        om = ONAY_RE.match(soru)
        if om:
            mb = madde_basligi(ayar, om[1])
        plan.append(Tasima(y, y.with_name(f"{_kimliksiz(ayar, karar_adi(kimlik, soru, mb))}.md")))
    fd = ayar.harita / "fikirler"
    for y in sorted(fd.glob("F-*.md")) if fd.is_dir() else []:
        kimlik = not_ayristir(y).on_str("id") or y.stem.split(" ", 1)[0]
        plan.append(Tasima(y, y.with_name(f"{_kimliksiz(ayar, fikir_adi(kimlik, _baslik_govde(y, kimlik)))}.md")))
    return [t for t in plan if t.eski != t.yeni]


# --- denetim --------------------------------------------------------------------------------------------------------


def ad_sorunu(yol: Path) -> str | None:
    """Kurala aykırı not adı için kısa neden; temizse None. Alan notları alan, `K-`/`F-` kararlar/fikirler için."""
    s = yol.stem
    govde = re.sub(r"^[KFS]-\d{3,4} ", "", s)
    if not s.startswith("K-") and KOD_RE.search(govde):
        return "adda madde kodu var"
    if s.count("(") != s.count(")"):
        return "adda yarım parantez var"
    if s != s.rstrip(" .,;:-–—"):
        return "ad noktalama ile bitiyor"
    if len(str(yol.resolve())) > YOL_SINIRI:
        return "yol Windows sınırını aşıyor"
    alan = "alanlar" in (yol.parent.name, yol.parent.parent.name)
    if alan and " — " not in s and amac_oku(not_ayristir(yol).satirlar):
        return "alan notu adında amaç yok (`<hat> — <amaç>`)"
    return None


def kirik_baglantilar(ayar: Ayar) -> list[tuple[str, str]]:
    """`[[hedef]]` bağlantılarından dosyası olmayanlar: (not, hedef). Blok / bölüm / takma ad hedefe katılmaz."""
    adlar = {p.stem for p in ayar.harita.rglob("*.md")}
    beyin = ayar.baglayici("hafiza")
    if beyin and beyin.is_dir():
        adlar |= {p.stem for p in beyin.rglob("*.md")}
    sonuc = []
    for p in _metin_dosyalari(ayar):
        govde = p.read_text(encoding="utf-8")
        if "hafiza" not in p.relative_to(ayar.harita).parts:  # plan notlarında kod aralığındaki [[…]] örnektir
            govde = re.sub(r"`[^`\n]*`", " ", govde)
        for m in LINK_RE.finditer(govde):
            hedef = m[1].rsplit("/", 1)[-1].strip()
            if hedef and hedef != "…" and hedef not in adlar and (p.stem, hedef) not in sonuc:
                sonuc.append((p.stem, hedef))
    return sonuc
