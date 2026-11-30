"""Brandkit üretimi (F-0032, MOT-BAS-43b): seçilen tasarım yönü → `tokens.json` (DTCG 2025.10: OKLCH renk merdiveni, yazı,
boşluk, köşe), `theme.css` (açık / koyu değişkenler), `BRAND.md` (ton, logo kullanımı, yapılır / yapılmaz). Yalnız stdlib.

Renk: taban hex → OKLab → OKLCH (Björn Ottosson matrisleri). Merdiven tonu (H) sabit tutar, açıklığı (L) sabit hedeflere
dizer, doygunluğu (C) uçlarda kısar ve sRGB gamına sığana dek ikiye bölerek indirir.

Kontrast kapısı (MOT-BAS-43c): temanın her metin / zemin çifti iki kipte WCAG 2.x oranıyla ölçülür (göreli parlaklık,
yuvarlamasız); metin en az 4.5 (1.4.3), odak halkası en az 3 (1.4.11). Tek çift altındaysa hiçbir dosya yazılmaz.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata

VARSAYILAN_DIZIN = "tasarim-dili"  # hat.BRANDKIT_RE bu adı tanır: üretimden sonra yön istemi yeniden çıkmaz
IMZA = "yh brandkit"

ROLLER = ("ana", "ikincil", "vurgu", "yuzey", "metin")
ADIMLAR = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950)
# açıklık hedefi (OKLCH L) ve doygunluk payı (taban C'nin oranı): ortada dolu, uçlarda kısık
ACIKLIK = {50: 0.97, 100: 0.94, 200: 0.88, 300: 0.80, 400: 0.71, 500: 0.62, 600: 0.50, 700: 0.42, 800: 0.35, 900: 0.28, 950: 0.21}
DOYGUNLUK = {50: 0.20, 100: 0.35, 200: 0.55, 300: 0.75, 400: 0.92, 500: 1.0, 600: 1.0, 700: 0.90, 800: 0.75, 900: 0.60, 950: 0.45}

# tema rolü → (açık adım, koyu adım) ; renk rolü ön ekte
TEMA: dict[str, tuple[str, int, int]] = {
    "zemin": ("yuzey", 50, 950),
    "yuzey": ("yuzey", 100, 900),
    "kenar": ("yuzey", 200, 800),
    "metin": ("metin", 900, 50),
    "metin-soluk": ("metin", 700, 300),
    "ana": ("ana", 600, 400),
    "ana-ustu": ("ana", 50, 950),
    "ikincil": ("ikincil", 600, 400),
    "ikincil-ustu": ("ikincil", 50, 950),
    "vurgu": ("vurgu", 700, 300),
    "odak": ("vurgu", 500, 400),
}

KONTRAST_METIN = 4.5  # WCAG 2.x 1.4.3 (AA, normal metin)
KONTRAST_OGE = 3.0  # WCAG 2.x 1.4.11 (metin dışı arayüz öğesi: odak halkası)
# (ön, arka, eşik): ön tema rolü arka tema rolünün üstünde okunur
CIFTLER: tuple[tuple[str, str, float], ...] = (
    ("metin", "zemin", KONTRAST_METIN),
    ("metin", "yuzey", KONTRAST_METIN),
    ("metin-soluk", "zemin", KONTRAST_METIN),
    ("metin-soluk", "yuzey", KONTRAST_METIN),
    ("ana-ustu", "ana", KONTRAST_METIN),
    ("ikincil-ustu", "ikincil", KONTRAST_METIN),
    ("vurgu", "zemin", KONTRAST_METIN),
    ("vurgu", "yuzey", KONTRAST_METIN),
    ("odak", "zemin", KONTRAST_OGE),
)

YAZI_ORANI = 1.25
YAZI_BOYUT = ("xs", "sm", "md", "lg", "xl", "2xl", "3xl", "4xl")  # md = 1rem; altı -2, -1; üstü +1 … +5
BOSLUK_ADIM = (0, 1, 2, 3, 4, 6, 8, 12, 16)


# --- renk dönüşümü ----------------------------------------------------------------------------------------------------


def _dogrusal(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gama(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_oku(deger: str) -> tuple[float, float, float]:
    """`#rgb` ya da `#rrggbb` → sRGB 0–1."""
    m = re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", deger.strip())
    if not m:
        raise YhHata(f"renk hex değil: {deger} (ör. #2563eb)")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return r, g, b


def hex_yaz(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02x}" for c in rgb)


def _dogrusal_oklab(r: float, g: float, b: float) -> tuple[float, float, float]:
    l_ = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def _oklab_dogrusal(L: float, a: float, b: float) -> tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_**3, m_**3, s_**3
    return (
        4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3,
        -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3,
        -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3,
    )


def srgb_oklch(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """sRGB 0–1 → OKLCH (L 0–1, C, H derece). Gri için H = 0."""
    L, a, b = _dogrusal_oklab(*(_dogrusal(c) for c in rgb))
    C = math.hypot(a, b)
    H = math.degrees(math.atan2(b, a)) % 360 if C > 1e-4 else 0.0
    return L, C, H


def _oklch_dogrusal(L: float, C: float, H: float) -> tuple[float, float, float]:
    t = math.radians(H)
    return _oklab_dogrusal(L, C * math.cos(t), C * math.sin(t))


def gamda(L: float, C: float, H: float, pay: float = 1e-6) -> bool:
    return all(-pay <= c <= 1 + pay for c in _oklch_dogrusal(L, C, H))


def oklch_srgb(L: float, C: float, H: float) -> tuple[float, float, float]:
    r, g, b = _oklch_dogrusal(L, C, H)
    return _gama(max(0.0, r)), _gama(max(0.0, g)), _gama(max(0.0, b))


def gama_sigdir(L: float, C: float, H: float) -> float:
    """Ton ve açıklık sabit, C sRGB gamına sığana dek ikiye bölünerek iner."""
    if gamda(L, C, H):
        return C
    alt, ust = 0.0, C
    for _ in range(30):
        orta = (alt + ust) / 2
        alt, ust = (orta, ust) if gamda(L, orta, H) else (alt, orta)
    return alt


@dataclass(frozen=True)
class Basamak:
    adim: int
    L: float
    C: float
    H: float
    hex: str

    def css(self) -> str:
        return f"oklch({self.L:.4f} {self.C:.4f} {self.H:.2f})"


def merdiven(L: float, C: float, H: float) -> list[Basamak]:
    """Tabandan 11 basamak (50–950): ton sabit, açıklık hedefte, doygunluk payla kısılıp gama sığdırılır."""
    del L  # taban açıklığı merdiveni kaydırmaz: adımlar her rolde aynı açıklıkta, temalar rol değiştirince tutarlı
    cikti = []
    for adim in ADIMLAR:
        la, ha = ACIKLIK[adim], round(H, 2)
        ca = math.floor(gama_sigdir(la, C * DOYGUNLUK[adim], ha) * 1e4) / 1e4  # aşağı yuvarla: yazılan değer de gamda
        cikti.append(Basamak(adim, la, ca, ha, hex_yaz(oklch_srgb(la, ca, ha))))
    return cikti


# --- kontrast kapısı --------------------------------------------------------------------------------------------------


def parlaklik(hx: str) -> float:
    """WCAG 2.x göreli parlaklık (sRGB doğrusal, Rec. 709 katsayıları)."""
    r, g, b = (_dogrusal(c) for c in hex_oku(hx))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a: str, b: str) -> float:
    """İki hex arasında WCAG kontrast oranı (1–21); sıra önemsiz, yuvarlanmaz."""
    x, y = sorted((parlaklik(a), parlaklik(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


@dataclass(frozen=True)
class Cift:
    kip: str
    on: str
    arka: str
    on_hex: str
    arka_hex: str
    oran: float
    esik: float

    @property
    def gecti(self) -> bool:
        return self.oran >= self.esik

    def metin(self) -> str:
        return f"{self.kip} {self.on} / {self.arka} {self.oran:.2f} (≥ {self.esik:g}; {self.on_hex} / {self.arka_hex})"


def _tema_hex(tk: dict[str, Any], kip: str, ad: str) -> str:
    try:
        _, rol, adim = tk["tema"][kip][ad]["$value"].strip("{}").split(".")
        return str(tk["renk"][rol][adim]["$value"]["hex"])
    except (KeyError, ValueError):
        raise YhHata(f"tema rolü çözülemedi: {kip}.{ad}") from None


def kontrast_denetle(tk: dict[str, Any]) -> list[Cift]:
    """Temanın her iki kipinde CIFTLER'i ölçer (theme.css'in yazdığı hex üzerinden)."""
    cikti = []
    for kip in ("acik", "koyu"):
        for on, arka, esik in CIFTLER:
            oh, ah = _tema_hex(tk, kip, on), _tema_hex(tk, kip, arka)
            cikti.append(Cift(kip, on, arka, oh, ah, kontrast(oh, ah), esik))
    return cikti


def kontrast_kapisi(tk: dict[str, Any]) -> list[Cift]:
    """Bütün çiftler geçerse ölçümü döndürür; tek çift eşik altındaysa YhHata (tasarım dili yazılmaz)."""
    olcum = kontrast_denetle(tk)
    kalan = [c for c in olcum if not c.gecti]
    if kalan:
        raise YhHata(
            "okunması zor renk çifti, tasarım dili yazılmadı: "
            + "; ".join(c.metin() for c in kalan)
            + " · başka taban renk ver (--renk rol=#hex)"
        )
    return olcum


# --- yön girdisi ------------------------------------------------------------------------------------------------------


@dataclass
class Yon:
    ad: str
    ruh: str = ""
    renkler: dict[str, str] = field(default_factory=dict)  # rol → taban hex (ana zorunlu; eksikler anadan türer)
    yazilar: dict[str, str] = field(default_factory=dict)  # baslik, govde, kod
    kose: float = 8.0  # px
    bosluk: float = 4.0  # px taban

    @classmethod
    def metinden(cls, metin: str) -> Yon:
        """`YÖN n: ad — ruh` ya da `ad — ruh` → ad + ruh."""
        temiz = re.sub(r"^\s*YÖN\s*\d+\s*:\s*", "", metin, flags=re.IGNORECASE).strip()
        if not temiz:
            raise YhHata("yön boş")
        ad, _, ruh = _bol(temiz)
        return cls(ad=ad, ruh=ruh)


def _bol(metin: str) -> tuple[str, str, str]:
    parca = re.split(r"\s+[—–-]\s+", metin, maxsplit=1)
    return (parca[0].strip(), "—", parca[1].strip()) if len(parca) == 2 else (metin.strip(), "", "")


def anahtar_deger(liste: list[str], ne: str) -> dict[str, str]:
    """`--renk ana=#2563eb` gibi `ad=değer` listesi → sözlük."""
    cikti: dict[str, str] = {}
    for oge in liste:
        ad, esit, deger = oge.partition("=")
        ad = ad.strip().lower().replace("ü", "u").replace("ı", "i")
        if not esit or not ad or not deger.strip():
            raise YhHata(f"{ne}: `ad=değer` bekleniyor: {oge}")
        cikti[ad] = deger.strip()
    return cikti


def _tabanlar(yon: Yon) -> dict[str, tuple[float, float, float, str]]:
    """Rol → (L, C, H, kaynak). `ana` zorunlu; verilmeyen roller anadan türer (kaynak `türedi`)."""
    bilinmeyen = sorted(set(yon.renkler) - set(ROLLER))
    if bilinmeyen:
        raise YhHata(f"bilinmeyen renk rolü: {', '.join(bilinmeyen)} (roller: {', '.join(ROLLER)})")
    if "ana" not in yon.renkler:
        raise YhHata("ana renk gerekli: --renk ana=#rrggbb (yön isteminin paletinden)")
    taban = {r: (*srgb_oklch(hex_oku(h)), hex_yaz(hex_oku(h))) for r, h in yon.renkler.items()}
    _, c, h, _ = taban["ana"]
    turet = {
        "ikincil": (0.62, c * 0.7, (h + 40) % 360),
        "vurgu": (0.62, max(c, 0.12), (h + 180) % 360),
        "yuzey": (0.62, min(c, 0.012), h),
        "metin": (0.62, min(c, 0.02), h),
    }
    for rol, (la, ca, ha) in turet.items():
        if rol not in taban:
            taban[rol] = (la, ca, ha, "türedi")
    return {r: taban[r] for r in ROLLER}


# --- üretim -----------------------------------------------------------------------------------------------------------


def _renk_token(b: Basamak) -> dict[str, Any]:
    return {"$type": "color", "$value": {"colorSpace": "oklch", "components": [b.L, b.C, b.H], "hex": b.hex}}


def _olcu(deger: float, birim: str = "px") -> dict[str, Any]:
    return {"value": int(deger) if float(deger).is_integer() else round(deger, 3), "unit": birim}


def _aile(ad: str, yedek: str) -> list[str]:
    return [ad, *(y for y in ("system-ui", yedek) if y != ad)] if ad else ["system-ui", yedek]


def tokens(yon: Yon, tarih: str) -> dict[str, Any]:
    """DTCG 2025.10 token ağacı: renk (rol × 50–950), tema (açık / koyu takma ad), yazı, boşluk, köşe."""
    tabanlar = _tabanlar(yon)
    renk: dict[str, Any] = {}
    for rol, (L, C, H, kaynak) in tabanlar.items():
        grup: dict[str, Any] = {"$description": f"taban {kaynak}"}
        for b in merdiven(L, C, H):
            grup[str(b.adim)] = _renk_token(b)
        renk[rol] = grup
    tema = {
        kip: {
            ad: {"$type": "color", "$value": f"{{renk.{rol}.{ac if kip == 'acik' else ko}}}"}
            for ad, (rol, ac, ko) in TEMA.items()
        }
        for kip in ("acik", "koyu")
    }
    y = yon.yazilar
    yazi: dict[str, Any] = {
        "aile": {
            "baslik": {"$type": "fontFamily", "$value": _aile(y.get("baslik", ""), "sans-serif")},
            "govde": {"$type": "fontFamily", "$value": _aile(y.get("govde", ""), "sans-serif")},
            "kod": {"$type": "fontFamily", "$value": _aile(y.get("kod", ""), "monospace")},
        },
        "boyut": {
            ad: {"$type": "dimension", "$value": _olcu(round(YAZI_ORANI ** (i - 2), 3), "rem")} for i, ad in enumerate(YAZI_BOYUT)
        },
        "kalinlik": {"normal": {"$type": "fontWeight", "$value": 400}, "kalin": {"$type": "fontWeight", "$value": 700}},
        "satir": {"$type": "number", "$value": 1.5},
    }
    bosluk = {str(n): {"$type": "dimension", "$value": _olcu(yon.bosluk * n)} for n in BOSLUK_ADIM}
    kose = {
        "sm": {"$type": "dimension", "$value": _olcu(yon.kose / 2)},
        "md": {"$type": "dimension", "$value": _olcu(yon.kose)},
        "lg": {"$type": "dimension", "$value": _olcu(yon.kose * 2)},
        "tam": {"$type": "dimension", "$value": _olcu(9999)},
    }
    return {
        "$description": f"{yon.ad}" + (f" — {yon.ruh}" if yon.ruh else ""),
        "$extensions": {"yh": {"uretici": IMZA, "yon": yon.ad, "ruh": yon.ruh, "tarih": tarih}},
        "renk": renk,
        "tema": tema,
        "yazi": yazi,
        "bosluk": bosluk,
        "kose": kose,
    }


def _ad(yol: list[str]) -> str:
    return "--" + "-".join(yol)


def _deger_css(t: dict[str, Any]) -> str:
    v = t["$value"]
    if t["$type"] == "fontFamily":
        return ", ".join(a if a in ("system-ui", "sans-serif", "serif", "monospace") else f'"{a}"' for a in v)
    if t["$type"] == "dimension":
        return f"{v['value']}{v['unit']}"
    return str(v)


def theme_css(tk: dict[str, Any]) -> str:
    """tokens.json'dan CSS değişkenleri: hex taban + OKLCH (destek varsa), açık / koyu tema (data-theme + sistem tercihi)."""
    yh = tk["$extensions"]["yh"]
    hexler, oklchler, digerleri = [], [], []
    for rol, grup in tk["renk"].items():
        for adim, t in grup.items():
            if adim.startswith("$"):
                continue
            L, C, H = t["$value"]["components"]
            hexler.append(f"  {_ad(['renk', rol, adim])}: {t['$value']['hex']};")
            oklchler.append(f"  {_ad(['renk', rol, adim])}: oklch({L:.4f} {C:.4f} {H:.2f});")
    for grup_ad in ("yazi", "bosluk", "kose"):
        digerleri += _duz(tk[grup_ad], [grup_ad])

    def tema(kip: str) -> list[str]:
        satir = []
        for ad, t in tk["tema"][kip].items():
            hedef = t["$value"].strip("{}").split(".")
            satir.append(f"  --{ad}: var({_ad(hedef)});")
        return satir

    koyu = tema("koyu")
    return "\n".join(
        [
            f"/* {IMZA}: {yh['yon']} · {yh['tarih']} · tokens.json'dan üretildi; elle değişiklik yeniden üretimde gider */",
            ":root {",
            *hexler,
            *digerleri,
            "}",
            "",
            "@supports (color: oklch(0 0 0)) {",
            "  :root {",
            *("  " + s for s in oklchler),
            "  }",
            "}",
            "",
            ':root,\n[data-theme="light"] {',
            "  color-scheme: light;",
            *tema("acik"),
            "}",
            "",
            '[data-theme="dark"] {',
            "  color-scheme: dark;",
            *koyu,
            "}",
            "",
            "@media (prefers-color-scheme: dark) {",
            '  :root:not([data-theme="light"]) {',
            "    color-scheme: dark;",
            *("  " + s for s in koyu),
            "  }",
            "}",
            "",
        ]
    )


