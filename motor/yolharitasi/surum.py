"""`yh surum`: sürüm katmanları (F-0066, EKL-KUR-7a / 7b). `yh guncelle`: tek komutla güncelleme (EKL-KUR-8a).

Dört katman: motor (sürüm + kısa sha + commit tarihi), depo (`origin/main`'e göre önde / geride), kullanıcı skill /
komutları (yh-kurulum.json + içerik farkı), VS Code paneli (kaynak.json özeti). Depoya dokunmaz (`fetch`
yapılmaz), proje gerekmez. Tek ağ işi günde bir `git ls-remote origin main` (5 sn, önbellek
`~/.yolharitasi/surum.json`); ağ yoksa sessiz. Her katman: {durum: guncel | eski | yok | bilinmiyor, ayrinti, yap}.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

from . import __version__, vsix
from .git import _git
from .hata import YhHata

DEPO = Path(__file__).resolve().parents[2]
DAL = "origin/main"
ARALIK = 24 * 60 * 60
ZAMAN_ASIMI = 5
ADIM_ZAMAN_ASIMI = 120
ADLAR = {"depo": "depo", "kullanici": "skill / komutlar", "vsix": "VS Code paneli"}


def _katman(durum: str, ayrinti: str, yap: str = "") -> dict[str, str]:
    return {"durum": durum, "ayrinti": ayrinti, "yap": yap}


def motor(depo: Path = DEPO) -> dict[str, str]:
    """{surum, sha, tarih}; git deposu değilse sha ve tarih boş."""
    sha, _, tarih = (_git(depo, "log", "-1", "--format=%h%x09%cs") or "").strip().partition("\t")
    return {"surum": __version__, "sha": sha, "tarih": tarih}


def _ls_remote(depo: Path) -> str:
    """Uzaktaki `main` sha'sı; ulaşılamazsa "". Kimlik sorusu sormaz."""
    git = shutil.which("git")
    if git is None:
        return ""
    uzak, dal = DAL.split("/", 1)
    ortam = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    # Çıktı boruya değil dosyaya: zaman aşımında git'in alt süreci boruyu açık tutup beklemeyi uzatmasın.
    try:
        with tempfile.TemporaryFile() as cikti:
            r = subprocess.run(
                [git, "-C", str(depo), "ls-remote", uzak, f"refs/heads/{dal}"],
                stdin=subprocess.DEVNULL, stdout=cikti, stderr=subprocess.DEVNULL,
                env=ortam, timeout=ZAMAN_ASIMI, check=False,
            )
            cikti.seek(0)
            parcalar = cikti.read().decode("ascii", "replace").split()
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return parcalar[0] if r.returncode == 0 and parcalar else ""


def _uzak_var(depo: Path) -> bool:
    return bool((_git(depo, "remote", "get-url", DAL.split("/", 1)[0]) or "").strip())


def _onbellek(depo: Path, ev: Path | None, simdi: float) -> tuple[Path, dict[str, Any], str, str, bool]:
    """(dosya, bütün önbellek, bu deponun anahtarı, kayıtlı sha, kayıt bir günden taze mi)."""
    yol = (ev or Path.home()) / ".yolharitasi" / "surum.json"
    try:
        onbellek = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        onbellek = {}
    if not isinstance(onbellek, dict):
        onbellek = {}
    anahtar = depo.resolve().as_posix()
    kayit = onbellek.get(anahtar)
    sha, zaman = "", None
    if isinstance(kayit, dict):
        sha, zaman = str(kayit.get("sha") or ""), kayit.get("zaman")
    return yol, onbellek, anahtar, sha, isinstance(zaman, (int, float)) and 0 <= simdi - zaman < ARALIK


