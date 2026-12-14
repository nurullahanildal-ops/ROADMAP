# Çalışan Gitea'da gitea dump LOCK dosyasında düşer

- Tarih: 2026-12-07

## Belirti
[soylendi] gitea dump cikis kodu 1: Failed to include data directory: open ...\data\queues\common\LOCK, dosya baska islem tarafindan kullaniliyor

## Sebep
[soylendi] Windows'ta çalışan Gitea kuyruk LevelDB kilidini tutar; dump data klasörünü paketlerken okuyamaz

## Çözüm
[soylendi] dump.ps1 yedek süresince yalnız kurulu gitea.exe sürecini durdurur, finally içinde gitea-baslat göreviyle geri başlatır

## Nasıl yakalanır
[soylendi] Kurulum sonrası görevi bir kez elle koş, dump.log'da TAMAM satırı ara
