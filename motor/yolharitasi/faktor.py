"""Faktör planları (F-0031): onaylı bölüm dal maddelerine `kaynak::` olur (MOT-BAS-40c).

Plan dosyası `planlar/<faktör>.md` (mimari, teknoloji, backend, uiux). Onay: ön bilgide `imza:` gövdenin özetine eşit
(`govde_imzasi`; onaydan sonra gövde değişirse plan onaysız sayılır). Onaylı planın dolu `##` bölümleri dal maddelerine
`kaynak:: [[planlar/<faktör>#<bölüm>]]` olarak bağlanır; `yh kaynak` yalnız o bölümü okur (token tasarrufu).

Faktör tablosu şablondan (MOT-BAS-40a): `[[faktor]]` (kod, baslik, sade) ve ortak `faktor_bolum` başlıkları; projenin
`.yolharitasi.toml` aynı anahtarları bunların yerine geçer. İkisi de yoksa `FAKTORLER` + `VARSAYILAN_BOLUM`. `iskelet`
planı bu başlıklarla, boş bölümlerle açar (boş bölüm kaynak olmaz; `bolumler` onu saymaz).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ayar import Ayar, sablon_oku
from .bicim import on_bilgi
from .hata import YhHata
from .metin import kokler

FAKTORLER = ("mimari", "teknoloji", "backend", "uiux")
VARSAYILAN_BOLUM = ("Bağlam", "Seçenekler", "Karar", "Yapı", "Riskler", "Açık sorular")
BOS_BOLUM = "<!-- doldurulacak -->"
UIUX = "uiux"  # tasarım dili (brandkit) bu faktör planına bağlanır (F-0032, MOT-BAS-44c)
BAGLANMAZ = ("açık sorular",)  # cevapsız soru onaylı karar değildir: kaynak olarak bağlanmaz, okunabilir


@dataclass
class Bolum:
    faktor: str
    baslik: str
    bas: int  # 1 tabanlı, başlık satırı
    son: int
    govde: str

    @property
    def bag(self) -> str:
        return f"[[planlar/{self.faktor}#{self.baslik}]]"

    @property
    def kisa(self) -> str:
        return f"{self.faktor}#{self.baslik}"


@dataclass(frozen=True)
class Tanim:
    kod: str
    baslik: str
    sade: str
    bolumler: tuple[str, ...]


def _sablon(ayar: Ayar) -> dict[str, Any]:
    try:
        return sablon_oku(ayar.sablon)
    except YhHata:
        return {}


def tanimlar(ayar: Ayar) -> list[Tanim]:
    """Faktör tablosu: projenin `[[faktor]]` / `faktor_bolum` anahtarı (varsa), yoksa şablonunki, yoksa varsayılan."""
    sab = _sablon(ayar)
    ham_bolum = ayar.ham["faktor_bolum"] if "faktor_bolum" in ayar.ham else sab.get("faktor_bolum")
    bolum = tuple(str(b).strip() for b in (ham_bolum or VARSAYILAN_BOLUM))
    if not bolum or any(not b for b in bolum) or len({b.casefold() for b in bolum}) != len(bolum):
        raise YhHata("faktor_bolum: boş olmayan, tekrarsız bölüm başlıkları gerekli")
    ham: list[dict[str, Any]] = ayar.ham["faktor"] if "faktor" in ayar.ham else sab.get("faktor") or []
    if not ham:
        ham = [{"kod": k, "baslik": k} for k in FAKTORLER]
    sonuc: list[Tanim] = []
    for d in ham:
        kod, baslik = str(d.get("kod") or "").strip(), str(d.get("baslik") or "").strip()
        if not kod or not baslik:
            raise YhHata("[[faktor]]: kod ve baslik gerekli")
        if not all(c.isascii() and (c.isalnum() or c == "-") for c in kod) or kod != kod.lower():
            raise YhHata(f"[[faktor]] {kod}: kod küçük ASCII harf, rakam ve `-` olur (dosya adı: planlar/<kod>.md)")
        if any(t.kod == kod for t in sonuc):
            raise YhHata(f"[[faktor]] {kod}: kod iki kez")
        sonuc.append(Tanim(kod, baslik, str(d.get("sade") or "").strip(), bolum))
    return sonuc


def kodlar(ayar: Ayar) -> tuple[str, ...]:
    return tuple(t.kod for t in tanimlar(ayar))


def tanim(ayar: Ayar, kod: str) -> Tanim | None:
    return next((t for t in tanimlar(ayar) if t.kod == kod), None)


def iskelet(ayar: Ayar, kod: str) -> str:
    """Plan gövdesi taslağı: `# <başlık>`, sade açıklama, ortak bölüm başlıkları boş (ön bilgi `taslak_yaz`, imza `imza_yaz`)."""
    t = tanim(ayar, kod)
    if t is None:
        raise YhHata(f"faktör yok: {kod} (tablo: {', '.join(kodlar(ayar))})")
    satirlar = [f"# {t.baslik}", ""]
    if t.sade:
        satirlar += [t.sade, ""]
    for b in t.bolumler:
        satirlar += [f"## {b}", "", BOS_BOLUM, ""]
    return "\n".join(satirlar)


def klasor(ayar: Ayar) -> Path:
    from .bilgi import klasor as bilgi_klasoru

    return bilgi_klasoru(ayar, "plan")


def _ayir(metin: str) -> tuple[dict[str, Any], list[str], int]:
    satirlar = metin.replace("\r\n", "\n").split("\n")
    on, son, _ = on_bilgi(satirlar)
    return on, satirlar, son


def govde_imzasi(metin: str) -> str:
    """Ön bilgi dışındaki gövdenin özeti (boşluk sonu farkı sayılmaz): onay imzası bununla yazılır ve denetlenir."""
    _, satirlar, son = _ayir(metin)
    govde = "\n".join(s.rstrip() for s in satirlar[son:]).strip()
    return hashlib.sha256(govde.encode("utf-8")).hexdigest()[:12]


def plan_yolu(ayar: Ayar, faktor: str) -> Path:
    return klasor(ayar) / f"{faktor}.md"


def taslak_yaz(ayar: Ayar, faktor: str, dugum: str = "") -> tuple[Path, bool]:
    """`planlar/<faktör>.md` taslağı: ön bilgi (imzasız) + `iskelet`. Var olan dosyanın üstüne yazmaz. Dönüş: (yol, yazıldı)."""
    from .bicim import not_yaz

    yol = plan_yolu(ayar, faktor)
    if yol.is_file():
        return yol, False
    govde = iskelet(ayar, faktor).split("\n")
    while govde and not govde[-1].strip():
        govde.pop()
    not_yaz(yol, ["---", "tur: plan", f"faktor: {faktor}", *([f"dugum: {dugum}"] if dugum else []), "---", *govde])
    return yol, True


def imza_yaz(ayar: Ayar, faktor: str, karar: str) -> str:
    """Kişi onayından sonra ön bilgiye `imza:` (gövde özeti) ve `onay:` (karar kimliği) yazar; gövdeye dokunmaz. Dönüş: imza."""
    from .bicim import not_yaz

    yol = plan_yolu(ayar, faktor)
    if not yol.is_file():
        raise YhHata(f"plan dosyası yok: {yol}")
    metin = yol.read_text(encoding="utf-8")
    imza = govde_imzasi(metin)
    _, satirlar, son = _ayir(metin)
    yeni = {"imza": imza, "onay": karar}
    if son == 0:
        ic, govde = ["tur: plan", f"faktor: {faktor}"], satirlar
    else:
        ic = [s for s in satirlar[1 : son - 1] if s.split(":", 1)[0].strip() not in yeni]
        govde = satirlar[son:]
    govde = list(govde)
    while govde and not govde[-1].strip():
        govde.pop()
    not_yaz(yol, ["---", *ic, *(f"{k}: {v}" for k, v in yeni.items()), "---", *govde])
    if govde_imzasi(yol.read_text(encoding="utf-8")) != imza:  # ön bilgi yazımı gövdeyi değiştirmemeli
        raise YhHata(f"imza yazımı gövdeyi değiştirdi: {yol}")
    return imza


def durum(ayar: Ayar, faktor: str) -> str:
    """yok | taslak (imza yok) | degisti (imza gövdeyi tutmuyor) | onayli."""
    yol = plan_yolu(ayar, faktor)
    if not yol.is_file():
        return "yok"
    metin = yol.read_text(encoding="utf-8")
    imza = str(_ayir(metin)[0].get("imza") or "").strip()
    if not imza:
        return "taslak"
    return "onayli" if imza == govde_imzasi(metin) else "degisti"


def bolumler(ayar: Ayar, faktor: str) -> list[Bolum]:
    """Planın `##` bölümleri (gövdesi boş olanlar dahil değil); dosya yoksa boş."""
    yol = plan_yolu(ayar, faktor)
    if not yol.is_file():
        return []
    _, satirlar, son = _ayir(yol.read_text(encoding="utf-8"))
    bas = [i for i in range(son, len(satirlar)) if satirlar[i].startswith("## ")]
    sonuc = []
    for n, i in enumerate(bas):
        j = bas[n + 1] if n + 1 < len(bas) else len(satirlar)
        govde = [s for s in satirlar[i + 1 : j] if s.strip() and not s.strip().startswith("<!--")]
        if govde:
            sonuc.append(Bolum(faktor, satirlar[i][3:].strip(), i + 1, j, "\n".join(govde)))
    return sonuc


def planlar(ayar: Ayar) -> dict[str, str]:
    """Var olan faktör planları → durum (faktör tablosu sırasıyla)."""
    return {f: d for f in kodlar(ayar) if (d := durum(ayar, f)) != "yok"}


def onayli_bolumler(ayar: Ayar) -> list[Bolum]:
    return [b for f, d in planlar(ayar).items() if d == "onayli" for b in bolumler(ayar, f)]


def bul(ayar: Ayar, ad: str, bolum: str) -> tuple[Bolum | None, str]:
    """`[[planlar/<faktör>#<bölüm>]]` (ya da `[[<faktör>#…]]`) → (bölüm, plan durumu). Faktör planı değilse (None, 'yok')."""
    faktor = ad.strip().replace("\\", "/").rsplit("/", 1)[-1]
    if faktor not in kodlar(ayar) or (d := durum(ayar, faktor)) == "yok":
        return None, "yok"
    hepsi = bolumler(ayar, faktor)
    b = next((x for x in hepsi if bolum and x.baslik.startswith(bolum)), None) or next(
        (x for x in hepsi if bolum and bolum.casefold() in x.baslik.casefold()), None
    )
    return b, d


def eslestir(metin: str, adaylar: list[Bolum]) -> Bolum | None:
    """Madde metnine en çok kök paylaşan onaylı bölüm (en az 1 ortak kök; eşitlikte önce gelen). `Açık sorular` bağlanmaz."""
    km = kokler(metin)
    en: tuple[int, Bolum | None] = (0, None)
    for b in adaylar:
        if b.baslik.casefold() in BAGLANMAZ:
            continue
        puan = len(km & kokler(f"{b.baslik} {b.govde}"))
        if puan > en[0]:
            en = (puan, b)
    return en[1]


def uiux_kaynakli(kaynak: str) -> bool:
    """`kaynak::` değeri UI/UX faktör planına mı bakıyor (`[[planlar/uiux#…]]` ya da `[[uiux#…]]`)."""
    ad = kaynak.strip().strip("[]").split("#", 1)[0].replace("\\", "/").rsplit("/", 1)[-1].strip()
    return ad == UIUX


def bagla(ayar: Ayar, n: Any, maddeler: list[Any]) -> list[tuple[str, str]]:
    """`kaynak::` taşımayan maddelere en uygun onaylı bölümü yazar (not tek seferde yazılır). Dönüş: (madde kodu, bölüm).

    MOT-BAS-44c: kaynağı UI/UX planı olan (yeni ya da önceden bağlı) maddeye, `[tasarim] surum` varsa ve madde
    `brandkit::` taşımıyorsa sürüm de yazılır (gözden geçir maddesi hariç);
    tasarım dili değişince bu maddeler gözden geçir listesine girer (44b).

    P02: çağıran harita kilidini tutar ve `n`'yi kilit alındıktan sonra okur (yoksa öbür yazıcının yazısı geri silinir).
    """
    from .bicim import alan_yaz, not_yaz
    from .brandkit_surum import ALAN, GOZDEN, ayarli

    adaylar = onayli_bolumler(ayar)
    surum = ayarli(ayar)[1]
    if not adaylar and not surum:
        return []
    bagli = []
    yazildi = False
    for m in sorted(maddeler, key=lambda x: x.satir, reverse=True):  # alttan yaz: üstteki satır numaraları kaymaz
        kaynak = m.deger("kaynak") or ""
        b = None if kaynak or not adaylar else eslestir(f"{m.baslik} {m.deger('sade') or ''}", adaylar)
        uiux = uiux_kaynakli(kaynak) or (b is not None and b.faktor == UIUX)
        if uiux and surum and not m.deger(ALAN) and not m.deger(GOZDEN):  # gözden geçir maddesi bağlanmaz (44b)
            alan_yaz(n.satirlar, m, ALAN, surum)  # aynı konuma ekler: kaynak bundan sonra yazılınca üstte kalır
            yazildi = True
        if b is not None:
            alan_yaz(n.satirlar, m, "kaynak", b.bag)
            bagli.append((m.kod, b.kisa))
            yazildi = True
    if yazildi:
        not_yaz(n.yol, n.satirlar)
    return list(reversed(bagli))


def ozet_satiri(ayar: Ayar) -> str:
    """`yh hat maddeler` için: onaylı bölümler ve onaysız planlar; plan yoksa boş."""
    p = planlar(ayar)
    if not p:
        return ""
    onayli = [f"{f}: {', '.join(b.baslik for b in bolumler(ayar, f))}" for f, d in p.items() if d == "onayli"]
    onaysiz = [f"{f} ({d})" for f, d in p.items() if d != "onayli"]
    parca = [f"plan kaynakları (onaylı): {' · '.join(onayli)}"] if onayli else []
    if onaysiz:
        parca.append(f"onaysız plan kaynak olmaz: {', '.join(onaysiz)}")
    from .brandkit_surum import ayarli

    if p.get(UIUX) == "onayli" and (surum := ayarli(ayar)[1]):
        parca.append(f"tasarım dili {surum} UI/UX maddelerine bağlanır")
    return "  " + " ; ".join(parca)
