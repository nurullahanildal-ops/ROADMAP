"""EKO-DSK-1a / 1b / 1c: taşıma manifesti, doğrulamalı kopya ve bağlantı kapısı.

Bir proje klasörü taşınmadan önce ne taşınacağını yazar: kaynak, hedef, proje, dosya sayısı, boyut, sha256 ağaç özeti,
git durumu, mutlak yol referansları, risk ve geri alma. `tasima_satirlari` VAREZ R-104 `tasima(eski, yeni, sha256,
boyut, zaman)` biçimini verir. Kaynağa hiçbir şey yazılmaz, bağlantılar (symlink / junction) izlenmez, yalnız
listelenir. Makine adı, adres, port ya da kişisel yol sabiti yok: kaynak, hedef, yedek ve ek taranacak dosyalar
çağırandan gelir.

`kopyala` sırası: kaynağı manifestle doğrula, yedek al, hedefe kopyala, her kopyanın özetini karşılaştır, yol düzeltme
önerisi ver. Hiçbir şey silinmez; hata olursa kaynak olduğu gibi durur ve yarım kopya yerinde kalır.

Bağlantı kapısı: kaynakta, hedefte, yedekte ya da bunların üst klasörlerinde symlink / junction görülürse iş
`BaglantiBulundu` ile durur ve kişiye sorulur. Kapıyı atlayan bir seçenek yoktur.

Kopyasız karantina (`artik_karantinaya_al`): hedefi olmayan artık klasör ya da tek dosya, manifest kaydı yazılıp aynı
diskte yeniden adlandırılır; `artik_geri_al` kayıttan eski yerine döndürür.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from ..hata import YhHata

BICIM = 1
PARCA = 1 << 20  # özet okuma parçası
TARAMA_SINIRI = 1 << 20  # referans aramasında bundan büyük dosya okunmaz
REFERANS_SINIRI = 200
BAGLANTI_ETIKETI = 0xA0000003  # Windows junction (IO_REPARSE_TAG_MOUNT_POINT)
TARANMAYAN = frozenset({".git", "node_modules", "__pycache__", ".venv", "venv"})
# ayar özetine mutlak yol giren sürüm kapısının izi: yol değişince kayıtlı onay geçersizleşir
KAPI_IZI = re.compile(r"config_digest|release[ _-]gate", re.IGNORECASE)
# Yazmayı / komutu engelleyen dosyalar: Claude ayarı ve kancaları, git kancaları, adı `guard` olan betikler.
KORUMA_DOSYASI = re.compile(
    r"(?:^|/)(?:\.claude/(?:settings[^/]*\.json|hooks/.+)|(?:\.githooks|\.husky)/.+|[^/]*guard[^/]*\.(?:[cm]?js|ts|py|ps1|sh))$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Dosya:
    yol: str  # kaynağa göreli, "/" ayraçlı
    boyut: int
    sha256: str


@dataclass(frozen=True)
class GitDurumu:
    depo: bool = False
    temiz: bool = False
    degisen: int = 0
    itilmemis: int = 0
    uzak: bool = False
    head: str = ""
    zula: int = 0
    is_agaci: bool = False  # bağlı iş ağacı var ya da klasörün kendisi bağlı iş ağacı
    hata: str = ""


@dataclass(frozen=True)
class Referans:
    dosya: str  # kaynak içindeyse göreli, dışındaysa tam yol
    satir: int  # satırın içeriği yazılmaz (gizli değer sızmasın)


@dataclass(frozen=True)
class Manifest:
    proje: str
    kaynak: str
    hedef: str
    zaman: str
    dosya_sayisi: int
    boyut: int
    agac_sha256: str
    dosyalar: tuple[Dosya, ...]
    bos_klasorler: tuple[str, ...]
    baglantilar: tuple[str, ...]
    okunamayan: tuple[str, ...]
    git: GitDurumu
    referanslar: tuple[Referans, ...]
    riskler: tuple[str, ...]
    geri_alma: tuple[str, ...]
    bicim: int = BICIM

    def tasima_satirlari(self) -> list[tuple[str, str, str, int, str]]:
        """R-104 `tasima(eski, yeni, sha256, boyut, zaman)` satırları, dosya başına bir tane."""
        eski, yeni = Path(self.kaynak), Path(self.hedef)
        return [(str(eski / d.yol), str(yeni / d.yol), d.sha256, d.boyut, self.zaman) for d in self.dosyalar]


def _uzun(yol: Path) -> str:
    """Windows'ta 260 karakter sınırını aşan yol da açılsın."""
    s = str(yol)
    if os.name != "nt" or s.startswith("\\\\?\\"):
        return s
    return "\\\\?\\UNC\\" + s[2:] if s.startswith("\\\\") else "\\\\?\\" + s


def _baglanti(girdi: os.DirEntry[str]) -> bool:
    if girdi.is_symlink():
        return True
    return getattr(girdi.stat(follow_symlinks=False), "st_reparse_tag", 0) == BAGLANTI_ETIKETI


