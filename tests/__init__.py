import sys
from pathlib import Path

_MOTOR = str(Path(__file__).resolve().parent.parent / "motor")
if _MOTOR not in sys.path:
    sys.path.insert(0, _MOTOR)

# Mutasyon kopyası tuzağı: PYTHONPATH başka bir motor/'a gösteriyorsa testler yine depodaki motoru yükler
# ve her mutasyon "kaçar". Sessiz geçmek yerine dur; kopyaya motor + tests birlikte alınıp kökünde koşulur.
import os as _os  # noqa: E402

for _p in filter(None, _os.environ.get("PYTHONPATH", "").split(_os.pathsep)):
    _pp = Path(_p).resolve()
    if (_pp / "yolharitasi").is_dir() and _pp != Path(_MOTOR).resolve():
        raise RuntimeError(
            f"PYTHONPATH başka motor gösteriyor ({_pp}); testler {_MOTOR} yükler. "
            "Kopyaya motor + tests birlikte alın, testleri kopyanın kökünde koşun."
        )

# Yer imi (yerimi.py) testlerde kullanıcının gerçek ~/.yolharitasi dizinine dokunmaz.
import os  # noqa: E402
import tempfile  # noqa: E402

os.environ["YH_EV"] = tempfile.mkdtemp(prefix="yh-ev-")
import atexit  # noqa: E402

from yolharitasi.dosya import gecici_sil  # noqa: E402

atexit.register(gecici_sil, os.environ["YH_EV"])

# Git kimliği: testler geliştiricinin genel git ayarını görmez (EKO-KSF-33). CI koşucusunda user.email yok;
# yerelde genel kimliğe dayanan test yeşil, CI'da commit'te kırmızıydı. useConfigOnly git'in adresi tahmin etmesini de
# kapatır. Commit atan test kimliği kendisi verir (`-c user.name=…` ya da depoda `git config`).
_git_ayar = Path(os.environ["YH_EV"]) / "gitconfig"
# Depo kökü güvenli dizin (2026-12-15): ayrık ayar kişinin genel `safe.directory`sini görmez; depo klasörünün sahibi
# başka kullanıcıysa (Windows'ta "Yöneticiler") depoyu klonlayan test "dubious ownership" ile düşerdi. Yalnız bu depo
# eklenir ("*" değil); git yolu yazıldığı biçimle karşılaştırdığı için düz ve ters eğik çizgili biçim birlikte.
_kok = Path(__file__).resolve().parent.parent
_guvenli = dict.fromkeys(f"{k}{e}" for k in (_kok.as_posix(), str(_kok)) for e in ("", "/.git"))
_git_ayar.write_text(
    "[user]\n\tuseConfigOnly = true\n[safe]\n"
    + "".join(f'\tdirectory = "{d.replace(chr(92), chr(92) * 2)}"\n' for d in _guvenli),
    encoding="utf-8",
)
os.environ["GIT_CONFIG_GLOBAL"] = str(_git_ayar)
# Sistem ayarı açık kalır: Git for Windows `core.autocrlf` orada (CI'da da); kapatınca satır sonu davranışı değişir.
for _ad in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL"):
    os.environ.pop(_ad, None)

# Çıktı UTF-8: yh ve kur_kullanici.py girişleri stdout'u UTF-8 yapar; testler işlevleri doğrudan çağırınca bu adım
# atlanıyor ve cp1252 konsolda (GitHub Windows koşucusu) Türkçe print UnicodeEncodeError veriyordu. Önceden hangi
# testin cli.main çağırdığına göre değişen, sıraya bağlı kırmızı da böylece kalkar.
for _akis in (sys.stdout, sys.stderr):
    _rc = getattr(_akis, "reconfigure", None)
    if _rc is not None:
        _rc(encoding="utf-8")

os.environ["YH_TARAYICI"] = "0"  # testler gerçek tarayıcı açmaz (MOT-HRT-4a); dışarıdan "1" gelse de ezilir
os.environ["YH_TAM_TAKIM"] = "0"  # sahte sürücü koşuları arka planda gerçek tam takım doğurmaz (MOT-KOS-92)

# Ortam değişkeni tek başına yetmez (bir test "1" yapıp sahte açıcı koymayı unutabilir): modüldeki gerçek açıcı da
# etkisizleştirilir. Açmayı sınayan testler `mock.patch.object(harita_sayfa, "ACICI", ...)` ile
# kendi açıcısını verir (MOT-BAS-100).
from yolharitasi import harita_sayfa as _hs  # noqa: E402

_hs.ACICI = lambda _adres: False

# En alt katman (MOT-HRT-45): bir test `webbrowser.open`'ı mock'layınca motorun koruması gerçek fonksiyonu tanımıyordu ve
# her tam koşu tarayıcıda `x.html` açıyordu. Gerçek `webbrowser.open` tarayıcıyı `webbrowser.get` ile bulur; o ve Windows
# açıcısı burada etkisiz: hangi yoldan gelirse gelsin testte tarayıcı açılmaz.
import webbrowser as _wb  # noqa: E402


class _SahteTarayici:
    def open(self, *_a: object, **_k: object) -> bool:
        return False

    open_new = open_new_tab = open


_wb.get = lambda *_a, **_k: _SahteTarayici()  # type: ignore[assignment,return-value]
if hasattr(_os, "startfile"):
    _os.startfile = lambda *_a, **_k: None  # type: ignore[assignment]
