# pythonw görevinde git çağrıları ardı ardına cmd penceresi açar

- Tarih: 2026-12-05

## Belirti
[soylendi] yh-ekip-dinle görevi dakikada bir koşarken ekranda art arda git / cmd pencereleri yanıp söner

## Sebep
[soylendi] Görev pythonw ile başlar, sürecin konsolu yoktur (GetConsoleCP 0). Konsolsuz ebeveynin her konsol çocuğuna Windows yeni görünür konsol açar. GetConsoleWindow ölçü olarak yanıltır: CREATE_NO_WINDOW ile gelen gizli konsolda da 0 döner

## Çözüm
[soylendi] motor/yolharitasi/konsol.py: paket yüklenince konsol yoksa Popen'e CREATE_NO_WINDOW eklenir (CREATE_NEW_CONSOLE / DETACHED isteyene dokunulmaz). Çocuk gizli konsol alır, torunlar onu paylaşır

## Nasıl yakalanır
[soylendi] tests/test_konsol.py: pythonw altında gerçek çocukta GetConsoleCP != 0 ve GetConsoleWindow == 0 ölçülür; düzeltmesiz koşuda 'True False' çıkar
