# SPDX-License-Identifier: MIT
"""Relire hors ligne les deux passages de l’alias CPU NVMe sur Q35."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registre_nvme as registre
from superviseur_nvme import MODES, piece, verifier
from vtd_edu import require


VIERGE = "NVME etat initial CC=0x0 CSTS=0x0 AQA=0x0 ASQ=0x0 ACQ=0x0 vierge=true"
CONSERVER = "ALIAS NVME phase=Domaine geste=conserver sid=48 index=0 maintien=2 incertain=false"
# Repères déjà contrôlés dans les lecteurs d'emprunt et de réservation.
REPERES = ("NVME PCI ", "NVME VT-d ", "NVME registre avant_fin ", "NVME registre fin ",
           "NVME retrait ", "NVME quarantaine ", "NVME fin incarnation ",
           "NVME fermeture ", "NVME ressources ")


def sequence(bilan, serie):
    # La base vient de query-pci. Ce profil seul autorise les deux premières
    # pages de 4 Kio. Les adresses virtuelles et la clé restent dans le noyau.
    def pages(phase, geste):
        resultat = []
        for i in ((0, 1) if geste == "map" else (1, 0)):
            pa = bilan["bar"] + i * 4096
            restant = i + 1 if geste == "map" else i
            resultat.append(f"ALIAS NVME phase={phase} geste={geste} sid=48 index=0 page={i} "
                            f"pa={pa:#x} octets=4096 confirme=true maintien={restant} incertain=false")
        return resultat

    mode = bilan["profil"]
    alias = [l for l in serie.splitlines() if l.startswith("ALIAS NVME ")]
    require(serie.count("ALIAS NVME") == len(alias), "Marque d'alias hors ligne")
    if mode == "absent":
        require(not alias and not bilan["baux"] and bilan["bar"] is None, "Alias sans contrôleur")
        return []

    attendus = [
        *pages("Admission", "map"), VIERGE, "NVME PCI ", *pages("Admission", "unmap"),
        "gestionnaire refus", "gestionnaire accord", *pages("Domaine", "map"), VIERGE,
    ]
    for bail in bilan["baux"]:
        attendus.extend([VIERGE, "NVME VT-d ", "NVME registre avant_fin "])
        if bail["fin"] == "quarantaine":
            attendus.extend([CONSERVER, "NVME quarantaine "])
        else:
            attendus.append("NVME retrait ")
        attendus.extend(["NVME registre fin ",
                         "NVME fin incarnation " if mode == "lecture" else "NVME fermeture "])
    if mode != "retrait":
        attendus.extend(pages("Domaine", "unmap"))
    attendus.append("NVME ressources ")

    observes = []
    for ligne in serie.splitlines():
        if ligne.startswith(("ALIAS NVME ", "NVME etat initial ")):
            observes.append(ligne)
        elif ligne.startswith(REPERES):
            observes.append(next(r for r in REPERES if ligne.startswith(r)))
        elif ligne.startswith(("PROC pid=1 ", "PROC pid=2 ")):
            # Deux appels ordinaires du gestionnaire Ring 3, avec SID
            # discordant puis concordant, entre discover et Domain::new.
            acteur = re.fullmatch(r"PROC pid=([12]) niveau=Ring3 pc=0x[0-9a-f]+ sortie=(\d+)", ligne)
            require(acteur and acteur.groups() in (("1", "5"), ("2", "0")), "Sortie du gestionnaire")
            observes.append("gestionnaire refus" if acteur[1] == "1" else "gestionnaire accord")

    require(len(observes) == len(attendus), f"Nombre de bornes de projection {mode}")
    for i, (vu, voulu) in enumerate(zip(observes, attendus)):
        require(vu == voulu, f"{mode}, borne {i}, attendu {voulu}, obtenu {vu}")
    return alias


def mutations(bilans, series, alias):
    # Les preuves originales sont déjà vérifiées. Altérer uniquement la
    # copie du texte et maintenir fixes les autres observations, dont QMP.
    nombre = 0

    def essayer(mode, avant, apres):
        nonlocal nombre
        original = series[mode]
        modifie = original.replace(avant, apres, 1)
        require(modifie != original, f"Mutation sans cible {mode} {avant}")
        try:
            sequence(bilans[mode], modifie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Mutation acceptée {mode} {avant}")

    debut, page1, _, retour, domaine, _, retrait1, retrait0 = alias["lecture"]
    for champ, faux in (
        ("phase", "Domaine"), ("geste", "unmap"), ("sid", "24"), ("index", "1"),
        ("page", "1"), ("pa", "0x0"), ("octets", "8192"), ("confirme", "false"),
        ("maintien", "2"), ("incertain", "true"),
    ):
        essayer("lecture", debut, re.sub(rf" {champ}=\S+", f" {champ}={faux}", debut))
    for delta in (0x2000, 0x3000):
        pa = bilans["lecture"]["bar"] + delta
        essayer("lecture", page1, re.sub(r" pa=\S+", f" pa={pa:#x}", page1))
    essayer("lecture", retour, "")
    essayer("lecture", retour, retour.replace("maintien=0", "maintien=1"))
    essayer("lecture", domaine, debut)
    essayer("lecture", domaine, f"{domaine}\n{domaine}")
    essayer("lecture", domaine, domaine.replace("confirme=true", "confirme=false"))
    essayer("lecture", retrait1, retrait0)
    essayer("lecture", retrait0, retrait0.replace("incertain=false", "incertain=true"))
    essayer("lecture", retrait0, retrait0.replace("confirme=true", "confirme=false"))
    essayer("lecture", VIERGE, VIERGE.replace("vierge=true", "vierge=false"))
    essayer("lecture", "PROC pid=2 ", "PROC pid=1 ")
    essayer("lecture", "NVME fin incarnation ", f"{retrait1}\n{retrait0}\nNVME fin incarnation ")
    # Même nombre et même ordre des lignes d'alias. Seule leur position
    # vis-à-vis du gestionnaire ou de la fin de session change.
    lignes = series["lecture"].splitlines()
    for avant, repere in ((retour, "PROC pid=1 "), (domaine, "PROC pid=2 "),
                          (retrait1, "NVME fin incarnation ")):
        autre = lignes.copy()
        indice = next(i for i, l in enumerate(lignes) if l.startswith(repere))
        position = lignes.index(avant)
        autre[position], autre[indice] = autre[indice], autre[position]
        essayer("lecture", series["lecture"], "\n".join(autre))
    essayer("client", retrait0, "")
    essayer("client", retrait1, CONSERVER)
    essayer("retrait", CONSERVER, "")
    essayer("retrait", CONSERVER, CONSERVER.replace("maintien=2", "maintien=0"))
    essayer("retrait", CONSERVER, CONSERVER.replace("incertain=false", "incertain=true"))
    essayer("retrait", CONSERVER, f"{retrait1}\n{retrait0}")
    essayer("absent", "NVME admission", f"{debut}\nNVME admission")
    return nombre


def relire(dossier):
    registre.relire(dossier)
    bilans, series, alias = {}, {}, {}
    for mode in MODES:
        cellule = json.loads((dossier / mode / "bilan.json").read_bytes())
        bilan, _ = verifier(mode, cellule)
        bilans[mode] = bilan
        series[mode] = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
        alias[mode] = sequence(bilan, series[mode])
        poses, retraits, gardes = (sum(f"geste={g} " in l for l in alias[mode])
                                   for g in ("map", "unmap", "conserver"))
        print(mode, "pages posées / retirées / conservées", poses, retraits, 2 * gardes)
    nombre = mutations(bilans, series, alias)
    print(nombre, "mutations d'alias rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    relire(cli.parse_args().q35)
