"""Claude Code kancaları (TASARIM §6, §11.2, §12.7): SessionStart en çok 3 satır imleç; Stop kapatılmamış iş + bağlam tahmini.

Kancalar sessiz başarısız olur: proje `yh` kullanmıyorsa ya da hata olursa hiçbir şey basmaz, çıkış kodu 0.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

from . import saglayici
from .ayar import AYAR_ADI, yukle


def _girdi() -> dict[str, Any]:
    return saglayici.kanca_girdisi_oku()


def _kok(girdi: dict[str, Any]) -> Path | None:
    bas = Path(str(girdi.get("cwd") or Path.cwd()))
    for aday in (bas, *bas.parents):
        if (aday / AYAR_ADI).is_file():
            return aday
    return None


def _limit_tazele_baslat(ayar: Any, girdi: dict[str, Any]) -> None:
    """Yeni sohbette (`source: startup`) hesap başına limiti arka planda tazeler; oturumu bekletmez, sürücüde çalışmaz."""
    if os.environ.get("YH_KOS_SURUCU") or girdi.get("source", "startup") != "startup":
        return
    if not ayar.ham.get("kos", {}).get("limit_basta", True):
        return
    import subprocess

    giris = Path(__file__).resolve().parent.parent.parent / "yh.py"
    # yalnız CREATE_NO_WINDOW: DETACHED_PROCESS eklenirse yok sayılır ve claude pencere açar
    bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with contextlib.suppress(OSError):
        subprocess.Popen(  # noqa: S603
            [sys.executable, str(giris), "kos", "limit"],
            cwd=ayar.kok,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=bayrak,
            close_fds=True,
        )


def _karsilandi_yolu() -> Path:
    return saglayici.karsilandi_yolu()


def _bir_kez(anahtar: str) -> bool:
    """Bu anahtar için ilk çağrıda True (ve kaydeder), sonra False. Yazılamazsa False: tekrar tekrar sormaz."""
    yol = _karsilandi_yolu()
    try:
        v = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else []
        v = v if isinstance(v, list) else []
        if anahtar in v:
            return False
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps([*v, anahtar], ensure_ascii=False), encoding="utf-8", newline="\n")
    except (OSError, ValueError):
        return False
    return True


def _karsilama_yeni(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """MOT-HRT-4a: yh kurulu olmayan projede otomatik harita/plan tespiti ve amaca göre `/yh-kur` akışı."""
    if os.environ.get("YH_KOS_SURUCU") or girdi.get("source", "startup") != "startup":
        return None
    hedef = Path(str(girdi.get("cwd") or Path.cwd())).resolve()
    bas = str(hedef).lower()
    if bas == str(Path(tempfile.gettempdir()).resolve()).lower():  # geçici klasörün kökü proje değil
        return None
    from . import oto_kur

    t = oto_kur.tespit(hedef)
    # Boş / kodsuz rastgele klasörde yalnızca bir kez öner; gerçek (kod/git içeren) projede yh kurulana kadar tespit sürer.
    if t["proje_turu"] == "yeni" and not _bir_kez("kur:" + bas):
        return None
    eksik = ", ".join(t["eksik_dosyalar"]) or "—"
    tur_etiket = "yarım/mevcut proje" if t["proje_turu"] == "yarim" else "yeni proje"
    git_durum = "var" if t["git_var"] else "yok"
    metin = (
        f"yh bu projede kurulu değil ({tur_etiket} · kod={t['kod_sayisi']} · git={git_durum} · eksik: {eksik}).\n"
        "Başlamak için tek adım: `/yh-kur` yaz; kurulum yapılır, harita açılır.\n"
        f"[yh otomatik eylem — {t['durum']}]: {t['oto_eylem']}"
    )
    return {
        "systemMessage": f"yh: bu projede kurulu değil ({tur_etiket}) · /yh-kur",
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": f"[yh karşılama]\n{metin}",
        },
    }


def _karsilama(ayar: Any, h: Any, s: dict[str, int], girdi: dict[str, Any], acici: Any = None) -> list[str]:
    """MOT-HRT-4a: ilk oturumda 3 satır tanıtım + tek sonraki adım; haritayı açar. Sonraki oturumlarda boş döner."""
    if os.environ.get("YH_KOS_SURUCU") or girdi.get("source", "startup") != "startup":
        return []
    bayrak = ayar.durum_dizini / "karsilandi"
    if bayrak.exists():
        return []
    with contextlib.suppress(OSError):
        bayrak.write_text("1\n", encoding="utf-8", newline="\n")
    yeni = not s["biten"]
    with contextlib.suppress(Exception):  # MOT-BAS-22: ilk oturumun bulduğu sıradaki iş olaya yazılır
        from . import olay
        from .sira import imlec

        i = imlec(h)
        olay.yaz(ayar.durum_dizini, "ilk_oturum", oturum=saglayici.oturum_kimligi(girdi, False),
                 id=i.id if i else None, yarim=not yeni)
    with contextlib.suppress(Exception):
        from . import harita_sayfa

        dosya = harita_sayfa.yaz(ayar, h)
        harita_sayfa.ac(dosya, acici or harita_sayfa.ACICI)
    return [
        "yh: bu projeyi tanıyor: plan, harita ve devir kartı ile kaldığın yeri tutar.",
        "Harita tarayıcıda açıldı: nerede kaldık, sırada ne var, senden ne bekleniyor orada.",
        "Sonraki adım: " + ("yeni proje: `/yh` yaz, ilk soruları birlikte netleştirelim." if yeni
                            else "yarım proje: `/yh` yaz, kaldığın yerden sürelim."),
    ]


def baslangic(girdi: dict[str, Any]) -> dict[str, Any] | None:
    ana = _baslangic(girdi)
    cevap = None
    with contextlib.suppress(Exception):
        cevap = _cevap_baglami(girdi, "SessionStart")
    sonuc = _birlestir(ana, cevap)
    with contextlib.suppress(Exception):  # sürüm bakışı açılışı asla bozmaz
        sonuc = _surum_ekle(sonuc, girdi)
    return sonuc


def _surum_ekle(sonuc: dict[str, Any] | None, girdi: dict[str, Any]) -> dict[str, Any] | None:
    """EKL-KUR-9a (F-0066): yeni sohbette, yh kurulu olsun olmasın her projede, yh eskiyse kişiye tek satır.
    Yalnız gerçek SessionStart girdisinde (`hook_event_name`); sürücüde çalışmaz; bağlama eklenmez."""
    if os.environ.get("YH_KOS_SURUCU") or girdi.get("source", "startup") != "startup":
        return sonuc
    if girdi.get("hook_event_name") != "SessionStart":
        return sonuc
    from . import surum

    satir = surum.uyari()
    if not satir:
        return sonuc
    onceki = (sonuc or {}).get("systemMessage")
    return {**(sonuc or {}), "systemMessage": f"{onceki}\n{satir}" if onceki else satir}


def _eski_soru(ayar: Any, h: Any) -> str:
    from datetime import datetime

    from . import olay, soruyas

    kodlar = {m.id: m.kod for m in h.maddeler.values() if m.kutu == "?"}
    if not kodlar:
        return ""
    return soruyas.hatirlatma(soruyas.hesapla(olay.oku(ayar.durum_dizini)), kodlar, datetime.now().astimezone())


def _baslangic(girdi: dict[str, Any]) -> dict[str, Any] | None:
    from .beyin import kaldigimiz_yer
    from .gorunum import sayilar
    from .harita import Harita

    kok = _kok(girdi)
    if kok is None:
        return _karsilama_yeni(girdi)
    ayar = yukle(kok)
    _limit_tazele_baslat(ayar, girdi)
    with contextlib.suppress(OSError):  # MOT-KOS-3: yeni/temizlenen oturum önceki oturumun bağlam ölçümünü devralmaz
        (ayar.durum_dizini / "baglam.json").unlink(missing_ok=True)
    h = Harita.yukle(ayar)
    with contextlib.suppress(Exception):  # kurtarma izi açılışı asla bozmaz
        _kurtarma(ayar, h, girdi)
    yer = kaldigimiz_yer(ayar, h, "", imlece_al=False).splitlines()
    s = sayilar(h)
    ek = []
    if s["soru"]:
        ek.append(f"{s['soru']} soru")
    if s["acik_sorun"]:
        ek.append(f"{s['acik_sorun']} açık sorun")
    satirlar = [yer[0], next((x for x in yer[1:] if x.startswith(("Sıradaki", "Sırada"))), "")]
    diger = next((x.split(": ", 1)[1] for x in yer if x.startswith(("Öneri: ", "Diğer: "))), "")
    satirlar.append(
        f"{ayar.ad} %{100 * s['biten'] // s['toplam'] if s['toplam'] else 0}"
        + (f" · {' · '.join(ek)}" if ek else "")
        + " · /yh ile sürer"
        + (f" · diğer: {diger}" if diger else "")
    )
    hatir = ""
    with contextlib.suppress(Exception):  # MOT-VRM-20b: iki günden eski soru açılışta hatırlatılır
        hatir = _eski_soru(ayar, h)
    satirlar.append(hatir)
    eski = ""
    with contextlib.suppress(Exception):  # taşınan projenin eski kopyasından yazılmasın
        from .yerimi import yeni_kopya

        if yeni := yeni_kopya(ayar):
            eski = f"UYARI: bu klasör eski kopya, buraya yazma. Güncel kopya: {yeni}"
            satirlar.insert(0, eski)
    metin = "\n".join(x for x in satirlar if x)[:600]
    tanitim = _karsilama(ayar, h, s, girdi)
    from . import kur_git

    ilk = kur_git.sonu_ozeti_bir_kez(ayar, "ilk_kosu") if kur_git.ilk_kosu_mu(ayar) else []  # MOT-BAS-36c
    if ilk:  # ilk koşu sonu özeti kişiye görünür; bağlam 3 satır kalır
        tanitim = [*(tanitim or [f"yh: {metin.splitlines()[0][:200]}"]), *ilk]
    if hatir:  # eski soru kişiye de görünür
        tanitim = [*(tanitim or [f"yh: {metin.splitlines()[0][:200]}"]), f"yh: {hatir}"]
    if eski:  # eski kopya uyarısı kişiye de görünür
        tanitim = [eski, *(tanitim or [])]
    # tanıtım kişiye görünen systemMessage'a gider; bağlam (additionalContext) 3 satırlık imleç + otomatik eylem yönergesi taşır
    from . import oto_kur

    t = oto_kur.tespit(kok, ayar=ayar, sayim=s)
    oto = t["oto_eylem"]
    return {
        "systemMessage": "\n".join(tanitim) if tanitim else f"yh: {metin.splitlines()[0][:200]}",
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": f"[yh kaldığımız yer]\n{metin}\n[yh otomatik eylem — {t['durum']}]: {oto}",
        },
    }


def _kurtarma(ayar: Any, h: Any, girdi: dict[str, Any]) -> None:
    """MOT-BEY-9a (F-0049): sıkıştırmadan sonraki ilk açılış (`source: compact`) günlüğe `kurtarma` yazar: yürüyen madde
    ve ara kayıt yolu. Yalnız olay: imleç ve sıra değişmez. Kos sürücüsünde (`YH_KOS_SURUCU`) çalışmaz."""
    if os.environ.get("YH_KOS_SURUCU") or girdi.get("source") != "compact":
        return
    from . import ara, olay, sahiplik

    sid = saglayici.oturum_kimligi(girdi)
    m = sahiplik.benim(ayar, h, sid) or sahiplik.benim(ayar, h, "")
    yol = ara.ara_yolu(ayar, m.id) if m else None
    olay.yaz(
        ayar.durum_dizini,
        "kurtarma",
        oturum=sid or None,
        id=m.id if m else None,
        kod=m.kod if m else None,
        ara=(yol.relative_to(ayar.kok) if yol.is_relative_to(ayar.kok) else yol).as_posix() if yol and yol.is_file() else None,
    )


def _ilk_oturum_olc(ayar: Any, oturum: str, token: int) -> None:
    """MOT-BAS-22: ilk oturumun (karşılamada `ilk_oturum` yazılan) girdi token'ı; her Stop'ta yeni ölçüm eklenir."""
    from . import olay

    kayit = olay.oku(ayar.durum_dizini)
    ilk = next((k for k in kayit if k.get("olay") == "ilk_oturum"), None)
    if ilk is None or ilk.get("oturum") != oturum:
        return
    olay.yaz(ayar.durum_dizini, "ilk_oturum_olcum", oturum=oturum, id=ilk.get("id"), token=token)


def bitis(girdi: dict[str, Any]) -> dict[str, Any] | None:
    from . import sorgu
    from .devir import baglam_kaydet, baglam_kullanim, baglam_metni, baglam_olcumu
    from .harita import Harita
    from .hata import YhHata
    from .katman import maliyet_yaz

    kok = _kok(girdi)
    if kok is None or saglayici.alt_oturum_mu():
        return None  # sürücünün `claude -p` alt oturumu: ana sohbetin bağlam kaydına karışmaz (MOT-KOS-20a)
    ayar = yukle(kok)
    bayt = 0
    yol = girdi.get("transcript_path")
    if yol and Path(str(yol)).is_file():
        bayt = Path(str(yol)).stat().st_size
    h = Harita.yukle(ayar)
    from . import sahiplik

    # EKL-KUR-3d: bu oturumun ya da sahibi bilinmeyen (terminal) [/] işi; başka oturumunki değil
    yapilan = sahiplik.benim(ayar, h, saglayici.oturum_kimligi(girdi, False)) or sahiplik.benim(ayar, h, "")
    kul = baglam_kullanim(Path(str(yol))) if bayt else None
    token = kul[0] if kul else None
    # R-05: pencere ayarda ya da ayardaki model tahmininde yoksa yüzde bilinmiyor; bayttan kaba tahmin yazılmaz
    yuzde, kaynak = baglam_olcumu(ayar, kul[0], kul[1]) if kul else (None, "bilinmiyor")
    oturum = saglayici.oturum_kimligi(girdi, False)
    if bayt:
        # maliyet.jsonl'de yalnız bayt okunur (maliyet_ozet); None verilse bayttan yüzde uydururdu
        maliyet_yaz(ayar, bayt, oturum, yapilan.id if yapilan else "", yuzde=yuzde if yuzde is not None else 0)
        baglam_kaydet(ayar, yuzde, kaynak, bayt, oturum)  # maliyet_yaz'ın baglam.json'unu bilinen değerle ezer
    if token is not None:
        with contextlib.suppress(Exception):
            _ilk_oturum_olc(ayar, oturum, token)
    uyari = []
    if yapilan is not None:
        with contextlib.suppress(Exception):  # MOT-KOS-52b: model token harcamadan ara kayda değişen dosya + son test
            from . import ara, kos

            test = ara.son_test_izden(Path(str(yol))) if bayt else ""
            ara.mekanik(ayar, yapilan.id, yapilan.kod, kos.yazi_kaydi(ayar, yapilan.id) or [], test)
        uyari.append(f"{yapilan.kod} hâlâ [/]: bitti ise `yh bitti {yapilan.kod} --kanit …`")
    if yuzde is not None and yuzde >= int(ayar.ham.get("devir", {}).get("baglam_esigi", 50)):
        uyari.append(f"{baglam_metni(yuzde, kaynak)}: `yh devir` kartı YENİ sohbet önerir")
    try:
        if (o := sorgu.oneri(ayar, h)):
            uyari.append(o)
    except (OSError, ValueError, YhHata):
        pass
    if not uyari:
        return None
    return {"systemMessage": "yh: " + " · ".join(uyari)}


def _onay_dosyasi_mi(girdi: dict[str, Any], kok: Path) -> bool:
    """P09: araç bu projenin `kurallar/onay.md` dosyasına mı yazıyor (büyük / küçük harf ve bölü farkı sayılmaz)."""
    from .onay import DOSYA

    ti = girdi.get("tool_input")
    ham = ti.get("file_path") or ti.get("notebook_path") or ti.get("path") if isinstance(ti, dict) else None
    if not ham or not isinstance(ham, str):
        return False
    try:
        yol = Path(ham)
        if not yol.is_absolute():
            yol = Path(str(girdi.get("cwd") or Path.cwd())) / yol
        return str(yol.resolve()).casefold() == str((kok / DOSYA).resolve()).casefold()
    except (OSError, ValueError):
        return False


def _kok_disi(girdi: dict[str, Any], kok: Path) -> bool:
    """MOT-KOS-33: yazılan yol proje kökünün DIŞINDAYSA doğru (geçici klasör, scratchpad). Yol yoksa ya da çözülemezse
    yanlış: eski, sıkı davranış sürer."""
    ti = girdi.get("tool_input")
    if not isinstance(ti, dict):
        return False
    ham = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
    if not ham or not isinstance(ham, str):
        return False
    try:
        yol = Path(ham)
        if not yol.is_absolute():
            yol = Path(str(girdi.get("cwd") or Path.cwd())) / yol
        yol = yol.resolve()
        yol.relative_to(kok.resolve())
    except ValueError:
        return True
    except OSError:
        return False
    return False


def _isci_yazi_kaydet(girdi: dict[str, Any], kok: Path) -> None:
    """MOT-KOS-32a (F-0014): sürücü ortamında işçinin yazdığı yol, canlı maddenin kaydına eklenir (kök içindeyse)."""
    from . import kos

    ti = girdi.get("tool_input")
    ham = (ti.get("file_path") or ti.get("notebook_path") or ti.get("path")) if isinstance(ti, dict) else None
    if not ham or not isinstance(ham, str):
        return
    try:
        ayar = yukle(kok)
        m = kos.canli_oku(ayar).get("madde")
        if not isinstance(m, dict) or not m.get("id"):
            return
        yol = Path(ham)
        if not yol.is_absolute():
            yol = Path(str(girdi.get("cwd") or Path.cwd())) / yol
        goreli = yol.resolve().relative_to(ayar.kod_kok.resolve()).as_posix()
        kos.yazi_kaydet(ayar, str(m["id"]), goreli)
    except Exception:  # noqa: BLE001 — kayıt başarısızsa fark yöntemi sürer
        return


def _elle_yazi_kaydet(girdi: dict[str, Any], kok: Path) -> None:
    """MOT-KOS-50e (K-0139): elle oturumun açık maddesine yazdığı yol kaydedilir; `yh bitti` oto commit'i dosyayı buradan
    seçer (başka oturumun dosyası girmez)."""
    from . import koruma, kos

    ti = girdi.get("tool_input")
    ham = (ti.get("file_path") or ti.get("notebook_path") or ti.get("path")) if isinstance(ti, dict) else None
    if not ham or not isinstance(ham, str):
        return
    try:
        ayar = yukle(kok)
        kimlik = koruma.oturum_maddesi(ayar, saglayici.oturum_kimligi(girdi))
        if not kimlik:
            return
        yol = Path(ham)
        if not yol.is_absolute():
            yol = Path(str(girdi.get("cwd") or Path.cwd())) / yol
        kos.yazi_kaydet(ayar, kimlik, yol.resolve().relative_to(ayar.kod_kok.resolve()).as_posix())
    except Exception:  # noqa: BLE001 — kayıt başarısızsa oto commit dosyalar:: alanına düşer
        return


# MOT-KOS-100b (F-0057): dışa giden komut kalıpları. Ayardaki `[kurallar] dis_eylem_kaliplari` bunlara eklenir, çıkarmaz.
DIS_EYLEM_KALIPLARI = (
    r"(?<![\w.-])git(?:\.exe)?(?:\s+-[Cc]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*\s+(?:push|send-email)(?![\w-])",
    r"(?<![\w.-])gh(?:\.exe)?\s+(?:pr|issue|release|gist|repo)\s+(?:create|comment|merge|edit|close|delete|upload|review)\b",
    r"(?<![\w.-])(?:npm|pnpm|yarn|cargo|uv|poetry)(?:\.cmd|\.exe)?\s+publish\b",
    r"(?<![\w.-])twine(?:\.exe)?\s+upload\b",
    r"(?<![\w.-])docker(?:\.exe)?\s+push\b",
    r"(?<![\w.-])(?:curl|wget)(?:\.exe)?\s.*?(?<!\S)(?:(?:-X\s*|--request[\s=]+|--method=)(?i:post|put|patch|delete)\b"
    r"|-[a-zA-Z]*[dFT]|--data[\w-]*|--form[\w-]*|--json|--upload-file|--post-(?:data|file))",
    r"(?i)(?<![\w.-])(?:invoke-restmethod|invoke-webrequest|irm|iwr)\s.*?-method\s+(?:post|put|patch|delete)\b",
    r"(?i)(?<![\w.-])(?:send-mailmessage|sendmail|scp)(?:\.exe)?\s",
)
_KABUKLAR = ("bash", "sh", "zsh", "pwsh", "powershell", "cmd")


def _dis_parcalar(komut: str, derinlik: int = 0) -> list[str]:
    """Komutu tek tek komutlara böler. Boşluklu tırnaklı metin (mesaj, açıklama) taranmaz; `bash -c "…"` içi taranır."""
    from . import koruma

    sonuc: list[str] = []
    ters = chr(92)  # satır sonu ters bölüsü: devam eden satır tek komuttur
    for k in koruma._komutlar(komut.replace(ters + "\r\n", " ").replace(ters + "\n", " ")):
        kabuk = any(s.lstrip("$(").replace(ters, "/").split("/")[-1].lower().removesuffix(".exe") in _KABUKLAR for s in k)
        simgeler: list[str] = []
        for s in k:
            if not s.startswith(('"', "'")):
                simgeler.append(s)
                continue
            ic = s[1:-1]
            if not re.search(r"\s", ic):
                simgeler.append(ic)
                continue
            simgeler.append('""')
            if kabuk and derinlik < 3:
                sonuc += _dis_parcalar(ic, derinlik + 1)
        sonuc.append(" ".join(simgeler))
    return sonuc


# MOT-KOS-109: komut olay günlüğüne yazılır, günlük depoya girebilir; gizli değer biçimleri önce `***` olur.
_KOMUT_GIZLI = (
    re.compile(r"(?i)(\b(?:authorization|cookie|x-api-key)\s*:\s*)[^\"'\r\n]+"),
    re.compile(r"(?i)(\b(?:bearer|basic)\s+)[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(\b[a-zA-Z][\w+.-]*://)[^/\s\"']+(?=@)"),
    re.compile(r"((?<!\S)(?:-u|--user|--password|--token|--api-key|-p(?=\s))(?:\s+|=))(\"[^\"]*\"|'[^']*'|\S+)"),
    re.compile(r"(?i)([\w-]*(?:password|passwd|parola|secret|token|api[_-]?key)[\w-]*[\"']?\s*[:=]\s*[\"']?)[^\s\"'&,;}]+"),
)
KOMUT_AZAMI = 500


def _komut_kaydi(komut: str) -> str:
    """Kayda girecek komut: maskeli, tek satır, en çok KOMUT_AZAMI karakter. Maske kısaltmadan önce uygulanır."""
    from .guvenlik_paket import maskele

    for kalip in _KOMUT_GIZLI:
        komut = kalip.sub(lambda a: f"{a[1]}***", komut)
    komut = " ".join(maskele(komut).split())
    return komut if len(komut) <= KOMUT_AZAMI else komut[: KOMUT_AZAMI - 1] + "…"


def _dis_eylem_maddesi(ayar: Any) -> Any:
    """Bu işçinin yürüttüğü madde `tur:: dis_eylem` ve kişi onaylıysa o madde, değilse None."""
    from . import is_agaci, kos, sira
    from .harita import Harita

    if ayar.is_agaci:
        kimlik = (is_agaci.isaret_oku(ayar.is_agaci) or {}).get("kod")
    else:
        canli = kos.canli_oku(ayar).get("madde")
        kimlik = canli.get("id") if isinstance(canli, dict) else None
    if not kimlik:
        return None
    m = Harita.yukle(ayar).madde(str(kimlik))
    return m if sira.dis_eylem(m) and sira.onayli(m) else None


def _dis_eylem_nedeni(kok: Path, komut: str) -> str | None:
    """MOT-KOS-100b: sürücünün işçisi dış eylem kalıbına uyan komutu onaysız çalıştıramaz. Kapalı kalır: ayar, kalıp ya da
    onay okunamazsa komut reddedilir. MOT-DVR-3b: veri silen DB ve üretim işaretli komut aynı kapıdan, aynı tek onayla geçer."""
    from . import koruma

    if os.environ.get("YH_KOS_SURUCU") != "1":
        return None
    try:
        ayar = yukle(kok)
        ek = ayar.ham.get("kurallar", {}).get("dis_eylem_kaliplari", [])
        if not isinstance(ek, list) or not all(isinstance(k, str) and k.strip() for k in ek):
            raise ValueError("[kurallar] dis_eylem_kaliplari boş olmayan yazılardan liste olmalı")
        kaliplar = [re.compile(k) for k in (*DIS_EYLEM_KALIPLARI, *ek)]
        parcalar = _dis_parcalar(komut)
        dis = sum(1 for p in parcalar if any(k.search(p) for k in kaliplar))
        veri = [x for x in koruma.veri_riskleri(komut) if x]
        sayi = max(dis, len(veri))  # `npm publish --env=production` tek eylemdir
        if not sayi:
            return None
        m = _dis_eylem_maddesi(ayar)
        if m is not None and sayi > 1:  # onay harcanmaz: komut ayrılıp tek eylemle yeniden denenir
            return "yh: tek onay tek dış eylem (F-0057); komutta birden çok dış eylem var, hiçbiri çalışmadı. Ayır."
        if m is not None:
            from . import olay, onaytur

            if onaytur.dis_onay_kullan(ayar, m.id):  # MOT-KOS-100c: onay bu komuta harcanır
                olay.yaz(ayar.durum_dizini, "dis_eylem_komut", id=m.id, komut=_komut_kaydi(komut))  # MOT-KOS-109
                return None
    except Exception as e:  # noqa: BLE001 — kapı okunamıyorsa açılmaz
        ipucu = " Ayarı Edit / Write aracıyla düzelt." if isinstance(e, tomllib.TOMLDecodeError) else ""
        return f"yh: dış eylem kapısı denetlenemedi ({type(e).__name__}: {e}); komut çalışmaz.{ipucu}"[:400]
    if veri and not dis:
        return (
            f"{koruma.veri_nedeni(veri[0])} Dış eylem kapısı: komutu başka yoldan deneme; "
            '`yh sor --kisiye "<hedef ve komut>" --dugum KOD` ile sor ve dur.'
        )
    return (
        "yh: dış eylem (yayın, paylaşım, para, hesap, gönderim) kişi onayı olmadan çalışmaz (F-0057). Komutu başka "
        'yoldan deneme; `yh sor --kisiye "<hedef ve içerik>" --dugum KOD` ile sor ve dur.'
    )


def _yarim_nedeni(kok: Path, komut: str) -> tuple[str, str, str] | None:
    """MOT-DVR-3a/3b: yarım hatta düz dal değiştirme / `clean`, veri silen DB ve üretim işaretli komut. (karar, olay,
    neden): elle sohbette kişiye tek onay (`ask`), sürücü işçisinde dal komutu red; işçinin veri komutu dış eylem
    kapısında karara bağlanır. Harita okunamazsa yarım hat varsayılır: kapı kendiliğinden açılmaz."""
    from . import koruma

    surucu = os.environ.get("YH_KOS_SURUCU") == "1"
    dal = koruma.dal_degistiren(komut)
    veri = None if surucu else next((x for x in koruma.veri_riskleri(komut) if x), None)
    if not dal and not veri:
        return None
    try:
        if not koruma.yarim_hatta(yukle(kok)):
            return None
    except Exception:  # noqa: BLE001 — kapı okunamıyorsa açılmaz
        pass
    karar = "deny" if surucu else "ask"
    nedenler = [koruma.yarim_nedeni(dal)] if dal else []
    if veri:
        nedenler.append(koruma.veri_nedeni(veri))
    olay_adi = "git_red" if surucu else "git_onay" if dal else "veri_onay"
    return karar, olay_adi, " ".join(nedenler)


def git(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse (Bash / PowerShell), MOT-KOS-50b (K-0141): yh projesinde paylaşılan çalışma ağacını geri alan ya da
    silen git komutu (stash, checkout --, restore, reset --hard, clean -f) reddedilir; güvenli yol söylenir.
    MOT-KOS-100b: işçinin onaysız dış eylem komutu da burada reddedilir.
    MOT-DVR-3a: yarım hatta düz `checkout` / `switch` / `clean` tek onaya düşer, işçide reddedilir.
    MOT-DVR-3b: veri silen DB / üretim işaretli komut işçide dış eylem gibi tek onaylı, yarım hatta sohbette `ask`."""
    from . import koruma

    if girdi.get("tool_name") not in (None, "Bash", "PowerShell"):
        return None
    kok = _kok(girdi)
    ti = girdi.get("tool_input")
    komut = ti.get("command") if isinstance(ti, dict) else None
    if kok is None or not isinstance(komut, str):
        return None
    karar, olay_adi, neden = "deny", "git_red", koruma.red_nedeni(komut)
    if not neden:
        olay_adi, neden = "ayar_red", koruma.ayar_yazma_nedeni(komut)
    if not neden:
        olay_adi, neden = "onay_red", koruma.onay_yazma_nedeni(komut)  # P09
    if not neden:
        olay_adi, neden = "dis_eylem_red", _dis_eylem_nedeni(kok, komut)
    if not neden and (yarim := _yarim_nedeni(kok, komut)):  # en sonda: red varken onay sorulmaz
        karar, olay_adi, neden = yarim
    if not neden:
        return None
    try:
        from . import olay

        olay.yaz(yukle(kok).durum_dizini, olay_adi, komut=_komut_kaydi(komut)[:200], surucu=bool(os.environ.get("YH_KOS_SURUCU")))
    except Exception:  # noqa: BLE001 — olay yazılamasa da red geçerli
        pass
    return {
        "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": karar, "permissionDecisionReason": neden}
    }


