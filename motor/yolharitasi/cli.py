"""`python -m yolharitasi <komut>` = `yh` (TASARIM §6)."""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import __version__, ag, gorunum, islem, kalip, kurulum, olay, sozlesme
from .ayar import Ayar, kok_bul, yukle
from .bicim import Madde
from .dogrula import dogrula
from .harita import Harita
from .hata import YhHata
from .metin import benzerlik
from .sira import bekleme_nedeni, imlec, sirala

_DUGUMLU = ("backend", "yapi", "bulgular", "amac", "taban", "bosluk", "topla", "ayikla", "sira", "tur")


def _ayar(a: argparse.Namespace) -> Ayar:
    return yukle(Path(a.kok) if a.kok else None)


def _kapi_satirlari(denetim: dict[str, Any]) -> list[str]:
    """Oluşturma kapısının (MOT-DZN-4a) ekrana yazılan sonucu; bulgu ve taşıma yoksa boş."""
    satirlar = [f"  yer kapısı: taşındı {eski} → {yeni}" for eski, yeni in denetim["eslesme"].items()]
    satirlar += [f"  yer / sıra: {ozet}" for ozet in denetim["bulgular"]]
    if denetim["soru"] == "SOR":
        satirlar.append("  tek soru kişiye soruldu")
    return satirlar


def _otomatik(a: argparse.Namespace) -> bool:
    return bool(getattr(a, "otomatik", False)) or os.environ.get("YH_OTOMATIK") == "1"


class _Ayristirici(argparse.ArgumentParser):
    """Python 3.11 argparse farkını bütün alt komutlarda kapatır (3.12 düzeltti; alt ayrıştırıcılar sınıfı devralır).

    3.11 `nargs='?'` / `'*'` konumluyu seçeneklerden önce boş eşler; sonra gelen değer "unrecognized" olur.
    Önde hâlâ seçenek varken boş eşleşen konumlular ertelenir.
    """

    if sys.version_info < (3, 12):

        def _match_arguments_partial(self, actions, arg_strings_pattern):  # type: ignore[no-untyped-def]
            sayilar = super()._match_arguments_partial(actions, arg_strings_pattern)
            if "O" in arg_strings_pattern:
                while sayilar and sayilar[-1] == 0 and actions[len(sayilar) - 1].nargs in ("?", "*"):
                    sayilar.pop()
            return sayilar


