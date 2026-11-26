"""Yarım projede mimari denetim, 1. soru (MOT-BAS-10a, F-0006): amaç ↔ mimari.

`yh yarim mimari` salt okuma bir özet verir: proje amacı (kişinin `amac` kararı; yoksa README tahmini, kişi doğrular), kod
haritasından (EKL-KUR-1f) dallar arası içe aktarma yönleri, döngüler, merkez ve büyük modüller, sıcak noktalar, koddan okunan
kararlar ve bunlardan çıkan işaretler. "Daha iyi yöntem var mı" sorusu fikir merdiveniyle (§21.2) cevaplanır:
`--fikir` `konu: mimari` fikir kartı açar (özet İç tarama'ya yazılır); Claude dış taramayı yapar, gerekçeli öneriyi kartın
Seçilen yol bölümüne yazar (`cevap … · kanıt … · öneri …`). Kart kanıtlı olunca özet öneriyi gösterir; bulgular haritaya
MOT-BAS-10d ile girer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .ayar import Ayar
from .bicim import not_ayristir, not_yaz
from .hata import YhHata

MERKEZ_GIREN = 5  # en az bu kadar modülün içe aktardığı modül "merkez"
BUYUK_SATIR = 800  # bu satırın üstü "büyük modül"
YIGILMA = 0.7  # kod satırlarının bu oranından çoğu tek dalda: yığılma
README_ADLARI = ("README.md", "README.rst", "README.txt", "README")
KONU = "mimari"


@dataclass
class Ozet:
    amac: str
    amac_kaynak: str  # "karar K-…" · "README (tahmin)" · ""
    kaynak: str  # kod haritası kaynağı: stdlib | graphify
    dallar: list[tuple[str, int, int]]  # (yol, dosya, satır)
    yonler: list[tuple[str, str, int]]  # (kaynak dal, hedef dal, içe aktarma sayısı)
    donguler: list[tuple[str, str]]
    merkez: list[tuple[str, int, int]]  # (dosya, giren, satır)
    buyuk: list[tuple[str, int]]
    sicak: list[tuple[str, int, int]]
    kararlar: list[tuple[str, str]]  # (konu, cevap)
    isaretler: list[str] = field(default_factory=list)
    kart: Any = None


def _readme_amaci(ayar: Ayar) -> str:
    """README'nin başlıktan sonraki ilk düz paragrafı (rozet, görsel, HTML atlanır); yoksa boş."""
    for ad in README_ADLARI:
        y = ayar.kok / ad
        if not y.is_file():
            continue
        parca: list[str] = []
        for s in y.read_text(encoding="utf-8", errors="replace").splitlines():
            t = s.strip()
            if not t:
                if parca:
                    break
                continue
            if t.startswith(("#", "!", "[!", "<", "=", "-->", "```", "|")) or set(t) <= set("=-~*"):
                if parca:
                    break
                continue
            parca.append(t)
        if parca:
            return re.sub(r"\s+", " ", " ".join(parca))[:300]
    return ""


def amac(ayar: Ayar) -> tuple[str, str]:
    """(amaç, kaynak): kişinin `amac` kararı önce (MOT-BAS-2b), yoksa README tahmini."""
    from .bilgi import kararlar

    ak = [k for k in kararlar(ayar) if k.konu == "amac" and k.cevap.strip()]
    if ak:
        return ak[-1].cevap.strip()[:300], f"karar {ak[-1].id}"
    r = _readme_amaci(ayar)
    return (r, "README (tahmin)") if r else ("", "")


def mimari_karti(ayar: Ayar) -> Any:
    """`konu: mimari` fikir kartı (en yenisi); yoksa None."""
    from . import fikir

    secili = [k for k in fikir.kartlar(ayar) if k.on.get("konu") == KONU and k.durum != "reddedildi"]
    return secili[-1] if secili else None


