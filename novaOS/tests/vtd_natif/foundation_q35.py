# SPDX-License-Identifier: MIT
"""Campagne privée Foundation. La recette historique reste exécutable à sa révision."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from mesure_foundation import BASE, NOVA, PARTAGE, empreinte, exiger, fermeture, original_inactif
from relire_foundation import CAS, campagne, lire, relire

ICI = Path(__file__).resolve().parent
R = BASE / "OS-build/vtd-remise-materielle"
ADAPT = BASE / "auxiliaires"
BANQUE = R / "inactif/admission.fd"
FICHIERS = {
    "banc.py": ("8d23846e09a2e1a5843fb48246c5b77fa2ef9909485d5f6ac29c89d6820ec43f",
                "23b7373a92ab37430e76aab2c85d036fb1f1fcba8fadd355afb665d47ca36dbe"),
    "observateur.py": ("203e80a0dd4dc50a8f0014bf079f16f8e701a2a141b826195274878601682158",
                       "9bce3dd55992a62ef2186948b51819b99dcaf4f67e9822679ce4cfb6f4107270"),
}


def espace():
    exiger(shutil.disk_usage(BASE).free > 32 << 30, "Réserve disque")
    exiger(BASE.parent.name == "NovaOS" and BASE.parents[1].name == "OS-build"
           and NOVA.parent == BASE / "system" and PARTAGE.resolve(strict=True) == PARTAGE,
           "Disposition Foundation et verrou commun")
    for p in (BASE, R):
        exiger(p.resolve(strict=True) == p and p.stat().st_uid == os.getuid()
               and not p.stat().st_mode & 0o077, "Dossier de campagne privé requis")
    subprocess.run([sys.executable, "-B", NOVA.parent / "components/novacoreutils.py", "check"],
                   check=True)


BANC_QI = "b4d99003e37c8ccd79c2a25429af6990090ba2e7176fd7ba071f031372bb4f9d"


BANC_MSI = "0ad008067be6fe8b2a1282ae5b3577d304310a9a7ebec646b5fef422c2469e14"


def traces_msi(source):
    """Étendre seulement la sélection des traces du banc QI privé vérifié."""
    exiger(empreinte(source) == BANC_QI, "Adaptation QI avant mesure")
    point = b'                    for evenement in ("vtd_inv_desc"'
    ajout = (b'                    if mode in ("multi-msi", "multi-msix"):\n'
             b'                        for nom_trace in ("e1000e_irq_msi_notify_postponed", '
             b'"e1000e_irq_msix_notify_postponed_vec", "apic_deliver_irq"):\n'
             b'                            args += ["-trace", "enable="+nom_trace]\n')
    exiger(source.count(point) == 1, "Emplacement des traces MSI")
    resultat = source.replace(point, ajout + point)
    exiger(empreinte(resultat) == BANC_MSI, "Adaptation des traces MSI")
    return resultat


def charger(preparer, *, qi=False):
    espace()
    if preparer:
        ADAPT.mkdir(mode=0o700)
    exiger(ADAPT.resolve(strict=True) == ADAPT and ADAPT.stat().st_uid == os.getuid()
           and not ADAPT.stat().st_mode & 0o077, "Dossier des auxiliaires")
    for nom, (avant, _) in FICHIERS.items():
        source = ICI / nom
        exiger(empreinte(source.read_bytes()) == avant, "Auxiliaire historique différent")
        if preparer:
            shutil.copyfile(source, ADAPT / nom)
    if preparer:
        subprocess.run(["git", "apply", "--no-index", "--unidiff-zero", ICI / "foundation_q35.patch"],
                       cwd=ADAPT, check=True)
        # Laisser le nom « banc » au module QMP de diagnostic-5e.
        (ADAPT / "banc.py").rename(ADAPT / "banc_courant.py")
    for nom, (_, apres) in FICHIERS.items():
        cible = ADAPT / ("banc_courant.py" if nom == "banc.py" else nom)
        if qi and nom == "banc.py":
            if preparer:
                source = cible.read_bytes()
                exiger(empreinte(source) == apres, "Raccord de base")
                point = b'for evenement in ("vtd_ir_remap_msi"'
                ajout = (b'for evenement in ("vtd_inv_desc","vtd_inv_desc_wait_sw",'
                         b'"vtd_inv_desc_wait_write_fail","vtd_ir_remap_msi"')
                exiger(source.count(point) == 1, "Activation des traces QI")
                cible.write_bytes(source.replace(point, ajout))
            apres = BANC_QI
            if os.environ.get("NOVA_MESURE_MSI") == "1":
                from observer_retrait import MESURE_MSI
                exiger(MESURE_MSI, "Sélection de mesure divergente")
                if preparer:
                    cible.write_bytes(traces_msi(cible.read_bytes()))
                apres = BANC_MSI
        exiger(empreinte(cible.read_bytes()) == apres, "Écart du raccord courant")
    sys.path.insert(0, str(ADAPT))
    import banc_courant
    exiger(Path(banc_courant.__file__) == ADAPT / "banc_courant.py", "Banc différent")
    import observateur
    exiger(Path(observateur.__file__) == ADAPT / "observateur.py", "Observateur différent")
    return banc_courant


def creer(banc, image):
    from mmio import accord
    with banc.qualification(PARTAGE, {}, action="Création unique 5M inactive Foundation"):
        exiger(banc.h(banc.FW.read_bytes()) == banc.FW_SHA, "Firmware OVMF")
        original = original_inactif()["inactif"]
        BANQUE.parent.mkdir(mode=0o700)
        param = dict(magasin=banc.OFF, firmware=banc.FW_SHA, image=image)
        accord(R, "copie-execution-a8", **param)
        banc.verifier_accord("copie-execution-a8", BANQUE, **param)
        with BANQUE.open("xb") as f:
            f.write(original)
        BANQUE.chmod(0o400)
        exiger(BANQUE.read_bytes() == original, "Copie 5M")


def enchainer(banc, images):
    from mmio import accord
    # Le parent transmet uniquement le SHA du journal précédent (OFF au départ).
    # Sous verrou, l'enfant sélectionne et consomme l'accord avec le SHA lu sur disque.
    precedent = banc.OFF
    for mode in CAS:
        accord(R, "initialisation-ovmf-a8", fichier=precedent, firmware=banc.FW_SHA,
               image=images[mode], essai=str(R / mode))
        subprocess.run([sys.executable, "-B", __file__, "demarrer", mode], check=True,
                       env=dict(os.environ, NOVA_CONFINER_BANC="1"))
        precedent = lire(R / mode / "controle.json")["ovmf"]["apres"]["fichier"]
        print(json.dumps(relire(R / mode)), flush=True)


def lancer():
    banc = charger(True)
    elf = R / "cargo/x86_64-unknown-none/release/novaos"
    fermeture(elf)
    images = {}
    for mode in CAS:
        run = R / mode
        run.mkdir(mode=0o700)
        banc.medium(R, run, mode)
        images[mode] = lire(run / "entrees.json")["image"]
    recu = NOVA.parent / "components/.novacoreutils.json"
    provenance = dict(revision=lire(recu)["novaOS"], recu=empreinte(recu.read_bytes()),
                      elf=empreinte(elf.read_bytes()), images=images)
    with (R / "provenance.json").open("x") as f:
        json.dump(provenance, f, indent=2)
    creer(banc, images["msix"])
    try:
        enchainer(banc, images)
    finally:
        banc.retirer(R)
    with (R / "resultats.json").open("x") as f:
        json.dump(campagne(R), f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        lancer()
    elif len(sys.argv) == 3 and sys.argv[1] == "demarrer" and sys.argv[2] in CAS:
        mode = sys.argv[2]
        exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP obligatoire")
        charger(False).executer(R, R / mode, mode)
    else:
        raise SystemExit("Entrée de campagne : foundation_q35.py campagne")
