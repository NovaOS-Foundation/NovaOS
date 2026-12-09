# SPDX-License-Identifier: MIT
"""Relire les deux ELF et les deux noyaux sans modifier les profils historiques."""
from pathlib import Path
import sys

from tester_implantation_isolation import lire


def verifier(avant, apres):
    # lire exige l'empreinte complète, une inclusion, la séquence exécutable
    # de 88 octets et les positions des deux appels. Quatre refus par ELF.
    a = lire(avant, "isolation", "cuivre")
    b = lire(apres, "cuivre", "isolation")
    if a == b:
        raise ValueError("Le changement de profil doit être justifié")
    print("Deux ELF distincts, mêmes points vérifiés, huit refus")


if __name__ == "__main__":
    verifier(*map(Path, sys.argv[1:]))
