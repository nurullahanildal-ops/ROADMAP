"""Kanal bağlayıcısı (MOT-KOS-98a): yeni kutu sorusunu `[kanal] motor = "komut"` komutuna stdin JSON olarak verir.

Komut kutu kaydını (kimlik, proje, soru, oneri, secenekler …) tek JSON olarak stdin'den alır. Komut yoksa hiçbir şey olmaz;
komut çökerse, sıfırdan farklı çıkarsa ya da zaman aşarsa hata olay günlüğüne `kanal_hata` yazılır, soru kutuda durur.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

from . import kutu, olay
from .ayar import Ayar, kanal_komut
from .hata import YhHata
from .suzgec import duz_metin

ZAMAN_ASIMI = 30


def ntfy_metni(kayit: dict[str, Any]) -> str:
    """Telefon iletisi: soru, öneri, numaralı şıklar ve cevap komutu (bağlayıcısız yedek)."""
    satirlar = [str(kayit.get("soru", "")), "Bu karar senin; seçenekler aşağıda."]
    oneri = str(kayit.get("oneri", "") or "")
    if oneri:
        satirlar.append(f"Öneri: {oneri}")
    for i, sik in enumerate(kayit.get("secenekler") or [], 1):
        satirlar.append(f"{i}) {sik}")
    satirlar.append(f'Cevap: yh cevap {kayit.get("kimlik", "")} "<numara ya da metin>" --kanal telefon')
    return "\n".join(satirlar)


def _ntfy_yedek(ayar: Ayar, kayit: dict[str, Any]) -> bool:
    """Bağlayıcı yoksa ve `[kos] ntfy_konu` varsa soru ntfy ile gider; konu yoksa sessiz."""
    from . import kos

    if not kos.ntfy_konu(ayar):
        return False
    try:
        return bool(kos.ntfy_gonder(ayar, f"yh soru {kayit.get('kimlik', '')}", ntfy_metni(kayit)))
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "kanal_hata", kutu=kayit.get("kimlik"), hata=f"ntfy {type(e).__name__}"[:120])
        return False


def gonder(ayar: Ayar, kayit: dict[str, Any]) -> bool:
    """Kaydı kanal komutuna yollar. Gönderildiyse True; komut yok ya da hata varsa False (hata olaya yazılır)."""
    if ayar.vekil:  # MOT-BEY-12c: telefona düz metin gider; kutudaki kayıt (ve cevap eşleşmesi) değişmez
        sik = [duz_metin(str(x)) for x in kayit.get("secenekler") or []]
        kayit = {**kayit, "soru": duz_metin(str(kayit.get("soru", ""))), "secenekler": sik}
        if kayit.get("oneri"):
            kayit["oneri"] = duz_metin(str(kayit["oneri"]))
    try:
        komut = kanal_komut(ayar.ham)
    except YhHata as e:
        olay.yaz(ayar.durum_dizini, "kanal_hata", kutu=kayit.get("kimlik"), hata=str(e)[:120])
        return False
    if not komut:
        return _ntfy_yedek(ayar, kayit)
    try:
        r = subprocess.run(
            komut,
            input=json.dumps(kayit, ensure_ascii=False),
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=ZAMAN_ASIMI,
        )
    except (OSError, subprocess.SubprocessError) as e:
        olay.yaz(ayar.durum_dizini, "kanal_hata", kutu=kayit.get("kimlik"), hata=f"{type(e).__name__}: {e}"[:120])
        return False
    if r.returncode != 0:
        iz = (r.stderr or r.stdout or "").strip().splitlines()
        olay.yaz(
            ayar.durum_dizini,
            "kanal_hata",
            kutu=kayit.get("kimlik"),
            hata=f"çıkış {r.returncode}: {iz[-1] if iz else ''}"[:120],
        )
        return False
    return True


def ekle_ve_gonder(
    ayar: Ayar, soru: str, secenekler: list[str], oneri: str, madde: str = "", ajan: str = "", tur: str = ""
) -> dict[str, Any]:
    """Soruyu kutuya yazar; kayıt YENİYSE kanala yollar (aynı bekleyen soru ikinci kez gönderilmez). P23: `ara_adim`
    kişiye gitmez; işçinin ara kaydına not düşer ve `{"tur": "ara_adim", "yonlendirme": "ara_kayit", ...}` döner."""
    tur = kutu.tur_coz(tur)
    if tur == kutu.TUR_ARA:
        return ara_adim_notu(ayar, soru, madde, oneri or (secenekler[0] if secenekler else ""))
    once = {k.get("kimlik") for k in kutu.oku()}
    kayit = kutu.ekle(ayar.kok.name, ayar.kok, soru, secenekler, oneri, madde=madde, ajan=ajan, tur=tur)
    if kayit.get("kimlik") not in once:
        gonder(ayar, kayit)
    return kayit


def ara_adim_notu(ayar: Ayar, soru: str, madde: str, secim: str = "") -> dict[str, Any]:
    """P23: ara adım sorusu kişiye gitmez; maddenin ara kaydına (`ara.ekle`) not düşer, olay yazılır."""
    from . import ara

    metin = f"ara adım: {' '.join(soru.split())} → {kutu.ARA_NOTU}" + (f" (varsayılan: {secim})" if secim else "")
    kimlik = madde or "proje"
    ara.ekle(ayar, kimlik.lower(), madde or "-", metin)
    olay.yaz(ayar.durum_dizini, "soru", id=madde.lower() or None, neden="ara_adim: kişiye gitmedi, ara kayda yazıldı")
    return {"tur": kutu.TUR_ARA, "yonlendirme": "ara_kayit", "madde": madde, "soru": soru.strip(), "not": metin}
