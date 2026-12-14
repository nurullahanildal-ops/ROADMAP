# Öteki projede yapılan denemenin sayımı o projenin günlüğünden, o makinede yapılır

- Tarih: 2026-12-09

## Belirti
[soylendi] Deneme kaydında soru sayısı olay günlüğünden istendi; ikinci projenin günlüğü yalnız masaüstündeydi, dizüstünde sayılamadı

## Sebep
[soylendi] Olay günlüğü (_durum) git'te izlenmez ve her projenin kendi harita klasöründe durur; deneme bir makinede, kayıt işi öteki makinede koştu

## Çözüm
[soylendi] Deneme biterken ölçümü (soru sayısı, takılan adım) hemen rapora yaz; sonra yapılacaksa maddeye makine kısıtı koy

## Nasıl yakalanır
[soylendi] kabulde 'olaylar.jsonl sayımı' geçen ve öteki projeye bakan madde
