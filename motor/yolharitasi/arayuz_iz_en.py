"""İngilizce metin izleri sözlüğü (MOT-BAS-72c, F-0039): Türkçe sözlükten ayrı dosya.

Yalnız veri: `arayuz_iz` bu sözlükten `-en` sonekli izler kurar. Dilden bağımsız izler (ünlem, etiket sonunda nokta,
lorem ipsum / foo / TODO) Türkçe listede bir kez durur; burada tekrarlanmaz, aynı satır iki kez sayılmasın.

Kaynak: heydamir/unslop `signs.md` metin izlerinden uyarlandı (CC BY 4.0); kod alınmadı.
"""

from __future__ import annotations

# Abartı sözcükleri ve kalıpları. Tire, boşluk ya da bitişik yazımı da yakalar ("game-changing", "game changing").
ABARTI: tuple[str, ...] = (
    "revolutionary", "revolutionize", "game-changing", "game-changer", "cutting-edge", "next-gen", "next-generation",
    "world-class", "best-in-class", "state-of-the-art", "seamless", "seamlessly", "effortless", "effortlessly",
    "stunning", "magical", "supercharge", "supercharged", "unleash", "unlock the power", "blazing fast",
    "blazingly fast", "lightning fast", "elevate your", "empower", "empowering", "delve", "unparalleled",
    "unprecedented", "incredible", "amazing",
)

# Unutulmuş yer tutucu (İngilizceye özgü olanlar).
YER_TUTUCU: tuple[str, ...] = (
    "john doe", "jane doe", "your text here", "your title here", "your name here", "placeholder text", "sample text",
    "insert text here", "acme inc", "acme corp",
)

# Selamlama başlıkları.
SELAMLAMA: tuple[str, ...] = ("welcome", "hello", "hi there", "hey there")

# Doğrulanmamış sayı iddiasında sayıdan sonra gelen birimler ve ölçüt sözcükleri.
SAYI_BIRIM: tuple[str, ...] = ("users", "customers", "companies", "downloads", "teams", "developers", "businesses")
SAYI_OLCUT: tuple[str, ...] = ("faster", "satisfaction", "uptime", "success rate", "more productive")