def _duz(agac: dict[str, Any], yol: list[str]) -> list[str]:
    cikti = []
    for ad, deger in agac.items():
        if ad.startswith("$") or not isinstance(deger, dict):
            continue
        if "$value" in deger:
            cikti.append(f"  {_ad([*yol, ad])}: {_deger_css(deger)};")
        else:
            cikti += _duz(deger, [*yol, ad])
    return cikti


def brand_md(tk: dict[str, Any]) -> str:
    yh = tk["$extensions"]["yh"]
    ruh = yh["ruh"] or "belirtilmedi"
    renk = tk["renk"]
    satirlar = [
        f"# Marka: {yh['yon']}",
        "",
        f"> {IMZA} üretti ({yh['tarih']}). Kaynak `tokens.json`, tema `theme.css`. Değişiklik tokens üzerinden yapılır;",
        "> bu not ve tema yeniden üretilir.",
        "",
        "## Yön ve ton",
        "",
        f"- Yön: **{yh['yon']}**. Ruh: {ruh}.",
        "- Arayüz metni bu ruhta: kısa, düz, kullanıcıya doğrudan. Ünlem, abartı ve iç jargon yok.",
        "- Aynı şeye her yerde aynı ad; düğme metni eylemdir (Kaydet, Gönder), belirsiz değil (Tamam).",
        "",
        "## Renkler",
        "",
        "Her rolün 50–950 merdiveni OKLCH'de: ton sabit, açıklık adım adım, doygunluk uçlarda kısık, sRGB gamında.",
        "",
        "| rol | taban | 500 (OKLCH) | açık tema | koyu tema |",
        "|---|---|---|---|---|",
    ]
    for rol, grup in renk.items():
        b = grup["500"]["$value"]
        L, C, H = b["components"]
        temalar = [(ad, r, ac, ko) for ad, (r, ac, ko) in TEMA.items() if r == rol]
        acik = ", ".join(f"`--{ad}` {ac}" for ad, _, ac, _ in temalar) or "-"
        koyu = ", ".join(f"`--{ad}` {ko}" for ad, _, _, ko in temalar) or "-"
        satirlar.append(
            f"| {rol} | {grup['$description'].removeprefix('taban ')} | `oklch({L} {C} {H})` {b['hex']} | {acik} | {koyu} |"
        )
    satirlar += [
        "",
        "## Kontrast",
        "",
        f"WCAG 2.x oranı; metin en az {KONTRAST_METIN:g}:1, odak halkası en az {KONTRAST_OGE:g}:1. Altında kalan çift olsaydı",
        "bu dosyalar yazılmazdı.",
        "",
        "| ön / arka | açık | koyu | eşik |",
        "|---|---|---|---|",
    ]
    olcum = {(c.kip, c.on, c.arka): c for c in kontrast_denetle(tk)}
    for on, arka, esik in CIFTLER:
        ac, ko = olcum[("acik", on, arka)], olcum[("koyu", on, arka)]
        satirlar.append(f"| `--{on}` / `--{arka}` | {ac.oran:.2f} | {ko.oran:.2f} | {esik:g} |")
    aile = tk["yazi"]["aile"]
    satirlar += [
        "",
        "## Yazı",
        "",
        f"- Başlık: {aile['baslik']['$value'][0]} · gövde: {aile['govde']['$value'][0]} · kod: {aile['kod']['$value'][0]}.",
        f"- Boyut ölçeği {YAZI_ORANI} oran, gövde 1rem; satır yüksekliği 1.5; iki kalınlık (400, 700).",
        f"- Boşluk tabanı {tk['bosluk']['1']['$value']['value']}px; köşe {tk['kose']['md']['$value']['value']}px.",
        "",
        "## Logo kullanımı",
        "",
        "- Logo yalnız `--zemin` ya da `--ana` üstünde; çevresinde logo yüksekliğinin yarısı kadar boş alan.",
        "- Logo rengi merdivenden: açık temada `ana` 600 ya da `metin` 900, koyu temada `metin` 50.",
        "- Logo yoksa yer tutucu ürün adıdır, başlık yazı tipiyle; başka markanın logosu ya da ikonu kullanılmaz.",
        "",
        "## Yapılır",
        "",
        "- Renk, boşluk, köşe ve yazı yalnız değişkenlerden (`var(--…)`); elle hex ya da piksel yok.",
        "- Açık ve koyu temayı birlikte dene; metin / zemin çifti en az 4.5:1 okunur.",
        "- Vurgu rengi az ve tek amaçlı: dikkat çekilecek tek öğe.",
        "",
        "## Yapılmaz",
        "",
        "- Merdiven dışı yeni renk, tema dışı gölge ya da degrade ekleme; gerekiyorsa tokens'a rol ekle.",
        "- Bilgiyi yalnız renkle verme (simge ya da metin de olsun).",
        "- Logoyu eğme, gerdirme, gölgeleme, yeniden renklendirme.",
        "",
    ]
    return "\n".join(satirlar)


