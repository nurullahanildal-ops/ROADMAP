"""Not ayrıştırıcı ve satır düzeyi yazıcı: Obsidian Tasks biçimi (TASARIM §4).

Kişinin metnine dokunulmaz: yalnız kutucuk, alan satırları, satır içi alanlar ve yeni madde satırları değişir.
"""

from __future__ import annotations

import glob
import os
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

KUTULAR = {
    " ": "bekliyor",
    "/": "yapılıyor",
    "x": "bitti",
    "-": "iptal",
    "!": "engelli",
    "?": "kişi kararı",
}
BITMIS = frozenset("x-")
BILINEN_ALANLAR = frozenset(
    {
        "kabul",
        "arastirma",
        "evre",
        "boyut",
        "efor",
        "makine",
        "gerek",
        "kisi",
        "oncelik",
        "soru",
        "sorun",
        "dogrulama",
        "dosyalar",
        "claude_bekler",
        "bulundu",
        "ust",
        "onay",
        "kanit",
        "bekle",
        "iptal",
        "kaynak",
        "brandkit",
        "brandkit_gozden",
        "sade",
        "plan",
        "not",
        "karar",
        "secenek",
        "oneri",
        "tasindi",
        "ice",
        "hat",
        "asama",
        "kapi",
        "dal",
        "kilometre",
        "fikir",
        "indir",
        "adres",
        "yer",
        "ozet",
        "olcum",
        "anadal",
        "surekli",
        "amac",
        "yenikat",
        "dallar",
        "konu",
        "gerekce",
        "gec",
        "altdal",
        "imza",
        "klasor",
        "taslak",
        "tarif",
        "komut",
        "oturum",
        "kuyruk",
        "tanim",
        "iskelet",
        "sonmadde",
        "hesap",
        "maliyet",
        "gizli",
        "lisans",
        "deneme",
        "olcut",
        "sure",
        "geldigi",
        "alt",
    }
)

GOREV_RE = re.compile(r"^(?P<girinti>[ \t]*)[-*] \[(?P<kutu>.)\] (?P<metin>.*?)\s*$")
ALAN_SATIRI_RE = re.compile(r"^(?P<girinti>[ \t]*)[-*] (?P<ad>[A-Za-zÇĞİÖŞÜçğıöşü_]+):: ?(?P<deger>.*?)\s*$")
SATIRICI_RE = re.compile(r"\[(?P<ad>[A-Za-z]+):: *(?P<deger>[^\]]*)\]")
BLOK_RE = re.compile(r"\s\^(?P<blok>[A-Za-z0-9-]+)$")
NUMARA_RE = re.compile(r"^\*\*(?P<no>[0-9][0-9a-z-]*)\*\*\s*")
BAGIMLI_RE = re.compile(r"\[dependsOn:: *(?P<deger>[^\]]*)\]")
KIMLIK_RE = re.compile(r"\[id:: *[^\]]*\]")


@dataclass(eq=False)
class Madde:
    id: str
    kutu: str
    baslik: str
    numara: str
    satir: int
    girinti: int
    girinti_ham: str
    blok: str | None
    bagimli: list[str]
    id_satirda: bool
    alanlar: dict[str, list[str]] = field(default_factory=dict)
    alan_satirlari: list[int] = field(default_factory=list)
    ust: Madde | None = field(default=None, repr=False)
    cocuklar: list[Madde] = field(default_factory=list, repr=False)
    son_satir: int = 0
    not_: Not | None = field(default=None, repr=False)

    def deger(self, ad: str) -> str | None:
        v = self.alanlar.get(ad)
        return v[0] if v else None

    @property
    def alan(self) -> Not:
        assert self.not_ is not None
        return self.not_

    @property
    def kod(self) -> str:
        """Gösterim kimliği: alan kodu büyük harf + numara (ör. UI-AJN-1b)."""
        ak = self.alan.kod
        if ak and self.id.startswith(ak.lower() + "-"):
            return ak + self.id[len(ak) :]
        return self.id.upper()

    @property
    def yaprak(self) -> bool:
        return not self.cocuklar


@dataclass(eq=False)
class Not:
    yol: Path
    on: dict[str, str | list[str]]
    satirlar: list[str]
    maddeler: list[Madde]
    crlf: bool
    on_hata: str | None
    govde_basi: int
    yetim_alanlar: list[int]
    bayt: int

    @property
    def kod(self) -> str:
        v = self.on.get("kod", "")
        return v if isinstance(v, str) else ""

    @property
    def baslik(self) -> str:
        for s in self.satirlar[self.govde_basi :]:
            if s.startswith("# "):
                return s[2:].strip()
        return self.yol.stem

    @property
    def bolunemez(self) -> bool:
        """Tek kök maddeli not: ağaç bozulmadan bölünmez, 8 KB uyarısı verilmez (K-0055)."""
        return sum(1 for m in self.maddeler if m.girinti == 0) <= 1

    def on_str(self, ad: str) -> str:
        v = self.on.get(ad, "")
        return v if isinstance(v, str) else ", ".join(v)


