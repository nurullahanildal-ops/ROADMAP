"""yol-haritasi (`yh`) motoru: Obsidian notlarından sıra, imleç ve devir üretir (TASARIM.md).

Yalnız Python standart kitaplığı (3.11+).
"""

__version__ = "0.1.0"

# Not / ayar biçim sürümü. Değişirse `yh goc` gerekir (TASARIM §14).
BICIM = 1

# Konsolsuz süreçte (pythonw görevi) git / gh çağrıları pencere açmasın.
from . import konsol as _konsol  # noqa: E402

_konsol.kur()
