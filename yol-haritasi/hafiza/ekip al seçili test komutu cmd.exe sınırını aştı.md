# ekip al seçili test komutu cmd.exe sınırını aştı

- Tarih: 2026-12-10

## Belirti
[soylendi] ekip_oto_al_red: '0 test, 0 başarısız', hata 'The command line is too long.'; laptop dalları alınmadı, sahiplik düşmedi, iki koşu bekledi

## Sebep
[soylendi] etkilenen kipinde yüzlerce test modülü tek komut satırına yazılıyordu (cmd.exe 8191 sınırı); 0 testlik araç hatası da OTO_AL_DENEME sınırını doldurdu

## Çözüm
[soylendi] etkilenen_komut KOMUT_SINIRI (7000) aşınca tam takıma düşer; motor değişmeden önceki 0 testlik redler sınıra sayılmaz (4e06e6fd, 290bdfeb)

## Nasıl yakalanır
[soylendi] ekip_oto_al_red nedeninde ' 0 test, 0 başarısız' ya da ekip_al_kirik günlüğünde tek satır kabuk hatası