class BaglantiBulundu(YhHata):
    """Symlink / junction görüldü: iş durur, karar kişinindir."""

    def __init__(self, yollar: Iterable[Path]) -> None:
        self.baglantilar = tuple((str(y), _nereye(y)) for y in yollar)
        liste = " · ".join(f"{y} → {n}" for y, n in self.baglantilar[:5])
        fazlasi = f" (+{len(self.baglantilar) - 5})" if len(self.baglantilar) > 5 else ""
        self.soru = (
            f"Taşıma durdu, {len(self.baglantilar)} bağlantı (symlink / junction) bulundu: {liste}{fazlasi}. "
            "Bağlantı kaldırılıp ya da gerçek yol verilip yeni manifest mi çıkarılsın, taşıma iptal mi edilsin?"
        )
        super().__init__(self.soru)


def _nereye(yol: Path) -> str:
    try:
        return os.readlink(_uzun(yol)).removeprefix("\\\\?\\")
    except OSError:
        return "?"


def _baglanti_mi(yol: Path) -> bool:
    try:
        s = os.lstat(_uzun(yol))
    except OSError:  # henüz olmayan yol bağlantı değildir
        return False
    return stat.S_ISLNK(s.st_mode) or getattr(s, "st_reparse_tag", 0) == BAGLANTI_ETIKETI


def _zincir(*yollar: Path) -> list[Path]:
    """Yolların kendisinde ve üst klasörlerinde duran bağlantılar."""
    return [a for y in yollar for a in (*reversed(y.parents), y) if _baglanti_mi(a)]


def _kapi(yollar: Iterable[Path]) -> None:
    bulunan = tuple(dict.fromkeys(yollar))
    if bulunan:
        raise BaglantiBulundu(bulunan)


def _sha256(yol: str) -> tuple[str, int]:
    ozet, boyut = hashlib.sha256(), 0
    with open(yol, "rb") as f:
        while parca := f.read(PARCA):
            ozet.update(parca)
            boyut += len(parca)
    return ozet.hexdigest(), boyut


@dataclass(frozen=True)
class Agac:
    dosyalar: tuple[Dosya, ...]
    bos_klasorler: tuple[str, ...]
    baglantilar: tuple[str, ...]
    okunamayan: tuple[str, ...]

    @property
    def sha256(self) -> str:
        """Dosya yolu, boyutu, içeriği ve boş klasörlerden tek özet; zaman damgası ve kök yol girmez."""
        ozet = hashlib.sha256()
        satirlar = [f"d\0{d.yol}\0{d.boyut}\0{d.sha256}" for d in self.dosyalar]
        satirlar += [f"k\0{k}" for k in self.bos_klasorler]
        for s in sorted(satirlar):
            ozet.update(s.encode("utf-8", "surrogateescape") + b"\n")
        return ozet.hexdigest()


def agac(kok: Path) -> Agac:
    """Klasörün bütün dosyaları (`.git` dahil) özetleriyle. Bağlantının içine girilmez."""
    dosyalar: list[Dosya] = []
    bos: list[str] = []
    baglantilar: list[str] = []
    okunamayan: list[str] = []
    yigin = [""]
    while yigin:
        goreli = yigin.pop()
        try:
            with os.scandir(_uzun(kok / goreli)) as it:
                girdiler = list(it)
        except OSError:
            okunamayan.append(goreli or ".")
            continue
        if not girdiler and goreli:
            bos.append(goreli)
        for g in girdiler:
            y = f"{goreli}/{g.name}" if goreli else g.name
            try:
                if _baglanti(g):
                    baglantilar.append(y)
                elif g.is_dir(follow_symlinks=False):
                    yigin.append(y)
                elif g.is_file(follow_symlinks=False):
                    sha, boyut = _sha256(g.path)
                    dosyalar.append(Dosya(y, boyut, sha))
                else:
                    okunamayan.append(y)
            except OSError:
                okunamayan.append(y)
    return Agac(
        tuple(sorted(dosyalar, key=lambda d: d.yol)),
        tuple(sorted(bos)),
        tuple(sorted(baglantilar)),
        tuple(sorted(okunamayan)),
    )


def _git(kok: Path, *argv: str) -> str | None:
    # --no-optional-locks: `status` dizini (index) yeniden yazıp ağaç özetini değiştirmesin.
    r = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(kok), *argv],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return r.stdout if r.returncode == 0 else None


def git_durumu(kok: Path) -> GitDurumu:
    """Klasörün kendisi depo köküyse durumu; üst klasörün deposu sayılmaz."""
    nokta = kok / ".git"
    if not nokta.exists():
        return GitDurumu()
    if shutil.which("git") is None:
        return GitDurumu(depo=True, hata="git bulunamadı")
    durum = _git(kok, "status", "--porcelain", "-uall")
    if durum is None:
        return GitDurumu(depo=True, hata="git status çalışmadı")
    degisen = len(durum.splitlines())
    uzak = bool((_git(kok, "remote") or "").strip())
    # HEAD yoksa (commit'siz depo) `HEAD` adı verilmez; --branches boş döner.
    head = (_git(kok, "rev-parse", "--verify", "-q", "HEAD") or "").strip()
    uclar = ["--branches", "HEAD"] if head else ["--branches"]
    sayi = (_git(kok, "rev-list", "--count", *uclar, "--not", "--remotes") or "0").strip()
    zula = len((_git(kok, "stash", "list") or "").splitlines())
    agaclar = nokta / "worktrees"
    is_agaci = nokta.is_file() or (agaclar.is_dir() and any(agaclar.iterdir()))
    return GitDurumu(True, degisen == 0, degisen, int(sayi or 0), uzak, head, zula, is_agaci)


