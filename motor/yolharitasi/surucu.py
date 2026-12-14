"""Başsız fikir sürücüsü (F-0058, MOT-BAS-133a): dış ajan fikir hattını JSON adımlarla sürer.

Bu parça yalnız kaydı ve ilk adımı kurar: sürücü kaydı `_durum/fikir_surucu/<kimlik>.json`, adım listesi
`ADIMLAR`, ilk adım (benzer) çıktısı. Sonraki adımların yürütülmesi `yh fikir surdur` (133b).
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import fikir, olay, saglayici
from .ayar import Ayar
from .hata import YhHata
from .metin import benzerlik

ADIMLAR: tuple[str, ...] = ("benzer", "soru", "arastir", "kart", "dogrula", "yerlestir", "kos")
BENZER_ESIK = 0.3


def _dizin(ayar: Ayar) -> Path:
    return ayar.durum_dizini / "fikir_surucu"


def yol(ayar: Ayar, kimlik: str) -> Path:
    return _dizin(ayar) / f"{kimlik}.json"


def _yeni_kimlik(ayar: Ayar) -> str:
    d = _dizin(ayar)
    sayilar = [int(m.group(1)) for y in d.glob("FS-*.json") if (m := re.match(r"FS-(\d+)", y.name))] if d.is_dir() else []
    en = max(sayilar, default=0)
    return f"FS-{en + 1:04d}"


def oku(ayar: Ayar, kimlik: str) -> dict[str, Any]:
    y = yol(ayar, kimlik)
    if not y.is_file():
        raise YhHata(f"sürücü kaydı yok: {kimlik}")
    kayit: dict[str, Any] = json.loads(y.read_text(encoding="utf-8"))
    return kayit


def yaz(ayar: Ayar, kayit: dict[str, Any]) -> None:
    y = yol(ayar, kayit["kimlik"])
    y.parent.mkdir(parents=True, exist_ok=True)
    gecici = y.with_suffix(".json.tmp")
    gecici.write_text(json.dumps(kayit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    gecici.replace(y)


def benzerler(ayar: Ayar, metin: str) -> list[dict[str, Any]]:
    """Notla benzeşen fikir kartları (reddedilmiş olanlar dahil), en benzer önde, en çok 5."""
    sonuc: list[dict[str, Any]] = [
        {"fikir": k.yol.stem, "durum": k.durum, "benzerlik": round(b, 2)}
        for k in fikir.kartlar(ayar)
        if (b := benzerlik(metin, k.yol.stem)) >= BENZER_ESIK
    ]
    sonuc.sort(key=lambda x: -x["benzerlik"])
    return sonuc[:5]


def _cikti(kayit: dict[str, Any], bekliyor: str = "", sorular: list[Any] | None = None) -> dict[str, Any]:
    from .sozlesme import SURUM

    return {
        "sozlesme": SURUM,  # P06: docs/sozlesme.v1.md
        "kimlik": kayit["kimlik"],
        "adim": kayit["adim"],
        "bekliyor": bekliyor,
        "sorular": sorular or [],
        "sonraki_komut": f"yh fikir surdur {kayit['kimlik']} --json",
    }


def baslat(ayar: Ayar, metin: str, ajan: str = "", soru_turu: bool = False) -> dict[str, Any]:
    """Sürücü kaydı aç, ilk adımı (benzer) çalıştır, JSON çıktısını dön."""
    metin = metin.strip()
    if not metin:
        raise YhHata('fikir notu boş: yh fikir baslat "<not>" --json')
    kayit: dict[str, Any] = {
        "kimlik": _yeni_kimlik(ayar),
        "not": metin,
        "ajan": ajan.strip(),
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "adimlar": list(ADIMLAR),
        "adim": ADIMLAR[0],
        "biten": [],
        "durum": "surer",
        "sonuc": {},
    }
    if soru_turu:
        kayit["soru_turu"] = "bekliyor"  # surdur `soru` adımında eksik soruları süzer (134a)
    kayit["sonuc"]["benzer"] = benzerler(ayar, metin)
    kayit["biten"].append("benzer")
    kayit["adim"] = ADIMLAR[1]  # sıradaki: soru
    yaz(ayar, kayit)
    olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], ajan=kayit["ajan"], adim="benzer")
    cikti = _cikti(kayit)
    cikti["benzer"] = kayit["sonuc"]["benzer"]
    cikti["adimlar"] = kayit["adimlar"]
    return cikti


def _soru_ac(ayar: Ayar, kayit: dict[str, Any], s: dict[str, Any]) -> dict[str, Any]:
    from . import kanal

    sik = [str(x) for x in s.get("secenekler", [])]
    oneri = str(s.get("oneri") or (sik[0] if sik else ""))
    soru = str(s["soru"])
    if len(sik) > 2:  # kutu tam iki şık ister: öneri + sıradaki; kalanı soru metninde, serbest cevapla yazılır (145)
        sirali = [oneri, *(x for x in sik if x != oneri)]
        sik = sirali[:2]
        soru = f"{soru} (başka cevap da yazılabilir: {', '.join(sirali[2:])})"
    return kanal.ekle_ve_gonder(ayar, soru, sik, oneri, madde=kayit["kimlik"], ajan=kayit.get("ajan", ""))


def _soru_ozeti(k: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"kutu": k["kimlik"], "soru": k.get("soru", ""), "secenekler": k.get("secenekler", []), "oneri": k.get("oneri", "")}]


# Not metninde izi aranan dört bilgi: (anahtar, ipuçları, soru, seçenekler, öneri, süzgeç türü).
EKSIKLER: tuple[tuple[str, tuple[str, ...], str, list[str], str, str], ...] = (
    ("amac", ("için", "amaç", "hedef", "çözmek", "sorun"), "Bu fikir kimin hangi derdini çözüyor?",
     ["Kendi işimi hızlandırır", "Başkalarına sunulacak"], "Kendi işimi hızlandırır", ""),
    ("kabul", ("kabul", "bitti say", "olmalı", "ölçüt", "test", "çalışırsa"), "Bu iş ne olunca bitmiş sayılır?",
     ["Komut çalışır ve test geçer", "Elle denenip onaylanır"], "Komut çalışır ve test geçer", ""),
    ("boyut", ("küçük", "orta", "büyük", "boyut", "gün", "hafta", "saat"), "İşin boyutu ne kadar?",
     ["Küçük (bir oturum)", "Orta (birkaç gün)", "Büyük (hafta üstü)"], "Orta (birkaç gün)", "boyut"),
    ("alan", (), "Fikir haritada hangi alana girer?", [], "", "alan"),
)


def _alan_adaylari(ayar: Ayar) -> list[str]:
    from .anadal import alan_kodlari
    from .harita import Harita

    return alan_kodlari(Harita.yukle(ayar))[:3]


def eksik_sorular(ayar: Ayar, metin: str) -> list[dict[str, Any]]:
    """Notta izi olmayan bilgilerin soruları (en çok 4, TASARIM tur sınırı)."""
    dusuk = metin.lower()
    sonuc: list[dict[str, Any]] = []
    for anahtar, ipucu, soru, sik, oneri, tur in EKSIKLER:
        if anahtar == "alan":
            adaylar = _alan_adaylari(ayar)
            if len(adaylar) < 2 or any(a.lower() in dusuk for a in adaylar):
                continue
            sik, oneri = adaylar, adaylar[0]
        elif any(i in dusuk for i in ipucu):
            continue
        sonuc.append({"anahtar": anahtar, "soru": soru, "secenekler": sik, "oneri": oneri, "tur": tur})
    return sonuc[:4]


def soru_turu(ayar: Ayar, kayit: dict[str, Any]) -> None:
    """Eksik soruları süzgeçten geçirir: CEVAP / OTONOM kayda girer, SOR kalanlar `sira_sorular` kuyruğuna."""
    from . import suzgec

    kuyruk: list[dict[str, Any]] = []
    kararlar: list[dict[str, str]] = []
    for e in eksik_sorular(ayar, str(kayit.get("not", ""))):
        sik, oneri = suzgec.tamamla(list(e["secenekler"])[:3], str(e["oneri"]))
        s = suzgec.suz(ayar, e["soru"], secenekler=sik, oneri=oneri, tur=e["tur"], konu="fikir")
        if s.karar == "SOR":
            kuyruk.append({"soru": e["soru"], "secenekler": sik, "oneri": oneri, "anahtar": e["anahtar"]})
        else:
            kararlar.append({"anahtar": e["anahtar"], "soru": e["soru"], "cevap": s.metin, "karar": s.karar, "kaynak": s.kaynak})
    kayit["sira_sorular"] = kuyruk
    kayit["soru_turu"] = "yapildi"
    if kararlar:
        kayit["sonuc"].setdefault("cevaplar", []).extend(kararlar)
    olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim="soru_turu", sor=len(kuyruk), otomatik=len(kararlar))


# --- Araştırma adımı (134b) -------------------------------------------------------------------------------------------
# İki ayrı oturum: iç tarama depoyu okur ama ağa çıkamaz; dış tarama ağa çıkar ama dosya okuyamaz (boş dizinde koşar).
# Böylece web sayfasındaki bir yönerge proje dosyasını dışarı taşıyamaz. Oturumlar yazamaz: kartı sürücü yazar.

IC_ARACLAR = "Read,Grep,Glob"
DIS_ARACLAR = "WebSearch,WebFetch"
IC_BOLUMLER = ("İç tarama", "Sorgular", "Seçilen yol", "Neden hazırı değil")
DIS_BOLUMLER = ("Dış tarama", "Sorgular", "Seçilen yol", "Neden hazırı değil", "Lisans")
AG_SORUSU = "Bu fikrin araştırmasında ağ (web araması) kullanılsın mı?"
AG_EVET = "Evet, ağda ara"
AG_HAYIR = "Hayır, yalnız proje içi"
AG_KAPALI_NOTU = "ağ kapalı, yapılmadı"


def _ic_istem(kayit: dict[str, Any]) -> str:
    benzer = ", ".join(str(b["fikir"]) for b in kayit["sonuc"].get("benzer", [])) or "yok"
    return (
        "Fikir merdiveninin iç basamakları. Bu depoda yalnız oku, hiçbir şey yazma.\n"
        f"Fikir notu: {kayit['not']}\nBenzer fikir kartları: {benzer}\n"
        "0) Gerekli mi? 1) Projede var mı (kod ve harita araması)? 2) Kurulu bağımlılık / platform yapıyor mu?\n"
        "Yanıt yalnız şu biçimde, Türkçe ve kısa. İlk satır `merdiven: N` (ilk tutan basamak 0, 1, 2; hiçbiri tutmuyorsa 5).\n"
        + "".join(f"## {b}\n" for b in IC_BOLUMLER)
        + "`Sorgular`a proje adı ya da kişisel bilgi koyma. `Neden hazırı değil` yalnız yeni yapı yazılacaksa dolar."
    )


def _dis_istem(kayit: dict[str, Any]) -> str:
    return (
        "Fikir merdiveninin dış basamağı: hazır açık kaynak. Kod indirme, yalnız README / API; depo uydurma.\n"
        f"Fikir notu: {kayit['not']}\n"
        "Önce derlenmiş dizin (awesome listeleri, public-apis, build-your-own-x), sonra serbest arama; S için en az 2, "
        "M 3, L 5 depo.\nYanıt yalnız şu biçimde, Türkçe ve kısa:\n"
        + "".join(f"## {b}\n" for b in DIS_BOLUMLER)
        + "`Dış tarama` tablosu: `| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |`; depo "
        "`sahip/ad`, karar kullan | uyarla | ilham | reddet, notta `liste kaynağı`. `Sorgular`a kişisel bilgi koyma."
    )


def _yanit_ayikla(metin: str, izinli: tuple[str, ...]) -> tuple[str, dict[str, str]]:
    """Model yanıtından `merdiven: N` ve izinli `## Bölüm` gövdeleri; boş bölüm ve tanınmayan başlık alınmaz."""
    merdiven = ""
    bolumler: dict[str, list[str]] = {}
    simdiki = ""
    for s in metin.splitlines():
        if s.startswith("## "):
            simdiki = s[3:].strip()
            if simdiki in izinli:
                bolumler[simdiki] = []
        elif not simdiki and (m := re.match(r"\s*merdiven:\s*([0-5])\b", s)):
            merdiven = m.group(1)
        elif simdiki in bolumler:
            bolumler[simdiki].append(s)
    return merdiven, {b: "\n".join(v).strip() for b, v in bolumler.items() if "\n".join(v).strip()}


def _claude(ayar: Ayar, istem: str, araclar: str, dizin: Path) -> tuple[str, dict[str, Any]]:
    """Başsız `claude -p`: (yanıt metni, ölçüm {sure_sn, token, cikti})."""
    from . import kos

    a = ayar.ham.get("arastirma", {})
    komut = saglayici.oturum_komutu(
        kos.claude_komutu(ayar), str(a.get("model", "sonnet")), str(a.get("efor", "medium")), "default", hafif=False
    )
    komut += ["--strict-mcp-config", "--disable-slash-commands", "--tools", araclar, "--allowedTools", araclar]
    ortam = saglayici.oturum_ortami(kos.hesap_sec(ayar))
    ortam["YH_KOS_SURUCU"] = "1"
    sure = int(a.get("sure_sn", 600))
    basla = time.monotonic()
    try:
        r = subprocess.run(
            komut, input=istem, cwd=dizin, env=ortam, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=sure,
        )
    except subprocess.TimeoutExpired as e:
        raise YhHata(f"araştırma {sure} sn'de bitmedi") from e
    except OSError as e:
        raise YhHata(f"claude çalıştırılamadı: {e}") from e
    if r.returncode != 0:
        raise YhHata(f"claude hata kodu {r.returncode}")
    u = saglayici.kullanim_ayikla(r.stdout, ayrinti=True) or {}
    olcum = {"sure_sn": round(time.monotonic() - basla, 2), "token": u.get("token", 0), "cikti": u.get("cikti", 0)}
    sonuclar = [
        o["result"]
        for o in saglayici.json_satirlari(r.stdout)
        if isinstance(o, dict) and o.get("type") == "result" and isinstance(o.get("result"), str)
    ]
    if not sonuclar:
        raise YhHata("claude yanıtında sonuç yok")
    return sonuclar[-1], olcum


def _cevap(kayit: dict[str, Any], soru: str) -> str:
    for c in reversed(kayit["sonuc"].get("cevaplar", [])):
        if c.get("soru") == soru:
            return str(c.get("cevap", ""))
    return ""


def _kart(ayar: Ayar, kayit: dict[str, Any]) -> str:
    """Sürücünün fikir kartı: yoksa açılır (kimlik kayda girer, yeniden denemede ikinci kart açılmaz)."""
    if kayit.get("fikir"):
        return str(kayit["fikir"])
    metin = " ".join(str(kayit["not"]).split())
    cevap = _cevap(kayit, EKSIKLER[2][2]).lower()
    boyut = next((b for ad, b in (("küçük", "S"), ("orta", "M"), ("büyük", "L")) if cevap.startswith(ad)), "M")
    fid = fikir.ac(ayar, metin[:70].strip(), amac=metin, boyut=boyut).id
    kayit["fikir"] = fid
    yaz(ayar, kayit)
    return fid


def arastirma_adimi(ayar: Ayar, kayit: dict[str, Any]) -> dict[str, Any]:
    """Merdiveni başsız yürütür, bulguyu karta yazar, süre ve jetonu ölçer. Hata olursa adım `arastir`da kalır.

    Ağ kuralı `[arastirma] ag`: `izinli` dış tarama koşar; `kapali` koşmaz; `sor` (varsayılan) kişiye kutudan sorar,
    yalnız açık "Evet" ağı açar. Merdiven 0-2'de durursa dış tarama gerekmez.
    """
    ag = str(ayar.ham.get("arastirma", {}).get("ag", "sor"))
    if ag not in ("izinli", "kapali"):
        if not kayit.get("ag_soruldu"):
            k = _soru_ac(ayar, kayit, {"soru": AG_SORUSU, "secenekler": [AG_EVET, AG_HAYIR], "oneri": AG_EVET})
            kayit["ag_soruldu"] = True
            kayit["bekleyen_kutu"] = k["kimlik"]
            yaz(ayar, kayit)
            olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim="arastir", kutu=k["kimlik"])
            return _cikti(kayit, "kutu", _soru_ozeti(k))
        ag = "izinli" if _cevap(kayit, AG_SORUSU).strip().lower().startswith("evet") else "kapali"
    fid = _kart(ayar, kayit)
    if fikir.kart_bul(ayar, fid).durum == "taslak":
        fikir.arastir(ayar, fid)
    yanit, olcum = _claude(ayar, _ic_istem(kayit), IC_ARACLAR, ayar.kok)
    merdiven, bolumler = _yanit_ayikla(yanit, IC_BOLUMLER)
    eksik = [b for b in ("İç tarama", "Seçilen yol") if b not in bolumler]
    if not merdiven or eksik:
        raise YhHata(f"araştırma yanıtı eksik: {', '.join(eksik) or 'merdiven satırı'}")
    if merdiven not in ("0", "1", "2"):
        if ag == "izinli":
            with tempfile.TemporaryDirectory(prefix="yh-arastir-") as bos:
                yanit, ek = _claude(ayar, _dis_istem(kayit), DIS_ARACLAR, Path(bos))
            dis = _yanit_ayikla(yanit, DIS_BOLUMLER)[1]
            if "Dış tarama" not in dis:
                raise YhHata("araştırma yanıtı eksik: Dış tarama")
            bolumler.update(dis)
            olcum = {a: round(olcum[a] + ek[a], 2) for a in olcum}
        else:
            bolumler["Dış tarama"] = AG_KAPALI_NOTU
    fikir.arastirma_yaz(ayar, fid, bolumler, merdiven)
    sonuc = {"fikir": fid, "merdiven": merdiven, "ag": ag, "bolumler": list(bolumler), **olcum}
    kayit["sonuc"]["arastir"] = sonuc
    if "arastir" not in kayit["biten"]:
        kayit["biten"].append("arastir")
    kayit["adim"] = ADIMLAR[3]
    yaz(ayar, kayit)
    olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim="arastir", fikir=fid, ag=ag, **olcum)
    return {**_cikti(kayit, "adim"), "arastir": sonuc}


# --- Kart, doğrulama, yerleştirme (135a) ------------------------------------------------------------------------------
# Kartı yazan oturum yalnız okur ve ağa çıkamaz: depo tablosu (`Dış tarama`) yalnız araştırmadan gelir, uydurulmaz.

KART_BOLUMLER = ("Amaç", "Kabul", "Boyut gerekçesi", "Neden hazırı değil", "Lisans", "Yapı taslağı", "Etki")
ARASTIRMA_IZI = ("depo", "lisans", "İç tarama", "Dış tarama", "Sorgular", "Seçilen yol")
YENIDEN = "Yeniden dene"
HAVUZ = "Fikri havuza al"


def _kart_istem(ayar: Ayar, kayit: dict[str, Any], k: fikir.Kart) -> str:
    from .anadal import alan_kodlari
    from .harita import Harita

    cevaplar = "".join(f"- {c['soru']} {c['cevap']}\n" for c in kayit["sonuc"].get("cevaplar", []) if c.get("cevap"))
    eksik = "".join(f"- {e}\n" for e in kayit.get("eksik", []))
    kart = "\n".join(k.yol.read_text(encoding="utf-8").splitlines())
    return (
        "Fikir kartını tamamla. Bu depoda yalnız oku, hiçbir şey yazma. Depo uydurma.\n"
        f"Fikir notu: {kayit['not']}\nKişinin cevapları:\n{cevaplar or '- yok'}\n"
        f"Haritadaki alan kodları: {', '.join(alan_kodlari(Harita.yukle(ayar)))}\nKart:\n{kart}\n"
        + (f"Önceki doğrulama şu eksiklerle düştü, gider:\n{eksik}" if eksik else "")
        + "Yanıt yalnız şu bölümler, Türkçe ve kısa:\n"
        + "".join(f"## {b}\n" for b in KART_BOLUMLER)
        + "`Yapı taslağı` biçimi: ilk satır `alan: KOD`, sonra `- 1 başlık` ve altında en az bir `  - 1a başlık | sade: "
        "düz cümle | dosyalar: a.py, b/`. `Neden hazırı değil` yalnız yeni yapı yazılacaksa, `Lisans` yalnız depo "
        "kullanılacak ya da uyarlanacaksa dolar."
    )


def _adim_bitir(ayar: Ayar, kayit: dict[str, Any], sonraki: str, **bilgi: Any) -> None:
    adim = kayit["adim"]
    if adim not in kayit["biten"]:
        kayit["biten"].append(adim)
    kayit["adim"] = sonraki
    yaz(ayar, kayit)
    olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim=adim, fikir=kayit.get("fikir", ""), **bilgi)


def kart_adimi(ayar: Ayar, kayit: dict[str, Any]) -> dict[str, Any]:
    """Araştırmanın boş bıraktığı kart bölümlerini başsız doldurur; yeniden denemede dönen bölümler üzerine yazılır."""
    fid = _kart(ayar, kayit)
    k = fikir.kart_bul(ayar, fid)
    yanit, olcum = _claude(ayar, _kart_istem(ayar, kayit, k), IC_ARACLAR, ayar.kok)
    bolumler = {b: v for b, v in _yanit_ayikla(yanit, KART_BOLUMLER)[1].items() if kayit.get("eksik") or not k.dolu(b)}
    if not bolumler:
        raise YhHata("kart yanıtında bölüm yok")
    fikir.arastirma_yaz(ayar, fid, bolumler)
    sonuc = {"fikir": fid, "bolumler": list(bolumler), **olcum}
    kayit["sonuc"]["kart"] = sonuc
    _adim_bitir(ayar, kayit, "dogrula", **olcum)
    return {**_cikti(kayit, "adim"), "kart": sonuc}


def _kutuya(ayar: Ayar, kayit: dict[str, Any], soru: str, secenekler: list[str]) -> dict[str, Any]:
    k = _soru_ac(ayar, kayit, {"soru": soru, "secenekler": secenekler, "oneri": secenekler[0]})
    kayit["bekleyen_kutu"] = k["kimlik"]
    kayit["bekleyen_tur"] = kayit["adim"]
    yaz(ayar, kayit)
    olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim=kayit["adim"], kutu=k["kimlik"])
    return _cikti(kayit, "kutu", _soru_ozeti(k))


def _havuza(ayar: Ayar, kayit: dict[str, Any]) -> dict[str, Any]:
    fikir.havuza(ayar, kayit["fikir"])
    kayit["durum"] = "bitti"
    _adim_bitir(ayar, kayit, kayit["adim"], havuz=True)
    return {**_cikti(kayit), "durum": "bitti", "havuz": True}


def dogrula_adimi(ayar: Ayar, kayit: dict[str, Any], cevap: str = "") -> dict[str, Any]:
    """Kart doğrulanır. Düşerse kutuya sorulur: havuz, ya da yeniden deneme (eksik araştırmadaysa `arastir`, değilse
    `kart`; kişinin serbest metni modele not olarak gider)."""
    fid = str(kayit["fikir"])
    if cevap == HAVUZ:
        return _havuza(ayar, kayit)
    if cevap:
        eksik = list(kayit.get("eksik", []))
        arastirma = any(iz in e for e in eksik for iz in ARASTIRMA_IZI)
        if cevap != YENIDEN:
            eksik.append(f"kişinin notu: {cevap}")
        kayit["eksik"] = eksik
        kayit["adim"] = "arastir" if arastirma else "kart"
        yaz(ayar, kayit)
        return _cikti(kayit, "adim")
    ag = str(kayit["sonuc"].get("arastir", {}).get("ag", "")) or None
    sonuc = fikir.dogrula(ayar, fid, ag=ag)
    kayit["sonuc"]["dogrula"] = sonuc
    if sonuc["eksik"]:
        kayit["eksik"] = sonuc["eksik"]
        ozet = "; ".join(sonuc["eksik"][:4])
        c = _kutuya(ayar, kayit, f"{fid} kartı doğrulamadan geçmedi ({ozet}). Ne yapılsın?", [YENIDEN, HAVUZ])
        return {**c, "dogrula": sonuc}
    kayit["eksik"] = []
    _adim_bitir(ayar, kayit, "yerlestir", dogrulanmadi=sonuc["dogrulanmadi"])
    return {**_cikti(kayit, "adim"), "dogrula": sonuc}


def yerlestir_adimi(ayar: Ayar, kayit: dict[str, Any], cevap: str = "") -> dict[str, Any]:
    """Kanıtlı kartı haritaya yerleştirir. Alan belirsizse ya da depolar doğrulanmadıysa alanı kişi seçer."""
    from .anadal import alan_kodlari
    from .harita import Harita

    fid = str(kayit["fikir"])
    if cevap == HAVUZ:
        return _havuza(ayar, kayit)
    kodlar = alan_kodlari(Harita.yukle(ayar))
    alan = cevap.strip().upper() if cevap.strip().upper() in kodlar else ""
    k = fikir.kart_bul(ayar, fid)
    taslak = fikir.taslak_oku(k)[0]
    gecersiz = bool(taslak) and taslak not in kodlar
    sonuc: dict[str, Any] = {}
    if alan or not (gecersiz or str(k.on.get("dogrulandi", "")) == "hayir"):
        sonuc = fikir.yerlestir(ayar, fid, alan=alan)
    if not sonuc or sonuc["karar"] == "SOR":
        adaylar = [a[1] for a in fikir.adaylar(ayar, k)]
        sira = [a for a in dict.fromkeys([taslak, *adaylar, *kodlar]) if a in kodlar]
        if not sira:
            raise YhHata("haritada alan yok: yerleştirilemez")
        neden = "depolar ağdan doğrulanmadı" if str(k.on.get("dogrulandi", "")) == "hayir" else "alan kesin değil"
        return _kutuya(ayar, kayit, f"{fid} hangi alana yerleşsin? ({neden}; başka alan kodu da yazılabilir)", [sira[0], HAVUZ])
    kayit["sonuc"]["yerlestir"] = sonuc
    _adim_bitir(ayar, kayit, "kos", alan=sonuc["alan"], maddeler=sonuc["maddeler"])
    return {**_cikti(kayit, "adim"), "yerlestir": sonuc}


# --- Koşu devri (135b) ------------------------------------------------------------------------------------------------


def _madde_sorulari(ayar: Ayar, kodlar: list[str]) -> list[dict[str, Any]]:
    """Fikrin maddeleri için bu projede bekleyen kutu soruları (kutu bütün projelerle ortaktır)."""
    from . import kutu

    aranan = {k.lower() for k in kodlar}
    kok = ayar.kok.resolve()
    return [
        {**_soru_ozeti(k)[0], "madde": k["madde"]}
        for k in kutu.bekleyenler()
        if str(k.get("madde", "")).lower() in aranan and Path(str(k.get("kok", ""))).resolve() == kok
    ]


def kos_adimi(ayar: Ayar, kayit: dict[str, Any]) -> dict[str, Any]:
    """Yerleşen maddeleri koşuya devreder, sonraki çağrılarda durumu JSON olarak döner.

    Koşu `kos` kipindedir (gece dalı ve commit yok). Zaten yürüyen koşu varsa ikincisi açılmaz. Duran koşu yalnız
    maddelerin durumu değiştiyse (ör. soru cevaplandı) ya da kişi kararı istemeden durduysa yeniden başlatılır; aynı
    yerde takılan koşu her sorguda yeniden açılmaz. Kişinin dur isteği ve dolu limit başlatmayı keser.
    """
    from . import kos

    kodlar = [str(k) for k in kayit["sonuc"].get("yerlestir", {}).get("maddeler", [])]
    d = kos.izle(ayar, kodlar)
    if not d["toplam"]:
        raise YhHata("koşuya verilecek madde yok")
    if d["biten"] == d["toplam"]:
        kayit["durum"] = "bitti"
        kayit["sonuc"]["kos"] = d
        _adim_bitir(ayar, kayit, "kos", biten=d["biten"])
        return {**_cikti(kayit), "durum": "bitti", "kos": d}
    iz = " ".join(f"{m['kod']}:{m['durum']}" for m in d["maddeler"])
    acik = any(m["durum"] in ("bekliyor", "suruyor") for m in d["maddeler"])
    once = kayit.get("devir_izi")
    devir = ""
    if (
        not d["calisiyor"]
        and acik
        and (once is None or once != iz or kos.yeniden_baslanir(ayar))
        and "dur isteği" not in d["son_cikis"]
        and not kos.dur_isareti(ayar).exists()
        and not kos.limit_doldu(ayar, time.time())
    ):
        devir = kos.devret(ayar, kip="gece", canli=kos.yasiyor)  # kişi yazınca durmasın
        kayit["devir_izi"] = iz
        yaz(ayar, kayit)
        olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kayit["kimlik"], adim="kos", devir=devir.splitlines()[0][:120])
        d["calisiyor"] = True
    sorular = _madde_sorulari(ayar, kodlar)
    bekliyor = "kutu" if sorular else "kos" if d["calisiyor"] else "durdu"
    return {**_cikti(kayit, bekliyor, sorular), "kos": {**d, "devir": devir}}


def surdur(ayar: Ayar, kimlik: str) -> dict[str, Any]:
    """Kaldığı adımdan sürer. Bekleyen kutu sorusu açıksa `bekliyor: kutu` döner; kapanmışsa cevabı kayda alıp sürer.

    Her çağrı en çok bir adım yürütür: soru turu (`kayit["sira_sorular"]`) boşalınca `soru` biter, sonraki çağrı
    `arastir`ı koşar (134b), ardından `kart`, `dogrula`, `yerlestir` (135a). `kos` adımı koşuyu devreder ve izler
    (135b): `bekliyor` kos | kutu | durdu, bütün maddeler bitince `durum: bitti`.
    """
    from . import kutu

    kayit = oku(ayar, kimlik)
    if kayit.get("durum") == "bitti":
        return {**_cikti(kayit), "durum": "bitti"}
    kid = kayit.get("bekleyen_kutu", "")
    tur, cevap = "", ""
    if kid:
        k = kutu.bul(kid)
        if k is not None and k.get("durum") == kutu.DURUM_BEKLIYOR:
            return _cikti(kayit, "kutu", _soru_ozeti(k))
        k = k or {}
        kayit["sonuc"].setdefault("cevaplar", []).append({"kutu": kid, "soru": k.get("soru", ""), "cevap": k.get("cevap", "")})
        kayit["bekleyen_kutu"] = ""
        tur, cevap = str(kayit.pop("bekleyen_tur", "")), str(k.get("cevap", "")).strip()
        yaz(ayar, kayit)
        olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kimlik, adim=kayit["adim"], cevap=kid)
    if kayit["adim"] == "kos":
        return kos_adimi(ayar, kayit)
    if kayit["adim"] == "arastir":
        return arastirma_adimi(ayar, kayit)
    if kayit["adim"] == "kart":
        return kart_adimi(ayar, kayit)
    if kayit["adim"] == "dogrula":
        return dogrula_adimi(ayar, kayit, cevap if tur == "dogrula" else "")
    if kayit["adim"] == "yerlestir":
        return yerlestir_adimi(ayar, kayit, cevap if tur == "yerlestir" else "")
    if kayit["adim"] == "soru":
        if kayit.get("soru_turu") == "bekliyor":
            soru_turu(ayar, kayit)
            yaz(ayar, kayit)
        kuyruk: list[dict[str, Any]] = kayit.get("sira_sorular", [])
        if kuyruk:
            s = kuyruk.pop(0)
            k = _soru_ac(ayar, kayit, s)
            kayit["sira_sorular"] = kuyruk
            kayit["bekleyen_kutu"] = k["kimlik"]
            yaz(ayar, kayit)
            olay.yaz(ayar.durum_dizini, "fikir_surucu", kimlik=kimlik, adim="soru", kutu=k["kimlik"])
            return _cikti(kayit, "kutu", _soru_ozeti(k))
        kayit["biten"].append("soru")
        kayit["adim"] = ADIMLAR[2]
        yaz(ayar, kayit)
    return _cikti(kayit, "adim")
