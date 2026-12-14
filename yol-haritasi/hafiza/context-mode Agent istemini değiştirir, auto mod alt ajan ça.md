# context-mode Agent istemini değiştirir, auto mod alt ajan çağrısını onaylamaz

- Tarih: 2026-11-26

## Belirti
[soylendi] Agent çağrısı 'a hook changed this call's input after auto mode reviewed it' ile düşer; ikinci deneme geçer. Kişi yokken zincir durur.

## Sebep
[soylendi] context-mode PreToolUse kancası (hooks/core/routing.mjs, Agent dalı) her istemin sonuna <context_window_protection> bloğu ekler; blok zaten varsa da ekler.

## Çözüm
[soylendi] Yerel yama: istem blok ya da [ctx:atla] taşıyorsa kanca null döner. /yh-kos istemi [ctx:atla] ile başlar. Yama eklenti güncellemesinde kaybolur (MOT-KOS-8).

## Nasıl yakalanır
[soylendi] node hooks/pretooluse.mjs'e [ctx:atla]'lı Agent girdisi ver: çıktı boş olmalı.
