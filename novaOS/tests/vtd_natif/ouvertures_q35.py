# SPDX-License-Identifier: MIT
"""Utilisateurs EFI du disque de démarrage, édition v5. Aucun rôle dans l'accord réseau."""
import json
import os
from pathlib import Path
import sys

import amont_q35
import dxe_q35
from lire_remise_invitee import exiger


def produits(noyau, relais):
    dxe_q35.produits(noyau, relais)
    exiger(b"OUV bsp motif=" in noyau and b" observateur=" in noyau, "Consommateur ouvertures")
    exiger(b" images=" in relais and b" controleur=" in relais and b" nombres=" in relais,
           "Producteur ouvertures")



def selection(noms, mio):
    modes = ("ok", "concurrent", "retrait-retour") if mio == 384 else ("ok",)
    admis = [f"amont-{mode}-{famille}" for mode in modes for famille in ("tgp", "alx")]
    exiger(mio in (384, 4096) and noms and len(noms) == len(set(noms))
           and set(noms) <= set(admis), "Sélection ouvertures")
    return noms


def main(args):
    os.umask(0o077)
    if len(args) == 2 and args[0] == "relire":
        from lire_ouvertures import relire_serie
        print(json.dumps(relire_serie(Path(args[1]))))
        return
    sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
    import isolation_q35 as q
    import oem_q35
    lecteur = Path(__file__).resolve()
    if len(args) > 2 and args[0] == "campagne" and args[1] in ("384", "4096"):
        mio = int(args[1])
        noms = selection(args[2:], mio)
        produits((q.f.BASE / "iso-x86_64-unknown-none/novaos").read_bytes(),
                 (q.f.BASE / "amont-efi/BOOTX64.EFI").read_bytes())
        oem_q35.campagne(amont_q35.preparer(q, mio, dxe=True, ouvertures=True), noms, str(lecteur))
    elif len(args) == 4 and args[0] == "boot" and args[1] in amont_q35.CAS:
        dst = q.f.R / args[1]
        d = json.loads((dst / "entrees.json").read_bytes())
        exiger(d["format_nvs"] == 5 and d["usage_ouvertures"] == "OUV001"
               and d["usage_dxe"] == "DXE001"
               and d["image"] == args[3], "Édition ou image ouvertures")
        selection([args[1]], d["memoire_mio"])
        q.demarrer(q.f.charger(False), dst, args[3], args[2], lecteur=lecteur,
                   grand=d["memoire_mio"] == 4096, relais_efi=True, constat_dxe=True)
    else:
        raise SystemExit("campagne 384|4096 cas... | relire série")


if __name__ == "__main__":
    main(sys.argv[1:])
