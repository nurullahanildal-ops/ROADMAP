# Eklenti testinde kendiliğinden komut gerçek yh komutunu koşar

- Tarih: 2026-12-08

## Belirti
[soylendi] Sahte VS Code ile yapılan eklenti testi (gerçek yhCalistir) otomatik güncellemeyi tetikledi, gerçek yh guncelle çalıştı; worktree kirli olduğu için durdu

## Sebep
[soylendi] activate içinde kişi tıklamadan çalışan komut (otomatik güncelleme) sahte ortamda da açıktı; bazı testler calistir vermeyip gerçek motoru kullanıyor

## Çözüm
[soylendi] Kendiliğinden yan etkili komut yalnız context.extensionMode === vscode.ExtensionMode.Production iken çalışır; testler ExtensionMode vermez

## Nasıl yakalanır
[soylendi] Yeni otomatik eylem eklerken tam takımı koş; showWarningMessage'ı olmayan sahte window'da TypeError ile düşen test bu sızıntıyı gösterir