def _ayristirici() -> argparse.ArgumentParser:
    p = _Ayristirici(prog="yh", description="yol haritası motoru")
    p.add_argument("--kok", help="proje kökü (.yolharitasi.toml olan klasör)")
    p.add_argument("--surum", action="version", version=__version__)
    alt = p.add_subparsers(dest="komut", required=True)

    k = alt.add_parser("init", help="ayar + harita iskeleti")
    k.add_argument("--ad", default="")
    k.add_argument("--kod", default="")
    k.add_argument("--sablon", default="", help="yazilim | donanim-3b; verilmezse klasörden seçilir")
    k.add_argument("--kasa", default=".")
    k.add_argument("--harita", default="yol-haritasi")

    k = alt.add_parser(
        "kilometre", help="kilometre taşı notu (faz = kilometre taşı, K-0008) | dogrula <ad>: bitti tanımı kapısı (F-0043)"
    )
    k.add_argument("ad", help="kilometre adı ya da `dogrula`")
    k.add_argument("dogrulanacak", nargs="?", default="", help="`dogrula` ile: sınanacak kilometre")
    k.add_argument("--hedef", default="")
    k.add_argument("--bitti", default="")
    k.add_argument("--sira", type=int)
    k.add_argument("--kapi", default="", choices=("", "sirali", "serbest"))
    k.add_argument("--dogrulama", default="", help="bitti tanımını sınayan komut; son madde kapanınca kapı (MOT-AG-2a)")

    k = alt.add_parser("alan", help="yeni alan notu")
    k.add_argument("kod")
    k.add_argument("baslik")
    k.add_argument("--kategori", required=True)
    k.add_argument("--kilometre", default="")
    k.add_argument("--efor", default="")
    k.add_argument("--amac", default="")

    for ad, yardim in (("simdi", "imleç"), ("sira", "hazır maddeler sırayla"), ("uret", "görünümleri üret (§11.4)")):
        k = alt.add_parser(ad, help=yardim)
        k.add_argument("--otomatik", action="store_true", help="otomatik sürücü kapıları")
        if ad == "sira":
            k.add_argument("eylem", nargs="?", default="", choices=("", "duzenle"), help="duzenle: önem sırasıyla öncelik yaz")
            k.add_argument("--uygula", action="store_true", help="duzenle: yaz (yoksa yalnız göster)")
            k.add_argument("-n", type=int, default=15)
        if ad == "uret":
            k.add_argument("--maddeler", action="store_true", help="Harita.canvas'a maddeler seviyesi")

    k = alt.add_parser("ac", help="kokpit sayfasını (Harita.html) tarayıcıda aç; `harita` ile aynı (MOT-HRT-23c)")
    k.add_argument("--yalniz-adres", action="store_true", help="tarayıcı açma, yalnız adresi yaz")
    k = alt.add_parser("harita", help="kokpit sayfasını (veri gömülü Harita.html) tarayıcıda aç; açılamazsa adresi yaz (F-0012)")
    k.add_argument("--yalniz-adres", action="store_true", help="tarayıcı açma, yalnız adresi yaz")
    k = alt.add_parser("katman", help="bilgi katmanını yenile: profil, belge dizini, sözlük, tarif, ders bağları")
    k = alt.add_parser("yapilanlar", help="yapılanların olgu dökümü, amaca göre gruplu (MOT-GOR-4b)")
    k.add_argument("--tum", action="store_true", help="en baştan beri (yoksa son koşu)")
    k.add_argument("--json", action="store_true")
    k.add_argument("--denetle", action="store_true", help="sade bölümü denetle: kod / yol / fonksiyon adı (MOT-GOR-4d)")
    k = alt.add_parser("saglik", help="bakım denetimi (§14)")
    k.add_argument("--cift", action="store_true", help="CLAUDE.md ↔ skill çift kural taraması")
    k = alt.add_parser("uyarla", help="CLAUDE.md ↔ skill farkı (§12); --uygula yalnız kişi onayıyla")
    k.add_argument("--uygula", action="store_true")
    k.add_argument("--claude-md", default="")
    k = alt.add_parser("kur", help="başka projeye kurulum: --kesif / --tespit salt okuma, --otomatik amaca göre akış (§22)")
    k.add_argument("yol", nargs="?", default=".")
    k.add_argument("--kesif", action="store_true", help="salt okuma keşif")
    k.add_argument("--tespit", action="store_true", help="salt okuma harita/plan/amaç ve proje türü tespiti")
    k.add_argument("--otomatik", action="store_true", help="tespit ve amaca göre yh-kur akışını planla (--onay ile uygula)")
    k.add_argument("--amac", default="", help="--otomatik: projenin tek cümlelik asıl amacı")
    k.add_argument("--ad", default="", help="--otomatik: proje adı (boşsa klasör adı)")
    k.add_argument("--sablon", default="", help="--otomatik: şablon (boşsa otomatik öneri)")
    k.add_argument("--json", action="store_true", help="--tespit / --otomatik: makine okur JSON çıktı")
    k.add_argument("--yarim", action="store_true", help="--kesif: yarım iş + anlık görüntü (MOT-BAS-2a, önce bak dokunma)")
    k.add_argument("--vsix", action="store_true", help="yh-harita .vsix üret, kurulumu kişiye sor (MOT-HRT-3d)")
    k.add_argument("--vsix-kaldir", action="store_true", help="VS Code eklentisi yh-harita kaldırılır (kişi onayıyla)")
    k.add_argument("--onay", action="store_true", help="--vsix / --otomatik: kişi onayı; yoksa yalnız ne yapılacağı gösterilir")
    k = alt.add_parser("taban", help="testlerin kurulumdaki hâli (kişi onayıyla, bir kez)")
    k.add_argument("--onay", action="store_true")
    k.add_argument("--yeniden", action="store_true", help="taban varken yeniden al (kişi isteyince / kilometre taşında)")
    k = alt.add_parser("kanca", help="Claude Code kancası (stdin JSON)")
    k.add_argument("olay", choices=("baslangic", "bitis", "yazma", "kapanis", "sikistirma"))
    k = alt.add_parser("ice", help="içe aktarma: [[ice]] kaynaklarındaki eksik birimleri maddeye çevir")
    k.add_argument("--kuru", action="store_true", help="yalnız say, yazma")
    k = alt.add_parser("kapsam", help="kaynakta olup maddesi olmayan birimler (boş olmalı)")
    k = alt.add_parser("gizlilik", help="yayın paketinde kişisel bilgi denetimi: e-posta, ev yolu, ad (YAY-HER-1d)")
    k.add_argument("--liste", action="store_true",
                   help="yalnız öteki proje adı listesi bu makinede var mı (adları yazmaz); yoksa çıkış 1")
    k = alt.add_parser("goc", help="biçim göçü: eski biçimli .yolharitasi.toml motorun biçimine (§14)")
    k.add_argument("--uygula", action="store_true", help="yaz (yoksa yalnız söyler)")
    k = alt.add_parser(
        "yarim",
        help="yarım proje hattı: agac = var olanı ağaca dök (MOT-BAS-2d) · mimari = amaç ↔ mimari özeti (MOT-BAS-10a)"
        " · backend = backend denetimi (MOT-BAS-10b) · yapi = dosya yapısı ↔ çekirdek (MOT-BAS-10c)"
        " · bulgular = üç denetim haritaya, büyük değişiklik tek soruda kişiye (MOT-BAS-10d)"
        " · amac = amacı geri çıkar + istenen ↔ yapılmış sapma listesi (MOT-BAS-2b)"
        " · taban = build + test kişi onayıyla bir kez, kırmızılar ilk sorun kayıtları (MOT-BAS-2c)"
        " · bosluk = başlangıç hattı aşamaları ↔ var olan, yalnız eksikleri sor (MOT-BAS-2e)"
        " · topla = dağınık işi toplama: dal / stash / commit'siz iş / kopya klasör envanteri, öneri, tek soru (MOT-BAS-36a)"
        " · ayikla = yarım işe bitir / dondur / at önerisi tek turda, borç sorun olur (MOT-BAS-2f)"
        " · sira = yeni sıra: önce kırık, sonra en çok iş açan yarım, en son yeni dal (MOT-BAS-2g)"
        " · tur = ertelenen kişi onaylarının hepsi tek soruda; cevap gelince zincir sürer (MOT-BAS-26c)"
        " · bitis = zincir bittiyse tek bitiş kartı: amaç, mimari, kararlar, yeni sıra, araç, harcanan token (MOT-BAS-26f)"
        " · --hepsi = bütün adımlar belgedeki sırayla tek komutla; takılınca adımı ve nedeni yazar (MOT-BAS-46)",
    )
    k.add_argument(
        "eylem",
        nargs="?",
        choices=(
            "agac", "mimari", "backend", "yapi", "bulgular", "amac", "taban", "bosluk", "topla", "ayikla", "sira", "tur", "bitis"
        ),
    )
    k.add_argument(
        "--hepsi",
        action="store_true",
        help="hattın bütün adımları sırayla; kayıtlı adım atlanır, takılınca durur (MOT-BAS-46)",
    )
    k.add_argument(
        "--derinlik",
        choices=("hizli", "standart", "tam"),
        help="--hepsi profili; verilmezse kayıtlı, ilk koşuda proje boyutundan öneri (seçim onay turunda)",
    )
    k.add_argument(
        "--uygula",
        action="store_true",
        help="agac / backend / yapi / bulgular / ayikla / sira: haritaya yaz (yoksa yalnız göster)",
    )
    k.add_argument("--fikir", action="store_true", help="mimari: konu: mimari fikir kartı aç (benzer projeler, §21.2)")
    k.add_argument("--dugum", help="backend / yapi / bulgular / taban / sira: işin bulunduğu madde (bulundu::, sorun bu maddeye)")
    k.add_argument("--alan", help="backend / yapi / bulgular --uygula: dalı bulunamayan bulgunun alanı (yoksa düğümün alanı)")
    k.add_argument(
        "--sor",
        action="store_true",
        help="bulgular: büyük değişiklikler tek soruda · amac: aday kişiye doğrulatılır"
        " · bosluk: kişi gereken boşluklar tek turda (düğümün altında) · ayikla: yarım işler yeniden tek soruda",
    )
    k.add_argument(
        "--onay",
        action="store_true",
        help="bulgular: kişinin cevabını uygula (onay:: ya da iptal) · taban: kişi onayı, komutlar çalışır"
        " · ayikla: cevabı uygula (bitir / dondur / at)",
    )
    k.add_argument("--yeniden", action="store_true", help="taban: alınmış tabanı yeniden al (kişi isteyince)")
    k.add_argument(
        "--tur",
        action="store_true",
        help="zincir kipi: kişi soruları / taban onayı maddeye düşmez, tek onay turuna ertelenir (MOT-BAS-26c)",
    )
    k.add_argument("--oneri", default="", help="bulgular: soruda önerilen seçenek (hepsi | hiçbiri | yalnız)")
    k = alt.add_parser("ayarla", help="küçük yeniden planlama: madde alanı yaz (günlüğe nedenle)")
    k.add_argument("id")
    k.add_argument("alan")
    k.add_argument("deger")
    k.add_argument("--neden", required=True)
    k = alt.add_parser("kaynak", help="maddeye bağlı plan bölümü (yalnız o bölüm)")
    k.add_argument("id")
    k = alt.add_parser("maliyet", help="iş maliyeti: gün ve motor bazında, en pahalı 5 iş · --bayt: oturum kaydı (Stop kancası)")
    k.add_argument("--gun", type=int, default=7, help="son kaç gün (bugün dahil)")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k.add_argument("--bayt", type=int, default=None, help="Stop kancası: oturumun konuşma boyutu (verilirse kaydeder)")
    k.add_argument("--oturum", default="")
    k.add_argument("--madde", default="")

    k = alt.add_parser("goster", help="madde (≤ 2 KB)")
    k.add_argument("id")

    k = alt.add_parser("basla", help="maddeyi [/] yap (ID yoksa imleç)")
    k.add_argument("id", nargs="?")
    k.add_argument("--otomatik", action="store_true")
    k.add_argument("--zorla", action="store_true", help="kapıyı kişi onayıyla geç (bağımlılık geçilmez)")
    k.add_argument("--devral", action="store_true", help="başka oturumun [/] işini al: sahibi kapandı (kişi söyler)")

    k = alt.add_parser("sec", help="/yh girdisini çöz: <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı>")
    k.add_argument("girdi", nargs="+")
    k.add_argument("--basla", action="store_true", help="çözülen maddeyi [/] yap (başka projede o projenin haritasında)")

    k = alt.add_parser("bitti", help="kanıtla kapat; doğrulama komutu çalışır")
    k.add_argument("id")
    k.add_argument("--kanit", required=True)

    k = alt.add_parser("iptal")
    k.add_argument("id")
    k.add_argument("--neden", required=True)

    k = alt.add_parser("tasi", help="madde ya da dalı başka alana yeni kimlikle taşır; kaynakta yönlendirme kalır")
    k.add_argument("id")
    k.add_argument("--hedef", required=True, help="[proje:]ALAN (alan kodu ya da not adı)")
    k.add_argument("--sim", action="store_true", help="hiçbir dosyaya yazmaz, ne olacağını söyler")
    k.add_argument(
        "--bagli", choices=("birlikte", "kir"), default="kir",
        help="birlikte=dış bağ reddeder, kir=ikinci bağa dönüştürür"
    )

    k = alt.add_parser("ekle", help="sıradaki boş numarayla madde")
    k.add_argument("alan", help="alan kodu ya da not adı ('-' = --ust'un alanı)")
    k.add_argument("baslik")
    k.add_argument("--ust")
    k.add_argument("--dependsOn", dest="bagimli", default="")
    k.add_argument("--bulundu")
    for alan in ("kabul", "boyut", "efor", "oncelik", "kisi", "dosyalar", "dogrulama", "kaynak"):
        k.add_argument(f"--{alan}", default="")
    k.add_argument(
        "--sade",
        default="",
        help="ZORUNLU: kod bilmeyenin anlayacağı tek cümle (en çok 90 karakter; madde kodu / dosya yolu / fonksiyon adı yok)",
    )
    k.add_argument("--kilometre", default="", help="kilometre taşı notu (kilometre/<ad>.md; 'M1' gibi tekil önek yeter)")

    k = alt.add_parser("anadal", help="ana dallar (işlevsel kategoriler): goster | oner | sor | onayla")
    k.add_argument("eylem", choices=("goster", "oner", "sor", "onayla"), nargs="?", default="goster")
    k.add_argument("--dugum", default="")

    k = alt.add_parser("sade", help="sade satır (sade::): eksik listesi | yaz <ID> \"metin\"")
    k.add_argument("eylem", choices=("eksik", "yaz"))
    k.add_argument("id", nargs="?", default="")
    k.add_argument("metin", nargs="?", default="")
    k.add_argument("--n", type=int, default=30)

    k = alt.add_parser("dosyalar", help="dosya tahmini: açık maddelerin dokunacağı dosyalar; --olc geriye dönük ölçüm")
    k.add_argument("eylem", choices=("tahmin",))
    k.add_argument("--uygula", action="store_true", help="_durum/dosya_tahmin.json'u yaz (notlara yazılmaz)")
    k.add_argument("--olc", action="store_true", help="yalnız önceden bitenlerle kapsama, yakalama, yanlış alarm")
    k = alt.add_parser("sorunlar", help="sorunlar: açık liste ya da --ozet (tür/sınıf, süre, yanlış alarm, dersli kapanış)")
    k.add_argument("--ozet", action="store_true")

    k = alt.add_parser(
        "guvenlik",
        help="güvenlik açıkları: liste (açık, düzeldi, doğrulandı; MOT-BAS-37b) · tara (kurulum taraması, 38a) · denetim"
        " (son evre, 39a) · paket (denetim istemi, 39c) · al (findings.json eşle, 39d)",
    )
    k.add_argument("eylem", choices=("liste", "tara", "denetim", "paket", "al"))
    k.add_argument(
        "alt", nargs="?", default="", help="denetim sor: kapsam sorusu kişiye (39a) · al <findings.json | dizin> (39d)"
    )
    k.add_argument("--alan", default="", help="denetim: madde yoksa açılacağı alan (yoksa başlangıç hattının alanı)")
    k.add_argument("--durum", default="", help="liste: yalnız bu durum: acik | duzeldi | dogrulandi | curutuldu")
    k.add_argument(
        "--dugum", default="", help="tara / al: açıkların bağlanacağı madde (yoksa hattın guvenlik aşaması / denetim maddesi)"
    )
    k.add_argument("--kuru", action="store_true", help="tara: yalnız göster, kaydetme")
    k.add_argument("--cikti", default="", help="paket: repo dışı çıktı dizini (yoksa ~/security-audit-skill/<REPO>/run-N)")
    k.add_argument(
        "--tur", action="store_true", help="tara: yarım hat adımı (MOT-BAS-38c); zincir kaydı, kritik açıkta durur"
    )

    k = alt.add_parser("sorun", help="sorun aç (§7)")
    k.add_argument("id")
    k.add_argument("--baslik", required=True)
    k.add_argument("--tur", required=True, choices=islem.SORUN_TURLERI)
    k.add_argument("--cozum", help="yeni | fikir | <ID>")
    k.add_argument("--alan", "--kategori", dest="alan", help="çözüm maddesinin alanı")
    k.add_argument("--etiket", default="")
    k.add_argument("--belirti", default="")
    k.add_argument("--kanit", default="")
    k.add_argument("--bekle", default="")
    k.add_argument(
        "--ciddiyet", default="", help="--tur guvenlik ile: kritik (engel + P0) | yuksek | orta | dusuk (yalnız kayıt)"
    )

    k = alt.add_parser("kapat", help="sorunu kapat, maddeyi geri aç")
    k.add_argument("sorun")
    k.add_argument("--not", dest="not_", default="")
    k.add_argument("--ders", default="")

    alt.add_parser("dogrula", help="biçim / kimlik / döngü denetimi")

    k = alt.add_parser("adlandir", help="not adı: <eski> <yeni> taşır (git mv + bağlantılar) | --toplu planı gösterir")
    k.add_argument("eski", nargs="?", default="")
    k.add_argument("yeni", nargs="?", default="")
    k.add_argument("--toplu", action="store_true", help="alan / karar / fikir notlarının amaç adlarını planla")
    k.add_argument("--uygula", action="store_true", help="--toplu planını uygula (yoksa yalnız listeler)")

    k = alt.add_parser("sor", help="sorgulama beyni: niyet ya da serbest metin (§8) · durum | projeler --json")
    k.add_argument("metin", nargs="*")
    k.add_argument("--kisiye", help="süzgeç: kişiye sorulacak soru (§8.3)")
    k.add_argument("--dugum", default="")
    k.add_argument("--secenek", action="append", default=[])
    k.add_argument("--oneri", default="")
    k.add_argument("--tur", default="", help="karar türü (otonom_kapsam / her_zaman_sor ile eşlenir)")
    k.add_argument("--konu", default="")
    k.add_argument("--geri-donussuz", action="store_true")
    k.add_argument("--soru-turu", default="", choices=("", "bitmis_hal", "ara_adim", "geri_alinamaz"),
                   help="P23: bitmis_hal (iki şık + öneri) · ara_adim (kişiye gitmez) · geri_alinamaz (hep kişiye)")
    k.add_argument("--dogrula", action="store_true", help="kaldigimiz_yer: doğrulama komutunu yeniden çalıştır")
    k.add_argument("--json", action="store_true", help="yalnız `sor durum` / `sor projeler`: makine okur (salt okur)")

    k = alt.add_parser("cevap", help="kişinin cevabı: karar notu, madde [?] -> [ ]")
    k.add_argument("id")
    k.add_argument("cevap")
    k.add_argument("--kapsam", default="madde", choices=("madde", "alan", "proje", "hepsi"))
    k.add_argument("--konu", default="")
    k.add_argument("--onden", action="store_true", help="sırası gelmemiş maddenin kişi kapısına ön cevap (süzgece yazılır)")
    k.add_argument("--kanal", default="", help="cevabın geldiği kanal (telefon); Q-kimlikli kutu sorusu için")

    k = alt.add_parser("bagla", help="küçük yeniden planlama: bağımlılık")
    k.add_argument("id")
    k.add_argument("bagimli")
    k.add_argument("--neden", required=True)
    k = alt.add_parser("oncelik", help="küçük yeniden planlama: öncelik")
    k.add_argument("id")
    k.add_argument("deger", choices=("P0", "P1", "P2", "P3"))
    k.add_argument("--neden", required=True)
    k = alt.add_parser("yeniden", help="yapısal yeniden planlama önerisi")
    k.add_argument("id")
    k.add_argument("--islem", choices=("iptal", "kategori", "tasi", "elle"), help="`yh yeniden bagla`: gerekmez")
    k.add_argument("--deger", default="")
    k.add_argument("--gerekce", help="`yh yeniden bagla`: gerekmez")
    k.add_argument("--etkilenen", default="")
    k = alt.add_parser("uygula", help="onaylanan yapısal öneriyi uygula")
    k.add_argument("not_adi")

    k = alt.add_parser("devir", help="SONRAKİ ADIM kartı (§9)")
    k.add_argument("--baglam", type=int)
    k.add_argument("--model", default="", help="bu oturumun modeli (sonnet | opus)")
    k.add_argument("--yazma", action="store_true", help="_durum/devir.md'ye yazma, olay ekleme")

    k = alt.add_parser("yer", help="dosya yeri (§10)")
    k.add_argument("katman", choices=("gecici", "arastirma", "is", "cikti", "vendor", "indirme"))
    k.add_argument("id")
    k.add_argument("ek", nargs="?", default="")
    k = alt.add_parser("yayinla", help="çıktıyı sürümleyerek yayınla (üstüne yazmaz)")
    k.add_argument("dosya")
    k.add_argument("id")
    k.add_argument("--tur", required=True)
    k.add_argument("--ad", default="")
    k.add_argument("--onay", action="store_true", help="para / fiziksel / dış paylaşım: kişi onayı")

    k = alt.add_parser("plan", help="maddenin plan notu")
    k.add_argument("id")
    k = alt.add_parser("karar", help="karar notu yaz / listele")
    k.add_argument("soru", nargs="?")
    k.add_argument("--cevap", default="")
    k.add_argument("--kapsam", default="proje", choices=("madde", "alan", "proje", "hepsi"))
    k.add_argument("--dugum", default="")
    k.add_argument("--konu", default="")
    k = alt.add_parser("iste", help="Claude'a istek: sorun | soru | hata <hedef> · liste · durum <ID> --yeni <durum>")
    k.add_argument("tur", choices=("sorun", "soru", "hata", "liste", "durum"))
    k.add_argument("hedef", nargs="?", default="")
    k.add_argument("--metin", default="")
    k.add_argument("--yeni", default="", help="durum: kuyrukta | yapılıyor | çözüldü")
    k.add_argument("--kanit", default="")
    k.add_argument("--madde", default="")
    k = alt.add_parser("proje", help="çok proje: liste | coz | tara | ekle <yol> | kaydol <yol> | gec <ad> --kuru | izin-esitle")
    k.add_argument("eylem", choices=("liste", "coz", "tara", "ekle", "kaydol", "gec", "izin-esitle"), nargs="?", default="liste")
    k.add_argument(
        "metin", nargs="*", default=[],
        help="coz: hedef motoru bulunacak metin (MOT-PRJ-2d) · tara: klasör (yoksa sürücünün üstü) · ekle: yol · gec: ad",
    )
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k.add_argument("--ad", default="", help="ekle: motor adı (yoksa klasör adı)")
    k.add_argument("--takma", action="append", default=[], help="ekle: takma ad (birden çok kez verilebilir)")
    k.add_argument("--grup", default="", help="ekle: kokpit grubu (merkez | motorlar | projeler | servisler | alanlar)")
    k.add_argument("--dosya", default="", help="izin-esitle: hedef Claude settings JSON yolu")
    k.add_argument("--tur", default="", help="kaydol: proje türü")
    k.add_argument("--aciklama", default="", help="kaydol: kısa açıklama")
    k.add_argument("--kuru", action="store_true", help="gec: geçiş planını bas, hiçbir şey yazma")
    k.add_argument("--uygula", action="store_true", help="gec / izin-esitle: kişi onaylı uygula")
    k = alt.add_parser("sohbet", help="proje içi oturum devamlı (--resume) sohbet: oku | gonder <metin> | okundu")
    k.add_argument("eylem", choices=("oku", "gonder", "okundu"), nargs="?", default="oku")
    k.add_argument("metin", nargs="*", default=[], help="gonder: ajana iletilecek mesaj")
    k.add_argument("--motor", default="oto", help="gonder: oto | claude | gemini | codex | opencode")
    k.add_argument("--madde", default="", help="gonder: ilgili madde kodu")
    k.add_argument("--yeni", action="store_true", help="gonder: eski oturumu devam ettirme, yeni oturum aç")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k = alt.add_parser("bildirim", help="çok projeli bildirim gelen kutusu (yanıt, soru, onay, hata)")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k = alt.add_parser("varsayim", help="varsayım: ekle <metin> --test … | sonuc V-NNNN dogrulandi|curudu --kanit … | liste")
    k.add_argument("eylem", choices=("ekle", "sonuc", "liste"))
    k.add_argument("arg", nargs="*", default=[], help="ekle: metin · sonuc: V-NNNN dogrulandi|curudu")
    k.add_argument("--test", default="", help="ekle: en ucuz test")
    k.add_argument("--dayanan", action="append", default=[], help="ekle: dayanan karar / madde (K-NNNN | <ID>)")
    k.add_argument("--kanit", default="", help="sonuc: kanıt (kanıtsız durum değişmez)")
    k = alt.add_parser("ikinci", help="ikinci ajan: canlı koşuya karşı çakışma denetimi (--denetle; kokpit Ajan başlat düğmesi)")
    k.add_argument("id")
    k.add_argument("--denetle", action="store_true", help="yalnız denetim: red / uyarı yazar, başlatmaz")
    k.add_argument("--onay", action="store_true", help="UYARI'yı (aynı alan / ortak dosya / bağımlılık) kişi onayladı: başlat")
    k.add_argument("--kos", action="store_true", help="kokpit Ajan başlat: maddeyi öne al, koşuyu (/yh-kos gibi) başlat")
    k.add_argument("--json", action="store_true")
    # EKO-KTL-3c, EKO-CKR-1b-3
    k = alt.add_parser(
        "eko",
        help="ekosistem: tara [dizin] · saglik git · veri [bölüm] · kapi <makine> · proje [ad] · gec [proje]"
        " · etki <düğüm> · proje sinifla <klasör> · beyin denetle|sablon"
        " · yetenek ara <metin> | yayimla <id> --surum X · ara <sembol> · hata <iz> · yinele <taban.json> <tablo.md> "
        " · model yenile | sorgu <ad|sha256> · omniroute durum|modeller|test|degerlendirme|gorevler"
        " · ajan-test [--canli --motor M --model ID --rota R --worker-id ID] · dogrula <sorun> [kapat]"
        " · iz <sembol|dosya> · mimari · kod-etki <sembol|dosya>",
    )
    k.add_argument("eylem", choices=("tara", "saglik", "veri", "kapi", "proje", "gec", "etki", "beyin", "yetenek", "ara", "hata",
                                     "yinele",
                                     "model", "omniroute", "ajan-test", "dogrula", "iz", "mimari", "kod-etki"),
                   nargs="?", default="tara")
    k.add_argument("dizin", nargs="?", default="",
                   help="tara: kök dizin (yoksa C:\\) · saglik: hedef (git) · veri: proje|makine|grafik|dosya|cikti|git"
                   " · kapi: makine adı · proje: kaydedilecek ad (yoksa listeler) · gec: proje adı (yoksa bu proje)"
                   " · etki: düğüm (tür:ad ya da tek anlamlı ad)"
                   " · ara: sembol adı (def / function / class)"
                   " · hata: hata izi metni (- ise stdin'den)"
                   " · dogrula: sorun kimliği"
                   " · model: yenile (kataloğu tarayıp yazar) | sorgu (salt okur)"
                   " · yinele: taban ölçümü JSON'u (hedef: başlangıç commit tablosu)"
                   " · beyin: denetle (proje CLAUDE.md + genel beyin kopyası, yazmaz) | sablon · yetenek: ara | yayimla")
    k.add_argument("--kategori", choices=("kodlama", "planlama", "arastirma", "turkce", "arac", "json", "gorsel", "diger"),
                   help="OmniRoute model testi kategori seçimi")
    k.add_argument("--zaman-asimi", type=int, default=75, help="OmniRoute model test isteği zaman aşımı (1–120 saniye)")
    k.add_argument("--canli", action="store_true",
                   help="ajan-test: canlı motor isteğini açıkça talep et (ön kontrol ve güvenlik kapısı çalışır)")
    k.add_argument("--motor", choices=("claude-code-cli", "opencode", "continue-cli", "yh-direct-api"),
                   help="ajan-test: yürütme motoru")
    k.add_argument("--model", default="", help="ajan-test: gerçek model kimliği (canlı test için)")
    k.add_argument("--rota", default="", help="ajan-test: sağlayıcı rotası (canlı test için)")
    k.add_argument("--worker-id", default="",
                   help="ajan-test: WorkerProfili.worker_id (32 hex); yoksa bu makinenin kalıcı opak kimliği")
    k.add_argument("--makine-etiketi", default="worker", help="ajan-test: opak makine etiketi; hostname kullanmayın")
    k.add_argument("--gpu", default="unknown", help="ajan-test: biliniyorsa GPU modeli")
    k.add_argument("--vram-gib", type=float, help="ajan-test: biliniyorsa toplam VRAM GiB")
    k.add_argument("--vram-bos-gib", type=float, help="ajan-test: biliniyorsa boş VRAM GiB")
    k.add_argument("--yerel-model-servisi", action="append", default=[], help="ajan-test: yerel servis adı (yinelenebilir)")
    k.add_argument("--mcp-servisi", action="append", default=[], help="ajan-test: yerel MCP servis etiketi (yinelenebilir)")
    k.add_argument("hedef", nargs="?", default="",
                   help="proje sinifla: sınıflanacak klasör (salt okur, kaydetmez)"
                   " · yetenek ara: aranan metin · yayimla: yetenek kimliği"
                   " · model sorgu: model adı ya da sha256"
                   " · dogrula: kapat (verilmezse salt okur)")
    k.add_argument("--gorev", action="append", default=[], help="yinele: yalnız bu görev (yinelenebilir)")
    k.add_argument("--kuru", action="store_true", help="yinele: girdileri doğrula, kopya ve oturum açma")
    k.add_argument("--surum", dest="yayin_surumu", default="", metavar="SURUM",
                   help="yetenek yayimla: yayımlanacak sürüm (1.2.3)")
    k.add_argument("--karar", default="", help="yetenek yayimla: ilk yayında kişinin onay kararı (K-…)")
    k.add_argument("--cevap", action="append", default=[], metavar="SORU=evet|hayir",
                   help="proje sinifla: klasörden anlaşılamayan soruyu cevapla (harita, git, bagimsiz, test, sahiplik)")
    k.add_argument("--aciklama", default="", help="proje: kaydın açıklaması")
    k.add_argument("--tur", default="", help="proje: kaydın türü")
    k.add_argument("--yon", choices=("ileri", "geri", "iki"), default="iki", help="iz: çağrı yönü (ileri | geri | iki)")
    k.add_argument("--derinlik", type=int, default=3, help="iz / kod-etki: en çok kaç adım (1–6)")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k.add_argument("--ozet", action="store_true", help="yalnız özet istatistik (toplam, işaretçi dağılımı, atlanan)")
    k = alt.add_parser("ders", help="projenin hafızasına ders yaz (BEYİN'e yazılmaz, K-0012)")
    k.add_argument("eylem", choices=("ekle", "doldur", "bekleyen", "tara"))
    k.add_argument("--yaz", action="store_true", help="tara: taslakları gerçekten aç (varsayılan kuru koşu)")
    k.add_argument("ad", nargs="?", default="", help="doldur: taslak dersin dosya adı")
    k.add_argument("--baslik", default="")
    k.add_argument("--belirti", default="")
    k.add_argument("--sebep", default="")
    k.add_argument("--cozum", default="")
    k.add_argument("--yakala", default="")
    k = alt.add_parser("kutu", help="bekleyen kişi sorularını bütün projelerden listele (ortak soru kutusu)")
    k.add_argument("--json", action="store_true")
    k = alt.add_parser("vekil", help="bekleyen kritik olmayan soruları önerilen seçenekle cevapla (ac: bu makinede aç)")
    k.add_argument("eylem", nargs="?", choices=["ac"])
    k = alt.add_parser("surum", help="motor, depo, kurulu skill / komut ve VS Code paneli güncel mi (günde bir uzak bakışı)")
    k.add_argument("--json", action="store_true")
    alt.add_parser("guncelle", help="git pull --ff-only, kurulu skill / komut ve VS Code panelini yenile (proje gerekmez)")
    k = alt.add_parser("ag", help="sinir ağı: durum (bağ denetimi, ≤ 1 KB) | yay (geri bağ bloklarını yenile)")
    k.add_argument("eylem", choices=("durum", "yay"))
    k = alt.add_parser(
        "ekip",
        help="ekip kipi (F-0067): kip ana|uye|kapali (bu klonun rolü, MOT-EKP-3) · liste (uzak sahiplikler) · "
        "devral ID (uzaktaki sahipliği bu makineye yaz, MOT-EKP-7) · al [sina|birlestir DAL] (ana makine, MOT-EKP-4a) · "
        "baslat MAKINE (o makinede koşu başlat, GitHub üstünden; K-0323) · dinle [--kur] (istekleri al, nabız; görev)",
    )
    k.add_argument("eylem", choices=("kip", "liste", "devral", "al", "baslat", "dinle", "esitle"))
    k.add_argument(
        "id", nargs="?", default="", help="devral: madde kimliği · kip: ana | uye | kapali (boş = göster) · al: sina | birlestir"
    )
    k.add_argument("hedef", nargs="?", default="", help="al sina / birlestir: ekip dalı (ör. yh/laptop/mot-ekp-3a)")
    k.add_argument("--dal", default="", help="sahipliğe yazılacak dal (yoksa yh/<makine>/<id>)")
    k.add_argument("--zorla", action="store_true", help="bayat olmayan sahipliği de al (kişi söyler)")
    k.add_argument("--kip", choices=("gece", "kos"), default="gece", help="baslat: uzak koşunun kipi (varsayılan gece)")
    k.add_argument("--kur", action="store_true", help="dinle: Windows görevi yh-ekip-dinle (dakikada bir)")
    k.add_argument("--onay", action="store_true", help="dinle --kur: kişi onayı; yoksa yalnız gösterir")
    k = alt.add_parser(
        "operasyon",
        help="canlı operasyon (kokpit Canlı koşu paneli): iki makinenin koşu / ajan / test / vekil durumu (ağa çıkmaz) · "
        "kontrol baslat|dur|duraklat|devam --kapsam hepsi|MAKINE (var olan işlemler; aynı anda tek kontrol)",
    )
    k.add_argument("eylem", nargs="?", default="durum", choices=("durum", "kontrol"))
    k.add_argument("kontrol", nargs="?", default="", help="kontrol: baslat | dur | duraklat | devam")
    k.add_argument("--kapsam", default="", help="kontrol: hepsi | makine adı (yoksa bu makine)")
    k.add_argument("--gordugu", default="", help="kontrol: kişinin gördüğü durum; değiştiyse işlem yapılmaz")
    k.add_argument("--json", action="store_true")
    k = alt.add_parser("ara", help="canlı madde ara kaydı: yapılan (+ sıradaki adım); madde bitince silinir (MOT-KOS-52a)")
    k.add_argument("id")
    k.add_argument("yapilan")
    k.add_argument("--sirada", default="", help="sıradaki adım")
    k = alt.add_parser("birlestir", help="gece dalını ana dala birleştir: oneri (dokunmadan sınar) | uygula (MOT-HRT-33c)")
    k.add_argument("eylem", nargs="?", choices=["oneri", "uygula"], default="oneri")
    k.add_argument("--dal", default="", help="birleştirilecek dal (yoksa gece dalı)")
    k = alt.add_parser("dal-bekci", help="dal/worktree bekçisi: tara | cakisma | tasi | temizle-agac")
    k.add_argument("eylem", nargs="?", choices=["tara", "cakisma", "tasi", "temizle-agac"], default="tara")
    k.add_argument("dosyalar", nargs="*", help="cakisma: denetlenecek dosya yolları")
    k.add_argument("--dal", default="", help="tasi: tek dal adı")
    k.add_argument("--hepsi", action="store_true", help="tasi: çakışmasız tüm birleşmemiş dallar")
    k.add_argument("--test-komut", default="", help="tasi: geçici iş ağacında koşulacak doğrulama komutu")
    k.add_argument("--uygula", action="store_true", help="tasi / temizle-agac: salt okuma yerine gerçekten uygula")
    k.add_argument("--json", action="store_true", help="JSON çıktı")
    k = alt.add_parser("push", help="ana dalı uzak depoya gönder: oneri (salt okur) | uygula; force yok (MOT-HRT-33d)")
    k.add_argument("eylem", nargs="?", choices=["oneri", "uygula"], default="oneri")
    k = alt.add_parser("depo", help="GitHub'da gizli depo + uzak: oneri (salt okur) | ac; gh yoksa adımlar (MOT-HRT-33e)")
    k.add_argument("eylem", nargs="?", choices=["oneri", "ac"], default="oneri")
    k.add_argument("--ad", default="", help="depo adı (ya da SAHİP/ad); yoksa klasör adı")
    k = alt.add_parser("commit", help="commit: oneri (salt okuma, MOT-HRT-33a) | uygula (madde başına commit, MOT-HRT-33b)")
    k.add_argument("eylem", nargs="?", choices=["oneri", "uygula"], default="oneri")
    k.add_argument(
        "--sahipsiz", nargs="*", default=None, metavar="YOL", help="uygula: sahipsizleri de commit'le (YOL: yalnız onlar)"
    )
    k = alt.add_parser("motor", help="işçi motorları: durum (OmniRoute, OpenCode, Claude limit; salt okur, P05)")
    k.add_argument("eylem", choices=["durum"])
    k.add_argument("--json", action="store_true", help="durumu JSON olarak yaz")
    k = alt.add_parser("ajan", help="ortak AI ajan yöneticisi (Varez + YH): yokla | durum | rota")
    k.add_argument("eylem", choices=["yokla", "durum", "rota"])
    k.add_argument("--motor", default="oto", help="rota: oto | claude | gemini | codex | opencode")
    k.add_argument("--boyut", default="M", choices=["S", "M", "L"], help="rota: iş boyutu")
    k.add_argument("--gizlilik", default="SAFE_TO_SHARE", choices=["SAFE_TO_SHARE", "LOCAL_ONLY"], help="rota: gizlilik sınıfı")
    k.add_argument("--json", action="store_true", help="makine okur JSON çıktı")
    k = alt.add_parser("yerel", help="yerel model yönlendiricisi: calistir | sinav | durum | duzelt | gecmis (P38);"
                                    " yokla | tablo (P39 ölçüm)")
    k.add_argument("eylem", choices=["calistir", "sinav", "durum", "duzelt", "gecmis", "yokla", "tablo"])
    k.add_argument("argumanlar", nargs="*", default=[],
                   help="calistir SINIF [GİRDİ | -] · sinav [SINIF...] · duzelt NO JSON · gecmis [N]")
    k.add_argument("--model", default="", help="sınıf ayarındaki model yerine bu")
    k.add_argument("--zorla", action="store_true", help="calistir: eşik altı sınıfta da yereli dene")
    k.add_argument("--sinir", type=int, default=None, help="sinav: yalnız ilk N örnek")
    k.add_argument("--yaz", action="store_true", help="sinav: sonucu sınıfın ayar.md'sine yaz (model, doğruluk, gerekçe)")
    k.add_argument("--dizin", default=None, help="sınıf klasörü; yoksa deponun yerel/siniflar klasörü")
    k.add_argument("--json", action="store_true", help="sonucu JSON olarak yaz")
    k = alt.add_parser("eval", help="model değerlendirme: görev seti, yeterlilik, karşılaştırma (P32)")
    k.add_argument("eylem", nargs="?", choices=["yeterlilik", "karsilastir"], default=None,
                   help="boş: görevleri koş; yeterlilik: koş (ya da --sonuc) ve yeterli.json'a yaz; karsilastir A B")
    k.add_argument("dosyalar", nargs="*", default=[], help="karsilastir: iki sonuç (dosya adı ya da başı)")
    k.add_argument("--motor", choices=["claude", "gemini", "codex", "opencode"], default=None, help="yoksa [kos] motor")
    k.add_argument("--model", default="", help="model (opencode'da sağlayıcı/model ya da haiku|sonnet|opus)")
    k.add_argument("--efor", default="medium")
    k.add_argument("--gorev", action="append", default=None, metavar="AD", help="yalnız bu görev(ler); tekrarlanabilir")
    k.add_argument("--sure", type=float, default=None, help="görev başına süre sınırı (sn); yoksa gorev.toml")
    k.add_argument("--dizin", default=None, help="görev klasörü; yoksa deponun degerlendirme/ klasörü")
    k.add_argument("--sonuc", default=None, help="yeterlilik: yeniden koşmadan bu sonucu kullan")
    k.add_argument("--kalibre", action="store_true", help="ölçülen kod/araç oranlarını ortak YetenekDefteri'ne aktar")
    k.add_argument("--json", action="store_true", help="sonucu JSON olarak yaz")
    k = alt.add_parser("geri-al", help="son eylemleri geri al: tersi kayıtlı olanlar (git revert); birleştirmeye öneri (P29)")
    k.add_argument("--son", type=int, default=1, metavar="N", help="son N eylem (varsayılan 1)")
    k.add_argument("--kimlik", default=None, metavar="E-NNNN", help="yalnız bu eylem")
    k.add_argument("--liste", action="store_true", help="son eylemleri göster, bir şey değiştirme")
    k = alt.add_parser("duraklat", help="başlamış maddeyi hemen duraklat: işaret yazar, KOD yoksa canlı madde (MOT-HRT-37a)")
    k.add_argument("id", nargs="?", default="")
    k = alt.add_parser("toplama", help="toplama kalemine kişi kararı: onay | ret KALEM [--soz] (MOT-BAS-35a)")
    k.add_argument("karar", choices=["onay", "ret"])
    k.add_argument("kalem")
    k.add_argument("--soz", default="", help="kişinin sözü")
    alt.add_parser("toplama-arac", help="toplama araç denetimi: git, uvx, npx var mı; kurmaz (MOT-BAS-30b)")
    k = alt.add_parser(
        "toplama-envanter", help="git envanteri: dal, stash, worktree, commit'siz iş; salt okuma, toplama.json (MOT-BAS-31a)"
    )
    k.add_argument("--json", action="store_true", help="envanteri JSON bas")
    k.add_argument("--yazma", action="store_true", help="yalnız göster, _durum/toplama.json'a yazma")
    k = alt.add_parser(
        "toplama-kopya", help="kopya / yedek klasörler: ad deseni + dosya karması, ana kodda yok / farklı dosyalar (MOT-BAS-31b)"
    )
    k.add_argument("--json", action="store_true", help="envanteri JSON bas")
    k.add_argument("--yazma", action="store_true", help="yalnız göster, _durum/toplama.json'a yazma")
    k = alt.add_parser("toplama-olu", help="ölü kod: Python vulture, JS / TS knip; araç yoksa kurulum adımı (MOT-BAS-31c)")
    k.add_argument("--json", action="store_true", help="envanteri JSON bas")
    k.add_argument("--yazma", action="store_true", help="yalnız göster, _durum/toplama.json'a yazma")
    k = alt.add_parser(
        "toplama-kopyakod", help="kopya kod: jscpd ile kopyala yapıştır kümeleri; araç yoksa kurulum adımı (MOT-BAS-31d)"
    )
    k.add_argument("--json", action="store_true", help="envanteri JSON bas")
    k.add_argument("--yazma", action="store_true", help="yalnız göster, _durum/toplama.json'a yazma")
    k = alt.add_parser(
        "toplama-oneri",
        help="kalem başına öneri; --madde ALAN ölü ve kopya kodu madde açar (MOT-BAS-33a)",
    )
    k.add_argument("--json", action="store_true", help="sonucu JSON bas")
    k.add_argument("--madde", metavar="ALAN", help="ölü ve kopya kod kalemlerini bu alanda madde olarak aç")
    k = alt.add_parser(
        "toplama-guvence", help="yıkıcı adımdan önce: her uca arşiv etiketi + tüm geçmişin tek bundle yedeği (MOT-BAS-32a)"
    )
    k.add_argument("--json", action="store_true", help="kaydı JSON bas")
    k.add_argument("--dene", action="store_true", help="yalnız etiketlenecek uçları göster, hiçbir şey yazma")
    k.add_argument("--hedef", type=Path, help="bundle klasörü (varsayılan: .git/yh-arsiv)")
    k = alt.add_parser(
        "toplama-dogrula", help="toplamadan sonra: her eski uç arşiv etiketiyle erişilebilir mi; değilse dur (MOT-BAS-32b)"
    )
    k.add_argument("--json", action="store_true", help="sonucu JSON bas")
    k = alt.add_parser(
        "toplama-geri", help="toplamayı geri al: dal, uzak, stash, commit'siz işi arşiv etiketinden eski hâline (MOT-BAS-32c)"
    )
    k.add_argument("--json", action="store_true", help="sonucu JSON bas")
    k.add_argument("--dene", action="store_true", help="yalnız planı göster, hiçbir şey değiştirme")
    k = alt.add_parser(
        "toplama-uygula",
        help="onaylı kalemler sırayla; her adımdan sonra taban testi, kırmızıda adım geri + sorun (MOT-BAS-34a)",
    )
    k.add_argument("--json", action="store_true", help="sonucu JSON bas")
    k.add_argument("--dene", action="store_true", help="yalnız sırayı göster, hiçbir şey değiştirme")
    k.add_argument("--onay", action="store_true", help="kişi onayı: git durumu değişir, proje testleri koşar")
    k.add_argument("--dugum", metavar="ID", help="kırmızıda sorunun açılacağı düğüm")
    k = alt.add_parser("evre", help="son evre kapısını kişi açar ya da kapatır: ac | kapat [EVRE] (MOT-CEK-14c)")
    k.add_argument("eylem", choices=["ac", "kapat"])
    k.add_argument("evre", nargs="?", default="son")
    k = alt.add_parser("devam", help="duraklatılmış maddeyi sürdür: işareti kaldırır (MOT-HRT-37a)")
    k.add_argument("id", nargs="?", default="")
    k = alt.add_parser("rapor", help="madde raporu")
    k.add_argument("id")
    k = alt.add_parser("anlik", help="anlık görüntü (ne_degisti için)")
    k.add_argument("ad")
    k = alt.add_parser("faz", help="fazlı plan promptu: ayir (taslak) | uygula (faz = kilometre taşı, K-0008)")
    k.add_argument("eylem", choices=("ayir", "uygula"))
    k.add_argument("dosya")
    k.add_argument("--cikti", default="", help="ayir: taslağın yazılacağı dosya (yoksa ekrana)")
    k.add_argument("--kuru", action="store_true", help="uygula: yazmadan özet")
    k = alt.add_parser(
        "serit", help="şerit simülasyonu, tek komut (MOT-BAS-117): hedef boş = bütün harita, madde kodu = dal, F-xxxx = fikir"
    )
    k.add_argument("hedef", nargs="?", default="")
    k.add_argument("--tavan", type=int, default=0, help="ajan tavanı (0 = ayardan / sınamadan)")
    k = alt.add_parser("kos", help="plan yürütücü: iş paketi / sonuç kaydı (F-0003)")
    k.add_argument(
        "eylem",
        choices=(
            "sonraki", "kaydet", "durum", "sur", "devret", "yurut", "limit", "dur", "bekci", "onceki-test", "olcum", "plan",
            "sina", "hiz", "uzak",
        ),
        help="plan: kuru dalga ön izleme (--paralel N); olcum: kademe başına token özeti (MOT-VRM-2c); sina: iki iş"
        " ağacında hazırlık + test aynı anda (MOT-KOS-78b); hiz 1|2|3|oto: ajan sayısı, koşuda sonraki dolumda (MOT-KOS-75b)",
    )
    k.add_argument("id", nargs="?", default="")
    k.add_argument("--azami", type=int, default=10000, help="sur: en çok kaç madde (MOT-KOS-128c: kişi durdurana kadar)")
    k.add_argument("--kip", choices=("kos", "gece"), default="gece", help="sur / devret: kos (dal yok) | gece (dal, bekler)")
    k.add_argument("--kisi", action="store_true", help="dur: gece kipini de durdur (madde arası, eldeki kesilmez)")
    k.add_argument("--ozet", default="", help="kaydet: alt ajanın ≤ 5 satırlık sonucu")
    k.add_argument("--baslatma", action="store_true", help="sonraki: maddeyi [/] yapma (yalnız bak)")
    k.add_argument("--gozetimsiz", action="store_true", help="sonraki: kişi kapılı maddeyi [?]'ye alıp atla (kişi yok)")
    k.add_argument("--oturum", default="", help="sonraki / yurut: bu sohbetin modeli (opus | sonnet | haiku)")
    k.add_argument("--grupla", type=int, default=1, help="sonraki: eş maddeleri tek pakette topla (en çok N; 1 = tek)")
    k.add_argument("--paralel", type=int, default=3, help="plan: dalga genişliği N (varsayılan 3)")
    k.add_argument(
        "--serit",
        action="store_true",
        help="plan: şerit simülasyonu (MOT-BAS-111b); id boş = bütün harita, madde kodu = o dal, F-xxxx = o fikrin maddeleri",
    )
    k.add_argument("--tavan", type=int, default=0, help="plan --serit: ajan tavanı (0 = ayardan / sınamadan)")
    k.add_argument("--zorla", action="store_true", help="devret: önceki sürücü bitti kaydı olmasa da başlat")
    k.add_argument("--makine", default="", help="uzak: işin gideceği makine (boş = ilk açık makine)")
    k.add_argument("--json", action="store_true", help="uzak: makine okur çıktı")
    k = alt.add_parser("sorgula", help="yanlış kararı kod yazılmadan yakala (§27)")
    k.add_argument(
        "eylem", choices=("tara", "yarim", "paket", "bulgu", "uygula", "duzen", "durum", "kayma"), nargs="?", default="durum"
    )
    k.add_argument("--ajan", action="store_true", help="paket: alt ajan istemi olarak ver")
    k.add_argument("--tum", action="store_true", help="duzen: bu proje ve [[motor]] projeleri tek turda (MOT-DZN-5a)")
    k.add_argument("--dosya", default="", help="bulgu: ajan çıktısı dosyası (yoksa stdin)")
    k.add_argument("--ikinci", default="", help="bulgu: ikinci tur çıktı dosyası")
    k.add_argument(
        "--cevap",
        action="append",
        default=[],
        help='uygula / duzen: kişi cevabı "S-xxxxxx=öneri|koru|atla|<metin>"; kayma: "KY-xxxxxx=belge|kod|koru" (MOT-SRG-10c)',
    )
    k.add_argument(
        "--tur",
        action="store_true",
        help="yarım hat zinciri (MOT-BAS-26d): adım _durum/yarim.json'a yazılır; tara yarım modunu da çalıştırır, paket"
        " istemi _durum/sorgu_paket.md, bulgu _durum/sorgu_ajan.md okur, uygula anlam sorularını tek onay turuna erteler",
    )
    k.add_argument("--dugum", default="", help="--tur: onay turunun kurulum maddesi (yoksa yarım kurulum maddesi)")
    k.add_argument(
        "--taze",
        default="",
        metavar="KART",
        help="bağlamsız gözden geçirme (MOT-SRG-10a): yalnız kart + atıf dosyaları ve rubrikler; sohbet, _durum/ girmez;"
        " `bulgu --taze KART --dosya X`: alt ajan sonucunu _durum/taze/ altına yaz, sorgu kaydına birleştir (MOT-SRG-10b)",
    )
    k = alt.add_parser("is", help="iş ağacı (P22): ac <kimlik> — iş ağacının yolu ve `code <yol>` komutu (çalıştırmaz)")
    k.add_argument("eylem", choices=("ac",))
    k.add_argument("kimlik", help="madde kimliği ya da kodu")
    k = alt.add_parser("dugum", help="düğüm nabzı (P21): nabiz [--surekli --aralik 30] yazar · durum: bütün düğümler")
    k.add_argument("eylem", choices=("nabiz", "durum"))
    k.add_argument("--surekli", action="store_true", help="nabiz: aralıkla yazmayı sürdür (Ctrl+C ile durur)")
    k.add_argument("--aralik", type=float, default=30.0, help="nabiz --surekli: kaç saniyede bir (en az 1)")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k = alt.add_parser("doktor", help="genel sağlık: testler, koşu, takılı işler, disk, günlük, araçlar, yedek (P31)")
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k.add_argument("--bildirimsiz", action="store_true", help="kritik sorunda bile kanala bildirim gönderme")
    k = alt.add_parser("yalitim", help="işçi yalıtımı (P37): durum [--json] · bu makinede düzenek çalışıyor mu")
    k.add_argument("eylem_adi", nargs="?", default="durum", choices=("durum",))
    k.add_argument("--json", action="store_true", help="makine okur biçim")
    k = alt.add_parser("hafiza", help="hafıza etiketi (P12): liste · ekle --tahmin --kanit · onayla <satır> · gecis [--geri]")
    k.add_argument("eylem_adi", nargs="?", default="liste", choices=("liste", "ekle", "onayla", "gecis"))
    k.add_argument("satir", nargs="?", default="", help="onayla: H-NNNN ya da <not adı>.md:<satır no>")
    k.add_argument("--tahmin", default="", help="ekle: çıkarım metni")
    k.add_argument("--kanit", default="", help="ekle: kanıt (zorunlu)")
    k.add_argument("--geri", action="store_true", help="gecis: geçişi geri al")
    k = alt.add_parser("gorevler", help="kayıtlı projelerin açık işleri: çalışıyor · seni bekliyor · durdu · son 24 saat (P08)")
    k.add_argument("--json", action="store_true", help="makine okur biçim (sözleşme v1)")
    k = alt.add_parser("onay", help="onay kuralları (P09): liste · degistir <eylem> <sor|sorma> (terminalde, evet yazarak)")
    k.add_argument("eylem_adi", nargs="?", default="liste", choices=("liste", "degistir"))
    k.add_argument("hedef", nargs="*", default=[], help="degistir: <eylem> <sor|sorma>")
    k = alt.add_parser("rutin", help="rutinler (P10): ekle <ad> --zaman --komut|--istem · listele · sil <ad> · kos · gorev")
    k.add_argument("eylem_adi", nargs="?", default="listele", choices=("ekle", "listele", "sil", "kos", "gorev"))
    k.add_argument("ad", nargs="?", default="")
    k.add_argument("--zaman", default="", help='"her gun 08:30" · "pazartesi 09:00" · "her 6 saat" · "her 15 dakika"')
    k.add_argument("--komut", dest="rutin_komutu", default="", help='yh komutu: "yh ozet sabah"')
    k.add_argument("--istem", default="", help="kanala gidecek metin")
    k.add_argument("--kanal", default="yok", choices=("ntfy", "varez", "yok"))
    k.add_argument("--simdi", default="", help="kos: bu anı kullan (ISO, sınama için)")
    k.add_argument("--onay", action="store_true", help="gorev: Windows görevini gerçekten kur")
    k = alt.add_parser("ozet", help="sabah özeti (P11): sabah [--json] · kur [--kanal] (her gün 08:30 rutini)")
    k.add_argument("eylem_adi", choices=("sabah", "kur"))
    k.add_argument("--json", action="store_true", help="makine okur biçim (sözleşme v1)")
    k.add_argument("--kanal", default="ntfy", choices=("ntfy", "varez", "yok"), help="kur: rutinin kanalı")
    k = alt.add_parser("teshis", help="ters giden konuya olay günlüğünden kanıtlı ölçüm özeti, en çok 4 KB (MOT-SRG-13b)")
    k.add_argument("konu", nargs="*", help="şikâyet sözcükleri (ör. yavaşladı, ret tekrar); ilgili ölçü önde")
    k.add_argument("--gun", type=int, default=7, help="son kaç gün (0: tüm günlük; varsayılan 7)")
    k.add_argument("--json", action="store_true", help="ölçüleri JSON ver")
    k = alt.add_parser("arac", help="projenin araç denetimi: kapat / koru / ekle önerisi (MOT-BAS-26e)")
    k.add_argument("eylem", choices=("denetle",), nargs="?", default="denetle")
    k.add_argument(
        "--tur",
        action="store_true",
        help="yarım hat zinciri: öneri tek onay turuna ertelenir, adım zincir kaydına yazılır",
    )
    k.add_argument("--dugum", default="", help="--tur: onay turunun kurulum maddesi (yoksa yarım kurulum maddesi)")
    k = alt.add_parser("makine", help="uzak makine: denetle (salt okur) | kur / gorev-kur (kişi onayıyla) (MOT-KOS-102c/d, 119e)")
    k.add_argument("eylem", choices=("denetle", "kur", "gorev-kur"))
    k.add_argument("ad", help="makineler.toml içindeki makine adı")
    k.add_argument("--onay", action="store_true", help="kur / gorev-kur: kişi onayı; yoksa yalnız ne yapılacağı yazılır")
    k = alt.add_parser("uzak", help="komutu uzak makinede ayrı çalışma ağacında koş: yh uzak <makine> -- <komut> (MOT-KOS-103a)")
    k.add_argument("makine", help="makineler.toml içindeki makine adı")
    k.add_argument("--ad", default="", help="koşu adı (dal yh/uzak/<ad>, günlük <ad>.log); varsayılan zaman damgası")
    k.add_argument("--sure", type=float, default=3600.0, help="uzak koşu üst süresi, saniye (varsayılan 3600)")
    k.add_argument("--gizli-izin", action="store_true", help="gizli bilgi bulgusuna kişi onayı verildi (103b); yoksa dal itilmez")
    # dest ayrı: üst düzey `komut` (alt komut adı) alanını ezmesin (105e: `yh uzak` hiç çalışmıyordu).
    k.add_argument("uzak_komut", nargs="*", metavar="komut", help="uzakta koşacak komut (önüne `--` koy)")
    alt.add_parser("durum-satiri", help="statusLine için tek satır: kos canlı durumu ya da yüzde + sıradaki (F-0008)")
    k = alt.add_parser("hat", help="başlangıç hattı: aşamalar + kod kapısı (F-0001)")
    eylemler = ["kur", "durum", "skill", "benzer", "indirme", "dallar", "kararlar", "planlar", "test", "hesap", "risk"]
    eylemler += ["maddeler"]
    eylemler += ["guvenlik", "duzen", "sorgu", "kapanis", "bolum"]  # bolum: aşama talimatı, MOT-VRM-3b
    k.add_argument("eylem", choices=eylemler)
    k.add_argument(
        "alt",
        nargs="*",
        help='indirme: [ekle "<ad>" | kaydet <ID> | kapat] · dallar: [ekle "<ad>" | sor | uygula]'
        " · kararlar: [ekle <konu> | gec <konu> | kapat | istem | yon | brandkit | devir | dogrula | iz | bagla <ID>…]"
        " · maddeler: [ac | sor | kapat]"
        " · planlar: [ekle <faktör> | ekle --sablon | taslak [<faktör>] | yarim [<faktör>] | gec <faktör> --neden | sor | uygula]"
        ' · test: [ekle <ad> --komut | ekle --sablon | tanim "<madde>; …" | sor | uygula]'
        ' · hesap: [ekle "<ad>" --tur --maliyet [--gizli] | lisans <SPDX|kapali> | sor | uygula]'
        " · risk: [ekle <konu> --soru --olcut [--sure] | sonuc <ID> --karar --kanit | yok --neden | kapat]"
        ' · duzen: [ekle "<yol>" | ekle --sablon | taslak | sor | uygula] · kapanis: [sor | uygula]',
    )
    k.add_argument("--soru", default="", help="kararlar ekle: soru")
    k.add_argument("--secenek", action="append", default=[], help="kararlar ekle: seçenek (2-3, önerilen önde)")
    k.add_argument("--oneri", default="", help="kararlar ekle: önerilen seçenek")
    k.add_argument("--gerekce", default="", help="kararlar ekle: önerinin gerekçesi")
    k.add_argument("--neden", default="", help="kararlar / planlar gec: konunun ya da faktörün bu projede gereksiz olma nedeni")
    k.add_argument("--kod", default="", help="dallar ekle: alan kodu KAT-ALAN · maddeler ac: dallar KAT-ALAN,…")
    k.add_argument("--amac", default="", help="dallar / duzen ekle: dalın ya da klasörün bir cümle amacı")
    k.add_argument("--kategori-ad", default="", help="dallar ekle: kategori projede yoksa yeni kategorinin adı")
    k.add_argument("--sablon", action="store_true", help="dallar / test / duzen / planlar ekle: şablonun önerilerini ekle")
    k.add_argument("--alan", default="", help="kur: hattın açılacağı alan · test sor: test iskeletinin alanı (KAT-ALAN)")
    k.add_argument("--komut", dest="test_komut", default="", help="test ekle: komut (ör. py -3.12 -m unittest discover -s tests)")
    k.add_argument("--sorgu", default="", help="skill: arama metni (yoksa amaç kararları)")
    k.add_argument("--dal", default="", help="kapı yalnız bu dallara: kategori ya da alan kodu, virgüllü (dal başına hat)")
    k.add_argument("--hat", default="", help="aşama komutları bu hatta (hat üstü ya da aşama ID); yoksa ilk açık hat")
    k.add_argument("--tur", default="", help="indirme ekle: paket | model | dosya | depo · hesap ekle: hesap | anahtar | …")
    k.add_argument("--maliyet", default="", help='hesap ekle: 0 | "ücretsiz katman" | "20 USD/ay"')
    k.add_argument("--gizli", default="", help="hesap ekle: ortam değişkeni adları, virgüllü (değer yazılmaz)")
    k.add_argument("--adres", default="", help="indirme ekle: URL, paket@sürüm, model adı")
    k.add_argument("--yol", default="", help="indirme kaydet: indirilen dosya / klasör (yh yer indirme <ID> altında)")
    k.add_argument("--kanit", default="", help="indirme kaydet: paket için kanıt · risk sonuc: deneme kanıtı")
    k.add_argument("--olcut", default="", help='risk ekle: neyi görünce evet (ör. "1000 kayıt < 200 ms")')
    k.add_argument("--sure", default="1g", help="risk ekle: zaman kutusu 30dk | 2sa | 1g")
    k.add_argument("--karar", default="", help="risk sonuc: deneme neyi gösterdi, ne seçildi")
    k.add_argument("--acma", action="store_true", help="maddeler kapat: Obsidian'ı açma, yalnız adresi yaz")
    k.add_argument("--renk", action="append", default=[], help="kararlar brandkit: rol=#hex (ana; ikincil, vurgu, yuzey, metin)")
    k.add_argument("--yazi", action="append", default=[], help="kararlar brandkit: baslik=… | govde=… | kod=… (yazı tipi)")
    k.add_argument("--olcu", action="append", default=[], help="kararlar brandkit: kose=8 | bosluk=4 (px)")

    k = alt.add_parser("fikir", help="fikir hattı (§21)")
    k.add_argument("eylem", help='"başlık" | arastir | dogrula | yerlestir | reddet | havuz | liste')
    k.add_argument("hedef", nargs="?", default="")
    k.add_argument("--amac", default="")
    k.add_argument("--boyut", default="")
    k.add_argument("--kaynak", default="kisi", choices=("kisi", "ajan"))
    k.add_argument("--alan", default="")
    k.add_argument("--yapisal", action="store_true")
    k.add_argument("--neden", default="")
    k.add_argument("--ag", choices=("izinli", "sor", "kapali"))
    k.add_argument("--oncelik", default="", choices=("", "hemen", "normal"), help="fikir önceliği (oncelik F-nnnn)")
    k.add_argument("--json", action="store_true", help="baslat: adımı JSON olarak yaz (başsız sürücü)")
    k.add_argument("--ajan", default="", help="baslat: sürücüyü başlatan dış ajanın adı")
    k.add_argument("--soru-turu", action="store_true", help="baslat: notta eksik bilgileri kişiye kutudan sor")
    k.add_argument("--motor", default="", help='"başlık": fikri bağlı motorun haritasına aç ([[motor]] adı, MOT-PRJ-2d)')
    return p