def link_adi(deger: str) -> str:
    """`[[UI-UX]]` / `[[UI-UX|ad]]` / `[[not#bölüm]]` -> `UI-UX` / `not`."""
    d = deger.strip()
    if d.startswith("[[") and d.endswith("]]"):
        d = d[2:-2]
    return d.split("|", 1)[0].split("#", 1)[0].strip()


BAG_ALANLARI = frozenset({"sorun", "karar", "bulundu"})
_KOD_RE = re.compile(r"^[A-Za-z]+-[0-9][0-9A-Za-z-]*")
IKINCI_RE = re.compile(r"^ikinci:(?P<proje>[^:]+):(?P<kod>[A-Za-z][A-Za-z0-9-]*)$", re.IGNORECASE)


def ikinci_bag_coz(deger: str) -> tuple[str, str] | None:
    """'ikinci:<proje>:<kod>' bağını çözer -> (proje, kod). Eşleşmezse None."""
    m = IKINCI_RE.match(deger.strip())
    if not m:
        return None
    return m.group("proje").strip(), m.group("kod")


def bag_kimligi(ad: str, deger: str) -> str:
    """`sorun / karar / bulundu` değeri: düz kimlik ya da wikilink -> kimlik (MOT-AG-1b).

    `[[S-0003 başlık]]` -> `S-0003`; `[[Not#^blok|MOT-AG-1b]]` -> `MOT-AG-1b`; `[[Not#^mot-ag-1b]]` -> `mot-ag-1b`.
    Başka alanlara ve düz değerlere dokunmaz.
    """
    d = deger.strip()
    if ad not in BAG_ALANLARI or not (d.startswith("[[") and d.endswith("]]")):
        return deger
    ic = d[2:-2]
    hedef, _, takma = ic.partition("|")
    if takma.strip():
        return takma.strip()
    _, _, bolum = hedef.partition("#")
    if bolum.startswith("^") and bolum[1:]:
        return bolum[1:]
    ilk = hedef.split("#", 1)[0].strip()
    m = _KOD_RE.match(ilk)
    return m.group(0) if m else ilk


def _tirnak_sok(d: str) -> str:
    if len(d) >= 2 and d[0] == d[-1] and d[0] in "\"'":
        return d[1:-1]
    return d


def _deger_coz(ham: str) -> str | list[str]:
    d = ham.strip()
    if d.startswith("[") and d.endswith("]") and not d.startswith("[["):
        ic = d[1:-1].strip()
        if not ic:
            return []
        parcalar: list[str] = []
        tampon = ""
        tirnak = ""
        for c in ic:
            if tirnak:
                tampon += c
                if c == tirnak:
                    tirnak = ""
            elif c in "\"'":
                tirnak = c
                tampon += c
            elif c == ",":
                parcalar.append(tampon)
                tampon = ""
            else:
                tampon += c
        parcalar.append(tampon)
        return [_tirnak_sok(p.strip()) for p in parcalar if p.strip()]
    return _tirnak_sok(d)


def on_bilgi(satirlar: list[str]) -> tuple[dict[str, str | list[str]], int, str | None]:
    """Ön bilgiyi (YAML alt kümesi: `anahtar: değer`, satır içi liste, `- öğe` liste) okur."""
    if not satirlar or satirlar[0].strip() != "---":
        return {}, 0, None
    for son in range(1, len(satirlar)):
        if satirlar[son].strip() == "---":
            break
    else:
        return {}, 0, "ön bilgi kapanmıyor (--- yok)"
    sonuc: dict[str, str | list[str]] = {}
    son_anahtar: str | None = None
    for s in satirlar[1:son]:
        if not s.strip() or s.lstrip().startswith("#"):
            continue
        if s.lstrip().startswith("- ") and son_anahtar is not None:
            mevcut = sonuc.get(son_anahtar)
            liste = mevcut if isinstance(mevcut, list) else []
            liste.append(_tirnak_sok(s.lstrip()[2:].strip()))
            sonuc[son_anahtar] = liste
            continue
        if ":" not in s:
            continue
        anahtar, deger = s.split(":", 1)
        son_anahtar = anahtar.strip()
        sonuc[son_anahtar] = _deger_coz(deger) if deger.strip() else []
    return sonuc, son + 1, None


def girinti_olc(ham: str) -> int:
    return len(ham.expandtabs(4))


