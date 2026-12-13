# SPDX-License-Identifier: MIT
"""Un seul domaine réseau vide, transport EFI v3, Q35 mono-BSP sans NIC."""
import json
import os
from pathlib import Path
import sys

import amont_q35
import lire_froid_invite as froid
from lire_remise_invitee import exiger


def produits(noyau, relais, acteur):
    amont_q35.produits_v3(noyau, relais)
    exiger(acteur.startswith(b"\x7fELF") and noyau.count(acteur) == 1, "Acteur absent ou ambigu")
    for marque in (b"FROID origine ", b"FROID domaine ", b"FROID suivi ", b"FROID bilan ",
                   b"FROID decision ", b"ENFANT gestion ", b"FERME tiers "):
        exiger(marque in noyau, "Trajet froid incomplet")
    for marque in (b"OEM reserve ", b"FERME depot ", b"OEM publication", b"OEM portal",
                   b"FERME bilan", b"AMONT attache ", b"OEM armement"):
        exiger(marque not in noyau, "Profil avec réservation ou activité")


def selection(noms, mio):
    exiger(noms and mio in (384, 4096), "Sélection explicite")
    cas = froid.selection(noms)
    exiger(mio == 384 or all(c.startswith("froid-ok-") for c in cas), "Point d’adresse")
    return cas


def main(args):
    os.umask(0o077)
    if len(args) == 2 and args[0] == "relire":
        print(json.dumps(froid.relire_serie(Path(args[1])), sort_keys=True))
        return
    sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
    import isolation_q35 as q
    import oem_q35
    lecteur = Path(__file__).resolve()
    elf = q.f.BASE / "iso-x86_64-unknown-none/novaos"
    pe = q.f.BASE / "amont-efi/BOOTX64.EFI"
    acteur = elf.with_name("acteur.elf")
    produits(elf.read_bytes(), pe.read_bytes(), acteur.read_bytes())
    if len(args) > 2 and args[0] == "campagne" and args[1] in ("384", "4096"):
        mio = int(args[1])
        noms = selection(args[2:], mio)
        oem_q35.campagne(amont_q35.preparer(q, mio, froid=True), noms, str(lecteur))
    elif len(args) == 4 and args[0] == "boot" and args[1] in froid.CAS:
        dst = q.f.R / args[1]
        d = json.loads((dst / "entrees.json").read_bytes())
        mio, _ = froid.lancement(d)
        selection([args[1]], mio)
        exiger(d["image"] == args[3] and all(d[p.name] == q.empreinte(p.read_bytes())
               for p in (elf, pe, acteur, q.f.NOVA.parent / "components/.novacoreutils.json")),
               "Écart du produit")
        q.demarrer(q.f.charger(False), dst, args[3], args[2], lecteur=lecteur,
                   grand=mio == 4096, relais_efi=True)
    else:
        raise SystemExit("campagne 384|4096 cas... | relire série")


if __name__ == "__main__":
    main(sys.argv[1:])
