# SPDX-License-Identifier: MIT
"""Q35 seul, attachement PCIe 2 réel et lot Ethernet RAM. Aucun chemin reçu de la VM."""
import json
import secrets
import struct
import sys
from pathlib import Path
import observation as obs
import voisins

CAS = ("n", "a", "c", "m", "p", "f")
COMPTEURS = ("rd_operations", "rd_bytes", "wr_operations", "wr_bytes", "flush_operations")
REQUETE = struct.Struct("<24Q")
REPONSE = struct.Struct("<8Q")


def exactement(sock, taille):
    b = bytearray()
    while len(b) < taille:
        partie = sock.recv(taille-len(b))
        obs.exige(partie, "UART interrompue")
        b.extend(partie)
    return bytes(b)


def relever(cmd, d, mode):
    # Le QMP et l'UART appartiennent au même sous-processus. Garder la chaîne de
    # l'image (l'AHCI utilise une couche snapshot), le qdev et le node-name exacts.
    blocs = cmd("query-block")
    stats = cmd("query-blockstats")
    pci = voisins.topologie(cmd("query-pci"))
    dev, = [v for v in pci if v[:2] == [6, 0]]
    nv = mode == "nvme"
    obs.exige(dev[2:4] == ([0x1b36, 16] if nv else [0x8086, 0x2922]), "identité PCI")
    bar, = [r[2] for r in dev[4] if r[0] == (0 if nv else 5)]
    sorties = []
    for nom, fichier in (("preuve", "temoin.raw"), ("reserve", "reserve.raw")):
        bloc, = [x for x in blocs if x["device"] == nom]
        stat, = [x for x in stats if x["device"] == nom]
        ins = bloc["inserted"]
        n = ins["node-name"]
        obs.exige(n and stat["node-name"] == n and bloc.get("qdev") and
                  stat.get("qdev") == bloc["qdev"], "attachement QMP ambigu")
        image = ins["image"]
        chaine = [image["filename"]]
        while "backing-image" in image:
            image = image["backing-image"]
            chaine.append(image["filename"])
        obs.exige(str(d/fichier) in chaine, "image synthétique étrangère")
        sorties.append((dict(nom=nom, noeud=n, qdev=bloc["qdev"], chaine=chaine),
                        [stat["stats"][k] for k in COMPTEURS]))
    obs.exige(sorties[0][0]["noeud"] != sorties[1][0]["noeud"], "nœuds confondus")
    return pci, bar, dev[2] << 16 | dev[3], sorties


def observer(d, cmd, uart, mode, cas):
    instance = secrets.randbits(63) + 1
    fixe = precedente = identite = None
    tsc_precedent = 0
    for rang in range(3 if cas in ("a", "c") else 4):
        obs.exige(exactement(uart, 1) == b"V", "mesure privée hors séquence")
        paquet = exactement(uart, REQUETE.size)
        mots = REQUETE.unpack(paquet)
        cmd("stop")
        obs.exige(not cmd("query-status")["running"], "VM non suspendue")
        pci, bar, puce, volumes = relever(cmd, d, mode)
        designation = (pci, [vol[0] for vol in volumes])
        if rang == 0:
            fixe = designation
            identite = mots[:16]
        obs.exige(designation == fixe and mots[:16] == identite and
                  mots[16:21] == (rang, int(mode == "nvme"), 17, bar, instance if rang else 0)
                  and mots[22:] == (48, 3) and mots[8:10] == (8, 0) and
                  mots[2] > 0 and mots[6] != 0xfed90000, "désignation du bail")
        obs.exige((rang == 0 and mots[21] == 0) or mots[21] > tsc_precedent, "horodatage périmé")
        tsc_precedent = mots[21]
        principal, reserve = [vol[1] for vol in volumes]
        obs.exige(reserve == [0]*5, "volume réservé sollicité")
        reponse = b"v" + paquet + REPONSE.pack(instance, *principal, bar, puce)
        injection = None
        if rang == 3 and cas == "p":
            reponse, injection = precedente, "mesure précédente"
        elif rang == 3 and cas == "m":
            reponse, injection = b"?", "mesure non remise"
        elif rang == 3 and cas == "f":
            reponse = b"v" + paquet + REPONSE.pack(instance ^ (1<<63), *reserve, bar, puce)
            injection = "mesure du second volume"
        with (d/f"mesure-{rang}.json").open("x") as f:
            json.dump(dict(instance=instance, rang=rang, mode=mode, requete=mots, pci=pci,
                           volumes=volumes, injection=injection, rendu_uart=reponse.hex()), f)
        cmd("cont")
        uart.sendall(reponse)
        precedente = reponse


def main():
    import retrait
    mode, action, *options = sys.argv[1:]
    obs.exige(mode in ("nvme", "ahci"), "transport")
    if action == "construire":
        import garde
        acteur, = options
        retrait.construire(((3,), garde.compacter), mode, suite=True, acteur=Path(acteur))
        return
    import laboratoire
    obs.exige(action and all(c in CAS for c in action) and not options and
              len(set(action)) == len(action), "sélection explicite")
    prefixe = "hybride_" + mode
    image = retrait.OUT / (prefixe+"-3.efi")
    manifeste = json.loads((retrait.OUT/(prefixe+".json")).read_bytes())
    item = (image, manifeste["images"]["3"]["pe"])
    laboratoire.campagne(retrait.OUT/(prefixe+"-"+action), [item]*len(action),
                         [384]*len(action), vtd=True, scenarios=list(action))


if __name__ == "__main__":
    main()
