"""EKO-VRZ-3a: model tarayıcı; bu makinedeki LM Studio, Ollama ve ayardaki klasörlerde duran modelleri salt okur.

Kayıt: ad, sürüm, sha256, boyut, makine, çalıştırıcı, yol. Özet yalnız dosya değişince (boyut ya da değişim zamanı)
yeniden hesaplanır; `onceki` kayıtlar verilir. Ollama özeti kendi manifestinden gelir, sunucu gerekmez.

İsteğe bağlıdır (K-0403): araç ya da klasör yoksa o kaynak boş döner, hata olmaz. Kişisel yol sabiti yok; ek klasörler:

    [eko]
    model_klasorleri = ["<klasör>", { yol = "<klasör>", calistirici = "ComfyUI" }]
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import ekip
from ..ayar import Ayar

UZANTILAR = frozenset({".gguf", ".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".onnx"})
LMS = "LM Studio"
OLLAMA = "Ollama"
OLLAMA_KATMAN = "application/vnd.ollama.image.model"
ZAMAN_ASIMI = 60.0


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
