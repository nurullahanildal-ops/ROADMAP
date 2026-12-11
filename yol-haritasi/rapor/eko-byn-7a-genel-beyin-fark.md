# EKO-BYN-7a: genel beyin alt projelerde yüklensin (fark önerisi)

## Ölçüm (2026-12-11, claude -p, haiku, çalışma dizini 02-PROJELER/varez-atolye)
- GENEL.md "Katmanlar" ilk maddesi istendi: `YOK`.
- Üst klasördeki CLAUDE.md'nin kendi ilk cümlesi istendi: okundu.
- Sonuç: üst dosya yükleniyor, içindeki `@` satırı yüklenmiyor. Olası sebep: çalışma dizini dışına çıkan içe aktarma,
  o projede onaylanmamış (ana hesapta bakılan proje kayıtlarında onay işareti yok).

## Öneri (A): metni üst dosyaya göm
`C:\VAREZ-SIRKET\CLAUDE.md` dosyasında yalnız son satır değişir:

```diff
 # VAREZ çalışma merkezi

 Bu klasörün altındaki bütün projeler genel beyni kullanır. Projeye özel kural projenin kendi CLAUDE.md dosyasındadır.

-@00-YOL-HARITASI/ROADMAP/eko/beyin/GENEL.md
+<eko/beyin/GENEL.md dosyasının 40 satırı aynen; başlıklar bir düzey aşağı>
```

- Kaynak yine `eko/beyin/GENEL.md`. Kopyanın geride kalmasını `yh eko beyin denetle` yakalar (onaydan sonra eklenecek, henüz yok).
- `docs/TASARIM.md` içindeki "yalnız `@` ile içe aktarır" cümlesi buna göre değişir.
- İki hesapta, etkileşimli oturumda ve koşu işçisinde ek onay gerekmez; etkisi yalnız çalışma merkezinin altında kalır.

## Öteki yollar
- B: her hesabın kendi `CLAUDE.md` dosyasına `@` satırı. Kopya yok; çalışma merkezi dışındaki projelerde de yüklenir. Ölçülmedi.
- C: kişi her projede bir kez dış içe aktarmaya izin verir. Dosya değişmez; yeni projede ve ikinci hesapta yeniden gerekir. Ölçülmedi.

## Sonuç (2026-12-11, A uygulandı)
- Kişi farkı elle uyguladı (K-0935). `C:\VAREZ-SIRKET\CLAUDE.md` 44 satır; gömülü kısım başlıklar geri alınınca GENEL.md ile birebir aynı, LF.
- Yeniden ölçüm (claude -p, haiku, araçlar kapalı, ana hesap): `02-PROJELER/varez-atolye` ve `02-PROJELER/Varez Robotics`
  ikisi de "Katmanlar" ilk maddesini aynen verdi (`- **Yol Haritası = beyin:** …`). Önce `YOK` dönüyordu.
- İkinci hesap ölçülemedi: giriş süresi dolmuş (`Failed to authenticate`). Ayrı madde: EKO-KTL-11.
- Kopyanın ayrışma denetimi: EKO-BYN-13. TASARIM "Beyin" maddesi gömülü düzene göre güncellendi.
