"""Toplama önerisi (MOT-BAS-33a, F-0027): kalem başına öneri + neden; ölü ve kopya kod haritaya madde olur.

Öneri yalnız öneridir: hiçbir şey silinmez ya da birleşmez; karar kişide (`yh toplama onay|ret`), uygulama MOT-BAS-34'te.
Kurallar sade ve belirlidir (model çağrısı yok); belirsiz kalan her kalem `kisiye` gider.

- `birlestir`: işi ana dala kat (dal, ileri sarılabilen ya da yeni, ayrık uçlu iş).
- `tasi`: ana kodda olmayan işi kalıcı yere al (stash / commit'siz iş / yedek klasördeki yeni dosya).
- `arsivle_sil`: içi zaten ana kodda; arşiv etiketi + yedek sonrası silinir.
- `dondur`: eski ve ana dalın çok gerisinde; dokunma, işaretle.
- `kisiye`: kural karar veremiyor; ölü kodda güven düşük ya da ad başka yerde metin olarak geçiyor.
"""

from __future__ import annotations

import json
import os
from typing import Any

from . import toplama
from .ayar import Ayar
from .hata import YhHata
from .toplama_olu import GUVEN_ESIGI

ESKI_GUN = 180  # bu yaştan eski, birleşmemiş dal donar
COK_GERIDE = 200  # ana dalın bu kadar commit gerisindeki dal çatışır: kişiye
MADDE_TURLERI = ("olu_kod", "kopya_kod")


def _dal(d: dict[str, Any]) -> tuple[str, str]:
    b = d.get("birlesme", "")
    if not b:
        return "kisiye", "ana dal bulunamadı, kıyas yapılamadı"
    if b == "birlesmis":
        return "arsivle_sil", "tüm commit'leri ana dalda; etiketle yedeklenip silinebilir"
    if b == "icerik_anada":
        return "arsivle_sil", "içeriği ana dalda (squash / rebase ile girmiş); etiketle yedeklenip silinebilir"
    if d.get("yer") == "ayrik":
        return "birlestir", "hiçbir dalda değil, kaybolabilir; önce dala bağlanıp ana dala katılır"
    yas = d.get("yas_gun")
    if yas is not None and yas >= ESKI_GUN:
        return "dondur", f"{yas} gündür dokunulmamış, ana dalın {d.get('geride', 0)} commit gerisinde"
    if d.get("geride", 0) >= COK_GERIDE:
        return "kisiye", f"ana dalın {d['geride']} commit gerisinde, çatışma olası"
    if d.get("geride", 0) == 0:
        return "birlestir", f"{d.get('onde', 0)} yeni commit, ana dalın ucundan ayrılıyor; çatışmasız katılır"
    return "birlestir", f"{d.get('onde', 0)} yeni commit var; katılınca taban testi çalışır, kırmızıysa geri alınır"


def _stash(s: dict[str, Any]) -> tuple[str, str]:
    if not s.get("dosya_sayisi"):
        return "arsivle_sil", "içinde dosya yok"
    if s.get("taban_anada"):
        return "tasi", "tabanı ana dalda; ayrı bir dala commit olarak alınır"
    return "kisiye", "tabanı ana dalda değil; uygulanınca çatışabilir"


def _worktree(w: dict[str, Any]) -> tuple[str, str]:
    if w.get("kilitli"):
        return "kisiye", "worktree kilitli"
    if w.get("commitsiz"):
        return "tasi", f"{w['commitsiz']} commit'siz dosya var; önce commit'e alınır"
    if w.get("onde"):
        return "birlestir", f"{w['onde']} commit ana dalda yok; dalı katılır"
    if w.get("budanabilir"):
        return "arsivle_sil", "klasörü yok, kayıt budanır"
    return "arsivle_sil", "içinde yeni iş yok"


def _kopya_klasor(k: dict[str, Any]) -> tuple[str, str]:
    if not k.get("dosya_sayisi"):
        return "arsivle_sil", "boş klasör"
    if k.get("farkli"):
        return "kisiye", f"{k['farkli']} dosya ana koddan farklı; hangisinin güncel olduğu bilinmeli"
    if k.get("yok"):
        return "tasi", f"{k['yok']} dosya ana kodda yok; taşınır, kalanı atılır"
    return "arsivle_sil", "tüm dosyalar ana kodda aynı"