def ozet(ayar: Ayar) -> Ozet:
    from .kesif import kod_haritasi, sicak_noktalar
    from .yarim import KOK, _proje_dosyasi, dal_yollari, dal_yolu, koddan_kararlar

    a, ak = amac(ayar)
    kh = kod_haritasi(ayar)
    moduller: dict[str, Any] = {g: v for g, v in kh.get("moduller", {}).items() if _proje_dosyasi(ayar, g)}
    yollar, _ = dal_yollari(ayar, sorted(moduller))
    dal = {g: dal_yolu(g, yollar) for g in moduller}
    boy: dict[str, list[int]] = {}
    for g, v in moduller.items():
        b = boy.setdefault(dal[g], [0, 0])
        b[0] += 1
        b[1] += int(v.get("satir", 0))
    dallar = sorted(((y, n, s) for y, (n, s) in boy.items()), key=lambda x: -x[2])
    kenar: dict[tuple[str, str], int] = {}
    for g, v in moduller.items():
        for h in v.get("import", []):
            if h in dal and dal[h] != dal[g]:
                kenar[(dal[g], dal[h])] = kenar.get((dal[g], dal[h]), 0) + 1
    yonler = sorted(((x, y, n) for (x, y), n in kenar.items()), key=lambda t: (-t[2], t[0], t[1]))
    donguler = sorted({(min(x, y), max(x, y)) for (x, y) in kenar if (y, x) in kenar})
    giren: dict[str, int] = {}
    for v in moduller.values():
        for h in v.get("import", []):
            giren[h] = giren.get(h, 0) + 1
    merkez = sorted(
        ((g, n, int(moduller[g].get("satir", 0))) for g, n in giren.items() if g in moduller and n >= MERKEZ_GIREN),
        key=lambda t: (-t[1], -t[2]),
    )
    satir = {g: int(v.get("satir", 0)) for g, v in moduller.items()}
    buyuk = sorted(((g, s) for g, s in satir.items() if s > BUYUK_SATIR), key=lambda t: -t[1])
    sicak = [x for x in sicak_noktalar(ayar, {"moduller": moduller}, 5)]
    kararlar = [(k.konu, k.cevap) for k in koddan_kararlar(ayar)]
    o = Ozet(a, ak, str(kh.get("kaynak", "")), dallar, yonler, donguler, merkez, buyuk, sicak, kararlar)
    o.kart = mimari_karti(ayar)
    o.isaretler = isaretler(o, KOK)
    return o


def isaretler(o: Ozet, kok: str = ".") -> list[str]:
    """Kanıtlı işaretler: değerlendirmenin dayanağı. Hüküm değil; Claude amaçla tartıp öneriye çevirir."""
    st: list[str] = []
    if not o.amac:
        st.append("amaç yok: README'de de bulunamadı; önce amacı geri çıkar (MOT-BAS-2b), mimari amaca göre ölçülür")
    elif o.amac_kaynak.startswith("README"):
        st.append("amaç README tahmini: kişi doğrulamadan öneri kesinleşmez (MOT-BAS-2b)")
    if o.kaynak == "graphify":
        st.append("kod haritası graphify-out'tan: dal yönleri burada sayılmadı; graphify sorgusuyla bak")
    for x, y in o.donguler:
        st.append(f"döngü: {x} ↔ {y} birbirini içe aktarıyor (katman sınırı belirsiz)")
    toplam = sum(s for _, _, s in o.dallar)
    if len(o.dallar) > 1 and toplam and o.dallar[0][2] / toplam > YIGILMA:
        y, _, s = o.dallar[0]
        st.append(f"yığılma: kodun %{round(100 * s / toplam)}'i tek dalda ({y})")
    merkez = {g for g, _, _ in o.merkez}
    for g, s in o.buyuk:
        if g in merkez:
            st.append(f"tanrı modül adayı: {g} ({s} satır, çok modül buna bağlı)")
    if o.dallar and all(y == kok for y, _, _ in o.dallar) and sum(n for _, n, _ in o.dallar) > 8:
        st.append("katman yok: bütün kod kökte")
    if o.dallar and not any(k == "test" for k, _ in o.kararlar):
        st.append("test komutu bulunamadı: mimari değişiklik güvencesiz")
    return st


def _yer(y: str) -> str:
    return "kök" if y == "." else y


