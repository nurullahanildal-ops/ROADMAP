# Klasör ad değiştirme WinError 5: Gezgin izleme tanıtıcısı

- Tarih: 2026-12-10

## Belirti
[soylendi] os.rename klasörde kalıcı WinError 5 (Erişim engellendi); servisler durmuş, Restart Manager hiçbir dosya kilidi bulmuyor

## Sebep
[soylendi] explorer.exe alt klasörde (runtime\atolye\inbox) dizin izleme tanıtıcısı tutuyor; Restart Manager yalnız dosya tanıtıcısını görür, klasör tanıtıcısını görmez

## Çözüm
[soylendi] Gezgini yeniden başlatmak izin ister; yer yetiyorsa ad değiştirme yerine tasima.kopyala (yedek + hedef + ağaç özeti) kullan, eski klasör yerinde kalsın

## Nasıl yakalanır
[soylendi] üst klasörleri tek tek geçici adla değiştirip geri al (kilitli dalı bulur); NtQuerySystemInformation(64) + GetFinalPathNameByHandle ile tanıtıcı taraması sahibi süreci verir