# --- yön kararı + yazım -----------------------------------------------------------------------------------------------


def secilen_yon(ayar: Ayar) -> str:
    """`tasarim` konusundaki kararın cevabı (yh hat kararlar yon → yh cevap). Yoksa boş."""
    from .bilgi import kararlar_bul
    from .harita import Harita

    h = Harita.yukle(ayar)
    for m in h.maddeler.values():
        if m.deger("konu") != "tasarim" or not m.deger("karar") or h.etkin(m) == "-":
            continue
        try:
            return kararlar_bul(ayar, str(m.deger("karar"))).cevap.strip()
        except YhHata:
            continue
    return ""


def _yh_uretti(p: Path) -> bool:
    try:
        metin = p.read_text(encoding="utf-8")
    except OSError:
        return False
    if p.suffix == ".json":
        try:
            return bool(json.loads(metin).get("$extensions", {}).get("yh", {}).get("uretici") == IMZA)
        except (ValueError, AttributeError):
            return False
    return IMZA in metin[:400]


def uret(
    ayar: Ayar,
    yon_metni: str = "",
    renkler: dict[str, str] | None = None,
    yazilar: dict[str, str] | None = None,
    olculer: dict[str, str] | None = None,
    hedef: str = "",
    tarih: str = "",
) -> str:
    """Seçilen yönü üç dosyaya yazar (`tasarim-dili/` ya da `--yol`). Yön verilmezse `tasarim` kararı. Elle yazılmış
    (yh imzası olmayan) dosyanın üstüne yazmaz; yh'nin ürettiği yenilenir."""
    yon_metni = yon_metni.strip() or secilen_yon(ayar)
    if not yon_metni:
        raise YhHata('yön yok: önce yh hat kararlar istem → yon → yh cevap; ya da --oneri "<ad — ruh>"')
    yon = Yon.metinden(yon_metni)
    yon.renkler = dict(renkler or {})
    yon.yazilar = {k: v for k, v in (yazilar or {}).items()}
    bilinmeyen = sorted(set(yon.yazilar) - {"baslik", "govde", "kod"})
    if bilinmeyen:
        raise YhHata(f"bilinmeyen yazı rolü: {', '.join(bilinmeyen)} (baslik, govde, kod)")
    for ad, deger in (olculer or {}).items():
        if ad not in ("kose", "bosluk"):
            raise YhHata(f"bilinmeyen ölçü: {ad} (kose, bosluk; px)")
        try:
            sayi = float(deger.removesuffix("px"))
        except ValueError:
            raise YhHata(f"ölçü sayı değil: {ad}={deger}") from None
        if not 0 <= sayi <= 64:
            raise YhHata(f"ölçü 0–64 px dışında: {ad}={deger}")
        setattr(yon, ad, sayi)
    from .brandkit_surum import ayar_yaz, ayarli, gozden_gecir, surum_satiri

    dizin = Path(hedef or ayarli(ayar)[0] or VARSAYILAN_DIZIN)
    dizin = (dizin if dizin.is_absolute() else ayar.kok / dizin).resolve()
    if not dizin.is_relative_to(ayar.kok.resolve()):
        raise YhHata(f"hedef proje dışında: {dizin}")
    if dizin == ayar.harita.resolve() or dizin.is_relative_to(ayar.harita.resolve()):
        raise YhHata("hedef harita klasörünün içinde olamaz")
    tk = tokens(yon, tarih or date.today().isoformat())
    olcum = kontrast_kapisi(tk)  # geçmezse burada durur: hiçbir dosya yazılmaz
    dosyalar = {
        "tokens.json": json.dumps(tk, ensure_ascii=False, indent=2) + "\n",
        "theme.css": theme_css(tk),
        "BRAND.md": brand_md(tk),
    }
    elle = [ad for ad in dosyalar if (dizin / ad).exists() and not _yh_uretti(dizin / ad)]
    if elle:
        raise YhHata(f"elle yazılmış dosya var, üstüne yazılmaz: {', '.join(elle)} ({dizin}); başka --yol ver")
    dizin.mkdir(parents=True, exist_ok=True)
    for ad, metin in dosyalar.items():
        (dizin / ad).write_text(metin, encoding="utf-8", newline="\n")
    from . import olay

    olay.yaz(ayar.durum_dizini, "brandkit", yon=yon.ad, yol=str(dizin.relative_to(ayar.kok.resolve())))
    surum, eski = ayar_yaz(ayar, dizin)
    goreli = dizin.relative_to(ayar.kok.resolve()).as_posix()
    turedi = [r for r in ROLLER if r not in yon.renkler]
    en_dusuk = min((c for c in olcum if c.esik == KONTRAST_METIN), key=lambda c: c.oran)
    return "\n".join(
        [
            f"brandkit yazıldı: {goreli}/ (tokens.json, theme.css, BRAND.md) · yön {yon.ad}",
            f"  renk: {len(ROLLER)} rol × {len(ADIMLAR)} basamak OKLCH"
            + (f" · anadan türedi: {', '.join(turedi)}" if turedi else ""),
            f"  kontrast: {len(olcum)} çift geçti (iki tema) · en düşük metin çifti {en_dusuk.metin()}",
            surum_satiri(surum, eski, gozden_gecir(ayar, surum)),
        ]
    )
