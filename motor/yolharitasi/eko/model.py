"""EKO-VRZ-3a: model tarayıcı; bu makinedeki LM Studio, Ollama ve ayardaki klasörlerde duran modelleri salt okur.

Kayıt: ad, sürüm, sha256, boyut, makine, çalıştırıcı, yol. Özet yalnız dosya değişince (boyut ya da değişim zamanı)
yeniden hesaplanır; `onceki` kayıtlar verilir. Ollama özeti kendi manifestinden gelir, sunucu gerekmez.

İsteğe bağlıdır (K-0403): araç ya da klasör yoksa o kaynak boş döner, hata olmaz. Kişisel yol sabiti yok; ek klasörler:

    [eko]
    model_klasorleri = ["<klasör>", { yol = "<klasör>", calistirici = "ComfyUI" }]

EKO-VRZ-3b: katalog `yol-haritasi/eko/modeller.toml` (bütün makineler; tam yol yazılmaz, yalnız dosya adı). Tam yol ve
değişim zamanı yalnız bu makinenin git'e girmeyen önbelleğinde durur. `kataloga_yaz` yeniler, `yineleme_raporu`
aynı özetli dosyaları gösterir, `sorgu` indirmeden önce modelin zaten bulunup bulunmadığını söyler.

EKO-VRZ-10: `yh eko model yenile` kataloğu yeniler, `yh eko model sorgu <ad|sha256>` indirmeden önce sorar.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tomllib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .. import ekip
from ..ayar import Ayar
from ..hata import YhHata
from . import katalog, sema

UZANTILAR = frozenset({".gguf", ".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".onnx"})
LMS = "LM Studio"
OLLAMA = "Ollama"
OLLAMA_KATMAN = "application/vnd.ollama.image.model"
ZAMAN_ASIMI = 60.0
KATALOG = ("eko", "modeller.toml")  # harita dizinine göre
ONBELLEK = (".yolharitasi", "model_onbellek.json")  # proje köküne göre, git'e girmez
_ALANLAR = ("ad", "surum", "sha256", "boyut", "makine", "calistirici", "dosya")


@dataclass(frozen=True)
class Model:
    ad: str
    surum: str
    sha256: str
    boyut: int
    makine: str
    calistirici: str
    yol: str
    degisim: int = 0  # mtime_ns; özetin yeniden hesaplanıp hesaplanmayacağını belirler


@dataclass(frozen=True)
class Tarama:
    modeller: tuple[Model, ...] = ()
    hatalar: tuple[str, ...] = ()


def lms_listesi() -> str | None:
    """`lms ls --json` çıktısı; `lms` kurulu değilse None."""
    arac = shutil.which("lms")
    if arac is None:
        return None
    c = subprocess.run(
        [arac, "ls", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=ZAMAN_ASIMI
    )
    if c.returncode != 0:
        raise OSError(f"çıkış {c.returncode}")
    return c.stdout


def _lms_koku(ev: Path) -> Path:
    """LM Studio indirme klasörü: kendi ayarındaki `downloadsFolder`, yoksa varsayılanı."""
    try:
        veri = json.loads((ev / ".lmstudio" / "settings.json").read_text(encoding="utf-8-sig"))
        klasor = veri.get("downloadsFolder")
    except (OSError, ValueError, AttributeError):
        klasor = None
    return Path(klasor) if isinstance(klasor, str) and klasor else ev / ".lmstudio" / "models"


def _dosyalar(kok: Path) -> Iterator[Path]:
    for klasor, altlar, adlar in os.walk(kok):
        altlar.sort()
        for ad in sorted(adlar):
            if Path(ad).suffix.lower() in UZANTILAR:
                yield Path(klasor, ad)


def _ozet(yol: Path) -> str:
    with yol.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class _Toplayici:
    def __init__(self, makine: str, onceki: Iterable[Model]) -> None:
        self.makine = makine
        self.onceki = {m.yol: m for m in onceki if m.makine == makine}
        self.modeller: dict[str, Model] = {}  # yol -> kayıt; aynı dosyayı ilk gören kaynak kazanır
        self.hatalar: list[str] = []

    def dosya(self, yol: Path, ad: str, surum: str, calistirici: str, ozet: str = "") -> None:
        try:
            tam = yol.resolve()
            anahtar = str(tam)
            if anahtar in self.modeller:
                return
            s = tam.stat()
            eski = self.onceki.get(anahtar)
            if not ozet and eski and (eski.boyut, eski.degisim) == (s.st_size, s.st_mtime_ns):
                ozet = eski.sha256
            ozet = ozet or _ozet(tam)
        except OSError as e:
            self.hatalar.append(f"{yol}: okunamadı ({type(e).__name__})")
            return
        self.modeller[anahtar] = Model(
            ad, surum, ozet, s.st_size, self.makine, calistirici, anahtar, s.st_mtime_ns
        )


def _lms(t: _Toplayici, ev: Path, listele: Callable[[], str | None]) -> None:
    try:
        metin = listele()
        if metin is None:
            return
        girdiler = json.loads(metin)
        if not isinstance(girdiler, list):
            raise ValueError
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        t.hatalar.append(f"{LMS}: liste alınamadı ({type(e).__name__})")
        return
    kok = _lms_koku(ev)
    for g in girdiler:
        if not isinstance(g, dict) or not isinstance(g.get("path"), str):
            continue
        yol = kok / g["path"]
        if not yol.exists():  # LM Studio'yla gelen gömülü modeller indirme klasöründe durmaz
            yol = ev / ".lmstudio" / ".internal" / "bundled-models" / g["path"]
        nicem = g.get("quantization")
        surum = str(nicem.get("name", "")) if isinstance(nicem, dict) else ""
        ad = str(g.get("modelKey") or g["path"])
        dosyalar = [yol] if yol.is_file() else list(_dosyalar(yol))
        if not dosyalar:
            t.hatalar.append(f"{LMS}: {ad} dosyası bulunamadı")
        for d in dosyalar:
            t.dosya(d, ad, surum, LMS)


def _ollama(t: _Toplayici, kok: Path) -> None:
    manifestler = kok / "manifests"
    for yol in sorted(manifestler.rglob("*")):
        if not yol.is_file():
            continue
        parca = yol.relative_to(manifestler).parts  # <kayıt>/<alan>/<ad>/<etiket>
        try:
            katmanlar = json.loads(yol.read_text(encoding="utf-8"))["layers"]
            ozetler = [str(k["digest"]) for k in katmanlar if k.get("mediaType") == OLLAMA_KATMAN]
        except (OSError, ValueError, LookupError, TypeError, AttributeError):
            t.hatalar.append(f"{OLLAMA}: manifest anlaşılmadı: {yol.name}")
            continue
        alan = parca[1:-1]
        ad = "/".join(alan[1:] if alan[:1] == ("library",) else alan)
        for ozet in ozetler:
            t.dosya(kok / "blobs" / ozet.replace(":", "-"), ad, parca[-1], OLLAMA, ozet.removeprefix("sha256:"))


def _klasorler(t: _Toplayici, ayar: Ayar) -> None:
    eko = ayar.ham.get("eko", {})
    liste = eko.get("model_klasorleri", []) if isinstance(eko, dict) else []
    if not isinstance(liste, list):
        t.hatalar.append("[eko] model_klasorleri liste olmalı")
        return
    for g in liste:
        ham, calistirici = (g.get("yol"), g.get("calistirici")) if isinstance(g, dict) else (g, None)
        if not isinstance(ham, str) or not ham.strip():
            t.hatalar.append("[eko] model_klasorleri: yolu olmayan girdi")
            continue
        kok = ayar.kok / Path(ham).expanduser()  # göreli yol proje köküne göre
        for d in _dosyalar(kok):  # klasör bu makinede yoksa boş
            t.dosya(d, d.stem, "", str(calistirici or kok.name))


def tara(
    ayar: Ayar,
    onceki: Iterable[Model] = (),
    makine: str = "",
    ev: Path | None = None,
    listele: Callable[[], str | None] = lms_listesi,
    ortam: Any = None,
) -> Tarama:
    """Bu makinedeki modeller. `onceki`: son kayıtlar (değişmeyen dosyanın özeti yeniden hesaplanmaz)."""
    ev = ev or Path.home()
    ortam = os.environ if ortam is None else ortam
    t = _Toplayici(makine or ekip.makine_adi(ayar.kok), onceki)
    _lms(t, ev, listele)
    _ollama(t, Path(ortam.get("OLLAMA_MODELS") or ev / ".ollama" / "models"))
    _klasorler(t, ayar)
    return Tarama(tuple(t.modeller.values()), tuple(t.hatalar))


def katalog_yolu(ayar: Ayar) -> Path:
    return ayar.harita.joinpath(*KATALOG)


def katalog_oku(yol: Path) -> tuple[Model, ...]:
    """Katalogdaki kayıtlar (`yol` alanında yalnız dosya adı). Dosya yoksa boş; bozuk dosya YhHata."""
    if not yol.is_file():
        return ()
    try:
        belge = tomllib.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise YhHata(f"model kataloğu okunamadı: {yol.name} ({type(e).__name__})") from e
    hatalar = sema.dogrula(belge)
    if hatalar:
        raise YhHata(f"model kataloğu geçersiz: {yol.name}: " + "; ".join(hatalar[:3]))
    return tuple(
        Model(
            k["ad"], k.get("surum", ""), k.get("sha256", ""), k.get("boyut", 0), k.get("makine", ""),
            k.get("calistirici", ""), k.get("dosya", ""),
        )
        for k in belge.get("model", [])
    )


def _kayit(m: Model) -> dict[str, Any]:
    """Katalog kaydı: tam yol atılır, adda şemanın yasakladığı karakterler `-` olur."""
    return {
        "ad": re.sub(r'[\\/:*?"<>|]+', "-", m.ad).strip() or "adsiz",
        "surum": m.surum,
        "sha256": m.sha256,
        "boyut": m.boyut,
        "makine": m.makine,
        "calistirici": m.calistirici,
        "dosya": Path(m.yol).name,
    }


def _sira(k: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(k[a]) for a in ("makine", "calistirici", "ad", "dosya", "sha256"))


def katalog_yaz(yol: Path, tarama: Tarama, makine: str) -> list[str]:
    """`makine` kayıtlarını taramayla değiştirir, öteki makinelerinkine dokunmaz; dönen: yazılamayan kayıt hataları.

    Tarama hatalıysa (bir kaynak okunamadıysa) görülmeyen eski kayıtlar silinmez.
    """
    eski = [_kayit(m) for m in katalog_oku(yol)]
    yeni = [_kayit(m) for m in tarama.modeller]
    gorulen = {(k["calistirici"], k["dosya"]) for k in yeni}
    kayitlar = [
        k
        for k in eski
        if k["makine"] != makine or (tarama.hatalar and (k["calistirici"], k["dosya"]) not in gorulen)
    ]
    hatalar: list[str] = []
    for k in yeni:
        sorun = sema.kayit_dogrula("model", k)
        if sorun:
            hatalar.append(f"{k['ad']}: " + "; ".join(sorun))
        else:
            kayitlar.append(k)
    satirlar = ["# Model kataloğu (motor yazar; elle düzenleme). Tam yol kayda girmez.", f"bicim = {sema.BICIM}"]
    for k in sorted(kayitlar, key=_sira):
        satirlar += ["", "[[model]]"]
        satirlar += [
            f"{a} = {k[a] if a == 'boyut' else katalog._toml_metin(k[a])}" for a in _ALANLAR if k[a] != ""
        ]
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(("\n".join(satirlar) + "\n").encode("utf-8"))
    return hatalar


def _onbellek_oku(yol: Path) -> list[Model]:
    try:
        return [Model(**k) for k in json.loads(yol.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        return []  # yoksa ya da bozuksa özetler yeniden hesaplanır


def kataloga_yaz(ayar: Ayar, makine: str = "", **ek: Any) -> Tarama:
    """Bu makineyi tarar, önbelleği ve kataloğu yeniler. `ek` doğrudan `tara`ya gider."""
    makine = makine or ekip.makine_adi(ayar.kok)
    onbellek = ayar.kok.joinpath(*ONBELLEK)
    t = tara(ayar, onceki=_onbellek_oku(onbellek), makine=makine, **ek)
    hatalar = katalog_yaz(katalog_yolu(ayar), t, makine)
    onbellek.parent.mkdir(parents=True, exist_ok=True)
    onbellek.write_bytes(json.dumps([asdict(m) for m in t.modeller]).encode("utf-8"))
    return Tarama(t.modeller, (*t.hatalar, *hatalar))


def yinelenenler(modeller: Iterable[Model]) -> tuple[tuple[Model, ...], ...]:
    """Aynı sha256'ya sahip birden çok kayıt; en çok yer tutan önce."""
    gruplar: dict[str, list[Model]] = {}
    for m in modeller:
        if m.sha256:
            gruplar.setdefault(m.sha256, []).append(m)
    cok = (tuple(g) for g in gruplar.values() if len(g) > 1)
    return tuple(sorted(cok, key=lambda g: (-g[0].boyut * (len(g) - 1), g[0].sha256)))


