# SPDX-License-Identifier: MIT
"""Conserver les observations brutes du lot sans les supports reproductibles."""
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import sys

REV = "b39113fa1681856cbb2a96434941ac2aa20699eb"


def sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def verifier(condition, motif):
    if not condition:
        raise ValueError(motif)


def garder(base, cible):
    q = base / "OS-build/vtd-remise-materielle"
    recu = base / "system/components/.novacoreutils.json"
    elf = q / "cargo/x86_64-unknown-none/release/novaos"
    p = json.loads((q / "provenance.json").read_bytes())
    verifier(p["revision"] == json.loads(recu.read_bytes())["novaOS"] == REV
             and p["recu"] == sha(recu) and p["elf"] == sha(elf), "Entrées de construction")
    fermeture = json.loads((q / "retrait.json").read_bytes())
    verifier(fermeture["copie_supprimee"] and fermeture["verrou_libere"], "Campagne ouverte")
    cible.mkdir()
    shutil.copyfile(recu, cible / "tech.json")
    for nom in ("provenance.json", "retrait.json"):
        shutil.copyfile(q / nom, cible / nom)
    manifests = {}
    for nom, image in p["images"].items():
        src = q / nom
        dst = cible / nom
        dst.mkdir()
        entrees = json.loads((src / "entrees.json").read_bytes())
        fichiers = ["controle.json", "entrees.json", "serie.log", "qemu.log", "ethernet.pcap"]
        if nom == "suite":
            fichiers.append("livraison.pcap")
        for fichier in fichiers:
            shutil.copyfile(src / fichier, dst / fichier)
            verifier(sha(src / fichier) == sha(dst / fichier), fichier)
        artefacts = {n: sha(src / n) for n in ("demarrage.img", "stage/NOVAOS.ELF",
                                                "stage/BOOTX64.EFI", "stage/limine.conf", "sata.raw")}
        verifier(image == entrees["image"] == artefacts["demarrage.img"]
                 and entrees["noyau"] == artefacts["stage/NOVAOS.ELF"]
                 and artefacts["sata.raw"] == json.loads((dst / "controle.json").read_bytes())["sata_sha256"],
                 "Image, noyau ou disque protégé")
        manifests[nom] = artefacts
    (cible / "artefacts.json").write_text(json.dumps(manifests, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    garder(Path(sys.argv[1]), Path(sys.argv[2]))
