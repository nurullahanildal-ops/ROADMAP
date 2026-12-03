"""Brandkit devri ve doğrulaması (F-0032, MOT-BAS-43d): kurulu bir tasarım skill'i (ui-ux-pro-max, brandkit) varsa üretimi o
yapar; yh ona istem verir, çıktıyı (`tokens.json`, `theme.css`, `BRAND.md`) kendi kurallarıyla denetler. Yalnız stdlib.

Denetim: üç dosya var ve boş değil; `tokens.json` geçerli JSON, DTCG token (`$value`) ve en az bir renk tokeni taşıyor;
`theme.css` açık / koyu değişkenlerinde metin / zemin çiftleri WCAG 2.x en az 4.5 (yh adları varsa `brandkit.CIFTLER`, yoksa
ad kuralı: `X-foreground` / `on-X` / `X-ustu` → `X`; genel metin değişkeni → genel zemin değişkenleri).
"""

from __future__ import annotations

import colorsys
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .brandkit import CIFTLER, KONTRAST_METIN, VARSAYILAN_DIZIN, Cift, hex_yaz, kontrast, oklch_srgb
from .hata import YhHata

DEVIR_SKILLER = ("ui-ux-pro-max", "brandkit", "brand-kit")  # öncelik sırası; ad ya da klasör adı bu kökle başlar
DOSYALAR = ("tokens.json", "theme.css", "BRAND.md")


@dataclass
class DevirSkill:
    ad: str
    yer: str  # proje | kullanıcı | eklenti
    yol: Path


def devir_bul(ayar: Ayar, ev: Path | None = None, hedefler: tuple[str, ...] = DEVIR_SKILLER) -> DevirSkill | None:
    """Kurulu tasarım skill'i (proje, kullanıcı, eklenti önbelleği sırasıyla; aynı yerde `hedefler` önceliği)."""
    from .hat import kurulu_skiller, skill_kokleri
    from .sonmadde import SKILL_YERI

    for yer, kok in zip(SKILL_YERI, skill_kokleri(ayar, ev), strict=True):
        skiller = kurulu_skiller([kok])
        for hedef in hedefler:
            for s in skiller:
                if any(a.casefold().startswith(hedef) for a in (s.ad, s.yol.parent.name)):
                    return DevirSkill(s.ad, yer, s.yol)
    return None


def _goreli(ayar: Ayar, p: Path) -> str:
    return p.relative_to(ayar.kok).as_posix() if p.is_relative_to(ayar.kok) else str(p)


def devir_istemi(ayar: Ayar, ev: Path | None = None, hedef: str = "") -> str:
    """Kurulu skill varsa ona verilecek istem (yön kararı, amaç, çıktı sözleşmesi, sonda yh doğrulaması); yoksa yh'nin
    kendi üreticisine yönlendirir."""
    from .brandkit import secilen_yon
    from .hat import amac_sorgusu

    sk = devir_bul(ayar, ev)
    if sk is None:
        return (
            f"kurulu tasarım skill'i yok ({', '.join(DEVIR_SKILLER)}): yh kendisi üretir · "
            "yh hat kararlar brandkit --renk ana=#hex [--renk rol=#hex …]"
        )
    yon = secilen_yon(ayar)
    if not yon:
        raise YhHata("yön yok: önce yh hat kararlar istem → yon → yh cevap (devir seçilen yönle yapılır)")
    dizin = hedef or VARSAYILAN_DIZIN
    yol_arg = f" --yol {hedef}" if hedef else ""
    return "\n".join(
        [
            f"devir: {sk.ad} skill ({sk.yer}: {_goreli(ayar, sk.yol)}) · çıktıyı yh doğrular",
            "",
            f"{sk.ad} skill'ini kullanarak bu ürünün tasarım dilini üret.",
            f"Ürün ve amaç: {amac_sorgusu(ayar) or ayar.ad}",
            f"Seçilen tasarım yönü: {yon}",
            f"Çıktı `{dizin}/` altında üç dosya:",
            "- tokens.json: DTCG biçimi; her token `$value`, renklerde `$type: color`; renk merdiveni, yazı, boşluk, köşe;",
            '- theme.css: açık tema `:root`, koyu tema `[data-theme="dark"]` ya da `@media (prefers-color-scheme: dark)`;'
            " değişken adları: metin `--metin` / `--text` / `--foreground`, zemin `--zemin` / `--background` / `--surface`,"
            " renkli zeminin üstündeki metin `--<ad>-foreground` (ör. `--primary` + `--primary-foreground`);",
            "- BRAND.md: ton, logo kullanımı, yapılır / yapılmaz.",
            f"Her metin / zemin çifti iki temada en az {KONTRAST_METIN:g}:1. Var olan bir markayı taklit etme.",
            f"Bitince: yh hat kararlar dogrula{yol_arg}",
        ]
    )


# --- CSS okuma ---------------------------------------------------------------------------------------------------------