def _desen(kaynak: Path) -> re.Pattern[str]:
    """Kaynak yolunun yazılışları: `\\`, `\\\\` (JSON), `/` ve Git Bash `/c/…`. Uzun adlı komşu klasör eşleşmez."""
    parcalar = [p for p in re.split(r"[\\/]+", str(kaynak)) if p]
    ayrac = r"(?:\\{1,2}|/)"
    govde = ayrac.join(re.escape(p) for p in parcalar)
    if parcalar and re.fullmatch(r"[A-Za-z]:", parcalar[0]):
        kalan = ayrac.join(re.escape(p) for p in parcalar[1:])
        govde = f"(?:{govde}|/{parcalar[0][0]}/{kalan})"
    elif str(kaynak).startswith(("/", "\\")):
        govde = ayrac + govde
    bayrak = re.IGNORECASE if os.name == "nt" else 0
    return re.compile(govde + r"(?![\w-]|\.\w)", bayrak)


def _koruma_mi(ad: str) -> bool:
    return KORUMA_DOSYASI.search(ad.replace("\\", "/")) is not None


def _satirlar(yol: Path) -> list[str]:
    try:
        with open(_uzun(yol), "rb") as f:
            veri = f.read(TARAMA_SINIRI + 1)
    except OSError:
        return []
    if len(veri) > TARAMA_SINIRI or b"\0" in veri:
        return []
    return veri.decode("utf-8", "replace").split("\n")


def referanslar(kaynak: Path, dosyalar: Iterable[Dosya], ek: Iterable[Path] = ()) -> tuple[Referans, ...]:
    """Kaynağın mutlak yolunu anan satırlar: projenin metin dosyaları ve `ek` (ayar, hook, görev dosyaları)."""
    desen = _desen(kaynak)
    adaylar = [(d.yol, kaynak / d.yol) for d in dosyalar if not TARANMAYAN & set(d.yol.split("/")[:-1])]
    adaylar += [(str(p), p) for p in ek]
    adaylar.sort(key=lambda a: not _koruma_mi(a[0]))  # sınır dolsa da koruma dosyası listeden düşmez
    bulunan: list[Referans] = []
    for ad, yol in adaylar:
        for no, satir in enumerate(_satirlar(yol), 1):
            if desen.search(satir):
                bulunan.append(Referans(ad, no))
                if len(bulunan) >= REFERANS_SINIRI:
                    return tuple(bulunan)
    return tuple(bulunan)


def _surum_kapisi(kaynak: Path, dosyalar: Iterable[Dosya]) -> str:
    """Sürüm kapısı izi taşıyan ilk Python dosyası; yoksa boş."""
    for d in dosyalar:
        py = d.yol.endswith(".py") and not TARANMAYAN & set(d.yol.split("/")[:-1])
        if py and any(KAPI_IZI.search(s) for s in _satirlar(kaynak / d.yol)):
            return d.yol
    return ""


def _uzun_git_yolu(a: Agac, kaynak: Path, hedef: Path) -> int:
    """Hedefte 260 karakteri aşacak `.git` dosyası sayısı; `core.longpaths` açıksa 0.

    Kopya özeti eşit çıkar ama git uzun ref'i okuyamaz (`git log --all` boş, `bad object refs/…`).
    """
    if os.name != "nt":
        return 0
    sayi = sum(1 for d in a.dosyalar if ".git" in d.yol.split("/")[:-1] and len(str(hedef / d.yol)) >= 260)
    if sayi and (_git(kaynak, "config", "--get", "core.longpaths") or "").strip() == "true":
        return 0
    return sayi