def _madde_kur(g: re.Match[str], satir: int, alan_kod: str, not_: Not) -> Madde:
    metin = g["metin"]
    blok: str | None = None
    mb = BLOK_RE.search(" " + metin)
    if mb:
        blok = mb["blok"]
        metin = (" " + metin)[: mb.start()].strip()
    satirici = {m["ad"].lower(): m["deger"].strip() for m in SATIRICI_RE.finditer(metin)}
    temiz = SATIRICI_RE.sub("", metin).strip()
    numara = ""
    mn = NUMARA_RE.match(temiz)
    if mn:
        numara = mn["no"]
        temiz = temiz[mn.end() :]
    kimlik = satirici.get("id", "").strip().lower()
    id_satirda = bool(kimlik)
    if not kimlik:
        kimlik = f"{alan_kod.lower()}-{numara}" if alan_kod and numara else f"?{not_.yol.stem}:{satir + 1}"
    bagimli = [x.strip().lower() for x in satirici.get("dependson", "").split(",") if x.strip()]
    return Madde(
        id=kimlik,
        kutu=g["kutu"],
        baslik=" ".join(temiz.split()),
        numara=numara,
        satir=satir,
        girinti=girinti_olc(g["girinti"]),
        girinti_ham=g["girinti"],
        blok=blok,
        bagimli=bagimli,
        id_satirda=id_satirda,
        not_=not_,
    )


YER_DEGISTIRME_DENEME = 50  # Windows: dosya yer değiştirirken açma / os.replace PermissionError verir; yeniden denenir


def _yazim_suruyor(yol: Path) -> bool:
    """`not_yaz`'ın bu nota ait geçici dosyası duruyor mu (yer değiştirme sürüyor)."""
    try:
        return any(yol.parent.glob(f".{glob.escape(yol.name)}.*.tmp"))
    except OSError:
        return False


def _bayt_oku(yol: Path) -> bytes:
    """Windows'ta `not_yaz` notu yerine koyduğu an açılan dosya PermissionError verir: kısa arayla yeniden denenir.
    Aynı anda hedef bir an "yok" da görünebilir (FileNotFoundError; CI windows, Python 3.11, 2026-12-13): yalnız yazıcının
    geçici dosyası duruyorsa yeniden denenir; gerçekten olmayan not eskisi gibi hemen hata verir."""
    for i in range(YER_DEGISTIRME_DENEME):
        try:
            return yol.read_bytes()
        except PermissionError:
            if i == YER_DEGISTIRME_DENEME - 1:
                raise
        except FileNotFoundError:
            if i == YER_DEGISTIRME_DENEME - 1 or not _yazim_suruyor(yol):
                raise
        time.sleep(0.01 if i < 10 else 0.05)
    raise AssertionError("erişilmez")  # pragma: no cover - döngü ya döner ya yükseltir


def metin_oku(yol: Path) -> tuple[list[str], bool, int]:
    ham = _bayt_oku(yol)
    metin = ham.decode("utf-8-sig").replace("\r\n", "\n")
    satirlar = metin.split("\n")
    if satirlar and satirlar[-1] == "":
        satirlar.pop()
    return satirlar, b"\r\n" in ham, len(ham)


def not_ayristir(yol: Path) -> Not:
    satirlar, crlf, bayt = metin_oku(yol)
    on, govde_basi, on_hata = on_bilgi(satirlar)
    not_ = Not(yol, on, satirlar, [], crlf, on_hata, govde_basi, [], bayt)
    alan_kod = not_.kod
    yigin: list[Madde] = []
    kod_blogu = False
    for i in range(govde_basi, len(satirlar)):
        s = satirlar[i]
        if s.lstrip().startswith("```"):
            kod_blogu = not kod_blogu
            continue
        if kod_blogu:
            continue
        g = GOREV_RE.match(s)
        if g:
            m = _madde_kur(g, i, alan_kod, not_)
            while yigin and yigin[-1].girinti >= m.girinti:
                yigin.pop()
            if yigin:
                m.ust = yigin[-1]
                yigin[-1].cocuklar.append(m)
            yigin.append(m)
            not_.maddeler.append(m)
            continue
        a = ALAN_SATIRI_RE.match(s)
        if a:
            gir = girinti_olc(a["girinti"])
            while yigin and yigin[-1].girinti >= gir:
                yigin.pop()
            if yigin:
                yigin[-1].alanlar.setdefault(a["ad"].lower(), []).append(
                    bag_kimligi(a["ad"].lower(), a["deger"])
                )
                yigin[-1].alan_satirlari.append(i)
            else:
                not_.yetim_alanlar.append(i)
            continue
        if s.strip() and not s.startswith((" ", "\t")):
            yigin.clear()
    for m in reversed(not_.maddeler):
        m.son_satir = max([m.satir, *m.alan_satirlari, *(c.son_satir for c in m.cocuklar)])
    return not_


