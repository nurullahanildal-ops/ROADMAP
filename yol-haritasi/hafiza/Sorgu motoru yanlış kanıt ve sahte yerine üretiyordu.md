# Sorgu motoru yanlış kanıt ve sahte yerine üretiyordu

- Tarih: 2026-11-27

## Belirti
[soylendi] sorgula tara kanıt satırı maddenin bir üstünü gösteriyor; E geçişi 'VS Code' ve '(test: …)' kabulünü test edilemez sayıyor; ajan yerine geçilmiş K-0067'yi yük taşıyan görüp K-0071 ile sahte çelişki buluyor; 'koru' cevabı bile '(yerine K-xxxx)' yazıyor

## Sebep
[soylendi] Madde.satir 0 tabanlı, _madde_kanit +1 eklemiyordu; _BELIRSIZ vs\.? IGNORECASE; '(test)' tam eşleşme arıyordu; yuk_tasiyan yerine geçilmiş kararı süzmüyordu; cevapla özetteki ilk K- kimliğini eski karar sayıyordu

## Çözüm
[soylendi] kanıt m.satir + 1; vb/vs yalnız küçük harf, (test\b ile test kabulü; sorgu_paket.yerine_gecilen paketten düşürür; yerine yalnız özet K- ile başlıyorsa ve cevap koru değilse

## Nasıl yakalanır
[soylendi] test_sorgu_tara (kanıt satırı, E yanlış alarm), test_sorgu_paket (yerine geçilen), test_sorgu_uygula (özet ortası K- ve koru); ajan bulgusunu karar dosyasıyla karşılaştırmadan uygulama