def _riskler(a: Agac, g: GitDurumu, refs: tuple[Referans, ...], kaynak: Path, hedef: Path) -> tuple[str, ...]:
    r: list[str] = []
    if a.baglantilar:
        r.append(f"{len(a.baglantilar)} bağlantı (symlink / junction): izlenmedi, taşımadan önce kişiye sorulur")
    if a.okunamayan:
        r.append(f"{len(a.okunamayan)} yol okunamadı: ağaç özeti eksik, taşıma doğrulanamaz")
    if os.path.isdir(_uzun(hedef)) and os.listdir(_uzun(hedef)):
        r.append("hedef boş değil")
    elif os.path.isfile(_uzun(hedef)):
        r.append("hedef bir dosya")
    if g.hata:
        r.append(f"git durumu bilinmiyor: {g.hata}")
    elif g.depo:
        if g.degisen:
            r.append(f"{g.degisen} commit'lenmemiş değişiklik")
        if g.itilmemis:
            r.append(f"{g.itilmemis} itilmemiş commit" + ("" if g.uzak else " (uzak depo yok)"))
        if g.zula:
            r.append(f"{g.zula} zula (stash) kaydı")
        if g.is_agaci:
            r.append("bağlı git iş ağacı: mutlak yol tutar, taşıma sonrası `git worktree repair` gerekir")
    uzun = _uzun_git_yolu(a, kaynak, hedef)
    if uzun:
        r.append(
            f"hedefte {uzun} git yolu 260 karakteri aşıyor: kopyada `git config core.longpaths true`, "
            "sonra `git log --all` eşitliğini sına"
        )
    if refs:
        on = "en az " if len(refs) >= REFERANS_SINIRI else ""
        r.append(f"{on}{len(refs)} mutlak yol referansı: taşıma sonrası düzeltilmeli")
    korumalar = sorted({x.dosya for x in refs if _koruma_mi(x.dosya)})
    if korumalar:
        r.append(
            f"koruma kuralı eski mutlak yolu tanıyor ({', '.join(korumalar)}): kopyada yeni yolu da ekle (eskiyi tut), "
            "yeni yola yazmanın engellendiğini sına; eklenmeden karantina yapılmaz"
        )
    kapi = _surum_kapisi(kaynak, a.dosyalar)
    if kapi:
        r.append(
            f"sürüm kapısı izi ({kapi}): yol değişince kayıtlı onay düşebilir, servisler bekler; "
            "taşıma sonrası yeni yerde kapıyı yeniden koş (ör. `ops gate`) ve servis durumunu sına"
        )
    return tuple(r)


def _geri_alma(kaynak: Path, hedef: Path, ozet: str) -> tuple[str, ...]:
    return (
        f"Kaynak silinmez ve değiştirilmez: {kaynak}",
        f"Geri dönüş: servisleri ve yol ayarlarını yeniden kaynağa çevir; kaynağın ağaç özeti {ozet} olmalı",
        f"Hedef kopya ({hedef}) ancak kişi onayıyla kaldırılır; taşımadan sonra orada yapılan değişiklik önce alınır",
    )


def cikar(kaynak: Path, hedef: Path, proje: str = "", ek: Iterable[Path] = (), zaman: str = "") -> Manifest:
    """Manifesti üretir; diske yazmaz. Hedef ile kaynak iç içeyse ya da kaynak bağlantıysa `YhHata`."""
    kaynak, hedef = Path(os.path.abspath(kaynak)), Path(os.path.abspath(hedef))
    if not kaynak.is_dir():
        raise YhHata(f"kaynak klasör yok: {kaynak}")
    gercek, varis = kaynak.resolve(), hedef.resolve()
    if os.path.normcase(gercek) != os.path.normcase(kaynak.parent.resolve() / kaynak.name):
        raise BaglantiBulundu((kaynak,))
    if varis.is_relative_to(gercek) or gercek.is_relative_to(varis):
        raise YhHata(f"kaynak ve hedef iç içe olamaz: {kaynak} · {hedef}")
    g = git_durumu(kaynak)
    a = agac(kaynak)
    refs = referanslar(kaynak, a.dosyalar, ek)
    return Manifest(
        proje=proje or kaynak.name,
        kaynak=str(kaynak),
        hedef=str(hedef),
        zaman=zaman or datetime.now().astimezone().isoformat(timespec="seconds"),
        dosya_sayisi=len(a.dosyalar),
        boyut=sum(d.boyut for d in a.dosyalar),
        agac_sha256=a.sha256,
        dosyalar=a.dosyalar,
        bos_klasorler=a.bos_klasorler,
        baglantilar=a.baglantilar,
        okunamayan=a.okunamayan,
        git=g,
        referanslar=refs,
        riskler=_riskler(a, g, refs, kaynak, hedef),
        geri_alma=_geri_alma(kaynak, hedef, a.sha256),
    )


def yaz(m: Manifest, yol: Path) -> None:
    """Manifesti JSON olarak yazar. Var olanın üstüne ve kaynağın içine yazılmaz."""
    if yol.resolve().is_relative_to(Path(m.kaynak).resolve()):
        raise YhHata(f"manifest kaynağın içine yazılamaz: {yol}")
    yol.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(yol, "x", encoding="utf-8", newline="\n") as f:
            json.dump(asdict(m), f, ensure_ascii=False, indent=1)
            f.write("\n")
    except FileExistsError:
        raise YhHata(f"manifest zaten var: {yol}") from None


def oku(yol: Path) -> Manifest:
    try:
        ham: dict[str, Any] = json.loads(yol.read_text(encoding="utf-8"))
        if ham.get("bicim") != BICIM:
            raise YhHata(f"manifest biçimi tanınmıyor: {yol}")
        ham["dosyalar"] = tuple(Dosya(**d) for d in ham["dosyalar"])
        ham["referanslar"] = tuple(Referans(**r) for r in ham["referanslar"])
        ham["git"] = GitDurumu(**ham["git"])
        for k in ("bos_klasorler", "baglantilar", "okunamayan", "riskler", "geri_alma"):
            ham[k] = tuple(ham[k])
        return Manifest(**ham)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise YhHata(f"manifest okunamadı: {yol} ({e})") from None


