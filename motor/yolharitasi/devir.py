"""SONRAKİ ADIM kartı (`yh devir`, TASARIM §9). Kartı kod üretir; kurallar burada, ayarla değişir."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import olay, saglayici
from .ayar import VARSAYILAN_KADEMELER, VARSAYILAN_MODEL_ADI, Ayar
from .bicim import BITMIS, Madde, kutu_degistir, not_yaz
from .dogrula import dogrula
from .harita import Harita
from .metin import sade
from .sira import acar, bekleme_nedeni, havuzda, imlec, kapali_son_imlecler, son_evre_bekleyenler

CIZGI = "─" * 62
# Bugünkü (varsayılan) kademeler; asıl sıra ve adlar ayardan: `ayar.kademe` (K-0175, `[efor] kademeler / modeller`).
KADEMELER = list(VARSAYILAN_KADEMELER)
MODEL_ADI = dict(VARSAYILAN_MODEL_ADI)


@dataclass
class Efor:
    kademe: str
    neden: str

    @property
    def model(self) -> str:
        return self.kademe.split("-", 1)[0]

    def metin(self, adlar: dict[str, str]) -> str:
        model, efor = self.kademe.split("-", 1)
        return f"{adlar.get(model, model)} · {efor} · {self.neden}"


def _ayar_devir(ayar: Ayar) -> dict[str, Any]:
    return dict(ayar.ham.get("devir", {}))


def efor_tablo(ayar: Ayar, ham: str) -> Efor:
    """Anahtar sözcük tablosu (YEDEK, MOT-KOS-16): asıl karar madde eklerken Claude'un yazdığı `efor::`."""
    metin = sade(ham)
    e = Efor(ayar.kademe.varsayilan, "varsayılan")
    for kademe in reversed(ayar.kademe.sira):
        for anahtar in ayar.efor.get(kademe, []) or []:
            if sade(str(anahtar)).replace("-", " ") in metin.replace("-", " "):
                return Efor(kademe, str(anahtar).replace("-", " "))
    return e


def efor_sec(ayar: Ayar, h: Harita, m: Madde) -> Efor:
    """Maddenin `efor` → alanın → kategorinin `[efor.kategori]` ayarı → şablondaki kural tablosu (§9)."""
    kat = h.not_kategori_kodu(m.alan)
    kat_ayar = dict(ayar.efor.get("kategori", {})) if isinstance(ayar.efor.get("kategori"), dict) else {}
    if v := m.deger("efor"):
        e = Efor(v, "madde efor")
    elif v := m.alan.on_str("efor"):
        e = Efor(v, "alan efor")
    elif kat in kat_ayar:
        e = Efor(str(kat_ayar[kat]), f"kategori {kat}")
    else:
        e = efor_tablo(ayar, " ".join([m.baslik, m.alan.baslik, h.kategori_adi(m.alan), m.deger("kisi") or ""]))
    k = ayar.kademe
    if e.kademe not in k.sira:
        e = Efor(k.varsayilan, f"bilinmeyen efor {e.kademe}")
    sorunlu = any(x.get("olay") == "sorun" and x.get("id") == m.id for x in olay.oku(ayar.durum_dizini))
    if sorunlu and (ust := k.ust(e.kademe)) != e.kademe:
        e = Efor(ust, e.neden + "; +1: önceki deneme sorunla bitti")
    if m.deger("boyut") == "L" and k.sira.index(e.kademe) < k.sira.index(k.buyuk):
        e = Efor(k.buyuk, e.neden + "; boyut L")
    return e


def _neden(h: Harita, m: Madde, ters: dict[str, list[str]]) -> str:
    p = m.deger("oncelik")
    if p == "P0":
        return "açık sorunu çözüyor (P0)" if m.deger("sorun") else "P0"
    if p == "P1":
        return "canlıyı bozan iş (P1)"
    n = acar(h, m, ters)
    if n:
        return f"{n} işin önünü açıyor" + (", bağımlılığı bitti" if m.bagimli else "")
    if m.kutu == "/":
        return "yarım iş"
    return "bağımlılığı bitti, numara sırası" if m.bagimli else "numara sırası"


