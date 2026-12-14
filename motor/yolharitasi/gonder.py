"""MOT-HRT-33a (F-0026): commit önerisi. Salt okuma: git'e yazmaz, olay yazmaz.

Commit'lenmemiş yollar maddelere `dosyalar::` ile bağlanır; her madde bir grup, iletisi oto commit ile aynı biçimde.
Hiçbir maddeye bağlanmayan yollar "sahipsiz" gruptur (yalnız kişi derse commit'lenir, 33b). Gizli dosya (ad ya da içerik
gizlilik denetimine takılan) hiçbir gruba girmez; engel olarak nedeniyle listelenir. Harita kasasındaki notlar ayrı grup.
MOT-HRT-43: izlenen dosyada içerik yalnız HEAD'e göre eklenen satırlarda aranır; HEAD'de zaten duran satır yeni sızıntı
değildir ve dosyanın yeni değişikliğini engellemez. İzlenmeyen dosya baştan sona taranır.

MOT-HRT-33b: `uygula` öneriyi yeniden kurar ve her grubu kendi commit'i yapar (`add -A` + `commit --only`: kişinin başka
indeks girdisine dokunmaz; ad değişiminde eski yolun silinişi aynı commit'e girer). Sahipsizler yalnız kişi `--sahipsiz`
derse commit'lenir. Koşu sürerken ya da yarım birleştirmede kapalı. Push yok.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import git, gizlilik, koruma, olay
from .ayar import Ayar
from .bicim import Madde
from .harita import Harita
from .sira import dosyalar

ICERIK_EN_COK = 1_000_000  # bundan büyük dosyanın içeriği taranmaz
PARCA_BASI = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
KANIT_YOL = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+\.[A-Za-z]{1,5})(?![\w/])")
KOD_UZANTI = (".py", ".js", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".cs", ".c", ".cpp", ".h", ".rb", ".php")


def _test_yolu(y: str) -> bool:
    ad = y.rsplit("/", 1)[-1]
    return y.startswith(("tests/", "test/")) or "/tests/" in y or ad.startswith("test_") or ".test." in ad


def sahipsiz_kod(o: Oneri) -> list[str]:
    """MOT-BAS-149 önlemi: sahipsiz kalan kaynak kod dosyaları, öteki gruplarda test dosyası varken. Bu durumda testler
    bir işin commit'ine girer, çağırdıkları kod commit dışı kalır: HEAD kırık. Sahibi bağlanmadan uygulanmamalı."""
    if not any(_test_yolu(y) for g in o.gruplar for y in g.yollar):
        return []
    return [y for y in o.sahipsiz if y.endswith(KOD_UZANTI) and not _test_yolu(y)]


@dataclass
class Grup:
    kod: str  # madde kodu
    baslik: str
    yollar: list[str] = field(default_factory=list)
    mesaj: str = ""
    id: str = ""  # madde kimliği; kasa grubunda boş


@dataclass
class Oneri:
    gruplar: list[Grup] = field(default_factory=list)
    kasa: Grup | None = None
    sahipsiz: list[str] = field(default_factory=list)
    gizli: list[tuple[str, str]] = field(default_factory=list)  # (yol, neden)

    @property
    def bos(self) -> bool:
        return not (self.gruplar or self.kasa or self.sahipsiz or self.gizli)


def _eslesir(yol: str, desen: str) -> int:
    """Desen yola uyuyorsa desen uzunluğu (daha özgül = daha uzun), uymuyorsa 0."""
    d = desen.rstrip("/")
    return len(d) if d and (yol == d or yol.startswith(d + "/")) else 0


def _oncelik(h: Harita, m: Madde) -> int:
    """Aynı yolu birden çok madde istiyorsa: kapanmış kanıtlı > yapılan `[/]` > diğerleri."""
    if h.etkin(m) == "x" and m.deger("kanit"):
        return 2
    return 1 if m.kutu == "/" else 0


