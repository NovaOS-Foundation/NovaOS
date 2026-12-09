# SPDX-License-Identifier: MIT
"""Rejouer les profils existants avec les lectures Ring 3 du lot de retrait."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import foundation_q35 as f
from mesure_foundation import empreinte, exiger
from observer_retrait import CAS, NOMINAUX, PILOTE, pilote
from relire_foundation import lire
from relire_retrait import campagne

AVANT = "f227f59b424fee34051f40dca9aa67ee557a721f99bd54352109c66d2c066736"
APRES = "315c1790962b0e814127d533eb7d8096279356583cc688fb1bd74e2c2ee3c04f"

APRES_QI = "9bc5b350fc21ac4d562672b598bfb124b7bc3b97599708c7cef79bec10e5d48f"


def charger(preparer, *, qi=False):
    banc = f.charger(preparer, qi=qi)
    source = f.ICI / "multidomaines.py"
    cible = f.ADAPT / source.name
    exiger(empreinte(source.read_bytes()) == AVANT, "Observateur historique")
    if preparer:
        shutil.copyfile(source, cible)
        subprocess.run(["git", "apply", "--no-index", "--unidiff-zero",
                        f.ICI / "observer_retrait.patch"], cwd=f.ADAPT, check=True)
        if qi:
            code = cible.read_bytes()
            point = b"wait=lo>>32,"
            exiger(empreinte(code) == APRES and code.count(point) == 1, "Point QMP du WAIT")
            # Conserver la page déjà lue par QMP, sans accès supplémentaire.
            cible.write_bytes(code.replace(point, point + b"page_wait=statut,"))
    exiger(empreinte(cible.read_bytes()) == (APRES_QI if qi else APRES), "Observateur de retrait")
    import multidomaines
    exiger(Path(multidomaines.__file__) == cible, "Origine du lecteur multi")
    return banc


def ecrire(nom, valeur):
    with (f.R / nom).open("x") as sortie:
        json.dump(valeur, sortie, sort_keys=True, indent=2)
        sortie.write("\n")


def lancer(profils, *, qi=False):
    banc = charger(True, qi=qi)
    commande = "demarrer-acquits" if qi else "demarrer"
    elf = f.R / "cargo/x86_64-unknown-none/release/novaos"
    pilote(elf)
    images = {}
    for mode in profils:
        run = f.R / mode
        run.mkdir(mode=0o700)
        banc.medium(f.R, run, mode)
        images[mode] = lire(run / "entrees.json")["image"]
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    ecrire("provenance.json", dict(revision=lire(recu)["novaOS"],
           recu=empreinte(recu.read_bytes()), elf=empreinte(elf.read_bytes()),
           pilote=PILOTE, images=images, profils=profils))
    from mmio import accord
    f.creer(banc, images[profils[0]])
    try:
        # Comme dans la recette corrigée, seul l'enfant relit la copie sous
        # verrou et consomme l'accord. Le parent enchaîne les journaux.
        precedent = banc.OFF
        for mode in profils:
            run = f.R / mode
            accord(f.R, "initialisation-ovmf-a8", fichier=precedent, firmware=banc.FW_SHA,
                   image=images[mode], essai=str(run))
            subprocess.run([sys.executable, "-B", __file__, commande, mode], check=True,
                           env=dict(os.environ, NOVA_CONFINER_BANC="1"))
            precedent = lire(run / "controle.json")["ovmf"]["apres"]["fichier"]
            print(mode, "contrôle du banc terminé", flush=True)
    finally:
        banc.retirer(f.R)
    ecrire("resultats.json", campagne(f.R))


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        lancer(CAS)
    elif sys.argv[1:] == ["nominaux"]:
        lancer(NOMINAUX)
    elif sys.argv[1:] == ["acquits"]:
        lancer(CAS, qi=True)
    elif (len(sys.argv) == 3 and sys.argv[1] in ("demarrer", "demarrer-acquits")
          and sys.argv[2] in CAS):
        exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP")
        banc = charger(False, qi=sys.argv[1] == "demarrer-acquits")
        banc.executer(f.R, f.R / sys.argv[2], sys.argv[2])
    else:
        raise SystemExit("retrait_q35.py campagne | nominaux | acquits")
