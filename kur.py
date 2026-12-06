"""yh'yi repodan tek komutla kullanıcı düzeyine kur (proje bağımsız).

Repo sabit bir yere (varsayılan `~/.yol-haritasi`) indirilir ya da oradaysa güncellenir (`git pull --ff-only`),
sonra o kopyadaki `kur_kullanici.py` çalışır: komutlar, skill'ler ve kancalar o sabit yolu gösterir. Kişinin
klonladığı geçici klasör silinse de kurulum bozulmaz. Var olan dosyanın üstüne yazmaz (kur_kullanici.py kuralı).

Tek komut (repo açıldıktan sonra; <url> repo adresi):

    git clone <url> "$HOME/.yol-haritasi" && python3 "$HOME/.yol-haritasi/kur.py"

(Windows PowerShell: `;` ile ayır, `py -3` kullan.)

ya da bir klondan: `python3 kur.py` (Windows `py -3 kur.py`) (kaynak: klonun origin adresi; sabit yere klonlar).
Güncelleme: `python3 "$HOME/.yol-haritasi/kur.py" --guncelle` (Windows `py -3`) (eski dosyalar sorularak yenilenir).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

VARSAYILAN_HEDEF = Path.home() / ".yol-haritasi"


def _git(*arg: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *arg], cwd=cwd, capture_output=True, text=True, encoding="utf-8")


def _bu_klon() -> Path | None:
    """Bu dosya bir git klonunun kökündeyse o klasör; stdin'den çalışıyorsa ya da klon değilse None."""
    dosya = globals().get("__file__")  # `py -` ile stdin'den: "<stdin>" ya da yok
    if not dosya or not Path(dosya).is_file():
        return None
    kok = Path(dosya).resolve().parent
    return kok if (kok / ".git").exists() and (kok / "kur_kullanici.py").is_file() else None


def kaynak_bul(kaynak: str | None, klon: Path | None) -> str | None:
    """Kaynak sırası: --kaynak > klonun origin adresi > klonun kendi yolu."""
    if kaynak:
        return kaynak
    if klon is None:
        return None
    r = _git("remote", "get-url", "origin", cwd=klon)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else klon.as_posix()


def indir(kaynak: str | None, hedef: Path, klon: Path | None, guncelle: bool = False) -> str | None:
    """Hedefi hazırlar: klonun kendisiyse dokunmaz (--guncelle ile çeker), başka git klonuysa günceller, yoksa
    klonlar. Hata metni ya da None."""
    yerinde = klon is not None and hedef.resolve() == klon
    if yerinde and not guncelle:
        print("yerinde kurulum:", hedef)
        return None
    if (hedef / ".git").exists():
        r = _git("pull", "--ff-only", cwd=hedef)
        if r.returncode != 0:
            return f"güncellenemedi ({hedef}): {(r.stderr or r.stdout).strip().splitlines()[-1:]}"
        print("güncellendi:", hedef, "·", (r.stdout.strip().splitlines() or ["?"])[-1])
        return None
    if hedef.exists() and any(hedef.iterdir()):
        return f"hedef dolu ve git klonu değil, dokunulmadı: {hedef} (--hedef ile başka yer seç)"
    if not kaynak:
        return "kaynak yok: --kaynak <repo-url> ver ya da komutu bir klonun içinden çalıştır"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    r = _git("clone", kaynak, str(hedef))
    if r.returncode != 0:
        return f"klonlanamadı ({kaynak}): {(r.stderr or r.stdout).strip().splitlines()[-1:]}"
    print("indirildi:", kaynak, "->", hedef)
    return None


def kur(kaynak: str | None = None, hedef: Path = VARSAYILAN_HEDEF, guncelle: bool = False) -> int:
    klon = _bu_klon()
    hata = indir(kaynak_bul(kaynak, klon), hedef, klon, guncelle)
    if hata:
        print("HATA:", hata, file=sys.stderr)
        return 2
    betik = hedef / "kur_kullanici.py"
    if not betik.is_file():
        print("HATA: kur_kullanici.py yok:", betik, file=sys.stderr)
        return 2
    return subprocess.run([sys.executable, str(betik)], cwd=hedef).returncode


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):  # cp1252 konsolda Türkçe print UnicodeEncodeError vermesin
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="kur.py", description="yh'yi repodan kullanıcı düzeyine kur ya da güncelle.")
    p.add_argument("--kaynak", help="repo adresi ya da yolu (varsayılan: bu klonun origin adresi)")
    p.add_argument("--hedef", type=Path, default=VARSAYILAN_HEDEF, help=f"kurulum klasörü (varsayılan {VARSAYILAN_HEDEF})")
    p.add_argument("--guncelle", action="store_true", help="kurulum klasörünü git pull --ff-only ile güncelle")
    a = p.parse_args(argv)
    return kur(a.kaynak, a.hedef.expanduser(), a.guncelle)


if __name__ == "__main__":
    sys.exit(main())
