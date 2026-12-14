# Güvenlik duvarı kuralı geri döngü adresini reddeder

- Tarih: 2026-12-07

## Belirti
[soylendi] New-NetFirewallRule -RemoteAddress 127.0.0.1/::1 ile: 'Belirtilmeyen, çok noktaya yayın, tek noktaya yayın veya geri döngü IPv6 adresi belirtildi' (0x80070057); kural yazılmaz

## Sebep
[soylendi] Windows güvenlik duvarı geri döngü trafiğini süzmez, RemoteAddress listesinde geri döngü adresini kabul etmez; betik testleri yalnız metin denetimiydi, gerçek cmdlet çağrılmadı

## Çözüm
[soylendi] İzin listesine yalnız uzak makineleri yaz (araclar/gitea/guvenlik-duvari.ps1 IZINLI = laptop IP); yerel erişim kuralsız çalışır

## Nasıl yakalanır
[soylendi] test_gitea_duvar.test_loopback_kurala_yazilmaz; PS betiği metin testi geçse de gerçek kuru olmayan koşuda cmdlet parametresini sına
