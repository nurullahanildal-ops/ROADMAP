"""Yapay görünümlü arayüz iz listesi (MOT-BAS-72a, F-0039): görsel (CSS / HTML / JSX) ve metin izleri.

Tablo + doğrulama + salt okunur tarayıcı (`yh hat kararlar iz`, MOT-BAS-72b). Dosyaya yazmaz, ağa çıkmaz. Türkçe metin
sözlüğü bu dosyada (`SOZLUK_TR`), İngilizce sözlük ayrı dosyada (`arayuz_iz_en.py`, MOT-BAS-72c). Yalnız belirlenebilir
izler alınır: düzenli ifadeyle satırda yakalanabilen. Göze dayalı (yerleşim, tutarlılık) izler tabloya girmez.

Kaynak: iz listesi heydamir/unslop `signs.md`'den uyarlanıp Türkçeleştirildi; kod alınmadı.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from . import arayuz_iz_en as en
from .ayar import Ayar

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

# --- Türkçe metin izleri sözlüğü (MOT-BAS-72c) ---------------------------------------------------------------------------
# Sözcükler küçük harfle; arama büyük-küçük harf duyarsız. Türkçe eklemeli dil: abartı ve selamlama sözcüklerinden sonra ek
# gelebilir ("harikadır", "hoş geldiniz"). Dilden bağımsız yer tutucular (lorem ipsum, foo, TODO) yalnız burada durur.
# İngilizce sözlük ayrı dosyada: `arayuz_iz_en.py`.

SOZLUK_TR: dict[str, tuple[str, ...]] = {
    "abarti-kelime": (
        "devrim", "çığır açan", "eşsiz", "muhteşem", "harika", "sihirli", "kusursuz", "benzersiz", "olağanüstü",
        "inanılmaz", "mükemmel", "efsane", "büyüleyici", "şahane", "son teknoloji", "yeni nesil", "dünya standartlarında",
        "oyunun kurallarını", "zahmetsiz", "rakipsiz", "sınırsız güç",
    ),
    "yer-tutucu": (
        "lorem ipsum", "foo", "bar", "todo", "xxx", "örnek metin", "deneme metni", "başlık buraya", "açıklama buraya",
        "metin buraya",
    ),
    "selamlama-baslik": ("hoş geldin", "hoşgeldin", "merhaba", "selam"),
    "sayi-birim": ("kullanıcı", "müşteri", "şirket", "indirme", "ekip", "geliştirici", "işletme"),
    "sayi-olcut": ("daha hızlı", "memnuniyet", "başarı", "kesintisiz çalışma", "daha verimli"),
}


def _sozcuk(s: str) -> str:
    """Sözcüğü desene çevirir: boşluk bir ya da daha çok boşluk, tire tire / boşluk / bitişik."""
    return re.escape(s).replace(r"\ ", r"\s+").replace(r"\-", r"[-\s]?")


def _secenek(sozcukler: tuple[str, ...]) -> str:
    # Uzun önce: "hoşgeldin" "hoş geldin"den, "magical" "magic"ten önce denensin.
    return "(?:" + "|".join(_sozcuk(s) for s in sorted(sozcukler, key=len, reverse=True)) + ")"


def _abarti(sozcukler: tuple[str, ...]) -> str:
    return rf"\b{_secenek(sozcukler)}\w*"


def _yer_tutucu(sozcukler: tuple[str, ...], ek: str = "") -> str:
    return rf"(?:\b{_secenek(sozcukler)}\b{ek})"


def _selamlama(sozcukler: tuple[str, ...], son: str) -> str:
    return rf"(?:<h[1-3][^>]*>|^#{{1,3}}\s)\s*{_secenek(sozcukler)}{son}"


def _sayi(birim: tuple[str, ...], olcut: tuple[str, ...], kat: str) -> str:
    return (rf"(?:\b\d+(?:[.,]\d+)?\s*[kKmM]?\+\s*{_secenek(birim)}"
            rf"|%\s?\d{{2,3}}\s*{_secenek(olcut)}|\b\d{{2,3}}\s?%\s*{_secenek(olcut)}|\b\d+x\s*{kat})")


METIN: tuple[Iz, ...] = (
    Iz("abarti-kelime", "metin", "agir", _abarti(SOZLUK_TR["abarti-kelime"]),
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
    Iz("yer-tutucu", "metin", "agir", _yer_tutucu(SOZLUK_TR["yer-tutucu"], r"|buraya .{0,20}gelecek"),
       "unutulmuş yer tutucu metin",
       "gerçek içerik ya da boş durum açıklaması"),
    Iz("selamlama-baslik", "metin", "hafif", _selamlama(SOZLUK_TR["selamlama-baslik"], r"\w*"),
       "selamlama başlığı",
       "başlıkta ekranın ne işe yaradığını söyle"),
    Iz("sayi-iddiasi", "metin", "agir", _sayi(SOZLUK_TR["sayi-birim"], SOZLUK_TR["sayi-olcut"], "daha"),
       "doğrulanmamış sayı iddiası",
       "ölçülmüş sayı ve kaynağı, ya da iddiayı kaldır"),
)

# İngilizce metin izleri: ayrı sözlükten, `-en` sonekli kodla (dilden bağımsız izler yalnız Türkçe listede).
METIN_EN: tuple[Iz, ...] = (
    Iz("abarti-kelime-en", "metin", "agir", _abarti(en.ABARTI),
       "İngilizce abartı kelime",
       "ürünün yaptığı somut işi tek cümleyle yaz"),
    Iz("yer-tutucu-en", "metin", "agir", _yer_tutucu(en.YER_TUTUCU),
       "unutulmuş İngilizce yer tutucu metin",
       "gerçek içerik ya da boş durum açıklaması"),
    Iz("selamlama-baslik-en", "metin", "hafif", _selamlama(en.SELAMLAMA, r"\b"),
       "İngilizce selamlama başlığı",
       "başlıkta ekranın ne işe yaradığını söyle"),
    Iz("sayi-iddiasi-en", "metin", "agir", _sayi(en.SAYI_BIRIM, en.SAYI_OLCUT, "(?:faster|more|better)"),
       "İngilizce doğrulanmamış sayı iddiası",
       "ölçülmüş sayı ve kaynağı, ya da iddiayı kaldır"),
)

TUM: tuple[Iz, ...] = GORSEL + METIN + METIN_EN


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


def rapor(yol: Path, bulgular: list[Bulgu] | None = None, devir: list[str] | None = None) -> str:
    """`yh hat kararlar iz` çıktısı: derece satırı, `dosya:satır  [ağırlık] iz — açıklama → öneri` listesi; temizse en çok 3
    küçük öneri. Düzeltme yapılmaz: kişi onayı ve tasarım skill'i ister (F-0039). `devir` verilirse (bkz. `devir_satirlari`)
    sondaki düzeltme satırı yerine o satırlar yazılır."""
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
        if devir is None:
            satirlar.append("düzeltme kişi onayıyla, kurulu tasarım skill'inde yapılır; yh yalnız denetler")
    satirlar += devir or []
    satirlar.append(ATIF)
    return "\n".join(satirlar)


# --- Düzeltmenin devri ve hatlara bağlama (MOT-BAS-72d) ----------------------------------------------------------------
# yh düzeltmez: kurulu tasarım skill'i varsa dosya:satır listesi ona verilir, yoksa kişi elle düzeltir; ikisi de kişi onayıyla.
# Temiz ekran değiştirilmez.

DUZELTME_SKILLER = ("unslop", "ui-ux-pro-max", "brandkit", "brand-kit")  # öncelik sırası (brandkit_devir.devir_bul)
ONAY_SORUSU = "Yapay görünüm izleri düzeltilsin mi?"


def devir_satirlari(ayar: Ayar, bulgular: list[Bulgu], dugum: str = "", ev: Path | None = None) -> list[str]:
    """Derece temizse tek satır (değiştirilmez); değilse düzeltmeyi kim yapar + kişi onayı sorusu (`yh sor`)."""
    from . import brandkit_devir

    d = derece(bulgular)
    if d == "temiz":
        return ["düzeltme yok: ekran temiz, iyi ekran değiştirilmez"]
    sk = brandkit_devir.devir_bul(ayar, ev, DUZELTME_SKILLER)
    if sk is None:
        kim = f"kurulu tasarım skill'i yok ({', '.join(DUZELTME_SKILLER)}): kişi onaylarsa öneriler elle uygulanır"
        evet = "elle düzelt"
    else:
        kim = (f"düzeltme devri: {sk.ad} skill ({sk.yer}) · yukarıdaki dosya:satır listesi ona verilir, listede olmayan"
               " satıra dokunulmaz")
        evet = f"{sk.ad} ile düzelt"
    soru = f"{ONAY_SORUSU} ({DERECE_AD[d]}, {len(bulgular)} iz)"
    oneri = evet if d == "agir" else "bırak"
    return [
        kim,
        f'onay: yh sor --kisiye "{soru}" --dugum {dugum or "<ID>"} --secenek "{evet}" --secenek "bırak" --oneri "{oneri}"',
        "yh yalnız denetler; onaysız düzeltme yok",
    ]


def arayuz_var(kok: Path) -> bool:
    """Kökte (atlanan dizinler dışında) görsel arayüz dosyası (CSS / HTML / JSX …) var mı."""
    return any(p.suffix.lower() in GORSEL_UZANTI for p in _dosyalar(kok))


def hat_satiri(kok: Path) -> str:
    """Yarım hat (yapı adımı) özeti: arayüz dosyası yoksa boş; varsa derece tek satır, ayrıntı ve onay `yh hat kararlar iz`."""
    if not arayuz_var(kok):
        return ""
    b = tara(kok)
    d = derece(b)
    if d == "temiz":
        return "arayüz: yapay görünüm derecesi temiz · iyi ekran değiştirilmez"
    agir = sum(x.iz.agirlik == "agir" for x in b)
    return f"arayüz: yapay görünüm derecesi {DERECE_AD[d]} ({len(b)} iz, {agir} ağır) · ayrıntı ve onay: yh hat kararlar iz"