def _istek_panel_yenile(ayar: Ayar, a: argparse.Namespace) -> None:
    """Panel isteğin durumunu satırda görsün (MOT-KOS-37e): yalnız `_durum/harita.json` yenilenir."""
    from . import haritaveri, olay

    with olay.Kilit(ayar.durum_dizini):
        haritaveri.yaz(ayar, Harita.yukle(ayar), _otomatik(a))


def _iste(a: argparse.Namespace, ayar: Ayar) -> int:
    from . import istek

    try:
        if a.tur == "liste":
            for i in istek.liste(ayar):
                print(istek.satir(i))
        elif a.tur == "durum":
            print(istek.satir(istek.durum_ata(ayar, a.hedef, a.yeni, a.kanit, a.madde)))
        else:
            i, yeni = istek.ekle(ayar, a.tur, a.hedef, a.metin)
            print(f"{'istek alındı' if yeni else 'istek zaten açık'}: {istek.satir(i)}")
        if a.tur != "liste":
            _istek_panel_yenile(ayar, a)
    except istek.IstekHatasi as e:
        print(f"yh: {e}", file=sys.stderr)
        return 1
    return 0


def _varsayim(a: argparse.Namespace, ayar: Ayar) -> int:
    """Varsayım kaydı (MOT-SRG-11a): ekle / sonuc / liste."""
    from . import varsayim

    try:
        if a.eylem == "liste":
            for v in varsayim.liste(ayar):
                print(varsayim.satir(v))
        elif a.eylem == "ekle":
            v, yeni = varsayim.ekle(ayar, " ".join(a.arg), a.test, a.dayanan)
            print(f"{'varsayım eklendi' if yeni else 'varsayım zaten açık'}: {varsayim.satir(v)}")
        else:
            if len(a.arg) != 2:
                raise varsayim.VarsayimHatasi("kullanım: yh varsayim sonuc V-NNNN dogrulandi|curudu --kanit \"…\"")
            v = varsayim.sonuc(ayar, a.arg[0], a.arg[1], a.kanit)
            print(f"sonuç yazıldı: {varsayim.satir(v)}")
            if v.durum == "curudu" and v.dayanan:  # MOT-SRG-11b: dayanan karar sorgula K geçişinde bulgu olur
                print(f"dayanan yeniden sorgulanır: {', '.join(v.dayanan)} · yh sorgula tara")
    except varsayim.VarsayimHatasi as e:
        print(f"yh: {e}", file=sys.stderr)
        return 1
    return 0


