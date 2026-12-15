# Testler gerçek tarayıcı açıyordu

- Tarih: 2026-11-27

## Belirti
[soylendi] Test koşusu sırasında Edge'de file:///…/Temp/yh-örnek-*/proje kökü/yol-haritasi/_durum/Harita.html sekmeleri açılıyor, geçici klasör silindiği için 'Dosya bulunamadı' gösteriyor; kişi alt ajan halüsinasyonu sandı.

## Sebep
[soylendi] MOT-HRT-4a karşılaması SessionStart'ta harita_sayfa.ac(ACICI=webbrowser.open) çağırıyor; tests/ornek.py ile taze proje kurup SessionStart çalıştıran eski testler açıcıyı taklit etmiyordu.

## Çözüm
[soylendi] harita_sayfa.ac YH_TARAYICI=0 iken varsayılan açıcıyı hiç çağırmaz; tests/__init__.py os.environ.setdefault('YH_TARAYICI','0') koyar, alt süreçler miras alır. Dış etkili (tarayıcı, bildirim, ağ) her yeni yol test ortamında baştan kapalı olmalı.

## Nasıl yakalanır
[soylendi] Takımı webbrowser.open ve os.startfile sayan sarmalayıcıyla koş: çağrı sayısı 0 olmalı.