def yineleme_raporu(modeller: Iterable[Model]) -> str:
    """Düz metin rapor. Boşa yer yalnız aynı makinedeki kopyalardan sayılır; hiçbir dosya silinmez."""
    gruplar = yinelenenler(modeller)
    if not gruplar:
        return "Yinelenen model yok."
    satirlar: list[str] = []
    bosa = 0
    for g in gruplar:
        bosa += g[0].boyut * (len(g) - len({m.makine for m in g}))
        satirlar.append(f"{g[0].ad} · {g[0].boyut / 1e9:.2f} GB · sha256 {g[0].sha256[:12]}")
        satirlar += [f"  - {m.makine} · {m.calistirici} · {m.yol}" for m in g]
    satirlar.append(f"{len(gruplar)} model birden çok yerde; aynı bilgisayardaki fazla kopyalar: {bosa / 1e9:.2f} GB")
    return "\n".join(satirlar)


def _sade(metin: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", metin.casefold())


def sorgu_metni(modeller: Iterable[Model], aranan: str) -> tuple[Model, ...]:
    """Komut girdisi: 64 onaltılık hane (ya da `sha256:`) özet, ötesi ad sayılır."""
    metin = aranan.strip()
    if metin.casefold().startswith("sha256:") or re.fullmatch(r"[0-9a-fA-F]{64}", metin):
        return sorgu(modeller, sha256=metin)
    return sorgu(modeller, ad=metin)


def sorgu(modeller: Iterable[Model], ad: str = "", sha256: str = "") -> tuple[Model, ...]:
    """İndirmeden önce: bu model zaten var mı? Özet tam, ad (ya da dosya adı) ayraç ve harf duyarsız parça eşleşir."""
    ozet = sha256.strip().casefold().removeprefix("sha256:")
    aranan = _sade(ad)
    return tuple(
        m
        for m in modeller
        if (ozet and m.sha256 == ozet) or (aranan and (aranan in _sade(m.ad) or aranan in _sade(Path(m.yol).name)))
    )