def css_degiskenleri(css: str) -> dict[str, dict[str, str]]:
    """`{"acik": {ad: değer}, "koyu": {ad: değer}}`. Blok yığınında `dark` geçen bir seçici / at-kural varsa koyu; koyu,
    açığın üstüne biner (CSS kalıtımı). Ad başındaki `--` atılır."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    acik: dict[str, str] = {}
    koyu: dict[str, str] = {}
    yigin: list[str] = []
    parca = ""
    for ch in css:
        if ch == "{":
            yigin.append(parca.strip().lower())
            parca = ""
        elif ch in ";}":
            m = re.match(r"\s*--([\w-]+)\s*:\s*(.+?)\s*$", parca, flags=re.DOTALL)
            if m and yigin:
                (koyu if any("dark" in s for s in yigin) else acik)[m.group(1)] = " ".join(m.group(2).split())
            parca = ""
            if ch == "}" and yigin:
                yigin.pop()
        else:
            parca += ch
    return {"acik": acik, "koyu": {**acik, **koyu}}


def _sayi(s: str, yuzde_olcek: float = 1.0) -> float:
    s = s.strip()
    if s.endswith("%"):
        return float(s[:-1]) / 100 * yuzde_olcek
    return float(s.removesuffix("deg"))


def renk_coz(deger: str, degiskenler: dict[str, str], derinlik: int = 0) -> str | None:
    """CSS renk değeri → `#rrggbb` (hex, rgb(), hsl(), oklch(), çıplak `H S% L%`, var() zinciri). Saydam ya da
    tanınmayan değer None: kontrastı ölçülemez."""
    d = deger.strip().lower()
    if derinlik > 10:
        return None
    m = re.fullmatch(r"var\(\s*--([\w-]+)\s*(?:,\s*(.+))?\)", d)
    if m:
        if m.group(1) in degiskenler:
            return renk_coz(degiskenler[m.group(1)], degiskenler, derinlik + 1)
        return renk_coz(m.group(2), degiskenler, derinlik + 1) if m.group(2) else None
    m = re.fullmatch(r"(hsl|rgb|oklch)a?\((.+)\)", d)
    ic = m.group(2) if m else d
    if m and "var(" in ic:  # hsl(var(--x)) kalıbı
        v = re.fullmatch(r"var\(\s*--([\w-]+)\s*\)", ic.strip())
        if not v or v.group(1) not in degiskenler:
            return None
        ic = degiskenler[v.group(1)]
    if not m and re.fullmatch(r"#[0-9a-f]{3,8}", d):
        h = d[1:]
        if len(h) in (4, 8):
            if h[-(len(h) // 4) :] not in ("f", "ff"):
                return None  # saydam
            h = h[: len(h) * 3 // 4]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return "#" + h if len(h) == 6 else None
    alfa = ic.split("/")[1] if "/" in ic else ""
    if alfa and _sayi(alfa) < 1:
        return None
    ogeler = [x for x in re.split(r"[\s,]+", ic.split("/")[0].strip()) if x]
    if len(ogeler) == 4 and not alfa:
        if _sayi(ogeler[3]) < 1:
            return None
        ogeler = ogeler[:3]
    if len(ogeler) != 3:
        return None
    tur = m.group(1) if m else ("hsl" if all(o.endswith("%") for o in ogeler[1:]) else "")
    try:
        if tur == "rgb":
            r, g, b = (_sayi(o, 255) / 255 for o in ogeler)
        elif tur == "hsl":
            r, g, b = colorsys.hls_to_rgb(_sayi(ogeler[0]) / 360 % 1, _sayi(ogeler[2]), _sayi(ogeler[1]))
        elif tur == "oklch":
            r, g, b = oklch_srgb(_sayi(ogeler[0]), _sayi(ogeler[1], 0.4), _sayi(ogeler[2]))
        else:
            return None
    except ValueError:
        return None
    return hex_yaz((min(max(r, 0.0), 1.0), min(max(g, 0.0), 1.0), min(max(b, 0.0), 1.0)))


# --- çiftler -----------------------------------------------------------------------------------------------------------

METIN_RE = re.compile(r"(^|-)(text|fg|foreground|metin)(-|$)")
ZEMIN_RE = re.compile(r"(^|-)(bg|background|surface|yuzey|zemin)(-|$)")
BASAMAK_RE = re.compile(r"-\d{2,3}$")  # palet basamağı (--gray-900): tema rolü değil
EK_RE = re.compile(r"^(?:on-(?P<a>.+)|(?P<b>.+)-(?:foreground|fg|text|ustu|on))$")


def ciftler(adlar: set[str]) -> list[tuple[str, str, float]]:
    """Ölçülecek (ön, arka, eşik) çiftleri. yh adları (brandkit.CIFTLER) tam varsa onlar; yoksa ad kuralı."""
    if all(on in adlar and arka in adlar for on, arka, _ in CIFTLER):
        return list(CIFTLER)
    roller = {a for a in adlar if not BASAMAK_RE.search(a)}
    sonuc: list[tuple[str, str, float]] = []
    eslenen: set[str] = set()
    for a in sorted(roller):
        m = EK_RE.match(a)
        taban = (m.group("a") or m.group("b")) if m else ""
        if taban and taban in roller and taban != a:
            sonuc.append((a, taban, KONTRAST_METIN))
            eslenen.add(a)
    zeminler = sorted(a for a in roller if ZEMIN_RE.search(a) and not METIN_RE.search(a))
    for a in sorted(roller):
        if a in eslenen or not METIN_RE.search(a) or ZEMIN_RE.search(a):
            continue
        sonuc += [(a, z, KONTRAST_METIN) for z in zeminler]
    return sonuc


def css_kontrast(css: str) -> list[Cift]:
    """theme.css'ten iki kipte çift ölçümü; renk çözülemeyen çift ölçüme girmez."""
    kipler = css_degiskenleri(css)
    cikti: list[Cift] = []
    for kip in ("acik", "koyu"):
        d = kipler[kip]
        for on, arka, esik in ciftler(set(d)):
            oh, ah = renk_coz(d[on], d), renk_coz(d[arka], d)
            if oh and ah:
                cikti.append(Cift(kip, on, arka, oh, ah, kontrast(oh, ah), esik))
    return cikti