@dataclass(frozen=True)
class Kopya:
    kaynak: str
    hedef: str
    yedek: str
    agac_sha256: str  # kaynak, yedek ve hedefte aynı
    yol_onerileri: tuple[str, ...]  # yalnız öneri; dosyalara dokunulmaz
    geri_alma: tuple[str, ...]
    baglantilar: tuple[tuple[str, str], ...] = ()  # kişi onayıyla yeniden kurulan (yol, yeni hedef)


def fark(m: Manifest, a: Agac) -> tuple[str, ...]:
    """Ağacın manifestten ayrıldığı yollar; boşsa birebir aynı."""
    beklenen = {d.yol: d for d in m.dosyalar}
    bulunan = {d.yol: d for d in a.dosyalar}
    f = [f"eksik: {y}" for y in sorted(beklenen.keys() - bulunan.keys())]
    f += [f"fazla: {y}" for y in sorted(bulunan.keys() - beklenen.keys())]
    f += [f"farklı: {y}" for y in sorted(beklenen.keys() & bulunan.keys()) if beklenen[y] != bulunan[y]]
    f += [f"eksik boş klasör: {y}" for y in sorted(set(m.bos_klasorler) - set(a.bos_klasorler))]
    f += [f"fazla boş klasör: {y}" for y in sorted(set(a.bos_klasorler) - set(m.bos_klasorler))]
    f += [f"bağlantı: {y}" for y in a.baglantilar]
    f += [f"okunamadı: {y}" for y in a.okunamayan]
    return tuple(f)


def _dogrula(
    m: Manifest, kok: Path, ad: str, izinli: frozenset[str] = frozenset(), degisen: frozenset[str] = frozenset()
) -> None:
    a = agac(kok)
    _kapi(kok / y for y in a.baglantilar if y not in izinli)
    if izinli and set(a.baglantilar) != izinli:
        raise YhHata(f"{ad} bağlantıları manifestle uyuşmuyor: {kok} · eksik: {sorted(izinli - set(a.baglantilar))[:5]}")
    f = tuple(
        x
        for x in fark(m, a)
        if x.removeprefix("bağlantı: ") not in izinli and not (x.startswith("farklı: ") and x[8:] in degisen)
    )
    if f:
        fazlasi = f" (+{len(f) - 5})" if len(f) > 5 else ""
        raise YhHata(f"{ad} manifestle uyuşmuyor: {kok} · " + " · ".join(f[:5]) + fazlasi)


def _robocopy(kaynak: Path, hedef: Path) -> None:
    """Windows'ta robocopy (uzun yol, zaman damgası), başka yerde `copytree`. Bağlantılar izlenmez, silme yapılmaz."""
    if os.name != "nt":
        try:
            shutil.copytree(kaynak, hedef, symlinks=True, dirs_exist_ok=True)
        except OSError as e:
            raise YhHata(f"kopya başarısız: {hedef} ({e})") from None
        return
    secenekler = ["/E", "/COPY:DAT", "/DCOPY:DAT", "/XJ", "/R:1", "/W:1", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"]
    try:
        r = subprocess.run(["robocopy", str(kaynak), str(hedef), *secenekler], capture_output=True, check=False)
    except OSError as e:
        raise YhHata(f"robocopy çalışmadı: {e}") from None
    # robocopy'de 0–7 başarı, 8 ve üstü hata.
    if not 0 <= r.returncode < 8:
        raise YhHata(f"kopya başarısız (robocopy {r.returncode}): {hedef}")


def _yol_onerileri(m: Manifest) -> tuple[str, ...]:
    hedef = Path(m.hedef)
    oneriler = []
    for r in m.referanslar:
        dosya = r.dosya if os.path.isabs(r.dosya) else str(hedef / r.dosya)
        oneriler.append(f"{dosya}:{r.satir}: {m.kaynak} yerine {m.hedef}")
    return tuple(oneriler)


def _baglanti_kur(bag: Path, isaret: Path) -> None:
    """Klasör bağlantısı: Windows'ta yetki istemeyen junction, başka yerde symlink."""
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(isaret), str(bag))
    else:
        os.symlink(isaret, bag, target_is_directory=True)


def _baglantilari_kur(m: Manifest, kok: Path) -> tuple[tuple[str, str], ...]:
    """Manifestteki bağlantıları `kok` altında yeniden kurar. Kaynağın içini gösteren bağlantı `kok`'un içini,
    dışarıyı gösteren aynı yeri gösterir. Yalnız klasör bağlantısı; hedefi olmayan ya da dosya bağlantısı `YhHata`."""
    kaynak = Path(m.kaynak)
    kurulan: list[tuple[str, str]] = []
    for y in m.baglantilar:
        eski = _nereye(kaynak / y)
        if eski == "?":
            raise YhHata(f"bağlantının hedefi okunamadı: {kaynak / y}")
        e = Path(eski)
        yeni = kok / e.relative_to(kaynak) if e.is_relative_to(kaynak) else e
        if not yeni.is_dir():
            raise YhHata(f"bağlantı yalnız var olan klasöre kurulur: {y} → {yeni}")
        bag = kok / y
        if _baglanti_mi(bag):  # copytree symlink'i olduğu gibi kopyalar: eski hedefi göstermesin
            bag.unlink() if os.name != "nt" else os.rmdir(bag)
        if os.path.lexists(_uzun(bag)):
            raise YhHata(f"bağlantının yerinde başka bir şey var: {bag}")
        bag.parent.mkdir(parents=True, exist_ok=True)
        _baglanti_kur(bag, yeni)
        kurulan.append((y, str(yeni)))
    return tuple(kurulan)


