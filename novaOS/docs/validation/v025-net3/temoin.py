# SPDX-License-Identifier: MIT
"""Relecture du profil net2 reconstruit avec les deux verrous candidats."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests/vtd_natif"))
from preuves_net3 import check_boot, read, require, unique_build, digest, PINS


def check(z, system):
    old = read(Path(__file__).resolve().parents[1] / "v025-pcie-voisins/isolation.json")
    receipt = system / "components/.novacoreutils.json"
    h = digest(receipt)
    require(read(receipt)["novaOS"] == PINS["net3"], "révision")
    arm = read(z / "arm/controle.json")
    q = read(z / "q35/controle.json")
    end = read(z / "q35/retrait.json")
    meta = read(z / "q35/entrees.json")
    require(arm["revision"] == meta["revision"] == PINS["net3"], "versions")
    require(arm["recu"] == meta[".novacoreutils.json"] == h, "reçus")
    require(arm["retrait"] and arm["avant"] == arm["apres"] and arm["verrou"]["liberation"], "Arm")
    require(all(arm["controle"][k]["bases"] == dict.fromkeys(("PK","KEK","db","dbx"),"absente")
                for k in ("avant","apres")), "bases Arm")
    require(unique_build(z / "build", 1) == {"acteur.elf":arm["acteur"], "novaos":arm["kernel"],
                                            ".novacoreutils.json":h}, "binaires Arm")
    require(all(meta[k] == v for k,v in unique_build(z / "build", 0).items()), "binaires Q35")
    require(q["verrou_libere"] and end["verrou_libere"] and end["copie_supprimee"]
            and not end["avant_ouverture"], "retrait Q35")
    entry, = end["controles"]
    j = q["ovmf"]
    require(entry["bases_verifiees"] and j["avant"]["bases"] == j["apres"]["bases"] == end["bases"]
            and {"PK","KEK","db","dbx"} <= set(end["bases"]), "bases Q35")
    require(end["original"] == j["avant"]["fichier"] == entry["avant"]
            and j["apres"]["fichier"] == entry["apres"] and j["avant"]["exceptions"] == {}
            and j["apres"]["exceptions"] == dict(certdb="04000000",VendorKeysNv="01"), "variables")
    return dict(q35=check_boot(z / "q35", system, "Ring3", j, "net2", old["q35"]),
                arm=check_boot(z / "arm", system, "EL0", arm, "net2", old["arm"]),
                versions=meta, arm_image=arm["cd"], arm_actor=arm["acteur"], arm_kernel=arm["kernel"])


if __name__ == "__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])), indent=2))
