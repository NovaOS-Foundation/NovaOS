# SPDX-License-Identifier: MIT
"""MSI E2400. Deux relevés hors ligne, chacun dans son espace de handles.

Les numéros de ligne désignent le corps P25-2 (base 1). Les comptes N
sont des multiplicités. Ils ne donnent ni l'appelant d'origine, ni la durée,
ni la fin de l'usage. Les chemins identifient les nœuds FV affichés.
"""
import re
import runpy
import sys

from plateformes_remise import DOC, PIECES, exiger, piece


def _unique(lignes, motif):
    trouve, = (m for s in lignes if (m := re.fullmatch(motif, s)))
    return trouve.groups()


def _premier(texte):
    lignes = texte.splitlines()
    exiger(lignes[-1:] == ["FIN P25-1 / PHOTO"] and "A8 FERME / AUCUNE ADMISSION" in lignes,
           "P25-1-M incomplet")
    adresse, bar = _unique(lignes, r"M ALX (03:00\.0) E0A1/10 BAR ([A-F0-9]{8})")
    brut, = _unique(lignes, r"NIC\[04\]=([A-F0-9]{8})")
    total, = _unique(lignes, r"PCI_IO OUVERTURES (\d+)")
    pilote, enfant = map(int, _unique(lignes, r"DRIVER (\d+) ENFANT (\d+)"))
    n, compte = map(int, _unique(lignes, r"ROOT->NIC LIGNES (\d+) OUVERTURES (\d+)"))
    autres = int(total) - pilote - enfant
    exiger(autres >= 0 and n <= compte, "Comptes P25-1-M")
    # sonde::ranger sélectionne le segment 0. Le bit INTxDisable vient
    # exclusivement de cette lecture PCI, sans garantie de stabilité.
    commande = int(brut, 16) & 0xffff
    return dict(sha256=PIECES["P25-1-M"][1], tronque=False, bdf="0000:" + adresse,
                bar0=int(bar, 16), nic_04=int(brut, 16), commande=commande,
                intx_masque=bool(commande & (1 << 10)), pci_io=int(total),
                agregats=dict(driver=pilote, enfant=enfant, racine_lignes=n,
                              racine_ouvertures=compte, autres=autres),
                nic=None, boot=None, handles=None, lignes_globales=None, ouvertures=[], liaisons=[])


def _corps(texte):
    # Le lecteur historique contrôle aussi les 14 chemins FV et l'ordre
    # des photos. Restaurer son ajout au chemin d'import.
    chemins = sys.path[:]
    try:
        lecteur = runpy.run_path(str(DOC / "v025-p25-2/resultats/relire.py"))
    finally:
        sys.path[:] = chemins
    lecteur["controle"](texte, lecteur["M"])
    return lecteur["verifier"](texte)


def _option(s):
    return None if s == "-" else int(s)


