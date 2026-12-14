# SYSTEM olarak çalışan servis klasörü miras izin almaz

- Tarih: 2026-12-07

## Belirti
[soylendi] Gitea kur.ps1 kurulum klasörü C:\ altından miras izin aldı; yönetici olmayan kullanıcı gitea.exe'yi değiştirip SYSTEM yetkisi alabilirdi (S-0096)

## Sebep
[soylendi] Kurulum betiği yalnız mkdir yaptı; dump.ps1 yedek klasörünü daraltıyordu ama kurulum kökü unutuldu

## Çözüm
[soylendi] SYSTEM / servis / zamanlanmış görev çalıştıran her klasörde icacls /inheritance:r, yalnız SYSTEM (S-1-5-18) + Administrators (S-1-5-32-544) tam; exe kopyalanmadan önce

## Nasıl yakalanır
[soylendi] Yeni kurulum betiğinde sc.exe create ya da Register-ScheduledTask varsa testte icacls /inheritance:r ve sırası (Copy-Item'dan önce) aranır (test_gitea_kur)
