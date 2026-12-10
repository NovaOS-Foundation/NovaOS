# SPDX-License-Identifier: MIT
"""Lot 5. Q35, QI, un seul magasin inactif pour la campagne."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import foundation_q35 as f
import observer_bail
import retrait_q35 as ancien
from mesure_foundation import empreinte, exiger
from observer_retrait import CAS, PILOTE, pilote
from relire_foundation import lire

COMPLET = ("multi-reprise", "retard", "multi-neuf", *CAS, "icmp", "udp4", "suite", "delai")
ESSAI = ("retard",)


def profil(nom):
    return "multi-piloteperdu" if nom == "retard" else nom


def charger(preparer):
    banc = f.charger(preparer, qi=True)
    exiger("multi-neuf" not in banc.MULTI, "Collision de profil")
    banc.MULTI = (*banc.MULTI, "multi-neuf", "multi-reprise")
    source = f.ICI / "multidomaines.py"
    cible = f.ADAPT / source.name
    exiger(empreinte(source.read_bytes()) == ancien.AVANT, "Origine multi")
    if preparer:
        shutil.copyfile(source, cible)
        subprocess.run(["git", "apply", "--no-index", "--unidiff-zero",
                        f.ICI / "observer_retrait.patch"], cwd=f.ADAPT, check=True)
        s = cible.read_text().replace("wait=lo>>32,", "wait=lo>>32,page_wait=statut,")
        exiger(empreinte(s.encode()) == ancien.APRES_QI, "Base QI")
        cible.write_text(observer_bail.adapter(s))
    exiger(empreinte(cible.read_bytes()) == "4968e6ab29d9b00e5e429e337a0ea59e8c6938cf73ddb350c82f8645eecc2923", "Adaptation multi lot 5")
    import multidomaines
    exiger(Path(multidomaines.__file__) == cible, "Provenance multi")
    return banc


def disponible():
    liste = subprocess.check_output(["ps", "-axo", "comm"], text=True)
    exiger(liste.strip() and "qemu-system-" not in liste and "qemu-img" not in liste
           and not os.path.lexists(f.PARTAGE / ".qualification-utilitaires-exclusive.lock")
           and shutil.disk_usage(f.BASE).free >= 42 << 30, "Banc indisponible")


def lancer(noms, *, preparer=charger, script=__file__):
    disponible()
    banc = preparer(True)
    elf = f.R / "cargo/x86_64-unknown-none/release/novaos"
    pilote(elf)
    images = {}
    for nom in noms:
        run = f.R / nom
        run.mkdir(mode=0o700)
        banc.medium(f.R, run, profil(nom))
        images[nom] = lire(run / "entrees.json")["image"]
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    ancien.ecrire("provenance.json", dict(revision=lire(recu)["novaOS"],
                  recu=empreinte(recu.read_bytes()), elf=empreinte(elf.read_bytes()),
                  pilote=PILOTE, images=images, profils=noms))
    from mmio import accord
    disponible()
    f.creer(banc, images[noms[0]])
    try:
        precedent = banc.OFF
        for nom in noms:
            disponible()
            run = f.R / nom
            accord(f.R, "initialisation-ovmf-a8", fichier=precedent, firmware=banc.FW_SHA,
                   image=images[nom], essai=str(run))
            subprocess.run([sys.executable, "-B", script, "demarrer", nom], check=True,
                           env=dict(os.environ, NOVA_CONFINER_BANC="1"))
            precedent = lire(run / "controle.json")["ovmf"]["apres"]["fichier"]
            print(nom, "terminé", flush=True)
    finally:
        banc.retirer(f.R)
    disponible()


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] in (["campagne"], ["essai"]):
        lancer(COMPLET if sys.argv[1] == "campagne" else ESSAI)
    elif len(sys.argv) == 3 and sys.argv[1] == "demarrer" and sys.argv[2] in COMPLET:
        exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP")
        charger(False).executer(f.R, f.R / sys.argv[2], profil(sys.argv[2]))
    else:
        raise SystemExit("bail_q35.py campagne | essai")
