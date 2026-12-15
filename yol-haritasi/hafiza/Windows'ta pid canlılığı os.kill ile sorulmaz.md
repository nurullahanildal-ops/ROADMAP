# Windows'ta pid canlılığı os.kill ile sorulmaz

- Tarih: 2026-12-01

## Belirti
[soylendi] Bayat kilit denetimi için os.kill(pid, 0) yazılırsa Windows'ta sahibi canlı süreç öldürülür.

## Sebep
[soylendi] Windows'ta os.kill sinyal 0'ı tanımaz, TerminateProcess çağırır.

## Çözüm
[soylendi] nt'de ctypes OpenProcess(0x1000) + GetExitCodeProcess == 259 (STILL_ACTIVE); erişim reddi (5) canlı sayılır. olay.pid_canli kullan.

## Nasıl yakalanır
[soylendi] grep 'os.kill(' motor; Windows dalı yoksa düzelt.
