# SPDX-License-Identifier: MIT
"""Relire les réservations PCI du profil privé NVMe Q35 sans lancer de VM."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import superviseur_nvme as historique
from vtd_edu import require


# Géométrie du seul profil Q35, vérifiée par le lecteur historique contre
# query-pci. Les deux pages CPU vues par le noyau ne bornent pas le BAR.
BAR = 16 * 1024
PAGE = 4096
DEMANDES = (("prepare", BAR), ("actif", PAGE), ("avant_fin", 2 * PAGE), ("fin", PAGE))


def bornes(bilan, serie):
    # La série a déjà été confrontée aux preuves QMP et aux processus Ring 3.
    # Le noyau soumet la demande au nom du PID bloc. Ces traces ne prouvent
    # ni une requête IPC de ce client ni une délégation matérielle.
    attendues = []
    acteurs = set()
    for bail in bilan["baux"]:
        pilote, bloc, client = (bail[k] for k in ("pilote", "bloc", "client"))
        groupe = {pilote, bloc, client}
        require(len(groupe) == 3 and groupe.isdisjoint(acteurs), "Rôles ou incarnations confondus")
        acteurs.update(groupe)
        for borne, octets in DEMANDES:
            ligne = f"NVME registre {borne} pid={pilote} epoque={bail['epoque']}"
            if borne == "fin":
                ligne += f" etat={bail['fin']} disponible=false"
            else:
                ligne += f" sid=48 index=0 base={bilan['bar']:#x} etendue={BAR}"
            debut = bilan["bar"] + BAR - octets
            ligne += f" demandeur={bloc} debut={debut:#x} octets={octets} conflit=true"
            if borne != "fin":
                ligne += " maintien=true"
            attendues.append(ligne)

    # Autoriser les messages des autres processus sur le second vCPU.
    lignes = [l for l in serie.splitlines() if l.startswith("NVME ")]
    voisins = [i for i, l in enumerate(lignes) if l.startswith("NVME voisin ")]
    require(len(voisins) == len(attendues) == serie.count("NVME registre"),
            "Nombre de demandes concurrentes")
    for i, attendue in zip(voisins, attendues):
        require(i + 1 < len(lignes) and lignes[i + 1] == attendue,
                "Réservation discordante " + attendue)
    return [lignes[i + 1] for i in voisins]


def mutations(bilans, series, lignes):
    # Copies de texte après vérification des empreintes. Garder fixes les
    # observations historiques indépendantes des lignes du registre.
    nombre = 0

    def essayer(mode, avant, apres):
        nonlocal nombre
        original = series[mode]
        modifie = original.replace(avant, apres, 1)
        require(modifie != original, f"Mutation sans cible {mode} {avant}")
        try:
            bornes(bilans[mode], modifie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Mutation acceptée {mode} {avant}")

    premier, actif, avant, fin, suivant, *_ = lignes["lecture"]
    debut, second = bilans["lecture"]["baux"]
    for champ, faux in (
        ("pid", debut["bloc"]), ("epoque", second["epoque"]), ("sid", 24), ("index", 1),
        ("base", "0x0"), ("etendue", 8192), ("demandeur", debut["pilote"]),
        ("demandeur", debut["client"]), ("conflit", "false"), ("maintien", "false"),
    ):
        essayer("lecture", premier, re.sub(rf" {champ}=\S+", f" {champ}={faux}", premier))
    base = bilans["lecture"]["bar"]
    essayer("lecture", actif, actif.replace(f"{base + BAR - PAGE:#x}", f"{base + PAGE:#x}"))
    essayer("lecture", avant, avant.replace("octets=8192", "octets=4096"))
    essayer("lecture", avant, actif)
    essayer("lecture", premier, "")
    essayer("lecture", actif, f"{actif}\n{actif}")
    essayer("lecture", fin, fin.replace("disponible=false", "disponible=true"))
    essayer("lecture", fin, fin.replace("conflit=true", "conflit=false"))
    essayer("lecture", suivant, premier)
    essayer("lecture", suivant, suivant.replace(f"demandeur={second['bloc']}", f"demandeur={debut['bloc']}"))
    dernier = lignes["retrait"][-1]
    essayer("retrait", dernier, dernier.replace("quarantaine", "retire"))
    essayer("retrait", dernier, dernier.replace("conflit=true", "conflit=false"))
    essayer("retrait", dernier, dernier.replace("disponible=false", "disponible=true"))
    essayer("client", lignes["client"][-1], "")
    essayer("absent", "NVME admission", f"{premier}\nNVME admission")
    return nombre


def relire(dossier):
    # Préserver intégralement les contrôles historiques, notamment le refus
    # de référence Ethernet, les lectures et la borne réelle de retrait.
    historique.relire(dossier)
    bilans, series, lignes = {}, {}, {}
    for mode in historique.MODES:
        cellule = json.loads((dossier / mode / "bilan.json").read_bytes())
        bilan, _ = historique.verifier(mode, cellule)
        bilans[mode] = bilan
        series[mode] = historique.piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
        lignes[mode] = bornes(bilan, series[mode])
        print(mode, "conflits vérifiés", len(lignes[mode]))
    require([len(lignes[m]) for m in historique.MODES] == [8, 4, 4, 0],
            "Deux baux en lecture, un en retrait, un en sortie client et aucun sans contrôleur")
    nombre = mutations(bilans, series, lignes)
    print("Registre PCI Q35, 12 conflits avec maintien du bail et 4 après sa fermeture.")
    print(nombre, "mutations du registre rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    relire(cli.parse_args().q35)
