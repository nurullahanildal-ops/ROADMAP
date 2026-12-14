# Oturum kaydından okuma baytı: toolUseResult değil tool_result içeriği

- Tarih: 2026-12-11

## Belirti
[soylendi] Taban oturumları yeniden ölçülünce okuma baytı tabandan birkaç yüz bayt sapıyor (29352 / 29493, 36340 / 36927)

## Sebep
[soylendi] okuma.kayit'e kaydın toolUseResult alanı verildi; taban (EKO-IDX-1b) modelin gördüğü tool_result content metnini saymış

## Çözüm
[soylendi] tool_response olarak tool_result bloğunun content metni (liste ise text parçaları birleşik) verilir; böylece üç taban oturumu birebir tutar

## Nasıl yakalanır
[soylendi] Yeni oturum ölçmeden önce aynı betiği taban oturumlarında koş; tablo birebir değilse yöntem farklıdır
