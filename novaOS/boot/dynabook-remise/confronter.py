# SPDX-License-Identifier: MIT
"""Relire la table privée isolément et les témoins publics avec 5U."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import os
import runpy
import subprocess as sp
import sys

ICI = Path(__file__).resolve().parent
OS = ICI.parents[1]
TABLE = runpy.run_path(str(OS / "tests/ethernet_pci/relire_dmar_prive.py"))["table"]


def verifier(archives, sortie):
    if "OS-build" not in sortie.resolve().parts:
        raise ValueError("Sortie hors OS-build")
    with redirect_stdout(StringIO()):
        archive = TABLE(archives / "inventaires-vtd-20261201/dynabook-tecra-a50-j.zip")
    for cpu, cible in (("arm64", "aarch64"), ("x86_64", "x86_64")):
        arch = ["/usr/bin/arch", "-" + cpu]
        hote = sortie / ("hote-" + cpu)
        rust = [os.environ["RUSTC"], "--edition=2024", "--target", cible + "-apple-darwin"]
        lib = sortie / ("libnovaos_vtd_multi_" + cpu + ".rlib")
        exe = sortie / ("commun-" + cpu)
        sp.run([*rust, "--crate-name", "novaos_vtd_multi", "--crate-type", "rlib",
                OS / "boot/diagnostic-5u/lib.rs", "-o", lib], check=True)
        sp.run([*rust, "--extern", f"novaos_vtd_multi={lib}",
                ICI / "commun.rs", "-o", exe], check=True)
        with (sortie / ("accord-" + cpu)).open("xb") as f:
            sp.run([*arch, hote, "--dmar"], input=archive, stdout=f, check=True)
            sp.run([*arch, exe, sortie / ("c-" + cpu)], stdout=f, check=True)
        print((sortie / ("accord-" + cpu)).read_text(), end="")


if __name__ == "__main__":
    verifier(*map(Path, sys.argv[1:]))