def _y2(a: argparse.Namespace, ayar: Ayar) -> int | None:
    """Y2 komutları: beyin, süzgeç, yeniden planlama, devir, dosya, bilgi, fikir."""
    from . import beyin, bilgi, devir, dosya, fikir, suzgec, yeniden

    sonuc: Any  # dallar farklı tipte sonuç tutar (eko: TaramaSonucu, toplama-oneri: dict)
    if a.komut.startswith("toplama-") or a.komut == "toplama":
        from .yarim import _kod_ayari

        ayar = _kod_ayari(ayar)  # EKO-CKR-18: envanter ve güvence kod deposunda
    if a.komut == "sor":
        if a.kisiye:
            r = suzgec.suz(ayar, a.kisiye, a.dugum, a.secenek, a.oneri, a.tur, a.konu, a.geri_donussuz, a.soru_turu)
            ek = f" · kaynak {r.kaynak}" if r.kaynak else ""
            ek += f" · seçenek: {' | '.join(r.secenekler)}" if r.secenekler else ""
            print(f"{r.karar}: {r.metin}{ek}")
        else:
            print(
                beyin.sor(ayar, " ".join(a.metin), dogrula=a.dogrula)
                if a.metin and a.metin[0] == "kaldigimiz_yer"
                else beyin.sor(ayar, " ".join(a.metin))
            )
    elif a.komut == "dosyalar":
        from . import dosya_tahmin

        print(dosya_tahmin.calistir(ayar, a.uygula, a.olc))
    elif a.komut == "sorunlar":
        print(beyin.sorunlar(ayar, Harita.yukle(ayar), "--ozet" if a.ozet else ""))
    elif a.komut == "guvenlik":
        from . import guvenlik

        if a.alt and a.eylem != "al" and not (a.eylem == "denetim" and a.alt == "sor"):
            raise YhHata(f"guvenlik {a.eylem}: beklenmeyen değer {a.alt!r} (yalnız: denetim sor, al <findings.json>)")
        if a.eylem == "al":
            from . import guvenlik_al

            print(guvenlik_al.al(ayar, a.alt, a.dugum))
        elif a.eylem == "tara" and a.tur:
            if a.kuru:
                raise YhHata("guvenlik tara: --tur ile --kuru birlikte olmaz (zincir adımı kaydeder)")
            metin, kritik = guvenlik.yarim_tara(ayar, a.dugum)
            print(metin)
            if kritik:
                raise YhHata(
                    f"kritik güvenlik açığı {len(kritik)} ({', '.join(kritik[:5])}): düzelt, yh kapat <S-…>, sonra "
                    "yh yarim --hepsi; kritik açıkken adım kaydolmaz"
                )
        elif a.eylem == "tara":
            print(guvenlik.tara(ayar, a.dugum, a.kuru))
        elif a.eylem == "paket":
            from . import guvenlik_paket

            print(guvenlik_paket.paket(ayar, a.cikti))
        elif a.eylem == "denetim":
            from . import sonmadde

            print(sonmadde.sor(ayar) if a.alt == "sor" else sonmadde.denetim_durumu(ayar, a.alan))
        else:
            print(guvenlik.liste(Harita.yukle(ayar), a.durum))
    elif a.komut == "vekil":
        from . import vekil

        print(vekil.ac() if a.eylem == "ac" else vekil.komut(ayar))
    elif a.komut == "cevap" and a.onden:
        ro = suzgec.onden_yaz(ayar, a.id, a.cevap)
        print(f"{ro['karar']} · {ro['madde']} ön cevap yazıldı")
    elif a.komut == "cevap" and a.id.upper().startswith("Q-"):
        rk = suzgec.kutu_cevap(a.id.upper(), a.cevap, a.kanal)
        print(f"{rk['kimlik']} kapandı · cevap: {rk['cevap']}" + (" · madde açıldı" if rk.get("acildi") else ""))
    elif a.komut == "cevap":
        rc = suzgec.cevap(ayar, a.id, a.cevap, a.kapsam, a.konu)
        if rc.get("iletildi"):
            print(f"{rc['madde']} cevabı {rc['iletildi']} makinesine iletildi; makine açıksa ~1 dakikada işler")
            return 0
        print(
            f"{rc['karar']} · {rc['madde']} " + ("açıldı" if rc.get("acildi", True) else "karar yazıldı, madde [?] kaldı")
            + (f" · sorun kapandı: {', '.join(rc['kapanan_sorun'])}" if rc["kapanan_sorun"] else "")
        )
        if rc.get("onay_turu"):
            print(rc["onay_turu"])
    elif a.komut == "bagla":
        yeniden.bagla(ayar, a.id, a.bagimli, a.neden)
        print(f"{a.id} -> {a.bagimli}")
    elif a.komut == "oncelik":
        yeniden.oncelik(ayar, a.id, a.deger, a.neden)
        print(f"{a.id} {a.deger}")
    elif a.komut == "yeniden" and a.id == "bagla":
        wl = yeniden.yeniden_bagla(ayar)
        print(f"wikilink: {wl['cevrildi']} çevrildi, {wl['zaten']} zaten, {wl['cozulmedi']} çözülmedi")
    elif a.komut == "yeniden":
        if not a.islem or not a.gerekce:
            raise YhHata("--islem ve --gerekce gerekli")
        print(yeniden.oner(ayar, a.id, a.islem, a.deger, a.gerekce, [e for e in a.etkilenen.split(",") if e.strip()]))
    elif a.komut == "uygula":
        print(yeniden.uygula(ayar, a.not_adi))
    elif a.komut == "devir":
        print(devir.kart(ayar, a.baglam, a.model, yaz=not a.yazma))
    elif a.komut == "yer":
        print(dosya.motor(ayar).yer(a.katman, a.id, a.ek))
    elif a.komut == "yayinla":
        print(dosya.motor(ayar).yayinla(Path(a.dosya), a.id, a.tur, a.ad, a.onay))
    elif a.komut == "plan":
        yol, yeni = bilgi.plan_ac(ayar, a.id)
        print(f"{'açıldı' if yeni else 'var'}: {yol}")
    elif a.komut == "karar":
        if a.soru:
            k = bilgi.karar_yaz(ayar, a.soru, a.cevap, a.kapsam, a.dugum.lower(), a.konu)
            print(f"{k.id}: {k.yol}")
        else:
            for k in bilgi.kararlar(ayar):
                print(f"{k.id} ({k.tarih}, {k.kaynak}) {k.soru} → {k.cevap}")
    elif a.komut == "iste":
        return _iste(a, ayar)
    elif a.komut == "varsayim":
        return _varsayim(a, ayar)
    elif a.komut == "proje":
        from . import proje

        if a.eylem == "coz":  # MOT-PRJ-2d: metinden hedef motor; hiçbir motora yazmaz
            if not a.metin:
                raise YhHata("yh proje coz <metin>")
            d = proje.coz(ayar, " ".join(a.metin))
            import json as _json

            print(_json.dumps(d, ensure_ascii=False) if a.json else proje.coz_satir(d))
            return 0 if d["durum"] == "bulundu" else 1
        if a.eylem == "gec":  # EKO-DSK-11 kuru plan; EKO-DSK-5b --uygula kişi onaylı gerçek geçiş
            if len(a.metin) != 1 or a.kuru == a.uygula:
                raise YhHata("yh proje gec <ad> --kuru (yalnız plan) | --uygula (kişi onaylı geçiş)")
            import json as _json

            if a.uygula:
                gr = proje.gecis_uygula(ayar, a.metin[0])
                print(_json.dumps(gr, ensure_ascii=False) if a.json else proje.gecis_sonuc_metni(gr))
                return 0
            p = proje.gecis_plani(ayar, a.metin[0])
            print(_json.dumps(p, ensure_ascii=False) if a.json else proje.gecis_plani_metni(p))
            return 1 if p["engeller"] else 0
        if a.eylem == "tara":  # MOT-PRJ-1b: alt klasörlerin git / CLAUDE.md / yh durumu; hiçbir yere yazmaz
            if len(a.metin) > 1:
                raise YhHata("yh proje tara [klasör]")
            yer = Path(a.metin[0]) if a.metin else None
            if a.json:
                import json as _json

                print(_json.dumps(proje.tara(ayar, yer), ensure_ascii=False, indent=2))
            else:
                print(proje.tara_metin(ayar, yer))
            return 0
        if a.eylem == "ekle":  # MOT-PRJ-1b: yalnız sürücü ayarına [[motor]]; motorun klasörüne dokunmaz
            if len(a.metin) != 1:
                raise YhHata("yh proje ekle <yol> [--ad …] [--takma …] [--grup …]")
            d = proje.ekle(ayar, Path(a.metin[0]), a.ad, a.takma, grup=a.grup)
            print(proje.ekle_satir(d))
            return 0
        if a.eylem == "izin-esitle":  # additionalDirectories sıfır-token/sıfır-engel erişim eşitlemesi
            import json as _json

            hedef = Path(a.dosya) if a.dosya else None
            r = proje.izin_esitle(ayar, hedef, uygula=a.uygula)
            print(_json.dumps(r, ensure_ascii=False, indent=2) if a.json else proje.izin_esitle_metni(r))
            return 0
        if a.eylem == "kaydol":  # EKO-CKR-7a: yalnız bu haritanın eko/projeler.toml dosyasına; projeye yazılmaz
            if len(a.metin) != 1:
                raise YhHata("yh proje kaydol <yol> [--ad …] [--tur …] [--aciklama …]")
            print(proje.kaydol_satir(proje.kaydol(ayar, Path(a.metin[0]), a.ad, a.tur, a.aciklama)))
            return 0
        if a.json:
            print(proje.json_metin(ayar))
        else:
            print(proje.metin(ayar))
    elif a.komut == "sohbet":
        import json as _json

        from . import proje_sohbet

        if a.eylem == "gonder":
            mesaj = " ".join(a.metin).strip()
            r = proje_sohbet.sohbet_gonder(ayar, mesaj, motor=a.motor, madde=a.madde, yeni_oturum=a.yeni)
        elif a.eylem == "okundu":
            r = proje_sohbet.sohbet_okundu(ayar)
        else:
            r = proje_sohbet.sohbet_durum(ayar)
            if a.json:
                r = {**r, "gunluk": proje_sohbet.model_gunlugu()}  # panel: hangi model ne yaptı, ne okudu
        print(_json.dumps(r, ensure_ascii=False, indent=2) if a.json else proje_sohbet.sohbet_metni(r))
        return 1 if r.get("durum") == "hata" and a.eylem == "gonder" else 0
    elif a.komut == "bildirim":
        import json as _json

        from . import proje_sohbet

        r = proje_sohbet.bildirim_kutusu(ayar)
        print(_json.dumps(r, ensure_ascii=False, indent=2) if a.json else proje_sohbet.bildirim_metni(r))
        return 0
    elif a.komut == "ikinci":
        import json as _json

        from . import ikinci as ikinci_denetim

        if a.kos:  # kokpit Ajan başlat: terminal yok, madde canlı koşuda (sürücü yoksa kos devret --kip gece)
            cikis, yazi, denetim = ikinci_denetim.kosa_ver(ayar, a.id, onay=a.onay)
            print(_json.dumps({**denetim, "cikis": cikis, "metin": yazi}, ensure_ascii=False) if a.json else yazi)
            return cikis
        if not a.denetle:  # MOT-KOS-41a: denetim + bu oturumda başlat
            cikis, yazi, denetim = ikinci_denetim.baslat(ayar, a.id, onay=a.onay)
            print(_json.dumps({**denetim, "cikis": cikis}, ensure_ascii=False) if a.json else yazi)
            return cikis
        denetim = ikinci_denetim.denetle(Harita.yukle(ayar), a.id)
        print(_json.dumps(denetim, ensure_ascii=False) if a.json else ikinci_denetim.metin(denetim))
        return 1 if denetim["red"] else 0
    elif a.komut == "eko":
        import json as _json

        sinifla = a.eylem == "proje" and a.dizin == "sinifla"
        yetenek_isi = a.eylem == "yetenek"
        if not yetenek_isi and (a.yayin_surumu or a.karar):
            raise YhHata("--surum ve --karar yalnız: yh eko yetenek yayimla <id> --surum X [--karar K-…]")
        hedefli = ("yinele", "model", "omniroute", "ajan-test", "dogrula")
        if not sinifla and (a.cevap or (a.hedef and not yetenek_isi and a.eylem not in hedefli)):
            raise YhHata("klasör yolu ve --cevap yalnız: yh eko proje sinifla <klasör> [--cevap soru=evet|hayir]")
        if a.eylem == "ajan-test":
            from .eko import ajan_test as _ajan_test
            from .eko import yurutme as _yurutme

            if not a.canli:
                if a.motor or a.model or a.rota or a.worker_id or a.makine_etiketi != "worker":
                    raise YhHata("motor profili seçenekleri yalnız --canli ile kullanılabilir;"
                                 " hiçbir canlı test varsayılan olarak başlamaz")
                kuru = _ajan_test.dry_run(ayar.kok)
                print(_json.dumps(kuru, ensure_ascii=False) if a.json else
                      f"harness {'hazır' if kuru['harness_ok'] else 'hatalı'} · ajan senaryoları blocked · motor çağrısı yok")
                return 0 if kuru["harness_ok"] else 1
            if not (a.motor and a.model and a.rota):
                raise YhHata("canli ön kontrolü için --motor --model --rota gerekli; bu komut motoru başlatmaz")
            protokoller = {
                "claude-code-cli": "claude-cli-jsonl", "opencode": "opencode-native-tools",
                "continue-cli": "continue-tools", "yh-direct-api": "openai-chat-completions",
            }
            try:
                profil = _yurutme.YurutmeProfili(
                    model=a.model, rol="yazilim", motor=a.motor, motor_surumu="not-measured",
                    saglayici_rotasi=a.rota, arac_protokolu=protokoller[a.motor], adapter_surumu="1",
                    izin_profili="yh-harness-closed-v1",
                )
                worker = _ajan_test.canli_worker_profili(
                    ayar, worker_id=a.worker_id, makine_etiketi=a.makine_etiketi, gpu=a.gpu,
                    vram_toplam_b=round(a.vram_gib * 1024**3) if a.vram_gib is not None else None,
                    vram_kullanilabilir_b=round(a.vram_bos_gib * 1024**3) if a.vram_bos_gib is not None else None,
                    yerel_model_servisleri=tuple(a.yerel_model_servisi),
                    mcp_servisleri=tuple(a.mcp_servisi),
                )
                _yurutme.kaydet_kayit(ayar, {"kayit_tipi": "worker_profil", "profil": worker.sozluk()})
                engel = _ajan_test.kaydet_canli_engeli(ayar, profil, worker)
            except ValueError as e:
                raise YhHata(f"ajan-test: {e}") from e
            print(_json.dumps(engel, ensure_ascii=False) if a.json else
                  f"{engel['durum']} · {engel['neden']} · tahmini {engel['oturum_tahmini']} oturum"
                  f" / en az {engel['model_cagrisi_alt_sinir']} model turu; çağrı yapılmadı")
            return 2
        if yetenek_isi:  # EKO-BYN-8: koşullar yayın kapısında (`yetenek.yayimla`)
            from .bilgi import kararlar
            from .eko import kapi as _kapi
            from .eko import yetenek as _yetenek

            if a.dizin == "ara":  # EKO-BYN-5b: salt okur, yalnız kimlik + özet
                if a.yayin_surumu or a.karar:
                    raise YhHata('yh eko yetenek ara "<metin>" [--json]')
                bulunan = _yetenek.ara(ayar.harita / "eko", a.hedef)
                if a.json:
                    print(_json.dumps(bulunan, ensure_ascii=False))
                else:
                    satirlar = [f"{b['id']} · {b['ozet']}" if b["ozet"] else b["id"] for b in bulunan]
                    print("\n".join(satirlar) or "eşleşen hazır yetenek yok")
                return 0
            if a.dizin != "yayimla" or not a.hedef or not a.yayin_surumu:
                raise YhHata('yh eko yetenek yayimla <id> --surum X [--karar K-…] | ara "<metin>" [--json]')
            _yetenek.yayimla(
                ayar.harita / "eko", a.hedef, a.yayin_surumu, _kapi.yerel_git(ayar.kok), kararlar(ayar), a.karar
            )
            print(f"yayımlandı: {a.hedef} {a.yayin_surumu} · {a.hedef}@{a.yayin_surumu}.toml")
            return 0
        if a.eylem == "iz":  # codebase-memory-mcp uyarlaması: sembol/dosya ileri-geri çağrı izi
            from .eko import kod_grafik as _kod_grafik

            if not a.dizin:
                raise YhHata("yh eko iz <sembol|dosya> [--yon ileri|geri|iki] [--derinlik N] [--json]")
            veri_iz = _kod_grafik.cagri_izi(ayar.kok, a.dizin, yon=a.yon, derinlik=a.derinlik)
            print(_json.dumps(veri_iz, ensure_ascii=False) if a.json else _kod_grafik.iz_metni(veri_iz))
            return 0
        if a.eylem == "mimari":  # codebase-memory-mcp uyarlaması: proje mimari haritası ve modül kümeleri
            from .eko import kod_grafik as _kod_grafik

            veri_m = _kod_grafik.mimari_harita(ayar.kok)
            print(_json.dumps(veri_m, ensure_ascii=False) if a.json else _kod_grafik.mimari_metni(veri_m))
            return 0
        if a.eylem == "kod-etki":  # codebase-memory-mcp uyarlaması: değişim etkisi ve ilgili test seçimi
            from .eko import kod_grafik as _kod_grafik

            if not a.dizin:
                raise YhHata("yh eko kod-etki <sembol|dosya> [--derinlik N] [--json]")
            veri_ke = _kod_grafik.kod_etkisi(ayar.kok, a.dizin, derinlik=a.derinlik)
            print(_json.dumps(veri_ke, ensure_ascii=False) if a.json else _kod_grafik.kod_etki_metni(veri_ke))
            return 0
        if a.eylem == "hata":  # EKO-IDX-3b: hata izinden gereken dosyalar
            from .eko import baglam as _baglam

            iz = sys.stdin.buffer.read().decode("utf-8", "replace") if a.dizin == "-" else a.dizin
            hata = _baglam.hata_baglami(ayar.kok, iz)
            print(_json.dumps(hata._asdict(), ensure_ascii=False) if a.json else hata.metin())
            return 0
        if a.eylem == "yinele":  # EKO-IDX-9: taban görevlerini eski kopyada yeni oturumla yinele
            from .eko import yineleme as _yineleme

            if not a.dizin or not a.hedef:
                raise YhHata("yh eko yinele <taban.json> <tablo.md> [--gorev X] [--kuru] [--json]")
            yinelenen = _yineleme.yinele(ayar, Path(a.dizin), Path(a.hedef), gorevler=a.gorev, kuru=a.kuru)
            print(_json.dumps(yinelenen, ensure_ascii=False) if a.json else _yineleme.metin(yinelenen))
            return 0
        if a.eylem == "omniroute":  # EKO-OMNI-1: canlı model kataloğu ve yerel yük durumunu salt-okunur göster
            from .eko import omniroute as _omniroute

            if a.dizin == "test":
                if not a.hedef or not a.kategori:
                    raise YhHata("yh eko omniroute test <model-id>"
                                 " --kategori kodlama|planlama|arastirma|turkce|arac|json|gorsel|diger")
                from .eko import model_degerlendirme as _degerlendirme

                sonuc_d = _degerlendirme.test_et(ayar, a.hedef, a.kategori, zaman_asimi=a.zaman_asimi)
                print(_json.dumps(sonuc_d, ensure_ascii=False) if a.json else
                      f"{sonuc_d['model']} · {sonuc_d['kategori']} · {sonuc_d['durum']} · {sonuc_d['sure_ms']} ms"
                      f" · {sonuc_d.get('not') or sonuc_d.get('hata', '')}")
                return 0 if sonuc_d["durum"] == "passed" else 1
            if a.dizin == "degerlendirme":
                if a.hedef:
                    raise YhHata("yh eko omniroute degerlendirme [--json]")
                from .eko import model_degerlendirme as _degerlendirme

                sonuc_d = _degerlendirme.ozet(ayar)
                print(_json.dumps(sonuc_d, ensure_ascii=False) if a.json else _degerlendirme.metin(sonuc_d))
                return 0
            if a.dizin == "gorevler":
                if a.hedef:
                    raise YhHata("yh eko omniroute gorevler [--json]")
                from .eko import model_degerlendirme as _degerlendirme

                gorevler_d = _degerlendirme.gorevler(ayar)
                satirlar_g = [f"{g['ajan']} · {g['model']} · {g['kategori']} · {g['komut']}" for g in gorevler_d]
                print(_json.dumps({"ajan_gorevleri": gorevler_d}, ensure_ascii=False) if a.json else
                      "\n".join(satirlar_g) or "bekleyen model testi yok")
                return 0
            if a.dizin not in ("", "durum", "modeller") or a.hedef or a.kategori:
                raise YhHata("yh eko omniroute [durum|modeller|degerlendirme|gorevler] | test <model-id> --kategori K [--json]")
            durum_o = _omniroute.model_durumlari(ayar)
            if a.dizin == "modeller":
                cikti_o = {"modeller": durum_o["modeller"], "lm_studio": durum_o["lm_studio"]}
            else:
                cikti_o = {
                    "omniroute": durum_o["omniroute"],
                    "katalog_sayisi": durum_o["katalog_sayisi"],
                    "yerel_modeller": durum_o["lm_studio"],
                }
            print(_json.dumps(cikti_o, ensure_ascii=False) if a.json else _omniroute.metin(durum_o))
            return 0
        if a.eylem == "model":  # EKO-VRZ-10: kataloğu yenile; indirmeden önce sorgula
            from .eko import model as _model

            if a.dizin == "yenile" and not a.hedef:
                tarama = _model.kataloga_yaz(ayar)
                dosya_m = _model.katalog_yolu(ayar).relative_to(ayar.kok).as_posix()
                if a.json:
                    ozet = {"model": len(tarama.modeller), "hatalar": list(tarama.hatalar), "katalog": dosya_m}
                    print(_json.dumps(ozet, ensure_ascii=False))
                else:
                    print(f"katalog yenilendi: bu makinede {len(tarama.modeller)} model · {dosya_m}")
                    for hata_m in tarama.hatalar:
                        print(f"  ! {hata_m}")
                return 1 if tarama.hatalar else 0
            if a.dizin != "sorgu" or not a.hedef.strip():
                raise YhHata("yh eko model yenile | sorgu <ad|sha256> [--json]")
            bulunan_m = _model.sorgu_metni(_model.katalog_oku(_model.katalog_yolu(ayar)), a.hedef)
            if a.json:
                kayitlar = [
                    {"ad": kayit_m.ad, "surum": kayit_m.surum, "sha256": kayit_m.sha256, "boyut": kayit_m.boyut,
                     "makine": kayit_m.makine, "calistirici": kayit_m.calistirici, "dosya": kayit_m.yol}
                    for kayit_m in bulunan_m
                ]
                print(_json.dumps({"bulunan": kayitlar}, ensure_ascii=False))
                return 0
            for kayit_m in bulunan_m[:50]:
                print(f"{kayit_m.ad} · {kayit_m.boyut / 1e9:.2f} GB · {kayit_m.makine} · {kayit_m.calistirici} · {kayit_m.yol}")
            if not bulunan_m:
                print("katalogda yok: indirilebilir (güncel değilse önce yh eko model yenile)")
            elif len(bulunan_m) > 50:
                print(f"… {len(bulunan_m) - 50} sonuç daha: adı daralt ya da --json")
            return 0
        if a.eylem == "ara":  # EKO-IDX-2d: sembol indeksi
            from .eko import indeks as _indeks

            if not a.dizin.strip():
                raise YhHata("yh eko ara <sembol adı> [--json]")
            semboller = _indeks.ara(ayar.kok, a.dizin.strip())
            if a.json:
                print(_json.dumps([x._asdict() for x in semboller], ensure_ascii=False))
                return 0
            for x in semboller[:50]:  # okuma tasarrufu: uzun liste basılmaz
                print(f"{x.yol}:{x.satir} · {x.tur} · {x.ad}")
            if not semboller:
                print("eşleşen sembol yok")
            elif len(semboller) > 50:
                print(f"… {len(semboller) - 50} sonuç daha: adı daralt ya da --json")
            return 0
        if a.eylem == "veri":  # her zaman JSON: kokpit okur
            from . import haritaveri as _haritaveri
            veri = _haritaveri.eko_veri(ayar, Harita.yukle(ayar), a.dizin)
            print(_json.dumps(veri, ensure_ascii=False))
            return 0
        if a.eylem == "gec":  # EKO-CKR-3b: proje geçiş kartı, salt okunur
            from .eko import koordinator as _koordinator

            kart = _koordinator.gecis_verisi(ayar, a.dizin)
            print(_json.dumps(kart, ensure_ascii=False) if a.json else _koordinator.gecis_karti(kart))
            return 0
        if a.eylem == "dogrula":  # EKO-VRZ-12: yalnız `kapat` yazar
            from .eko import koordinator as _koordinator

            if not a.dizin or a.hedef not in ("", "kapat"):
                raise YhHata("yh eko dogrula <sorun> [kapat]")
            islev = _koordinator.sorun_kapat if a.hedef else _koordinator.dogrulama_verisi
            v = islev(ayar, a.dizin)
            print(_json.dumps(v, ensure_ascii=False) if a.json else _dogrulama_metni(v))
            return 0
        if a.eylem == "etki":  # EKO-CKR-2b: geçişli etki, salt okunur
            from .eko import grafik as _grafik

            if not a.dizin:
                raise YhHata("yh eko etki <düğüm>")
            try:
                etki = _grafik.etki_verisi(_grafik.yukle(ayar.harita / "eko"), a.dizin)
            except ValueError as e:
                raise YhHata(str(e)) from e
            print(_json.dumps(etki, ensure_ascii=False) if a.json else _grafik.etki_metni(etki))
            return 0
        if a.eylem == "beyin":  # EKO-BYN-1b: salt okunur
            from .eko import beyin as _eko_beyin

            if a.dizin == "sablon":
                print(_eko_beyin.sablon(), end="")
                return 0
            if a.dizin != "denetle":
                raise YhHata("yh eko beyin denetle [--json] | sablon")
            rapor_b = _eko_beyin.denetle(ayar)
            print(_json.dumps(rapor_b.sozluk(), ensure_ascii=False) if a.json else rapor_b.metin())
            return 0 if rapor_b.temiz else 1
        if a.eylem == "proje":  # EKO-CKR-1b-3: ad verilirse kaydeder, sonra (ya da yalnız) listeler
            from dataclasses import asdict

            from .eko import katalog as _katalog

            if sinifla:  # EKO-CKR-22: yalnız öneri, kayda yazmaz
                if not a.hedef or a.tur or a.aciklama:
                    raise YhHata("yh eko proje sinifla <klasör> [--cevap soru=evet|hayir] [--json]")
                cevaplar = {}
                for cift in a.cevap:
                    soru, _, deger = cift.partition("=")
                    if deger not in ("evet", "hayir", "hayır"):
                        raise YhHata(f"--cevap biçimi soru=evet|hayir: {cift}")
                    cevaplar[soru] = deger == "evet"
                s = _katalog.siniflandir(Path(a.hedef), cevaplar)
                print(_json.dumps(asdict(s), ensure_ascii=False) if a.json else s.metin())
                return 0
            dizin = ayar.harita / "eko"
            if a.dizin:
                alanlar = {"ad": a.dizin, "tur": a.tur, "aciklama": a.aciklama}
                yol = _katalog.proje_ekle(dizin, {k: v for k, v in alanlar.items() if v})
                if not a.json:
                    print(f"proje kaydedildi: {a.dizin.strip()} ({yol.relative_to(ayar.kok).as_posix()})")
            elif a.tur or a.aciklama:
                raise YhHata("yh eko proje <ad> [--tur …] [--aciklama …]")
            kat = _katalog.projeler(dizin)
            if a.json:
                print(_json.dumps({"projeler": [asdict(p) for p in kat.projeler], "hatalar": list(kat.hatalar)},
                                  ensure_ascii=False))
            elif not a.dizin or kat.hatalar:
                print(kat.metin())
            return 1 if kat.hatalar else 0
        if a.eylem == "kapi":
            import time as _time

            from . import makine as _makine
            from .eko import kapi as _eko_kapi

            ad = a.dizin or "laptop"
            m = _makine.oku(_makine.dosya_yolu()).get(ad)
            if m is None:
                raise YhHata(f"makineler.toml'da makine yok: {ad}")
            sonuc = _eko_kapi.kapi_raporu(
                _eko_kapi.yerel_git(ayar.kok), _eko_kapi.ssh_git(m.ssh, m.kok), ayar.kok, ad
            )
            rapor = _eko_kapi.rapor_metni(sonuc, ad, _time.strftime("%Y-%m-%d %H:%M"))
            kanit = ayar.harita / "rapor" / f"eko-kapi-{ad}.md"
            kanit.parent.mkdir(parents=True, exist_ok=True)
            kanit.write_text(rapor, encoding="utf-8", newline="\n")
            print(rapor + f"kanıt dosyası: {kanit.relative_to(ayar.kok).as_posix()}")
            return 0 if _eko_kapi.gecti(sonuc) else 1
        if a.eylem == "saglik":
            hedef = getattr(a, "dizin", "") or "git"
            if hedef != "git":
                print(f"bilinmeyen hedef: {hedef} (desteklenen: git)")
                return 1
            from .eko import saglik as _eko_saglik
            gs = _eko_saglik.git_saglik(ayar.kok)
            print(_eko_saglik.metin(gs))
            return 0 if gs.temiz else 1
        from . import envanter as _envanter
        kok = Path(a.dizin) if a.dizin else Path("C:\\")
        sonuc = _envanter.tara(kok)
        if a.json:
            o = _envanter.ozet(sonuc)
            if getattr(a, "ozet", False):
                print(_json.dumps(o, ensure_ascii=False))
            else:
                print(_json.dumps([p.sozluk() for p in sonuc.projeler], ensure_ascii=False, indent=2))
        elif getattr(a, "ozet", False):
            print(_envanter.ozet_metin(sonuc))
        else:
            print(_envanter.metin(sonuc))
        return 0
    elif a.komut == "ders":
        if a.eylem == "bekleyen":
            for ad, belirti in kalip.bekleyenler(ayar):
                print(f"{ad} — {belirti[:100]}")
        elif a.eylem == "tara":
            bulunan = kalip.gecmis_tara(ayar, yaz=a.yaz)
            for b in bulunan:
                ders = f" → {b['ders']}" if b["ders"] else ""
                print(f"{b['sayi']} kez: {b['kalip']} (ilk {b['ilk']}, son {b['son']}){ders}")
            son = "taslak açıldı" if a.yaz else "kuru koşu, yazılmadı (açmak için --yaz)"
            print(f"{len(bulunan)} kalıp; {son}")
        elif a.eylem == "doldur":
            print(f"ders dolduruldu: {kalip.doldur(ayar, a.ad, a.sebep, a.cozum)}")
            for sid in islem.cozulenleri_kapat(ayar)["kapanan_sorun"]:  # ders bekleyen kapanış artık geçer
                print(f"sorun kapandı: {sid} (çözüm maddesi bitmişti, ders bekliyordu)")
        else:
            print(f"ders yazıldı: {bilgi.ders_yaz(ayar, a.baslik, a.belirti, a.sebep, a.cozum, a.yakala)}")
    elif a.komut == "ag":
        from . import geribag

        if a.eylem == "yay":
            print(f"geri bağ: {geribag.guncelle(ayar)} not değişti")
        else:
            print(geribag.durum_metni(ayar))
    elif a.komut == "ekip":
        from . import ekip, ekip_kos

        if a.eylem == "kip":
            if a.id:
                print(ekip_kos.rol_yaz(ayar.kok, a.id.lower()))
            else:
                print(f"ekip kipi: {ekip_kos.rol(ayar.kok) or 'kapalı'} · makine {ekip.makine_adi(ayar.kok)}")
        elif a.eylem == "al":
            if a.id in ("", "liste"):
                print(ekip_kos.dallar_metni(ekip_kos.dallar(ayar)))
            elif a.id in ("sina", "birlestir") and a.hedef:
                print((ekip_kos.sina if a.id == "sina" else ekip_kos.birlestir)(ayar, a.hedef))
            else:
                raise YhHata("yh ekip al [sina|birlestir <dal>]")
        elif a.eylem == "liste":
            liste = ekip.liste(ayar.kok)
            for sp in liste:
                bayat = " · bayat" if ekip.bayat(sp) else ""
                print(f"{sp.id.upper()} · makine {sp.makine} · {sp.zaman} · dal {sp.dal}{bayat}")
            if not liste:
                print("uzakta sahiplik yok")
        elif a.eylem == "baslat":
            from . import ekip_uzak

            if not a.id:
                raise YhHata("yh ekip baslat <makine> [--kip gece|kos]")
            tamam, metin_ = ekip_uzak.istek_gonder(ayar.kok, a.id, a.kip)
            print(metin_)
            return 0 if tamam else 1
        elif a.eylem == "dinle":
            from . import ekip_uzak

            print(ekip_uzak.gorev_kur(ayar, a.onay) if a.kur else ekip_uzak.dinle(ayar))
        elif a.eylem == "esitle":
            from . import ekip_esit

            print(ekip_esit.komut(ayar))
        else:
            if not a.id:
                raise YhHata("yh ekip devral <id>")
            sh = ekip.devral(ayar.kok, a.id, a.dal, zorla=a.zorla)
            print(f"devralındı: {sh.id.upper()} · makine {sh.makine} · dal {sh.dal}")
    elif a.komut == "operasyon":
        import json as _json

        from . import ekip as _ekip
        from . import operasyon

        if a.eylem == "kontrol":
            op_r = operasyon.kontrol(ayar, a.kontrol, a.kapsam or _ekip.makine_adi(ayar.kok), a.gordugu)
            print(_json.dumps(op_r, ensure_ascii=False) if a.json else op_r["metin"])
            return 0 if op_r["ok"] else 1
        op_m = operasyon.model(ayar)
        if a.json:
            print(_json.dumps(op_m, ensure_ascii=False))
        else:
            op_g = op_m["genel"]
            print(f"koşu {op_g['durum']} · {op_g['cevrimici']}/{op_g['makine']} bilgisayar çevrimiçi · {op_g['ajan']} ajan · "
                  f"{op_g['is']} iş · {op_g['test']} test · {op_g['sirada']} sırada")
            for op_mk in op_m["makineler"]:
                yas = "" if op_mk.get("bu") else f" · nabız {op_mk.get('yas_sn')} sn önce"
                print(f"- {op_mk['makine']}: {op_mk['durum']}{yas} · " + (", ".join(
                    f"{x.get('kod')} ({x.get('dal') or '?'})" for x in op_mk.get("ajanlar") or []) or "ajan yok"))
    elif a.komut == "ara":
        from . import ara

        print(ara.yaz(ayar, a.id, a.yapilan, a.sirada))
    elif a.komut == "evre":
        from . import evre

        print(evre.degistir(ayar, a.eylem, a.evre))
    elif a.komut == "toplama-arac":
        from . import toplama_arac

        print(toplama_arac.metin(toplama_arac.denetle(), toplama_arac.akilli_denetim()))
    elif a.komut == "toplama-envanter":
        import json

        from . import olay, toplama_git

        env = toplama_git.envanter(ayar)
        print(json.dumps(env, ensure_ascii=False, indent=1) if a.json else toplama_git.metin(env))
        if not a.yazma and not ayar.salt_okuma:
            toplama_git.yaz(ayar, env, olay.simdi())
            _istek_panel_yenile(ayar, a)
    elif a.komut == "toplama-kopya":
        import json

        from . import olay, toplama_kopya

        env = toplama_kopya.envanter(ayar)
        print(json.dumps(env, ensure_ascii=False, indent=1) if a.json else toplama_kopya.metin(env))
        if not a.yazma and not ayar.salt_okuma:
            toplama_kopya.yaz(ayar, env, olay.simdi())
            _istek_panel_yenile(ayar, a)
    elif a.komut == "toplama-olu":
        import json

        from . import olay, toplama_olu

        env = toplama_olu.envanter(ayar)
        print(json.dumps(env, ensure_ascii=False, indent=1) if a.json else toplama_olu.metin(env))
        if not a.yazma and not ayar.salt_okuma:
            toplama_olu.yaz(ayar, env, olay.simdi())
            _istek_panel_yenile(ayar, a)
    elif a.komut == "toplama-kopyakod":
        import json

        from . import olay, toplama_kopyakod

        env = toplama_kopyakod.envanter(ayar)
        print(json.dumps(env, ensure_ascii=False, indent=1) if a.json else toplama_kopyakod.metin(env))
        if not a.yazma and not ayar.salt_okuma:
            toplama_kopyakod.yaz(ayar, env, olay.simdi())
            _istek_panel_yenile(ayar, a)
    elif a.komut == "toplama-oneri":
        import json

        from . import toplama_oneri

        sonuc = toplama_oneri.oner(ayar)
        print(json.dumps(sonuc, ensure_ascii=False, indent=1) if a.json else toplama_oneri.metin(sonuc))
        if a.madde:
            for kalem, kod in toplama_oneri.maddeler(ayar, a.madde):
                print(f"madde açıldı: {kod} ({kalem})")
        _istek_panel_yenile(ayar, a)
    elif a.komut == "toplama-guvence":
        import json

        from . import toplama_guvence

        sonuc = toplama_guvence.guvence(ayar, hedef=a.hedef, dene=a.dene)
        print(json.dumps(sonuc, ensure_ascii=False, indent=1) if a.json else toplama_guvence.metin(sonuc))
    elif a.komut == "toplama-dogrula":
        import json

        from . import toplama_dogrula

        sonuc = toplama_dogrula.dogrula(ayar)
        print(json.dumps(sonuc, ensure_ascii=False, indent=1) if a.json else toplama_dogrula.metin(sonuc))
        if sonuc["kayip"]:
            return 1
    elif a.komut == "toplama-geri":
        import json

        from . import toplama_geri

        sonuc = toplama_geri.geri(ayar, dene=a.dene)
        print(json.dumps(sonuc, ensure_ascii=False, indent=1) if a.json else toplama_geri.metin(sonuc))
        if sonuc["atlandi"]:
            return 1
    elif a.komut == "toplama-uygula":
        import json

        from . import toplama_uygula

        try:
            sonuc = toplama_uygula.uygula(ayar, onay=a.onay, dugum=a.dugum, dene=a.dene)
        except PermissionError as e:
            print(f"yh: {e}", file=sys.stderr)
            return 2
        print(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str) if a.json else toplama_uygula.metin(sonuc))
        if sonuc["durdu"] or any(x["durum"] in ("geri_alindi", "atlandi") for x in sonuc["adimlar"]):
            return 1
    elif a.komut == "toplama":
        from . import toplama

        print(toplama.karar_yaz(ayar, a.kalem, a.karar, a.soz))
        _istek_panel_yenile(ayar, a)
    elif a.komut == "commit":
        from . import gonder

        if a.eylem == "uygula":
            sec: bool | list[str] = False if a.sahipsiz is None else (a.sahipsiz or True)
            try:
                u = gonder.uygula(ayar, Harita.yukle(ayar), sec)
            finally:  # panel düğmesi bitince eski harita.json'u göstermesin (kısmi commit de olabilir)
                _istek_panel_yenile(ayar, a)
            if u.hata:
                raise YhHata(gonder.uygula_metni(u))
            print(gonder.uygula_metni(u))
        else:
            if a.sahipsiz is not None:
                raise YhHata("--sahipsiz yalnız `yh commit uygula` ile")
            print(gonder.metin(gonder.oner(ayar, Harita.yukle(ayar))))
    elif a.komut == "push":
        from . import ci, push

        if a.eylem == "uygula":
            try:
                print(push.uygula(ayar))
                for kirmizi in ci.uyarilar(ayar):  # yeni run henüz sonuçsuz: önceki kırmızı burada görülür
                    print(f"Uyarı: {kirmizi}")
            finally:
                _istek_panel_yenile(ayar, a)
        else:
            print(push.metin(push.sina(ayar)))
    elif a.komut == "depo":
        from . import depo

        if a.eylem == "ac":
            try:
                print(depo.uygula(ayar, a.ad))
            finally:
                _istek_panel_yenile(ayar, a)
        else:
            print(depo.metin(depo.sina(ayar, a.ad)))
    elif a.komut == "birlestir":
        from . import birlestir

        if a.eylem == "uygula":
            try:
                print(birlestir.uygula(ayar, a.dal))
            finally:
                _istek_panel_yenile(ayar, a)
        else:
            print(birlestir.metin(birlestir.sina(ayar, a.dal)))
    elif a.komut == "dal-bekci":
        import json as _json

        from . import dal_bekci

        if a.eylem == "tara":
            rapor = dal_bekci.tara(ayar)
            print(_json.dumps(rapor, ensure_ascii=False, indent=2) if a.json else dal_bekci.metin_tara(rapor))
        elif a.eylem == "cakisma":
            uy = dal_bekci.cakisma_denetle(ayar, a.dosyalar)
            if a.json:
                print(_json.dumps(uy, ensure_ascii=False, indent=2))
            elif not uy:
                print("Çakışma yok: bu dosyalar birleşmemiş başka yerel dallarda değişmemiş.")
            else:
                for u in uy:
                    print(f"UYARI: {u['dal']} (+{u['onde']} commit) şu dosyaları değiştirmiş: {', '.join(u['dosyalar'])}")
        elif a.eylem == "tasi":
            sonuc = dal_bekci.tasi(ayar, a.dal, hepsi=bool(a.hepsi), test_komut=a.test_komut, uygula=bool(a.uygula))
            print(_json.dumps(sonuc, ensure_ascii=False, indent=2))
        else:
            sonuc = dal_bekci.temizle_agac(ayar, uygula=bool(a.uygula))
            print(_json.dumps(sonuc, ensure_ascii=False, indent=2))
    elif a.komut in ("duraklat", "devam"):
        from . import duraklat

        print((duraklat.duraklat if a.komut == "duraklat" else duraklat.devam)(ayar, a.id))
    elif a.komut == "rapor":
        print(bilgi.rapor_ac(ayar, a.id))
    elif a.komut == "anlik":
        print(beyin.anlik_yaz(ayar, a.ad))
    elif a.komut == "fikir":
        return _fikir(a, ayar, fikir)
    elif a.komut == "faz":
        from . import faz

        if a.eylem == "ayir":
            ts = faz.taslak(Path(a.dosya).read_text(encoding="utf-8"), Path(a.dosya).name)
            if a.cikti:
                Path(a.cikti).write_bytes((ts + "\n").encode("utf-8"))
                print(f"taslak: {a.cikti}")
            else:
                print(ts)
        else:
            oz = faz.uygula(ayar, Path(a.dosya), a.kuru)
            kms = oz["kilometre"]
            print(f"{'kuru: ' if a.kuru else ''}{len(kms)} kilometre, {oz['madde']} madde · {', '.join(kms)}")
    elif a.komut == "arac":
        return _arac_denetle(a, ayar)
    elif a.komut == "makine":
        return _makine_denetle(a, ayar)
    elif a.komut == "uzak":
        return _uzak_kos(a, ayar)
    elif a.komut == "is":
        from . import is_agaci

        print(is_agaci.ac_komutu(ayar.kok, Harita.yukle(ayar).madde(a.kimlik).kod))
    elif a.komut == "dugum":
        import json as _json

        from . import nabiz

        if a.eylem == "nabiz":
            if a.surekli:
                with contextlib.suppress(KeyboardInterrupt):
                    nabiz.surekli(ayar, a.aralik)
                return 0
            olculen = nabiz.yaz(ayar)
            print(_json.dumps(olculen, ensure_ascii=False) if a.json else nabiz.satir(olculen))
        else:
            print(_json.dumps(nabiz.oku(ayar), ensure_ascii=False) if a.json else nabiz.durum_metni(ayar))
    elif a.komut == "doktor":
        import json as _json

        from .eko import saglik as _saglik

        bulgular = _saglik.doktor(ayar)
        bildirildi = False if a.bildirimsiz else _saglik.kritik_bildir(ayar, bulgular)
        if a.json:
            print(_json.dumps(_saglik.doktor_json(bulgular, bildirildi), ensure_ascii=False))
        else:
            print(_saglik.doktor_metni(bulgular) + ("\n  (kritik sorun kanala bildirildi)" if bildirildi else ""))
        return 1 if _saglik.genel_durum(bulgular) == _saglik.KRITIK else 0
    elif a.komut == "yalitim":
        import json as _json

        from . import yalitim

        d = yalitim.yalitim_durumu(ayar)
        d["yalitim_var"] = yalitim.yalitim_var(ayar)
        if a.json:
            print(_json.dumps(d, ensure_ascii=False))
        else:
            print(f"yalıtım: {'kurulu' if d['yalitim_var'] else 'kurulu değil'} · ayar: "
                  f"{'açık' if d['acik'] else 'kapalı ([kos.yalitim] acik = true)'} · düzenek: {d['neden']}")
            print(f"  dosya yazma sınırı: {'var' if d['dosya'] else 'yok'} · süre / bellek / süreç sınırı: "
                  f"{'var' if d['sinir'] else 'yalnız bekçi'} · ağ: {d['ag_neden']}")
    elif a.komut == "hafiza":
        from . import hafiza

        if a.eylem_adi == "ekle":
            print(f"{hafiza.ekle(ayar, a.tahmin, a.kanit)} eklendi ([tahmin], kural sayılmaz)")
        elif a.eylem_adi == "onayla":
            if not a.satir:
                raise YhHata("kullanım: yh hafiza onayla <H-NNNN | not.md:satır>")
            print(hafiza.onayla(ayar, a.satir))
        elif a.eylem_adi == "gecis":
            print(hafiza.geri_al(ayar) if a.geri else hafiza.gecis(ayar))
        else:
            print(hafiza.liste_metni(ayar))
    elif a.komut == "gorevler":
        import json as _json

        from . import gorevler

        veri = gorevler.topla(ayar)
        print(_json.dumps(veri, ensure_ascii=False) if a.json else gorevler.metin(veri))
    elif a.komut == "onay":
        from . import onay

        if a.eylem_adi == "liste":
            print(onay.liste_metni(ayar))
        elif len(a.hedef) != 2:
            raise YhHata("kullanım: yh onay degistir <eylem> <sor|sorma>")
        else:
            print(onay.degistir(ayar, a.hedef[0], a.hedef[1]))
    elif a.komut == "rutin":
        from datetime import datetime as _dt

        from . import rutin

        if a.eylem_adi == "ekle":
            yr = rutin.ekle(ayar, a.ad, a.zaman, a.rutin_komutu, a.istem, a.kanal)
            print(f"rutin eklendi: {yr.ad} · {yr.zaman} · {yr.tur}: {yr.is_} · kanal {yr.kanal}")
        elif a.eylem_adi == "sil":
            print(f"rutin silindi: {a.ad}" if rutin.sil(ayar, a.ad) else f"rutin yok: {a.ad}")
        elif a.eylem_adi == "kos":
            satirlar = rutin.kos(ayar, _dt.fromisoformat(a.simdi) if a.simdi else None)
            print("\n".join(satirlar) if satirlar else "rutin: vakti gelen yok")
        elif a.eylem_adi == "gorev":
            print(rutin.gorev_kur(ayar, a.onay))
        else:
            print(rutin.liste_metni(ayar))
    elif a.komut == "ozet":
        import json as _json

        from . import ozet as _ozet

        if a.eylem_adi == "kur":
            print(_ozet.rutin_kur(ayar, a.kanal))
        else:
            veri_o = _ozet.topla(ayar)
            print(_json.dumps(veri_o, ensure_ascii=False) if a.json else veri_o["metin"])
    elif a.komut == "teshis":
        import json

        from . import teshis

        olcum = teshis.olc(teshis.oku(ayar.durum_dizini), a.gun or None)  # MOT-SRG-21: satır no taşıyan okuyucu
        print(json.dumps(olcum, ensure_ascii=False, indent=1) if a.json else teshis.metin(olcum, konu=" ".join(a.konu)))
    elif a.komut == "sorgula":
        if a.taze:
            from . import sorgu_taze

            if a.eylem == "bulgu":  # MOT-SRG-10b: alt ajan sonucu dosyaya + sorgu kaydına; sohbete özet + yol
                cikti = Path(a.dosya).read_text(encoding="utf-8") if a.dosya else sys.stdin.read()
                print(sorgu_taze.kaydet(ayar, a.taze, cikti))
                return 0
            print(sorgu_taze.istem(ayar, a.taze), end="")
            return 0
        if a.tur:
            return _sorgula_zincir(a, ayar)
        if a.eylem == "kayma":  # MOT-SRG-10c: belge ↔ kod kayma raporu, fark başına belge mi kod mu
            from . import sorgu_kayma

            print(sorgu_kayma.calistir(ayar, Harita.yukle(ayar), a.cevap))
            return 0
        from . import sorgu

        girdi = ""
        if a.eylem == "bulgu":
            girdi = Path(a.dosya).read_text(encoding="utf-8") if a.dosya else sys.stdin.read()
        ikinci = Path(a.ikinci).read_text(encoding="utf-8") if a.ikinci else None
        h = Harita.yukle(ayar)
        print(sorgu.calistir(ayar, h, a.eylem, ajan=a.ajan, girdi=girdi, ikinci=ikinci, cevaplar=a.cevap, tum=a.tum))
    elif a.komut == "durum-satiri":
        from . import kos

        print(kos.durum_satiri(ayar))
    elif a.komut == "serit":  # MOT-BAS-117: `kos plan --serit` kısayolu; hiçbir şey başlatmaz
        from . import serit

        print(serit.calistir(ayar, a.hedef, a.tavan or None))
    elif a.komut == "kos":
        from . import kos

        if a.eylem == "onceki-test":  # MOT-KOS-50b: stash yerine HEAD'i geçici worktree'de dene
            from . import koruma

            tr, metin = koruma.onceki_test(ayar)
            print(("önceden de kırık (HEAD):\n" if tr else "HEAD'de testler geçiyor:\n") + metin)
            return 0
        if a.eylem == "olcum":
            print(kos.olcum_ozeti(ayar))
            return 0
        if a.eylem == "hiz":  # MOT-KOS-75b: ajan sayısı; değer yoksa şu anki durumu yazar
            from . import yuva

            if not a.id:
                n, neden = yuva.genislik_neden(ayar)
                print(f"hız: {yuva.hiz_oku(ayar) or 'ayar dosyasından'} · şu an {n} ajan ({neden})")
                return 0
            try:
                print(yuva.hiz_yaz(ayar, a.id))
            except ValueError as e:
                print(str(e))
                return 2
            return 0
        if a.eylem == "sina":  # MOT-KOS-78b: bu projede ajanlar aynı anda test çalıştırabiliyor mu
            from . import paralel_sinama

            v = paralel_sinama.sina(ayar)
            print(paralel_sinama.metin(v))
            return 0 if v["gecti"] else 1
        if a.eylem == "plan" and a.serit:  # MOT-BAS-111b: kuru dalganın simülasyon kipi; hiçbir şey başlatmaz
            from . import serit

            print(serit.calistir(ayar, a.id, a.tavan or None))
            return 0
        if a.eylem == "plan":
            from . import paralel_plan

            print(paralel_plan.calistir(ayar, a.paralel))
            return 0
        if a.eylem == "sonraki":
            print(
                kos.sonraki(
                    ayar, baslat=not a.baslatma, gozetimsiz=a.gozetimsiz, oturum=a.oturum, grupla=a.grupla, zorla=a.zorla
                )
            )
        elif a.eylem == "limit":
            import time

            for et, v in kos.limit_tazele(ayar, time.time()).items():
                print(et, " · ".join(f"{kos.LIMIT_ADI[k]} %{d['utilization']:.0f}" for k, d in v.items()))
        elif a.eylem == "dur":
            print(kos.dur_iste(ayar, kisi=a.kisi))
        elif a.eylem == "bekci":
            print(kos.bekci(ayar, azami=a.azami))
        elif a.eylem == "uzak":  # kokpit "Laptopta başlat": ekip kipinde o makinede koşu başlatır (K-0323)
            import json as _json

            from . import ekip_kos, ekip_uzak

            if not ekip_kos.rol(ayar.kok):
                raise YhHata("kos uzak yalnız ekip kipinde çalışır (yh ekip kip ana|uye)")
            hedef = a.makine or next(iter(ekip_uzak.esler(ayar.kok, ayar.harita)), "")
            tamam, u_yazi = ekip_uzak.istek_gonder(ayar.kok, hedef, "gece") if hedef else (False, "eş makine yok")
            u_sonuc = {"makine": hedef, "ekip": True, "red": [] if tamam else [u_yazi], "uyari": []}
            u_cikis = 0 if tamam else 1
            print(_json.dumps({**u_sonuc, "cikis": u_cikis, "metin": u_yazi}, ensure_ascii=False) if a.json else u_yazi)
            return u_cikis
        elif a.eylem == "devret":
            print(kos.devret(ayar, azami=a.azami, zorla=a.zorla, kip=a.kip))
            print("\n".join(kos.sonu_bolumleri(kos.sonu_ozeti(ayar))).strip())  # MOT-KOS-48c
        elif a.eylem == "yurut":
            if not a.id or not a.oturum:
                raise YhHata("kos yurut <ID> --oturum <model>")
            print(kos.yurut(ayar, a.id, a.oturum))
        elif a.eylem == "kaydet":
            if not a.id:
                raise YhHata("kos kaydet <ID> [--ozet …]")
            print(kos.kaydet(ayar, a.id, a.ozet))
        elif a.eylem == "sur":
            print(kos.sur(ayar, azami=a.azami, kip=a.kip, tazele=kos.kurulum_tazele, surekli=a.kip == "gece"))  # MOT-KOS-128
            print(kos.rapor_yolu(ayar).read_text(encoding="utf-8"))
        else:
            print(kos.durum_metni(ayar))
    elif a.komut == "hat":
        from . import hat

        if a.eylem == "kur":
            if not a.alan:  # MOT-BAS-62: boş projede plan alanı açılır, tek alan varsa o; kişi kod uydurmaz
                a.alan = hat.varsayilan_alan(ayar)
            ids = hat.kur(ayar, a.alan, dal=a.dal)
            kisa = Harita.yukle(ayar).madde(ids[0]).deger("hat") == "dal"
            print(f"hat kuruldu: {ids[0]} + {len(ids) - 1} aşama" + (" (kısa hat: sonradan gelen dal)" if kisa else ""))
        with hat.secili_hat(ayar, "" if a.eylem == "kur" else a.hat):  # --hat: iki açık hattan biri (MOT-BAS-11)
            if a.eylem == "skill":
                print(hat.skill_tara(ayar, a.sorgu))
            elif a.eylem == "benzer":
                print(hat.benzer(ayar))
            elif a.eylem == "indirme":
                print(_hat_indirme(a, ayar, hat))
            elif a.eylem == "dallar":
                print(_hat_dallar(a, ayar, hat))
            elif a.eylem == "kararlar":
                print(_hat_kararlar(a, ayar, hat))
            elif a.eylem == "planlar":
                print(_hat_planlar(a, ayar))
            elif a.eylem == "maddeler":
                print(_hat_maddeler(a, ayar, hat))
            elif a.eylem == "duzen":
                print(_hat_duzen(a, ayar, hat))
            elif a.eylem == "test":
                print(_hat_test(a, ayar, hat))
            elif a.eylem == "hesap":
                print(_hat_hesap(a, ayar, hat))
            elif a.eylem == "risk":
                print(_hat_risk(a, ayar, hat))
            elif a.eylem == "sorgu":
                print(hat.sorgu_listesi(ayar))
            elif a.eylem == "guvenlik":
                from . import guvenlik

                print(guvenlik.asama_durumu(ayar))
            elif a.eylem == "kapanis":
                print(_hat_kapanis(a, ayar, hat))
            elif a.eylem == "bolum":
                print(hat.bolum(ayar, " ".join(a.alt)))
            else:
                print(hat.durum(ayar))
    else:
        return None
    return 0


