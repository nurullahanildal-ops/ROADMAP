"""Yapay görünümlü arayüz iz listesi (MOT-BAS-72a, F-0039): görsel (CSS / HTML / JSX) ve metin izleri.

Tablo + doğrulama + salt okunur tarayıcı (`yh hat kararlar iz`, MOT-BAS-72b). Dosyaya yazmaz, ağa çıkmaz. Türkçe metin
sözlüğünün genişlemesi ve İngilizce ayrı liste MOT-BAS-72c'de gelir. Yalnız belirlenebilir izler alınır: düzenli ifadeyle
satırda yakalanabilen. Göze dayalı (yerleşim, tutarlılık) izler tabloya girmez.

Kaynak: iz listesi heydamir/unslop `signs.md`'den uyarlanıp Türkçeleştirildi; kod alınmadı.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

ATIF = "Uyarlanan iz listesi: heydamir/unslop, CC BY 4.0 (https://github.com/heydamir/unslop)"
TURLER = ("gorsel", "metin")
AGIRLIKLAR = ("agir", "hafif")
GORSEL_UZANTI = (".css", ".scss", ".sass", ".less", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")
METIN_UZANTI = (*GORSEL_UZANTI, ".md", ".json", ".js", ".ts")


@dataclass(frozen=True)
class Iz:
    """Bir yapay görünüm izi: kısa kod, tür (görsel / metin), ağırlık (ağır / hafif), satır deseni, düz açıklama, öneri."""

    kod: str
    tur: str
    agirlik: str
    desen: str
    aciklama: str
    oneri: str

    def derle(self) -> re.Pattern[str]:
        return re.compile(self.desen, re.IGNORECASE)


_MOR_MAVI = r"(?:purple|violet|indigo|fuchsia|#(?:7c3aed|8b5cf6|a855f7|6366f1|9333ea|4f46e5))"
_MAVI = r"(?:blue|cyan|sky|pink|#(?:3b82f6|06b6d4|0ea5e9|ec4899|2563eb))"

GORSEL: tuple[Iz, ...] = (
    Iz("mor-mavi-degrade", "gorsel", "agir",
       rf"(?:gradient\([^)]*{_MOR_MAVI}[^)]*{_MAVI}|gradient\([^)]*{_MAVI}[^)]*{_MOR_MAVI}"
       rf"|from-(?:purple|violet|indigo|fuchsia)-\d+\b.*\bto-(?:blue|cyan|sky|pink)-\d+)",
       "mor-mavi (ya da mor-pembe) degrade zemin: şablon ekranın en bilinen izi",
       "tek ana renk ve düz zemin; degrade gerekiyorsa aynı renk ailesinde iki ton"),
    Iz("degrade-yazi", "gorsel", "agir",
       r"(?:background-clip\s*:\s*text|-webkit-background-clip\s*:\s*text|\bbg-clip-text\b|text-transparent\b.*gradient)",
       "degrade dolgulu başlık yazısı",
       "düz renkli başlık; vurgu için ağırlık ya da boyut"),
    Iz("renkli-parlama", "gorsel", "agir",
       r"(?:box-shadow\s*:[^;]*\b0\s+0\s+\d+px[^;]*(?:rgba?\(\s*(?:1[2-9]\d|2[0-5]\d)\s*,\s*\d+\s*,\s*2[0-5]\d|#(?:7c3aed|8b5cf6|a855f7|6366f1|3b82f6|06b6d4))"
       r"|\bshadow-(?:purple|violet|indigo|blue|cyan|fuchsia|pink)-\d+|\bdrop-shadow-\[0_0_)",
       "renkli parlama gölgesi (glow)",
       "nötr, kısa, aşağı düşen gölge ya da hiç gölge"),
    Iz("emoji-ikon", "gorsel", "hafif",
       r"[\U0001F300-\U0001FAFF☀-➿]",
       "emoji ikon olarak kullanılmış",
       "tek bir ikon setinden çizgi ikon ya da ikonsuz başlık"),
    Iz("kalin-baslik", "gorsel", "hafif",
       r"(?:font-weight\s*:\s*(?:800|900)\b|\bfont-(?:extrabold|black)\b)",
       "800 / 900 ağırlıklı başlık",
       "başlıkta 600-700; hiyerarşiyi boyut ve boşlukla kur"),
    Iz("rastgele-bosluk", "gorsel", "hafif",
       r"(?:(?:margin|padding|gap)(?:-(?:top|bottom|left|right))?\s*:\s*(?<!\d)(?:\d*[13579]|(?:\d*[02468])?[26]|\d*[13579][048])px\b"
       r"|\b[mp][trblxy]?-\[\d+px\])",
       "4'ün katı olmayan rastgele boşluk değeri",
       "4 ya da 8'in katlarından oluşan tek boşluk ölçeği"),
    Iz("transition-all", "gorsel", "hafif",
       r"(?:transition\s*:\s*all\b|\btransition-all\b)",
       "her özelliğe geçiş (`transition: all`)",
       "yalnız değişen özelliğe geçiş (renk, opaklık)"),
    Iz("kart-buyume", "gorsel", "hafif",
       r"(?::hover[^{]*\{[^}]*transform\s*:\s*(?:scale\(1\.0?[1-9]|translateY\(-)|\bhover:(?:scale-1\d\d|-translate-y-\d))",
       "kartın üstüne gelince büyüme ya da yukarı kalkma",
       "üstüne gelince yalnız kenar ya da zemin tonu değişsin"),
)

METIN: tuple[Iz, ...] = (
    Iz("abarti-kelime", "metin", "agir",
       r"\b(?:devrim(?:ci|sel)?|çığır açan|eşsiz|muhteşem|harika|sihirli|kusursuz|benzersiz|olağanüstü|inanılmaz)\b",
       "abartı kelime",
       "ürünün yaptığı somut işi tek cümleyle yaz"),
    Iz("unlem", "metin", "hafif",
       r"\w!(?:\s|$|[\"'<])",
       "arayüz metninde ünlem",
       "ünlemi kaldır; düz bildirim yeter"),
    Iz("etiket-nokta", "metin", "hafif",
       r"<(?:button|label|th|a)\b[^>]*>\s*[^<]{1,40}\.\s*</(?:button|label|th|a)>",
       "buton ya da etiket sonunda nokta",
       "kısa etiketlerde nokta yok"),
    Iz("yer-tutucu", "metin", "agir",
       r"(?:lorem ipsum|\bfoo\b|\bbar\b|\bjohn doe\b|örnek metin|buraya .{0,20}gelecek|\bTODO\b|\bxxx\b)",
       "unutulmuş yer tutucu metin",
       "gerçek içerik ya da boş durum açıklaması"),
    Iz("selamlama-baslik", "metin", "hafif",
       r"(?:<h[1-3][^>]*>|^#{1,3}\s)\s*(?:hoş ?geldin(?:iz)?|merhaba|selam)\b",
       "selamlama başlığı",
       "başlıkta ekranın ne işe yaradığını söyle"),
    Iz("sayi-iddiasi", "metin", "agir",
       r"(?:\b\d+(?:[.,]\d+)?\s*[kKmM]?\+\s*(?:kullanıcı|müşteri|şirket|indirme)|%\s?\d{2,3}\s*(?:daha hızlı|memnuniyet|başarı)"
       r"|\b\d+x\s*daha)",
       "doğrulanmamış sayı iddiası",
       "ölçülmüş sayı ve kaynağı, ya da iddiayı kaldır"),
)

TUM: tuple[Iz, ...] = GORSEL + METIN


def dogrula(izler: tuple[Iz, ...] = TUM) -> list[str]:
    """Tablo tutarlılığı: kod tekil, tür ve ağırlık bilinen, desen derlenir, açıklama ve öneri dolu. Boş liste = temiz."""
    hatalar: list[str] = []
    gorulen: set[str] = set()
    for iz in izler:
        if iz.kod in gorulen:
            hatalar.append(f"{iz.kod}: kod tekrar")
        gorulen.add(iz.kod)
        if iz.tur not in TURLER:
            hatalar.append(f"{iz.kod}: tür bilinmiyor ({iz.tur})")
        if iz.agirlik not in AGIRLIKLAR:
            hatalar.append(f"{iz.kod}: ağırlık bilinmiyor ({iz.agirlik})")
        if not iz.aciklama.strip() or not iz.oneri.strip():
            hatalar.append(f"{iz.kod}: açıklama ya da öneri boş")
        try:
            iz.derle()
        except re.error as hata:
            hatalar.append(f"{iz.kod}: desen derlenmiyor ({hata})")
    return hatalar


def tur_izleri(tur: str) -> tuple[Iz, ...]:
    """Türe göre izler: `gorsel` ya da `metin`."""
    if tur not in TURLER:
        raise ValueError(f"tür bilinmiyor: {tur}")
    return tuple(iz for iz in TUM if iz.tur == tur)


def eslesen(satir: str, izler: tuple[Iz, ...] = TUM) -> list[Iz]:
    """Bir satırda yakalanan izler (tablo sırasıyla)."""
    return [iz for iz in izler if iz.derle().search(satir)]


# --- Tarayıcı (MOT-BAS-72b) ---------------------------------------------------------------------------------------------

ATLA_DIZIN = frozenset({
    ".git", "node_modules", "dist", "build", "out", ".next", ".nuxt", ".venv", "venv", "__pycache__", ".yh-is", "vendor",
    "coverage", ".cache", "yol-haritasi",
})
AZAMI_BOYUT = 1_000_000
TEMIZ_ONERI = (
    "boşlukları tek ölçekte tut (4 ya da 8'in katları)",
    "başlık ve gövde için en çok iki yazı ağırlığı kullan",
    "ürün adını değiştir: ekran yine uyuyorsa ürüne özgü değil, şablona yakın",
)


@dataclass(frozen=True)
class Bulgu:
    """Bir izin yakalandığı yer: göreli dosya yolu (/ ayraçlı), satır numarası (1'den), iz."""

    dosya: str
    satir: int
    iz: Iz


def _dosyalar(yol: Path) -> Iterator[Path]:
    if yol.is_file():
        yield yol
        return
    for p in sorted(yol.rglob("*")):
        if any(parca in ATLA_DIZIN for parca in p.relative_to(yol).parts[:-1]):
            continue
        if p.is_file() and p.suffix.lower() in METIN_UZANTI and ".min." not in p.name:
            yield p


def dosya_izleri(ad: str) -> tuple[Iz, ...]:
    """Dosya uzantısına göre bakılacak izler: görsel izler yalnız arayüz dosyalarında, metin izleri metin dosyalarında da."""
    uz = Path(ad).suffix.lower()
    return tuple(iz for iz in TUM if uz in (GORSEL_UZANTI if iz.tur == "gorsel" else METIN_UZANTI))


def tara(yol: Path, izler: tuple[Iz, ...] = TUM) -> list[Bulgu]:
    """`yol` (dosya ya da klasör) altında izleri satır satır arar. Salt okunur; bağımlılık / derleme klasörleri, `.min.`
    dosyalar ve 1 MB'tan büyükler atlanır. Sıra: dosya, satır, tablo sırası."""
    kok = yol if yol.is_dir() else yol.parent
    derli = {iz.kod: iz.derle() for iz in izler}
    bulgular: list[Bulgu] = []
    for p in _dosyalar(yol):
        try:
            if p.stat().st_size > AZAMI_BOYUT:
                continue
            metin = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        bakilan = [iz for iz in dosya_izleri(p.name) if iz in izler]
        goreli = p.relative_to(kok).as_posix()
        for no, satir in enumerate(metin.splitlines(), 1):
            bulgular += [Bulgu(goreli, no, iz) for iz in bakilan if derli[iz.kod].search(satir)]
    return bulgular


def derece(bulgular: list[Bulgu]) -> str:
    """`agir`: en az bir ağır iz · `hafif`: yalnız hafif izler · `temiz`: iz yok."""
    if any(b.iz.agirlik == "agir" for b in bulgular):
        return "agir"
    return "hafif" if bulgular else "temiz"


DERECE_AD = {"agir": "ağır", "hafif": "hafif", "temiz": "temiz"}


def rapor(yol: Path, bulgular: list[Bulgu] | None = None) -> str:
    """`yh hat kararlar iz` çıktısı: derece satırı, `dosya:satır  [ağırlık] iz — açıklama → öneri` listesi; temizse en çok 3
    küçük öneri. Düzeltme yapılmaz: kişi onayı ve tasarım skill'i ister (F-0039)."""
    if bulgular is None:
        bulgular = tara(yol)
    d = derece(bulgular)
    agir = sum(b.iz.agirlik == "agir" for b in bulgular)
    satirlar = [f"yapay görünüm derecesi: {DERECE_AD[d]} ({len(bulgular)} iz, {agir} ağır) · {yol}"]
    if d == "temiz":
        satirlar.append("küçük öneriler:")
        satirlar += [f"  - {o}" for o in TEMIZ_ONERI[:3]]
    else:
        for b in bulgular:
            satirlar.append(f"  {b.dosya}:{b.satir}  [{DERECE_AD[b.iz.agirlik]}] {b.iz.kod} — {b.iz.aciklama} → {b.iz.oneri}")
        satirlar.append("düzeltme kişi onayıyla, kurulu tasarım skill'inde yapılır; yh yalnız denetler")
    satirlar.append(ATIF)
    return "\n".join(satirlar)