def kopyala(m: Manifest, yedek: Path, baglanti_onayi: bool = False) -> Kopya:
    """Yedek alır, hedefe kopyalar, ikisini de özetle karşılaştırır. Kaynak silinmez ve değiştirilmez.

    Kopyadan önce `YhHata`: kaynak manifestten sonra değişmiş, okunamayan yol var, yedek ya da hedef dolu, ya da
    kaynak / hedef / yedek iç içe. Kopya sırasında kaynak değişirse de `YhHata`. Bağlantı görülürse (manifestte,
    diskte ya da üç yolun üst klasörlerinde) `BaglantiBulundu`. `baglanti_onayi` (kişi kararı) yalnız manifestteki
    bağlantıları serbest bırakır: kopyada atlanır, yedekte ve hedefte yeniden kurulur (`_baglantilari_kur`).
    """
    kaynak, hedef = Path(m.kaynak), Path(m.hedef)
    yedek = Path(os.path.abspath(yedek))
    izinli = frozenset(m.baglantilar) if baglanti_onayi else frozenset()
    _kapi([*_zincir(kaynak, hedef, yedek), *(kaynak / y for y in m.baglantilar if y not in izinli)])
    if not kaynak.is_dir():
        raise YhHata(f"kaynak klasör yok: {kaynak}")
    if m.okunamayan:
        raise YhHata(f"manifestte okunamayan yol var, kopya doğrulanamaz: {kaynak}")
    gercek = [p.resolve() for p in (kaynak, hedef, yedek)]
    for i, a in enumerate(gercek):
        for b in gercek[i + 1 :]:
            if a.is_relative_to(b) or b.is_relative_to(a):
                raise YhHata(f"kaynak, hedef ve yedek iç içe olamaz: {a} · {b}")
    for ad, yol in (("yedek", yedek), ("hedef", hedef)):
        s = _uzun(yol)
        if os.path.exists(s) and (not os.path.isdir(s) or os.listdir(s)):
            raise YhHata(f"{ad} boş değil: {yol}")
    _dogrula(m, kaynak, "kaynak", izinli)
    _robocopy(kaynak, yedek)
    if izinli:
        _baglantilari_kur(m, yedek)
    _dogrula(m, yedek, "yedek", izinli)
    _robocopy(kaynak, hedef)
    kurulan = _baglantilari_kur(m, hedef) if izinli else ()
    _dogrula(m, hedef, "hedef", izinli)
    _dogrula(m, kaynak, "kaynak", izinli)
    return Kopya(str(kaynak), str(hedef), str(yedek), m.agac_sha256, _yol_onerileri(m), m.geri_alma, kurulan)


@dataclass(frozen=True)
class Karantina:
    kaynak: str  # eski yer; karantinada boşalır
    yer: str  # karantinadaki klasör
    agac_sha256: str
    geri_alma: tuple[str, ...]


def _tasi(eski: Path, yeni: Path, kalan: str = "doğrulanmış kopya hazır, eski klasör yerinde kalabilir") -> None:
    """Yalnız yeniden adlandırma (aynı disk): kopya + silme yok, ara hâl yok, ya hep ya hiç."""
    yeni.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.rename(_uzun(eski), _uzun(yeni))
    except PermissionError as e:
        # Ders (WinError 5): Gezgin alt klasörde izleme tanıtıcısı tutar; Restart Manager bunu göstermez.
        raise YhHata(
            f"taşınamadı, klasör kullanımda: {eski} → {yeni} ({e}). Bir süreç (çoğu kez Gezgin) içindeki bir klasörü "
            "izliyor olabilir; dosya kilidi görünmez. O klasörü gösteren pencereleri kapatıp yeniden deneyin; olmazsa "
            f"taşımadan bırakın: {kalan}. Gezgini yeniden başlatmak izin ister."
        ) from None
    except OSError as e:
        raise YhHata(f"taşınamadı (karantina aynı diskte olmalı): {eski} → {yeni} ({e})") from None


def _eksik_korumalar(m: Manifest, kopya: Path) -> list[str]:
    """Eski yolu andığı kadar yeni yolu anmayan koruma dosyaları: taşınınca kural boşa düşer."""
    eski, yeni = _desen(Path(m.kaynak)), _desen(Path(m.hedef))
    adaylar = {d.yol: kopya / d.yol for d in m.dosyalar if not TARANMAYAN & set(d.yol.split("/")[:-1])}
    adaylar.update({x.dosya: Path(x.dosya) for x in m.referanslar if os.path.isabs(x.dosya)})
    eksik = []
    for ad, yol in adaylar.items():
        if not _koruma_mi(ad):
            continue
        metin = "\n".join(_satirlar(yol))
        if len(eski.findall(metin)) > len(yeni.findall(metin)):
            eksik.append(ad)
    return sorted(eksik)