def _y4(a: argparse.Namespace, ayar: Ayar) -> int:
    from . import kesif, saglik

    if a.komut == "yapilanlar":
        import json as _json

        from . import yapilanlar

        if a.denetle:
            ihlal = yapilanlar.sade_denetle(ayar, a.tum)
            print("\n".join(ihlal) if ihlal else "sade bölüm temiz")
            return 1 if ihlal else 0
        v = yapilanlar.topla(ayar, a.tum)
        yol = yapilanlar.not_yaz(ayar, v)
        print(_json.dumps(v, ensure_ascii=False, indent=1) if a.json else yapilanlar.ozet(v, yol), end="")
        return 0
    if a.komut == "saglik":
        from . import ci

        uyarilar = saglik.saglik(ayar, a.cift) + ci.uyarilar(ayar)
        print("\n".join(f"- {u}" for u in uyarilar) if uyarilar else "saglik: temiz")
    elif a.komut == "uyarla":
        hedef = Path(a.claude_md) if a.claude_md else None
        if a.uygula:
            print(f"yazıldı: {saglik.uyarla_uygula(ayar, hedef)}")
        else:
            fark, yol = saglik.uyarla(ayar, hedef)
            print(fark or "fark yok")
            print(f"öneri notu: {yol}")
    elif a.komut == "taban":
        try:
            v = kesif.taban(ayar, a.onay, a.yeniden)
        except PermissionError as e:
            raise YhHata(str(e)) from e
        from . import taban

        print(taban.metin(ayar, v))
    elif a.komut == "kaynak":
        print(kaynak_bolumu(ayar, a.id))
    return 0


