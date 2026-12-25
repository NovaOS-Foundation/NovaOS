# SPDX-License-Identifier: MIT
"""Rejouer les témoins inchangés de PCIe 2 sur la révision mesurée."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
BASE = ICI.parent / "v025-pcie-autonome"
REV = "34275a0c8acf09265246a26d157ada38e5a36a81"
KERNEL = "4a5d294a654b3bebbdd731ca517b6f25d7015f4f"
RECETTE = "289dd769994170b4ee473d06992990b14a3e71e4d6cf644df923af20d721b555"


def executer():
    # Réutiliser les blocs entiers, y compris les contrôles du banc.
    # Les campagnes de matrice stockage et de prétransfert ont leur propre preuve.
    brut = (BASE / "rejouer.zsh").read_bytes()
    if hashlib.sha256(brut).hexdigest() != RECETTE:
        raise ValueError("Recette PCIe 2 différente")
    # 1–81 initialisation et stockage, 98–130 isolation, 133–fin contrôles hôtes.
    lignes = brut.decode().splitlines(keepends=True)
    texte = "".join(lignes[:81] + lignes[97:130] + lignes[132:])
    texte = texte.replace(lignes[25], f"rev={REV}\n")
    texte = texte.replace("for action in campagne matrice;", "for action in campagne;")
    # Les deux seuls écarts admis dans V sont des lecteurs hors ligne.
    # L'assemblage exécuté utilise intégralement REV, y compris ses lecteurs.
    texte = texte.replace(lignes[40], lignes[40].rstrip() +
                          ' ":(exclude)$V/relire_bail.py" ":(exclude)$V/test_relire_bail.py"\n')
    subprocess.run(["zsh", "-c", texte], check=True)


def verifier(a):
    sys.path.insert(0, str(BASE))
    import relire

    # Les lecteurs historiques vérifient ces deux identités dans les reçus.
    relire.REV = REV
    relire.KERNEL = KERNEL
    import temoins

    recu = relire.sha((a / "tech.json").read_bytes())
    resultats = {m: relire.fichier(a, m, "campagne") for m in ("nvme", "ahci")}
    for m in ("q35", "arm"):
        resultats[m] = temoins.ethernet(a, m, recu)
    print(json.dumps(resultats, indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:] == ["executer"]:
        executer()
        verifier(Path(os.environ["PREUVES"]))
    elif len(sys.argv) == 3 and sys.argv[1] == "relire":
        verifier(Path(sys.argv[2]))
    else:
        raise SystemExit("executer | relire DOSSIER")
