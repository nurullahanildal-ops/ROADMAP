"""Toplama uygula, ölü kod silme (MOT-BAS-34b, F-0027): onaylı grup (dosya) başına tek commit, mesajda geri alma yolu.

Kalem = bir dosyanın ölü kod bulguları (`toplama_olu.kalemler`). Silinebilen bulgular:
- knip "kullanılmayan dosya": dosya bütün silinir (`git rm`);
- Python'da vulture "kullanılmayan işlev / sınıf / yöntem": tanım (dekoratörüyle) satır aralığı silinir;
- Python'da "kullanılmayan içe aktarma": ad içe aktarmadan çıkar, ad kalmazsa satır silinir.
Öteki bulgular (değişken, öznitelik, erişilemeyen kod, bağımlılık, dışa aktarım) kişide kalır: dokunulmaz, nedende sayılır.

Silme sonrası Python dosyası ayrıştırılamazsa adım atlanır, dosya eski hâline döner. Commit mesajında `yh-olu: <kalem>`
izi ve `git revert` yolu durur; testler `toplama_uygula.uygula` içinde koşar: kırmızıysa commit `reset --keep` ile geri alınır.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from .ayar import Ayar

DOSYA_TUR = "kullanılmayan dosya"
TANIM_TUR = frozenset({"kullanılmayan işlev", "kullanılmayan sınıf", "kullanılmayan yöntem"})
ICE_TUR = "kullanılmayan içe aktarma"
IZ = "yh-olu"


def _ad_kok(ad: str) -> str:
    """vulture içe aktarma adı `a.b` ya da `x as y` olabilir; eşleşme için bağlanan ad."""
    return ad.split(" as ")[-1].strip()


def _aralik(dugum: ast.AST) -> tuple[int, int]:
    bas = int(getattr(dugum, "lineno", 0))
    for d in getattr(dugum, "decorator_list", []) or []:
        bas = min(bas, int(d.lineno))
    return bas, int(getattr(dugum, "end_lineno", bas) or bas)


def py_sil(kaynak: str, bulgular: list[dict[str, Any]]) -> tuple[str, list[str], list[str]]:
    """Python kaynağından silinebilen bulguları çıkarır. (yeni kaynak, silinen, kalan). Ayrıştırılamazsa kaynak aynen döner."""
    try:
        agac = ast.parse(kaynak)
    except SyntaxError:
        return kaynak, [], [f"{b['tur']} {b['ad']}" for b in bulgular]
    tanimlar: dict[tuple[int, str], ast.AST] = {}
    iceler: dict[int, ast.Import | ast.ImportFrom] = {}
    for d in ast.walk(agac):
        if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            tanimlar[(d.lineno, d.name)] = d
        elif isinstance(d, (ast.Import, ast.ImportFrom)):
            iceler[d.lineno] = d
    silinen: list[str] = []
    kalan: list[str] = []
    araliklar: list[tuple[int, int]] = []
    ice_cikar: dict[int, set[str]] = {}
    for b in bulgular:
        ad, satir, tur = str(b.get("ad", "")), int(b.get("satir") or 0), str(b.get("tur", ""))
        if tur in TANIM_TUR and (satir, ad) in tanimlar:
            araliklar.append(_aralik(tanimlar[(satir, ad)]))
            silinen.append(f"{tur} {ad} (satır {satir})")
        elif tur == ICE_TUR and satir in iceler:
            ice_cikar.setdefault(satir, set()).add(_ad_kok(ad))
        else:
            kalan.append(f"{tur} {ad}")
    satirlar = kaynak.splitlines(keepends=True)
    degis: dict[int, tuple[int, str | None]] = {}  # başlangıç satırı → (bitiş, yerine; None = sil)
    for no, adlar in ice_cikar.items():
        d = iceler[no]
        bagli = {a.name: (a.asname or a.name.split(".")[0]) for a in d.names}
        giden = {a for a in adlar if a in bagli.values() or a in bagli}
        kalan += [f"{ICE_TUR} {a}" for a in sorted(adlar - giden)]
        if not giden:
            continue  # vulture adı eşleşmedi: dokunma
        silinen += [f"{ICE_TUR} {a} (satır {no})" for a in sorted(giden)]
        kal = [a for a in d.names if a.name not in giden and bagli[a.name] not in giden]
        bas, son = d.lineno, int(d.end_lineno or d.lineno)
        if not kal:
            degis[bas] = (son, None)
        else:
            girinti = satirlar[bas - 1][: len(satirlar[bas - 1]) - len(satirlar[bas - 1].lstrip())]
            yeni = type(d)(**{**{f: getattr(d, f) for f in d._fields}, "names": kal})
            sonu = "\r\n" if satirlar[son - 1].endswith("\r\n") else "\n"
            degis[bas] = (son, girinti + ast.unparse(yeni) + sonu)
    for bas, son in sorted(araliklar):
        if any(ub <= bas and son <= us for ub, (us, y) in degis.items() if y is None):
            continue  # üst tanımla birlikte zaten siliniyor
        for ib in [ib for ib, (is_, _) in degis.items() if bas <= ib and is_ <= son]:
            del degis[ib]
        degis[bas] = (son, None)
    for bas in sorted(degis, reverse=True):
        son, yerine = degis[bas]
        satirlar[bas - 1 : son] = [] if yerine is None else [yerine]
    return "".join(satirlar), silinen, kalan


def sil(ayar: Ayar, k: dict[str, Any], damga: str) -> dict[str, Any]:
    """Bir ölü kod kalemini uygular: silinebilen bulgular gider, tek commit. Dönüş: `toplama_uygula._sonuc` biçimi."""
    from . import toplama_uygula as u

    kok = ayar.kok
    a = k.get("ayrinti") or {}
    goreli = str(a.get("dosya") or k.get("ad") or "")
    yol = kok / goreli
    if not goreli or not yol.is_file():
        return u._sonuc("zaten", "dosya yok")
    if not u._c(kok, "ls-files", "--", goreli):
        return u._sonuc("atlandi", "dosya git'te izlenmiyor: commit'le geri alınamaz, kişiye")
    if u._kirli(ayar):
        return u._sonuc("atlandi", "ana ağaçta commit'siz iş var; önce onu taşı")
    bulgular = [b for b in a.get("bulgular") or [] if isinstance(b, dict)]
    if int(a.get("sayi") or 0) > len(bulgular):
        return u._sonuc("atlandi", "bulgu listesi kesik; kişiye")
    onceki = u._sha(kok, "HEAD")
    if not onceki:
        return u._sonuc("atlandi", "depoda commit yok")
    ham = yol.read_bytes()
    kalan: list[str] = []
    if any(b.get("tur") == DOSYA_TUR for b in bulgular):
        silinen, yeni = ["dosyanın tamamı (kullanılmayan dosya)"], None
    elif yol.suffix == ".py":
        try:
            kaynak = ham.decode("utf-8")
        except UnicodeDecodeError:
            return u._sonuc("atlandi", "dosya UTF-8 değil; kişiye")
        metin, silinen, kalan = py_sil(kaynak, bulgular)
        if not silinen:
            return u._sonuc("atlandi", "otomatik silinebilen bulgu yok; kişiye: " + ", ".join(kalan[:5]))
        try:
            ast.parse(metin)
        except SyntaxError as e:
            return u._sonuc("atlandi", f"silme sonrası dosya ayrıştırılamadı (satır {e.lineno}); kişiye")
        yeni = metin.encode("utf-8")
    else:
        return u._sonuc("atlandi", "bu dilde satır silme yok (yalnız Python ve kullanılmayan dosya); kişiye")

    def dosya_geri() -> None:
        Path(yol).parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(ham)

    if yeni is None:
        rc, _, err = u._g(kok, "rm", "-q", "--", goreli)
    else:
        yol.write_bytes(yeni)
        rc, _, err = u._g(kok, "add", "--", goreli)
    if rc != 0:
        u._g(kok, "reset", "-q", "--", goreli)
        dosya_geri()
        return u._sonuc("atlandi", u._hata(err))
    kimlik = str(k.get("id", ""))
    mesaj = (
        f"yh topla: ölü kod silindi: {goreli} ({len(silinen)} bulgu)\n\n"
        + "".join(f"- {s}\n" for s in silinen)
        + (f"Dokunulmadı (kişide): {', '.join(kalan[:10])}\n" if kalan else "")
        + f"\nGeri: git revert $(git log -1 --format=%H --grep='{IZ}: {kimlik}')\n"
        + f"Arşiv: yh-arsiv/{damga}\n{IZ}: {kimlik}\n"
    )
    rc, _, err = u._g(kok, "commit", "-q", "--no-verify", "-m", mesaj, "--", goreli, ortam=u._kimlik(kok))
    if rc != 0:
        u._g(kok, "reset", "-q", "--", goreli)
        dosya_geri()
        return u._sonuc("atlandi", u._hata(err))
    sha = u._sha(kok, "HEAD")

    def geri() -> str:
        rc, _, err = u._g(kok, "reset", "-q", "--keep", onceki)
        return "" if rc == 0 else u._hata(err)

    ne = f"{len(silinen)} bulgu silindi" + (f", {len(kalan)} kişide" if kalan else "")
    return u._sonuc("yapildi", f"{ne} · commit {sha[:10]}", geri, f"git revert {sha}")