def karantinaya_al(
    m: Manifest,
    hedef_kopya: Path,
    karantina_kok: Path,
    baglanti_onayi: bool = False,
    hedefte_degisen: Iterable[str] = (),
) -> Karantina:
    """Kaynağı silmez, `karantina_kok/<proje>-<zaman>` altına taşır; geri alınabilir.

    Önce hedef kopya manifestle birebir doğrulanır (kopya yoksa ya da bozuksa kaynağa dokunulmaz), kaynak da
    manifestle aynı olmalı. Bağlantı görülürse `BaglantiBulundu`. Karantina kaynağın içinde ya da kaynak
    karantinanın içinde olamaz; varış yeri boş olmalı. Taşıma sonrası karantinadaki ağaç yeniden doğrulanır.
    Koruma dosyası (`KORUMA_DOSYASI`) eski yolu yeni yoldan çok anıyorsa `YhHata`: önce kural yeni yolu tanımalı.
    `baglanti_onayi` (kişi kararı, `kopyala` ile aynı): manifestteki bağlantılar klasörle birlikte taşınır.
    `hedefte_degisen`: kopyada taşımadan sonra bilerek değiştirilen dosyalar (yol düzeltmesi); yalnız içerik farkı
    serbest, eksik / fazla dosya yine durdurur. Kaynak her durumda manifestle birebir aynı olmalı.
    """
    kaynak = Path(m.kaynak)
    kok = Path(os.path.abspath(karantina_kok))
    hedef_kopya = Path(os.path.abspath(hedef_kopya))
    yer = kok / (re.sub(r'[<>:"/\|?*\s]+', "_", m.proje) + "-" + re.sub(r"\D", "", m.zaman[:19]))
    izinli = frozenset(m.baglantilar) if baglanti_onayi else frozenset()
    _kapi([*_zincir(kaynak, hedef_kopya, yer), *(kaynak / y for y in m.baglantilar if y not in izinli)])
    if not kaynak.is_dir():
        raise YhHata(f"kaynak klasör yok: {kaynak}")
    for a in (kaynak.resolve(), hedef_kopya.resolve()):
        if yer.resolve().is_relative_to(a) or a.is_relative_to(kok.resolve()):
            raise YhHata(f"karantina kaynak ya da kopyayla iç içe olamaz: {kok}")
    if os.path.normcase(kaynak.resolve()) == os.path.normcase(hedef_kopya.resolve()):
        raise YhHata(f"kopya kaynakla aynı yer: {kaynak}")
    if os.path.exists(_uzun(yer)):
        raise YhHata(f"karantina yeri dolu: {yer}")
    _dogrula(m, hedef_kopya, "hedef kopya", izinli, frozenset(hedefte_degisen))
    _dogrula(m, kaynak, "kaynak", izinli)
    eksik = _eksik_korumalar(m, hedef_kopya)
    if eksik:
        raise YhHata(f"koruma kuralında yeni yol yok ({m.hedef}), eskinin yanına ekle: {', '.join(eksik)}")
    _tasi(kaynak, yer)
    _dogrula(m, yer, "karantina", izinli)
    geri = (
        f"Geri al: karantinadaki klasörü ({yer}) eski yerine ({kaynak}) taşı; ağaç özeti {m.agac_sha256} olmalı",
        f"Karantinadaki klasör ancak kişi onayıyla silinir: {yer}",
    )
    return Karantina(str(kaynak), str(yer), m.agac_sha256, geri)


def karantinadan_geri_al(m: Manifest, k: Karantina, baglanti_onayi: bool = False) -> None:
    """Karantinadaki klasörü doğrulayıp eski yerine geri taşır. Eski yer doluysa ya da klasör değişmişse `YhHata`."""
    yer, kaynak = Path(k.yer), Path(k.kaynak)
    izinli = frozenset(m.baglantilar) if baglanti_onayi else frozenset()
    _kapi([*_zincir(yer, kaynak), *(yer / y for y in m.baglantilar if y not in izinli)])
    if not yer.is_dir():
        raise YhHata(f"karantinada klasör yok: {yer}")
    if os.path.exists(_uzun(kaynak)):
        raise YhHata(f"eski yer dolu: {kaynak}")
    _dogrula(m, yer, "karantina", izinli)
    _tasi(yer, kaynak)
    _dogrula(m, kaynak, "geri alınan kaynak", izinli)


@dataclass(frozen=True)
class Artik:
    """Kopyasız karantina kaydı: taşımadan önce diske yazılır, geri alma yalnız buna bakar."""

    kaynak: str  # eski yer
    yer: str  # karantinadaki yeni yer; adı kaynakla aynı
    zaman: str
    tek_dosya: bool
    boyut: int
    agac_sha256: str
    dosyalar: tuple[Dosya, ...]
    bos_klasorler: tuple[str, ...]
    baglantilar: tuple[str, ...]
    bicim: int = BICIM


def _artik_agaci(yol: Path) -> Agac:
    """`agac`; tek dosyada o dosyanın kendisi."""
    if not os.path.isfile(_uzun(yol)):
        return agac(yol)
    try:
        sha, boyut = _sha256(_uzun(yol))
    except OSError:
        return Agac((), (), (), (yol.name,))
    return Agac((Dosya(yol.name, boyut, sha),), (), (), ())


