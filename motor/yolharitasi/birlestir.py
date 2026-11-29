"""MOT-HRT-33c (F-0026): gece dalını ana dala birleştir.

Sınama dokunmaz: `git merge-tree --write-tree` birleşmiş ağacı yalnız nesne deposunda kurar; iş ağacı, index, dal
değişmez. Çakışma varsa hiçbir şey yazılmaz, çakışan dosyalar ve ne yapılacağı Türkçe anlatılır.
Uygulama: önce arşiv etiketi (`yh/arsiv/…`, gece dalının ucu kalır), sonra iki ebeveynli birleştirme commit'i
(`merge --no-ff` ile aynı sonuç), sonra ana dal ileri alınır. Ana dal açıksa `merge --ff-only` (iş ağacını güvenle
günceller, yerel değişiklik çakışırsa git reddeder); değilse `update-ref` eski değer denetimiyle. Bir adım tutmazsa
etiket silinir: depo eski hâline döner. Push yok, force yok.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field

from .ayar import Ayar
from .hata import YhHata

GECE_DALI = "yh/gece-"
ARSIV = "yh/arsiv/"


def _g(ayar: Ayar, *a: str) -> tuple[int, str, str]:
    try:
        r = subprocess.run(
            ["git", *a], cwd=ayar.kok, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60
        )
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def _var(ayar: Ayar, ref: str) -> bool:
    return _g(ayar, "rev-parse", "--verify", "--quiet", ref)[0] == 0


def _sha(ayar: Ayar, ref: str) -> str:
    rc, c, _ = _g(ayar, "rev-parse", "--verify", "--quiet", ref)
    return c if rc == 0 else ""


def ana_dal(ayar: Ayar) -> str:
    """Hedef dal: `[kos] ana_dal` ayarı, yoksa `main`, yoksa `master`; hiçbiri yoksa boş."""
    ad = str(ayar.ham.get("kos", {}).get("ana_dal") or "")
    for d in [ad] if ad else ["main", "master"]:
        if _var(ayar, f"refs/heads/{d}"):
            return d
    return ""


def gece_dallari(ayar: Ayar) -> list[str]:
    rc, c, _ = _g(ayar, "for-each-ref", "--format=%(refname:short)", f"refs/heads/{GECE_DALI}*")
    return sorted(c.splitlines()) if rc == 0 and c else []


def birlesmemis(ayar: Ayar, hedef: str = "") -> list[str]:
    """Ana dalda olmayan commit'i kalan gece dalları (MOT-HRT-33d push kapısı bunu sorar)."""
    hedef = hedef or ana_dal(ayar)
    if not hedef:
        return []
    return [d for d in gece_dallari(ayar) if _onde(ayar, hedef, d) > 0]


def _onde(ayar: Ayar, hedef: str, kaynak: str) -> int:
    rc, c, _ = _g(ayar, "rev-list", "--count", f"{hedef}..{kaynak}")
    return int(c) if rc == 0 and c.isdigit() else 0


def _su_an(ayar: Ayar) -> str:
    rc, c, _ = _g(ayar, "symbolic-ref", "--quiet", "--short", "HEAD")
    return c if rc == 0 else ""


@dataclass
class Durum:
    kaynak: str = ""
    hedef: str = ""
    onde: int = 0
    agac: str = ""
    cakisma: list[str] = field(default_factory=list)
    neden: str = ""  # boş değilse birleştirme kapalı

    @property
    def hazir(self) -> bool:
        return not self.neden and not self.cakisma and bool(self.agac)


def _kaynak_sec(ayar: Ayar, dal: str, hedef: str) -> tuple[str, str]:
    """(kaynak, kapalı nedeni). Verilmezse: şu anki dal gece dalıysa o, değilse ana dala katılmamış tek gece dalı."""
    if dal:
        return (dal, "") if _var(ayar, f"refs/heads/{dal}") else ("", f"dal yok: {dal}")
    su = _su_an(ayar)
    if su.startswith(GECE_DALI):
        return su, ""
    adaylar = birlesmemis(ayar, hedef)
    if not adaylar:
        return "", "birleştirilecek gece dalı yok"
    if len(adaylar) > 1:
        return "", f"birden çok gece dalı var ({', '.join(adaylar)}): --dal ile seç"
    return adaylar[0], ""


def sina(ayar: Ayar, dal: str = "") -> Durum:
    """Dokunmadan sınar: hiçbir dosya, index, dal ya da etiket yazılmaz."""
    from . import kos

    d = Durum()
    if shutil.which("git") is None:
        d.neden = "git bulunamadı"
        return d
    if _g(ayar, "rev-parse", "--git-dir")[0] != 0:
        d.neden = "bu klasör git deposu değil"
        return d
    if z := kos.baska_zincir(ayar):
        d.neden = f"koşu sürüyor, bitince dene ({z})"
        return d
    if _var(ayar, "MERGE_HEAD"):
        d.neden = "yarım kalmış bir birleştirme var: önce onu bitir ya da `git merge --abort`"
        return d
    d.hedef = ana_dal(ayar)
    if not d.hedef:
        d.neden = "ana dal bulunamadı (main / master yok; `[kos] ana_dal` ile ayarla)"
        return d
    d.kaynak, d.neden = _kaynak_sec(ayar, dal, d.hedef)
    if d.neden:
        return d
    if d.kaynak == d.hedef:
        d.neden = f"{d.kaynak} zaten ana dal"
        return d
    d.onde = _onde(ayar, d.hedef, d.kaynak)
    if d.onde == 0:
        d.neden = f"{d.kaynak} zaten {d.hedef} içinde: birleştirilecek commit yok"
        return d
    rc, c, e = _g(ayar, "merge-tree", "--write-tree", "--name-only", "--no-messages", d.hedef, d.kaynak)
    satir = c.splitlines()
    if rc == 0 and satir:
        d.agac = satir[0]
    elif rc == 1 and satir:
        d.cakisma = sorted({s for s in satir[1:] if s.strip()})
    else:
        d.neden = f"çakışma sınanamadı (git 2.38+ gerekir): {(e or c)[:200]}"
    return d