def _bilgi_yolu(girdi: dict[str, Any], ayar: Any) -> str | None:
    """MOT-KOS-32c: yazılan yol fikir ya da karar klasörünün altındaysa kökten göreli yolu, değilse None."""
    from . import bilgi

    ti = girdi.get("tool_input")
    ham = (ti.get("file_path") or ti.get("notebook_path") or ti.get("path")) if isinstance(ti, dict) else None
    if not ham or not isinstance(ham, str):
        return None
    try:
        yol = Path(ham)
        if not yol.is_absolute():
            yol = Path(str(girdi.get("cwd") or Path.cwd())) / yol
        yol = yol.resolve()
        for tur in ("fikir", "karar"):
            try:
                yol.relative_to(bilgi.klasor(ayar, tur).resolve())
            except ValueError:
                continue
            return yol.relative_to(ayar.kok.resolve()).as_posix()
    except (OSError, ValueError):
        return None
    return None


def yazma(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse (Edit / Write / NotebookEdit), MOT-KOS-31: zincir başka yerde sürerken bu sohbet aynı ağaca yazmasın
    (sürücünün maddesi yazma sınırına takılır, iki hesap aynı işi yapar). Yaşayan sürücü varsa ya da kaydedilmemiş taze
    madde başka oturumdaysa yazma reddedilir. Sürücünün kendi alt oturumu (`YH_KOS_SURUCU`) ve zinciri yürüten sohbet geçer."""
    from . import kos

    kok = _kok(girdi)
    if kok is None:
        return None
    if _onay_dosyasi_mi(girdi, kok):  # P09: işçi de sohbet de araçla yazamaz; yalnız `yh onay degistir`
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "yh: `kurallar/onay.md` onay kurallarıdır; Claude araçlarıyla yazılmaz. Kişi kendi "
                "terminalinde `yh onay degistir <eylem> <sor|sorma>` çalıştırır.",
            }
        }
    if os.environ.get("YH_KOS_SURUCU"):
        _isci_yazi_kaydet(girdi, kok)
        return None
    if _kok_disi(girdi, kok):
        return None
    _elle_yazi_kaydet(girdi, kok)
    ayar = yukle(kok)
    v = kos.canli_oku(ayar)
    if not v or kos.canli_bayat(ayar):
        return None
    neden = ""
    s = v.get("surucu")
    m = v.get("madde")
    oturum = saglayici.oturum_kimligi(girdi)
    if isinstance(s, dict):
        neden = f"gece sürücüsü çalışıyor (pid {s.get('pid')}, hesap {s.get('hesap') or '?'})"
    elif isinstance(m, dict) and not m.get("kapandi") and m.get("oturum") and oturum and m.get("oturum") != oturum:
        neden = f"{m.get('kod')} başka sohbette sürüyor (hesap {m.get('hesap') or '?'}, oturum {str(m.get('oturum'))[:8]})"
    if not neden:
        return None
    bilgi_yolu = _bilgi_yolu(girdi, ayar)
    if bilgi_yolu is not None:
        # MOT-KOS-32c (F-0014): fikir ve karar yazısı engellenmez; sıraya alındı olarak kaydedilir, kişiye söylenir.
        from . import olay

        olay.yaz(ayar.durum_dizini, "kos_kuyruk_ekle", dosya=bilgi_yolu, komut="yazi")
        return {
            "systemMessage": f"yh: {neden}; {bilgi_yolu} engellenmedi, sıraya alındı. Sürücünün commit'i yalnız maddenin "
            "dosyalarını alır; bu yazı sonra ayrı commit'lenir.",
        }
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"yh: {neden}; aynı ağaca yazılırsa o madde yazma sınırına takılır. Bitmesini bekle "
            "ya da zinciri durdur (yh kos durum).",
        }
    }


_ARA_KOMUT = re.compile(
    r"^\s*(?:(?:py|python3?)(?:\s+-3(?:\.\d+)?)?\s+-m\s+yolharitasi|yh)\s+(?:--kok\s+\S+\s+)?(?P<fiil>ara|devam|duraklat)(?:\s|$)"
)


def _ara_fiil(girdi: dict[str, Any]) -> str:
    """Bash / PowerShell komutu tek bir `yh ara|devam|duraklat …` ise fiil, değilse boş (zincir, boru, komut değiştirme yok)."""
    if girdi.get("tool_name") not in ("Bash", "PowerShell"):
        return ""
    ti = girdi.get("tool_input")
    komut = ti.get("command") if isinstance(ti, dict) else None
    eslesme = _ARA_KOMUT.match(komut) if isinstance(komut, str) else None
    if eslesme is None or not isinstance(komut, str):
        return ""
    acik = re.sub(r"\"[^\"]*\"|'[^']*'", "", komut)
    return "" if re.search(r"[;&|`\n\r<>]|\$\(", acik) else eslesme.group("fiil")


def _duraklatilan_isci_mi(ayar: Any, girdi: dict[str, Any]) -> bool:
    """Bu oturum duraklatılan maddeyi mi yürütüyor: sürücünün açtığı işçi (YH_KOS_SURUCU=1, alt ajanları dahil) ya da
    maddeyi sohbette başlatan oturum. Önceden her oturum kilitleniyordu: kişinin sohbeti de hiçbir araç çalıştıramıyordu."""
    from . import duraklat as dur
    from . import koruma

    if os.environ.get("YH_KOS_SURUCU") == "1":
        return True
    sid = saglayici.oturum_kimligi(girdi)
    kimlik = koruma.oturum_maddesi(ayar, sid) if sid else None
    return bool(kimlik) and dur.duraklatildi_mi(ayar, kimlik or "")


def duraklat(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse (tüm araçlar, alt ajan dahil), MOT-HRT-37b (F-0035): duraklatılmış madde varken `yh ara` / `yh devam`
    dışındaki her araç reddedilir; ilerleme ara kayda yazılsın, sonra işçi dursun."""
    from . import duraklat as dur

    kok = _kok(girdi)
    if kok is None:
        return None
    ayar = yukle(kok)
    if not dur.duraklatildi_mi(ayar) or _ara_fiil(girdi):
        return None
    if not _duraklatilan_isci_mi(ayar, girdi):
        return None  # başka sohbet (kişi, ikinci ajan) kilitlenmez; işaret yalnız o maddeyi yürüten oturumu durdurur
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "yh: madde duraklatıldı. Başka araç çalışmaz; yalnız ilerlemeyi yaz: "
            'yh ara KOD "yapılan" [--sirada "sıradaki"]. Sonra dur.',
        }
    }