def _artik_dogrula(k: Artik, yol: Path, ad: str, izinli: frozenset[str]) -> None:
    if not (os.path.isfile if k.tek_dosya else os.path.isdir)(_uzun(yol)):
        raise YhHata(f"{ad} yok ya da türü değişmiş: {yol}")
    a = _artik_agaci(yol)
    _kapi(yol / y for y in a.baglantilar if y not in izinli)
    if a.okunamayan or a.sha256 != k.agac_sha256 or a.baglantilar != k.baglantilar:
        raise YhHata(f"{ad} manifestle uyuşmuyor: {yol}")


def artik_karantinaya_al(yol: Path, karantina_kok: Path, zaman: str = "", baglanti_onayi: bool = False) -> Path:
    """Klasörü ya da tek dosyayı kopyalamadan `karantina_kok/<ad>-<zaman>/<ad>` yapar; kayıt yolunu döndürür.

    Kayıt (`<ad>-<zaman>.json`) taşımadan önce yazılır: iş yarıda kesilse de eski yer bellidir. Silme yok, aynı disk
    şart. Sürücü kökü, okunamayan yol, iç içe karantina ve onaysız bağlantı işi durdurur.
    """
    kaynak, kok = Path(os.path.abspath(yol)), Path(os.path.abspath(karantina_kok))
    zaman = zaman or datetime.now().astimezone().isoformat(timespec="seconds")
    ad = f"{kaynak.name}-" + re.sub(r"\D", "", zaman[:19])
    kayit, yer = kok / f"{ad}.json", kok / ad / kaynak.name
    _kapi(_zincir(kaynak, yer))
    if kaynak.parent == kaynak:
        raise YhHata(f"sürücü kökü karantinaya alınamaz: {kaynak}")
    tek = os.path.isfile(_uzun(kaynak))
    if not tek and not os.path.isdir(_uzun(kaynak)):
        raise YhHata(f"kaynak yok: {kaynak}")
    gercek, varis = kaynak.resolve(), kok.resolve()
    if varis.is_relative_to(gercek) or gercek.is_relative_to(varis):
        raise YhHata(f"karantina kaynakla iç içe olamaz: {kok}")
    if os.path.lexists(_uzun(kok / ad)) or os.path.lexists(_uzun(kayit)):
        raise YhHata(f"karantina yeri dolu: {kok / ad}")
    a = _artik_agaci(kaynak)
    if not baglanti_onayi:
        _kapi(kaynak / y for y in a.baglantilar)
    if a.okunamayan:
        raise YhHata(f"okunamayan yol var, manifest eksik kalır: {kaynak} · {a.okunamayan[:5]}")
    k = Artik(
        str(kaynak), str(yer), zaman, tek, sum(d.boyut for d in a.dosyalar), a.sha256,
        a.dosyalar, a.bos_klasorler, a.baglantilar,
    )  # fmt: skip
    kok.mkdir(parents=True, exist_ok=True)
    with open(_uzun(kayit), "x", encoding="utf-8", newline="\n") as f:
        json.dump(asdict(k), f, ensure_ascii=False, indent=1)
        f.write("\n")
    try:
        _tasi(kaynak, yer, "kaynak yerinde duruyor")
    except YhHata:
        os.remove(_uzun(kayit))  # taşınmadı: bu çağrının yazdığı kayıt yanıltmasın
        raise
    _artik_dogrula(k, yer, "karantina", frozenset(k.baglantilar))
    return kayit


def artik_oku(kayit: Path) -> Artik:
    try:
        ham: dict[str, Any] = json.loads(kayit.read_text(encoding="utf-8"))
        if ham.get("bicim") != BICIM:
            raise YhHata(f"karantina kaydı biçimi tanınmıyor: {kayit}")
        ham["dosyalar"] = tuple(Dosya(**d) for d in ham["dosyalar"])
        for alan in ("bos_klasorler", "baglantilar"):
            ham[alan] = tuple(ham[alan])
        return Artik(**ham)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise YhHata(f"karantina kaydı okunamadı: {kayit} ({e})") from None


def artik_geri_al(kayit: Path) -> Path:
    """Kayıttaki öğeyi doğrulayıp eski yerine döndürür. Eski yer doluysa ya da içerik değişmişse `YhHata`.

    Kayıt silinmez. Karantinaya onayla taşınmış bağlantılar kayıtta yazılıdır, onlar için yeniden onay istenmez.
    """
    k = artik_oku(kayit)
    yer, kaynak = Path(k.yer), Path(k.kaynak)
    _kapi(_zincir(yer, kaynak))
    if os.path.lexists(_uzun(kaynak)):
        raise YhHata(f"eski yer dolu: {kaynak}")
    _artik_dogrula(k, yer, "karantina", frozenset(k.baglantilar))
    _tasi(yer, kaynak, "öğe karantinada duruyor")
    _artik_dogrula(k, kaynak, "geri alınan kaynak", frozenset(k.baglantilar))
    return kaynak
