# SPDX-License-Identifier: MIT
"""Réemploi borné des recettes validées. Aucun changement de QEMU."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType

ICI = Path(__file__).resolve().parent
BASE = ICI.parent
REV = "e5e285321c0dfda0f10842ae3a4b7f581d075b00"
KERNEL = "a419c3b953520d7e4a10a2dd74a0ae15193342de"
DRIVERS = "e166f119f2294446e3767ccb8ce14d7d8847be97"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


def controle(p, attendu):
    data = p.read_bytes()
    if p.is_symlink() or hashlib.sha256(data).hexdigest() != attendu:
        raise ValueError(p.name)
    return data.decode()


def unique(s, a, b):
    if s.count(a) != 1:
        raise ValueError(a)
    return s.replace(a, b)


def historique():
    p = BASE / "v025-net6/campagne.py"
    source = controle(p, "c6048156f220cc7df5ac3b81a51d43c47bec7f90ef7593de6c8cd7e8c9f1b48f")
    m = ModuleType("lot6")
    m.__file__ = str(p)
    exec(compile(source, str(p), "exec"), m.__dict__)
    m.REV = m.conserver.REV = REV
    return m


def q35():
    m = historique()
    # La spécialisation conserve les empreintes des outils, la vérification des
    # deux ELF et le contrôle de chaque démarrage du lot 5.
    s = (m.BASE / "rejouer.zsh").read_text().split("export PYTHONPATH=")[0]
    for a, b in (
        ("rev=" + m.ancienne, "rev=" + REV),
        ("NOVA_PROFIL_RETRAIT_Q35=bail5", "NOVA_PROFIL_RETRAIT_Q35=irq82574"),
        ("in complet matrice;", "in complet tardif matrice;"),
        ("recette=memoire_bail", 'recette=memoire_bail\n        if [[ $mode == tardif ]]; then recette=tardif_q35; fi'),
        ('"$R/conserver.py"', '"$R/../v025-irq82574/campagne.py" conserver'),
    ):
        s = unique(s, a, b)
    s = unique(s, '    mkdir "$Q"', '    run "$py" -B novaOS/scripts/generate_abi.py --check\n    mkdir "$Q"')
    s += """
export PYTHONPATH=$S/novaOS/tests/ethernet_v1
c=$PREUVES/complet/preuves
t=$PREUVES/tardif/preuves
"$LAB" -B "$V/test_relire_bail.py" "$c" >"$PREUVES/negatifs5"
"$LAB" -B "$V/test_relire_tardif.py" "$t" "$c" >"$PREUVES/negatifs6"
"$LAB" -B "$R/../v025-irq82574/campagne.py" relire "$PREUVES" >"$PREUVES/resultats.json"
"$LAB" -B "$S/$V/lire_avis_82574.py" "$PREUVES" >"$PREUVES/avis.json"
"""
    subprocess.run(["zsh", "-c", s], check=True)


def hotes(action):
    p = BASE / "v025-notifications/campagne.py"
    texte = controle(p, "c905a9fc81191b0fc3e91af8d7f2ce81f0d15d4de08679f661c412fb23dad096")
    m = ModuleType("hotes")
    m.__file__ = str(p)
    exec(compile(texte, str(p), "exec"), m.__dict__)
    m.REV, m.KERNEL, m.DRIVERS = REV, KERNEL, DRIVERS
    m.commande(action, [])


def identites(p):
    d = json.loads(p.read_bytes())
    if len(d) != 10 or (d["novaOS"], d["novaKernel"]["commit"], d["novaDrivers"]["commit"],
                        d["novaNet"]["commit"]) != (REV, KERNEL, DRIVERS, NET):
        raise ValueError("Identités Foundation")


if __name__ == "__main__":
    os.umask(0o077)
    os.environ["NOVA_PROFIL_RETRAIT_Q35"] = "irq82574"
    if sys.argv[1:] == ["campagne"]:
        q35()
    elif sys.argv[1:] in (["preparer"], ["hotes"]):
        hotes(sys.argv[1])
    elif len(sys.argv) == 4 and sys.argv[1] == "conserver":
        historique().conserver.garder(*map(Path, sys.argv[2:]))
    elif len(sys.argv) == 3 and sys.argv[1] == "relire":
        dossier = Path(sys.argv[2])
        for nom in ("complet", "tardif", "matrice"):
            identites(dossier / nom / "preuves/tech.json")
        historique().relire(dossier)
    else:
        raise SystemExit("campagne | preparer | hotes | relire DOSSIER")