def kaynak_bolumu(ayar: Ayar, kimlik: str) -> str:
    """`kaynak:: [[belge#bölüm]]` → yalnız o bölümün satırları (≤ 4 KB)."""
    import re

    from . import faktor
    from .katman import belge_dizini

    m = Harita.yukle(ayar).madde(kimlik)
    dizin = belge_dizini(ayar)["dosyalar"]
    parcalar = []
    for v in m.alanlar.get("kaynak", []) or ([m.alan.on_str("kaynak")] if m.alan.on_str("kaynak") else []):
        for bag in re.findall(r"\[\[([^\]]+)\]\]", v):
            ad, _, bolum = bag.split("|")[0].partition("#")
            belge = next((g for g in dizin if Path(g).stem == ad), None)
            if belge is None:
                fb, fd = faktor.bul(ayar, ad, bolum)  # MOT-BAS-40c: faktör planının yalnız o bölümü
                if fd != "yok":
                    if fb is None:
                        parcalar.append(f"[{bag}] planda bölüm yok (yh kaynak bölüm adıyla eşler)")
                        continue
                    uyari = "" if fd == "onayli" else f" · plan onaysız ({fd}): karar değil, taslak"
                    yer = faktor.plan_yolu(ayar, fb.faktor).relative_to(ayar.kok).as_posix()
                    satirlar = faktor.plan_yolu(ayar, fb.faktor).read_text(encoding="utf-8").split("\n")
                    parcalar.append(f"--- {yer}:{fb.bas}-{fb.son}{uyari}\n" + "\n".join(satirlar[fb.bas - 1 : fb.son]))
                    continue
                parcalar.append(f"[{bag}] belge dizininde yok")
                continue
            satirlar = (ayar.kok / belge).read_text(encoding="utf-8").split("\n")
            b = next(
                (x for x in dizin[belge]["bolumler"] if bolum and (x["baslik"].startswith(bolum) or bolum in x["baslik"])), None
            )
            bas, son = (b["bas"], b["son"]) if b else (1, min(len(satirlar), 40))
            parcalar.append(f"--- {belge}:{bas}-{son}\n" + "\n".join(satirlar[bas - 1 : son]))
    metin = "\n".join(parcalar) or f"{m.kod}: kaynak:: yok"
    return metin if len(metin.encode("utf-8")) <= 4096 else metin.encode("utf-8")[:4090].decode("utf-8", errors="ignore") + " …"