def metin(o: Ozet) -> str:
    st = ["# Mimari denetim 1/3: amaç ↔ mimari (MOT-BAS-10a)", ""]
    st.append(f"**Amaç:** {o.amac or '—'}" + (f" ({o.amac_kaynak})" if o.amac_kaynak else ""))
    st.append("**Dallar:** " + (" · ".join(f"{_yer(y)} {n} dosya / {s} satır" for y, n, s in o.dallar[:8]) or "—"))
    yon = " · ".join(f"{_yer(x)} → {_yer(y)} ({n})" for x, y, n in o.yonler[:10])
    st.append("**Yönler:** " + (yon or "dallar arası içe aktarma yok"))
    if o.merkez:
        st.append("**Merkez modüller:** " + ", ".join(f"{g} ({n} giren, {s} satır)" for g, n, s in o.merkez[:5]))
    if o.buyuk:
        st.append("**Büyük modüller:** " + ", ".join(f"{g} ({s})" for g, s in o.buyuk[:5]))
    if o.sicak:
        st.append("**Sıcak noktalar:** " + ", ".join(f"{g} ({n} değişim)" for g, n, _ in o.sicak))
    st.append("**Koddan kararlar:** " + (" · ".join(f"{k}: {c[:50]}" for k, c in o.kararlar) or "—"))
    st += ["", "**İşaretler:**"]
    st += [f"- {x}" for x in o.isaretler] or ["- yok"]
    st.append("")
    k = o.kart
    if k is None:
        st += [
            "Sıradaki: daha iyi yöntem var mı (§21.2): yh yarim mimari --fikir (konu: mimari fikir kartı, özet İç tarama'ya)",
        ]
    elif k.durum in ("kanitli", "yerlesti") and k.secilen_yol():
        st += [
            f"**Öneri ({k.id}, {k.durum}):** {k.secilen_yol()[:600]}",
            "Sıradaki: bulgular haritaya (MOT-BAS-10d): yh yarim bulgular --uygula --dugum <ID>"
            " (küçük → madde; büyük → kisi:: karar + tek soru)",
        ]
    else:
        st += [
            f"Kart: {k.id} ({k.durum}) · {k.yol.name}",
            "1. dış tarama (§21.2, en az 3 benzer proje / mimari kalıp): uyum + karar tablosu",
            "2. Seçilen yol'a gerekçeli öneri, menü değil: `cevap: uygun | kısmen | değil · kanıt: <dosya / işaret / depo>"
            " · öneri: <tek yol, neden>`",
            f"3. yh fikir dogrula {k.id}; kanıtlı olunca yh yarim mimari öneriyi gösterir",
        ]
    return "\n".join(st)[:3072]


def fikir_ac(ayar: Ayar, o: Ozet) -> Any:
    """`konu: mimari` fikir kartı (varsa olanı döner); özet İç tarama'ya yazılır."""
    from . import fikir

    if o.kart is not None:
        return o.kart
    if not o.amac:
        raise YhHata("amaç yok: önce amacı geri çıkar (yh karar … konu amac, MOT-BAS-2b)")
    k = fikir.ac(ayar, f"Mimari denetim: {ayar.ad}", amac=o.amac, boyut="M", kaynak="ajan")
    fikir._durum_yaz(k, k.durum, konu=KONU)
    nt = not_ayristir(k.yol)
    i = nt.satirlar.index("## İç tarama") + 1
    ic = [
        "",
        "Mimari özet (yh yarim mimari):",
        "- dallar: " + (", ".join(f"{_yer(y)} {s} satır" for y, _, s in o.dallar[:8]) or "—"),
        "- yönler: " + (", ".join(f"{_yer(x)} → {_yer(y)} ({n})" for x, y, n in o.yonler[:8]) or "—"),
        "- kararlar: " + (", ".join(f"{a}: {c[:40]}" for a, c in o.kararlar) or "—"),
        *(f"- işaret: {x}" for x in o.isaretler),
    ]
    nt.satirlar[i:i] = ic
    not_yaz(k.yol, nt.satirlar)
    o.kart = fikir.kart_oku(k.yol)
    return o.kart
