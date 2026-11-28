"""Yarım projede taban (TASARIM §22.4, §23; MOT-BAS-2c): build + test + lint + tip kişi onayıyla bir kez çalışır.

Kırmızılar ilk sorun kayıtlarıdır: komut başına bir sorun (düğüme `engel` + P0 çözüm, `etiket: taban`, "önceden var"), aynı
komut için yeniden yazılmaz (`ice:: taban:<ad>:<karma>`). Ham çıktı yalnız önbellekte (git dışı) durur; harita notuna yalnız özet,
kırmızı test adları ve dosya yolları girer. Taban bir kez alınır; yeniden almak `--yeniden` ister (kişi isteyince / kilometre
taşında).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .harita import Harita
from .hata import YhHata
from .katman import EYLEM_ESLEME, _oku_json, _yaz_json, karma, onbellek_dizini, tarif
from .metin import sade

SIRA = ("build", "test", "lint", "tip")  # derle önce: derlenmeyen projede test kırmızısı derlemenin gölgesidir
ANAHTAR_ON = "taban:"
KIRMIZI_SINIR = 50  # önbellekte komut başına
GOSTER = 5  # çıktıda / notta gösterilen kırmızı
SON = 400  # önbellekte saklanan çıktı sonu (karakter)

UNITTEST = re.compile(r"^(?:FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M)
PYTEST = re.compile(r"^(?:FAILED|ERROR) (\S+?\.py(?:::\S+)?)(?:\s|$)", re.M)
JS_DOSYA = re.compile(r"^\s*FAIL\s+(\S+\.(?:[cm]?[jt]sx?))\b", re.M)
YER = re.compile(r"^(?:\./)?([\w./\\-]+\.[A-Za-z]{1,5}):(\d+)", re.M)
OZET = (
    re.compile(r"^=+ .*\b(?:failed|passed|error)\b.* =+$", re.M),
    re.compile(r"^(?:FAILED|OK)\b.*$", re.M),
    re.compile(r"^Found \d+ errors?\b.*$", re.M),
    re.compile(r"^Tests?:? .*\b(?:failed|passed)\b.*$", re.M),
    re.compile(r"^Ran \d+ tests?.*$", re.M),
)


def komutlar(ayar: Ayar) -> dict[str, str]:
    """Taban komutları SIRA düzeninde: tarif adı tam eşleşirse o, yoksa eylem eşlemesi (ör. `typecheck` → tip, `derle` → build).
    Sunucu başlatan (`dev`, `start`, `calistir`) komut tabana girmez."""
    t = tarif(ayar)
    sonuc: dict[str, str] = {ad: t[ad]["komut"] for ad in SIRA if ad in t}
    for ad, d in t.items():
        es = next((e for desen, e in EYLEM_ESLEME if re.search(desen, sade(ad))), "")
        if es in SIRA and es not in sonuc:
            sonuc[es] = d["komut"]
    return {ad: sonuc[ad] for ad in SIRA if ad in sonuc}


def _calistir(komut: str, kok: Path, zaman_asimi: int) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            komut,
            shell=True,
            cwd=kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=zaman_asimi,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"zaman aşımı ({zaman_asimi} sn)"
    return r.returncode == 0, (r.stdout + "\n" + r.stderr).strip()


def _py_dosya(kok: Path, nokta: str) -> str:
    """`tests.test_a.Sinif.test_x` → `tests/test_a.py` (varsa)."""
    p = nokta.split(".")
    for i in range(len(p), 0, -1):
        g = "/".join(p[:i]) + ".py"
        if (kok / g).is_file():
            return g
    return ""


def ayristir(ad: str, cikti: str, kok: Path) -> dict[str, Any]:
    """Çıktıdan kırmızılar (test adı ya da `dosya:satır`), dosyalar ve tek satır özet."""
    kirmizi: list[str] = []
    dosyalar: list[str] = []

    def koy(liste: list[str], x: str) -> None:
        if x and x not in liste:
            liste.append(x)

    for m in UNITTEST.finditer(cikti):
        test, yer = m.group(1), m.group(2)
        tam = yer if yer.endswith("." + test) else f"{yer}.{test}"
        koy(kirmizi, tam)
        koy(dosyalar, _py_dosya(kok, tam))
    for m in PYTEST.finditer(cikti):
        koy(kirmizi, m.group(1))
        koy(dosyalar, m.group(1).split("::")[0].replace("\\", "/"))
    for m in JS_DOSYA.finditer(cikti):
        koy(kirmizi, m.group(1))
        koy(dosyalar, m.group(1).replace("\\", "/"))
    if not kirmizi:
        for m in YER.finditer(cikti):
            g = m.group(1).replace("\\", "/")
            if (kok / g).is_file():
                koy(kirmizi, f"{g}:{m.group(2)}")
                koy(dosyalar, g)
    ozet = ""
    for desen in OZET:
        bulunan = desen.findall(cikti)
        if bulunan:
            ozet = bulunan[-1].strip()
            break
    if not ozet:
        satirlar = [s.strip() for s in cikti.splitlines() if s.strip()]
        ozet = satirlar[-1] if satirlar else ""
    return {"kirmizi": kirmizi[:KIRMIZI_SINIR], "dosyalar": dosyalar[:KIRMIZI_SINIR], "ozet": ozet[:160]}


def _yol(ayar: Ayar) -> Path:
    return onbellek_dizini(ayar) / "taban.json"


def oku(ayar: Ayar) -> dict[str, Any]:
    return _oku_json(_yol(ayar))


def al(ayar: Ayar, onay: bool, yeniden: bool = False) -> dict[str, Any]:
    """Tabanı bir kez alır. Varsa (ve `yeniden` yoksa) çalıştırmadan döner (`eski: True`). Proje kodu çalışır: yalnız `onay`la."""
    v = oku(ayar)
    if v.get("sonuc") and not yeniden:
        return {**v, "eski": True}
    if not onay:
        raise PermissionError("taban build / test komutlarını çalıştırır: kişi onayıyla --onay")
    sonuc: dict[str, Any] = {}
    for ad, komut in komutlar(ayar).items():
        ok, cikti = _calistir(komut, ayar.kok, ayar.zaman_asimi)
        sonuc[ad] = {"komut": komut, "ok": ok, "son": cikti[-SON:], **({} if ok else ayristir(ad, cikti, ayar.kok))}
    v = {"zaman": olay.simdi(), "sonuc": sonuc}
    if sonuc:
        _yaz_json(_yol(ayar), v)
    return v


def anahtar(ad: str, komut: str) -> str:
    return f"{ANAHTAR_ON}{ad}:{karma(komut)[:8]}"


def sorunlar_yaz(ayar: Ayar, v: dict[str, Any], dugum: str, alan: str | None = None) -> dict[str, Any]:
    """Her kırmızı komut bir sorun: düğüme `engel` + P0 çözüm (`bulundu::`, `ice::`, `dosyalar::`). Var olana dokunmaz.
    Sorun kimliği tabana yazılır: sonradan kırılan "yeni", tabandaki "önceden var" (§23.4)."""
    from . import islem
    from .bulgular import Olcut

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    olc = Olcut.kur(ayar, h, h.alan_bul(alan).kod if alan else dm.alan.kod, [])
    var = {x: m.deger("sorun") or "" for m in h.maddeler.values() for x in m.alanlar.get("ice", [])}
    r: dict[str, Any] = {"sorun": 0, "var": 0, "satirlar": []}
    degisti = False
    tarih = str(v.get("zaman", ""))[:16]
    for ad, s in v.get("sonuc", {}).items():
        if s.get("ok"):
            continue
        an = anahtar(ad, s["komut"])
        if an in var:
            r["var"] += 1
            if var[an] and s.get("sorun") != var[an]:
                s["sorun"], degisti = var[an], True
            continue
        kirmizi, dosyalar = list(s.get("kirmizi", [])), list(s.get("dosyalar", []))
        belirti = f"{s.get('ozet') or 'çıkış kodu sıfır değil'} · önceden var (taban {tarih})"
        if kirmizi:
            belirti += f" · {len(kirmizi)} kırmızı: " + ", ".join(kirmizi[:GOSTER]) + (" …" if len(kirmizi) > GOSTER else "")
        baslik = f"Taban {ad} kırmızı: {s['komut']}"
        hedef = olc.alan(dosyalar[0]) if dosyalar else olc.varsayilan
        so = islem.sorun(
            ayar, dm.id, baslik, "engel", cozum="yeni", alan=hedef, belirti=belirti, kanit=f"`{s['komut']}`", etiket="taban"
        )
        cid = Harita.yukle(ayar).madde(so["cozum"]).id
        alanlar = {"ice": an, "bulundu": dm.id, "not": "önce kırığı onar; düzelince `yh yarim taban --onay --yeniden`"}
        if dosyalar:
            alanlar["dosyalar"] = ", ".join(dosyalar[:GOSTER])
        for a, d in alanlar.items():
            islem._alan(ayar, cid, a, d)
        s["sorun"] = so["sorun"]
        r["sorun"] += 1
        r["satirlar"].append(f"sorun {so['sorun']} · çözüm {so['cozum']} (P0): {baslik}")
        var[an], degisti = so["sorun"], True
    if degisti:
        _yaz_json(_yol(ayar), {k: x for k, x in v.items() if k != "eski"})
    olay.yaz(ayar.durum_dizini, "yarim_taban", dugum=dm.id, sorun=r["sorun"], var=r["var"])
    return r


def metin(ayar: Ayar, v: dict[str, Any] | None, yazildi: dict[str, Any] | None = None) -> str:
    st = ["# Taban (yarım proje, MOT-BAS-2c)", ""]
    if v is None:
        k = komutlar(ayar)
        if not k:
            return "\n".join([*st, "build / test komutu bulunamadı: `.yolharitasi.toml` [tarif] ile ekle."])
        st.append("Çalışacak (proje kodu çalışır; kişi onayıyla `--onay`, bir kez):")
        st += [f"- {ad}: `{komut}`" for ad, komut in k.items()]
        return "\n".join(st)
    if not v.get("sonuc"):
        return "\n".join([*st, "build / test komutu bulunamadı: `.yolharitasi.toml` [tarif] ile ekle; taban yazılmadı."])
    if v.get("eski"):
        st.append(f"Taban zaten alınmış ({str(v.get('zaman', ''))[:16]}); çalıştırılmadı. Yeniden: `--onay --yeniden`.")
    for ad, s in v["sonuc"].items():
        if s.get("ok"):
            st.append(f"- {ad}: geçti · `{s['komut']}`")
            continue
        k = s.get("kirmizi", [])
        satir = f"- {ad}: KIRIK (önceden var) · `{s['komut']}` · {s.get('ozet', '')}"
        if k:
            satir += f" · kırmızı {len(k)}: " + ", ".join(k[:GOSTER]) + (" …" if len(k) > GOSTER else "")
        if s.get("sorun"):
            satir += f" · {s['sorun']}"
        st.append(satir)
    kirik = [ad for ad, s in v["sonuc"].items() if not s.get("ok")]
    if yazildi is not None:
        st.append(f"Yazıldı: {yazildi['sorun']} sorun (engel + P0 çözüm), {yazildi['var']} zaten var")
        st += [f"- {x}" for x in yazildi["satirlar"]]
    elif kirik and any(not v["sonuc"][a].get("sorun") for a in kirik):
        st.append("Kırmızılar sorun olsun: `--uygula --dugum <ID>`.")
    from .yarim import sonraki_adim  # döngüsel içe aktarmayı önler

    st.append(f"Sıradaki: {sonraki_adim('MOT-BAS-2c')}")
    return "\n".join(st)


def calistir(ayar: Ayar, onay: bool, yeniden: bool, uygula_: bool, dugum: str | None, alan: str | None) -> str:
    if uygula_ and not dugum:
        raise YhHata("yh yarim taban --uygula: --dugum <ID> ver (sorunlar bu maddeye bağlanır)")
    v = oku(ayar)
    if not v.get("sonuc") or yeniden:
        if not onay:
            if uygula_:
                raise YhHata("taban yok: önce kişi onayıyla `yh yarim taban --onay`")
            return metin(ayar, None)
        v = al(ayar, onay, yeniden)
    else:
        v = {**v, "eski": True}
    yazildi = sorunlar_yaz(ayar, v, dugum, alan) if uygula_ and dugum else None
    return metin(ayar, v, yazildi)
