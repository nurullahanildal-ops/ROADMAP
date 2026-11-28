"""VS Code eklentisi `eklenti/yh-harita` → .vsix (zipfile) ve kişi onayıyla kurulum / kaldırma (MOT-HRT-3d)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import zipfile
from collections.abc import Callable
from pathlib import Path

from .hata import YhHata

KAYNAK = Path(__file__).resolve().parent.parent.parent / "eklenti" / "yh-harita"

_TIP = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/Content-Types">'
    '<Default Extension=".json" ContentType="application/json"/>'
    '<Default Extension=".js" ContentType="application/javascript"/>'
    '<Default Extension=".md" ContentType="text/markdown"/>'
    '<Default Extension=".html" ContentType="text/html"/>'
    '<Default Extension=".svg" ContentType="image/svg+xml"/>'
    '<Default Extension=".vsixmanifest" ContentType="text/xml"/></Types>\n'
)


def _bildirim(p: dict[str, object]) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">'
        f'<Metadata><Identity Language="en-US" Id="{p["name"]}" Version="{p["version"]}" Publisher="{p["publisher"]}"/>'
        f'<DisplayName>{p.get("displayName", p["name"])}</DisplayName>'
        '<Description xml:space="preserve">yh harita paneli</Description>'
        '</Metadata><Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>'
        '<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>'
        "</PackageManifest>\n"
    )


def kimlik(kaynak: Path = KAYNAK) -> str:
    p = json.loads((kaynak / "package.json").read_text(encoding="utf-8"))
    return f"{p['publisher']}.{p['name']}"


def _dosyalar(kaynak: Path) -> list[tuple[str, Path]]:
    """Pakete giren kaynak dosyaları (paket içi yol, dosya); extension.js'teki ozet() ile aynı sıra."""
    cikti = [("e/" + f.relative_to(kaynak).as_posix(), f) for f in kaynak.rglob("*") if f.is_file()]
    harita = kaynak.resolve().parent.parent / "harita"
    if harita.is_dir():
        cikti += [("h/" + f.relative_to(harita).as_posix(), f) for f in harita.rglob("*") if f.is_file()]
    return sorted(cikti, key=lambda x: x[0])


def ozet(kaynak: Path = KAYNAK) -> str:
    """Panel dosyalarının sha256 özeti (MOT-HRT-18): vsix içine yazılır, panel depoyla karşılaştırır."""
    h = hashlib.sha256()
    for ad, f in _dosyalar(kaynak):
        h.update(ad.encode("utf-8") + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def uret(hedef_dizin: Path, kaynak: Path = KAYNAK) -> Path:
    """`<ad>-<sürüm>.vsix` üretir; aynı girdiden aynı bayt (sabit zaman damgası)."""
    pj = kaynak / "package.json"
    if not pj.is_file():
        raise YhHata(f"eklenti kaynağı yok: {kaynak}")
    p = json.loads(pj.read_text(encoding="utf-8"))
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    yol = hedef_dizin / f"{p['name']}-{p['version']}.vsix"
    with zipfile.ZipFile(yol, "w", zipfile.ZIP_DEFLATED) as z:
        def ekle(ad: str, veri: bytes) -> None:
            zi = zipfile.ZipInfo(ad, (1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, veri)

        ekle("[Content_Types].xml", _TIP.encode("utf-8"))
        ekle("extension.vsixmanifest", _bildirim(p).encode("utf-8"))
        for f in sorted(x for x in kaynak.rglob("*") if x.is_file()):
            ekle("extension/" + f.relative_to(kaynak).as_posix(), f.read_bytes())
        # MOT-HRT-14: kurulu eklenti depo dışında (~/.vscode/extensions) durur; sayfa dosyaları pakete girer, motor yolu yazılır
        depo = kaynak.resolve().parent.parent
        harita = depo / "harita"
        if harita.is_dir():
            for f in sorted(x for x in harita.rglob("*") if x.is_file()):
                ekle("extension/harita/" + f.relative_to(harita).as_posix(), f.read_bytes())
        if (depo / "motor").is_dir():
            bilgi = {"motor": (depo / "motor").as_posix(), "depo": depo.as_posix(), "ozet": ozet(kaynak)}
            ekle("extension/kaynak.json", json.dumps(bilgi).encode("utf-8"))
    return yol


def _code() -> str:
    c = shutil.which("code")
    if not c:
        raise YhHata("`code` komutu bulunamadı (VS Code PATH'te değil)")
    return c


def _calistir(args: list[str]) -> int:
    return subprocess.run(args, check=False).returncode


def kur(vsix: Path, onay: bool, calis: Callable[[list[str]], int] = _calistir, code: str = "") -> str:
    """Onay yoksa yalnız komutu gösterir (kişiye sorulur); onayla `code --install-extension` çalışır."""
    komut = [code or _code(), "--install-extension", str(vsix), "--force"]
    if not onay:
        return "kurulum kişiye sorulur: yh kur --vsix --onay → " + " ".join(komut)
    if calis(komut) != 0:
        raise YhHata("code --install-extension başarısız")
    return "kuruldu: " + str(vsix)


def kaldir(kaynak: Path, onay: bool, calis: Callable[[list[str]], int] = _calistir, code: str = "") -> str:
    komut = [code or _code(), "--uninstall-extension", kimlik(kaynak)]
    if not onay:
        return "kaldırma kişiye sorulur: yh kur --vsix-kaldir --onay → " + " ".join(komut)
    if calis(komut) != 0:
        raise YhHata("code --uninstall-extension başarısız")
    return "kaldırıldı: " + kimlik(kaynak)
