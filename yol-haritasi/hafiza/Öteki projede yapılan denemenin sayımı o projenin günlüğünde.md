# Öteki projede yapılan denemenin sayımı o projenin günlüğünden, o makinede yapılır

- Tarih: 2026-12-09

## Belirti
Deneme kaydında soru sayısı olay günlüğünden istendi; ikinci projenin günlüğü yalnız masaüstündeydi, dizüstünde sayılamadı

## Sebep
Olay günlüğü (_durum) git'te izlenmez ve her projenin kendi harita klasöründe durur; deneme bir makinede, kayıt işi öteki makinede koştu

## Çözüm
Deneme biterken ölçümü (soru sayısı, takılan adım) hemen rapora yaz; sonra yapılacaksa maddeye makine kısıtı koy

## Nasıl yakalanır
kabulde 'olaylar.jsonl sayımı' geçen ve öteki projeye bakan madde
