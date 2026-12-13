# SPDX-License-Identifier: MIT
"""Éprouver les refus de construction dans l'assemblage contrôlé hors ligne."""
import os
from pathlib import Path
import subprocess as sp
import sys


def main():
    cible = Path(os.environ["CARGO_TARGET_DIR"]).resolve(strict=True)
    racine = Path.cwd() / "novaOS"
    if not (racine.parent / "components/.novacoreutils.json").is_file():
        raise ValueError("assemblage contrôlé attendu")
    if "OS-build" not in cible.parts or not cible.is_dir():
        raise ValueError("cible hors OS-build")
    profil = {(): "ethernet-oem-ferme-ram",
              ("--amont",): "ethernet-oem-amont-ram",
              ("--froid",): "ethernet-oem-froid-ram",
              ("--vues",): "nvme-vues-lab",
              ("--titulaire",): "nvme-titulaire-lab",
              ("--domaine",): "nvme-domaine-lab",
              ("--registre",): "nvme-registre-lab"}[tuple(sys.argv[1:])]
    x86 = "x86_64-unknown-none"
    essais = [("aarch64-unknown-none-softfloat", "", "OEM RAM réservé à Q35"),
              (x86, "voisin-oem-q35", "un seul voisin Q35")]
    for nom in ("live-admission-a8", "photo-decodeurs", "collecte-pci", "vtd-natif-q35",
                "voisin-oem-q35,voisin-nvme", "voisin-oem-q35,voisin-ahci",
                "ethernet-oem-auto-ram", "ethernet-oem-mixte-ram",
                "ethernet-net4-ram", "mmio-temoin-q35", "suite-pcie"):
        essais.append((x86, nom, "Remise fermée incompatible avec "))
    if profil in ("nvme-registre-lab", "nvme-vues-lab", "nvme-titulaire-lab", "nvme-domaine-lab"):
        essais = [("aarch64-unknown-none-softfloat", "", "Registre NVMe réservé à Q35")]
        for nom in ("live-admission-a8", "collecte-pci", "vtd-natif-q35", "voisin-nvme",
                    "voisin-ahci", "ethernet-oem-froid-ram", "ethernet-net4-ram",
                    "net-q35-lab", "suite-pcie"):
            essais.append((x86, nom, "Registre NVMe incompatible avec "))
    if profil == "nvme-domaine-lab":
        essais.append((x86, "ethernet-oem-amont-ram", "Registre NVMe incompatible avec "))
    if profil in ("nvme-titulaire-lab", "nvme-domaine-lab"):
        essais.append((x86, "ethernet-oem-ferme-ram", "Registre NVMe incompatible avec "))
    if profil in ("nvme-vues-lab", "nvme-titulaire-lab", "nvme-domaine-lab"):
        for nom in ("ethernet-oem-ram", "ethernet-oem-auto-ram", "voisin-oem-q35", "thread-probe"):
            essais.append((x86, nom, "Registre NVMe incompatible avec "))
    for arch, autre, motif in essais:
        options = ",".join(filter(None, (profil, autre)))
        r = sp.run(["cargo", "check", "--release", "--locked", "--offline", "--target", arch,
                    "-p", "novaos", "--features", options], cwd=racine, text=True,
                   stdout=sp.PIPE, stderr=sp.STDOUT)
        if not r.returncode or motif not in r.stdout:
            sys.exit(f"Refus non établi {arch} {options}\n{r.stdout}")
        print(arch, options, next(l.strip() for l in r.stdout.splitlines() if motif in l),
              flush=True)


if __name__ == "__main__":
    main()
