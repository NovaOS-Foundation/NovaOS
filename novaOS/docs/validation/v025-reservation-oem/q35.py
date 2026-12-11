# SPDX-License-Identifier: MIT
"""Relance de la recette IRQ complète, lecteurs et profils inchangés."""
import hashlib
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "v025-irq82574/campagne.py"
raw = source.read_bytes()
if hashlib.sha256(raw).hexdigest() != "15c222d91208fe90489c0ce02e5a19695d5bf2336e45021b67bb7aa7c82e04e2":
    raise ValueError("Recette historique modifiée")
text = raw.decode()
for old, new, n in (
    ("ef834e2ea041f020f3eba5ad908b073146604091", "653ba30dd3d71415811cbe7c5ec70d9dce998197", 1),
    ("a419c3b953520d7e4a10a2dd74a0ae15193342de", "4899b67aaf4d8aebdb90a8504d49dcb56fc392b1", 1),
    ("$R/../v025-irq82574/campagne.py", "$R/../v025-reservation-oem/q35.py", 2),
):
    if text.count(old) != n:
        raise ValueError(old)
    text = text.replace(old, new)
exec(compile(text, str(source), "exec"), {"__file__": str(source), "__name__": "__main__"})
