# Harita tasarımı tarayıcıya göre yapıldı, hedef VS Code eklentisi

- Tarih: 2026-11-27

## Belirti
[soylendi] Metro örneği sabit lacivert renk, satır içi betik ve geniş ekranla tasarlandı; kişi hatırlattı: harita VS Code eklentisi olarak kullanılacak.

## Sebep
[soylendi] Örnek Chrome'da gösterildiği için tarayıcı hedef sanıldı; F-0012'de VS Code paneli ana, tarayıcı yedek.

## Çözüm
[soylendi] Harita işinde önce webview: --vscode-* tema değişkenleri (açık/koyu/yüksek karşıtlık), CSP + nonce, asWebviewUri, vscode.setState, 400 px dar panel, tıklama postMessage ile notu açar; tarayıcı yedeği aynı değişkenlere geri dönüş değeri verir.

## Nasıl yakalanır
[soylendi] Harita değişikliğinde sahte vscode testi + 400 px genişlik + açık temada ekran kontrolü.
