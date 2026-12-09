"""Canlı koşu "Kontrol et" (panel `denetle` eylemi): sessiz görünen ajan gerçekten durmuş mu, takılmış mı, yoksa sessizce
çalışıyor mu; ona göre tek aksiyon.

Sessizlik (`operasyon.SESSIZ_SN`) yalnız "araç / olay gelmedi" demektir: uzun test, model düşünmesi ve takılma aynı görünür.
Burada işçinin süreç ağacına bakılır:

- süreç yok: işçi bitmiş, yuva açık kalmış → yuva boşalır, madde kuyruğa (`[ ]`) döner (sağlık turunun "ölü işçi"si).
- süreç yaşıyor, ağaç CPU harcıyor: çalışıyor (uzun komut / test ya da model çıktısı işleniyor) → dokunulmaz.
- süreç yaşıyor, boşta, sessizlik `takili_sn`'den kısa: model cevabı / ağ bekleniyor olabilir → dokunulmaz, ne zaman
  kesileceği söylenir.
- süreç yaşıyor, boşta, sessizlik `takili_sn`'den uzun: takılmış → yalnız işçi kapatılır; sürücü çıkışı deneme olarak
  kaydeder ve maddeyi yeniden dener (sürücüye dokunulmaz).

Süreç listesi ve CPU yalnız standart kitaplıkla (Windows: Toolhelp32 + GetProcessTimes; POSIX: ps + /proc).
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import time
from collections.abc import Callable
from typing import Any

from .ayar import Ayar

DUR_GECIKME_SN = 120  # sn: iş yokken durdurma isteği bundan eskiyse sürücü durmamış sayılır
TAKILI_SN = 1200  # sn: boşta ve bu kadar sessiz işçi takılmış sayılır (`[kos] takili_sn`)
ORNEK_SN = 3.0  # CPU örnekleme aralığı
CPU_ESIK = 0.15  # sn: örnek aralığında ağacın harcadığı CPU bundan azsa boşta
_ISCI_ADLARI = ("claude", "node")  # tek madde kipinde sürücünün işçi çocukları
_YARDIMCI = ("conhost.exe",)  # her konsol sürecinin yanında; komut sayılmaz

Surec = tuple[int, int, str]  # pid, ebeveyn pid, ad


def takili_sn(ayar: Ayar) -> int:
    try:
        return max(60, int(ayar.ham.get("kos", {}).get("takili_sn", TAKILI_SN)))
    except (AttributeError, TypeError, ValueError):
        return TAKILI_SN


# --- süreç bilgisi --------------------------------------------------------------------------------------------------


def surecler() -> list[Surec]:
    """Makinedeki süreçler (pid, ebeveyn, ad). Okunamazsa boş."""
    if os.name == "nt":
        return _surecler_nt()
    try:
        r = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,comm="], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return []
    sonuc: list[Surec] = []
    for satir in r.stdout.splitlines():
        p = satir.split(None, 2)
        if len(p) == 3 and p[0].isdigit() and p[1].isdigit():
            sonuc.append((int(p[0]), int(p[1]), p[2].strip()))
    return sonuc


def _surecler_nt() -> list[Surec]:
    import ctypes
    from ctypes import wintypes

    class Girdi(ctypes.Structure):
        _fields_ = [  # noqa: RUF012  ctypes alan listesi
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    anlik = k.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not anlik or anlik == wintypes.HANDLE(-1).value:
        return []
    sonuc: list[Surec] = []
    try:
        g = Girdi()
        g.dwSize = ctypes.sizeof(Girdi)
        ok = k.Process32FirstW(anlik, ctypes.byref(g))
        while ok:
            sonuc.append((int(g.th32ProcessID), int(g.th32ParentProcessID), str(g.szExeFile)))
            ok = k.Process32NextW(anlik, ctypes.byref(g))
    finally:
        k.CloseHandle(anlik)
    return sonuc


def cpu_sn(pid: int) -> float | None:
    """Sürecin şimdiye dek harcadığı CPU (çekirdek + kullanıcı, sn). Okunamazsa None."""
    if pid <= 0:
        return None
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        k = ctypes.windll.kernel32
        tut = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not tut:
            return None
        try:
            z = [wintypes.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(tut, *(ctypes.byref(x) for x in z)):
                return None
            return sum((x.dwHighDateTime << 32) + x.dwLowDateTime for x in z[2:]) / 1e7
        finally:
            k.CloseHandle(tut)
    try:
        alan = open(f"/proc/{pid}/stat", encoding="ascii").read().rsplit(")", 1)[1].split()  # noqa: SIM115
        tik = float(getattr(os, "sysconf")("SC_CLK_TCK"))  # noqa: B009  Windows'ta yok (mypy)
        return (int(alan[11]) + int(alan[12])) / tik
    except (OSError, ValueError, IndexError, AttributeError):
        return None


def agac(liste: list[Surec], kok: int) -> list[Surec]:
    """`kok` ve bütün torunları (kök listede yoksa boş)."""
    cocuk: dict[int, list[Surec]] = {}
    for s in liste:
        if s[0] != s[1]:
            cocuk.setdefault(s[1], []).append(s)
    kok_s = next((s for s in liste if s[0] == kok), None)
    if kok_s is None:
        return []
    sonuc, yigin, gorulen = [kok_s], [kok], {kok}
    while yigin:
        for s in cocuk.get(yigin.pop(), []):
            if s[0] not in gorulen:
                gorulen.add(s[0])
                sonuc.append(s)
                yigin.append(s[0])
    return sonuc


# --- teşhis ---------------------------------------------------------------------------------------------------------


def _dk(sn: float) -> str:
    return f"{int(sn // 60)} dk" if sn >= 60 else f"{int(sn)} sn"


def _yuva_bosalt(ayar: Ayar, a: dict[str, Any], neden: str) -> str:
    from . import denetci, olay, yuva

    k, kod = int(a.get("yuva") or 0), str(a.get("kod") or "")
    if not k:
        return "yuva numarası yok; sürücü kendi kapatacak"
    yuva.kapat(ayar, k)
    olay.yaz(ayar.durum_dizini, "saglik_temizlendi", tur="olu_isci", kod=kod.upper(), neden=neden, sonuc=f"yuva {k} boşaldı")
    if kod and denetci._kuyruga_al(ayar, kod):  # noqa: SLF001  sağlık turunun aynı işlemi
        olay.yaz(ayar.durum_dizini, "saglik_kuyruga", kod=kod.upper())
        return f"yuva {k} boşaltıldı, madde kuyruğa döndü"
    return f"yuva {k} boşaltıldı"


def _durmayan_surucu(ayar: Ayar, y: dict[str, Any], oldur: Callable[[int], None]) -> dict[str, str]:
    """Durdurma istendi, yürüyen iş yok ama sürücü hâlâ yaşıyor (ör. eş dalı sınıyor): istek yeniyse beklenir; eskiyse
    sürücü kapatılır, koşu "dur isteği" nedeniyle bitmiş yazılır (bekçi yeniden başlatmaz), işaret kalkar."""
    from . import kos, olay

    isaret = kos.dur_isareti(ayar)
    try:
        yas = time.time() - isaret.stat().st_mtime
    except OSError:
        yas = 0.0
    asama = str((y.get("asama") or {}).get("metin") or "aşama yok")
    if yas < DUR_GECIKME_SN:
        return {"kod": "", "karar": "bekliyor", "metin": f"durdurma isteği {_dk(yas)} önce yazıldı; sürücü şu an: {asama}",
                "eylem": f"dokunulmadı; {_dk(DUR_GECIKME_SN - yas)} sonra hâlâ durmadıysa Kontrol et sürücüyü kapatır"}
    pid = int((y.get("surucu") or {}).get("pid") or 0)
    oldur(pid)
    neden = f"dur isteği (kişi döndü) · Kontrol et: iş yokken {_dk(yas)} durmayan sürücü kapatıldı (pid {pid}, {asama})"
    olay.yaz(ayar.durum_dizini, "kos_sur_bitti", neden=neden[:200])
    olay.yaz(ayar.durum_dizini, "op_denetle", id="", karar="takildi", neden=neden[:200])
    with contextlib.suppress(OSError):
        isaret.unlink()
    metin = f"durdurma isteği {_dk(yas)} önce yazıldı, yürüyen iş yok, sürücü durmadı ({asama})"
    return {"kod": "", "karar": "takildi", "metin": metin,
            "eylem": "sürücü kapatıldı; koşu durdu (yarım iş yoktu)"}


def denetle(
    ayar: Ayar,
    y: dict[str, Any],
    liste: Callable[[], list[Surec]] = surecler,
    cpu: Callable[[int], float | None] = cpu_sn,
    bekle: Callable[[float], None] = time.sleep,
    oldur: Callable[[int], None] | None = None,
    yasiyor: Callable[[int], bool] | None = None,
) -> list[dict[str, str]]:
    """Bu makinenin ajanlarını denetler (`y` = `operasyon.yerel`). Döner: ajan başına {kod, karar, metin, eylem}.
    karar: `saglikli` | `calisiyor` | `bekliyor` | `durmus` | `takildi` | `bilinmiyor`."""
    from . import kos, olay

    oldur = oldur or kos._agac_oldur  # noqa: SLF001
    yasiyor = yasiyor or kos.yasiyor
    ajanlar = [a for a in y.get("ajanlar") or [] if not a.get("makine")]
    surucu = y.get("surucu") or {}
    if not surucu.get("var"):
        return [{"kod": "", "karar": "durmus", "metin": "koşu sürücüsü çalışmıyor", "eylem": "Başlat ile yeniden başlatılabilir"}]
    if not ajanlar and y.get("dur_istegi"):
        return [_durmayan_surucu(ayar, y, oldur)]
    if not ajanlar:
        return [{"kod": "", "karar": "saglikli", "metin": "sürücü çalışıyor, şu an yürüyen ajan yok", "eylem": "gerek yok"}]
    esik = takili_sn(ayar)
    spid = int(surucu.get("pid") or 0)
    kokler = {str(a.get("kod")): int(a.get("pid") or 0) or spid for a in ajanlar if a.get("durum") in ("sessiz", "surec_yok")}
    once: dict[int, float] = {}
    ilk: list[Surec] = []
    if kokler:
        ilk = liste()
        for kok in set(kokler.values()):
            for s in agac(ilk, kok):
                c = cpu(s[0])
                if c is not None:
                    once[s[0]] = c
        bekle(ORNEK_SN)
    son = liste() if kokler else []
    sonuc: list[dict[str, str]] = []
    for a in ajanlar:
        kod, durum, sessiz = str(a.get("kod") or ""), str(a.get("durum") or ""), float(a.get("sessiz_sn") or 0)
        if kod not in kokler:
            metin = {"asama": "sürücü aşamasında", "duraklatiliyor": "duraklatılıyor"}.get(durum, "araç / olay geliyor")
            sonuc.append({"kod": kod, "karar": "saglikli", "metin": metin, "eylem": "gerek yok"})
            continue
        kok = kokler[kod]
        isci_pid = int(a.get("pid") or 0)
        if durum == "surec_yok" or (isci_pid and not yasiyor(isci_pid)):
            sonuc.append({"kod": kod, "karar": "durmus", "metin": f"işçi süreci (pid {isci_pid}) bitmiş, yuva açık kalmış",
                          "eylem": _yuva_bosalt(ayar, a, f"pid {isci_pid} yaşamıyor (Kontrol et)")})
            continue
        ag = agac(son, kok)
        if not ag:
            sonuc.append({"kod": kod, "karar": "bilinmiyor", "metin": "süreç listesinde bulunamadı", "eylem": "dokunulmadı"})
            continue
        # tek madde kipinde kök sürücüdür: yalnız işçi (claude) dalı sayılır, sürücünün arka plan testi sayılmaz
        isci = [ag[0]] if isci_pid else [s for s in ag if s[1] == spid and s[2].lower().startswith(_ISCI_ADLARI)]
        ag_isci = [x for s in isci for x in agac(son, s[0])]
        ilk_pid = {x[0] for x in ilk}
        harcanan = 0.0
        for s in ag_isci:
            c = cpu(s[0])
            if c is not None:  # ilk anda olmayan süreç yeni doğmuş: bütün CPU'su bu aralıkta
                harcanan += c - once.get(s[0], c if s[0] in ilk_pid else 0.0)
        komut = sorted({s[2] for s in ag_isci if not s[2].lower().startswith(_ISCI_ADLARI) and s[2].lower() not in _YARDIMCI})
        ek = f" · alt süreç: {', '.join(komut[:4])}" if komut else ""
        if harcanan >= CPU_ESIK:
            ne = "uzun komut / test sürüyor" if komut else "süreç iş yapıyor (CPU), araç çıktısı vermiyor"
            sonuc.append({"kod": kod, "karar": "calisiyor", "metin": f"{_dk(sessiz)} sessiz ama çalışıyor: {ne}{ek}",
                          "eylem": "dokunulmadı; bitmesi bekleniyor"})
            continue
        if sessiz < esik:
            sonuc.append({"kod": kod, "karar": "bekliyor",
                          "metin": f"süreç yaşıyor, boşta ({_dk(sessiz)} sessiz): model cevabı ya da ağ bekleniyor olabilir{ek}",
                          "eylem": f"dokunulmadı; {_dk(esik - sessiz)} daha sessiz kalırsa Kontrol et işçiyi kapatır"})
            continue
        if not isci:
            sonuc.append({"kod": kod, "karar": "takildi", "metin": f"{_dk(sessiz)} sessiz ve boşta{ek}",
                          "eylem": "kapatılacak işçi süreci bulunamadı; Güvenli durdur ile koşuyu yeniden başlat"})
            continue
        for s in isci:
            oldur(s[0])
        olay.yaz(ayar.durum_dizini, "op_denetle", id=kod.lower(), karar="takildi", sessiz_sn=int(sessiz),
                 neden=f"{_dk(sessiz)} sessiz, CPU boşta; işçi kapatıldı (pid {', '.join(str(s[0]) for s in isci)})")
        sonuc.append({"kod": kod, "karar": "takildi", "metin": f"{_dk(sessiz)} sessiz ve CPU boşta: takılmış{ek}",
                      "eylem": "işçi kapatıldı; sürücü bunu deneme sayıp maddeyi yeniden dener"})
    with contextlib.suppress(OSError):
        for r in sonuc:
            if r["karar"] != "takildi":  # takıldı yukarıda ayrıntıyla yazıldı
                olay.yaz(ayar.durum_dizini, "op_denetle", id=r["kod"].lower(), karar=r["karar"], neden=r["metin"][:200])
    return sonuc


def ozet(sonuc: list[dict[str, str]]) -> str:
    return " · ".join(f"{r['kod'] + ': ' if r['kod'] else ''}{r['metin']} → {r['eylem']}" for r in sonuc)[:600]