KILIT_DENETIMI = "YH_KILIT_DENETIMI"  # P02: "1" ise (testler) alan notu harita kilidi tutulmadan yazılamaz


def _kilit_denetle(yol: Path) -> None:
    """Alan notu (`<harita>/alanlar/**.md`) yazılırken bu iş parçacığı `<harita>/_durum` kilidini tutmalı. Kilitsiz
    oku-değiştir-yaz öbür yuvanın yazısını geri siler (P02: paralel koşuda kaybolan `[x]`)."""
    from .hata import YhHata
    from .olay import tutuyor_mu

    for ust in yol.parents:
        if ust.name == "alanlar":
            if not tutuyor_mu(ust.parent / "_durum"):
                raise YhHata(f"kilitsiz harita yazısı: {yol} (olay.harita_kilidi içinde oku, değiştir, yaz)")
            return


def not_yaz(yol: Path, satirlar: list[str]) -> None:
    """Notu LF ile yazar (TASARIM §18).

    Atomik: önce aynı dizinde geçici dosyaya yazılır, sonra tek adımda yerine konur. Yerinde yazım (önce boşalt, sonra yaz)
    paralel koşuda öbür yuvanın okuyucusuna boş / yarım not gösteriyordu: sürücü `madde yok` sanıyordu (CI, 2026-12-13).
    Hata olursa eski not olduğu gibi kalır, geçici dosya silinir."""
    if os.environ.get(KILIT_DENETIMI) == "1":
        _kilit_denetle(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(f".{yol.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        gecici.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
        for i in range(YER_DEGISTIRME_DENEME):
            try:
                os.replace(gecici, yol)
                break
            except PermissionError:
                if i == YER_DEGISTIRME_DENEME - 1:
                    raise
                time.sleep(0.01 if i < 10 else 0.05)
    finally:
        gecici.unlink(missing_ok=True)


# --- satır düzeyi değişiklikler (yalnız bellekteki satır listesine) ---


def kutu_degistir(satirlar: list[str], m: Madde, yeni: str) -> None:
    s = satirlar[m.satir]
    g = GOREV_RE.match(s)
    if not g:
        raise ValueError(f"satır görev değil: {s!r}")
    satirlar[m.satir] = s[: g.start("kutu")] + yeni + s[g.end("kutu") :]


def _alt_girinti(m: Madde) -> str:
    return m.girinti_ham + ("\t" if "\t" in m.girinti_ham else "  ")


def alan_yaz(satirlar: list[str], m: Madde, ad: str, deger: str, coklu: bool = False) -> None:
    """Madde altına `- ad:: değer` yazar; tek değerliyse var olanı değiştirir."""
    if not coklu:
        for i in m.alan_satirlari:
            a = ALAN_SATIRI_RE.match(satirlar[i])
            if a and a["ad"].lower() == ad:
                satirlar[i] = f"{a['girinti']}- {ad}:: {deger}"
                return
    konum = max([m.satir, *m.alan_satirlari]) + 1
    satirlar.insert(konum, f"{_alt_girinti(m)}- {ad}:: {deger}")


def alan_sil(satirlar: list[str], m: Madde, ad: str) -> int:
    """Maddenin `- ad:: …` satırlarını siler (yeni soru eski seçenekleri taşımasın). Silinen satır sayısı.
    Satır numaraları kayar: çağıran sonra haritayı yeniden yükler."""
    sil = [i for i in m.alan_satirlari if (a := ALAN_SATIRI_RE.match(satirlar[i])) and a["ad"].lower() == ad]
    for i in reversed(sil):
        del satirlar[i]
    return len(sil)


def bagimli_ekle(satirlar: list[str], m: Madde, yeni: str) -> None:
    s = satirlar[m.satir]
    mb = BAGIMLI_RE.search(s)
    if mb:
        mevcut = [x.strip() for x in mb["deger"].split(",") if x.strip()]
        if yeni in mevcut:
            return
        satirlar[m.satir] = s[: mb.start("deger")] + ", ".join([*mevcut, yeni]) + s[mb.end("deger") :]
        return
    mk = KIMLIK_RE.search(s)
    ek = f" [dependsOn:: {yeni}]"
    if mk:
        satirlar[m.satir] = s[: mk.end()] + ek + s[mk.end() :]
    else:
        mbl = BLOK_RE.search(s)
        konum = mbl.start() if mbl else len(s)
        satirlar[m.satir] = s[:konum] + ek + s[konum:]


def madde_satiri(girinti: str, numara: str, baslik: str, kimlik: str, bagimli: list[str]) -> str:
    s = f"{girinti}- [ ] **{numara}** {baslik} [id:: {kimlik}]"
    if bagimli:
        s += f" [dependsOn:: {', '.join(bagimli)}]"
    return s + f" ^{kimlik}"