def _second(texte):
    lignes, somme = _corps(texte)
    adresse, = _unique(lignes, r"PROFIL PCI M GE62 ALX (03:00\.0)  SS 1462/115A")
    segment, = _unique(lignes, r"SEG (0000) ID E0A11969 CLASSE/REV 02000010 SS BRUT 115A1462")
    nic, boot, handles, total = map(int, _unique(
        lignes, r"NIC (\d+)  BOOT (\d+)  HANDLES (\d+)  OUVERTURES/LIGNES (\d+)"))
    racine, autres = map(int, _unique(lignes, r"RACINE H(\d+) AUTRES ENFANTS DIRECTS (\d+)"))
    h, stockage, demarrage = map(int, _unique(
        lignes, r"RACINE H(\d+) STOCKAGE DESSOUS (\d+) BOOT DESSOUS (\d+)"))
    exiger(h == racine, "Racines discordantes")

    ouvertures, numeros, relations = [], [], set()
    liaisons, numeros_b, versions = [], [], []
    images, numeros_i, fichiers = [], [], []
    offres, dependances = [], []
    for i, s in enumerate(lignes, 1):
        # Le rapport écrit le protocole en tête pour la gestion, en
        # queue pour les usages annexes. Une relation ne figure qu'une fois.
        if s.startswith(("ROOT ", "PCI ")) or s[0].isdigit():
            champs = s.split()
            if champs[0] in ("ROOT", "PCI"):
                champs.append(champs.pop(0))
            m = re.fullmatch(r"(\d+) A(\d+) C(-|\d+) ([0-9A-F]{2}) N(\d+) (ROOT|PCI|PATH)",
                             " ".join(champs))
            exiger(m, f"Ouverture ligne {i}")
            hote, agent, ctrl = int(m[1]), int(m[2]), _option(m[3])
            attr, n, protocole = int(m[4], 16), int(m[5]), m[6]
            cle = (hote, agent, ctrl, attr, protocole)
            exiger(cle not in relations and 0 < n <= 0xffffffff, f"Multiplicité ligne {i}")
            relations.add(cle)
            ouvertures.append([hote, agent, ctrl, attr, n, protocole])
            numeros.append(i)
        elif m := re.fullmatch(r"B(\d+) D(\d+) I(\d+) VER ([A-F0-9]{8}) R=(DANS IMAGE|INCONNU)", s):
            liaisons.append([int(m[1]), int(m[2]), int(m[3]), m[5] == "DANS IMAGE"])
            numeros_b.append(i)
            versions.append(int(m[4], 16))
        elif m := re.fullmatch(r"I(\d+) P(-|\d+) V(\d+) OCTETS (\d+)", s):
            fichier, chemin, suite = lignes[i:i+3]
            complet = suite == "CHARGEMENT I" + m[1]
            exiger(fichier.startswith("FICHIER FV ") and chemin.startswith("PATH SHA256 ")
                   and (complet or suite == "CHEMIN COMPLET NON PUBLIE"), f"Image ligne {i}")
            images.append([int(m[1]), _option(m[2]), int(m[3]), int(m[4]), complet])
            numeros_i.append(i)
            fichiers.append([int(m[1]), fichier.split()[-1], chemin.split()[-1].lower()])
        elif m := re.fullmatch(r"ENFANT H(\d+) OFFRE (\S+)", s):
            offres.append([int(m[1]), m[2]])
        elif m := re.fullmatch(r"DEPENDANCE H(\d+) BLOC=([01]) DISQUE=([01]) FS=([01]) BOOT=([01])", s):
            # Présence de protocoles pour ces handles. TEST_PROTOCOL sur
            # PATH n'observe aucune lecture de données, ni le bail AHCI.
            dependances.append([int(m[1]), *(x == "1" for x in m.groups()[1:])])

    ids = {racine, nic, boot}
    for liste, champs in ((ouvertures, 3), (liaisons, 3), (images, 3), (offres, 1), (dependances, 1)):
        ids.update(x for ligne in liste for x in ligne[:champs] if x is not None)
    exiger(all(1 <= x <= handles for x in ids), "Handle hors de ce relevé")
    exiger(len({d[0] for d in dependances}) == len(dependances) == stockage
           and sum(d[4] for d in dependances) == demarrage
           and all(d[4] == (d[0] == boot) for d in dependances), "Portée stockage et démarrage")
    exiger(len(ouvertures) <= total, "Ouvertures hors de l'inventaire")
    return dict(sha256=PIECES["P25-2-M"][1], sha256_corps=somme.lower(), tronque=False,
                bdf=segment + ":" + adresse, lignes=len(lignes), nic=nic, boot=boot, handles=handles,
                lignes_globales=total, racine=racine, autres_enfants_racine=autres,
                stockage_dessous=stockage, boot_dessous=demarrage,
                ouvertures=ouvertures, numeros_ouvertures=numeros,
                pci_io=sum(x[4] for x in ouvertures if x[0] == nic and x[5] == "PCI"),
                liaisons=liaisons, numeros_liaisons=numeros_b, versions_liaisons=versions,
                images=images, numeros_images=numeros_i, fichiers_fv=fichiers,
                offres=offres, dependances=dependances,
                reserves=[s[8:] for s in lignes if s.startswith("RESERVE ")])


def releves():
    """Lire les deux transcriptions dont piece vérifie les empreintes intégrales."""
    return {"P25-1-M": _premier(piece("P25-1-M")), "P25-2-M": _second(piece("P25-2-M"))}
