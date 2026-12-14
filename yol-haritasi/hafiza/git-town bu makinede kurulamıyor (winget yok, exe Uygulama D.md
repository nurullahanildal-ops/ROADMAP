# git-town bu makinede kurulamıyor (winget yok, exe Uygulama Denetimi'ne takılıyor)

- Tarih: 2026-12-01

## Belirti
[soylendi] winget install git-town: No package found; GitHub sürümü git-town.exe çalıştırılınca 'Uygulama Denetimi ilkesi bu dosyayı engelledi', git town: cannot spawn

## Sebep
[soylendi] winget kaynağında paket yok; imzasız exe kullanıcı dizininden Uygulama Denetimi'ne takılıyor (venv python.exe ile aynı)

## Çözüm
[soylendi] Engellenen exe PATH'te bırakılmaz (shutil.which var der ama çalışmaz); kurulum geri alındı. Dal aracı gerektiren madde kişi bekler; git-town yerine düz git yolu ya da kişinin izinli kurulumu

## Nasıl yakalanır
[soylendi] Kurulumdan sonra yalnız which değil, '<araç> --version' çalıştırılıp çıkış kodu denetlenir