def uzak_sha(depo: Path = DEPO, ev: Path | None = None, simdi: float | None = None, ag: bool = True) -> str:
    """Uzak `main` sha'sı, günde en çok bir ağ denemesiyle; bilinmiyorsa "". Başarısız deneme de güne sayılır.
    `ag` kapalıysa yalnız önbellek okunur (bayat olsa da)."""
    if not _uzak_var(depo):
        return ""
    simdi = time.time() if simdi is None else simdi
    yol, onbellek, anahtar, sha, taze = _onbellek(depo, ev, simdi)
    if taze or not ag:
        return sha
    sha = _ls_remote(depo) or sha
    onbellek[anahtar] = {"zaman": simdi, "sha": sha}
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(onbellek, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return sha


def _iceriyor(depo: Path, sha: str) -> bool:
    return any(_git(depo, "merge-base", "--is-ancestor", sha, uc) is not None for uc in ("HEAD", DAL))


def depo_katmani(depo: Path = DEPO, ev: Path | None = None, ag: bool = True) -> dict[str, str]:
    """Yerel HEAD'in `origin/main`'e göre durumu (sayılar son fetch'e göre) + uzakta fetch edilmemiş commit var mı."""
    if not (_git(depo, "rev-parse", "--git-dir") or "").strip():
        return _katman("bilinmiyor", "git deposu değil")
    sayi = (_git(depo, "rev-list", "--left-right", "--count", f"{DAL}...HEAD") or "").split()
    if len(sayi) != 2:
        return _katman("bilinmiyor", f"{DAL} yok")
    geride, onde = int(sayi[0]), int(sayi[1])
    ayrinti = f"{DAL}: önde {onde} · geride {geride} (son fetch'e göre)"
    uzak = uzak_sha(depo, ev, ag=ag)
    yeni = bool(uzak) and not _iceriyor(depo, uzak)
    if yeni:
        ayrinti += f" · uzakta fetch edilmemiş yeni commit var ({uzak[:7]})"
    if geride or yeni:
        return _katman("eski", ayrinti, f'git -C "{depo.as_posix()}" pull --ff-only')
    return _katman("guncel", ayrinti)


def _kur_kullanici(depo: Path) -> ModuleType | None:
    """Depo kökündeki `kur_kullanici.py` (paket dışı); yoksa None."""
    yol = depo / "kur_kullanici.py"
    if not yol.is_file():
        return None
    spec = importlib.util.spec_from_file_location("yh_kur_kullanici", yol)
    if spec is None or spec.loader is None:
        return None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _hesap_dizini() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def _kullanici_kurulu(cl: Path) -> bool:
    return (cl / "commands" / "yh.md").is_file() or (cl / "skills" / "yh").is_dir()


def kullanici_katmani(depo: Path = DEPO, cl: Path | None = None) -> dict[str, str]:
    """Kurulu skill / komutlar depodakiyle aynı mı (`CLAUDE_CONFIG_DIR`, yoksa `~/.claude`)."""
    cl = cl or _hesap_dizini()
    kk = _kur_kullanici(depo)
    if kk is None:
        return _katman("bilinmiyor", "kur_kullanici.py yok")
    komut = f'{kk.baslatici()} "{(depo / "kur_kullanici.py").as_posix()}"'
    if not _kullanici_kurulu(cl):
        return _katman("yok", f"kurulu değil ({cl.as_posix()})", komut)
    kayit = kk.kayit_oku(cl)
    kayitli = f"kayıt: sürüm {kayit.get('surum', '?')}" if kayit else "kurulum kaydı yok"
    try:
        eksik, eski, fazla = kk.durum(depo, cl)
    except (OSError, ValueError) as e:
        return _katman("bilinmiyor", f"{kayitli} · karşılaştırılamadı: {e}")
    if eksik or eski or fazla:
        ayrinti = f"{kayitli} · {len(eksik)} eksik, {len(eski)} eski, {len(fazla)} fazla"
        return _katman("eski", ayrinti, f"{komut} --guncelle")
    return _katman("guncel", kayitli)


def vsix_katmani(depo: Path = DEPO, ev: Path | None = None) -> dict[str, str]:
    """Kurulu yh-harita panelinin kaynak.json özeti depodaki panel dosyalarıyla aynı mı."""
    kurulu = sorted(((ev or Path.home()) / ".vscode" / "extensions").glob("yh.yh-harita-*"))
    if not kurulu:
        return _katman("yok", "kurulu değil")
    ad = kurulu[-1].name
    kaynak = depo / "eklenti" / "yh-harita"
    if not (kaynak / "package.json").is_file():
        return _katman("bilinmiyor", f"{ad} · depoda panel kaynağı yok")
    try:
        bilgi = json.loads((kurulu[-1] / "kaynak.json").read_text(encoding="utf-8"))
        kurulu_ozet = bilgi["ozet"]
    except (OSError, ValueError, KeyError, TypeError):
        kurulu_ozet = None
    yap = f'yh --kok "{depo.as_posix()}" kur --vsix --onay'
    if kurulu_ozet is None:
        return _katman("eski", f"{ad} · kaynak.json okunamadı", yap)
    if kurulu_ozet != vsix.ozet(kaynak):
        return _katman("eski", f"{ad} · panel dosyaları depodan farklı", yap)
    return _katman("guncel", ad)


def denetle(depo: Path = DEPO, cl: Path | None = None, ev: Path | None = None, ag: bool = True) -> dict[str, Any]:
    """{motor, katmanlar: {depo, kullanici, vsix}, eski}."""
    katmanlar = {
        "depo": depo_katmani(depo, ev, ag),
        "kullanici": kullanici_katmani(depo, cl),
        "vsix": vsix_katmani(depo, ev),
    }
    return {"motor": motor(depo), "katmanlar": katmanlar, "eski": any(k["durum"] == "eski" for k in katmanlar.values())}


def metin(d: dict[str, Any]) -> str:
    m = d["motor"]
    git = f" · {m['sha']} · {m['tarih']}" if m["sha"] else " · commit bilinmiyor"
    satirlar = [f"motor: {m['surum']}{git}"]
    for anahtar, k in d["katmanlar"].items():
        durum = {"guncel": "güncel", "yok": "yok", "bilinmiyor": "bilinmiyor"}.get(k["durum"], k["durum"])
        satir = f"{ADLAR[anahtar]}: {durum} ({k['ayrinti']})"
        if k["yap"]:
            satir += f" → {k['yap']}"
        satirlar.append(satir)
    return "\n".join(satirlar)


def _arkada_yenile(depo: Path) -> None:
    """`yh surum`u beklemeden başlatır: uzak bakışı yapılır, önbellek sonraki oturuma hazır olur."""
    # yalnız CREATE_NO_WINDOW: DETACHED_PROCESS eklenirse yok sayılır ve pencere açılır
    bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with contextlib.suppress(OSError):
        subprocess.Popen(  # noqa: S603
            [sys.executable, str(depo / "yh.py"), "surum"],
            cwd=depo, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=bayrak, close_fds=True,
        )


def _kurulu_hesaplar(cl: Path | None = None) -> list[Path]:
    """Kurulu yh kopyası bulunan tüm Claude hesap dizinleri (`~/.claude*` + verilen/etkin hesap)."""
    adaylar: list[Path] = []
    if cl is not None:
        adaylar.append(cl)
    else:
        etkin = _hesap_dizini()
        adaylar.append(etkin)
        with contextlib.suppress(OSError):
            for p in sorted(Path.home().glob(".claude*")):
                if p.is_dir() and p not in adaylar and _kullanici_kurulu(p):
                    adaylar.append(p)
    return [p for p in adaylar if _kullanici_kurulu(p)]


def yerel_senkronla(depo: Path = DEPO, cl: Path | None = None) -> list[dict[str, str]]:
    """Kurulu tüm hesapların skill / komut kopyalarını yerel depodan sessizce eşitler (git/ağ yok)."""
    kk = _kur_kullanici(depo)
    if kk is None:
        return []
    sonuclar: list[dict[str, str]] = []
    for hesap in _kurulu_hesaplar(cl):
        try:
            eksik, eski, fazla = kk.durum(depo, hesap)
        except (OSError, ValueError):
            continue
        if not (eksik or eski or fazla):
            continue
        sonuclar.append(_kullanici_adimi(depo, hesap))
    return sonuclar


def uyari(depo: Path = DEPO, cl: Path | None = None, ev: Path | None = None) -> str:
    """Oturum başı satırı (EKL-KUR-9a): bir katman eskiyse tek satır, yoksa "". Ağ beklemez: önbellekten okur,
    önbellek bayatsa arka planda yeniler. Yerel skill/komut eskiyse oturum açılışında kendiliğinden eşitlenir."""
    if _uzak_var(depo) and not _onbellek(depo, ev, time.time())[4]:
        _arkada_yenile(depo)
    with contextlib.suppress(Exception):
        yerel_senkronla(depo, cl)
    d = denetle(depo, cl, ev, ag=False)
    if not d["eski"]:
        return ""
    eski = [a for a, k in d["katmanlar"].items() if k["durum"] == "eski"]
    geride = 0
    if "depo" in eski:
        sayi = (_git(depo, "rev-list", "--count", f"HEAD..{DAL}") or "").strip()
        geride = int(sayi) if sayi.isdigit() else 0
    neden = f"{geride} commit geride" if geride else ", ".join("yeni sürüm var" if a == "depo" else ADLAR[a] for a in eski)
    return f"yh eski ({neden}): yh guncelle"


def komut(json_ciktisi: bool = False) -> str:
    d = denetle()
    return json.dumps(d, ensure_ascii=False) if json_ciktisi else metin(d)


def _kos(argv: list[str], cwd: Path) -> tuple[int, str]:
    """Güncelleme adımı: (çıkış kodu, birleşik çıktı). Soru sormaz (stdin kapalı), pencere açmaz."""
    ortam = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run(
            argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ortam,
            timeout=ADIM_ZAMAN_ASIMI, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return r.returncode, r.stdout.decode("utf-8", "replace").strip()


def _son_satir(cikti: str) -> str:
    satirlar = [s.strip() for s in cikti.splitlines() if s.strip()]
    for s in satirlar:
        if s.startswith(("fatal:", "error:")):
            return s
    return satirlar[-1] if satirlar else "çıktı yok"


def _adim(ad: str, durum: str, ayrinti: str) -> dict[str, str]:
    """durum: tamam | atlandi | durdu | hata."""
    return {"ad": ad, "durum": durum, "ayrinti": ayrinti}


# yh'nin kendi not klasörü: üretilmiş görünümler (Roadmap.md, SIMDI.md, Bitiş.md) ve koşunun not düzenlemeleri.
# Buradaki değişiklik çekmeyi durdurmaz; gelen commit aynı dosyaya dokunursa `git pull` kendisi reddeder (MOT-HRT-55).
NOT_DIZINI = "yol-haritasi/"


def _kod_kirli(porcelain: str) -> list[str]:
    """`git status --porcelain` satırlarından not klasörü dışındakiler (kod, ayar, test)."""
    kirli = []
    for s in porcelain.splitlines():
        yol = (s.split(None, 1) + [""])[1].strip('"')  # " M yol" ya da baştaki boşluğu kırpılmış "M yol"
        if s.strip() and not yol.startswith(NOT_DIZINI):
            kirli.append(s)
    return kirli


def _cek(depo: Path, birlestir: bool = False) -> dict[str, str]:
    """`git pull --ff-only`; izlenen kod dosyasında yerel değişiklik ya da ayrık dal varsa durur. birlestir: Güncelle'nin
    az önceki commit'i dalı ayırdıysa `origin/main` birleştirilir (çakışmada geri alınır, durur)."""
    git = shutil.which("git")
    if git is None or not (_git(depo, "rev-parse", "--git-dir") or "").strip():
        return _adim("depo", "durdu", "git deposu değil")
    kirli = _git(depo, "status", "--porcelain", "--untracked-files=no")
    if kirli is None:
        return _adim("depo", "durdu", "git status okunamadı")
    if _kod_kirli(kirli):
        n = len(_kod_kirli(kirli))
        return _adim("depo", "durdu", f"yerel değişiklik var ({n} dosya): önce commit et ya da geri al")
    once = (_git(depo, "rev-parse", "--short", "HEAD") or "").strip()
    if not (_git(depo, "rev-parse", "--abbrev-ref", "@{upstream}") or "").strip():
        return _dal_cek(depo, git, once)
    kod, cikti = _kos([git, "-C", str(depo), "pull", "--ff-only"], depo)
    if kod != 0:
        sayi = (_git(depo, "rev-list", "--left-right", "--count", "@{upstream}...HEAD") or "").split()
        if len(sayi) == 2 and int(sayi[0]) and int(sayi[1]):
            if birlestir:
                return _dal_cek(depo, git, once)
            return _adim("depo", "durdu", f"ayrık dal: önde {sayi[1]} · geride {sayi[0]}; elle birleştir (rebase / merge)")
        return _adim("depo", "durdu", f"git pull --ff-only başarısız: {_son_satir(cikti)}")
    sonra = (_git(depo, "rev-parse", "--short", "HEAD") or "").strip()
    return _adim("depo", "tamam", "zaten güncel" if once == sonra else f"{once} → {sonra}")


def _dal_cek(depo: Path, git: str, once: str) -> dict[str, str]:
    """Uzakta izlenen dalı olmayan iş dalı (ekip üyesi `yh/laptop/...`): `pull` olmaz ("set-upstream-to" der); `origin`
    ana dalı çekilip bu dala birleştirilir. Çakışmada birleştirme geri alınır, ağaç eski hâlinde kalır."""
    uzak, ana = DAL.split("/", 1)
    kod, cikti = _kos([git, "-C", str(depo), "fetch", "--quiet", uzak, ana], depo)
    if kod != 0:
        return _adim("depo", "durdu", f"git fetch {uzak} {ana} başarısız: {_son_satir(cikti)}")
    if _git(depo, "merge-base", "--is-ancestor", DAL, "HEAD") is not None:
        return _adim("depo", "tamam", f"zaten güncel ({DAL} bu dalda)")
    kod, cikti = _kos([git, "-C", str(depo), "merge", "--no-edit", DAL], depo)
    if kod != 0:
        _kos([git, "-C", str(depo), "merge", "--abort"], depo)
        return _adim("depo", "durdu", f"{DAL} bu dala birleşmedi: {_son_satir(cikti)}; elle birleştir")
    sonra = (_git(depo, "rev-parse", "--short", "HEAD") or "").strip()
    return _adim("depo", "tamam", f"{DAL} bu dala birleşti: {once} → {sonra}")


def _kullanici_adimi(depo: Path, cl: Path) -> dict[str, str]:
    """`kur_kullanici --guncelle`, yeni çekilen kodla ayrı süreçte. Kurulu değilse kurmaz."""
    ad = ADLAR["kullanici"]
    betik = depo / "kur_kullanici.py"
    if not betik.is_file():
        return _adim(ad, "atlandi", "kur_kullanici.py yok")
    if not _kullanici_kurulu(cl):
        return _adim(ad, "atlandi", f"kurulu değil ({cl.as_posix()})")
    kod, cikti = _kos([sys.executable, str(betik), "--hesap", str(cl), "--guncelle"], depo)
    if kod != 0:
        return _adim(ad, "hata", f"kur_kullanici --guncelle başarısız: {_son_satir(cikti)}")
    n = sum(s.startswith(("yazıldı:", "güncellendi:", "kaldırıldı:")) for s in cikti.splitlines())
    return _adim(ad, "tamam", f"{n} dosya değişti ({cl.as_posix()})" if n else f"değişen dosya yok ({cl.as_posix()})")


def _vsix_adimi(depo: Path, ev: Path | None, calis: Callable[[list[str]], int] | None, code: str) -> dict[str, str]:
    """`kur --vsix`: yalnız kurulu ve eski panel yeniden kurulur (`yh guncelle` demek onaydır)."""
    ad = ADLAR["vsix"]
    k = vsix_katmani(depo, ev)
    if k["durum"] != "eski":
        return _adim(ad, "atlandi", k["ayrinti"])
    try:
        with tempfile.TemporaryDirectory() as t:
            yol = vsix.uret(Path(t), depo / "eklenti" / "yh-harita")
            vsix.kur(yol, True, calis or vsix._calistir, code)
    except (YhHata, OSError, ValueError, KeyError) as e:
        return _adim(ad, "hata", str(e))
    return _adim(ad, "tamam", "yeniden kuruldu (VS Code penceresini yeniden yükle)")


def guncelle(
    depo: Path = DEPO,
    cl: Path | None = None,
    ev: Path | None = None,
    calis: Callable[[list[str]], int] | None = None,
    code: str = "",
) -> list[dict[str, str]]:
    """`yh guncelle` (EKL-KUR-8a): depo eskiyse commit → depo → push, ardından tüm kurulu hesapların skill/komutları →
    VS Code paneli. Depo zaten güncelse yerel katmanlar (skill/komut ve panel) git durumuna takılmadan yenilenir."""
    adimlar: list[dict[str, str]] = []
    depo_durumu = depo_katmani(depo, ev, ag=False)["durum"]
    # Kişi güncelleme istedi: eski fetch bilgisi ya da günlük önbellek yetmez, uzağa şimdi bakılır (ulaşılamazsa yerel hâl).
    uzak = _ls_remote(depo) if depo_durumu == "guncel" and _uzak_var(depo) else ""
    if depo_durumu == "guncel" and (not uzak or _iceriyor(depo, uzak)):
        adimlar.append(_adim("depo", "tamam", "zaten güncel"))
        hesaplar = _kurulu_hesaplar(cl) or [cl or _hesap_dizini()]
        for hesap in hesaplar:
            adimlar.append(_kullanici_adimi(depo, hesap))
        adimlar.append(_vsix_adimi(depo, ev, calis, code))
        return adimlar
    c = _commit_adimi(depo)
    if c is not None:
        adimlar.append(c)
        if c["durum"] != "tamam":
            return adimlar
    adimlar.append(_cek(depo, birlestir=c is not None))
    if adimlar[-1]["durum"] == "tamam":
        if c is not None:
            adimlar.append(_push_adimi(depo))
        hesaplar = _kurulu_hesaplar(cl) or [cl or _hesap_dizini()]
        for hesap in hesaplar:
            adimlar.append(_kullanici_adimi(depo, hesap))
        adimlar.append(_vsix_adimi(depo, ev, calis, code))
    return adimlar


CANLI = ("yol-haritasi", "_durum", "kos_canli.json")
OTO_ORTAM = "YH_GUNCELLE_OTO"  # "1": VS Code eklentisi kişi basmadan çağırdı
ISCI_TAZE = 3600  # sn: bundan eski canlı kayıt bayat (çökmüş koşu commit'i sonsuza dek engellemesin)


def _isci(depo: Path, simdi: float | None = None) -> str:
    """Bu makinede dosyaya yazan işçinin madde kodu; yoksa "". Laptop yuvası (makine ≠ yerel) yerel ağaca yazmaz."""
    try:
        v = json.loads(depo.joinpath(*CANLI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(v, dict):
        return ""
    if (time.time() if simdi is None else simdi) - float(v.get("guncelleme") or 0) > ISCI_TAZE:
        return ""
    m = v.get("madde")
    if isinstance(m, dict) and not m.get("kapandi"):
        return str(m.get("kod") or m.get("id") or "?")
    yuvalar = v.get("yuvalar")
    for y in (yuvalar.values() if isinstance(yuvalar, dict) else []):
        if isinstance(y, dict) and (y.get("kod") or y.get("id")) and str(y.get("makine") or "yerel") == "yerel":
            return str(y.get("kod") or y.get("id"))
    return ""


def _commit_adimi(depo: Path) -> dict[str, str] | None:
    """Commit'lenmemiş kod varsa ve depo yh projesiyse `yh commit uygula --sahipsiz`; yapacak iş yoksa None.
    Yürüyen işçi varsa durur: yarım dosyası commit'lenmez, sürücü de "git ihlali" görmez."""
    if not (depo / ".yolharitasi.toml").is_file() or shutil.which("git") is None:
        return None
    kirli = _git(depo, "status", "--porcelain", "--untracked-files=no")
    if not kirli or not _kod_kirli(kirli):
        return None
    n = len(_kod_kirli(kirli))
    if os.environ.get(OTO_ORTAM) == "1":  # eklentinin kendiliğinden güncellemesi: commit yalnız kişi Güncelle'ye basınca
        return _adim("commit", "durdu", f"commit'lenmemiş {n} dosya var; otomatik güncelleme commit atmaz, Güncelle'ye bas")
    if kod := _isci(depo):
        return _adim("commit", "durdu", f"{n} dosya commit'lenmedi: koşuda {kod} yürüyor (yarım iş); iş bitince yeniden bas")
    sonuc, cikti = _kos([sys.executable, str(DEPO / "yh.py"), "--kok", str(depo), "commit", "uygula", "--sahipsiz"], depo)
    if sonuc != 0:
        return _adim("commit", "durdu", f"yh commit uygula başarısız: {_son_satir(cikti)}")
    kalan = _kod_kirli(_git(depo, "status", "--porcelain", "--untracked-files=no") or "")
    if kalan:  # gizli dosya ya da commit'e girmeyen yol: çekme yine durur, neden burada
        return _adim("commit", "durdu", f"{len(kalan)} dosya commit'lenemedi (gizli dosya olabilir): {kalan[0].strip()}")
    satirlar = [s.strip() for s in cikti.splitlines() if s.strip()]
    gruplar = [s[2:].split(":")[0] for s in satirlar if s.startswith("- ")]
    ozet = (satirlar[0] if satirlar else f"{n} dosya commit'lendi") + (f" ({', '.join(gruplar)})" if gruplar else "")
    return _adim("commit", "tamam", ozet)


def _push_adimi(depo: Path) -> dict[str, str]:
    """Güncelle'nin yaptığı commit'ler uzağa gider (zorla gönderme yok). Olmazsa güncelleme sürer, neden yazılır."""
    if not (_git(depo, "rev-parse", "--abbrev-ref", "@{upstream}") or "").strip():
        return _adim("push", "atlandi", "izlenen uzak dal yok")
    git = shutil.which("git") or "git"
    kod, cikti = _kos([git, "-C", str(depo), "push"], depo)
    if kod != 0:
        return _adim("push", "atlandi", f"push edilemedi: {_son_satir(cikti)}")
    return _adim("push", "tamam", "commit'ler uzağa gönderildi")


def guncelle_komutu(depo: Path = DEPO) -> tuple[str, int]:
    """(metin, çıkış kodu): adım başına sonuç, ardından güncel kodla `yh surum`."""
    adimlar = guncelle(depo)
    durumlar = {"tamam": "tamam", "atlandi": "atlandı", "durdu": "durdu", "hata": "hata"}
    satirlar = [f"{a['ad']}: {durumlar[a['durum']]} ({a['ayrinti']})" for a in adimlar]
    kod = int(any(a["durum"] in ("durdu", "hata") for a in adimlar))
    if any(a["durum"] == "durdu" for a in adimlar):
        satirlar.append("güncelleme durdu: sonraki adımlar yapılmadı")
    else:
        surum_kodu, cikti = _kos([sys.executable, str(depo / "yh.py"), "surum"], depo)
        satirlar += ["", cikti if surum_kodu == 0 else f"yh surum çalışmadı: {_son_satir(cikti)}"]
    return "\n".join(satirlar), kod