def _olu(a: dict[str, Any]) -> tuple[str, str]:
    """Silme yalnız her bulgu yüksek güvenli ve izsizse önerilir; bilgi eksikse de sorulur (MOT-DVR-15b)."""
    if "izli" not in a or "en_az_guven" not in a:
        return "kisiye", "güven bilgisi yok; envanter yeniden çalışmalı (yh toplama-olu)"
    if a["izli"]:
        return "kisiye", f"{a['izli']} bulgunun adı başka yerde metin olarak geçiyor; adla çağrılıyor olabilir"
    if a["en_az_guven"] < GUVEN_ESIGI:
        return "kisiye", f"güven düşük (%{a['en_az_guven']}, eşik %{GUVEN_ESIGI}); kullanılıyor olabilir"
    neden = "güven yüksek, adı başka yerde geçmiyor; dosya başına tek commit, geri alma yolu mesajda"
    return "arsivle_sil", neden


def oneri(kalem: dict[str, Any]) -> tuple[str, str]:
    """Bir kalem için `(öneri, neden)`. Bilinmeyen tür ya da eksik veri: `kisiye`."""
    tur = kalem.get("tur")
    a = kalem.get("ayrinti")
    a = a if isinstance(a, dict) else {}
    try:
        if tur == "dal":
            return _dal(a)
        if tur == "stash":
            return _stash(a)
        if tur == "worktree":
            return _worktree(a)
        if tur == "commitsiz":
            return "tasi", "commit'lenmemiş iş; kaybolmasın diye dala commit olarak alınır"
        if tur == "kopya_klasor":
            return _kopya_klasor(a)
        if tur == "olu_kod":
            return _olu(a)
        if tur == "kopya_kod":
            return "kisiye", "aynı kod birkaç yerde; ortak yere çıkarmak tasarım kararı"
    except (KeyError, TypeError):
        pass
    return "kisiye", "kural karar veremedi"


def _oku(ayar: Ayar) -> dict[str, Any]:
    veri = toplama._json(toplama.veri_yolu(ayar))
    if not isinstance(veri, dict) or not isinstance(veri.get("kalemler"), list):
        raise YhHata("toplama.json yok: önce envanter çalışmalı (yh toplama-envanter, -kopya, -olu, -kopyakod)")
    return veri


def _yaz(ayar: Ayar, veri: dict[str, Any]) -> None:
    yol = toplama.veri_yolu(ayar)
    gecici = yol.with_name(yol.name + f".{os.getpid()}.tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    os.replace(gecici, yol)


def oner(ayar: Ayar) -> dict[str, Any]:
    """`toplama.json` kalemlerine öneri + neden yazar (her çalıştırmada yeniden). Kişinin kararı ayrı dosyada, dokunulmaz."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde öneri yazılmaz")
    veri = _oku(ayar)
    say: dict[str, int] = {}
    for k in veri["kalemler"]:
        if not isinstance(k, dict):
            continue
        k["oneri"], k["neden"] = oneri(k)
        say[k["oneri"]] = say.get(k["oneri"], 0) + 1
    _yaz(ayar, veri)
    return {"sayi": say, "kalemler": [k for k in veri["kalemler"] if isinstance(k, dict)]}


def _baslik(k: dict[str, Any]) -> str:
    if k["tur"] == "olu_kod":
        return f"Ölü kod temizle: {k['ad']}"
    return f"Kopya kod azalt: {k['ad']}"


def _sade(k: dict[str, Any]) -> str:
    if k["tur"] == "olu_kod":
        return "Kullanılmayan kod bulundu; kişi onaylarsa silinir, geri alınabilir."
    return "Aynı kod birkaç yerde yazılmış; tek yere toplanıp toplanmayacağına kişi karar verir."


def maddeler(ayar: Ayar, alan: str) -> list[tuple[str, str]]:
    """Ölü ve kopya kod kalemlerinden haritaya madde açar; açılan kalemin `madde` alanına kod yazılır (ikinci kez açılmaz).

    Dönen: `[(kalem_no, madde_kodu)]`."""
    if ayar.salt_okuma:
        raise YhHata("okuma kipinde madde açılmaz")
    from . import islem

    veri = _oku(ayar)
    acilan: list[tuple[str, str]] = []
    for k in veri["kalemler"]:
        if not isinstance(k, dict) or k.get("tur") not in MADDE_TURLERI or k.get("madde"):
            continue
        kod = islem.ekle(ayar, alan, _baslik(k), alanlar={"sade": _sade(k)})
        k["madde"] = kod
        acilan.append((str(k.get("id")), kod))
        _yaz(ayar, veri)  # her maddeden sonra: yarıda kesilse çift açılmaz
    return acilan


def metin(sonuc: dict[str, Any]) -> str:
    sayi = sonuc["sayi"]
    s = ["öneri: " + ", ".join(f"{toplama.ONERILER.get(o, o)} {n}" for o, n in sorted(sayi.items())) if sayi else "kalem yok"]
    s += [
        f"- {k.get('tur')} {k.get('ad')}: {toplama.ONERILER.get(str(k.get('oneri')), k.get('oneri'))} — {k.get('neden')}"
        for k in sonuc["kalemler"]
    ]
    return "\n".join(s)
