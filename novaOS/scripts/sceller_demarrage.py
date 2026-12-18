#!/usr/bin/env python3
"""v0.25.2 — chaîne de démarrage vérifiée.

1. Ajoute à chaque `path:` de limine.conf l'empreinte BLAKE2B du fichier
   (Limine refuse de charger un noyau dont l'empreinte diffère).
2. Inscrit l'empreinte BLAKE2B de limine.conf dans chaque binaire Limine
   (équivalent de `limine enroll-config`) : configuration non modifiable,
   éditeur du menu désactivé. Les binaires embarqués dans une image FAT
   (limine-uefi-cd.bin) sont traités en place, à longueur constante.

Sous Secure Boot, la signature des binaires EFI doit suivre cette étape.
Usage : sceller_demarrage.py RACINE_ESP BINAIRE...
"""
import hashlib
import re
import sys
from pathlib import Path

SIGNATURE = b"++CONFIG_B2SUM_SIGNATURE++"


def main():
    root = Path(sys.argv[1])
    conf = root / "limine.conf"
    texte = conf.read_text()

    def empreinte(m):
        chemin = m.group(2)
        assert chemin.startswith("boot():/") and "#" not in chemin, chemin
        donnees = (root / chemin.removeprefix("boot():/")).read_bytes()
        return f"{m.group(1)}{chemin}#{hashlib.blake2b(donnees).hexdigest()}"

    texte, n = re.subn(r"(?m)^(\s*(?:path|module_path):\s*)(\S+)$", empreinte, texte)
    assert n >= 1, "aucun chemin à sceller"
    conf.write_text(texte)
    somme = hashlib.blake2b(conf.read_bytes()).hexdigest().encode()
    for nom in sys.argv[2:]:
        binaire = Path(nom)
        d = bytearray(binaire.read_bytes())
        positions = [m.start() for m in re.finditer(re.escape(SIGNATURE), d)]
        assert positions, f"signature Limine absente : {nom}"
        for i in positions:
            debut = i + len(SIGNATURE)
            assert d[debut:debut + 128] == b"0" * 128, f"déjà scellé : {nom}"
            d[debut:debut + 128] = somme
        binaire.write_bytes(d)
    print(f"Démarrage scellé : {n} chemin(s), configuration {somme[:16].decode()}…")


if __name__ == "__main__":
    main()
