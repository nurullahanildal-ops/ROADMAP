"""EKO-CKR-2a: ekosistem grafiği (düğüm ve kenar).

`yol-haritasi/eko/*.toml` kayıtlarından (`sema`) düğüm ve kenar kurar, `eko/grafik.json` dosyasına yazar.
Kenar yönü `kaynak ilişki hedef` diye okunur ("ajan çağırır skill"). Bozuk dosya ya da kayıt yalnız kendini düşürür
(`hatalar`). Eko isteğe bağlıdır: kayıt dizini yoksa hiçbir şey yazılmaz.

EKO-CKR-2b: `etki` bir düğüm değişir ya da bozulursa geçişli olarak nelerin etkileneceğini söyler. Salt okunur:
öteki projeye görev açmaz, aynı sorun kimliğini taşıyan `yh fikir --motor` komutunu önerir.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import katalog, sema

DOSYA = "grafik.json"
BICIM = 1

DUGUM_TURLERI = (
    "ekosistem", "proje", "modül", "dosya", "ajan", "skill", "mcp",
    "model", "bilgisayar", "görev", "karar", "sorun", "sunucu", "varlık",
)
ILISKILER = (
    "bağımlıdır", "üretir", "tüketir", "çağırır", "test eder",
    "sahiptir", "yapılandırır", "ortak kullanır", "etkiler", "çakışabilir",
)
# kayıt türü -> düğüm türü; hook'un düğüm türü yok
_KAYIT_DUGUMU = {
    "proje": "proje", "makine": "bilgisayar", "ajan": "ajan", "skill": "skill",
    "mcp": "mcp", "model": "model", "sorun": "sorun", "varlik": "varlık",
}
KOK = "ekosistem:ekosistem"
# etkinin kenar üstünde aktığı yön: bunlarda kaynaktan hedefe, `çakışabilir`de iki yöne,
# kalanlarda hedeften kaynağa ("ajan çağırır skill": skill bozulursa ajan etkilenir)
_ILERI = ("üretir", "yapılandırır", "etkiler")
_IKI_YON = "çakışabilir"


def kimlik(tur: str, ad: str) -> str:
    return f"{tur}:{ad.strip()}"


@dataclass(frozen=True)
class Dugum:
    id: str
    tur: str
    ad: str


@dataclass(frozen=True, order=True)
class Kenar:
    kaynak: str
    iliski: str
    hedef: str


@dataclass
class Grafik:
    dugumler: dict[str, Dugum] = field(default_factory=dict)
    kenarlar: set[Kenar] = field(default_factory=set)
    hatalar: list[str] = field(default_factory=list)

    def dugum_ekle(self, tur: str, ad: str, gorunen: str = "") -> str:
        """Düğümü ekler (varsa dokunmaz), kimliğini döndürür. Bilinmeyen tür ValueError."""
        if tur not in DUGUM_TURLERI:
            raise ValueError(f"bilinmeyen düğüm türü: {tur}")
        no = kimlik(tur, ad)
        self.dugumler.setdefault(no, Dugum(no, tur, gorunen.strip() or ad.strip()))
        return no

    def kenar_ekle(self, kaynak: str, iliski: str, hedef: str) -> None:
        """İki ucu da grafikte olan kenarı ekler; bilinmeyen ilişki ya da düğüm ValueError."""
        if iliski not in ILISKILER:
            raise ValueError(f"bilinmeyen ilişki: {iliski}")
        for uc in (kaynak, hedef):
            if uc not in self.dugumler:
                raise ValueError(f"bilinmeyen düğüm: {uc}")
        self.kenarlar.add(Kenar(kaynak, iliski, hedef))

    def sozluk(self) -> dict[str, Any]:
        """Sıralı, kararlı JSON gövdesi (aynı kayıtlar aynı dosyayı üretir)."""
        return {
            "bicim": BICIM,
            "dugumler": [
                {"id": d.id, "tur": d.tur, "ad": d.ad} for _, d in sorted(self.dugumler.items())
            ],
            "kenarlar": [
                {"kaynak": k.kaynak, "iliski": k.iliski, "hedef": k.hedef} for k in sorted(self.kenarlar)
            ],
            "hatalar": self.hatalar,
        }


def kur(belgeler: Iterable[tuple[str, Any]]) -> Grafik:
    """(kaynak adı, ayrıştırılmış belge) çiftlerinden grafik. Önce düğümler, sonra kenarlar: dosya sırası önemsiz."""
    g = Grafik()
    kayitlar: list[tuple[str, str, dict[str, Any]]] = []  # (yer, tür, kayıt)
    gorulen: set[str] = set()
    for kaynak, belge in belgeler:
        if not isinstance(belge, dict) or belge.get("bicim") not in sema.DESTEKLENEN:
            g.hatalar.append(f"{kaynak}: bicim eksik ya da desteklenmiyor")
            continue
        for tur, dugum_turu in _KAYIT_DUGUMU.items():
            liste = belge.get(tur, [])
            if not isinstance(liste, list):
                g.hatalar.append(f"{kaynak}: {tur}: kayıt listesi olmalı")
                continue
            for i, kayit in enumerate(liste, 1):
                yer = f"{kaynak}: {tur} #{i}"
                hata = sema.kayit_dogrula(tur, kayit)
                if hata:
                    g.hatalar.extend(f"{yer}: {h}" for h in hata)
                    continue
                ad = str(kayit["id" if tur == "sorun" else "ad"]).strip()
                if kimlik(dugum_turu, ad) in gorulen:
                    g.hatalar.append(f"{yer}: yinelenen ad: {ad}")
                    continue
                gorunen = kayit.get("baslik" if tur == "sorun" else "gorunen", "")
                gorulen.add(g.dugum_ekle(dugum_turu, ad, gorunen))
                kayitlar.append((yer, tur, kayit))
    if any(tur == "proje" for _, tur, _ in kayitlar):
        g.dugum_ekle("ekosistem", "ekosistem")
    for yer, tur, kayit in kayitlar:
        _bagla(g, yer, tur, kayit)
    return g


def _bagla(g: Grafik, yer: str, tur: str, kayit: dict[str, Any]) -> None:
    """Kaydın alanlarından kenar çıkarır. Anılan skill / model kayıtsızsa düğümü açılır; kayıtsız proje hatadır."""
    ad = str(kayit["id" if tur == "sorun" else "ad"])
    ben = kimlik(_KAYIT_DUGUMU[tur], ad)
    if tur == "proje":
        ust = kayit.get("ust", "").strip()
        if not ust:
            g.kenar_ekle(KOK, "sahiptir", ben)
        elif kimlik("proje", ust) in g.dugumler:
            g.kenar_ekle(kimlik("proje", ust), "sahiptir", ben)
        else:
            g.hatalar.append(f"{yer}: kayıtsız üst proje: {ust}")
        for modul in kayit.get("modul", {}):
            g.kenar_ekle(ben, "sahiptir", g.dugum_ekle("modül", f"{ad.strip()}/{modul.strip()}", modul))
    elif tur == "ajan":
        for skill in kayit.get("skiller", []):
            if skill.strip():
                g.kenar_ekle(ben, "çağırır", g.dugum_ekle("skill", skill))
        if kayit.get("model", "").strip():
            g.kenar_ekle(ben, "bağımlıdır", g.dugum_ekle("model", kayit["model"]))
    elif tur in ("sorun", "varlik"):
        proje = kayit.get("proje", "").strip()
        if not proje:
            return
        hedef = kimlik("proje", proje)
        if hedef not in g.dugumler:
            g.hatalar.append(f"{yer}: kayıtsız proje: {proje}")
        elif tur == "sorun":
            g.kenar_ekle(ben, "etkiler", hedef)
        else:
            g.kenar_ekle(hedef, "sahiptir", ben)


@dataclass(frozen=True)
class Etkilenen:
    id: str
    uzaklik: int
    kenar: Kenar  # etkinin bu düğüme ulaştığı kenar


def bul(g: Grafik, aranan: str) -> str:
    """`tür:ad` kimliği ya da tek anlamlı ad -> düğüm kimliği; yoksa / birden çoksa ValueError."""
    aranan = aranan.strip()
    if aranan in g.dugumler:
        return aranan
    uyan = sorted(no for no in g.dugumler if no.partition(":")[2] == aranan)
    if len(uyan) == 1:
        return uyan[0]
    if uyan:
        raise ValueError(f"birden çok düğüm: {', '.join(uyan)}")
    raise ValueError(f"bilinmeyen düğüm: {aranan}")


def etki(g: Grafik, no: str) -> list[Etkilenen]:
    """`no` düğümünden geçişli etkilenenler, yakından uzağa. Döngü bir kez gezilir; kök düğüm sayılmaz."""
    komsu: dict[str, list[tuple[str, Kenar]]] = {}
    for k in sorted(g.kenarlar):
        if k.iliski in _ILERI or k.iliski == _IKI_YON:
            komsu.setdefault(k.kaynak, []).append((k.hedef, k))
        if k.iliski not in _ILERI:
            komsu.setdefault(k.hedef, []).append((k.kaynak, k))
    gorulen = {no, KOK}
    sonuc: list[Etkilenen] = []
    sira, uzaklik = [no], 0
    while sira:
        uzaklik += 1
        sonraki: list[str] = []
        for bas in sira:
            for hedef, kenar in komsu.get(bas, []):
                if hedef not in gorulen:
                    gorulen.add(hedef)
                    sonraki.append(hedef)
                    sonuc.append(Etkilenen(hedef, uzaklik, kenar))
        sira = sorted(sonraki)
    return sorted(sonuc, key=lambda e: (e.uzaklik, e.id))


def sorun_projeleri(g: Grafik, aranan: str) -> tuple[str, str, list[str]]:
    """EKO-VRZ-6a: sorunun (kimlik, başlık, etkilediği projeler). Sorunun kendi projesi de listededir."""
    no = bul(g, aranan if ":" in aranan else kimlik("sorun", aranan))
    dugum = g.dugumler[no]
    if dugum.tur != "sorun":
        raise ValueError(f"sorun değil: {no}")
    projeler = [g.dugumler[e.id].id.partition(":")[2] for e in etki(g, no) if g.dugumler[e.id].tur == "proje"]
    return no.partition(":")[2], dugum.ad, projeler


def etki_verisi(g: Grafik, aranan: str) -> dict[str, Any]:
    """Etki sorgusunun JSON gövdesi. Sorun düğümünde öteki projeler için tek kimlikli görev komutu da çıkar."""
    no = bul(g, aranan)
    etkilenen = etki(g, no)
    gorevler: list[dict[str, str]] = []
    dugum = g.dugumler[no]
    if dugum.tur == "sorun":
        kendi = {k.hedef for k in g.kenarlar if k.kaynak == no and k.iliski == "etkiler"}
        sorun = no.partition(":")[2]
        baslik = f"[{sorun}] {dugum.ad}".replace('"', "'")
        for e in etkilenen:
            tur, _, ad = e.id.partition(":")
            if tur == "proje" and e.id not in kendi:
                gorevler.append({"sorun": sorun, "proje": ad, "komut": f'yh fikir "{baslik}" --motor "{ad}"'})
    return {
        "dugum": no,
        "etkilenen": [
            {"id": e.id, "uzaklik": e.uzaklik,
             "yol": f"{e.kenar.kaynak} {e.kenar.iliski} {e.kenar.hedef}"}
            for e in etkilenen
        ],
        "gorevler": gorevler,
        "hatalar": g.hatalar,
    }


def etki_metni(veri: dict[str, Any]) -> str:
    satirlar = [f"{veri['dugum']}: {len(veri['etkilenen'])} düğüm etkilenir"]
    satirlar += [f"  {e['uzaklik']}. {e['id']} ({e['yol']})" for e in veri["etkilenen"]]
    if veri["gorevler"]:
        satirlar.append("öteki projelere bağlı görev (kendiliğinden açılmaz):")
        satirlar += [f"  {g['komut']}" for g in veri["gorevler"]]
    if veri["hatalar"]:
        satirlar.append(f"uyarı: {len(veri['hatalar'])} kayıt hatalı, sonuç eksik olabilir")
    return "\n".join(satirlar)


def yukle(dizin: Path) -> Grafik:
    """`dizin/*.toml` kayıtlarından grafik; dizin yoksa boş."""
    if not dizin.is_dir():
        return Grafik()
    belgeler, okuma = katalog._oku(dizin)
    g = kur(belgeler)
    g.hatalar[:0] = okuma
    return g


def yaz(dizin: Path) -> Path | None:
    """`dizin/grafik.json` dosyasını yeniler (LF, geçici dosya + yer değiştirme); içerik aynıysa dokunmaz.

    Kayıt dizini ya da içinde `.toml` yoksa None.
    """
    if not dizin.is_dir() or not any(dizin.glob("*.toml")):
        return None
    yol = dizin / DOSYA
    veri = (json.dumps(yukle(dizin).sozluk(), ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    if yol.is_file() and yol.read_bytes() == veri:
        return yol
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_bytes(veri)
    os.replace(gecici, yol)
    return yol
