# SPDX-License-Identifier: MIT
"""Relire hors ligne les bornes du superviseur NVMe du profil Q35 en lecture seule."""
import argparse
import copy
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nvme_emprunt import piece, relire as emprunt
from nvme_emprunt_test import remplacer
from vtd_edu import require


MODES = ("lecture", "retrait", "client", "absent")
BORNES = ("prepare", "actif", "avant_fin", "fin")


def configuration(mode, commande):
    def arguments(option):
        return [v for k, v in zip(commande, commande[1:]) if k == option]

    require(commande[0] == "qemu-system-x86_64" and arguments("-machine") == ["pc-q35-11.1,smm=on"]
            and arguments("-smp") == ["2"] and arguments("-m") == ["256M"]
            and arguments("-nic") == ["none"] and not {"-net", "-netdev"}.intersection(commande),
            "Profil Q35 sans réseau")
    appareils = ["ide-cd", "intel-iommu"]
    if mode != "absent":
        appareils.extend(["nvme", "nvme-ns"])
    require([d.split(",")[0] for d in arguments("-device")] == appareils,
            "Sélection des périphériques du banc")
    disques = arguments("-drive")
    cd = "lecture" if mode == "absent" else mode
    require(len(disques) == (3 if mode == "absent" else 4)
            and disques[2].startswith("if=none,id=cd,format=raw,media=cdrom,readonly=on,file=")
            and disques[2].endswith(f"/{cd}.iso")
            and (mode == "absent" or re.fullmatch(r"if=none,id=source,format=raw,readonly=on,file=[^,]+",
                                                  disques[3])), "Support de lecture")
    traces = arguments("-trace")
    for nom in ("io_cmd", "read", "write", "flush_ns", "enqueue_req_completion"):
        require(traces.count("enable=pci_nvme_" + nom) == 1, "Trace NVMe " + nom)


def bornes(bilan, serie):
    # Le lecteur de 207e9ce6 a déjà confronté les emprunts aux processus,
    # au contexte VT-d, aux accès du client et aux observations de QEMU.
    # Les PID et les époques restent locaux à cette unique exécution.
    attendues = []
    for bail in bilan["baux"]:
        identite = f"pid={bail['pilote']} epoque={bail['epoque']}"
        for borne in BORNES:
            debut = f"NVME voisin {borne} {identite}"
            if borne == "fin":
                suite = f"etat={bail['fin']} disponible=false reference=false"
            else:
                # BAR0 et taille vus par QMP. Les deux pages CPU et les
                # manques de la référence ne sont observés que par le noyau.
                suite = (f"segment=0 sid=48 id=00101b36 classe=010802 bar={bilan['bar']:#x} "
                         "etendue=16384 mapping=8192 unite=0xfed90000 largeur=48 did=1 "
                         "titres=false affectation=false origine=false route=false "
                         "motif=TitresAbsents reference=false")
            attendues.append(f"{debut} {suite}")

    # Deux vCPU. Les messages des autres processus peuvent être intercalés.
    lignes = [l for l in serie.splitlines() if l.startswith("NVME ")]
    indices = [i for i, l in enumerate(lignes) if l.startswith("NVME emprunt ")]
    require(len(indices) == serie.count("NVME voisin") == len(attendues), "Nombre de bornes")
    for i, attendue in zip(indices, attendues):
        require(i + 1 < len(lignes) and lignes[i + 1] == attendue, "Borne discordante " + attendue)

    if not attendues:
        require(all(l.startswith("NVME admission ") for l in lignes)
                and " NVME READ " not in serie, "Activité sans bail")
    else:
        # Huit cadres de service, plus cinq conservés dans le seul cas retrait.
        final = 13 if bilan["profil"] == "retrait" else 8
        require(serie.count("NVME ressources ") == 1
                and lignes[-2:] == [f"NVME ressources initial=0 final={final} vcpus=2",
                                    "NVME bilan ok=true"], "Ressources de fin")
    return [lignes[i + 1] for i in indices]


def verifier(mode, cellule):
    require((cellule["profil"], cellule["secteur"], cellule["vcpus"]) == (mode, 512, 2),
            "Sélection et géométrie")
    bilan = emprunt(cellule)
    serie = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
    lignes = bornes(bilan, serie)
    require(cellule["trace"]["write"] == cellule["trace"]["flush"] == 0, "Écriture ou FLUSH")
    # Une complétion déjà mise en file par QEMU ne prouve ni sa récolte ni
    # sa livraison. La révocation du canal pilote intervient après le dépôt.
    if mode == "retrait":
        require(bilan["cqe_read_qemu"] in (0, 1) and bilan["read_client"] == 0,
                "Complétion ou livraison après révocation")
    if mode == "client":
        client = bilan["baux"][0]["client"]
        require(re.search(rf"^PROC pid={client} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0\r?$", serie, re.M),
                "Sortie du client")
    return bilan, lignes


