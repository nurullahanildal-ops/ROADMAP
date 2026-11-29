---
tur: fikir
id: F-0034
durum: yerlesti
kaynak: kisi
tarih: 2026-11-29
boyut: M
merdiven: 2
dogrulandi: evet
maddeler: mot-hrt-36, mot-hrt-36a, mot-hrt-36b, mot-hrt-36c
ilerleme: 4/4
uygulandi: 2026-11-29
---
# F-0034 Tek tık hesap geçişi: kokpitten öbür Claude hesabına geç, iş ara kayıttan sürer

## Amaç

Kokpitte tek tıkla öbür Claude hesabına geçilsin; yeni sohbet o hesapta açılsın, yürüyen madde ara kayıttan sürsün; elle /login yok

## Kabul

- Kurulum eşitleme: `kur_kullanici.py --hesap DIZIN` yh komutlarını, `yh` skill'ini ve kancaları her hesap dizinine kurar; eksik hesap `yh kos durum` ve kokpitte "yh kurulu değil" uyarısı verir (test). Başka hesap dizinine yazım uygulamada kişiye sorulur.
- Pano verisinde `hesaplar` alanı: etiket, 5 saat / hafta yüzdesi, sıfırlanma, yh kurulu mu, şu anki hesap (test).
- Tık: önce yürüyen madde için ara kayıt (F-0033), sonra VS Code ayarı `claudeCode.environmentVariables` içine `CLAUDE_CONFIG_DIR`, `claude-vscode.newConversation` ile yeni sohbet, `/yh KOD` hazır; kendiliğinden gönderilmez, kişi Enter'a basar (node sınaması).
- Ayarın pencere yeniden yüklenmeden etkisi elle denenir; etkimezse düğme pencereyi yeniden yükler (`claudeCode.continueAfterReload`).
- Varsayılan hesaba dönüş ayardan `CLAUDE_CONFIG_DIR`'i kaldırır.

## Boyut gerekçesi

M: 3 madde; kurulum betiği, pano verisi, eklenti düğmesi. Hesap seçimi kos'ta zaten var (MOT-KOS-22), etkileşimli sohbete taşınır.

## İç tarama

- `yh sor benzer`: benzer kayıt yok.
- Var: MOT-KOS-22 (a–d) `limit.json` hesap başına, `[kos] hesaplar`, `claude -p` işçisi `CLAUDE_CONFIG_DIR` ile, limitte otomatik geçiş (`kos.py:1589 hesap_dizinleri`, `kos.py:1608 hesap_sec`, `kos.py:1634 claude_calistir`). Yalnız sürücü işçileri; etkileşimli sohbet kapsam dışı.
- Eklenti: `extension.js` `eylemKomutu` (komut yazılır, kişi Enter'a basar), `canliDurum`, `durKomutu` deseni.
- Eksik: ikinci hesap dizininde yh komutları, `yh` skill'i ve yh kancaları yok (yalnız bir PreToolUse kancası). Hesap geçince `/yh` çalışmaz.
- Not: iki hesap da haftalık limitte %98 (devir kartı, 2026-11-29); geçiş 5 saatlik limitte kazandırır.

## Dış tarama

| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |
|---|---|---|---|---|---|---|---|

Merdiven 2'de durdu (kurulu platform yapıyor: Claude Code VS Code eklentisi 2.1.332 ayarı `claudeCode.environmentVariables` ve komutu `claude-vscode.newConversation`; `CLAUDE_CONFIG_DIR` ile hesap seçimi MOT-KOS-22b'de kanıtlı). Dış tarama gerekmedi.

## Sorgular

- iç tarama: yh sor benzer; kod araması (grep) CLAUDE_CONFIG_DIR, hesap_sec, eylemKomutu; kurulu Claude Code eklentisinin package.json komut ve ayarları

## Seçilen yol

Platformun ortam değişkeni ayarı + yeni sohbet komutu; motor tarafında hesap listesi ve kurulum eşitleme. Yeni oturum ara kayıtla (F-0033) sürer, `--resume` kullanılmaz.

## Neden hazırı değil

Platform geçişi yapıyor ama yh komutları ikinci hesapta kurulu değil ve yürüyen maddeyi taşımıyor; eksik olan bu bağ.

## Lisans

Yeni bağımlılık yok.

## Yapı taslağı

alan: MOT-HRT

- 1 Tek tık hesap geçişi: kokpitten öbür Claude hesabına geç, iş ara kayıttan sürer
  - 1a Kurulum eşitleme: kur_kullanici.py --hesap DIZIN yh komut, skill ve kancaları her hesaba kurar; eksik hesap kos durum ve kokpitte uyarı (test)
  - 1b Pano verisi: hesaplar alanı (etiket, 5 saat / hafta, sıfırlanma, kurulu mu, şu anki) (test)
  - 1c Eklenti: kokpitte hesap seçici; tık = ara kayıt + CLAUDE_CONFIG_DIR ayarı + yeni sohbet + /yh KOD hazır, kişi Enter'a basar (node sınaması + elle deneme)

## Etki

Limit dolunca kişi tek tıkla öbür hesapta, sohbeti yeniden anlatmadan sürer. 1c, MOT-KOS-52a (ara kayıt) bitmeden başlamaz. Kararlar: K-0146, K-0148.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36a|MOT-HRT-36a]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36b|MOT-HRT-36b]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36c|MOT-HRT-36c]], [[Harita 10 — Kendi harita VS Code panelinde (yoksa tarayıcıda) kokpit + yol#^mot-hrt-36|MOT-HRT-36]]
<!-- /yh:baglar -->
