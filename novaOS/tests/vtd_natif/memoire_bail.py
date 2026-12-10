# SPDX-License-Identifier: MIT
"""Matrice X86 du même noyau. Deux parcours par taille, une seule copie inactive."""
import importlib.util
import os
import subprocess
import sys

import bail_q35 as lot
from bail_q35 import f, exiger, empreinte, lire

TAILLES = (4096, 16384, 32768, 65536, 131072)
MODES = ("multi-reprise", "multi-neuf")
CAS = {f"{m}-{n}": (m, n) for n in TAILLES for m in MODES}


def adapter(n, creer):
    # La source a déjà passé les contrôles historiques et QI. Garder la
    # dérivation séparée, borner la taille et relever la valeur dans la VM.
    source = f.ADAPT / "banc_courant.py"
    exiger(n in TAILLES and empreinte(source.read_bytes()) == f.BANC_QI, "Base ou taille")
    s = source.read_text()
    cle = '"-m","384"'
    point = 'q=regression.live.Qmp(vm)'
    exiger(s.count(cle) == s.count(point) == 1, "Points de mesure")
    s = s.replace(cle, f'"-m","{n}"').replace(point, point + """
                            ram=q.call("query-memory-size-summary")
                            journal["memoire"]=ram
                            require(ram["base-memory"]==""" + str(n << 20) + """
                                    and ram["plugged-memory"]==0,"Mémoire QMP")""")
    cible = f.ADAPT / f"ram_{n}.py"
    if creer:
        with cible.open("xb") as out:
            out.write(s.encode())
    exiger(cible.read_bytes() == s.encode(), "Dérivation mémoire")
    spec = importlib.util.spec_from_file_location(cible.stem, cible)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.MULTI = (*module.MULTI, *MODES)
    return module


def campagne():
    lot.disponible()
    banc = lot.charger(True)
    elf = f.R / "cargo/x86_64-unknown-none/release/novaos"
    lot.pilote(elf)
    for n in TAILLES:
        adapter(n, True)
    images = {}
    for nom, (mode, _) in CAS.items():
        run = f.R / nom
        run.mkdir(mode=0o700)
        banc.medium(f.R, run, mode)
        images[nom] = lire(run / "entrees.json")["image"]
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    lot.ancien.ecrire("provenance.json", dict(revision=lire(recu)["novaOS"],
                      recu=empreinte(recu.read_bytes()), elf=empreinte(elf.read_bytes()),
                      pilote=lot.PILOTE, images=images, profils=list(CAS)))
    from mmio import accord
    lot.disponible()
    f.creer(banc, next(iter(images.values())))
    try:
        precedent = banc.OFF
        for nom in CAS:
            lot.disponible()
            run = f.R / nom
            accord(f.R, "initialisation-ovmf-a8", fichier=precedent, firmware=banc.FW_SHA,
                   image=images[nom], essai=str(run))
            subprocess.run([sys.executable, "-B", __file__, nom], check=True,
                           env=dict(os.environ, NOVA_CONFINER_BANC="1"))
            precedent = lire(run / "controle.json")["ovmf"]["apres"]["fichier"]
            print(nom, "terminé", flush=True)
    finally:
        banc.retirer(f.R)
    lot.disponible()


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        campagne()
    elif len(sys.argv) == 2 and sys.argv[1] in CAS:
        exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP")
        lot.charger(False)
        mode, n = CAS[sys.argv[1]]
        adapter(n, False).executer(f.R, f.R / sys.argv[1], mode)
    else:
        raise SystemExit("memoire_bail.py campagne")