def mutations(cellules, commandes, lignes):
    # Toutes les altérations portent sur des copies en mémoire. Recalculer
    # l'empreinte pour vérifier le contenu au-delà de l'intégrité de la pièce.
    nombre = 0

    def essayer(mode, ancien, nouveau, nom="serie.log"):
        nonlocal nombre
        copie = copy.deepcopy(cellules[mode])
        brut = piece(copie, nom)
        autre = brut.replace(ancien.encode(), nouveau.encode(), 1)
        require(autre != brut, f"Mutation sans cible {mode} {ancien}")
        remplacer(copie, nom, autre)
        try:
            verifier(mode, copie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Mutation acceptée {mode} {ancien}")

    debut, actif, avant, fin, seconde, *_ = lignes["lecture"]
    for champ, faux in (
        ("pid", "0"), ("segment", "1"), ("sid", "24"), ("id", "00011e0f"),
        ("classe", "010000"), ("bar", "0x0"), ("etendue", "8192"), ("mapping", "16384"),
        ("unite", "0x0"), ("largeur", "32"), ("did", "2"), ("titres", "true"),
        ("affectation", "true"), ("origine", "true"), ("route", "true"),
        ("motif", "Route"), ("reference", "true"),
    ):
        essayer("lecture", debut, re.sub(rf" {champ}=\S+", f" {champ}={faux}", debut))
    # Formes diagnostiques d'un constat indisponible, favorable ou discordant.
    essayer("lecture", debut, "NVME voisin prepare disponible=false")
    essayer("lecture", actif, "NVME voisin actif reference=true")
    essayer("lecture", avant, "NVME voisin avant_fin concordance=false motif=TitresAbsents")
    essayer("lecture", fin, fin.split(" disponible=")[0] + " disponible=true")
    essayer("lecture", seconde, seconde.replace("epoque=2", "epoque=1"))
    essayer("lecture", seconde, debut)
    essayer("lecture", actif, "")
    essayer("lecture", actif, f"{actif}\n{actif}")
    essayer("lecture", avant, actif)
    essayer("lecture", fin, fin.replace("disponible=false", "disponible=true"))
    essayer("lecture", "NVME READ fnv64=", "NVME READ invalide=")
    essayer("lecture", "completion cid 8 cqid 1", "completion cid 7 cqid 1", "trace.log")
    for opcode in ("0x1", "0x0"):
        essayer("lecture", "sqid 1 opc 0x2", f"sqid 1 opc {opcode}", "trace.log")
    dernier = lignes["retrait"][-1]
    essayer("retrait", dernier, dernier.replace("quarantaine", "retire"))
    essayer("retrait", dernier, dernier.replace("reference=false", "reference=true"))
    essayer("retrait", "final=13", "final=8")
    client = cellules["retrait"]["observations_invite"]["acteurs"][0][2]
    empreinte = cellules["retrait"]["lecture_hote"][0][2]
    essayer("retrait", "NVME fermeture", f"DEBUG pid={client} NVME READ fnv64={empreinte}\nNVME fermeture")
    dernier = lignes["client"][-1]
    essayer("client", dernier, dernier.replace("retire", "quarantaine"))
    essayer("client", "NVME client sortie", "NVME client sans sortie")
    essayer("absent", "NVME admission refusee", f"{debut}\nNVME admission refusee")

    commande = commandes["lecture"]
    for autre in ([v.replace("readonly=on", "readonly=off") if "id=source," in v else v
                   for v in commande], [v for v in commande if v != "enable=pci_nvme_write"]):
        try:
            configuration("lecture", autre)
        except ValueError:
            nombre += 1
            continue
        raise ValueError("Support inscriptible ou trace WRITE manquante accepté")
    return nombre


def relire(dossier):
    cellules, commandes, lignes = {}, {}, {}
    for mode in MODES:
        racine = dossier / mode
        commandes[mode] = json.loads((racine / "commande.json").read_bytes())
        configuration(mode, commandes[mode])
        cellules[mode] = json.loads((racine / "bilan.json").read_bytes())
        bilan, lignes[mode] = verifier(mode, cellules[mode])
        print(mode, "READ / CQE QEMU / lectures client", bilan["read_qemu"],
              bilan["cqe_read_qemu"], bilan["read_client"], "baux", bilan["baux"])
    nombre = mutations(cellules, commandes, lignes)
    ensemble = [l for mode in MODES for l in lignes[mode]]
    refus, retraits, quarantaines = (sum(champ in l for l in ensemble)
                                     for champ in ("motif=TitresAbsents", "etat=retire", "etat=quarantaine"))
    require((refus, retraits, quarantaines) == (12, 3, 1), "Bilan des emprunts")
    print(f"TitresAbsents={refus} retraits={retraits} quarantaines={quarantaines} références Ethernet=0")
    print("Sans contrôleur, aucune observation de bail.")
    print(nombre, "mutations rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    relire(cli.parse_args().q35)
