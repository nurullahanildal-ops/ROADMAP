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