# --- tokens.json ---------------------------------------------------------------------------------------------------------


def dtcg_say(agac: Any, tur: str = "") -> tuple[int, int]:
    """(token sayısı, renk tokeni sayısı). `$type` gruptan kalıtılır (DTCG)."""
    if not isinstance(agac, dict):
        return 0, 0
    tur = str(agac.get("$type", tur))
    if "$value" in agac:
        return 1, int(tur == "color")
    toplam = renk = 0
    for k, v in agac.items():
        if not k.startswith("$"):
            t, r = dtcg_say(v, tur)
            toplam, renk = toplam + t, renk + r
    return toplam, renk


def dogrula(ayar: Ayar, hedef: str = "") -> str:
    """Devredilen (ya da elle yazılmış) tasarım dilini denetler. Sorun varsa hepsini tek YhHata'da söyler."""
    from .brandkit_surum import ayar_yaz, ayarli, gozden_gecir, surum_satiri

    dizin = Path(hedef or ayarli(ayar)[0] or VARSAYILAN_DIZIN)
    dizin = (dizin if dizin.is_absolute() else ayar.kok / dizin).resolve()
    if not dizin.is_dir():
        raise YhHata(f"tasarım dili klasörü yok: {dizin} (--yol ver)")
    sorun: list[str] = []
    metin: dict[str, str] = {}
    for ad in DOSYALAR:
        try:
            metin[ad] = (dizin / ad).read_text(encoding="utf-8")
        except OSError:
            sorun.append(f"{ad} yok")
            continue
        if not metin[ad].strip():
            sorun.append(f"{ad} boş")
    token = renk = 0
    if metin.get("tokens.json", "").strip():
        try:
            token, renk = dtcg_say(json.loads(metin["tokens.json"]))
        except ValueError as e:
            sorun.append(f"tokens.json geçerli JSON değil ({e})")
        else:
            if not token:
                sorun.append("tokens.json DTCG token taşımıyor ($value yok)")
            elif not renk:
                sorun.append("tokens.json renk tokeni yok ($type: color)")
    olcum: list[Cift] = []
    if metin.get("theme.css", "").strip():
        olcum = css_kontrast(metin["theme.css"])
        if not olcum:
            sorun.append("theme.css metin / zemin çifti bulunamadı (--metin / --text / --foreground ve --zemin / --background)")
        kipler = css_degiskenleri(metin["theme.css"])
        if kipler["koyu"] == kipler["acik"]:
            sorun.append("theme.css koyu tema yok (data-theme=dark ya da prefers-color-scheme: dark)")
        sorun += [f"okunması zor çift: {c.metin()}" for c in olcum if not c.gecti]
    goreli = _goreli(ayar, dizin)
    if sorun:
        raise YhHata(f"tasarım dili geçmedi ({goreli}): " + "; ".join(sorun))
    from . import olay

    olay.yaz(ayar.durum_dizini, "brandkit_dogrula", yol=goreli, cift=len(olcum), token=token)
    surum, eski = ayar_yaz(ayar, dizin)
    en_dusuk = min((c for c in olcum if c.esik == KONTRAST_METIN), key=lambda c: c.oran)
    return "\n".join(
        [
            f"tasarım dili geçti: {goreli}/ ({', '.join(DOSYALAR)})",
            f"  tokens.json: {token} DTCG token, {renk} renk",
            f"  kontrast: {len(olcum)} çift geçti (iki tema) · en düşük metin çifti {en_dusuk.metin()}",
            surum_satiri(surum, eski, gozden_gecir(ayar, surum)),
        ]
    )