def _hat_indirme(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat indirme` (liste) · `indirme ekle "<ad>" --tur --adres` · `kaydet <ID> --yol | --kanit` · `kapat`."""
    alt = list(a.alt)
    if not alt:
        return str(hat.indirme_listesi(ayar))
    eylem, kalan = alt[0], alt[1:]
    if eylem == "ekle" and len(kalan) == 1:
        kod = hat.indirme_ekle(ayar, kalan[0], a.tur, a.adres)
        return f"{kod} eklendi; onay sorusu kişiye ([?], yh sor bekleyen_sorular)"
    if eylem == "kaydet" and len(kalan) == 1:
        return str(hat.indirme_kaydet(ayar, kalan[0], a.yol, a.kanit))
    if eylem == "kapat" and not kalan:
        return str(hat.indirme_kapat(ayar))
    raise YhHata('hat indirme [ekle "<ad>" --tur … --adres … | kaydet <ID> --yol … | kapat]')


def _hat_dallar(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat dallar` (liste) · `dallar ekle --sablon | "<ad>" --kod KAT-ALAN` · `dallar sor` · `dallar uygula` (MOT-BAS-1e)."""
    alt = list(a.alt)
    if not alt:
        return str(hat.dal_listesi_metni(ayar))
    eylem, kalan = alt[0], alt[1:]
    if eylem == "ekle" and a.sablon and not kalan:
        kodlar = hat.dal_sablondan(ayar)
        return f"{len(kodlar)} şablon önerisi eklendi: {', '.join(kodlar) or '-'}\n" + str(hat.dal_listesi_metni(ayar))
    if eylem == "ekle" and len(kalan) == 1:
        return f"{hat.dal_ekle(ayar, kalan[0], a.kod, a.amac, a.kategori_ad)} eklendi (yh hat dallar)"
    if eylem == "sor" and not kalan:
        return str(hat.dal_sor(ayar))
    if eylem == "uygula" and not kalan:
        return str(hat.dal_uygula(ayar))
    raise YhHata('hat dallar [ekle --sablon | ekle "<ad>" --kod KAT-ALAN [--amac …] [--kategori-ad …] | sor | uygula]')


def _hat_planlar(a: argparse.Namespace, ayar: Ayar) -> str:
    """`yh hat planlar` (liste) · `ekle <faktör> | ekle --sablon` · `taslak [<faktör>]` · `gec <faktör> --neden` · `sor` ·
    `uygula` (F-0031, MOT-BAS-40b)."""
    from . import hat_plan

    alt = list(a.alt)
    if not alt:
        return hat_plan.liste(ayar)
    eylem, kalan = alt[0], alt[1:]
    if eylem == "ekle" and a.sablon and not kalan:
        kodlar = hat_plan.ekle_sablondan(ayar)
        return f"{len(kodlar)} faktör eklendi: {', '.join(kodlar) or '-'}\n" + hat_plan.liste(ayar)
    if eylem == "ekle" and len(kalan) == 1:
        return f"{hat_plan.ekle_faktor(ayar, kalan[0])} eklendi (yh hat planlar taslak {kalan[0]})"
    if eylem == "taslak" and len(kalan) <= 1:
        return hat_plan.taslak(ayar, kalan[0] if kalan else "")
    if eylem == "yarim" and len(kalan) <= 1:  # MOT-BAS-41a: yarım proje bulguları taslağa
        from . import faktor_yarim

        return faktor_yarim.calistir(ayar, kalan[0] if kalan else "")
    if eylem == "gec" and len(kalan) == 1:
        return hat_plan.gec(ayar, kalan[0], a.neden)
    if eylem == "sor" and not kalan:
        return hat_plan.sor(ayar)
    if eylem == "uygula" and not kalan:
        return hat_plan.uygula(ayar)
    raise YhHata(
        "hat planlar [ekle <faktör> | ekle --sablon | taslak [<faktör>] | yarim [<faktör>] | gec <faktör> --neden …"
        " | sor | uygula]"
    )


def _hat_kararlar(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat kararlar` (liste) · `ekle <konu> --soru --secenek… --oneri [--gerekce]` · `gec <konu> --neden` · `kapat` ·
    `istem` (brandkit yoksa amaçtan 3 tasarım yönü istemi) · `yon --secenek ×3` (yönler tek soruda, MOT-BAS-43a) ·
    `brandkit --renk rol=#hex…` (seçilen yön → tokens.json + theme.css + BRAND.md, MOT-BAS-43b) ·
    `devir` (kurulu tasarım skill'ine istem) · `dogrula [--yol]` (devredilen çıktıyı yh denetler, MOT-BAS-43d) ·
    `bagla <ID>…` (maddelere `brandkit:: <sürüm>`, MOT-BAS-44a) · `iz [--yol]` (yapay görünüm izleri, MOT-BAS-72b)."""
    alt = list(a.alt)
    if not alt:
        return str(hat.kararlar_listesi(ayar))
    eylem, kalan = alt[0], alt[1:]
    if eylem == "ekle" and len(kalan) == 1:
        return str(hat.karar_ekle(ayar, kalan[0], a.soru, a.secenek, a.oneri, a.gerekce))
    if eylem == "gec" and len(kalan) == 1:
        return str(hat.karar_gec(ayar, kalan[0], a.neden))
    if eylem == "kapat" and not kalan:
        return str(hat.karar_kapat(ayar))
    if eylem == "istem" and not kalan:
        return str(hat.tasarim_istemi(ayar))
    if eylem == "yon" and not kalan:
        return str(hat.yon_sec(ayar, a.secenek, a.oneri, a.gerekce))
    if eylem == "brandkit" and not kalan:
        from . import brandkit

        renk, yazi, olcu = (brandkit.anahtar_deger(x, ad) for x, ad in ((a.renk, "renk"), (a.yazi, "yazi"), (a.olcu, "olcu")))
        return brandkit.uret(ayar, a.oneri, renk, yazi, olcu, a.yol)
    if eylem == "bagla":
        from . import brandkit_surum

        return brandkit_surum.bagla(ayar, kalan)
    if eylem == "iz" and not kalan:  # MOT-BAS-72b: yapay görünüm izleri, dosya:satır + derece (F-0039)
        from . import arayuz_iz

        hedef = Path(a.yol) if a.yol else ayar.kok
        hedef = hedef if hedef.is_absolute() else ayar.kok / hedef
        if not hedef.exists():
            raise YhHata(f"hat kararlar iz: yol yok: {hedef}")
        bulgular = arayuz_iz.tara(hedef)  # MOT-BAS-72d: düzeltme kurulu tasarım skill'ine devredilir, kişi onayıyla
        return arayuz_iz.rapor(hedef, bulgular, arayuz_iz.devir_satirlari(ayar, bulgular))
    if eylem in ("devir", "dogrula") and not kalan:
        from . import brandkit_devir

        return brandkit_devir.devir_istemi(ayar, hedef=a.yol) if eylem == "devir" else brandkit_devir.dogrula(ayar, a.yol)
    raise YhHata(
        "hat kararlar [ekle <konu> --soru … --secenek … --oneri … | gec <konu> --neden … | kapat | istem"
        " | yon --secenek ×3 [--oneri] [--gerekce] | brandkit --renk ana=#hex … [--yazi] [--olcu] [--oneri <yön>] [--yol]"
        " | devir [--yol] | dogrula [--yol] | iz [--yol] | bagla <ID>…]"
    )


def _hat_maddeler(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat maddeler` (liste) · `ac [--kod KAT-ALAN,…]` · `sor` · `kapat [--acma]` (MOT-BAS-1g)."""
    alt = list(a.alt)
    if not alt:
        return str(hat.maddeler_listesi(ayar))
    if alt == ["ac"]:
        kodlar = hat.maddeler_ac(ayar, a.kod)
        return f"{len(kodlar)} dal sıraya girdi: {', '.join(kodlar) or '-'}\n" + str(hat.maddeler_listesi(ayar))
    if alt == ["sor"]:
        return str(hat.maddeler_sor(ayar))
    if alt == ["kapat"]:
        return str(hat.maddeler_kapat(ayar, ac=not a.acma))
    raise YhHata("hat maddeler [ac [--kod KAT-ALAN,…] | sor | kapat [--acma]]")


def _hat_duzen(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat duzen` (liste) · `duzen ekle --sablon | "<yol>" --amac …` · `taslak` · `sor` · `uygula` (MOT-BAS-1h)."""
    eylem, *kalan = a.alt or [""]
    if not eylem:
        return str(hat.duzen_listesi(ayar))
    if eylem == "ekle" and a.sablon:
        kodlar = hat.duzen_sablondan(ayar)
        return f"{len(kodlar)} şablon klasörü eklendi: {', '.join(kodlar) or '-'}\n" + str(hat.duzen_listesi(ayar))
    if eylem == "ekle" and kalan:
        return f"{hat.duzen_ekle(ayar, kalan[0], a.amac)} eklendi (yh hat duzen)"
    if eylem == "taslak":
        return str(hat.duzen_taslak(ayar))
    if eylem == "sor":
        return str(hat.duzen_sor(ayar))
    if eylem == "uygula":
        return str(hat.duzen_uygula(ayar))
    raise YhHata('hat duzen [ekle --sablon | ekle "<yol>" [--amac …] | taslak | sor | uygula]')


def _hat_test(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat test` (liste) · `test ekle --sablon | <ad> --komut "…"` · `tanim "<madde>; …"` · `sor [--alan]` · `uygula`
    (MOT-BAS-1l)."""
    eylem, *kalan = a.alt or [""]
    if not eylem:
        return str(hat.test_listesi(ayar))
    if eylem == "ekle" and a.sablon:
        kodlar = hat.test_sablondan(ayar)
        return f"{len(kodlar)} komut önerisi eklendi: {', '.join(kodlar) or '-'}\n" + str(hat.test_listesi(ayar))
    if eylem == "ekle" and kalan:
        return f"{hat.test_ekle(ayar, kalan[0], a.test_komut)} eklendi (yh hat test)"
    if eylem == "tanim" and kalan:
        return str(hat.test_tanim(ayar, kalan[0]))
    if eylem == "sor":
        return str(hat.test_sor(ayar, a.alan))
    if eylem == "uygula":
        return str(hat.test_uygula(ayar))
    raise YhHata('hat test [ekle --sablon | ekle <ad> --komut "…" | tanim "<madde>; <madde>" | sor [--alan KAT-ALAN] | uygula]')


def _fikir(a: argparse.Namespace, ayar: Ayar, fikir: Any) -> int:
    e = a.eylem
    if e == "arastir":
        print(f"{fikir.arastir(ayar, a.hedef).id}: arastiriliyor")
    elif e == "baslat":
        from . import surucu

        print(json.dumps(surucu.baslat(ayar, a.hedef, a.ajan, soru_turu=a.soru_turu), ensure_ascii=False))
    elif e == "surdur":
        from . import surucu

        print(json.dumps(surucu.surdur(ayar, a.hedef), ensure_ascii=False))
    elif e == "dogrula":
        r = fikir.dogrula(ayar, a.hedef, ag=a.ag)
        print(f"{r['fikir']}: {r['durum']}" + (" · ağdan doğrulanmadı" if r["dogrulanmadi"] else ""))
        for x in r["eksik"]:
            print(f"  eksik: {x}")
        for x in r["uyari"]:
            print(f"  uyarı: {x}")
        return 0 if r["durum"] == "kanitli" else 1
    elif e == "yerlestir":
        r = fikir.yerlestir(ayar, a.hedef, a.alan, a.yapisal)
        if r["karar"] == "SOR":
            print(f"{r['fikir']}: kişiye öneri · adaylar: " + ", ".join(f"{k} ({p})" for p, k in r["adaylar"]))
        else:
            if r.get("alan_acildi"):
                print(f"alan açıldı: {r['alan_acildi']} (kartta vardı, haritada yoktu; ad ve kilometre kart adından)")
            print(f"Eklenen {r['fikir']} → {', '.join(r['maddeler'])} ({r['alan']})")
            print(f"sıra: {r['siralanan']} madde düzenlendi")
            if s := r.get("sira"):  # MOT-BAS-110c
                print(
                    f"sıra bağı: kardeş {s['kardeş']}, açık {s['açık']}"
                    + (f", atlanan {s['atlanan']} (döngü / soy)" if s.get("atlanan") else "")
                )
            for satir in _kapi_satirlari(r["denetim"]):  # MOT-DZN-4a
                print(satir)
            for kod, ip in r.get("dosya_ipucu", {}).items():
                print(f"  {kod}: {ip}")
            for g in r.get("genislik", []):  # MOT-BAS-112a
                print(f"  {g}")
    elif e == "reddet":
        print(f"reddedildi · karar {fikir.reddet(ayar, a.hedef, a.neden)}")
    elif e == "havuz":
        fikir.havuza(ayar, a.hedef)
        print(f"{a.hedef}: havuz")
    elif e == "oncelik":
        print(f"{fikir.oncelik_yaz(ayar, a.hedef, a.oncelik).id}: öncelik {a.oncelik}")
    elif e == "liste":
        for k in fikir.kartlar(ayar):
            print(f"{k.yol.stem} · {k.durum}")
    else:
        baslik = " ".join(x for x in (e, a.hedef) if x)
        if a.motor:  # MOT-PRJ-2d: hedef motorun haritasına; kurulu değilse yazılmaz, /yh-kur önerilir
            from . import proje
            from .ayar import yukle

            d = proje.coz(ayar, a.motor)
            if d["durum"] != "bulundu":
                print(proje.coz_satir(d))
                return 1
            ek = {"amac": a.amac, "boyut": a.boyut, "kaynak": a.kaynak, "oncelik": a.oncelik}
            k = fikir.motor_fikir_ac(ayar, yukle(Path(d["kok"])), baslik, **ek)
            print(f"{d['motor']} · {k.id}: {k.yol}")
            return 0
        onceki = [k for k in fikir.kartlar(ayar) if k.durum == "reddedildi" and benzerlik(baslik, k.yol.stem) >= 0.5]
        k = fikir.ac(ayar, baslik, a.amac, a.boyut, a.kaynak, a.oncelik)
        print(f"{k.id}: {k.yol}")
        for o in onceki:
            print(f"  daha önce reddedildi: {o.yol.stem} (karar {o.on.get('karar', '?')})")
    return 0


def _kanca(a: argparse.Namespace) -> int:
    from . import kanca

    return kanca.main([a.olay])


def _kur_vsix(a: argparse.Namespace) -> int:
    from . import vsix

    ayar = _ayar(a)
    if a.vsix_kaldir:
        print(vsix.kaldir(vsix.KAYNAK, a.onay))
        return 0
    yol = vsix.uret(ayar.durum_dizini / "vsix")
    print(f"vsix: {yol}")
    print(vsix.kur(yol, a.onay))
    return 0


def _kur(a: argparse.Namespace) -> int:
    if a.vsix or a.vsix_kaldir:
        return _kur_vsix(a)
    if a.tespit:
        import json as _json

        from . import oto_kur

        sonuc = oto_kur.tespit(Path(a.yol))
        print(_json.dumps(sonuc, ensure_ascii=False) if a.json else oto_kur.tespit_metni(sonuc))
        return 0
    if a.otomatik:
        import json as _json

        from . import oto_kur

        sonuc = oto_kur.otomatik_kur(Path(a.yol), amac=a.amac, ad=a.ad, sablon=a.sablon, onay=a.onay)
        print(_json.dumps(sonuc, ensure_ascii=False) if a.json else oto_kur.otomatik_kur_metni(sonuc))
        return 0
    if not a.kesif:
        raise YhHata("yh kur: --kesif, --tespit veya --otomatik ver")
    if a.yarim:
        from . import bak

        print(bak.bak(Path(a.yol)))
        return 0
    from . import kesif

    print(kesif.kesif(Path(a.yol)))
    return 0


def _init(a: argparse.Namespace) -> int:
    olusan = kurulum.init(Path(a.kok or "."), a.ad, a.kod, a.sablon, a.kasa, a.harita)
    print(f"init: {len(olusan)} yeni" + "".join(f"\n  {p}" for p in olusan))
    from . import kur_git

    with contextlib.suppress(YhHata, OSError):  # MOT-BAS-36c: kurulum sonrası özet bir kez; kurulumu bozmaz
        if st := kur_git.sonu_ozeti_bir_kez(yukle(Path(a.kok or ".")), "kurulum"):
            print("\n".join(st))
    return 0


def _goc(a: argparse.Namespace) -> int:
    from .ayar import kok_bul
    from .goc import goc

    kok = Path(a.kok) if a.kok else kok_bul(Path.cwd())
    eski, yeni, yazildi = goc(kok, a.uygula)
    if eski == yeni:
        print(f"goc: biçim {yeni}, güncel")
    elif yazildi:
        print(f"goc: biçim {eski} -> {yeni} yazıldı")
    else:
        print(f"goc: biçim {eski} -> {yeni} gerekiyor (yazmak için: yh goc --uygula)")
    return 0


def _gizlilik(a: argparse.Namespace) -> int:
    from . import gizlilik

    if getattr(a, "liste", False):  # bekçi boş listeyle "geçti" saymasın: eksik yapılandırma ayrı denetlenir
        d = gizlilik.liste_durumu(Path(a.kok or ".").resolve())
        if d["eksik"]:
            print("gizlilik listesi: YOK — öteki proje adı bekçisi bu makinede denetim yapmaz"
                  " (~/.yolharitasi/gizlilik.txt, satır başına bir ad)")
            return 1
        print(f"gizlilik listesi: {d['ad']} ad · {', '.join(map(str, d['dosyalar'])) or 'yer imleri'}")
        return 0
    bulgular = gizlilik.denetle(Path(a.kok or "."))
    for g in bulgular[:60]:
        print(f"- {g.metin()}")
    print(f"gizlilik: {'0 bulgu' if not bulgular else str(len(bulgular)) + ' bulgu'}")
    return 0 if not bulgular else 1


# Komut → işlev eşlemesi, 1. kat (MOT-VRM-9d): bu komutlar proje ayarı yüklenmeden, kuyruğa girmeden çalışır.
# Öteki komutlar ayarla `_calistir` (oradan `_y4` / `_y2` / hat / fikir) dalına gider; tam eşleme
# tests/test_cli_esleme.py'de denetlenir.
def _kutu(a: argparse.Namespace) -> int:
    """`yh kutu [--json]`: ortak kutudaki bekleyen sorular, proje gerekmez (MOT-KOS-97b). Önce her projenin bayat
    kaydı (maddesi artık soru beklemiyor) kapanır; proje yüklenemezse kaydı olduğu gibi kalır."""
    from . import kutu, suzgec
    from .ayar import yukle

    for kok in {str(k.get("kok", "")) for k in kutu.bekleyenler()} - {""}:
        try:
            suzgec.kutu_bayat_kapat(yukle(Path(kok)))
        except (OSError, YhHata):
            continue
    print(kutu.komut(a.json))
    return 0


AYARSIZ_KOMUTLAR: dict[str, Callable[[argparse.Namespace], int]] = {
    "kanca": _kanca,
    "kur": _kur,
    "init": _init,
    "goc": _goc,
    "gizlilik": _gizlilik,
    "kutu": _kutu,
}


def _kurulmamis_kok(a: argparse.Namespace) -> Path | None:
    """`.yolharitasi.toml` bulunamıyorsa bakılacak klasör; kuruluysa None (MOT-BAS-67)."""
    ortam = os.environ.get("YH_KOK")
    kok = Path(a.kok) if a.kok else Path(ortam) if ortam else Path.cwd()
    try:
        kok_bul(kok)
    except YhHata:
        return kok
    return None


def _yarim_hepsi_kurulmamis(kok: Path) -> int:
    """Kurulmamış projede `yh yarim --hepsi`: tek satır hata yerine keşif + `yh init` komutu (MOT-BAS-67)."""
    from . import bak

    print(f"{kok}: yol haritası kurulmamış (.yolharitasi.toml yok). Önce keşif (projeye yazılmaz):")
    print()
    print(bak.bak(kok))
    print()
    print(f'Sıradaki adım: kurulum. Şablon önerisi yukarıda; komut: yh --kok "{kok}" init --sablon <öneri>')
    print("Kurulumu kişi onaylar; `yh init` proje klasörüne dosya yazar.")
    return 1


def _ajan(a: argparse.Namespace) -> int:
    """`yh ajan yokla|durum|rota [--json]`: Varez + YH ortak AI ajan çekirdeği (`yh_ajan`)."""
    from dataclasses import asdict

    from yh_ajan import AjanIstegi, KotaDefteri, YonlendirmePolitikasi, rotala, yokla_hepsi

    ham: dict[str, Any] = {}
    try:
        ham = _ayar(a).ham
    except YhHata:
        ham = {}
    pol = YonlendirmePolitikasi.ayardan(ham)
    kd = KotaDefteri()

    if a.eylem == "yokla":
        y = yokla_hepsi(pol)
        if a.json:
            print(json.dumps({k: asdict(v) for k, v in y.items()}, ensure_ascii=False, indent=2))
            return 0
        for ad, d in y.items():
            dur = "HAZIR" if d.hazir else ("KURULU (kapalı/erişilemiyor)" if d.kurulu else "YOK")
            ek = f" · {d.surum}" if d.surum else (f" · {d.neden}" if d.neden else "")
            print(f"{ad:15} {dur}{ek} · {d.yol}")
        return 0

    if a.eylem == "durum":
        veri = {
            "motor": pol.motor,
            "motor_sirasi": list(pol.motor_sirasi),
            "butce": kd.butce_durumu(aylik_tavan_usd=pol.butce_aylik_usd, fren_usd=pol.butce_fren_usd),
            "kota": kd.durum_oku(),
        }
        if a.json:
            print(json.dumps(veri, ensure_ascii=False, indent=2))
            return 0
        b = veri["butce"]
        print(f"motor: {pol.motor} · sıra: {' → '.join(pol.motor_sirasi)}")
        print(f"bütçe ({b['ay']}): ${b['harcanan_usd']:.2f} / ${b['tavan_usd']:.2f} (fren: ${b['fren_usd']:.2f})")
        return 0

    istek = AjanIstegi(
        istem="",
        calisma_dizini=Path.cwd(),
        motor=a.motor,
        boyut=a.boyut,
        gizlilik=a.gizlilik,
    )
    karar = rotala(istek, pol, kd)
    veri = {
        "secilen": asdict(karar.secilen) if karar.secilen else None,
        "yedekler": [asdict(x) for x in karar.yedekler],
        "neden": karar.neden,
        "red_kodu": karar.red_kodu,
    }
    if a.json:
        print(json.dumps(veri, ensure_ascii=False, indent=2))
        return 0
    print(karar.neden)
    return 0


def _surum(a: argparse.Namespace) -> int:
    """`yh surum [--json]`: sürüm katmanları, proje gerekmez (EKL-KUR-7a / 7b)."""
    from . import surum

    print(surum.komut(a.json))
    return 0


def _guncelle(a: argparse.Namespace) -> int:
    """`yh guncelle`: tek komutla güncelleme, proje gerekmez (EKL-KUR-8a)."""
    from . import surum

    metin, kod = surum.guncelle_komutu()
    print(metin)
    return kod


def _ayristir(argv: list[str]) -> argparse.Namespace:
    """Komut satırını ayrıştırır; Python 3.11 farkını `_Ayristirici` kapatır."""
    return _ayristirici().parse_args(argv)


DURUM_SEMA = 1  # `yh sor durum --json` biçimi; alan silinir ya da anlamı değişirse artar
PROJELER_SEMA = 1  # `yh sor projeler --json` biçimi; aynı kural


def _durum_verisi(a: argparse.Namespace) -> dict[str, Any]:
    if a.metin != ["durum"] or a.kisiye:
        raise YhHata("--json yalnız: yh sor durum --json | yh sor projeler --json")
    ayar = _ayar(a)
    h = Harita.yukle(ayar)

    def ozet(m: Madde) -> dict[str, str]:
        return {"id": m.id, "kod": m.kod, "baslik": m.baslik, "yol": h.yol_adi(m)}

    s = gorunum.sayilar(h)
    sirada = imlec(h)
    return {
        "sozlesme": sozlesme.SURUM,
        "sema": DURUM_SEMA,
        "var": True,
        "uretildi": olay.simdi(),
        "proje": ayar.ad,
        "yuzde": 100 * s["biten"] // s["toplam"] if s["toplam"] else 0,
        "sayilar": s,
        "yapilan": [ozet(m) for m in h.maddeler.values() if m.kutu == "/" and m.yaprak],
        "siradaki": ozet(sirada) if sirada else None,
        "sorular": [{**ozet(m), "soru": m.deger("soru") or ""} for m in h.maddeler.values() if m.kutu == "?"],
        "sorunlar": [
            {"id": x.id, "tur": x.tur, "baslik": x.baslik, "madde": x.madde}
            for x in h.sorunlar.values()
            if x.durum == "acik"
        ],
    }


def _dogrulama_metni(v: dict[str, Any]) -> str:
    satirlar = [f"{v['sorun']} · {v['baslik']} · {'kapandı' if v['kapali'] else 'açık'}"]
    for p in v["projeler"]:
        satirlar.append(f"- {p['proje']}: {p['durum']}" + (f" · {p['ayrinti']}" if p["ayrinti"] else ""))
        if "komut" in p:
            satirlar.append(f"  görev aç: {p['komut']}")
    if not v["kapali"]:
        satirlar.append(
            f"kapatmak için: yh eko dogrula {v['sorun']} kapat"
            if v["kapanabilir"]
            else "kapanamaz: etkilenen her proje doğrulanmalı"
        )
    return "\n".join(satirlar)


def _projeler_verisi(a: argparse.Namespace) -> dict[str, Any]:
    from dataclasses import asdict

    from .eko import katalog

    # günlüksüz okuma (EKO-VRZ-5a): `katalog.projeler` varsayılan olarak bozuk kayıtta olay günlüğüne yazar
    kat = katalog.projeler(_ayar(a).harita / "eko", gunluk=False)
    return {
        "sozlesme": sozlesme.SURUM,
        "sema": PROJELER_SEMA,
        "var": True,
        "uretildi": olay.simdi(),
        "projeler": [asdict(p) for p in kat.projeler],
        "hatalar": list(kat.hatalar),
    }


def _durum_json(a: argparse.Namespace) -> int:
    """Varez salt okuma aracı (EKO-VRZ-7a / 5a): hiçbir şey yazmaz; hata da aynı biçimde JSON döner."""
    projeler = a.metin == ["projeler"] and not a.kisiye
    try:
        veri, kod = (_projeler_verisi if projeler else _durum_verisi)(a), 0
    except (YhHata, OSError, ValueError) as e:
        veri, kod = {"sozlesme": sozlesme.SURUM, "sema": PROJELER_SEMA if projeler else DURUM_SEMA, "var": False,
                     "neden": str(e)}, 2
    print(json.dumps(veri, ensure_ascii=False))
    return kod


def calistir(argv: list[str]) -> int:
    a = _ayristir(argv)
    if a.komut == "sor" and a.json:  # kuyruk, ağ yayımı ve günlük arşivi yok: salt okur
        return _durum_json(a)
    if (ayarsiz := AYARSIZ_KOMUTLAR.get(a.komut)) is not None:
        return ayarsiz(a)
    if a.komut == "surum":
        return _surum(a)
    if a.komut == "ajan":
        return _ajan(a)
    if a.komut == "guncelle":
        return _guncelle(a)
    if a.komut == "yarim" and a.hepsi and (kurulmamis := _kurulmamis_kok(a)) is not None:
        return _yarim_hepsi_kurulmamis(kurulmamis)
    ayar = _ayar(a)
    from . import kuyruk

    if a.komut == "fikir" and a.eylem == "surdur" and kuyruk.surucu_canli(ayar):  # MOT-BAS-146
        print(json.dumps(kuyruk.fikir_durumu(ayar, a.hedef), ensure_ascii=False))
        return 0
    if a.komut in kuyruk.YAZAN_KOMUTLAR and kuyruk.kuyruga_girer(argv) and kuyruk.surucu_canli(ayar):
        kuyruk.ekle(ayar, argv)
        print("kuyruğa alındı, sürücü bitince uygulanır (yh kos durum)")
        return 0
    kod = _calistir(a, ayar)
    _sonrasi(a, ayar)
    return kod


def _sonrasi(a: argparse.Namespace, ayar: Ayar) -> None:
    """Komut bittikten sonra: zincir bitiş kartı ve ağ yayımı (davranış MOT-VRM-9d öncesiyle aynı)."""
    # yarim göster kipi haritaya yazmaz
    salt = a.komut == "yarim" and not (a.uygula or a.sor or a.onay or a.tur or a.eylem == "tur" or a.hepsi)
    bitissiz = a.komut == "yarim" and (a.eylem == "bitis" or a.hepsi)  # --hepsi kartı kendi çıktısında verir
    if a.komut in ("yarim", "sorgula", "arac", "cevap") and not salt and not bitissiz:
        _bitis_bak(ayar)  # zincir bu komutla bittiyse bitiş kartı (MOT-BAS-26f)
    salt = salt or (a.komut == "devir" and a.yazma)  # devir --yazma dosya yazmaz
    for u in ag.yay(ayar, a.komut, salt=salt):
        print(u, file=sys.stderr)
    if a.komut in ("bitti", "iptal") and not salt:
        from . import kmkapi

        for km in kmkapi.bekleyenler(ayar):  # MOT-AG-2a: son madde kapandı, bitti tanımı sınanmayı bekliyor
            print(f"kilometre {km} sınama bekliyor: yh kilometre dogrula {km}")
    olay.arsivle_gerekirse(ayar.durum_dizini)  # günlük eşiği aştıysa arşive taşır (MOT-VRM-13)


class _Ikiz:
    """stdout'a yazar, aynı anda biriktirir (zincir kaydı çıktısı için)."""

    def __init__(self, asil: Any) -> None:
        self.asil = asil
        self.parca: list[str] = []

    def write(self, s: str) -> int:
        self.parca.append(s)
        return int(self.asil.write(s))

    def flush(self) -> None:
        self.asil.flush()


def _yarim_kayitli(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh yarim` çalışır; yazan kipte adım girdi / çıktı / özetiyle `_durum/yarim.json`a işlenir (MOT-BAS-26a)."""
    import contextlib

    from . import onaytur, zincir

    eylem = a.eylem
    if a.derinlik and not a.hepsi:
        raise YhHata("--derinlik yalnız yh yarim --hepsi ile")
    if a.hepsi:
        if eylem:
            raise YhHata("yh yarim --hepsi eylemsiz çalışır (adımları kendisi sırayla koşar)")
        return _yarim_hepsi(ayar, a.derinlik or "")
    if not eylem:
        raise YhHata("yh yarim <eylem> ya da yh yarim --hepsi")
    if eylem == "bitis":
        return _yarim_bitis(ayar)
    a.komut = "yarim_"
    ikiz = _Ikiz(sys.stdout)
    # --tur (MOT-BAS-26c): kişi soruları maddeye düşmez, tek onay turuna ertelenir; kişisiz adımlar sürer
    toplama = onaytur.toplama(eylem) if a.tur and eylem in onaytur.KONU_ADI else contextlib.nullcontext()
    try:
        with contextlib.redirect_stdout(ikiz), toplama as top:
            kod = _calistir(a, ayar)
    finally:
        a.komut = "yarim"
    ertelendi = bool(top is not None and top.ertelenen)
    if ertelendi and a.dugum:
        n = onaytur.isaretle(ayar, a.dugum)
        print(f"onay turu: {n} konu kişi onayı bekliyor; kod kapısı kapalı, kişisiz adımlar sürer (yh yarim tur)")
    adim = zincir.ESLEME.get(eylem)
    # MOT-BAS-28: hatta bayraksız yazılan adım (mimari / backend / yapı) düz çalışınca da kaydolur; hata çıktısı kaydolmaz
    if adim and (a.uygula or a.sor or a.onay or a.tur or (kod == 0 and zincir.duz_adim(eylem))):
        cikti = "".join(ikiz.parca)
        girdi = f"yarim {eylem} dugum={a.dugum or '-'}" + (" uygula" if a.uygula else "") + (" sor" if a.sor else "")
        girdi += " tur" if a.tur else ""
        for b in zincir.kaydet(ayar, adim, girdi, cikti, bekliyor=ertelendi):
            print(f"zincir: {b} bayat, yeniden sıraya girdi", file=sys.stderr)
    return kod


def _yarim_hepsi(ayar: Ayar, derinlik: str = "") -> int:
    """`yh yarim --hepsi` (MOT-BAS-46): hattın adımları sırayla, her biri kendi komutuyla; takılınca adım ve neden."""
    from . import bitis, yarim_hepsi

    s = yarim_hepsi.yurut(ayar, lambda arg: calistir(["--kok", str(ayar.kok), *arg]), derinlik)
    print(yarim_hepsi.metin(s, bitis.kart(ayar, yaz=False) if s.takilan is None else None))
    return 0 if s.takilan is None else 1


def _yarim_bitis(ayar: Ayar) -> int:
    """`yh yarim bitis` (MOT-BAS-26f): zincir bittiyse bitiş kartını yazar ve gösterir; bitmediyse engeli söyler."""
    from . import bitis, zincir

    metin = bitis.kart(ayar)
    if metin is None:
        print(f"zincir bitmedi: {bitis.engel(zincir.oku(ayar))}")
        return 1
    print(metin)
    return 0


def _bitis_bak(ayar: Ayar) -> None:
    """Zincir adımı yazan komuttan sonra: zincir bu komutla bittiyse bitiş kartı bir kez kendiliğinden çıkar."""
    from . import bitis

    if metin := bitis.kendiliginden(ayar):
        print(metin)


def _makine_denetle(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh makine denetle <ad>` (MOT-KOS-102c): uzak makinede SSH, git, Python, Node, claude, yh denetimi; salt okur."""
    from . import makine

    tum = makine.oku(makine.dosya_yolu())
    m = tum.get(a.ad)
    if m is None:
        var = f" (var: {', '.join(tum)})" if tum else ""
        raise YhHata(f"makine `{a.ad}` {makine.DOSYA_ADI} dosyasında tanımlı değil{var}")
    if a.eylem == "kur":
        if not a.onay:
            print(f"makine {m.ad} kurulumu şunları yapar:")
            for x in makine.kur_plani(m):
                print(f"  - {x}")
            print("onaylıyorsan aynı komutu `--onay` ile çalıştır (tekrar çalıştırmak zarar vermez).")
            return 0
        adimlar = makine.kur(m, ayar.kok)
        print(makine.kur_raporu(m, adimlar))
        return 0 if not any(x.durum in ("hata", "kisiye") for x in adimlar) else 1
    if a.eylem == "gorev-kur":
        from . import uzak

        if not a.onay:
            print(f"makine {m.ad}: `{uzak.GOREV_ADI}` görevi bir kez kaydedilir (kişi oturumunda, sınırlı yetkiyle koşar):")
            print(f"  - {uzak.gorev_eylemi(m)}")
            print("onaylıyorsan aynı komutu `--onay` ile çalıştır.")
            return 0
        print(uzak.gorev_kur(m, onay=True))
        return 0
    b = makine.denetle(m)
    print(makine.rapor(m, b))
    return 0 if all(x.tamam for x in b) else 1


def _uzak_kos(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh uzak <makine> -- <komut>` (MOT-KOS-103a): dal uzağa, ayrı çalışma ağacında koşu, özet + çıkış kodu."""
    from . import makine, uzak

    tum = makine.oku(makine.dosya_yolu())
    m = tum.get(a.makine)
    if m is None:
        var = f" (var: {', '.join(tum)})" if tum else ""
        raise YhHata(f"makine `{a.makine}` {makine.DOSYA_ADI} dosyasında tanımlı değil{var}")
    parcalar = list(a.uzak_komut)
    if parcalar and parcalar[0] == "--":
        parcalar = parcalar[1:]
    s = uzak.calistir(m, ayar.kok, " ".join(parcalar), ad=a.ad or None, zaman=a.sure, izin=a.gizli_izin)
    print(uzak.rapor(m, s))
    return 0 if s.tamam else 1


def _arac_denetle(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh arac denetle [--tur]` (MOT-BAS-26e): öneriler yazılmaz, kapatma önerisi kişi onayına (tek onay turu) ertelenir."""
    from . import arac, onaytur, yarim, zincir

    if not a.tur:
        print(arac.metin(arac.tara(ayar)) or "araç denetimi: öneri yok")
        return 0
    dugum = a.dugum or yarim.kurulum_dugumu(ayar)
    with onaytur.toplama("arac") as top:
        cikti = arac.denetle(ayar, dugum)
    print(cikti)
    if top.ertelenen:
        n = onaytur.isaretle(ayar, dugum)
        print(f"onay turu: {n} konu kişi onayı bekliyor; kod kapısı kapalı, kişisiz adımlar sürer (yh yarim tur)")
    for b in zincir.kaydet(ayar, "MOT-BAS-26e", f"arac denetle dugum={dugum} tur", cikti, bekliyor=bool(top.ertelenen)):
        print(f"zincir: {b} bayat, yeniden sıraya girdi", file=sys.stderr)
    return 0


def _sorgula_zincir(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh sorgula <eylem> --tur` (MOT-BAS-26d): yarım hatta sorgu adımı; çıktı zincir kaydına, anlam soruları onay turuna."""
    from . import onaytur, sorgu, yarim, zincir

    adim = zincir.SORGU.get(a.eylem)
    if adim is None:
        raise YhHata(f"sorgula {a.eylem} --tur: zincir adımı değil ({', '.join(zincir.SORGU)})")
    dugum = a.dugum or yarim.kurulum_dugumu(ayar)
    girdi = Path(a.dosya).read_text(encoding="utf-8") if a.eylem == "bulgu" and a.dosya else ""
    ikinci = Path(a.ikinci).read_text(encoding="utf-8") if a.ikinci else None
    with onaytur.toplama("sorgu") as top:
        cikti = sorgu.calistir(
            ayar, Harita.yukle(ayar), a.eylem, ajan=a.ajan, girdi=girdi, ikinci=ikinci, cevaplar=a.cevap, tur=dugum
        )
    print(cikti)
    if top.ertelenen:
        n = onaytur.isaretle(ayar, dugum)
        print(f"onay turu: {n} konu kişi onayı bekliyor; kod kapısı kapalı, kişisiz adımlar sürer (yh yarim tur)")
    if kritik := sorgu.kritik_metni(ayar):
        print(f"kod kapısı kapalı: {kritik}")
    for b in zincir.kaydet(ayar, adim, f"sorgula {a.eylem} dugum={dugum} tur", cikti, bekliyor=bool(top.ertelenen)):
        print(f"zincir: {b} bayat, yeniden sıraya girdi", file=sys.stderr)
    return 0


def _ice_kapsam_ayarla(a: argparse.Namespace, ayar: Ayar) -> int:
    """ice / kapsam / ayarla: kaynaktan içe alma ve tek alan ayarı."""
    from . import ice, yeniden

    if a.komut == "ice":
        r = ice.ice_aktar(ayar, a.kuru)
        print(", ".join(f"{k} {v}" for k, v in r.items()))
    elif a.komut == "kapsam":
        eksik = ice.kapsam(ayar)
        for birim in eksik[:40]:
            print(f"- {birim.anahtar} · {birim.baslik[:80]}")
        kapanan = ice.kaynagi_kapanan(ayar)
        for kod, baslik in kapanan[:20]:
            print(f"~ {kod} kaynakta yok (kapandı / değişti): {baslik[:70]}")
        print(
            f"kapsam: {'boş' if not eksik else str(len(eksik)) + ' birim maddesiz'}"
            + (f" · {len(kapanan)} maddenin kaynağı kapandı" if kapanan else "")
        )
        return 0 if not eksik else 1
    else:
        islem.alanlari_denetle(ayar, {a.alan: a.deger})
        yeniden.ayarla(ayar, a.id, a.alan, a.deger, a.neden)
        print(f"{a.id} {a.alan}:: {a.deger}")
    return 0


def _motor(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh motor durum [--json]` (P05): salt okur; OMNIROUTE_API_KEY çıktıya yazılmaz."""
    from . import motor_durum

    d = motor_durum.durum(ayar)
    print(json.dumps(d, ensure_ascii=False, indent=1) if a.json else motor_durum.metin(d))
    return 0


def _yerel(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh yerel calistir | sinav | durum | duzelt | gecmis` (P38). calistir: betik ya da yerel çözdüyse 0, üste
    kaldıysa 3 (çağıran işi kendisi yapar)."""
    from . import yerel

    kok = Path(a.dizin) if a.dizin else None
    arg = list(a.argumanlar)
    if a.eylem == "calistir":
        if not arg:
            raise YhHata("yh yerel calistir SINIF [GİRDİ | -]: sınıf gerekir")
        girdi = sys.stdin.read() if arg[1:] == ["-"] else " ".join(arg[1:])
        if not girdi.strip():
            raise YhHata("yh yerel calistir: girdi boş")
        r = yerel.calistir(ayar, arg[0], girdi, zorla=a.zorla, model=a.model, kok=kok)
        if a.json:
            print(json.dumps(dataclasses.asdict(r), ensure_ascii=False, indent=1))
        elif r.kaynak == "ust":
            print(f"üst motora: {r.neden} (kayıt {r.no})", file=sys.stderr)
        else:
            print(json.dumps(r.cikti, ensure_ascii=False))
        return 3 if r.kaynak == "ust" else 0
    if a.eylem == "sinav":
        if a.yaz and a.sinir is not None:
            raise YhHata("yerel sinav: --yaz ile --sinir birlikte olmaz (yarım sınav ayar.md'ye yazılmaz)")
        if a.yaz and ayar.salt_okuma:
            raise YhHata("yerel sinav --yaz: salt okuma, ayar.md yazılmaz")
        adlar = arg or [s.ad for s in yerel.siniflar(kok) if s.sinav]
        sonuclar: list[dict[str, Any]] = []
        for ad in adlar:
            sonuclar.append(yerel.sinav(ayar, ad, a.model, a.sinir, kok))
            if a.yaz and not sonuclar[-1]["sunucu"]:
                yerel.ayara_yaz(ayar, sonuclar[-1], kok)
            if not a.json:
                print(yerel.sinav_satiri(sonuclar[-1]), flush=True)
        if a.json:
            print(json.dumps(sonuclar, ensure_ascii=False, indent=1))
        return 1 if any(x["sunucu"] for x in sonuclar) else 0
    if a.eylem == "yokla":
        y = yerel.yokla(ayar, a.model)
        if a.json:
            print(json.dumps(y, ensure_ascii=False, indent=1))
        else:
            for alan, deger in y.items():
                print(f"{alan}: {deger}")
        return 1 if y["hata"].startswith("sunucu") else 0
    if a.eylem == "tablo":
        print(yerel.tablo(ayar, kok))
        return 0
    if a.eylem == "durum":
        d = yerel.durum(ayar, kok)
        print(json.dumps(d, ensure_ascii=False, indent=1) if a.json else yerel.durum_metni(d))
        return 0
    if a.eylem == "duzelt":
        if len(arg) != 2 or not arg[0].isdigit():
            raise YhHata("yh yerel duzelt NO JSON: geçmiş numarası ve doğru yanıt (JSON) gerekir")
        try:
            dogru = json.loads(arg[1])
        except ValueError as e:
            raise YhHata(f"düzeltme JSON değil: {e}") from e
        k = yerel.duzelt(ayar, int(arg[0]), dogru, kok)
        print(f"düzeltme yazıldı: {k['sinif']} kayıt {k['no']} (sonraki istemlere örnek olarak girer)")
        return 0
    son = int(arg[0]) if arg and arg[0].isdigit() else 20
    for k in yerel.gecmis(ayar, son):
        if a.json:
            print(json.dumps(k, ensure_ascii=False))
        else:
            print(f"{k['no']} {k['zaman']} {k['sinif']} {k['kaynak']} {k.get('model') or ''} {k.get('neden') or ''}".rstrip())
    return 0


def _eval(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh eval [yeterlilik | karsilastir A B]` (P32)."""
    from . import degerlendirme as dg

    if a.eylem == "karsilastir":
        if len(a.dosyalar) != 2:
            raise YhHata("yh eval karsilastir A B: iki sonuç gerekir")
        print(dg.karsilastir(dg.sonuc_oku(ayar, a.dosyalar[0]), dg.sonuc_oku(ayar, a.dosyalar[1])))
        return 0
    if a.dosyalar:
        raise YhHata(f"yh eval: beklenmeyen argüman {' '.join(a.dosyalar)}")
    if a.eylem == "yeterlilik" and not a.model:
        raise YhHata("yh eval yeterlilik --model X: model gerekir")
    if a.eylem == "yeterlilik" and a.sonuc:
        sonuc = dg.sonuc_oku(ayar, a.sonuc)
        if str(sonuc.get("model")) != a.model:
            raise YhHata(f"sonuç {sonuc.get('model')!r} modelinin, istenen {a.model!r}")
    else:
        gorevler = dg.gorevleri_yukle(Path(a.dizin) if a.dizin else None, a.gorev)

        def bildir(g: dict[str, Any]) -> None:
            if not a.json:
                print(dg.gorev_satiri(g), flush=True)

        sonuc = dg.degerlendir(ayar, a.motor, a.model, a.efor, gorevler, sure=a.sure, bildir=bildir)
    if a.json:
        print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    else:
        print(f"{sonuc.get('motor')} · {sonuc.get('model')} · {dg.ozet_satiri(sonuc)}")
        if sonuc.get("dosya"):
            print(f"kayıt: eval/{sonuc['dosya']}")
    if a.eylem == "yeterlilik":
        ok, gerekce = dg.yeterlilik_yaz(ayar, sonuc)
        print(f"yeterlilik {a.model}: {'yeterli' if ok else 'yetersiz'} · {gerekce}")
        return 0 if ok else 1
    if getattr(a, "kalibre", False):
        metin_k = dg.kalibre_yaz(sonuc)
        if not a.json:
            print(metin_k)
    return 0
def _geri_al(a: argparse.Namespace, ayar: Ayar) -> int:
    """`yh geri-al [--son N] [--kimlik X] [--liste]` (P29). Force push hiçbir yoldan koşmaz (eylem.yasak_nedeni)."""
    from . import eylem

    if a.liste:
        print(eylem.liste(ayar))
        return 0
    kod, metin = eylem.geri_al(ayar, a.son, a.kimlik)
    print(metin)
    return kod


def _calistir(a: argparse.Namespace, ayar: Ayar) -> int:
    from . import katman

    if a.komut == "motor":
        return _motor(a, ayar)
    if a.komut == "eval":
        return _eval(a, ayar)
    if a.komut == "yerel":
        return _yerel(a, ayar)
    if a.komut == "geri-al":
        return _geri_al(a, ayar)
    if a.komut in ("ice", "kapsam", "ayarla"):
        return _ice_kapsam_ayarla(a, ayar)
    if a.komut == "yarim":
        return _yarim_kayitli(a, ayar)
    if a.komut == "yarim_":
        from . import yarim

        yazan = a.uygula or a.sor or a.onay or a.tur or a.eylem in ("bulgular", "ayikla", "tur")
        if not a.dugum and a.eylem in _DUGUMLU and yazan:
            try:
                a.dugum = yarim.kurulum_dugumu(ayar)  # MOT-BAS-25: kişi madde kodu uydurmaz
            except YhHata:
                if not (a.eylem == "amac" and a.tur):
                    raise
                # MOT-BAS-46: amaç ağaçtan önce, alan yok; soru düğümsüz onay turuna ertelenir, sonraki adım bağlar
        if a.eylem == "backend":
            from . import backend

            print(backend.calistir(ayar, a.uygula, a.dugum, a.alan))
            return 0
        if a.eylem == "yapi":
            from . import yapi

            print(yapi.calistir(ayar, a.uygula, a.dugum, a.alan))
            return 0
        if a.eylem == "bulgular":
            from . import bulgular as denetim_bulgulari

            print(denetim_bulgulari.calistir(ayar, a.dugum, a.alan, a.uygula, a.sor, a.onay, a.oneri))
            return 0
        if a.eylem == "topla":
            from . import yarim_topla

            print(yarim_topla.calistir(yarim._kod_ayari(ayar), a.dugum, a.uygula, a.sor, a.onay))
            return 0
        if a.eylem == "ayikla":
            from . import ayikla

            print(ayikla.calistir(ayar, a.dugum, a.alan, a.uygula, a.sor, a.onay))
            return 0
        if a.eylem == "sira":
            from . import yenisira

            print(yenisira.calistir(ayar, a.dugum, a.uygula))
            return 0
        if a.eylem == "bosluk":
            from . import bosluk

            print(bosluk.calistir(ayar, a.sor, a.dugum))
            return 0
        if a.eylem == "taban":
            from . import onaytur, taban

            if a.tur:  # zincirde taban komutları kişi onayı olmadan çalışmaz: onay turuna ertelenir (MOT-BAS-26c)
                print(onaytur.taban_adimi(ayar, a.yeniden, a.uygula, a.dugum, a.alan))
                return 0
            print(taban.calistir(ayar, a.onay, a.yeniden, a.uygula, a.dugum, a.alan))
            return 0
        if a.eylem == "tur":
            from . import onaytur

            print(onaytur.sor(ayar, a.dugum))
            return 0
        if a.eylem == "amac":
            from . import amac

            cikan = amac.cikar(ayar.kod_kok, ayar)
            if a.sor:
                if not a.dugum and not a.tur:
                    raise YhHata("yh yarim amac --sor: --dugum <ID> ver (soru bir maddeye bağlanır)")
                print(amac.sor(ayar, cikan, a.dugum or ""))
                for n in cikan.notlar:
                    print(f"bilinmeyen: {n}")
                return 0
            print(amac.metin(cikan, a.dugum or ""))
            return 0
        if a.eylem == "mimari":
            from . import mimari

            o = mimari.ozet(ayar)
            if a.fikir:
                mimari.fikir_ac(ayar, o)
            print(mimari.metin(o))
            return 0
        agac = yarim.taslak(ayar)
        print(yarim.metin(agac, yarim.uygula(ayar, agac) if a.uygula else None))
        if a.uygula:
            dugum = yarim.kurulum_dugumu(ayar)  # kurulum tek düğüm maddesini açar (MOT-BAS-25)
            from . import onaytur

            if any(not k.get("dugum") for _, k in onaytur.bekleyenler(ayar)):
                onaytur.isaretle(ayar, dugum)  # ağaçtan önce düğümsüz ertelenen amaç kuruluma bağlanır (MOT-BAS-46)
        return 0
    if a.komut in ("saglik", "uyarla", "taban", "kaynak", "yapilanlar"):
        return _y4(a, ayar)
    y2 = _y2(a, ayar)
    if y2 is not None:
        return y2
    if a.komut in ("ac", "harita"):
        from . import harita_sayfa

        dosya = harita_sayfa.yaz(ayar, Harita.yukle(ayar), _otomatik(a))
        print(harita_sayfa.ac(dosya, (lambda _u: False) if a.yalniz_adres else harita_sayfa.ACICI))
    elif a.komut == "katman":
        p = katman.profil(ayar)
        d = katman.belge_dizini(ayar)
        s = katman.sozluk_yaz(ayar, katman.sozluk_kur(ayar, d))
        t = katman.tarif_yaz(ayar)
        b = katman.ders_baglari(ayar)
        print(
            f"profil: {', '.join(list(p['diller'])[:4]) or '—'} · belge {len(d['dosyalar'])} (yenilenen {d['yenilenen']})"
            f" · {s.name} · {t.name} · ders bağı {len(b)}"
        )
    elif a.komut == "maliyet":
        if a.bayt is not None:  # Stop kancasının eski çağrısı aynen
            print(f"bağlam %{katman.maliyet_yaz(ayar, a.bayt, a.oturum, a.madde)}")
        else:
            rapor = katman.maliyet_raporu(ayar, a.gun)
            print(json.dumps(rapor, ensure_ascii=False) if a.json else katman.maliyet_metni(rapor))
    elif a.komut == "alan":
        print(islem.alan_ac(ayar, a.kod, a.baslik, a.kategori, a.kilometre, a.efor, a.amac))
    elif a.komut == "kilometre" and a.ad == "dogrula":
        from . import kmkapi

        if not a.dogrulanacak:
            raise YhHata("yh kilometre dogrula <ad>")
        r = kmkapi.dogrula(ayar, a.dogrulanacak)
        ad = {"gec": "geç", "kosullu": "koşullu", "kal": "kal"}[r["sonuc"]]
        print("\n".join([f"kilometre {r['kilometre']}: {ad}", *(f"- {e}" for e in r["eksik"])]))
        if r.get("kabul"):
            print("kişi koşulları kabul etti: kilometre bitti")
        elif r.get("soru"):
            print(f"kişiye tek soru: {r['soru']} [?] (yh sor bekleyen_sorular)")
        if r["madde"]:
            print(f"açılan iş: {r['madde']} (bitince kilometre yeniden sınanır)")
            for u in ag.yay(ayar, "ekle"):
                print(u, file=sys.stderr)
    elif a.komut == "kilometre":
        if a.dogrulanacak:
            raise YhHata(f"kilometre: fazla argüman {a.dogrulanacak!r} (sınama için: yh kilometre dogrula <ad>)")
        print(islem.kilometre_ac(ayar, a.ad, a.hedef, a.bitti, a.sira, a.kapi, a.dogrulama))
    elif a.komut == "simdi":
        print(gorunum.simdi(Harita.yukle(ayar), _otomatik(a)))
    elif a.komut == "sira" and a.eylem == "duzenle":
        from . import onemsira

        print(onemsira.calistir(ayar, a.uygula))
    elif a.komut == "sira":
        h = Harita.yukle(ayar)
        for i, m in enumerate(sirala(h, _otomatik(a))[: a.n], 1):
            print(f"{i:3}. {m.kod} {m.baslik}")
    elif a.komut == "uret":
        for y in gorunum.uret(ayar, _otomatik(a), a.maddeler):
            print(y)
    elif a.komut == "goster":
        h = Harita.yukle(ayar)
        print(gorunum.goster(h, h.madde(a.id)))
    elif a.komut == "basla":
        m = islem.basla(ayar, a.id, _otomatik(a), a.zorla, devral=a.devral)
        print(f"[/] {m.kod} {m.baslik}")
    elif a.komut == "sec":
        from . import yerimi

        secim = yerimi.coz(ayar, " ".join(a.girdi))
        if secim is None:
            print("seçim yok: girdi kimlik, proje, alan ya da kategori değil (ek not say)")
            return 3
        print(yerimi.coz_metni(secim))
        if a.basla and secim["komut"]:
            m = islem.basla(yukle(Path(secim["kok"])), secim["madde"])
            print(f"[/] {m.kod} {m.baslik}")
    elif a.komut == "bitti":
        r = islem.bitti(ayar, a.id, a.kanit)
        ek = f" · üst: {', '.join(r['ust'])}" if r["ust"] else ""
        ek += f" · sorun kapandı: {', '.join(r['kapanan_sorun'])}" if r.get("kapanan_sorun") else ""
        print(f"[x] {r['id']} · kanıt: {', '.join(r['tur'])} · doğrulama {r['dogrulama']}{ek}")
        if c := r.get("commit"):  # MOT-KOS-50e: oto commit (push yok)
            kalan = f" · commit'lenmemiş kalan {c['kalan']} dosya (yh sor sahipsiz)" if c.get("kalan") else ""
            yok = f"oto commit yok: dosya bulunamadı{kalan}"
            print(f"oto commit {c['sha']}: {c['dosya']} dosya{kalan}" if c.get("sha") else yok)
        for u in r.get("uyari", []):
            print(f"uyarı: {u}")
    elif a.komut == "iptal":
        m = islem.iptal(ayar, a.id, a.neden)
        print(f"[-] {m.kod}")
    elif a.komut == "tasi":
        from . import tasi

        tasima = tasi.tasi(ayar, a.id, a.hedef, a.sim, bagli=a.bagli)
        if a.sim:
            print("sim: hiçbir dosyaya yazılmadı")
        print("\n".join(tasima.satirlar))
    elif a.komut == "ekle":
        ad_listesi = ("kabul", "boyut", "efor", "oncelik", "kisi", "dosyalar", "dogrulama", "kaynak", "sade")
        alanlar = {x: getattr(a, x) for x in ad_listesi}
        if not a.sade.strip():
            raise YhHata(
                'her madde düz açıklamayla kaydedilir: --sade "<kod bilmeyenin anlayacağı tek cümle>" ver '
                "(tek satır, en çok 90 karakter, madde kodu / dosya yolu / fonksiyon adı yok)"
            )
        from . import sadesatir

        alanlar["sade"] = sadesatir.denetle_yaz(a.sade)
        if a.kilometre:
            alanlar["kilometre"] = f"[[{islem.kilometre_adi(ayar, a.kilometre)}]]"
        bag = [b for b in a.bagimli.split(",") if b.strip()]
        if a.bulundu and not a.kaynak:  # iç onarım tavanı (K-0232): dolunca yeni iş sonra kuyruğuna
            from . import ic_onarim

            if ic_onarim.dolu(Harita.yukle(ayar)):
                alanlar["kuyruk"] = ic_onarim.KUYRUK
        kimlik = islem.ekle(ayar, None if a.alan == "-" else a.alan, a.baslik, a.ust, bag, a.bulundu, alanlar)
        from . import fikir

        denetim = fikir.kapi(ayar, [kimlik], kendi_tasi=False)  # MOT-DZN-4a: alan elle seçildi, taşınmaz
        h = Harita.yukle(ayar)
        m = h.madde(kimlik)
        neden = bekleme_nedeni(h, m)
        print(f"+ {m.kod} {m.baslik}" + (f" · {neden}" if neden else " · hazır"))
        for satir in _kapi_satirlari(denetim):
            print(satir)
        from . import dosya_tahmin

        ip = dosya_tahmin.ipucu(ayar, h, m)  # MOT-KOS-68b: dosya listesi yoksa tahmin söylenir
        if ip:
            print(f"  {ip}")
        if uy := islem.kararsiz_dosya_uyari(a.baslik, alanlar.get("dosyalar", "")):
            print(f"  {uy}")
    elif a.komut == "anadal":
        from . import anadal

        h = Harita.yukle(ayar)
        if a.eylem == "sor":
            print(anadal.sor(ayar, h, a.dugum))
        elif a.eylem == "onayla":
            print(f"ana dal yazıldı: {anadal.metin(anadal.onayla(ayar, h))}")
        else:
            dallar = ayar.ana_dallar if a.eylem == "goster" else anadal.oner(ayar, h)
            print(f"ana dal: {len(dallar)} · eşlemesiz alan {len(anadal.eksik(ayar, h))}")
            for dal in dallar:
                print(f"  {dal.kod} {dal.ad}: {', '.join(dal.alanlar)}")
    elif a.komut == "sade":
        from . import sadesatir

        if a.eylem == "yaz":
            if not a.id or not a.metin:
                raise YhHata("kullanım: yh sade yaz <ID> \"metin\"")
            m = Harita.yukle(ayar).madde(a.id)
            print(f"sade:: {m.kod}: {sadesatir.yaz(ayar, a.id, a.metin)}")
        else:
            liste = sadesatir.eksik(Harita.yukle(ayar))
            print(f"sade:: eksik {len(liste)} madde")
            for m in liste[: a.n]:
                print(f"  {m.kod} {m.baslik[:70]}")
    elif a.komut == "sorun":
        r = islem.sorun(
            ayar, a.id, a.baslik, a.tur, a.cozum, a.alan, a.etiket, a.belirti, a.kanit, a.bekle, ciddiyet=a.ciddiyet
        )
        print(
            f"{r['sorun']} · {r['madde']}"
            + (f" · ciddiyet {r['ciddiyet']}" if r.get("ciddiyet") else "")
            + (f" · çözüm {r['cozum']} ({r.get('oncelik', 'P0')})" if r.get("cozum") else "")
            + (" · yalnız kayıt" if r.get("ciddiyet") and not r.get("cozum") else "")
        )
    elif a.komut == "kapat":
        kapanan_id, kapanis_uyarilari = islem.kapat_uyarili(ayar, a.sorun, a.not_, a.ders)
        print(f"kapandı: {kapanan_id}")
        for u in kapanis_uyarilari:
            print(f"uyarı: {u}")
    elif a.komut == "adlandir":
        from . import adlandir

        if a.toplu:
            plan = adlandir.toplu_plan(ayar)
            for tas in plan:
                print(f"{tas.eski.name} -> {tas.yeni.name}")
            if a.uygula:
                sonuc = adlandir.uygula(ayar, plan)
                gorunum.uret(ayar, _otomatik(a), False)
                print(f"adlandir: {sonuc['tasinan']} not taşındı, {sonuc['baglanti_dosyasi']} dosyada bağlantı güncellendi")
            else:
                print(f"adlandir: {len(plan)} not taşınacak (uygulamak için --uygula)")
        elif a.eski and a.yeni:
            sonuc = adlandir.tekil(ayar, a.eski, a.yeni)
            gorunum.uret(ayar, _otomatik(a), False)
            print(f"adlandir: {sonuc['tasinan']} not taşındı, {sonuc['baglanti_dosyasi']} dosyada bağlantı güncellendi")
        else:
            raise YhHata("kullanım: yh adlandir <eski ad> <yeni ad> | yh adlandir --toplu [--uygula]")
    elif a.komut == "dogrula":
        bulgular = dogrula(ayar)
        if not bulgular:
            print("dogrula: temiz")
            return 0
        for bulgu in bulgular:
            print(bulgu)
        hata = sum(1 for x in bulgular if x.seviye == "hata")
        print(f"dogrula: {hata} hata, {len(bulgular) - hata} uyarı")
        return 1 if hata else 0
    return 0


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    try:
        return calistir(sys.argv[1:] if argv is None else argv)
    except YhHata as e:
        print(f"yh: {e}", file=sys.stderr)
        return 2


def _hat_hesap(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat hesap` (liste) · `hesap ekle "<ad>" --tur … --maliyet … [--gizli A,B]` · `lisans <SPDX|kapali>` · `sor` ·
    `uygula` (MOT-BAS-1m)."""
    eylem, *kalan = a.alt or [""]
    if not eylem:
        return str(hat.hesap_listesi(ayar))
    if eylem == "ekle" and kalan:
        return f"{hat.hesap_ekle(ayar, kalan[0], a.tur, a.maliyet, a.gizli)} eklendi (yh hat hesap)"
    if eylem == "lisans" and kalan:
        return f"{hat.hesap_lisans(ayar, kalan[0])} eklendi (yh hat hesap)"
    if eylem == "sor":
        return str(hat.hesap_sor(ayar))
    if eylem == "uygula":
        return str(hat.hesap_uygula(ayar))
    raise YhHata('hat hesap [ekle "<ad>" --tur <tür> --maliyet … [--gizli AD,…] | lisans <SPDX|kapali> | sor | uygula]')


def _hat_risk(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat risk` (liste) · `ekle <konu> --soru … --olcut … [--sure 1g]` · `sonuc <ID> --karar … --kanit …` ·
    `yok --neden …` · `kapat` (MOT-BAS-1n)."""
    eylem, *kalan = a.alt or [""]
    if not eylem:
        return str(hat.risk_listesi(ayar))
    if eylem == "ekle" and kalan:
        return f"{hat.risk_ekle(ayar, kalan[0], a.soru, a.olcut, a.sure)} eklendi (yh hat risk)"
    if eylem == "sonuc" and kalan:
        return str(hat.risk_sonuc(ayar, kalan[0], a.karar, a.kanit))
    if eylem == "yok":
        return str(hat.risk_yok(ayar, a.neden))
    if eylem == "kapat":
        return str(hat.risk_kapat(ayar))
    raise YhHata("hat risk [ekle <konu> --soru … --olcut … [--sure 1g] | sonuc <ID> --karar … --kanit … | yok --neden … | kapat]")


def _hat_kapanis(a: argparse.Namespace, ayar: Ayar, hat: Any) -> str:
    """`yh hat kapanis` (ağaç + doğrulama özeti) · `sor` (tek soruda kişiye) · `uygula` (onaylıysa kapanır) (MOT-BAS-1o)."""
    eylem = (a.alt or [""])[0]
    if not eylem:
        return str(hat.kapanis_listesi(ayar))
    if eylem == "sor":
        return str(hat.kapanis_sor(ayar))
    if eylem == "uygula":
        return str(hat.kapanis_uygula(ayar))
    raise YhHata("hat kapanis [sor | uygula]")
