# SPDX-License-Identifier: MIT
"""Rapprochement descriptif de deux acquisitions distinctes. Journal privé."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys

PCI = Path(__file__).resolve().parents[1] / "ethernet_pci"
sys.path.insert(0, str(PCI))
from population_partage import produire
from relire_dmar_prive import table

CAS = ("hardware::physical_dma::natif::reservation_cas::transition::"
       "continuite_efi::prise_froide::dynabook::deux_acquisitions_sans_origine")


def verifier(archives, executables):
    # Revalider la projection déjà utilisée par le témoin commun, y compris
    # sa partie MSI. Seules les lignes TGP alimentent le contrôle à froid.
    with redirect_stdout(StringIO()) as contenu:
        produire(archives / "v025-r05-physique")
    if contenu.getvalue().encode() != (PCI / "population_partage.txt").read_bytes():
        raise ValueError("Écart de projection R05")
    dmar = table(archives / "inventaires-vtd-20261201/dynabook-tecra-a50-j.zip")
    for cpu, mode in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        sortie = subprocess.run(
            ["/usr/bin/arch", mode, executables / cpu, "--ignored", "--exact",
             CAS, "--nocapture"], input=dmar, stdout=subprocess.PIPE, check=True,
        ).stdout.decode()
        print(cpu, sortie, flush=True)
        if "1 passed; 0 failed" not in sortie or sortie.count("TGP archives ") != 1:
            raise ValueError("Contrôle à froid non exécuté")


if __name__ == "__main__":
    verifier(*map(Path, sys.argv[1:]))