def tahmin(h: Harita, olaylar: list[dict[str, Any]], kalan: int) -> str:
    """Son 14 günün hızıyla kaba bitiş tahmini (Y3'te kilometre taşlarıyla incelir)."""
    simdi = datetime.now().astimezone()
    zamanlar = []
    for k in olaylar:
        if k.get("olay") == "bitti":
            try:
                z = datetime.fromisoformat(str(k["zaman"]))
            except (KeyError, ValueError):
                continue
            if simdi - z <= timedelta(days=14):
                zamanlar.append(z)
    if len(zamanlar) < 3 or kalan == 0:
        return "bitiş: veri az" if kalan else "bitti"
    gun = max(1.0, (simdi - min(zamanlar)).total_seconds() / 86400)
    hiz = len(zamanlar) / gun
    hafta = kalan / hiz / 7
    return f"bitiş ~{max(1, round(hafta))} hafta (olası {max(1, round(hafta * 0.7))}–{max(1, round(hafta * 1.5))})"


def transcript_yolu(ayar: Ayar, oturum: str) -> Path | None:
    """Claude Code oturum kaydı; yer bilgisi `saglayici`dan."""
    return saglayici.oturum_kaydi_yolu(ayar.kok, oturum)


def baglam_kullanim(yol: Path, kuyruk: int = 2_000_000) -> tuple[int, str] | None:
    """Ana zincirdeki son asistan iletisi: (`usage` toplamı = o anki bağlam token'ı, `message.model`). Sıkıştırma
    sonrası da doğru. Model kayıtta yoksa boş."""
    try:
        with yol.open("rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - kuyruk))
            veri = f.read()
    except OSError:
        return None
    for satir in reversed(veri.splitlines()):
        if b'"usage"' not in satir:
            continue
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(o, dict) or o.get("type") != "assistant" or o.get("isSidechain"):
            continue
        ileti = o.get("message") or {}
        u = ileti.get("usage") if isinstance(ileti, dict) else None
        if isinstance(u, dict):
            alan = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
            return sum(int(u.get(k) or 0) for k in alan), str(ileti.get("model") or "")
    return None


def baglam_token(yol: Path, kuyruk: int = 2_000_000) -> int | None:
    """Ana zincirdeki son asistan iletisinin `usage` toplamı = o anki bağlam (token)."""
    k = baglam_kullanim(yol, kuyruk)
    return k[0] if k else None


def _sayi(v: Any) -> int | None:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def pencere(ayar: Ayar, model: str = "") -> tuple[int | None, bool]:
    """Bağlam penceresi (token) ve tahmin mi (R-05). Sessiz varsayılan yok:
    1. `[kos] baglam_token`: kişinin ayarı, kesin.
    2. `[kos.pencere_tahmin]` tablosu (anahtar model kimliğinin parçası, örn. `opus = 200000`): ayarda, tahmin.
       Kayıttaki model kimliği 1M pencereyi ayırt etmez; o yüzden tahmin diye işaretlenir. En uzun eşleşen anahtar.
    3. İkisi de yoksa (None, False): yüzde bilinmiyor."""
    kos = ayar.ham.get("kos", {}) or {}
    if (n := _sayi(kos.get("baglam_token"))) is not None:
        return n, False
    tablo = kos.get("pencere_tahmin") or {}
    if model and isinstance(tablo, dict):
        ad = model.lower()
        for anahtar in sorted(tablo, key=len, reverse=True):
            if str(anahtar).strip() and str(anahtar).lower() in ad and (n := _sayi(tablo[anahtar])) is not None:
                return n, True
    return None, False


def baglam_yuzde(ayar: Ayar, token: int, model: str = "") -> int | None:
    """Bağlam yüzdesi; pencere bilinmiyorsa None (uydurulmaz). Tahmini pencere token'dan küçükse tahmin yanlış
    çıkmıştır (örn. 1M pencereli oturum): yine None."""
    return baglam_olcumu(ayar, token, model)[0]


def baglam_olcumu(ayar: Ayar, token: int, model: str = "") -> tuple[int | None, str]:
    """(yüzde, kaynak): kaynak `ayar` | `tahmin` | `bilinmiyor`."""
    tam, tahmini = pencere(ayar, model)
    if tam is None:
        return None, "bilinmiyor"
    if tahmini and token > tam:
        return None, "bilinmiyor"
    return min(100, round(100 * token / tam)), ("tahmin" if tahmini else "ayar")


def baglam_kaydet(ayar: Ayar, yuzde: int | None, kaynak: str, bayt: int = 0, oturum: str = "") -> None:
    """`baglam.json`: Stop kancası yazar. `yuzde` None ise bilinmiyor diye yazılır (bayttan kaba tahmin yazılmaz)."""
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    kayit = {"yuzde": yuzde, "kaynak": kaynak, "bayt": bayt, "oturum": oturum, "zaman": olay.simdi()}
    (ayar.durum_dizini / "baglam.json").write_text(json.dumps(kayit, ensure_ascii=False), encoding="utf-8", newline="\n")


def baglam_durumu(ayar: Ayar, oturum: str | None = None) -> tuple[int | None, str]:
    """Bu oturumun bağlamı: (yüzde, kaynak). Önce canlı: `CLAUDE_CODE_SESSION_ID` oturumunun kaydındaki son token sayısı
    ve model (Stop kancası tur sonunda yazar; `/yh-kos` zinciri tek turda koştuğu için baglam.json koşu boyunca bayat
    kalır). Yoksa baglam.json, ama başka oturumun yazdığı değer sayılmaz (sürücü alt oturumu / başka sohbet yanlış DEVRET
    vermesin). Pencere bilinmiyorsa yüzde None."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "") if oturum is None else oturum
    if sid and (y := transcript_yolu(ayar, sid)) and (k := baglam_kullanim(y)) is not None:
        return baglam_olcumu(ayar, k[0], k[1])
    yol = ayar.durum_dizini / "baglam.json"
    try:
        v = json.loads(yol.read_text(encoding="utf-8"))
        if sid and v.get("oturum") != sid:  # oturumu bilinmeyen (eski/etiketsiz) dosya da bu oturuma ait sayılmaz
            return None, "bilinmiyor"
        if v.get("yuzde") is None:
            return None, "bilinmiyor"
        return int(v["yuzde"]), str(v.get("kaynak") or "kayıt")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None, "bilinmiyor"


def baglam_oku(ayar: Ayar, oturum: str | None = None) -> int | None:
    """Bu oturumun bağlamı (%); bilinmiyorsa None (bkz. `baglam_durumu`)."""
    return baglam_durumu(ayar, oturum)[0]


def baglam_metni(yuzde: int | None, kaynak: str) -> str:
    """Kullanıcıya: `bağlam %40`, `bağlam ~%40 (tahmin)` ya da `bağlam bilinmiyor`."""
    if yuzde is None:
        return "bağlam bilinmiyor"
    return f"bağlam ~%{yuzde} (tahmin)" if kaynak == "tahmin" else f"bağlam %{yuzde}"


def kilometre_yuzde(h: Harita, ad: str) -> tuple[int, int]:
    yap = [m for m in h.maddeler.values() if m.yaprak and not havuzda(h, m) and h.kilometre(m) == ad and m.kutu != "-"]
    return sum(1 for m in yap if m.kutu == "x"), len(yap)


def oran(h: Harita) -> tuple[int, int, int]:
    """Kartın `Proje` oranı: (yüzde, biten, toplam); havuz ve `[-]` dışı yapraklar."""
    yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and not havuzda(h, m)]
    biten = sum(1 for m in yap if m.kutu == "x")
    return (100 * biten // len(yap) if yap else 0), biten, len(yap)


_ORAN = re.compile(r"%(\d+) \((\d+) / (\d+)\)")


@dataclass
class Tazelik:
    """Kayıtlı kart (`_durum/devir.md`) ile canlı durum farkı (R-18). Kart devir'in; okuyan yüzey yalnız bunu sorar."""

    bayat: bool
    nedenler: list[str]
    kayitli_oran: str | None
    canli_oran: str
    kayitli_siradaki: str | None
    canli_siradaki: str | None

    def satir(self) -> str:
        """Kartın içine konan işaret satırı; taze kartta boş."""
        if not self.bayat:
            return ""
        return f"Bayat   kayıtlı kart eski: {'; '.join(self.nedenler)} · yenile: yh devir"


def kayitli_satirlar(ayar: Ayar) -> list[str]:
    """`_durum/devir.md`'nin kod bloğu satırları (çerçeve dahil); dosya yoksa boş."""
    try:
        satirlar = (ayar.durum_dizini / "devir.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    if "```" not in satirlar:
        return []
    bas = satirlar.index("```") + 1
    son = next((i for i in range(bas, len(satirlar)) if satirlar[i] == "```"), len(satirlar))
    return satirlar[bas:son]


def _kayitli_siradaki(h: Harita, kart_: list[str]) -> str | None:
    """Kartın `Sırada` bloğundaki madde kodu: ilk satırın ilk sözcüğü ya da sade kipte `(KOD …)` satırı."""
    kodlar = {m.kod.lower(): m.kod for m in h.maddeler.values()}
    blok: list[str] = []
    for s in kart_:
        if s.startswith("Sırada"):
            blok = [s[len("Sırada") :]]
        elif blok and s.startswith(" "):
            blok.append(s)
        elif blok:
            break
    for s in blok:
        sozcuk = s.strip().lstrip("(").split(None, 1)
        if sozcuk and (kod := kodlar.get(sozcuk[0].lower())):
            return kod
    return None


def tazelik(ayar: Ayar, h: Harita | None = None) -> Tazelik | None:
    """Kayıtlı kart canlı oran ya da sıradaki işle çelişiyor mu (R-18). Kayıtlı kart yoksa None. Dosyaya yazmaz."""
    kart_ = kayitli_satirlar(ayar)
    if not kart_:
        return None
    h = h or Harita.yukle(ayar)
    yuzde, biten, toplam = oran(h)
    canli_oran = f"%{yuzde} ({biten} / {toplam})"
    proje = next((s for s in kart_ if s.startswith("Proje")), "")
    bul = _ORAN.search(proje)
    kayitli_oran = bul.group(0) if bul else None
    sm = imlec(h)
    canli_sira = sm.kod if sm else None
    kayitli_sira = _kayitli_siradaki(h, kart_)
    nedenler = []
    if kayitli_oran != canli_oran:
        nedenler.append(f"oran {kayitli_oran or '?'} → {canli_oran}")
    if kayitli_sira != canli_sira:
        nedenler.append(f"sıradaki {kayitli_sira or 'yok'} → {canli_sira or 'yok'}")
    return Tazelik(bool(nedenler), nedenler, kayitli_oran, canli_oran, kayitli_sira, canli_sira)


def kayitli_kart(ayar: Ayar, h: Harita | None = None) -> str:
    """Kayıtlı kartı okuyan yüzeyler için: bayatsa son çizginin önüne `Bayat` satırı (canlı oran / sıradaki) eklenir.
    Dosya değişmez; taze kart için `yh devir`."""
    kart_ = kayitli_satirlar(ayar)
    tz = tazelik(ayar, h) if kart_ else None
    if tz is not None and tz.bayat:
        yer = len(kart_) - 1 if kart_ and kart_[-1] == CIZGI else len(kart_)
        kart_ = [*kart_[:yer], tz.satir(), *kart_[yer:]]
    return "\n".join(kart_)


def _icinde(yol: Path, kok: Path) -> bool:
    try:
        yol.resolve().relative_to(kok.resolve())
    except ValueError:
        return False
    return True


def _kurtarma_metni(h: Harita, kurtarma: list[dict[str, Any]]) -> str:
    """MOT-BEY-9b (F-0049): oturumda sohbet kaç kez sıkıştırıldı ve son sıkıştırmada süren iş hangi kaynaktan yeniden kuruldu."""
    k = kurtarma[-1]
    m = h.maddeler.get(str(k.get("id"))) if k.get("id") else None
    kod = m.kod if m else k.get("kod")
    kaynak = f"ara kayıt {k['ara']}" if k.get("ara") else "yalnız sohbet özeti"
    is_ = f"{kod} işi {kaynak}" if kod else f"süren iş yoktu; {kaynak}"
    return f"sohbet {len(kurtarma)} kez özetlendi, yeniden kuruldu: {is_}"


YOLDA_SINIRI = 3


def _kosu_sonu_satirlari(ayar: Ayar, h: Harita, olaylar: list[dict[str, Any]]) -> list[str]:
    """Kartın `Commit` / `Yolda` satırları (MOT-BAS-132). `Yolda` en çok YOLDA_SINIRI satır, kalanı son satırda `(+N)`;
    aynı başlık bir kez; kapanmış sorun yazılmaz."""
    from . import kos

    bas = next((i for i in range(len(olaylar) - 1, -1, -1) if olaylar[i].get("olay") == "kos_sur_basla"), 0)
    kapali = {str(s.id) for s in h.sorunlar.values() if s.durum == "kapali"}
    kayit: list[dict[str, Any]] = []
    for i in range(bas, len(olaylar)):
        k = olaylar[i]
        if k.get("olay") == "sorun":
            sid = k.get("sorun")
            if str(sid) in kapali or any(x.get("olay") == "sorun_kapandi" and x.get("sorun") == sid for x in olaylar[i + 1 :]):
                continue
        kayit.append(k)
    commit: list[str] = []
    yolda: dict[str, str] = {}  # başlık → satır
    for s_ in kos.sonu_ozeti(ayar, kayit, h)["satirlar"]:
        if s_["tur"] == "commit":
            commit.append(f"Commit  {s_['metin']} {s_['ne_yapmali']}")
        else:
            yolda.setdefault(" ".join(str(s_["metin"]).split()).casefold(), f"Yolda   {s_['metin']} {s_['ne_yapmali']}")
    gorunen = list(yolda.values())[:YOLDA_SINIRI]
    if len(yolda) > YOLDA_SINIRI:
        gorunen[-1] += f" (+{len(yolda) - YOLDA_SINIRI})"
    return [*commit, *gorunen]


def motorlara_acilan(oturum: list[dict[str, Any]]) -> str:
    """Bu oturumda sürücüden motorlara açılan fikirler: `Motorlara açılan  Modelleyici F-0003, F-0004; Ses F-0001`."""
    gruplar: dict[str, list[str]] = {}
    for k in oturum:
        if k.get("olay") == "motor_fikir" and k.get("fikir"):
            gruplar.setdefault(str(k.get("motor", "?")), []).append(str(k["fikir"]))
    if not gruplar:
        return ""
    return "Motorlara açılan  " + "; ".join(f"{ad} {', '.join(fl)}" for ad, fl in gruplar.items())


# Kişinin "işi ben yaparım" cevabı (sade metinde): "Ben koşarım: <komut>; …", "Ben ucuz koşarım: …"
_KENDIM = re.compile(r"^ben\b[^:;.]*\b(kosarim|kosacagim|calistiririm|calistiracagim)\b")


def kosacaklari(ayar: Ayar, h: Harita) -> list[tuple[Madde, str]]:
    """Kişinin "ben koşarım" dediği, henüz kapanmamış işler (MOT-BEY-11): (madde, koşulacak iş). Maddenin en son kişi
    kararına bakılır; madde `[?]` ise yalnız o soruya verilmiş cevap sayılır (yeni soru soru olarak görünür)."""
    from .haritaveri import _son_cevaplar

    sonuc = []
    for kim, k in _son_cevaplar(ayar).items():
        m = h.maddeler.get(kim)
        if m is None or not m.yaprak or m.kutu not in " /?" or not _KENDIM.match(sade(k.cevap)):
            continue
        if m.kutu == "?" and sade(k.soru) != sade(m.deger("soru") or m.baslik):
            continue
        metin = re.sub(r"\s*\(panelden[^)]*\)\s*$", "", k.cevap)
        bas, ayrac, kalan = metin.partition(":")
        sonuc.append((m, (kalan if ayrac else bas).split(";", 1)[0].strip() or bas.strip()))
    return sonuc


def _analiz_satiri(ayar: Ayar, yaz: bool) -> str:
    """MOT-DVR-11b: kod değiştiği için eskiyen yarım hat adımları, tek satır; yoksa boş. `yaz`: kayda da işler."""
    from . import zincir
    from .yarim import SIRA

    bayat = zincir.tazele(ayar) if yaz and not ayar.salt_okuma else zincir.kod_bayatlari(ayar)
    if not bayat:
        return ""
    adlar = ", ".join(ad for kod, _, ad in SIRA if kod in bayat)
    dosyalar = sorted({d for ds in bayat.values() for d in ds})
    ornek = f"değişen: {dosyalar[0]}" + (f" +{len(dosyalar) - 1}" if len(dosyalar) > 1 else "") if dosyalar else ""
    neden = ornek or "kayıtlı commit bulunamadı"
    return f"{len(bayat)} yarım adım bayat ({adlar}) · {neden} · yh yarim --hepsi"


def _mechul_satiri(ayar: Ayar) -> str:
    """MOT-DVR-12a: yarım hat adımlarının yazdığı bilinmeyenler, tek satır (ilk üçü, kalanı sayı); yoksa boş."""
    from . import zincir

    hepsi = [m for _, m in zincir.bilinmeyenler(ayar)]
    if not hepsi:
        return ""
    ilk = "; ".join(m if len(m) <= 70 else m[:69] + "…" for m in hepsi[:3])
    kalan = f" (+{len(hepsi) - 3}, tümü: _durum/{zincir.DOSYA})" if len(hepsi) > 3 else ""
    return f"{len(hepsi)} bilinmeyen: {ilk}{kalan}"


def _vekil_satirlari(ayar: Ayar, oturum: list[dict[str, Any]], h: Harita) -> list[str]:
    """Bu oturumda vekil tarafından verilen ve kişi tarafından değiştirilmemiş kararlar (MOT-BEY-14b)."""
    from .bilgi import kararlar as _kararlar

    vekil_olaylar = [k for k in oturum if k.get("olay") == "vekil_karari"]
    if not vekil_olaylar:
        return []

    son_vekil: dict[str, int] = {}
    for i, k in enumerate(oturum):
        if k.get("olay") == "vekil_karari" and k.get("id"):
            son_vekil[str(k["id"])] = i
    gecersiz: set[str] = set()
    for i, k in enumerate(oturum):
        if k.get("olay") == "cevap" and k.get("id"):
            mid = str(k["id"])
            if mid in son_vekil and i > son_vekil[mid]:
                gecersiz.add(mid)

    try:
        karar_dict = {k.id: k for k in _kararlar(ayar)}
    except Exception:
        karar_dict = {}

    parcalar: list[str] = []
    for k in vekil_olaylar:
        mid = str(k.get("id") or "")
        if mid and mid in gecersiz:
            continue
        m = h.maddeler.get(mid)
        kod = m.kod if m else (mid or "proje")
        karar = karar_dict.get(str(k.get("karar", "")).upper())
        cevap_metni = karar.cevap[:50] if karar else str(k.get("karar", ""))
        parcalar.append(f"{kod}: {cevap_metni}")

    if not parcalar:
        return []
    ozet = "; ".join(parcalar[:2])
    if len(parcalar) > 2:
        ozet += f" (+{len(parcalar) - 2})"
    return [f"Vekil   {ozet}"]


def oturum_hat_adimlari(ayar: Ayar, h: Harita, son_devir: dict[str, Any] | None, bitenler: list[dict[str, Any]]) -> list[str]:
    """Son devirden beri zincire yazılan yarım hat adımlarının adları (MOT-BEY-20).

    Adım kendi komutuyla koşunca `hat:: yarim` maddesi kapanmaz, `bitti` olayı da yazılmaz; kart yine de saymalı.
    Bayat ya da onay bekleyen adım sayılmaz; maddesi bu oturumda `bitti` ile kapanmış adım iki kez sayılmaz."""
    from . import zincir
    from .yarim import SIRA

    adimlar = zincir.oku(ayar).get("adimlar") or {}
    if not adimlar:
        return []
    esik = 0.0
    if son_devir is not None:
        try:
            esik = datetime.fromisoformat(str(son_devir.get("zaman", ""))).timestamp()
        except ValueError:
            esik = 0.0
    sayilan = {
        str(h.maddeler[str(k["id"])].deger("asama") or "").lower()
        for k in bitenler
        if h.maddeler[str(k["id"])].deger("hat") == "yarim"
    }
    adlar: list[str] = []
    for kod, _, ad in SIRA:
        a = adimlar.get(kod)
        if not isinstance(a, dict) or a.get("bayat") or a.get("onay") == "bekliyor":
            continue
        if float(a.get("zaman") or 0) <= esik or kod.lower() in sayilan:
            continue
        adlar.append(ad)
    return adlar


def kart(ayar: Ayar, baglam: int | None = None, model: str = "", yaz: bool = True, calisma: Path | str | None = None) -> str:
    """SONRAKİ ADIM kartı. `calisma`: kartın okunduğu dizin (yoksa cwd); proje kökü dışındaysa Yaz `/yh <proje>:<ID>`."""
    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        geri_alinan: list[str] = []
        if yaz and (kapali := kapali_son_imlecler(h)):  # MOT-KOS-60c: kapısı kapalı son evre `[/]` → `[ ]`
            for kp in kapali:
                kutu_degistir(kp.alan.satirlar, kp, " ")
                not_yaz(kp.alan.yol, kp.alan.satirlar)
                geri_alinan.append(kp.kod)
                h = Harita.yukle(ayar)
        olaylar = olay.oku(ayar.durum_dizini)
        son_devir = max((i for i, k in enumerate(olaylar) if k.get("olay") == "devir"), default=-1)
        oturum = olaylar[son_devir + 1 :]
        onceki_model = model or (str(olaylar[son_devir].get("model", "")) if son_devir >= 0 else "")
        kaynak = "verilen"  # `--baglam` ile kişi verdi
        if baglam is None:
            baglam, kaynak = baglam_durumu(ayar)
        ayr = _ayar_devir(ayar)
        esik = int(ayr.get("baglam_esigi", 50))
        adlar = ayar.kademe.adlar
        ters = h.ters_bagimli()

        yuzde, biten_sayi, toplam = oran(h)
        proje = f"{ayar.ad} · %{yuzde} ({biten_sayi} / {toplam})"
        m = imlec(h)
        if m is not None and (km := h.kilometre(m)):
            b, t = kilometre_yuzde(h, km)
            proje += f" · {km.split(' ', 1)[0]} %{100 * b // t if t else 0}"
        proje += " · " + tahmin(h, olaylar, toplam - biten_sayi)

        bitenler = [k for k in oturum if k.get("olay") == "bitti" and k.get("id") in h.maddeler]
        if bitenler:
            bm = h.maddeler[str(bitenler[-1]["id"])]
            biten = f"{bm.deger('sade') or ''} ({bm.kod}) " if bm.deger("sade") else f"{bm.kod} {bm.baslik[:60]} "
            biten += f"· kanıt {str(bitenler[-1].get('kanit', ''))[:60]}"
            if len(bitenler) > 1:
                biten += f" (+{len(bitenler) - 1})"
        else:
            biten = "yok (bu oturumda kapanan madde yok)"
        if hat_adim := oturum_hat_adimlari(ayar, h, olaylar[son_devir] if son_devir >= 0 else None, bitenler):
            ek = f"{len(hat_adim)} yarım hat adımı ({', '.join(hat_adim[:4])}{' …' if len(hat_adim) > 4 else ''})"
            biten = f"{biten} · +{ek}" if bitenler else ek

        from . import onaytur

        tur_ = onaytur.bekleyen_tur(h)
        satirlar = [CIZGI.replace("─" * 14, "SONRAKİ ADIM ", 1).ljust(62, "─"), f"Proje   {proje}", f"Biten   {biten}"]
        yeni_nedenler: list[str] = []
        if geri_alinan:
            kodlar = ", ".join(geri_alinan)
            satirlar.append(f"Geri al  {kodlar}: son evre kapısı kapalı, [/] → [ ] (proje bitince ya da yh evre ac son)")
        if m is None:
            satirlar.append("Sırada  hazır madde yok (yh sor bekleyen_sorular)")
            if son_bekleyen := son_evre_bekleyenler(h):
                satirlar.append(
                    f"        son evre bekliyor: {len(son_bekleyen)} iş, proje bitince girer · şimdi açmak için: yh evre ac son"
                )
            ef = Efor(ayar.kademe.sira[0], "sırada iş yok")
        else:
            if sd := m.deger("sade"):
                satirlar.append(f"Sırada  {sd}")
                satirlar.append(f"        ({m.kod} {m.baslik[:70]} · {h.yol_adi(m)})")
            else:
                satirlar.append(f"Sırada  {m.kod} {m.baslik[:70]} · {h.yol_adi(m)}")
            satirlar.append(f"        neden: {_neden(h, m, ters)}")
            if tur_ is not None and tur_ is not m:  # MOT-BEY-21: kişide bekleyen onay turu varken açık dal önde sayılmaz
                satirlar.append(f"        önce kişi onayı: {tur_.kod} onay turu bekliyor (bu iş ondan sonra)")
            ef = efor_sec(ayar, h, m)
            calisilan = [
                h.maddeler[str(k["id"])] for k in oturum if k.get("olay") in ("bitti", "basla") and k.get("id") in h.maddeler
            ]
            if calisilan:
                son = calisilan[-1]
                if son.alan is not m.alan:
                    yeni_nedenler.append("sıradaki başka alanda")
                elif h.not_kategori_kodu(son.alan) != h.not_kategori_kodu(m.alan):
                    yeni_nedenler.append("başka kategori")
            for k in oturum:
                if k.get("olay") == "sorun" and k.get("cozum_id") in h.maddeler:
                    cm, sm = h.maddeler[str(k["cozum_id"])], h.maddeler.get(str(k.get("id")))
                    if sm is not None and cm.alan is not sm.alan:
                        yeni_nedenler.append("sorunun çözümü başka alanda")
                        break
        if onceki_model and onceki_model != ef.model:
            yeni_nedenler.append("model değişiyor")
        if baglam is not None and baglam >= esik:
            yeni_nedenler.insert(0, f"{baglam_metni(baglam, kaynak)} dolu")  # bilinmeyen yüzde YENİ demez (R-05)
        from . import kmkapi

        biten_km: list[str] = []
        for k in oturum:
            if k.get("olay") in ("bitti", "otomatik_bitti") and k.get("id") in h.maddeler:
                km = h.kilometre(h.maddeler[str(k["id"])])
                if km and km not in biten_km:
                    b, t = kilometre_yuzde(h, km)
                    if t and b == t:
                        biten_km.append(km)
        if biten_km:
            yeni_nedenler.append(f"kilometre taşı bitti: {biten_km[0]}")
        if yeni_nedenler:
            sohbet = "YENİ · " + ", ".join(dict.fromkeys(yeni_nedenler))
        else:
            sohbet = "AYNI · " + baglam_metni(baglam, kaynak)
        satirlar.append(f"Sohbet  {sohbet}")
        for km in biten_km:  # MOT-AG-2b (F-0043): komutsuz kilometre eskisi gibi kapanır, kart uyarır
            if kmkapi.sinanmadi(ayar, km):
                satirlar.append(f"Uyarı   kilometre {km} sınanmadı: bitti tanımının sınama komutu yok (dogrulama: <komut>)")
        satirlar.append(f"Model   {ef.metin(adlar)}")

        kosacak = kosacaklari(ayar, h)
        kendisinde = {x.id for x, _ in kosacak}
        sorular = [x for x in h.maddeler.values() if x.kutu == "?" and x.id not in kendisinde]
        el = [
            x
            for x in h.maddeler.values()
            if x.yaprak
            and x.kutu in " /"
            and x.id not in kendisinde
            and x.deger("kisi") in ("el", "§8")
            and not bekleme_nedeni(h, x, kapilar=False)
        ]
        senden = []
        if tur_ is not None:
            senden.append(f"onay turu bekliyor: {tur_.kod} (cevabın gelmeden ilerlemez)")
        if kosacak:
            km_, is_ = kosacak[0]
            senden.append(f"{len(kosacak)} işi sen koşacaksın (ilk: {km_.kod} {is_[:90]})")
        if sorular:
            senden.append(f"{len(sorular)} soru (ilk: {sorular[0].kod} {(sorular[0].deger('soru') or sorular[0].baslik)[:60]})")
        if el:
            senden.append(f"{len(el)} iş elinizi bekliyor (ilk: {el[0].kod} {el[0].baslik[:50]})")
        satirlar.append(f"Senden  {'; '.join(senden) if senden else 'hiçbir şey'}")
        satirlar.extend(_vekil_satirlari(ayar, oturum, h))
        if bayat_satiri := _analiz_satiri(ayar, yaz):
            satirlar.append(f"Analiz  {bayat_satiri}")
        if mechul := _mechul_satiri(ayar):
            satirlar.append(f"Meçhul  {mechul}")
        from . import istek

        if cs := istek.cozumsuz_satiri(h):
            satirlar.append(f"Sorun   {cs}")
        from .yapilanlar import bayrakli

        satirlar.extend(f"Bayrak  {b}" for b in bayrakli(h, oturum))  # MOT-KOS-63b (F-0044)
        gecis = [k for k in oturum if k.get("olay") == "kos_hesap_gecis"]
        if gecis:
            g = gecis[-1]
            satirlar.append(f"Hesap   {g.get('kimden')} → {g.get('kime')} ({g.get('limit')} limiti doldu; {len(gecis)} geçiş)")
        if kurtarma := [k for k in oturum if k.get("olay") == "kurtarma"]:  # MOT-BEY-9b (F-0049): özetten yeniden kurulan bilgi
            satirlar.append(f"Kurtarma {_kurtarma_metni(h, kurtarma)}")
        from . import kos

        satirlar.extend(f"Limit   {x}" for x in kos.limit_satirlari(ayar, datetime.now().timestamp()))
        satirlar.extend(_kosu_sonu_satirlari(ayar, h, olaylar))  # MOT-KOS-48c: koşu sonu hatırlatması
        if motor_satiri := motorlara_acilan(oturum):  # MOT-PRJ-2b (F-0062): sürücüden motorlara açılan fikirler
            satirlar.append(motor_satiri)
        eklenen = [k for k in oturum if k.get("olay") == "fikir_yerlesti"]
        if eklenen:
            e = eklenen[-1]
            satirlar.append(f"Eklenen {e.get('fikir')} → {', '.join(map(str, e.get('maddeler', [])))}")
        else:
            hatalar = [b for b in dogrula(ayar, h) if b.seviye == "hata"]
            if hatalar:
                satirlar.append(f"Not     {len(hatalar)} biçim hatası (yh dogrula): {hatalar[0].mesaj[:60]}")
        kritik_soru = any(acar(h, x, ters) > 0 or any(c.kutu not in BITMIS for c in x.cocuklar) for x in sorular)
        baska = not _icinde(Path(calisma) if calisma is not None else Path.cwd(), ayar.kok)
        if kritik_soru:
            yaz_satiri = "/yh sorular"
        elif m is None:
            yaz_satiri = "/yh"
        elif not yeni_nedenler and not baska:
            yaz_satiri = "devam"
        else:
            # Tam komut (EKL-KUR-3e): sıradaki madde adıyla; kart başka projede okunuyorsa klasör adı önekiyle (yerimi.coz).
            yaz_satiri = f"/yh {ayar.kok.resolve().name}:{m.kod}" if baska else f"/yh {m.kod}"
        satirlar.append(f"Yaz     {yaz_satiri}")
        satirlar.append(CIZGI)
        metin = "\n".join(satirlar)
        if yaz:
            not_yaz(ayar.durum_dizini / "devir.md", ["# Devir", "", "```", *satirlar, "```"])
            olay.yaz(ayar.durum_dizini, "devir", model=ef.model, sohbet=sohbet.split(" ", 1)[0], siradaki=m.id if m else None)
        return metin
