"""P29: geri alınabilir eylem kaydı ve `yh geri-al`.

Her eylem `_durum/eylemler.jsonl`'a tek JSON satırı: `kimlik` (E-0001...), `zaman`, `tur`, `ayrinti` ve varsa `ters`
(eylemi geri alan komutların listesi). Geri alınamayan eylemde `ters` hiç yazılmaz.

- `ters` komutları yalnız izinli biçimlerdir: `git revert ...` ve `yh ...` (motorun kendi komutu, süreç içinde koşar).
  Geçmişi yeniden yazan ya da uzak dalı değiştiren komut (force push, `--mirror`, uzak dal silme, `reset --hard`, dal
  silme, `clean`, `rebase` ...) hiçbir koşulda kaydedilmez ve koşulmaz.
- Birleştirme (`tur = "birlestirme"`) tersiz kaydedilir; `yh geri-al` yalnız `git revert -m 1 <sha>` önerir, koşmaz.
- `yh geri-al`: seçilen eylemlerden birinin tersi yoksa hiçbir şey değişmez (önce hepsi denetlenir, sonra koşulur).
  Geri alma da kayda `geri_al` eylemi olarak yazılır; geri alınmış eylem bir daha seçilmez.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .hata import YhHata

if TYPE_CHECKING:
    from .ayar import Ayar

DOSYA = "eylemler.jsonl"
KILIT = ".eylem_kilit"
BIRLESTIRME = "birlestirme"
GERI_AL = "geri_al"
GIT_ZAMANI = 300

# git alt komutu başına yasak bayraklar; `push` ve aşağıdaki alt komutlar hiç izinli değil
YASAK_ALT_KOMUT = frozenset({"push", "reset", "clean", "rebase", "filter-branch", "filter-repo", "update-ref", "gc",
                             "prune", "reflog", "stash", "checkout", "switch", "branch", "tag", "remote", "rm"})
YASAK_BAYRAK = ("--force", "-f", "--force-with-lease", "--force-if-includes", "--mirror", "--delete", "-d", "-D",
                "--hard", "--prune")

GENEL_DEGERLI = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace"})

# komut, çalışma dizini -> (dönüş kodu, çıktı)
Kosucu = Callable[[list[str], Path], tuple[int, str]]


def dosya(ayar: Ayar) -> Path:
    return ayar.durum_dizini / DOSYA


def oku(ayar: Ayar) -> list[dict[str, Any]]:
    """Kayıtlar, eskiden yeniye. Bozuk satır atlanır."""
    try:
        metin = dosya(ayar).read_text(encoding="utf-8")
    except OSError:
        return []
    sonuc = []
    for satir in metin.splitlines():
        try:
            k = json.loads(satir)
        except ValueError:
            continue
        if isinstance(k, dict) and isinstance(k.get("kimlik"), str):
            sonuc.append(k)
    return sonuc


def yasak_nedeni(argv: list[str]) -> str | None:
    """`ters` komutu izinli değilse nedeni. İzinli: `git revert ...` (yasak bayraksız) ve `yh ...`."""
    if not argv or not all(isinstance(a, str) for a in argv):
        return "boş ya da bozuk komut"
    if argv[0] == "yh":
        return None if len(argv) > 1 and argv[1] not in ("push", "geri-al") else "yh push / geri-al ters olamaz"
    if argv[0] != "git":
        return f"yalnız git revert ve yh komutu izinli ({argv[0]})"
    alt, atla = "", False
    for a in argv[1:]:  # genel seçenekler (`-C yol`, `-c ad=değer`) alt komut sanılmasın
        if atla:
            atla = False
        elif a in GENEL_DEGERLI:
            atla = True
        elif not a.startswith("-"):
            alt = a
            break
    if alt in YASAK_ALT_KOMUT:
        return f"git {alt} geri almada kullanılmaz (geçmişi ya da uzak dalı değiştirir)"
    if alt != "revert":
        return f"yalnız git revert izinli (git {alt or '?'})"
    for a in argv[1:]:
        if a in YASAK_BAYRAK or a.startswith(("--force", "--mirror", "+")):
            return f"yasak bayrak: {a}"
    return None


def kaydet(ayar: Ayar, tur: str, ayrinti: dict[str, Any], ters: list[list[str]] | None = None) -> dict[str, Any]:
    """Eylemi kaydeder, kaydı döner. `ters` yoksa ya da boşsa eylem geri alınamaz (alan yazılmaz)."""
    from .olay import Kilit

    if not tur.strip():
        raise YhHata("eylem: tür boş")
    if ters and tur == BIRLESTIRME:
        raise YhHata("eylem: birleştirmenin tersi kaydedilmez; geri alma yalnız git revert -m 1 önerisidir")
    for argv in ters or []:
        if neden := yasak_nedeni(list(argv)):
            raise YhHata(f"eylem: ters komut reddedildi: {neden}")
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    with Kilit(ayar.durum_dizini, ad=KILIT):
        n = len(oku(ayar))
        kayit: dict[str, Any] = {"kimlik": f"E-{n + 1:04d}", "zaman": datetime.now().isoformat(timespec="seconds"),
                                 "tur": tur, "ayrinti": ayrinti}
        if ters:
            kayit["ters"] = [list(a) for a in ters]
        with dosya(ayar).open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit


def _geri_alinanlar(kayitlar: list[dict[str, Any]]) -> set[str]:
    return {str(k.get("ayrinti", {}).get("hedef")) for k in kayitlar if k.get("tur") == GERI_AL}


def _git_kos(argv: list[str], cwd: Path) -> tuple[int, str]:
    try:
        r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=GIT_ZAMANI)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def _yh_kos(ayar: Ayar) -> Kosucu:
    def kos(argv: list[str], cwd: Path) -> tuple[int, str]:
        from . import cli

        try:
            return cli.calistir(["--kok", str(ayar.kok), *argv[1:]]), ""
        except YhHata as e:
            return 1, str(e)

    return kos


def secilenler(ayar: Ayar, son: int = 1, kimlik: str | None = None) -> list[dict[str, Any]]:
    """Geri alınacak eylemler, yeniden eskiye. Geri alma kayıtları ve geri alınmışlar seçilmez."""
    kayitlar = oku(ayar)
    alinan = _geri_alinanlar(kayitlar)
    adaylar = [k for k in kayitlar if k.get("tur") != GERI_AL and k["kimlik"] not in alinan]
    if kimlik:
        secim = [k for k in adaylar if k["kimlik"] == kimlik]
        if not secim:
            neden = "zaten geri alındı" if kimlik in alinan else "bulunamadı"
            raise YhHata(f"geri-al: {kimlik} {neden}")
        return secim
    if son < 1:
        raise YhHata("geri-al: --son en az 1")
    return list(reversed(adaylar[-son:])) if adaylar else []


def _satir(k: dict[str, Any]) -> str:
    a = k.get("ayrinti") or {}
    ozet = a.get("ozet") or a.get("madde") or a.get("dal") or ""
    return f"{k['kimlik']} {k['tur']}" + (f" ({ozet})" if ozet else "")


def geri_al(ayar: Ayar, son: int = 1, kimlik: str | None = None, git: Kosucu = _git_kos) -> tuple[int, str]:
    """Seçilen eylemleri yeniden eskiye geri alır. Tersi olmayan varsa hiçbir şey değişmez (dönüş 1)."""
    secim = secilenler(ayar, son, kimlik)
    if not secim:
        return 0, "geri-al: geri alınacak eylem yok"
    engel = []
    for k in secim:
        if not k.get("ters"):
            if k.get("tur") == BIRLESTIRME:
                oneri = (k.get("ayrinti") or {}).get("oneri") or "git revert -m 1 <birleştirme sha>"
                engel.append(f"{_satir(k)}: birleştirme geri alınmaz; öneri (elle): {oneri}")
            else:
                engel.append(f"{_satir(k)}: tersi yok, geri alınamaz")
            continue
        for argv in k["ters"]:
            if neden := yasak_nedeni(argv if isinstance(argv, list) else []):
                engel.append(f"{_satir(k)}: ters komut reddedildi: {neden}")
    if engel:
        return 1, "geri-al: hiçbir şey değişmedi\n" + "\n".join(engel)
    yh = _yh_kos(ayar)
    satirlar = []
    for k in secim:
        for argv in k["ters"]:
            rc, cikti = (yh if argv[0] == "yh" else git)(list(argv), ayar.kod_kok)
            if rc != 0:
                if argv[:2] == ["git", "revert"]:
                    git(["git", "revert", "--abort"], ayar.kod_kok)  # yarım revert ağaçta kalmasın
                satirlar.append(f"{_satir(k)}: geri alınamadı ({' '.join(argv)}): {cikti[-300:]}")
                return 1, "\n".join(satirlar)
        kaydet(ayar, GERI_AL, {"hedef": k["kimlik"], "ozet": _satir(k)})
        satirlar.append(f"{_satir(k)}: geri alındı")
    return 0, "\n".join(satirlar)


def liste(ayar: Ayar, n: int = 10) -> str:
    kayitlar = oku(ayar)
    alinan = _geri_alinanlar(kayitlar)
    satirlar = []
    for k in kayitlar[-n:]:
        durum = "geri alındı" if k["kimlik"] in alinan else ("ters var" if k.get("ters") else "ters yok")
        satirlar.append(f"{k['zaman']} {_satir(k)} · {durum}")
    return "\n".join(satirlar) or "eylem kaydı yok"