def _kanit_yollari(h: Harita, m: Madde) -> list[str]:
    """`dosyalar::` alanı olmayan kapanmış madde için kanıtta yazan dosya yolları (`dosya: motor/x.py` gibi). Eskiden bu
    maddelerin kaynak değişikliği sahipsiz kalıyor, testi başka commit'e girip HEAD kırık kalıyordu."""
    if _oncelik(h, m) != 2:
        return []
    return sorted({y for k in m.alanlar.get("kanit", []) for y in KANIT_YOL.findall(k) if "/" in y})


def _bitis_zamanlari(ayar: Ayar) -> dict[str, str]:
    """Madde kimliği → son `bitti` olayının zamanı (canlı günlük; ISO metin, sıralanabilir)."""
    son: dict[str, str] = {}
    for k in olay.oku(ayar.durum_dizini, arsiv=False):
        if k.get("olay") == "bitti" and k.get("id"):
            son[str(k["id"])] = str(k.get("zaman", ""))
    return son


def _sahip(
    h: Harita, yol: str, adaylar: list[tuple[Madde, list[str]]], bitis: dict[str, str] | None = None
) -> Madde | None:
    """Yolu isteyen maddelerden sahibi. Sıra: kapanmış kanıtlı > yapılan > diğer; sonra en son biten (`bitis`); sonra
    daha özgül desen; sonra harita sırası. Eskiden eşitlikte haritadaki ilk (en eski) madde kazanıyordu: yeni biten
    işin dosyası (ör. docs/TASARIM.md), aynı dosyayı listeleyen ve çoktan kapanmış eski maddenin commit'ine gidiyordu."""
    bitis = bitis or {}
    eslesen = []
    for sira, (m, desenler) in enumerate(adaylar):
        if uzun := max((_eslesir(yol, d) for d in desenler), default=0):
            eslesen.append((sira, m, uzun))
    if not eslesen:
        return None
    return max(eslesen, key=lambda x: (_oncelik(h, x[1]), bitis.get(x[1].id, ""), x[2], -x[0]))[1]


def eklenen_satirlar(kok: Path, yol: str) -> list[tuple[int, str]] | None:
    """İzlenen dosyanın HEAD'e göre eklenen satırları: (yeni satır no, metin). İzlenmiyorsa ya da fark alınamıyorsa
    (HEAD yok, git yok) None: dosya baştan sona taranır."""
    if not (git._git(kok, "ls-files", "--", yol) or "").strip():
        return None
    fark = git._git(kok, "diff", "HEAD", "--no-color", "--no-ext-diff", "--no-renames", "-U0", "--", yol)
    if fark is None:
        return None
    sonuc: list[tuple[int, str]] = []
    no, parcada = 0, False
    for s in fark.splitlines():
        if m := PARCA_BASI.match(s):
            no, parcada = int(m.group(1)), True
        elif parcada and s.startswith("+"):
            sonuc.append((no, s[1:]))
            no += 1
    return sonuc


def gizli_neden(
    kok: Path, yol: str, terim: set[str], ev_adi: str, kamu: set[str], acik: frozenset[str] = frozenset()
) -> str:
    """Yol commit'e girmemeli mi: neden metni; girebilirse boş. İçerik: izlenen dosyada yalnız eklenen satırlar."""
    if koruma.gizli_mi(yol):
        return "gizli dosya adı"
    p = kok / yol
    try:
        if not p.is_file() or p.stat().st_size > ICERIK_EN_COK:
            return ""
        ham = p.read_bytes()
    except OSError:
        return ""
    if b"\0" in ham[:4096]:
        return ""
    if any(x in yol.lower() for x in terim):
        return "dosya adında kişisel bilgi"
    eklenen = eklenen_satirlar(kok, yol)
    satirlar = enumerate(ham.decode("utf-8", errors="replace").splitlines(), 1) if eklenen is None else eklenen
    for i, satir in satirlar:
        for tur, _parca in gizlilik.satir_denetle(satir, terim, ev_adi, kamu, acik):
            return f"içerik: {tur} (satır {i})"
    return ""