def _etiket_adi(ayar: Ayar, kaynak: str) -> str:
    taban = ARSIV + (kaynak[3:] if kaynak.startswith("yh/") else kaynak)
    ad, n = taban, 2
    while _var(ayar, f"refs/tags/{ad}"):
        ad, n = f"{taban}-{n}", n + 1
    return ad


def cakisma_metni(d: Durum) -> str:
    dosyalar = "\n".join(f"  - {y}" for y in d.cakisma)
    return (
        f"Birleştirilmedi: {d.kaynak} ile {d.hedef} şu dosyalarda çakışıyor:\n{dosyalar}\n"
        f"Hiçbir şeye dokunulmadı; dallar ve dosyalar olduğu gibi.\n"
        f"Ne yapmalı: bu dosyaları elle birleştir (`git switch {d.hedef}` + `git merge --no-ff {d.kaynak}`, "
        f'çakışmayı düzelt, commit et) ya da Claude\'a "{d.kaynak} dalını {d.hedef} ile birleştir" de.'
    )


def metin(d: Durum) -> str:
    """`yh birlestir` (öneri) çıktısı."""
    if d.neden:
        return f"Birleştirme kapalı: {d.neden}"
    if d.cakisma:
        return cakisma_metni(d)
    return (
        f"Hazır: {d.kaynak} -> {d.hedef}, {d.onde} commit; çakışma yok (sınandı, hiçbir şeye dokunulmadı).\n"
        f"Uygula: yh birlestir uygula{'' if d.kaynak.startswith(GECE_DALI) else f' --dal {d.kaynak}'}"
    )


def uygula(ayar: Ayar, dal: str = "") -> str:
    """Kişinin onayıyla birleştirir. Çakışma ya da kapalı neden: hiçbir şey yazılmaz, YhHata."""
    from . import olay

    d = sina(ayar, dal)
    if d.neden:
        raise YhHata(f"Birleştirme kapalı: {d.neden}")
    if d.cakisma:
        olay.yaz(ayar.durum_dizini, "birlestir_cakisma", kaynak=d.kaynak, hedef=d.hedef, dosyalar=d.cakisma[:20])
        raise YhHata(cakisma_metni(d))
    eski, uc = _sha(ayar, f"refs/heads/{d.hedef}"), _sha(ayar, f"refs/heads/{d.kaynak}")
    etiket = _etiket_adi(ayar, d.kaynak)
    rc, _, e = _g(ayar, "tag", etiket, uc)
    if rc != 0:
        raise YhHata(f"Birleştirilmedi: arşiv etiketi yazılamadı ({e[:200]}); hiçbir şey değişmedi")
    mesaj = f"yh birleştir: {d.kaynak} -> {d.hedef} ({d.onde} commit, arşiv: {etiket})"
    rc, yeni, e = _g(ayar, "commit-tree", d.agac, "-p", eski, "-p", uc, "-m", mesaj)
    su = _su_an(ayar)
    if rc == 0:
        if su == d.hedef:
            rc, _, e = _g(ayar, "merge", "--ff-only", "--quiet", yeni)
        else:
            rc, _, e = _g(ayar, "update-ref", "-m", mesaj, f"refs/heads/{d.hedef}", yeni, eski)
    if rc != 0:
        _g(ayar, "tag", "-d", etiket)  # geri al: depo eski hâline döner
        raise YhHata(f"Birleştirilmedi, geri alındı (etiket silindi, {d.hedef} yerinde): {e[:300]}")
    notlar = []
    if su == d.kaynak:
        agac_su = _sha(ayar, "HEAD^{tree}")
        if agac_su == d.agac:  # ağaçlar aynı: dosyaya dokunmadan ana dala geç
            rc, _, e = _g(ayar, "symbolic-ref", "HEAD", f"refs/heads/{d.hedef}")
        else:
            rc, _, e = _g(ayar, "switch", "--quiet", d.hedef)
        if rc != 0:
            notlar.append(f"{d.hedef} dalına geçilemedi (yerel değişiklik çakışıyor): commit et, sonra `git switch {d.hedef}`")
    if _su_an(ayar) != d.kaynak:
        rc, _, e = _g(ayar, "branch", "-d", d.kaynak)
        notlar.append(f"{d.kaynak} dalı silindi; ucu {etiket} etiketinde" if rc == 0 else f"{d.kaynak} dalı silinemedi")
    olay.yaz(ayar.durum_dizini, "birlestir", kaynak=d.kaynak, hedef=d.hedef, commit=yeni[:12], etiket=etiket, onde=d.onde)
    satirlar = [f"Birleştirildi: {d.kaynak} -> {d.hedef} ({d.onde} commit), birleştirme {yeni[:7]}, arşiv {etiket}"]
    satirlar += [f"- {n}" for n in notlar]
    satirlar.append("Push yapılmadı.")
    return "\n".join(satirlar)
