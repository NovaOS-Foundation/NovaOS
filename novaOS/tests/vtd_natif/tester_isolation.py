# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur sur une trace réellement acquise, sans VM."""
from pathlib import Path
import sys

from isolation_q35 import relire


def verifier(texte, niveau):
    bilan = relire(texte, niveau)
    lignes = texte.splitlines()
    def ligne(prefixe):
        return next(x for x in lignes if x.startswith(prefixe)) + "\n"

    proc = ligne("PROC pid=1 ")
    fin = ligne("BAIL fin generation=1 ")
    debut = ligne("BAIL debut profil=TGP ")
    retard = texte.replace(proc, "").replace(fin, fin + proc)
    annulation = ligne("BAIL annulation ram ")
    essais = [
        texte.replace("numero=256 indice=255", "numero=256 indice=0", 1),
        texte.replace("offres=257 porte_tx=0", "offres=257 porte_tx=1", 1),
        texte.replace("numero=257 indice=0", "numero=1 indice=0", 1),
        texte.replace("op=9 phase=Libre", "op=1 phase=Libre", 1),
        texte.replace(annulation, ""),
        texte.replace(annulation, annulation * 2),
        texte.replace("retenus_rx=1", "retenus_rx=0", 1),
        texte.replace("retenus_rx=2", "retenus_rx=0", 1),
        texte.replace("en_vol=3", "en_vol=0", 1),
        texte.replace("ArretIncomplet", "Arret", 1),
        texte.replace("msi=absente", "msi=livree", 1),
        texte.replace("intx=masque", "intx=actif", 1),
        texte.replace("consommateur=1", "consommateur=0", 1),
        texte.replace("ALX t=12", "ALX t=11", 1),
        texte.replace("residu=true", "residu=false", 1),
        texte.replace("op=8 phase=Arret", "op=3 phase=Ferme", 1),
        texte.replace("op=5 phase=Libre", "op=6 phase=Libre", 1),
        texte.replace("op=6 phase=Libre", "op=7 phase=Libre", 1),
        texte + "Panique du noyau\n",
        texte.replace(proc, ""), texte.replace(proc, proc * 2), retard,
        texte.replace(proc, proc.replace(niveau, "Ring0")),
        texte.replace(proc, proc.replace("sortie=12", "sortie=0")),
        texte.replace(debut, debut.replace("distinctes", "communes")),
        texte.replace("mort=revoquee", "mort=inconnue", 1),
        texte.replace("Err(12)", "Ok(128)", 1),
        texte.replace("retenus=4", "retenus=3", 1),
        texte.replace("tiers=refuse", "tiers=admis", 1),
        texte.replace("SMP arret motif=normal", "SMP arret motif=erreur"),
    ]
    for n, contre in enumerate(essais, 1):
        try:
            relire(contre, niveau)
        except ValueError:
            continue
        raise AssertionError(f"Contre-épreuve acceptée {n}")
    print(bilan, len(essais), "altérations refusées")


if __name__ == "__main__":
    verifier(Path(sys.argv[1]).read_text(), sys.argv[2] if len(sys.argv) > 2 else "Ring3")
