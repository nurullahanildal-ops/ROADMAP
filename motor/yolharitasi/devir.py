"""SONRAKİ ADIM kartı (`yh devir`, TASARIM §9). Kartı kod üretir; kurallar burada, ayarla değişir."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import BITMIS, Madde, not_yaz
from .dogrula import dogrula
from .harita import Harita
from .metin import sade
from .sira import acar, bekleme_nedeni, havuzda, imlec, son_evre_bekleyenler

CIZGI = "─" * 62
KADEMELER = ["sonnet-low", "sonnet-medium", "opus-high", "opus-xhigh"]
MODEL_ADI = {"sonnet": "Sonnet 5.5", "opus": "Opus 5.5"}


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
    e = Efor(str(ayar.efor.get("varsayilan", "sonnet-medium")), "varsayılan")
    for kademe in reversed(KADEMELER):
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
    if e.kademe not in KADEMELER:
        e = Efor("sonnet-medium", f"bilinmeyen efor {e.kademe}")
    sira = KADEMELER.index(e.kademe)
    sorunlu = any(k.get("olay") == "sorun" and k.get("id") == m.id for k in olay.oku(ayar.durum_dizini))
    if sorunlu and sira < len(KADEMELER) - 1:
        sira += 1
        e = Efor(KADEMELER[sira], e.neden + "; +1: önceki deneme sorunla bitti")
    if m.deger("boyut") == "L" and sira < 2:
        e = Efor("opus-high", e.neden + "; boyut L")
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
    """Claude Code oturum kaydı: `<CLAUDE_CONFIG_DIR | ~/.claude>/projects/<kök, harf-rakam dışı '-'>/<oturum>.jsonl`."""
    ana = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    yol = ana / re.sub(r"[^A-Za-z0-9]", "-", str(ayar.kok)) / f"{oturum}.jsonl"
    if yol.is_file():
        return yol
    # Oturum başka bir kökte açılmış olabilir (örnek proje, alt klasör) ya da öteki hesabın dizininde: kimliğe göre ara.
    for taban in dict.fromkeys([ana, *sorted(Path.home().glob(".claude*/projects"))]):
        try:
            for y in taban.glob(f"*/{oturum}.jsonl"):
                return y
        except OSError:
            continue
    return None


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


def _icinde(yol: Path, kok: Path) -> bool:
    try:
        yol.resolve().relative_to(kok.resolve())
    except ValueError:
        return False
    return True


def kart(ayar: Ayar, baglam: int | None = None, model: str = "", yaz: bool = True, calisma: Path | str | None = None) -> str:
    """SONRAKİ ADIM kartı. `calisma`: kartın okunduğu dizin (yoksa cwd); proje kökü dışındaysa Yaz `/yh <proje>:<ID>`."""
    with olay.Kilit(ayar.durum_dizini):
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
        adlar = {**MODEL_ADI, **dict(ayar.efor.get("modeller", {}) or {})}
        ters = h.ters_bagimli()

        yap = [m for m in h.maddeler.values() if m.yaprak and m.kutu != "-" and not havuzda(h, m)]
        biten_sayi = sum(1 for m in yap if m.kutu == "x")
        yuzde = 100 * biten_sayi // len(yap) if yap else 0
        proje = f"{ayar.ad} · %{yuzde} ({biten_sayi} / {len(yap)})"
        m = imlec(h)
        if m is not None and (km := h.kilometre(m)):
            b, t = kilometre_yuzde(h, km)
            proje += f" · {km.split(' ', 1)[0]} %{100 * b // t if t else 0}"
        proje += " · " + tahmin(h, olaylar, len(yap) - biten_sayi)

        bitenler = [k for k in oturum if k.get("olay") == "bitti" and k.get("id") in h.maddeler]
        if bitenler:
            bm = h.maddeler[str(bitenler[-1]["id"])]
            biten = f"{bm.deger('sade') or ''} ({bm.kod}) " if bm.deger("sade") else f"{bm.kod} {bm.baslik[:60]} "
            biten += f"· kanıt {str(bitenler[-1].get('kanit', ''))[:60]}"
            if len(bitenler) > 1:
                biten += f" (+{len(bitenler) - 1})"
        else:
            biten = "yok (bu oturumda kapanan madde yok)"

        satirlar = [CIZGI.replace("─" * 14, "SONRAKİ ADIM ", 1).ljust(62, "─"), f"Proje   {proje}", f"Biten   {biten}"]
        yeni_nedenler: list[str] = []
        if m is None:
            satirlar.append("Sırada  hazır madde yok (yh sor bekleyen_sorular)")
            if son_bekleyen := son_evre_bekleyenler(h):
                satirlar.append(
                    f"        son evre bekliyor: {len(son_bekleyen)} iş, proje bitince girer · şimdi açmak için: yh evre ac son"
                )
            ef = Efor("sonnet-low", "sırada iş yok")
        else:
            if sd := m.deger("sade"):
                satirlar.append(f"Sırada  {sd}")
                satirlar.append(f"        ({m.kod} {m.baslik[:70]} · {h.yol_adi(m)})")
            else:
                satirlar.append(f"Sırada  {m.kod} {m.baslik[:70]} · {h.yol_adi(m)}")
            satirlar.append(f"        neden: {_neden(h, m, ters)}")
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
        for k in oturum:
            if k.get("olay") in ("bitti", "otomatik_bitti") and k.get("id") in h.maddeler:
                km = h.kilometre(h.maddeler[str(k["id"])])
                if km:
                    b, t = kilometre_yuzde(h, km)
                    if t and b == t:
                        yeni_nedenler.append(f"kilometre taşı bitti: {km}")
                        break
        if yeni_nedenler:
            sohbet = "YENİ · " + ", ".join(dict.fromkeys(yeni_nedenler))
        else:
            sohbet = "AYNI · " + baglam_metni(baglam, kaynak)
        satirlar.append(f"Sohbet  {sohbet}")
        satirlar.append(f"Model   {ef.metin(adlar)}")

        sorular = [x for x in h.maddeler.values() if x.kutu == "?"]
        el = [
            x
            for x in h.maddeler.values()
            if x.yaprak and x.kutu in " /" and x.deger("kisi") in ("el", "§8") and not bekleme_nedeni(h, x, kapilar=False)
        ]
        senden = []
        if sorular:
            senden.append(f"{len(sorular)} soru (ilk: {sorular[0].kod} {(sorular[0].deger('soru') or sorular[0].baslik)[:60]})")
        if el:
            senden.append(f"{len(el)} iş elinizi bekliyor (ilk: {el[0].kod} {el[0].baslik[:50]})")
        satirlar.append(f"Senden  {'; '.join(senden) if senden else 'hiçbir şey'}")
        from . import istek

        if cs := istek.cozumsuz_satiri(h):
            satirlar.append(f"Sorun   {cs}")
        gecis = [k for k in oturum if k.get("olay") == "kos_hesap_gecis"]
        if gecis:
            g = gecis[-1]
            satirlar.append(f"Hesap   {g.get('kimden')} → {g.get('kime')} ({g.get('limit')} limiti doldu; {len(gecis)} geçiş)")
        from . import kos

        satirlar.extend(f"Limit   {x}" for x in kos.limit_satirlari(ayar, datetime.now().timestamp()))
        for s_ in kos.sonu_ozeti(ayar, h=h)["satirlar"]:  # MOT-KOS-48c: koşu sonu hatırlatması
            satirlar.append(f"{'Commit' if s_['tur'] == 'commit' else 'Yolda':<8}{s_['metin']} {s_['ne_yapmali']}")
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
