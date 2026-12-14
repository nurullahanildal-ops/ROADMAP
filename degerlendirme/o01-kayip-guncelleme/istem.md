# Paralel koşuda biten maddenin [x] işareti kayboluyor

`harita.py` bir harita notunu yönetiyor. İki iş parçacığı aynı anda çalışınca bir maddenin `[x]` işareti ya da
yazılan alan kayboluyor: `alan_yaz` ve `alan_sil` notu kilitsiz okuyup yazıyor; okuma ile yazma arasına başka
iş parçacığının `bitti` yazısı girerse eski not geri yazılıyor.

İstenen:
- Kök nedeni düzelt: oku-değiştir-yaz kilit altında olsun ve not kilit alındıktan sonra okunsun.
  Bekleme, uyku ya da yeniden deneme ekleme.
- `etiketle` zaten kilidi tutarken `alan_yaz`'ı çağırıyor; kilitlenme (deadlock) olmasın.
- `ARA_KANCA` çağrısını okuma ile yazma arasında yerinde bırak (testler kullanır).
- İşlev adları ve imzaları aynı kalsın.
