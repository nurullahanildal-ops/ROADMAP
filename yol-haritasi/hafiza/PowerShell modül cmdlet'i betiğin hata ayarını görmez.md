# PowerShell modül cmdlet'i betiğin hata ayarını görmez

- Tarih: 2026-12-07

## Belirti
[soylendi] New-NetFirewallRule hata verdi ama $ErrorActionPreference='Stop' olan betik sürdü ve TAMAMLANDI yazdı; kural yoktu

## Sebep
[soylendi] NetSecurity gibi CDXML modül cmdlet'leri çağıranın tercih değişkenini kendi modül kapsamında görmez; ayrıca PS 5.1 boş '' argümanı yerel programa geçirmez (ssh-keygen -N '' bozulur)

## Çözüm
[soylendi] Kritik cmdlet'e açık -ErrorAction Stop ver ve sonucu sonradan sorgula (Get-NetFirewallRule); PS 5.1'de boş argüman için '""' kullan

## Nasıl yakalanır
[soylendi] Kuru olmayan koşu sonrası etkiyi ayrıca sına (kural/servis gerçekten var mı); test_gitea_duvar.test_kural_hatasi_betigi_durdurur
