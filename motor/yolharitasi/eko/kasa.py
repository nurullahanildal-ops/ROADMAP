"""Windows Kimlik Bilgisi Yöneticisi (genel kimlik): gizli değeri dosyaya, ortama, kayda yazmadan tutar.

Yalnız standart kitaplık (ctypes, advapi32). Windows dışında ya da kayıt yoksa `oku` None döner, hata fırlatmaz.
Değer UTF-16LE saklanır (cmdkey ve PowerShell okuyucularıyla aynı). Değer hiçbir çıktıya basılmaz.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

_GENEL = 1  # CRED_TYPE_GENERIC
_YEREL_MAKINE = 2  # CRED_PERSIST_LOCAL_MACHINE: bu kullanıcı, bu makine; dolaşımlı profile gitmez


class _Kimlik(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def oku(hedef: str) -> str | None:
    """`hedef` adlı genel kimliğin değeri; yoksa, okunamazsa ya da Windows değilse None."""
    if sys.platform != "win32":
        return None
    try:
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        isaret = ctypes.POINTER(_Kimlik)()
        if not advapi.CredReadW(ctypes.c_wchar_p(hedef), _GENEL, 0, ctypes.byref(isaret)):
            return None
        try:
            k = isaret.contents
            ham = ctypes.string_at(k.CredentialBlob, k.CredentialBlobSize)
        finally:
            advapi.CredFree(isaret)
    except (OSError, AttributeError, ValueError):
        return None
    try:
        return ham.decode("utf-16-le") or None
    except UnicodeDecodeError:
        return None


def yaz(hedef: str, deger: str, kullanici: str = "yh", aciklama: str = "") -> bool:
    """Değeri yazar (varsa üstüne). Başarıda True; Windows değilse ya da yazılamazsa False."""
    if sys.platform != "win32" or not deger:
        return False
    try:
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        ham = deger.encode("utf-16-le")
        tampon = (ctypes.c_ubyte * len(ham)).from_buffer_copy(ham)
        k = _Kimlik()
        k.Type = _GENEL
        k.TargetName = hedef
        k.Comment = aciklama or None
        k.CredentialBlobSize = len(ham)
        k.CredentialBlob = ctypes.cast(tampon, ctypes.POINTER(ctypes.c_ubyte))
        k.Persist = _YEREL_MAKINE
        k.UserName = kullanici
        return bool(advapi.CredWriteW(ctypes.byref(k), 0))
    except (OSError, AttributeError, ValueError):
        return False


def sil(hedef: str) -> bool:
    """Kaydı siler; yoksa ya da Windows değilse False."""
    if sys.platform != "win32":
        return False
    try:
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        return bool(advapi.CredDeleteW(ctypes.c_wchar_p(hedef), _GENEL, 0))
    except (OSError, AttributeError):
        return False
