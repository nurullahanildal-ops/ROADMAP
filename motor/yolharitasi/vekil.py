"""MOT-BEY-13: kutuda bekleyen (`[?]`) soruları vekil cevaplar (F-0084), en az tokenle.

Süzgeç (`suzgec.suz`) yalnız yeni soruyu görür; vekil açılmadan önce sorulmuş ya da motorun kendi yazdığı sorular
`[?]` kalıyordu. Sürücü her madde seçiminde `surucu_gecisi` çağırır, kişi `yh vekil` ile elle koşar.

Katmanlar (MOT-BEY-13b): 1) sıfır token: kişinin proje geneli önceki kararı ya da soruda öneri varsa motor kodu cevaplar;
2) yalnız önerisiz soru en ucuz modele (`[vekil] model`, varsayılan haiku; araçsız tek `claude -p`) gider, girdi yalnız
soru + seçenekler + proje amacı, dosya okunmaz; geçiş başına en çok `EN_COK_MODEL` çağrı, aynı soru önbellekten
(`_durum/vekil_model.json`) bir daha sorulmaz; 3) kritik soru kişiye kalır (model hiç çağrılmaz). Geçiş başına harcanan
token `vekil_gecis` olayına yazılır. Kapatma: `[vekil] model = ""` ya da `YH_VEKIL_MODEL=0`.

Kişiye kalan: kritik soru (`suzgec.kritik`), kişi / korunan yol kapısı (`onay::` yalnız kişiden gelir), izin denetiminin
durdurduğu iş, "ben yaparım" cevabı, hat aşaması onayı, önerisiz soru, aynı maddede vekilin bir kez cevapladığı soru.
Ekip kipinde soruyu sahibi cevaplar (MOT-EKP-16): işaretsiz soru ana makinenindir.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from typing import Any

from . import olay, suzgec
from .ayar import KISI_AYAR_ADI, Ayar, kisi_vekil
from .bilgi import kararlar
from .harita import Harita
from .hata import YhHata

YER_SORUSU = "Yeni maddelerde yer / sıra"
YER_KALSIN = "Maddeler böyle kalsın"
MODEL = "haiku"
EN_COK_MODEL = 3
ZAMAN = 120
ONBELLEK = "vekil_model.json"

Model = Callable[[Ayar, str, str], tuple[str, int]]  # (ayar, istem, model) -> (metin çıktı, harcanan token)


def ac() -> str:
    """`yh vekil ac`: bu makinede kişi ayarını açar. Var olan `[vekil]` bölümüne dokunmaz, yoksa sona ekler."""
    from . import kutu

    if kisi_vekil():
        return "vekil bu makinede zaten açık"
    yol = kutu.dizin() / KISI_AYAR_ADI
    eski = yol.read_text(encoding="utf-8-sig") if yol.is_file() else ""
    if "[vekil]" in eski:
        raise YhHata(f"{yol} içinde [vekil] kapalı yazılmış; açmak için orada `acik = true` yap")
    yol.parent.mkdir(parents=True, exist_ok=True)
    ayrac = "\n" if eski and not eski.endswith("\n") else ""
    yol.write_text(f"{eski}{ayrac}[vekil]\nacik = true\n", encoding="utf-8", newline="\n")
    return f"vekil açıldı ({yol}); kritik olmayan soruları yh cevaplar"


def _bizim(ayar: Ayar, m: Any) -> bool:
    from . import ekip

    rol = ekip.makine_rolu(ayar.kok)
    if not rol:
        return True
    sahip = str(m.deger("soru_makine") or "")
    return sahip == ekip.makine_adi(ayar.kok) if sahip else rol == "ana"


def model_adi(ayar: Ayar) -> str:
    """Katman 2 modeli; boş = katman kapalı (önerisiz soru kişiye kalır)."""
    if os.environ.get("YH_VEKIL_MODEL", "").strip() == "0":
        return ""
    bolum = ayar.ham.get("vekil", {})
    deger = bolum.get("model", MODEL) if isinstance(bolum, dict) else MODEL
    return str(deger or "").strip()


def _token(v: dict[str, Any]) -> int:
    u = v.get("usage")
    if not isinstance(u, dict):
        return 0
    alanlar = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return sum(x for a in alanlar if isinstance(x := u.get(a), int))


def claude_sor(ayar: Ayar, istem: str, mdl: str) -> tuple[str, int]:
    """Araçsız, en düşük eforlu tek `claude -p` çağrısı; (cevap metni, token). Hata: ("", 0)."""
    from .kos import claude_komutu

    komut = [*claude_komutu(ayar), "-p", "--output-format", "json", "--model", mdl, "--effort", "low", "--tools", ""]
    komut += ["--strict-mcp-config", "--disable-slash-commands"]
    try:
        r = subprocess.run(  # noqa: S603
            komut, input=istem, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=ZAMAN, cwd=ayar.kok, env={**os.environ, "YH_KOS_SURUCU": "1"},
        )
    except (OSError, subprocess.SubprocessError):
        return "", 0
    try:
        v = json.loads(r.stdout)
    except ValueError:
        return "", 0
    if not isinstance(v, dict):
        return "", 0
    return (str(v.get("result") or "") if r.returncode == 0 else ""), _token(v)


def istem(soru: str, secenekler: list[str], amac: str) -> str:
    """Katman 2 girdisi: yalnız soru, seçenekler ve proje amacı."""
    return "\n".join([
        "Bir yazılım projesinde kişinin yerine iç plan sorusu cevaplıyorsun. Dosya okuma, açıklama yazma.",
        f"Proje amacı: {amac or 'bilinmiyor'}",
        f"Soru: {soru}",
        "Seçenekler:",
        *(f"{i}) {x}" for i, x in enumerate(secenekler, 1)),
        "Projenin amacına en uygun seçeneğin yalnız numarasını yaz. Kişinin kendi kararı gerekiyorsa 0 yaz.",
    ])


def ayikla(cikti: str, secenekler: list[str]) -> str:
    """Model çıktısındaki ilk sayı geçerli seçenek numarasıysa o seçenek, değilse boş."""
    s = re.search(r"\d+", cikti or "")
    n = int(s.group()) if s else 0
    return secenekler[n - 1] if 1 <= n <= len(secenekler) else ""


def _anahtar(soru: str, secenekler: list[str]) -> str:
    return hashlib.sha1("\n".join([soru, *secenekler]).encode("utf-8")).hexdigest()[:16]


def _onbellek(ayar: Ayar) -> dict[str, str]:
    try:
        v = json.loads((ayar.durum_dizini / ONBELLEK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(k): str(d) for k, d in v.items()} if isinstance(v, dict) else {}


def _onbellek_yaz(ayar: Ayar, ob: dict[str, str]) -> None:
    ayar.durum_dizini.mkdir(parents=True, exist_ok=True)
    (ayar.durum_dizini / ONBELLEK).write_text(json.dumps(ob, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def _kisinin_karari(ayar: Ayar, h: Harita, m: Any, soru: str, secenekler: list[str]) -> str:
    """Katman 1: kişinin proje geneli önceki kararı (vekilin kendi kararı sayılmaz)."""
    k = suzgec.onceki_karar(ayar, h, soru, m.id, str(m.deger("konu") or ""))
    if k is None or k.kaynak != "kisi" or k.kapsam not in ("proje", "hepsi"):
        return ""
    return k.cevap if not secenekler or k.cevap in secenekler else ""


class _Gecis:
    """Bir geçişin model katmanı: amaç bir kez okunur, çağrı sayısı ve token toplanır."""

    def __init__(self, ayar: Ayar, model: Model | None) -> None:
        self.ayar, self.model, self.mdl = ayar, model, model_adi(ayar) if model is not None else ""
        self.cagri, self.token = 0, 0
        self._amac: str | None = None
        self.ob = _onbellek(ayar) if self.mdl else {}

    def amac(self) -> str:
        if self._amac is None:
            from .mimari import amac

            try:
                self._amac = amac(self.ayar)[0]
            except Exception:  # noqa: BLE001  amaç okunamazsa model amaçsız sorulur
                self._amac = ""
        return self._amac

    def sec(self, soru: str, secenekler: list[str]) -> tuple[str, str]:
        """(seçim, "") ya da ("", neden)."""
        if not self.mdl or self.model is None or len(secenekler) < 2:
            return "", "öneri yok"
        anahtar = _anahtar(soru, secenekler)
        if anahtar in self.ob:
            secim = self.ob[anahtar]
            return (secim, "") if secim in secenekler else ("", "öneri yok, model seçemedi")
        if self.cagri >= EN_COK_MODEL:
            return "", "öneri yok, model sırası sonraki geçişte"
        self.cagri += 1
        metin, token = self.model(self.ayar, istem(soru, secenekler, self.amac()), self.mdl)
        self.token += token
        secim = ayikla(metin, secenekler)
        self.ob[anahtar] = secim
        _onbellek_yaz(self.ayar, self.ob)
        return (secim, "") if secim else ("", "öneri yok, model seçemedi")


def _sec(ayar: Ayar, h: Harita, m: Any, g: _Gecis) -> tuple[str, str, str]:
    """(cevap, "", katman) ya da ("", kişiye kalma nedeni, "")."""
    from .sira import kapi

    soru = str(m.deger("soru") or "")
    secenekler = [str(x) for x in m.alanlar.get("secenek", [])]
    neden = kapi(h, m, otomatik=True) or ""
    if suzgec.KAPI_SORUSU in soru or neden.startswith(("kapı: kişi", "kapı: korunan")):
        return "", "kişi onayı kapısı", ""
    if m.deger("hat"):
        return "", "hat aşaması onayı", ""
    if not soru:
        return "", "soru metni yok", ""
    tur, secim, katman = "", str(m.deger("oneri") or ""), "oneri"
    if soru.startswith(YER_SORUSU):  # vekil taşıma yapmaz: "yapılsın" yazıp yapmamak yanlış kayıt olur (fikir.kapi)
        tur, secim = "yer", YER_KALSIN if YER_KALSIN in secenekler else ""
    # katman 3 önce: kritik soru için model çağrılmaz
    if kritik := suzgec.kritik(ayar, soru, tur, str(m.deger("konu") or ""), m):
        return "", f"kritik: {kritik}", ""
    if any(k.kaynak == suzgec.VEKIL and k.dugum == m.id and k.soru == soru for k in kararlar(ayar)):
        return "", "vekil bir kez cevapladı, soru yeniden geldi", ""
    if tur != "yer" and (onceki := _kisinin_karari(ayar, h, m, soru, secenekler)):
        secim, katman = onceki, "onceki_karar"
    if not secim and tur != "yer":
        secim, neden = g.sec(soru, secenekler)
        if neden:
            return "", neden, ""
        katman = "model"
    if not secim:
        return "", "öneri yok", ""
    if engel := suzgec.vekil_diyemez(ayar, secim):
        return "", engel, ""
    return secim, "", katman


GEREKCE = {
    "oneri": "vekil: kritik değil, önerilen seçenek uygulandı",
    "onceki_karar": "vekil: kritik değil, kişinin önceki kararı uygulandı",
    "model": "vekil: kritik değil, önerisiz soruda ucuz model seçti",
}


def gecis(ayar: Ayar, model: Model | None = None) -> dict[str, Any]:
    """Bekleyen soruların tek geçişi. Döner: `cevaplanan` (kod, karar · cevap), `kalan` (kod, neden), `model` (çağrı
    sayısı), `token`. `model` verilmezse katman 2 kapalıdır (önerisiz soru kişiye kalır)."""
    sonuc: dict[str, Any] = {"cevaplanan": [], "kalan": [], "model": 0, "token": 0}
    if not ayar.vekil:
        return sonuc
    g = _Gecis(ayar, model)
    for kimlik in [m.id for m in Harita.yukle(ayar).maddeler.values() if m.kutu == "?"]:
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        if not _bizim(ayar, m):
            sonuc["kalan"].append((m.kod, "öteki makinenin sorusu"))
            continue
        secim, neden, katman = _sec(ayar, h, m, g)
        if neden:
            sonuc["kalan"].append((m.kod, neden))
            continue
        r = suzgec.cevap(ayar, kimlik, secim, kaynak=suzgec.VEKIL, gerekce=GEREKCE[katman])
        olay.yaz(ayar.durum_dizini, "vekil_karari", id=kimlik, karar=r["karar"], bekleyen=True, katman=katman)
        sonuc["cevaplanan"].append((m.kod, f"{r['karar']} · {secim}"))
    sonuc["model"], sonuc["token"] = g.cagri, g.token
    if sonuc["cevaplanan"] or g.cagri:  # boş geçiş olay günlüğünü doldurmaz
        olay.yaz(
            ayar.durum_dizini, "vekil_gecis", cevaplanan=len(sonuc["cevaplanan"]), kalan=len(sonuc["kalan"]),
            model=g.cagri, token=g.token,
        )
    return sonuc


def surucu_gecisi(ayar: Ayar) -> None:
    """Sürücünün her seçimde çağırdığı geçiş: hata koşuyu düşürmez, olaya yazılır."""
    try:
        gecis(ayar, model=claude_sor)
    except Exception as e:  # noqa: BLE001
        olay.yaz(ayar.durum_dizini, "vekil_hata", hata=f"{type(e).__name__}: {e}"[:300])


def komut(ayar: Ayar) -> str:
    if not ayar.vekil:
        return "vekil bu makinede kapalı; açmak için: yh vekil ac"
    s = gecis(ayar, model=claude_sor)
    olcum = f" (ucuz model {s['model']} kez, {s['token']} token)" if s["model"] else " (0 token)"
    return "\n".join([
        f"vekil: {len(s['cevaplanan'])} soru cevaplandı, {len(s['kalan'])} soru kaldı{olcum}",
        *(f"- {kod}: {ne}" for kod, ne in s["cevaplanan"]),
        *(f"- {kod} kişide: {ne}" for kod, ne in s["kalan"]),
    ])
