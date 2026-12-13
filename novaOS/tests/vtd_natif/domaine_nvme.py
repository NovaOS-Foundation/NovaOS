# SPDX-License-Identifier: MIT
"""Relire le domaine Ethernet du modèle RAM et son voisin NVMe dans la même série Q35."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coexistence_nvme as coex
from superviseur_nvme import MODES, bornes, piece, verifier
from vtd_edu import require


# Candidat mesuré puis livré en 6439a1ef. L'édition « pertes » est sa
# propre référence, même si les commandes sont celles du profil lecture.
MANIFESTE = "ff40ea359d855e5a0780797b91d2b0c878405568e90b24a739638673e2addad1"
MESURE = "e6fbb86f536442b915d842fc7c46e3fa4cede97b"
CAS = (*MODES, "pertes")
VIDE = ("pages=0 arbre=0 feuilles=0 traductions=0 emprunt=false moteurs=false "
        "did_present=false route=false irq=false destination=false")


def reference(archive):
    manifeste = (archive / "MANIFESTE").read_bytes()
    require(sha256(manifeste).hexdigest() == MANIFESTE, "Manifeste du lot 6439a1ef")
    index = {p: s for s, p in (l.split("  ", 1) for l in manifeste.decode().splitlines())}

    def lire(nom):
        chemin = "q35/" + nom + ".json"
        data = (archive / chemin).read_bytes()
        require(sha256(data).hexdigest() == index[chemin], nom)
        return json.loads(data)

    entrees = lire("entrees")
    require(entrees["revision"] == MESURE and set(entrees["acteurs"]) == coex.ACTEURS | {"titulaire"},
            "Provenance des cinq acteurs de référence")
    return entrees["acteurs"], {cas: lire(cas + "/bilan") for cas in CAS}


def stockage(cas, cellule):
    bilan, _ = verifier("lecture" if cas == "pertes" else cas, cellule)
    serie = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
    # Les adresses de tables, les PID et la chronologie d'une complétion
    # déjà soumise lors d'une révocation peuvent changer entre deux boots.
    qmp = dict(cellule["qmp"])
    if qmp:
        qmp["sha256_tables"] = sorted(qmp["sha256_tables"])
    observ = cellule["observations_invite"]
    ressources = [l for l in serie.splitlines() if l.startswith("NVME ressources ")]
    mesures = {
        "commandes": coex.commandes(cellule),
        "disque": (cellule["sha256_raw_avant"], cellule["sha256_raw_apres"], cellule["lecture_hote"]),
        "trace": [cellule["trace"][k] for k in ("opcodes_admin", "read_lba_nblocs_octets",
                                                "faute_dma", "write", "flush")],
        "lectures": (bilan["read_qemu"], bilan["read_client"]),
        "client": [observ[k] for k in (("admission",) if cas == "absent" else
                                       ("mdts", "geometrie", "fnv64_lus"))],
        "fins": [b["fin"] for b in bilan["baux"]],
        "ressources": ressources,
        "QMP": qmp,
    }
    return bilan, serie, mesures


def champs(ligne):
    return dict(mot.split("=", 1) for mot in ligne.split() if "=" in mot)


def confronter(cas, bilan, serie):
    # Reconstituer les attentes depuis les bornes du voisin et la décision
    # sur les deux titres SEND, chacune déjà contrôlée à sa propre édition.
    voisin = bornes(bilan, serie)
    co = coex.confronter(cas, bilan, serie)
    baux = bilan["baux"]
    lignes = serie.splitlines()
    ram = [l for l in lignes if l.startswith("DOMAINE RAM ")]
    require(len(ram) == serie.count("DOMAINE RAM"), "Marque RAM hors ligne")
    if not baux:
        require(not ram, "Domaine RAM sans contrôleur")
        return ram
    require(ram, "Domaine RAM absent")
    preparations = [l for l in ram if l.startswith("DOMAINE RAM prepare avant ")]
    require(len(preparations) == len(baux), "Nombre de créations RAM")
    etapes = ("prepare", "actif", "avant_fin")
    controles = {nom: [champs(l) for l in co if l.startswith(f"COEX {nom} ")]
                 for nom in ("creation", *etapes)}
    attendues = []
    precedente = 0
    for i, bail in enumerate(baux):
        enfant = controles["creation"][i]
        titulaire = f"eth={enfant['eth']} generation={enfant['generation']}"
        identite = f"{titulaire} pilote={bail['pilote']} epoque={bail['epoque']}"
        texte = champs(preparations[i]).get("periode", "")
        require(re.fullmatch(r"[1-9][0-9]{0,19}", texte) and precedente < int(texte) < 1 << 64,
                "Période RAM absente, réutilisée ou hors limites")
        periode = int(texte)
        attendues.append("VUES NVME prepare")
        if i:
            attendues.extend(["VUES NVME ancien", "COEX ancien",
                              f"DOMAINE RAM ancien {ancien} periode={precedente} refuse=true"])
        ancien, precedente = titulaire, periode

        # La période du modèle ne se déduit ni de la génération du Child
        # ni de l'époque du pilote NVMe. Le registre natif reste vide.
        detail = f" unite=0x52414d5f00000001 did=69 sid=8 periode={periode} {VIDE}"
        disponible = "true"
        for j, phase in enumerate(etapes):
            if j:
                attendues.append("VUES NVME " + phase)
            nvme = champs(voisin[4*i+j])
            controle = controles[phase][i]
            contexte = (f"{identite} unite_nvme={nvme['unite']} did_nvme={nvme['did']} "
                        f"sid_nvme={nvme['sid']} natif_vide=true")
            prefixe = f"DOMAINE RAM {phase}"
            attendues.append(f"{prefixe} avant {contexte} disponible={disponible}"
                             + (detail if disponible == "true" else ""))
            # Une décision favorable à actif peut précéder une perte de
            # SEND au retour. Tout refus rend le domaine indisponible pour
            # le reste de cette incarnation, même si le bail NVMe survit.
            disponible = controle["retour"]
            attendues.extend([
                f"{prefixe} retour {contexte} decision={controle['decision']} "
                f"retour={disponible} disponible={disponible}" + (detail if disponible == "true" else ""),
                "COEX " + phase,
            ])
        attendues.extend([
            "VUES NVME fin",
            f"DOMAINE RAM fin {identite} periode={periode} etat={bail['fin']} disponible=false reemploi=false",
            "COEX fin",
        ])

    # Accepter l'entrelacement des autres processus sur deux vCPU. Conserver
    # l'ordre exact des observations, y compris les refus d'anciens titres.
    observees = []
    for ligne in lignes:
        if ligne.startswith("DOMAINE RAM "):
            observees.append(ligne)
        elif ligne.startswith("VUES NVME "):
            observees.append(ligne.split(" pid=", 1)[0])
        elif ligne.startswith(("COEX prepare ", "COEX actif ", "COEX avant_fin ", "COEX fin ", "COEX ancien ")):
            observees.append(" ".join(ligne.split()[:2]))
    require(len(observees) == len(attendues), "Nombre de bornes RAM " + cas)
    for i, (vue, attendue) in enumerate(zip(observees, attendues)):
        require(vue == attendue, f"{cas} borne {i}, attendu {attendue}, obtenu {vue}")
    # La sortie sur révocation peut précéder le second constat. La première
    # lecture RAM doit néanmoins précéder la perte et la sortie de l'enfant.
    for i, enfant in enumerate(controles["creation"]):
        def vivant(pid, phase):
            marque = f"DOMAINE RAM {phase} avant eth={enfant['eth']} "
            debut = next(j for j, l in enumerate(lignes) if l.startswith(marque))
            sortie = next(j for j, l in enumerate(lignes) if l.startswith(f"PROC pid={pid} "))
            require(debut < sortie, "Processus sorti avant le contrôle RAM " + phase)

        vivant(enfant["eth"], "actif")
        if controles["avant_fin"][i]["send_nvme"] == "true":
            vivant(enfant["pilote"], "avant_fin")
    return ram


def historique(cas, cellule):
    bilan, serie, mesures = stockage(cas, cellule)
    if not bilan["baux"]:
        require(not confronter(cas, bilan, serie), "Domaine historique sans bail")
        return mesures
    # Les repères COEX historiques doivent rester valides. Leur seul
    # constat « vide=true » ne prouve pas l'existence du domaine en RAM.
    try:
        confronter(cas, bilan, serie)
    except ValueError as refus:
        require(str(refus) == "Domaine RAM absent", "Premier refus historique " + cas)
        return mesures
    raise ValueError("Ancienne trace acceptée pour un domaine constitué " + cas)


def mutations(bilans, series, preuves):
    # Copies en mémoire de la seule série. Les repères du voisin et de
    # la décision ont été vérifiés indépendamment des lignes DOMAINE RAM.
    nombre = 0

    def essayer(cas, avant, apres):
        nonlocal nombre
        original = series[cas]
        copie = original.replace(avant, apres, 1)
        require(copie != original, f"Mutation sans cible {cas} {avant}")
        try:
            confronter(cas, bilans[cas], copie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Trace modifiée acceptée {cas} {avant}")

    def champ(cas, ligne, cle, valeur):
        essayer(cas, ligne, re.sub(rf" {cle}=\S+", f" {cle}={valeur}", ligne))

    def permuter(cas, ligne, prefixe):
        copie = series[cas].splitlines()
        a = copie.index(ligne)
        b = next(i for i, l in enumerate(copie) if l.startswith(prefixe))
        copie[a], copie[b] = copie[b], copie[a]
        essayer(cas, series[cas], "\n".join(copie))

    debut, retour, actif, accord, avant_fin, _, fin, ancien, suivant, *_ = preuves["lecture"]
    for cle, valeur in (
        ("eth", champs(actif)["pilote"]), ("generation", 0), ("pilote", champs(actif)["eth"]),
        ("epoque", champs(suivant)["epoque"]), ("unite_nvme", "0x52414d5f00000001"),
        ("did_nvme", 69), ("sid_nvme", 8), ("natif_vide", "false"), ("disponible", "false"),
        ("unite", "0xfed90000"), ("did", 1), ("sid", 48), ("periode", champs(suivant)["periode"]),
    ):
        champ("lecture", actif, cle, valeur)
    # Une seule composante non vide à l'une des deux bornes suffit.
    for ligne in (debut, accord):
        for cle, valeur in champs(VIDE).items():
            champ("lecture", ligne, cle, "true" if valeur == "false" else 1)
    champ("lecture", debut, "periode", 0)
    champ("lecture", retour, "decision", "false")
    essayer("lecture", avant_fin, "")
    essayer("lecture", actif, actif + "\n" + actif)
    permuter("lecture", debut, "VUES NVME prepare ")
    permuter("lecture", actif, "DOMAINE RAM actif retour ")
    permuter("lecture", accord, "COEX actif ")
    for cle in ("eth", "generation", "periode"):
        champ("lecture", ancien, cle, champs(suivant)[cle])
    champ("lecture", ancien, "refuse", "false")
    essayer("lecture", ancien, "")
    # Même période sur toute la seconde séquence, y compris à sa fin.
    copie = series["lecture"].replace(" periode=" + champs(suivant)["periode"] + " ",
                                      " periode=" + champs(debut)["periode"] + " ")
    essayer("lecture", series["lecture"], copie)
    champ("lecture", fin, "reemploi", "true")
    champ("lecture", fin, "disponible", "true")
    champ("lecture", fin, "periode", champs(suivant)["periode"])
    champ("retrait", preuves["retrait"][-1], "etat", "retire")
    champ("retrait", preuves["retrait"][-2], "disponible", "true")
    essayer("absent", "NVME admission", debut + "\nNVME admission")
    for i, ligne in enumerate(l for l in preuves["pertes"] if l.startswith("DOMAINE RAM actif retour ")):
        champ("pertes", ligne, "decision", coex.booleen(i == 0))
        champ("pertes", ligne, "retour", "true")
        champ("pertes", ligne, "disponible", "true")
    for ligne in preuves["pertes"]:
        if ligne.startswith("DOMAINE RAM actif avant "):
            # Déplacer la sortie entre VUES et DOMAINE sans changer l'ordre
            # des marques historiques, pour isoler le contrôle de durée.
            copie = series["pertes"].splitlines()
            pid = champs(ligne)["eth"]
            sortie = next(l for l in copie if l.startswith(f"PROC pid={pid} "))
            copie.remove(sortie)
            copie.insert(copie.index(ligne), sortie)
            alteree = "\n".join(copie)
            coex.confronter("pertes", bilans["pertes"], alteree)
            essayer("pertes", series["pertes"], alteree)
        if ligne.startswith("DOMAINE RAM avant_fin avant "):
            # Représenter le même constat vide qu'avant la rupture de garde.
            initial = next(l for l in preuves["pertes"] if l.startswith("DOMAINE RAM actif avant ")
                           and champs(l)["eth"] == champs(ligne)["eth"])
            essayer("pertes", ligne, initial.replace(" actif ", " avant_fin "))
    return nombre


def relire(dossier, archive):
    coex.relire(dossier, archive.parent / "v025-voisin-invite-1312")
    acteurs, precedent = reference(archive)
    entrees = json.loads((dossier / "entrees.json").read_bytes())
    require(entrees["acteurs"] == acteurs, "Modification des cinq acteurs de 6439a1ef")
    bilans, series, preuves = {}, {}, {}
    for cas in CAS:
        attendues = historique(cas, precedent[cas])
        cellule = json.loads((dossier / cas / "bilan.json").read_bytes())
        bilan, serie, mesures = stockage(cas, cellule)
        for cle, valeur in attendues.items():
            require(mesures[cle] == valeur, f"{cas} écart de {cle} avec 6439a1ef")
        bilans[cas], series[cas] = bilan, serie
        ram = preuves[cas] = confronter(cas, bilan, serie)
        lectures = [l for l in ram if l.startswith(("DOMAINE RAM prepare ", "DOMAINE RAM actif ",
                                                   "DOMAINE RAM avant_fin "))]
        print(cas, "contrôles RAM", len(lectures), "dont disponibles",
              sum(" disponible=true " in l for l in lectures), "fins NVMe", mesures["fins"])
    nombre = mutations(bilans, series, preuves)
    print("Cinq acteurs, commandes, lectures et bilans NVMe conformes à chaque scénario de 6439a1ef.")
    print("Quatre séries historiques avec baux refusées comme preuves du domaine RAM.")
    print(nombre, "mutations du domaine RAM rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    cli.add_argument("reference", type=Path, help="Archive v025-coexistence-nvme-1312")
    args = cli.parse_args()
    relire(args.q35, args.reference)
