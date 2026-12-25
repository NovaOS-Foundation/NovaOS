# SPDX-License-Identifier: MIT
"""Relance de la recette IRQ complète, lecteurs et profils inchangés."""
import hashlib
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "v025-irq82574/campagne.py"
raw = source.read_bytes()
if hashlib.sha256(raw).hexdigest() != "ab56741244b63fb5510850d40fa64910350381db189edeb713f2b817e635f70b":
    raise ValueError("Recette historique modifiée")
text = raw.decode()
for old, new, n in (
    ("e5e285321c0dfda0f10842ae3a4b7f581d075b00", "a9cbdce8908c38ea248e7874cb162c9166383725", 1),
    ("a419c3b953520d7e4a10a2dd74a0ae15193342de", "4899b67aaf4d8aebdb90a8504d49dcb56fc392b1", 1),
    ("$R/../v025-irq82574/campagne.py", "$R/../v025-reservation-oem/q35.py", 2),
):
    if text.count(old) != n:
        raise ValueError(old)
    text = text.replace(old, new)
exec(compile(text, str(source), "exec"), {"__file__": str(source), "__name__": "__main__"})