def oner(ayar: Ayar, h: Harita, degisen: list[str] | None = None) -> Oneri:
    """Commit'lenmemiş yolları gruplar; hiçbir şeye yazmaz. `degisen` verilmezse git durumundan okunur."""
    yollar = sorted({y for y in (koruma.degisenler(ayar) if degisen is None else degisen) if not koruma._disarida(y)})
    o = Oneri()
    if not yollar:
        return o
    terim = gizlilik.terimler(ayar.kok)
    kamu = gizlilik.kamu_kimligi(ayar.kok)
    ev_adi = gizlilik._ev_adi()
    acik = gizlilik.serbest(ayar.kok)
    adaylar = [(m, d) for m in h.maddeler.values() if (d := dosyalar(m) or _kanit_yollari(h, m))]
    kasa = koruma._kasa(ayar)
    kasa_var = bool(kasa) and kasa != "./"
    gruplar: dict[str, Grup] = {}
    kasa_g = Grup("kasa", "harita notları")
    bitis = _bitis_zamanlari(ayar)
    for y in yollar:
        neden = gizli_neden(ayar.kok, y, terim, ev_adi, kamu, acik)
        if neden:
            o.gizli.append((y, neden))
        elif kasa_var and y.startswith(kasa):
            kasa_g.yollar.append(y)
        elif (m := _sahip(h, y, adaylar, bitis)) is not None:
            g = gruplar.setdefault(m.id, Grup(m.kod, m.baslik, mesaj=koruma.madde_mesaji(m), id=m.id))
            g.yollar.append(y)
        else:
            o.sahipsiz.append(y)
    o.gruplar = sorted(gruplar.values(), key=lambda g: g.kod)
    if kasa_g.yollar:
        kasa_g.mesaj = "yh: harita notları\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
        o.kasa = kasa_g
    return o


def _liste(yollar: list[str], en_cok: int = 8) -> list[str]:
    s = [f"    {y}" for y in yollar[:en_cok]]
    if len(yollar) > en_cok:
        s.append(f"    … +{len(yollar) - en_cok} dosya")
    return s


def metin(o: Oneri) -> str:
    """`yh commit` (öneri) çıktısı: düz Türkçe, neyin hangi işle kaydedileceği."""
    if o.bos:
        return "Commit'lenecek bir şey yok: değişiklik görünmüyor."
    s = ["Commit önerisi (salt okuma; hiçbir şey kaydedilmedi):"]
    for g in o.gruplar:
        s.append(f"- {g.kod} {g.baslik[:70]}: {len(g.yollar)} dosya")
        s += _liste(g.yollar)
        s.append(f"    ileti: {g.mesaj.splitlines()[0]}")
    if o.kasa:
        s.append(f"- harita notları: {len(o.kasa.yollar)} dosya")
        s += _liste(o.kasa.yollar, 4)
    if o.sahipsiz:
        s.append(f"- SAHİPSİZ: {len(o.sahipsiz)} dosya, hiçbir işe bağlı değil; yalnız sen dersen commit'lenir")
        s += _liste(o.sahipsiz)
        if kod := sahipsiz_kod(o):
            s.append(
                f"  UYARI: {len(kod)} kaynak kod dosyası sahipsiz, testler başka işin commit'inde: HEAD kırık kalabilir. "
                "Önce sahibini bağla (dosyalar::) ya da sahipsizle birlikte commit'le."
            )
    if o.gizli:
        s.append(f"- ENGELLENDİ: {len(o.gizli)} gizli dosya commit'e girmez")
        s += [f"    {y} ({n})" for y, n in o.gizli[:8]]
    n = sum(len(g.yollar) for g in o.gruplar) + (len(o.kasa.yollar) if o.kasa else 0)
    s.append(f"Toplam {len(o.gruplar) + (1 if o.kasa else 0)} commit, {n} dosya. Uygula: yh commit uygula")
    return "\n".join(s)


