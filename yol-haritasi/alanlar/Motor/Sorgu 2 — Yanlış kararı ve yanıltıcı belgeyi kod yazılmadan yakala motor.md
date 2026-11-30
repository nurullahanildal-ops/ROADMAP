---
tur: alan
kategori: "[[Motor]]"
kod: MOT-SRG
---
# Sorgu (2. parça)

- [x] **4** Sorgu düzeltmesi: TASARIM kos'taki sorgu durmasını (MOT-SRG-1f) 'henüz yok' gösteriyor; kos.py uyg [id:: mot-srg-4] ^mot-srg-4
  - efor:: sonnet-medium
  - bulundu:: mot-srg-1f
  - dosyalar:: docs/TASARIM.md
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; dosya: docs/TASARIM.md (1f var: kos.py sorgu.kritik_metni DUR sorgu, kapanış engeli; §28 toplama durumu güncel)
- [x] **5** Cevaplanmış sorgu bulgusu yeniden taramada yeniden sorulmasın [id:: mot-srg-5] ^mot-srg-5
  - kabul:: bulgu kimliğine ölçüm sayısı ve satır no girmez; tara / yarım / ajan kaydı cevabı korur (test)
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py, motor/yolharitasi/sorgu_tara.py, motor/yolharitasi/sorgu_yarim.py, motor/yolharitasi/sorgu.py, motor/yolharitasi/onaytur.py
  - sade:: Bir kez cevaplanan sorgu sorusu her taramada yeniden karşına çıkmaz.
  - bulundu:: mot-bas-46
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_sorgu_kalici BulguNo 3/3 + cevaplı bulgu yeniden taramada cevaplı kalır + ajan aynı bulguyu iki kez eklemez; eski kimlik (S-e78f56) onay turundan bulundu; dosya: motor/yolharitasi/sorgu_uygula.py
- [x] **6** Motorun açtığı maddeye kaynak yok denmesin [id:: mot-srg-6] ^mot-srg-6
  - kabul:: hat:: taşıyan ya da bulundu:: zinciri kaynaklı maddeye varan madde D bulgusu olmaz (test)
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_tara.py
  - sade:: Yolda bulunan iş, onu bulan işin amacını taşır; boşuna uyarı çıkmaz.
  - bulundu:: mot-bas-46
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_sorgu_kalici bulundu zinciri kaynaklı; bu depoda sorgula tara D geçişi 0 (önce 1: MOT-BAS-52); dosya: motor/yolharitasi/sorgu_tara.py
- [x] **7** Öneri cevabı madde kodu olmayan bulguda da madde açsın [id:: mot-srg-7] ^mot-srg-7
  - kabul:: karar ya da dosya bulgusuna öneri cevabı kanıttan bulunan alanda kaynak:: K-NNNN maddesi açar (test)
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/sorgu_uygula.py
  - sade:: Kişinin onayladığı düzeltme her zaman haritada iş olarak görünür.
  - bulundu:: mot-bas-46
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_sorgu_kalici kodsuz bulgu öneri cevabı BE-SES alanında kaynak:: K maddesi açar; dosya: motor/yolharitasi/sorgu_uygula.py
- [x] **8** Mimari denetimin tek girişi hat sırası olsun [id:: mot-srg-8] ^mot-srg-8
  - efor:: opus-high
  - dosyalar:: motor/yolharitasi/mimari.py, motor/yolharitasi/sorgu.py, tests/test_mimari.py, skills/yh/reference/sorgula.md
  - kaynak:: K-0168
  - sade:: Mimari denetim adımları her zaman aynı sırada, atlanmadan ilerler.
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_mimari: Sıradaki backend (MOT-BAS-10b), bulgulara atlamaz; yh sorgula yarim çıktısı ana girişi söyler; dosya: motor/yolharitasi/mimari.py
- [x] **9** Bekçi öteki projenin adını depo dışındaki listeden arasın [id:: mot-srg-9] ^mot-srg-9
  - efor:: sonnet-medium
  - dosyalar:: motor/yolharitasi/gizlilik.py, tests/test_bekci.py, tests/test_amac.py, tests/test_devir.py, tests/test_sablon_3b.py, tests/test_sorun.py, tests/test_sorun_guvenlik.py, tests/test_yarim_uctan_uca.py
  - kaynak:: F-0004
  - sade:: Başka projenin adı depoya sızarsa test hemen yakalar, ad depoya yazılmaz.
  - kanit:: test 1517/1517 OK; ruff temiz; mypy (uvx --python 3.12) temiz; test_bekci 4/4 (test_obur_proje_adi_yok: depo dışı ~/.yolharitasi/gizlilik.txt + yer imleri, geçici test kasaları sayılmaz); git grep -i ad 0 eşleşme; dosya: motor/yolharitasi/gizlilik.py
