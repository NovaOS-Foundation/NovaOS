# SPDX-License-Identifier: MIT
"""Q35 fermé, observation EFI du 82574L émulé sans backend réseau ni ROM."""
import json
import os
from pathlib import Path
import sys

import amont_q35
import ouvertures_q35
from lire_remise_invitee import exiger


NIC = "e1000e,addr=07.0,id=ethernet,romfile=,mac=52:54:00:12:34:56"
DISQUE = "virtio-blk-pci,addr=05.0,drive=bootdisk,disable-modern=on,romfile=,bootindex=1"
TRACES = ("e1000e_tx_descr", "e1000e_rx_descr", "e1000e_irq_msi_notify",
          "e1000e_irq_msix_notify_vec")


def produits(noyau, relais):
    ouvertures_q35.produits(noyau, relais)
    exiger(all(x in noyau for x in (b"AGT bsp graphe ", b"AGT bsp remise ", b"controle-efi"))
           and b" statut_image=" in relais and b" direct=" in relais, "Consommateur ou PE v6 absent")


def selection(noms, mio):
    exiger(mio in (384, 4096) and noms and len(noms) == len(set(noms))
           and set(noms) <= {"amont-ok-tgp", "amont-ok-alx"}, "Sélection agents EFI")
    return noms


def contexte(d, image):
    exiger(d["format_nvs"] == 6 and d["usage_agents"] == "AGT001"
           and d["usage_ouvertures"] == "NICOUV01" and d["usage_dxe"] == "NICDX001"
           and d["image"] == image, "Édition ou image du profil Ethernet fermé")


def verifier_isolement(args):
    # La liste complète des options de ce lanceur est fermée. En particulier
    # aucun backend implicite ni -netdev, aucune ROM ou redirection.
    appareils = [args[i+1] for i, v in enumerate(args[:-1]) if v == "-device"]
    traces = [args[i+1] for i, v in enumerate(args[:-1]) if v == "-trace"]
    options = [v for v in args if v.startswith("-")]
    attendues = ("-machine -global -cpu -smp -m -nodefaults -nic -display -monitor "
                 "-chardev -serial -device -no-reboot -drive -add-fd -add-fd -drive "
                 "-drive -device -qmp -device -trace -trace -trace -trace").split()
    exiger(options == attendues and len(args) == 1 + 2 * len(attendues) - 2
           and args[0] == "qemu-system-x86_64"
           and args[args.index("-nic")+1] == "none"
           and args[args.index("-machine")+1] == "q35,accel=tcg,smm=on,sata=off"
           and args[args.index("-qmp")+1] == "stdio"
           and args[args.index("-chardev")+1].startswith("file,id=remise,path=")
           and appareils == ["isa-debugcon,iobase=0xe9,chardev=remise", DISQUE, NIC]
           and traces == ["enable=" + x for x in TRACES], "Isolation du témoin 82574L")


def isoler(args):
    resultat = args + ["-device", NIC]
    for evenement in TRACES:
        resultat.extend(["-trace", "enable=" + evenement])
    verifier_isolement(resultat)
    return resultat


def main(args):
    os.umask(0o077)
    if len(args) == 2 and args[0] == "relire":
        from lire_agents import relire_serie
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
        oem_q35.campagne(amont_q35.preparer(q, mio, dxe=True, ouvertures=True, agents=True), noms, str(lecteur))
    elif len(args) == 4 and args[0] == "boot" and args[1] in amont_q35.CAS:
        dst = q.f.R / args[1]
        d = json.loads((dst / "entrees.json").read_bytes())
        contexte(d, args[3])
        selection([args[1]], d["memoire_mio"])
        q.demarrer(q.f.charger(False), dst, args[3], args[2], lecteur=lecteur,
                   grand=d["memoire_mio"] == 4096, relais_efi=True, constat_dxe=True, agents=True)
    else:
        raise SystemExit("campagne 384|4096 cas... | relire série")


if __name__ == "__main__":
    main(sys.argv[1:])