# --- MOT-HRT-33b: uygula ---------------------------------------------------------------------------------------------

SAHIPSIZ_MESAJ = "yh: sahipsiz dosyalar (kişi onayıyla)\n\nHiçbir işe bağlı olmayan dosyalar, kişi istediği için kaydedildi.\n\n"
SAHIPSIZ_MESAJ += "Co-Authored-By: Claude <noreply@anthropic.com>\n"


@dataclass
class Uygulama:
    yapilan: list[tuple[str, str, int]] = field(default_factory=list)  # (ad, kısa sha, dosya sayısı)
    hata: list[tuple[str, str]] = field(default_factory=list)  # (ad, neden)
    sahipsiz_kalan: list[str] = field(default_factory=list)
    gizli: list[tuple[str, str]] = field(default_factory=list)


def _g(ayar: Ayar, *a: str, girdi: str | None = None) -> tuple[int, str]:
    """Git çağrısı; yollar `--literal-pathspecs` ile birebir (köşeli ayraç, yıldız desen sayılmaz)."""
    import subprocess

    try:
        r = subprocess.run(
            ["git", "--literal-pathspecs", "-c", "core.quotepath=off", *a],
            cwd=ayar.kok,
            input=girdi,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, (r.stdout if r.returncode == 0 else (r.stderr or r.stdout)).strip()


def _ad_degisimleri(ayar: Ayar) -> dict[str, str]:
    """İndekste ad değişimi: yeni yol -> eski yol. Eski yolun silinişi yeni yolla aynı commit'e girer."""
    rc, c = _g(ayar, "diff", "--cached", "--name-status", "-z", "-M", "--relative")
    if rc != 0 or not c:
        return {}
    p = c.split("\0")
    sonuc: dict[str, str] = {}
    i = 0
    while i < len(p) and p[i]:
        tur = p[i][:1]
        if tur in ("R", "C"):  # `R100\0eski\0yeni`
            if tur == "R" and i + 2 < len(p):
                sonuc[p[i + 2]] = p[i + 1]
            i += 3
        else:  # `M\0yol`
            i += 2
    return sonuc


def _kapali_neden(ayar: Ayar) -> str:
    import shutil

    from . import kos

    if shutil.which("git") is None:
        return "git bulunamadı"
    if _g(ayar, "rev-parse", "--is-inside-work-tree")[0] != 0:
        return "bu klasör git deposu değil"
    if z := kos.baska_zincir(ayar):
        return f"koşu sürüyor, bitince dene ({z})"
    rc, gd = _g(ayar, "rev-parse", "--git-path", "MERGE_HEAD")
    if rc == 0 and (ayar.kok / gd).exists():
        return "yarım kalmış bir birleştirme var: önce onu bitir ya da `git merge --abort`"
    return ""


def _commit(ayar: Ayar, yollar: list[str], mesaj: str, eski: dict[str, str]) -> tuple[str, str]:
    """Yalnız bu yollar tek commit (`add -A` + `commit --only`); başka indeks girdisine dokunmaz. (kısa sha, hata)."""
    tum = sorted(set(yollar) | {eski[y] for y in yollar if y in eski})  # eski yol indekste zaten silinmiş: add'e girmez
    on = ("--pathspec-from-file=-", "--pathspec-file-nul")
    rc, e = _g(ayar, "add", "-A", *on, girdi="\0".join(sorted(set(yollar))) + "\0")
    if rc == 0:
        rc, e = _g(ayar, "commit", "--no-edit", "-q", "-m", mesaj, "--only", *on, girdi="\0".join(tum) + "\0")
    # yarım `add` ya da `commit --only`'nin ikinci okuması sahnede sürüm bırakmasın (koruma.indeksi_esitle)
    _g(ayar, "reset", "-q", *on, girdi="\0".join(tum) + "\0")
    if rc != 0:
        return "", e[:300] or "git commit başarısız"
    return _g(ayar, "rev-parse", "--short", "HEAD")[1], ""


def uygula(ayar: Ayar, h: Harita, sahipsiz: bool | list[str] = False) -> Uygulama:
    """Kişinin onayıyla öneriyi uygular: her madde grubu kendi commit'i, harita notları ayrı commit. Sahipsiz yollar
    yalnız `sahipsiz` True (hepsi) ya da yol listesi (yalnız bunlar) verilirse tek commit olur. Gizli dosya hiç girmez.
    Push yok. Kapalı neden varsa hiçbir şey yazılmaz (YhHata)."""
    from . import olay
    from .hata import YhHata

    if neden := _kapali_neden(ayar):
        raise YhHata(f"Commit kapalı: {neden}")
    o = oner(ayar, h)
    secilen: list[str] = []
    if sahipsiz is True:
        secilen = list(o.sahipsiz)
    elif isinstance(sahipsiz, list) and sahipsiz:
        istenen = [y.replace("\\", "/").removeprefix("./") for y in sahipsiz]
        disari = [y for y in istenen if y not in o.sahipsiz]
        if disari:
            raise YhHata(
                "Commit yapılmadı: şu yollar sahipsiz listesinde yok (bir işe bağlı, gizli ya da değişmemiş): "
                + ", ".join(disari[:8])
            )
        secilen = sorted(set(istenen))
    u = Uygulama(sahipsiz_kalan=[y for y in o.sahipsiz if y not in secilen], gizli=list(o.gizli))
    if o.gizli:
        olay.yaz(ayar.durum_dizini, "commit_gizli", dosya=[y for y, _ in o.gizli][:10])
    eski = _ad_degisimleri(ayar)
    isler: list[tuple[str, list[str], str]] = [(g.kod, g.yollar, g.mesaj) for g in o.gruplar]
    if o.kasa:
        isler.append(("harita notları", o.kasa.yollar, o.kasa.mesaj))
    if secilen:
        isler.append(("sahipsiz", secilen, SAHIPSIZ_MESAJ))
    for ad, yollar, mesaj in isler:
        temiz = [y for y in yollar if not koruma.gizli_mi(y)]
        if not temiz:
            continue
        sha, hata = _commit(ayar, temiz, mesaj, eski)
        if hata:
            u.hata.append((ad, hata))
            olay.yaz(ayar.durum_dizini, "kisi_commit_hata", ad=ad, hata=hata)
        else:
            u.yapilan.append((ad, sha, len(temiz)))
            olay.yaz(ayar.durum_dizini, "kisi_commit", ad=ad, sha=sha, dosya=len(temiz))
    return u


def uygula_metni(u: Uygulama) -> str:
    if not (u.yapilan or u.hata or u.sahipsiz_kalan or u.gizli):
        return "Commit'lenecek bir şey yok: değişiklik görünmüyor."
    s = [f"Commit edildi: {len(u.yapilan)} commit." if u.yapilan else "Hiçbir commit atılmadı."]
    s += [f"- {ad}: {sha}, {n} dosya" for ad, sha, n in u.yapilan]
    if u.hata:
        s.append(f"YAPILAMADI: {len(u.hata)} grup")
        s += [f"- {ad}: {neden}" for ad, neden in u.hata]
    if u.sahipsiz_kalan:
        s.append(f"Sahipsiz {len(u.sahipsiz_kalan)} dosya commit'lenmedi (hiçbir işe bağlı değil):")
        s += _liste(u.sahipsiz_kalan)
        s.append("  Bunları da kaydetmek için: yh commit uygula --sahipsiz  (yalnız bazıları: --sahipsiz YOL …)")
    if u.gizli:
        s.append(f"Gizli {len(u.gizli)} dosya commit'e girmedi: " + ", ".join(y for y, _ in u.gizli[:8]))
    s.append("Push yapılmadı.")
    return "\n".join(s)