def duraklat_sonra(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """PostToolUse (Bash / PowerShell), MOT-HRT-37b: duraklatılmışken `yh ara` kaydı yazıldı; oturum durur (continue: false)."""
    from . import duraklat as dur

    kok = _kok(girdi)
    if kok is None or not dur.duraklatildi_mi(yukle(kok)):
        return None
    if _ara_fiil(girdi) != "ara" or not _duraklatilan_isci_mi(yukle(kok), girdi):
        return None
    return {"continue": False, "stopReason": "yh: ara kayıt yazıldı, madde duraklatıldı. Devam için yh devam KOD."}


def kapanis(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """SessionEnd (EKL-KUR-3d): bu oturumun `[/]` işi varsa `oturum_kapandi` yazılır; o iş artık başka oturumca devralınır."""
    from . import olay, sahiplik
    from .harita import Harita

    kok = _kok(girdi)
    sid = saglayici.oturum_kimligi(girdi)
    if kok is None or not sid:
        return None
    ayar = yukle(kok)
    m = sahiplik.benim(ayar, Harita.yukle(ayar), sid)
    if m is not None:
        olay.yaz(ayar.durum_dizini, sahiplik.KAPANDI, oturum=sid, id=m.id, neden=str(girdi.get("reason") or "") or None)
    return None


TETIKLER = ("manual", "auto")


def sikistirma(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """PreCompact (MOT-VRM-4b, R-06): sohbet sıkıştırılmadan önce yürüyen `[/]` işin ara kaydı model çağırmadan yazılır
    (Stop'un mekanik adımıyla aynı: değişen dosyalar + kayıttaki son test satırı; aynı içerik ikinci kez yazılmaz) ve
    `sikistirma` olayı düşer. Sıkıştırmayı hiçbir zaman engellemez; bozuk girdide sessiz çıkar. Yalnız `session_id`,
    `transcript_path`, `cwd` ve varsa `trigger` okunur."""
    from . import ara, kos, olay, sahiplik
    from .harita import Harita

    kok = _kok(girdi)
    if kok is None:
        return None
    ayar = yukle(kok)
    sid = saglayici.oturum_kimligi(girdi)
    h = Harita.yukle(ayar)
    m = sahiplik.benim(ayar, h, sid) or sahiplik.benim(ayar, h, "")
    tetik = girdi.get("trigger") if girdi.get("trigger") in TETIKLER else None
    olay.yaz(ayar.durum_dizini, "sikistirma", oturum=sid or None, id=m.id if m else None, tetik=tetik)
    if m is None:
        return None
    yol = girdi.get("transcript_path")
    test = ara.son_test_izden(Path(str(yol))) if yol and Path(str(yol)).is_file() else ""
    once = len(ara.oku(ayar, m.id))
    ara.mekanik(ayar, m.id, m.kod, kos.yazi_kaydi(ayar, m.id) or [], test)
    if len(ara.oku(ayar, m.id)) == once:  # yazılacak yeni bir şey yoktu (aynı içerik tekrar yazılmaz)
        return None
    return {"systemMessage": f"yh: sıkıştırma öncesi {m.kod} ara kaydı yazıldı (model çağrısı yok)"}


def _ikinci_istem(ayar: Any, girdi: dict[str, Any]) -> bool:
    """MOT-KOS-41b: ikinci ajan istemi koşuyu durdurmaz: `/yh-ikinci …` istemi ya da `[/]` işi olan oturumun (ikinci
    işin sahibi; sürücünün maddeleri oturumsuz başlar) istemleri. Okunamazsa False (eski davranış: dur)."""
    if str(girdi.get("prompt") or "").lstrip().startswith("/yh-ikinci"):
        return True
    sid = saglayici.oturum_kimligi(girdi)
    if not sid:
        return False
    from . import sahiplik
    from .harita import Harita

    try:
        return sahiplik.benim(ayar, Harita.yukle(ayar), sid) is not None
    except Exception:
        return False


def _istek_kos(girdi: dict[str, Any]) -> dict[str, Any] | None:
    """UserPromptSubmit (MOT-KOS-36c): kos kipinde canlı sürücü varken kişi yazarsa dur isteği yazılır (eldeki madde biter,
    koşu durur). Sürücünün kendi alt oturumu (`YH_KOS_SURUCU`), gece kipi, ölü / bayat sürücü, boş istem ve ikinci
    ajan istemi (MOT-KOS-41b) dokunmaz."""
    from . import kos

    if os.environ.get("YH_KOS_SURUCU") or not str(girdi.get("prompt") or "").strip():
        return None
    kok = _kok(girdi)
    if kok is None:
        return None
    ayar = yukle(kok)
    v = kos.canli_oku(ayar)
    s = v.get("surucu")
    if not isinstance(s, dict) or s.get("kip") != "kos" or kos.canli_bayat(ayar):
        if isinstance(s, dict) and not kos.canli_bayat(ayar):
            return None  # canlı gece sürücüsü: özet sürücü bitince
        with contextlib.suppress(Exception):  # MOT-KOS-36d: sürücü durmuş, kişinin ilk isteğinde bir kez özet
            if ozet := kos.sen_yokken(ayar):
                return {"systemMessage": f"yh: {ozet}", "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": f"[yh] Yanıtına şu özetle başla (tek satır, düz Türkçe): {ozet}"}}
        return None
    if _ikinci_istem(ayar, girdi):
        return None
    kos.dur_iste(ayar)
    return {"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": "[yh] koşu sürücüsü çalışıyordu: dur isteği yazıldı, eldeki madde bitince durur.",
    }}


CEVAP_ILETILDI = "cevap_iletildi.json"
CEVAP_YASI_GUN = 3
CEVAP_EN_COK = 5


def _haritadan_cevap(ayar: Any, girdi: dict[str, Any]) -> str | None:
    """MOT-HRT-15d: haritadan (ya da `yh cevap` ile) verilmiş, Claude'a henüz iletilmemiş kişi cevapları; her cevap bir kez.
    Sürücünün alt oturumu almaz (cevap kişinin sohbetine gider). Okunamazsa sessiz."""
    if os.environ.get("YH_KOS_SURUCU"):
        return None
    from datetime import datetime, timedelta

    from . import bilgi, olay

    yol = ayar.durum_dizini / CEVAP_ILETILDI
    try:
        v = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else []
        iletildi = {str(x) for x in v} if isinstance(v, list) else set()
    except (OSError, ValueError):
        iletildi = set()
    sinir = datetime.now().astimezone() - timedelta(days=CEVAP_YASI_GUN)
    bekleyen: list[str] = []
    for o in olay.oku(ayar.durum_dizini):
        kid = str(o.get("karar") or "")
        if o.get("olay") != "cevap" or not kid or kid in iletildi or kid in bekleyen:
            continue
        try:
            if datetime.fromisoformat(str(o.get("zaman"))) < sinir:
                iletildi.add(kid)  # eski cevap sohbete artık düşmez
                continue
        except ValueError:
            continue
        bekleyen.append(kid)
    if not bekleyen:
        return None
    satirlar = []
    for kid in bekleyen[-CEVAP_EN_COK:]:
        with contextlib.suppress(Exception):
            k = bilgi.kararlar_bul(ayar, kid)
            satirlar.append(f"haritadan cevap: {k.soru.strip()[:200]} -> {k.cevap.strip()[:300]} ({k.id})")
    iletildi.update(bekleyen)
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(sorted(iletildi), ensure_ascii=False), encoding="utf-8", newline="\n")
    except OSError:
        return None  # işaret yazılamazsa her istemde tekrar etmesin
    return "\n".join(satirlar) or None


