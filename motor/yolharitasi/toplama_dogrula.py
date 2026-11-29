"""Toplama doğrulaması (MOT-BAS-32b, F-0027, TASARIM §28 adım 6).

Uygulamadan (dal silme, stash atma, ölü kod silme) sonra: güvencedeki (MOT-BAS-32a) her eski uç commit kendi arşiv
etiketiyle hâlâ erişilebilir mi? Uç başına üç denetim:
1. etiket yerinde ve güvencedeki sha'yı gösteriyor,
2. commit nesnesi var,
3. bütün geçmişi tam: `git rev-list --objects` eksik nesnede düşer (budama, sığ getirme).
Biri tutmazsa kayıp sayılır ve akış durur (`durdur`: YhHata; CLI çıkış 1). Kayıpta geri getirme yolu söylenir: commit başka
ref'ten erişilebilirse `update-ref`, bundle'da varsa `git fetch <bundle>`. Hiçbir şeyi onarmaz, silmez; yalnız sonucu
`_durum/toplama_guvence.json` içine `dogrulama` olarak yazar (okuma kipinde yazmaz).
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .ayar import Ayar
from .hata import YhHata
from .toplama_guvence import _c, _g, _sha256, bundle_basliklar, kayit_yolu, oku


def _bundle(kok: Path, b: dict[str, Any]) -> tuple[str, dict[str, str]]:
    """(durum, başlıklar): `tamam` | `yok` | `bozuk`."""
    yol = Path(b.get("yol", ""))
    if not b.get("yol") or not yol.is_file():
        return "yok", {}
    if _sha256(yol) != b.get("sha256"):
        return "bozuk", {}
    bas = bundle_basliklar(kok, yol)
    return ("tamam", bas) if bas is not None else ("bozuk", {})


def _uc(kok: Path, e: dict[str, Any], bundle_yol: str, bas: dict[str, str]) -> dict[str, Any]:
    sha, etiket = e["sha"], e["etiket"]
    simdi = _c(kok, "rev-parse", "--verify", "--quiet", etiket)
    nesne = _g(kok, "cat-file", "-e", f"{sha}^{{commit}}")[0] == 0
    tam = nesne and _g(kok, "rev-list", "--objects", "--quiet", sha)[0] == 0
    sonuc = {k: e.get(k, "") for k in ("etiket", "sha", "tur", "ad", "kaynak")}
    if simdi == sha and tam:
        return sonuc | {"durum": "tamam"}
    if not tam:
        sonuc |= {"durum": "nesne_eksik" if nesne else "nesne_yok"}
    elif not simdi:
        sonuc |= {"durum": "etiket_yok"}
    else:
        sonuc |= {"durum": "etiket_kaymis", "simdi": simdi}
    yollar: list[str] = []
    if tam:
        yollar.append(f"git update-ref {etiket} {sha}")
    if bas.get(etiket) == sha:
        yollar.append(f'git fetch "{bundle_yol}" +{etiket}:{etiket}')
    sonuc["geri"] = yollar
    return sonuc


def dogrula(ayar: Ayar, simdi: datetime | None = None) -> dict[str, Any]:
    """Güvencedeki her uç etiketle erişilebilir mi. {tamam, kayip, uclar, bundle, damga, zaman}; salt okuma dışında kayıt."""
    kok = ayar.kok
    if _g(kok, "rev-parse", "--git-dir")[0] != 0:
        raise YhHata(f"git deposu değil: {kok}")
    veri = oku(ayar)
    son = veri.get("son") or {}
    if not son.get("etiketler"):
        raise YhHata("güvence alınmamış: doğrulanacak arşiv etiketi yok; önce `yh toplama-guvence`")
    b = son.get("bundle") or {}
    bdurum, bas = _bundle(kok, b)
    uclar = [_uc(kok, e, b.get("yol", ""), bas) for e in son["etiketler"]]
    kayip = [u for u in uclar if u["durum"] != "tamam"]
    zaman = (simdi or datetime.now(UTC)).astimezone(UTC).isoformat(timespec="seconds")
    sonuc: dict[str, Any] = {
        "damga": son.get("damga", ""),
        "zaman": zaman,
        "tamam": len(uclar) - len(kayip),
        "kayip": len(kayip),
        "bundle": bdurum,
        "uclar": uclar,
    }
    if not ayar.salt_okuma:
        veri["dogrulama"] = {k: sonuc[k] for k in ("damga", "zaman", "tamam", "kayip", "bundle")} | {
            "kayiplar": [u["etiket"] for u in kayip]
        }
        k = kayit_yolu(ayar)
        gecici = k.with_name(k.name + f".{os.getpid()}.tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(gecici, k)
    return sonuc


def durdur(ayar: Ayar) -> dict[str, Any]:
    """Akışın kapısı: kayıp varsa YhHata (dur). Yoksa doğrulama sonucunu döner."""
    s = dogrula(ayar)
    if s["kayip"]:
        ilk = next(u for u in s["uclar"] if u["durum"] != "tamam")
        raise YhHata(f"toplama durdu: {s['kayip']} eski uç etiketle erişilemiyor (ilk: {ilk['etiket']}, {ilk['durum']})")
    return s


_DURUM = {
    "etiket_yok": "arşiv etiketi silinmiş",
    "etiket_kaymis": "arşiv etiketi başka commit'i gösteriyor",
    "nesne_yok": "commit depoda yok",
    "nesne_eksik": "commit var ama geçmişinde eksik nesne var",
}


def metin(s: dict[str, Any]) -> str:
    """Kişiye düz Türkçe özet."""
    toplam = s["tamam"] + s["kayip"]
    bundle = {"tamam": "bundle sağlam", "yok": "bundle dosyası yok", "bozuk": "bundle bozuk ya da değişmiş"}[s["bundle"]]
    if not s["kayip"]:
        sat = [f"Kayıp yok ({s['damga']}): {toplam} eski ucun hepsi arşiv etiketiyle erişilebilir · {bundle}"]
    else:
        sat = [f"DUR: {s['kayip']} / {toplam} eski uç etiketle erişilemiyor ({s['damga']}) · {bundle}"]
        for u in s["uclar"]:
            if u["durum"] == "tamam":
                continue
            sat.append(f"- {u['tur']} {u['ad']} ({u['kaynak']}): {_DURUM[u['durum']]} · {u['sha'][:7]}")
            sat += [f"  geri: {y}" for y in u["geri"]] or ["  geri: yerelde ve bundle'da yok; kişiye sor"]
        sat.append("Kayıp giderilmeden sonraki adıma geçilmez.")
    return "\n".join(sat)
