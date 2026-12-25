# SPDX-License-Identifier: MIT
"""Relire la coexistence des titulaires I219 et NVMe dans une même série Q35."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alias_nvme
import registre_nvme
import vues_nvme_q35 as vues
from superviseur_nvme import configuration, MODES, piece, verifier
from vtd_edu import require


# Archives du lot livré en 65a388d8. Le candidat mesuré précède les lecteurs.
MANIFESTE = "8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e"
MESURE = "b94fd590a6ef83e5ffc8996cb10048c2af57602b"
ACTEURS = {"manager", "driver", "block", "client"}


def reference(archive):
    manifeste = (archive / "MANIFESTE").read_bytes()
    require(sha256(manifeste).hexdigest() == MANIFESTE, "Manifeste du lot 65a388d8")
    index = {p: s for s, p in (l.split("  ", 1) for l in manifeste.decode().splitlines())}

    def lire(nom):
        chemin = "q35/" + nom + ".json"
        data = (archive / chemin).read_bytes()
        require(sha256(data).hexdigest() == index[chemin], nom)
        return json.loads(data)

    precedent = lire("entrees")
    require(precedent["revision"] == MESURE and set(precedent["acteurs"]) == ACTEURS,
            "Provenance du banc de référence")
    return precedent["acteurs"], {mode: lire(mode + "/bilan") for mode in MODES}


def commandes(cellule):
    trace = piece(cellule, "trace.log", cellule["sha256_trace"])
    return [l for l in trace.splitlines()
            if l.startswith((b"pci_nvme_admin_cmd ", b"pci_nvme_io_cmd ", b"pci_nvme_read "))]


def lecture(dossier, cas, precedent, entrees):
    mode = "lecture" if cas == "pertes" else cas
    d = dossier / cas
    cmd = json.loads((d / "commande.json").read_bytes())
    configuration(mode, cmd)
    if cas == "pertes":
        require(any(v.startswith("if=none,id=cd,") and v.endswith("/pertes/lecture.iso")
                    for v in cmd), "CD des pertes de SEND")
    cellule = json.loads((d / "bilan.json").read_bytes())
    image = "lecture" if cas == "absent" else cas
    require(cellule["sha256_iso"] == entrees[image]["iso"], "Sélection du CD " + cas)
    bilan, _ = verifier(mode, cellule)
    serie = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
    # Les deux baux de la variante de perte de SEND sont eux aussi soumis
    # à tous les contrôles de lecture, dont le registre et les alias CPU.
    registre_nvme.bornes(bilan, serie)
    alias_nvme.sequence(bilan, serie)
    vues.topologie(json.loads(piece(cellule, "pci.json")), bilan["bar"], vues.TGP)
    vues.bornes(bilan, serie)
    # Même activité de stockage. Aucune correspondance de PID ou d’époque
    # n’est supposée entre deux démarrages, même pour le même profil.
    ancien = precedent[mode]
    lignes = commandes(cellule)
    require(lignes == commandes(ancien)
            and cellule["sha256_raw_avant"] == cellule["sha256_raw_apres"] == ancien["sha256_raw_avant"]
            and cellule["lecture_hote"] == ancien["lecture_hote"]
            and cellule["trace"]["read_lba_nblocs_octets"] == ancien["trace"]["read_lba_nblocs_octets"],
            "Commande ou support NVMe modifié " + cas)
    admin = sum(l.startswith(b"pci_nvme_admin_cmd ") for l in lignes)
    return bilan, serie, admin


def booleen(valeur):
    return "true" if valeur else "false"


def confronter(cas, bilan, serie):
    # Les repères historiques sont déjà vérifiés indépendamment. Ne pas
    # imposer l'ordre relatif des sorties des trois acteurs NVMe sur deux CPU.
    lignes = serie.splitlines()
    coex = [l for l in lignes if l.startswith("COEX ")]
    require(len(coex) == serie.count("COEX "), "Trace de coexistence hors ligne")
    baux = bilan["baux"]
    creations = [l for l in coex if l.startswith("COEX creation ")]
    controles = [l for l in coex if l.startswith("COEX avant_fin ")]
    require(len(creations) == len(controles) == len(baux), "Nombre de titulaires")
    if not baux:
        require(cas == "absent" and not coex
                and not any(l.startswith(("PROC pid=", "DEBUG pid=")) for l in lignes),
                "Coexistence sans bail")
        return coex

    # Les gestionnaires et tous les acteurs sont des identités locales au
    # démarrage courant. L'époque du domaine et la génération de SEND
    # proviennent de deux sources différentes.
    occupes = {1, 2}
    for bail in baux:
        occupes.update(bail[k] for k in ("pilote", "bloc", "client"))
    require(len(occupes) == 2 + 3*len(baux), "Acteurs NVMe confondus")
    precedente = 0
    attendues = []
    enfants = set()
    for i, bail in enumerate(baux):
        pilote, epoque = bail["pilote"], bail["epoque"]
        perte = ("decision", "retour")[i] if cas == "pertes" else "aucune"
        debut = creations[i]
        m = re.fullmatch(r"COEX creation eth=([1-9]\d*) generation=([1-9]\d*) "
                         rf"pilote={pilote} cpl=3 envoi=ok receive=refuse perte={perte}", debut)
        require(m, "Prise de contact du titulaire Ethernet")
        eth, generation = int(m[1]), int(m[2])
        require(eth not in occupes and eth not in enfants and eth < 1 << 64,
                "PID Ethernet réutilisé")
        require(precedente < generation < 1 << 64, "Génération SEND réutilisée")
        ancienne, precedente = precedente, generation
        enfants.add(eth)
        identite = f"eth={eth} generation={generation} pilote={pilote} epoque={epoque}"
        if i:
            fin_precedente = f"NVME fin incarnation pid={baux[i-1]['pilote']} "
            require(any(l.startswith(fin_precedente) for l in lignes[:lignes.index(debut)]),
                    "Nouvelle création avant fin d'incarnation")

        def borne(nom, send_eth, send_nvme, decision):
            return (f"COEX {nom} {identite} domaine=true vide=true send_eth={booleen(send_eth)} "
                    f"send_nvme={booleen(send_nvme)} decision={booleen(decision)} "
                    f"retour={booleen(send_eth and send_nvme)} reference=false "
                    f"retrait_vivant={booleen(nom == 'actif' and perte != 'aucune')}")

        attendues.extend([debut, "NVME VT-d", "VUES NVME prepare"])
        if i:
            ancien = baux[i-1]
            attendues.extend(["VUES NVME ancien",
                              f"COEX ancien pilote={ancien['pilote']} epoque={ancien['epoque']} generation={ancienne} disponible=false"])
        courant = perte == "aucune"
        actif = borne("actif", courant, True, perte != "decision")
        attendues.extend([
            borne("prepare", True, True, True), "NVME isolation",
            f"COEX isolation eth={eth} tables=1 alias=0",
            "VUES NVME actif", actif, "NVME acteurs",
        ])
        # À actif, aucun des deux processus ne doit encore être sorti.
        # À avant_fin le bail existe encore mais le pilote peut avoir déjà
        # quitté. Le retrait du canal NVMe est obligatoire en quarantaine.
        sorties = [j for j, l in enumerate(lignes) if l.startswith(f"PROC pid={pilote} ")]
        require(len(sorties) == 1, "Sortie unique du pilote NVMe")
        sortie = sorties[0]
        require(actif in coex and lignes.index(actif) < sortie, "Pilote absent au contrôle actif")
        avant = controles[i]
        titre = " send_nvme=true " in avant
        if cas == "retrait":
            attendues.append("NVME capacite retiree")
            require(not titre, "SEND du pilote conservé après révocation")
        if titre:
            repere = f"VUES NVME avant_fin pid={pilote} epoque={epoque} "
            require(any(l.startswith(repere) for l in lignes[:sortie]), "SEND après sortie du pilote")
        attendues.extend([
            "VUES NVME avant_fin", borne("avant_fin", courant, titre, courant and titre),
            "NVME quarantaine" if bail["fin"] == "quarantaine" else "NVME retrait",
            "VUES NVME fin",
            f"COEX fin {identite} etat={bail['fin']} domaine=false constat=false vide=true",
            f"COEX collecte eth={eth} send=false sortie=0",
        ])

        # La fermeture de SEND termine l'acteur. Dans la variante, sa
        # sortie peut être ordonnancée dès la perte, avant le retour sous Core.
        sorties_eth = [j for j, l in enumerate(lignes) if l.startswith(f"PROC pid={eth} ")]
        debut_fin = (f"COEX fin {identite} " if courant else
                     f"VUES NVME actif pid={pilote} epoque={epoque} ")
        require(len(sorties_eth) == 1
                and any(l.startswith(debut_fin) for l in lignes[:sorties_eth[0]])
                and attendues[-1] in lignes[sorties_eth[0]+1:], "Ordre de sortie du titulaire")
    reperes = ("NVME VT-d", "NVME isolation", "NVME acteurs", "NVME capacite retiree",
               "NVME retrait", "NVME quarantaine")
    observees = []
    for ligne in lignes:
        if ligne.startswith("COEX "):
            observees.append(ligne)
        elif ligne.startswith("VUES NVME "):
            observees.append(ligne.split(" pid=", 1)[0])
        elif ligne.startswith("PROC pid="):
            proc = re.fullmatch(r"PROC pid=(\d+) niveau=Ring3 pc=0x([0-9a-f]+) sortie=(\d+)", ligne)
            require(proc and int(proc[1]) in occupes | enfants, "Processus inattendu")
            if int(proc[1]) in enfants:
                require(int(proc[2], 16) and proc[3] == "0", "Sortie Ethernet non confirmée")
        else:
            for repere in reperes:
                if ligne.startswith(repere + " "):
                    observees.append(repere)
                    break
    require(len(attendues) == len(observees), "Nombre de bornes de coexistence " + cas)
    for i, (vue, attendue) in enumerate(zip(observees, attendues)):
        require(vue == attendue, f"{cas} borne {i}, attendu {attendue}, obtenu {vue}")
    return coex


def mutations(bilans, series, preuves):
    # Modifier seulement la copie de la série. Garder les identités fournies
    # par le lecteur NVMe comme référence extérieure au contrôle des lignes COEX.
    nombre = 0

    def essayer(cas, ancien, nouveau):
        nonlocal nombre
        original = series[cas]
        copie = original.replace(ancien, nouveau, 1)
        require(copie != original, f"Mutation sans cible {cas} {ancien}")
        try:
            confronter(cas, bilans[cas], copie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Trace modifiée acceptée {cas} {ancien}")

    def champ(cas, ligne, cle, valeur):
        essayer(cas, ligne, re.sub(rf" {cle}=\S+", f" {cle}={valeur}", ligne))

    def permuter(cas, ligne, prefixe):
        original = series[cas]
        copie = original.splitlines()
        a = copie.index(ligne)
        b = next(i for i, l in enumerate(copie) if l.startswith(prefixe))
        copie[a], copie[b] = copie[b], copie[a]
        essayer(cas, original, "\n".join(copie))

    creation, prepare, isolation, actif, avant, fin, collecte, suivante, ancien, *_ = preuves["lecture"]
    premier, second = bilans["lecture"]["baux"]
    eth, generation = re.search(r"eth=(\d+) generation=(\d+)", creation).groups()
    for cle, valeur in (
        ("eth", premier["pilote"]), ("eth", second["bloc"]), ("pilote", premier["client"]),
        ("generation", 0), ("cpl", 0), ("envoi", "refuse"), ("receive", "ok"), ("perte", "retour"),
    ):
        champ("lecture", creation, cle, valeur)
    champ("lecture", suivante, "eth", eth)
    champ("lecture", suivante, "generation", generation)
    for cle, valeur in (
        ("eth", premier["bloc"]), ("generation", 0), ("pilote", second["pilote"]),
        ("epoque", second["epoque"]), ("domaine", "false"), ("vide", "false"),
        ("send_eth", "false"), ("send_nvme", "false"), ("decision", "false"),
        ("retour", "false"), ("reference", "true"),
    ):
        champ("lecture", actif, cle, valeur)
    essayer("lecture", prepare, "")
    essayer("lecture", avant, f"{avant}\n{avant}")
    champ("lecture", isolation, "tables", 0)
    champ("lecture", isolation, "alias", 1)
    champ("lecture", ancien, "disponible", "true")
    champ("lecture", ancien, "pilote", second["pilote"])
    champ("lecture", ancien, "epoque", second["epoque"])
    for cle in ("domaine", "constat"):
        champ("lecture", fin, cle, "true")
    champ("lecture", collecte, "send", "true")
    champ("lecture", collecte, "sortie", 1)
    # Conserver l'ordre des lignes de coexistence entre elles mais déplacer
    # leur borne par rapport au processus ou au domaine indépendant.
    for ligne, repere in (
        (creation, "NVME VT-d "), (actif, "NVME acteurs "),
        (fin, f"PROC pid={eth} "), (collecte, f"PROC pid={eth} "),
    ):
        permuter("lecture", ligne, repere)
    retrait = preuves["retrait"]
    champ("retrait", retrait[4], "send_nvme", "true")
    champ("retrait", retrait[5], "etat", "retire")
    champ("client", preuves["client"][5], "domaine", "true")
    essayer("absent", "NVME admission", f"{creation}\nNVME admission")
    essayer("absent", "NVME admission", f"PROC pid={eth} niveau=Ring3 pc=0x400000 sortie=0\nNVME admission")

    # Une perte avant décision doit aussi bloquer la décision. Au retour,
    # la décision déjà prise reste visible, mais aucun accord ne survit.
    pertes = [l for l in preuves["pertes"] if l.startswith("COEX actif ")]
    for i, ligne in enumerate(pertes):
        champ("pertes", ligne, "decision", booleen(i == 0))
        champ("pertes", ligne, "retour", "true")
        champ("pertes", ligne, "send_eth", "true")
        champ("pertes", ligne, "send_nvme", "false")
        champ("pertes", ligne, "retrait_vivant", "false")
    essayer("pertes", pertes[1], pertes[0])
    champ("lecture", ancien, "generation", 0)
    champ("pertes", preuves["pertes"][4], "send_eth", "true")
    return nombre


def edition_precedente(precedent):
    # Les anciennes séries restent cohérentes à leur propre édition. Une
    # proposition TGP sans Child ne suffit pas à démontrer leur coexistence.
    for cas in MODES:
        cellule = precedent[cas]
        bilan, _ = verifier(cas, cellule)
        serie = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
        vues.bornes(bilan, serie)
        if cas == "absent":
            require(not confronter(cas, bilan, serie), "Titulaire historique sans bail")
            continue
        try:
            confronter(cas, bilan, serie)
        except ValueError as refus:
            require(str(refus) == "Nombre de titulaires", "Premier refus historique")
            continue
        raise ValueError("Série historique sans Child acceptée " + cas)


def relire(dossier, archive):
    vues.relire(dossier)
    acteurs, precedent = reference(archive)
    edition_precedente(precedent)
    entrees = json.loads((dossier / "entrees.json").read_bytes())
    require(all(entrees["acteurs"][k] == acteurs[k] for k in ACTEURS),
            "Modification d’un des quatre acteurs de stockage")
    require(entrees["pertes"]["iso"] != entrees["lecture"]["iso"], "CD de lecture réemployé pour les pertes")
    bilans, series, preuves = {}, {}, {}
    mesures = []
    for cas in (*MODES, "pertes"):
        bilan, serie, admin = lecture(dossier, cas, precedent, entrees)
        bilans[cas], series[cas] = bilan, serie
        preuves[cas] = confronter(cas, bilan, serie)
        mesures.append((admin, bilan["read_qemu"], bilan["read_client"]))
        print(cas, "admin / READ / livrées", mesures[-1], "baux", len(bilan["baux"]))
        for ligne in preuves[cas]:
            if ligne.startswith(("COEX actif ", "COEX avant_fin ")):
                print(ligne)
    require(mesures == [(16, 6, 6), (6, 1, 0), (8, 0, 0), (0, 0, 0), (16, 6, 6)],
            "Activité de stockage du profil")
    nombre = mutations(bilans, series, preuves)
    print("Acteurs et commandes de stockage identiques au témoin livré en 65a388d8.")
    print("Deux pertes de SEND Ethernet à la borne active et une quarantaine NVMe distincte.")
    print(nombre, "mutations de coexistence rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    cli.add_argument("reference", type=Path, help="Archive v025-voisin-invite-1312")
    args = cli.parse_args()
    relire(args.q35, args.reference)
