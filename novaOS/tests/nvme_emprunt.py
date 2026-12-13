# SPDX-License-Identifier: MIT
"""Relecture hors ligne des emprunts du seul banc NVMe Q35 en lecture seule."""
import argparse
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from nvme_qemu import IMAGE_BYTES, fnv64, guest_proof, trace_proof
from vtd_edu import require


MODES = {"lecture": 0, "client": 2, "retrait": 3, "absent": None}
# Disque déterministe de sample_image, déjà utilisé par la phase 1.
RAW = "0bdeae2c9e25d26126f1d7ba12e4e9040fdde6879e979632fb09ff68a02e6458"


def lectures(secteur):
    require(secteur in (512, 4096), "géométrie du banc")
    resultat = []
    for offset, taille in ((0, secteur), (IMAGE_BYTES-secteur, secteur), (IMAGE_BYTES//2, 4096)):
        donnees = bytes((37*i + 13*(i >> 8) + 17*(i >> 16) + 91) & 255
                        for i in range(offset, offset+taille))
        resultat.append([offset//secteur, taille//secteur, fnv64(donnees)])
    return resultat


def piece(cellule, nom, empreinte=None):
    data = gzip.decompress(base64.b64decode(cellule["preuves_gzip_base64"][nom], validate=True))
    if empreinte is not None:
        require(sha256(data).hexdigest() == empreinte, nom)
    return data


def affectation(pci, absent):
    candidats = [d for d in pci if (d["bus"], d["slot"], d["function"]) == (0, 6, 0)
                   or d.get("qdev_id") == "nv" or d["class_info"]["class"] == 0x0108]
    require(len(candidats) == (0 if absent else 1), "unicité ou absence du NVMe")
    if absent:
        return None
    d, = candidats
    require((d["bus"], d["slot"], d["function"], d["qdev_id"]) == (0, 6, 0, "nv")
            and (d["id"]["vendor"], d["id"]["device"]) == (0x1b36, 0x10)
            and d["class_info"]["class"] == 0x0108, "fonction PCI vue par QMP")
    # QMP ne donne ici ni l'interface de programmation ni une route NVMe.
    bar, = d["regions"]
    base, taille = bar["address"], bar["size"]
    require(bar["bar"] == 0 and bar["type"] == "memory" and bar["mem_type_64"] is True
            and taille == 16384 and 0 < base <= (1 << 48)-taille and base % taille == 0,
            "BAR0 du profil Q35")
    return base


def contexte(cellule, retenu):
    q = cellule["qmp"]
    require(q["commande_pci"] & 0x406 == 0x402 and q["gsts"] == 0xc4000000 and q["fsts"] == 0,
            "fermeture PCI ou état VT-d")
    tables = q["sha256_tables"]
    noms = {"racine", "contexte", "qi"}
    if retenu:
        noms.update(f"table-{s}" for s in (39, 30, 21, 12))
    require(set(tables) == noms, "tables VT-d conservées")
    pages = {n: struct.unpack("<512Q", piece(cellule, f"nvme-vtd-{n}.bin", h))
             for n, h in tables.items()}
    ctx = pages["contexte"]
    nombre = len(cellule["observations_invite"]["acteurs"])
    require(q["qi_et_wait"] == 1 + nombre*(1 if retenu else 2), "invalidation et WAIT")
    if retenu:
        index = 2*0x30
        require(not any(ctx[:index]+ctx[index+2:]) and ctx[index] & 4095 == 1
                and ctx[index+1] == 0x102, "contexte privé SID 48 DID 1")
        feuilles = [x & 4095 for x in pages["table-12"] if x]
        require(feuilles == [1, 2, 1, 2, 2] == [x["droits"] for x in q["cadres_clients_mappes"]],
                "feuilles conservées")
    else:
        require(not any(ctx) and not q["cadres_clients_mappes"], "contexte après retrait")


def commandes(trace, profil, secteur, attendu):
    # La phase 1 vérifie opcodes et LBA. Rapprocher aussi les CID et CQE de
    # chaque READ entre deux activations, y compris si le pilote n'a rien récolté.
    mesures = trace_proof(trace, profil, secteur, attendu)
    commandes = []
    for ligne in trace.splitlines():
        if ligne.startswith("pci_nvme_mmio_cfg "):
            if ligne.endswith("config=0x460001"):
                commandes.append("debut")
            elif ligne.endswith("config=0x0"):
                commandes.append("fin")
        elif ligne.startswith("pci_nvme_io_cmd "):
            m = re.fullmatch(r"pci_nvme_io_cmd cid (\d+) nsid 0x1 sqid 1 opc 0x2 opname 'NVME_NVM_CMD_READ'", ligne)
            require(m, "commande différente de READ")
            commandes.append(("io", int(m[1])))
        elif ligne.startswith("pci_nvme_read "):
            m = re.fullmatch(r"pci_nvme_read cid (\d+) nsid 1 nlb (\d+) count (\d+) lba 0x([a-f0-9]+)", ligne)
            require(m and int(m[2])*secteur == int(m[3]), "longueur du READ")
            commandes.append(("lecture", int(m[1]), int(m[4], 16), int(m[2])))
        elif ligne.startswith("pci_nvme_enqueue_req_completion ") and " cqid 1 " in ligne:
            m = re.fullmatch(r"pci_nvme_enqueue_req_completion cid (\d+) cqid 1 .+ status 0x0", ligne)
            require(m, "CQE de lecture en erreur")
            commandes.append(("cqe", int(m[1])))
    ordre = []
    donnees = {"lecture": attendu, "retrait": attendu[:1], "client": [], "absent": []}[profil]
    for _ in range(2 if profil == "lecture" else int(profil != "absent")):
        ordre.append("debut")
        for cid, (lba, blocs, _) in enumerate(donnees, 7):
            ordre.extend([("io", cid), ("lecture", cid, lba, blocs)])
            if profil == "lecture" or commandes[-1:] == [("cqe", cid)]:
                ordre.append(("cqe", cid))
        if profil != "retrait":
            ordre.append("fin")
    require(commandes == ordre, "ordre ou identité des lectures et CQE par incarnation")
    return mesures, sum(isinstance(c, tuple) and c[0] == "cqe" for c in commandes)


def sessions(serie, profil, base, acteurs, attendu):
    # La chronologie du noyau est contrôlée séparément du calendrier QEMU.
    marques = ("NVME PCI ", "NVME VT-d ", "NVME emprunt", "NVME isolation ", "NVME acteurs ",
               "NVME capacite ", "NVME retrait ", "NVME quarantaine ", "NVME fermeture ",
               "NVME fin incarnation ", "NVME bilan ", "NVME admission refusee ")
    observe = [l for l in serie.splitlines() if l.startswith(marques)]
    if profil == "absent":
        require(observe == ["NVME admission refusee avant restitution firmware"],
                "activité après refus d'admission")
        return []
    ordre = [f"NVME PCI 0000:00:06.0 1b36:0010 classe=010802 BAR0={base:#x} taille=16384 "
             "PCIe=true MSI=false MSI-X=2 desactivee INTx=masquee SID=48 BME=0"]
    resultat = []
    for epoque, (pid, bloc, client, cpu, bsp, mode) in enumerate(acteurs, 1):
        require(int(mode) == MODES[profil] and all(int(p) > 0 for p in (pid, bloc, client)),
                "profil ou titulaire")
        bail = f"pid={pid} epoque={epoque}"
        ordre.extend([
            f"NVME VT-d SID=48 DID=1 epoque={epoque} feuilles=5 droits=R,W,R,W,W autres=0 service=8 BME=0",
            f"NVME emprunt prepare {bail} segment=0 sid=48 id=00101b36 classe=010802 "
            f"bar={base:#x} etendue=16384 mapping=8192 unite=0xfed90000 largeur=48 did=1 route=inconnue",
            "NVME isolation tables_usager=3 cadres_interdits=13 alias=0",
            f"NVME emprunt actif {bail}",
            f"NVME acteurs pilote={pid} bloc={bloc} client={client} cpu_pilote={cpu} cpu_bsp={bsp} mode={mode}",
        ])
        if profil == "retrait":
            ordre.append("NVME capacite retiree apres doorbell avant collecte")
        ordre.append(f"NVME emprunt avant_fin {bail}")
        if profil == "retrait":
            etat = "quarantaine"
            ordre.append("NVME quarantaine cadres=5 BME=false fermeture_pci=true readmission=false")
        else:
            etat = "retire"
            ordre.append(f"NVME retrait epoque={epoque} controleur=confirme BME=0 contexte=0 "
                         "IOTLB=drain WAIT=confirme pages_restituees=5")
        ordre.append(f"NVME emprunt fin {bail} etat={etat} disponible=false")
        if profil == "lecture":
            ordre.append(f"NVME fin incarnation pid={pid} soumises=3 terminees=3 epingles=8 ipc_pages=0")
        else:
            retenu = profil == "retrait"
            ordre.append("NVME fermeture motif=retrait ou mort du titulaire erreur=None "
                         f"soumises={int(retenu)} terminees=0 expiration=false "
                         f"quarantaine={str(retenu).lower()} retrait_confirme={str(not retenu).lower()}")
        resultat.append({"pilote": int(pid), "bloc": int(bloc), "client": int(client),
                         "epoque": epoque, "fin": etat})
    require(observe == ordre + ["NVME bilan ok=true"], "chronologie ou attribution de l'emprunt")
    phases = serie.split("NVME VT-d SID=")[1:]
    require(len(phases) == len(acteurs), "nombre de phases")
    for phase, (pid, bloc, client, *_) in zip(phases, acteurs):
        for p in (pid, bloc, client):
            sorties = re.findall(rf"^PROC pid={p} niveau=Ring3 pc=0x[0-9a-f]+ sortie=(\d+)$", phase, re.M)
            require(len(sorties) == 1, "processus Ring 3 absent ou répété")
        debut, fin = phase.index("NVME emprunt actif "), phase.index("NVME emprunt avant_fin ")
        actif = phase[debut:fin]
        require(f"DEBUG pid={pid} NVME pilote Ring3 Identify et files pretes" in actif, "pilote effectif")
        if profil == "lecture":
            require(f"DEBUG pid={client} NVME client READ premier dernier page octets exacts "
                    "refus ecriture namespace bornes" in actif, "confirmation du client")
            require(re.findall(r"^DEBUG pid=(\d+) NVME READ fnv64=(\w+)$", actif, re.M)
                    == [(client, h) for _, _, h in attendu], "destinataire de la lecture")
        elif profil == "client":
            require(f"DEBUG pid={client} NVME client sortie apres requete de lecture" in actif,
                    "sortie du client")
        else:
            require(f"DEBUG pid={pid} NVME pilote POLL refuse apres revocation" in phase,
                    "révocation du canal pilote")
    return resultat


def relire(cellule):
    profil, secteur = cellule["profil"], cellule["secteur"]
    require(profil in MODES, "sélection privée lecture seule")
    attendu = lectures(secteur)
    require(cellule["sha256_raw_avant"] == cellule["sha256_raw_apres"] == RAW
            and [list(l) for l in cellule["lecture_hote"]] == attendu, "disque de phase 1")
    serie = piece(cellule, "serie.log", cellule["sha256_serie"]).decode(errors="replace").replace("\r\n", "\n")
    trace = piece(cellule, "trace.log", cellule["sha256_trace"]).decode(errors="replace")
    base = affectation(json.loads(piece(cellule, "pci.json")), profil == "absent")
    hote, cqe = commandes(trace, profil, secteur, attendu)
    invite = guest_proof(serie, profil, cellule["vcpus"], secteur, attendu)
    # La recette retourne certains couples en tuples avant leur sérialisation JSON.
    require(json.dumps([hote, invite], sort_keys=True) ==
            json.dumps([cellule["trace"], cellule["observations_invite"]], sort_keys=True),
            "écart entre pièces et bilan")
    if profil == "absent":
        require(not cellule["qmp"], "domaine malgré l'absence")
    else:
        contexte(cellule, profil == "retrait")
    baux = sessions(serie, profil, base, invite.get("acteurs", []), attendu)
    return {"profil": profil, "vcpus": cellule["vcpus"], "secteur": secteur,
            "sha256_serie": cellule["sha256_serie"], "bar": base, "baux": baux,
            "read_qemu": len(hote["read_lba_nblocs_octets"]), "cqe_read_qemu": cqe,
            "read_client": len(invite.get("fnv64_lus", []))}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bilans", nargs="+", type=Path)
    lignes = []
    for chemin in cli.parse_args().bilans:
        objet = json.loads(chemin.read_bytes())
        lignes.extend(relire(cellule) for cellule in objet.get("cellules", [objet]))
    require(lignes, "aucune cellule")
    print(json.dumps(lignes, indent=2, ensure_ascii=False))