def _cevap_baglami(girdi: dict[str, Any], olay_adi: str) -> dict[str, Any] | None:
    kok = _kok(girdi)
    if kok is None:
        return None
    metin = _haritadan_cevap(yukle(kok), girdi)
    if not metin:
        return None
    ek = f"[yh] Kişi soruna haritadan cevap verdi:\n{metin}"
    return {"hookSpecificOutput": {"hookEventName": olay_adi, "additionalContext": ek}}


def _birlestir(a: dict[str, Any] | None, b: dict[str, Any] | None) -> dict[str, Any] | None:
    if not a or not b:
        return a or b
    ha, hb = a.get("hookSpecificOutput", {}), b.get("hookSpecificOutput", {})
    ek = "\n".join(x for x in (ha.get("additionalContext"), hb.get("additionalContext")) if x)
    return {**a, "hookSpecificOutput": {**ha, "additionalContext": ek}}


def istek(girdi: dict[str, Any]) -> dict[str, Any] | None:
    cevap = None
    with contextlib.suppress(Exception):
        if str(girdi.get("prompt") or "").strip():
            cevap = _cevap_baglami(girdi, "UserPromptSubmit")
    return _birlestir(_istek_kos(girdi), cevap)


def main(argv: list[str]) -> int:
    olay_adi = argv[0] if argv else ""
    try:
        girdi = _girdi()
        islev = {
            "baslangic": baslangic,
            "bitis": bitis,
            "yazma": yazma,
            "git": git,
            "duraklat": duraklat,
            "duraklat_sonra": duraklat_sonra,
            "kapanis": kapanis,
            "istek": istek,
            "sikistirma": sikistirma,
        }.get(olay_adi)
        cikti = islev(girdi) if islev else None
    except Exception:  # noqa: BLE001 — kanca oturumu asla bozmaz
        return 0
    if cikti:
        sys.stdout.buffer.write(json.dumps(cikti, ensure_ascii=False).encode("utf-8"))
    return 0
