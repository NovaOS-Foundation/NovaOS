# SPDX-License-Identifier: MIT
"""Relire les ouvertures EFI de la racine Q35 et de VirtIO-blk.

Les identifiants sont locaux au relevé. Aucun numéro d'agent, rôle GCD ou
compte d'ouvertures ne justifie une exclusivité ni un accès au stockage.
"""
from pathlib import Path
import re

import lire_dxe as v4
from lire_remise_invitee import exiger


MODES = v4.MODES
CAS = tuple(f"amont-{mode}-{famille}" for mode in ("ok", "concurrent", "retrait-retour")
            for famille in ("tgp", "alx"))
CAPACITE = 64
DERNIER = 139
U32 = (1 << 32) - 1
CHAMPS = ("agent", "controleur", "attributs", "compte")


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection des ouvertures EFI")
    return cas


def observation(lignes, origine, generation):
    prefixe = f"OUV {origine} "
    ligne = next(lignes, "")
    exiger(ligne.startswith(prefixe), "Relevé des ouvertures manquant")
    noms = ("generation", "etape", "statut", "images", "appareils", "nombres")
    mots = ligne[len(prefixe):].split(" ")
    exiger(len(mots) == len(noms), "En-tête des ouvertures")
    o = {}
    for nom, champ in zip(noms, mots):
        cle, sep, valeur = champ.partition("=")
        v = valeur.split(",")
        taille = 4 if nom in ("images", "appareils", "nombres") else 1
        limite = U32 if taille == 4 else v4.MAX
        exiger(cle == nom and sep and len(v) == taille
               and all(re.fullmatch(r"0|[1-9][0-9]{0,19}", s) and int(s) <= limite for s in v),
               ("Champ d'ouverture", nom))
        o[nom] = [int(s) for s in v] if taille == 4 else int(valeur)
    exiger(o["generation"] == generation and sum(o["nombres"]) <= CAPACITE,
           "Génération ou capacité du relevé")
    o["listes"] = [[v4.champs(lignes, prefixe + f"liste={i} ", CHAMPS) for _ in range(n)]
                   for i, n in enumerate(o["nombres"])]
    exiger(all(x <= U32 for liste in o["listes"] for entree in liste for x in entree.values()),
           "Ouverture hors des mots u32 du transport")
    return o


def motif(nom):
    return dict(motif=nom, bus=0, utilisateur=0, image="inconnu", appareil="inconnu",
                comptes=[0]*4, observateur=[0]*4, delta=[0, 0])


def classe(ids, bus, utilisateur):
    # Le rôle est celui d'un handle comparé directement. Aucune résolution
    # de DriverBinding ou de l'identité de son image à partir des compteurs.
    if len(set(ids)) != 1:
        return "multiples"
    h = ids[0]
    if h < 4:
        return ("absent", "observateur", "enfant", "pont")[h]
    if h == bus:
        return "bus"
    return "utilisateur" if h == utilisateur else "autre"


def variation(avant, apres):
    # Une consultation HandleProtocol par protocole peut aussi créer la
    # ligne. L'absence de changement ne prouve pas l'absence de consultation.
    delta = 0
    for cle in set(avant) | set(apres):
        n = apres.get(cle, 0) - avant.get(cle, 0)
        if n and (cle[1:] != (0, 1) or n != 1 or delta):
            return None
        delta += n
    return delta


def examiner(o, dxe):
    e, statut = o["etape"], o["statut"]
    listes = o["listes"]
    if 1 <= e <= 7 and statut and not (
            any(o["images"] + o["appareils"] + o["nombres"]) or any(listes)):
        return motif("indisponible")
    if (e, statut) != (100, 0):
        return motif("statut")
    if v4.decider(dxe) not in ("enfant", "parent", "inconnu"):
        return motif("dxe")
    if sum(o["nombres"]) > CAPACITE:
        return motif("capacite")
    n = dxe["nombre"]
    if list(map(len, listes)) != o["nombres"] or any(o["images"][n:] + o["appareils"][n:]):
        return motif("queue")
    # Une erreur d'identité sur le même segment précède tout classement
    # de rôle. Les handles sont numérotés séparément de la projection DXE.
    roles = {0: 0, 2: 1, 3: 2}
    for image, appareil, g in zip(o["images"], o["appareils"], dxe["gcd"]):
        if max(image, appareil) > DERNIER:
            return motif("identite")
        if (roles.get(image, 3), roles.get(appareil, 3)) != (g["image"], g["appareil"]):
            return motif("role")

    comptes = []
    for source, lignes in zip((3, 2, 3, 2), listes):
        valeurs = {}
        for ligne in lignes:
            a, c, u, nb = (ligne[k] for k in CHAMPS)
            if not 1 <= a <= DERNIER or c > DERNIER:
                return motif("identite")
            if not nb:
                return motif("compte")
            if u not in (1, 2, 4, 8, 16, 32, 48):
                return motif("attribut")
            if u in (32, 48):
                return motif("exclusif" if u == 32 else "pilote-exclusif")
            if u in (8, 16):
                permis = c == source if u == 16 else c >= 4 or (source == 3 and c == 2)
                if a < 4 or a == c or not permis:
                    return motif("controleur")
            if (a, c, u) in valeurs:
                return motif("doublon")
            valeurs[a, c, u] = nb
        comptes.append(valeurs)

    delta = [variation(comptes[i], comptes[i + 2]) for i in (0, 1)]
    if None in delta:
        return motif("changement")

    # Seuls le BY_DRIVER du pont, son BY_CHILD vers cette fonction et le
    # BY_DRIVER de PCI I/O servent à identifier les deux utilisateurs.
    candidats = [[(a, nb) for (a, c, u), nb in comptes[i].items() if (c, u) == (cible, usage)]
                 for i, cible, usage in ((0, 3, 16), (0, 2, 8), (1, 2, 16))]
    if any(len(g) > 1 or (g and g[0][1] != 1) for g in candidats):
        return motif("ambigu")
    pont, enfant, utilisateur = (g[0][0] if g else 0 for g in candidats)
    if pont and enfant and pont != enfant:
        return motif("ambigu")
    bus = pont if enfant else 0
    if bus and bus == utilisateur:
        return motif("ambigu")

    return dict(motif="ok" if bus and utilisateur else "incomplet", bus=bus, utilisateur=utilisateur,
                image=classe(o["images"][:n], bus, utilisateur),
                appareil=classe(o["appareils"][:n], bus, utilisateur),
                comptes=[sum(liste.values()) for liste in comptes],
                observateur=[sum(v for (a, _, _), v in liste.items() if a == 1) for liste in comptes],
                delta=delta)


def historique(texte):
    """Les lecteurs v3 et v4 gardent leurs sélections et leurs contrôles."""
    return "\n".join(x for x in texte.splitlines() if not x.startswith("OUV "))


def evenements(texte):
    anciens = v4.historique(historique(texte))
    utiles = set(v4.v3.evenements(anciens))
    return [x for x in texte.splitlines() if x in utiles or x.lstrip().startswith(("DXE", "OUV"))]


def verdict(c):
    champs = []
    for nom in ("motif", "bus", "utilisateur", "image", "appareil", "comptes", "observateur", "delta"):
        valeur = c[nom]
        contenu = ",".join(map(str, valeur)) if isinstance(valeur, list) else str(valeur)
        champs.append(f"{nom}={contenu}")
    return "OUV bsp " + " ".join(champs) + " exclusivite=inconnue droit=aucun"


def chronologie(lignes, generation, dxe):
    # La v4 a vérifié l'ordre des événements DXE sur la projection seule.
    # Positionner les listes entre ces mêmes bornes, sans les réordonner.
    it = iter(lignes)
    efi = bsp = constat = None
    for ligne in lignes:
        if ligne.startswith("OUV "):
            continue
        if ligne.startswith("NVS amont lecture=1 "):
            efi = observation(it, "efi", generation)
        decision = ligne.startswith("DXE bsp constat=")
        if decision:
            bsp = observation(it, "bsp", generation)
            exiger(bsp == efi, "Transport des listes EFI divergent")
            constat = examiner(bsp, dxe)
            exiger(constat["motif"] != "statut", "Statut ou préfixe de relevé impossible")
            if dxe["etape"] != 100:
                exiger((efi["etape"], efi["statut"]) == (6, v4.MAX), "Base DXE incomplète")
        exiger(next(it, None) == ligne, "Borne d'ouverture incorrecte")
        if decision:
            exiger(next(it, None) == verdict(constat), "Décision ou portée des ouvertures")
    exiger(constat is not None and next(it, None) is None, "Relevé incomplet ou tardif")
    return dict(efi=efi, bsp=bsp, constat=constat, exclusivite="inconnue", droit="aucun")


def relire(texte, cas, memoire_mio, generation, qmp):
    exiger(cas in CAS and (memoire_mio == 384 or cas in CAS[:2]), "Scénario ouvertures EFI")
    bilan = v4.relire(historique(texte), cas, memoire_mio, generation, qmp)
    ouvertures = chronologie(evenements(texte), generation, bilan["dxe"]["bsp"])
    return dict(bilan, ouvertures=ouvertures)


def lancement(entrees, mesures):
    version = entrees.get("format_nvs")
    exiger(type(version) is int and version == 5 and entrees.get("usage_dxe") == "DXE001"
           and entrees.get("usage_ouvertures") == "OUV001", "Édition ou usages EFI")
    g = entrees.get("generation")
    exiger(type(g) is int and 0 < g <= v4.MAX and type(mesures.get("generation")) is int
           and mesures["generation"] == g, "Génération QMP")
    image = entrees.get("image")
    exiger(isinstance(image, str) and re.fullmatch(r"[a-f0-9]{64}", image)
           and mesures.get("image") == image and mesures.get("phase") == "arret-bsp",
           "Image ou borne QMP")
    memoire = entrees.get("memoire_mio")
    exiger(type(memoire) is int and memoire in (384, 4096), "Mémoire Q35 hors campagne")
    return memoire, g, mesures.get("pci")


def relire_serie(p):
    p = Path(p)
    exiger(p.name == "serie.log", "Chemin de la série")
    entrees = v4.lire_json(p.with_name("entrees.json").read_bytes())
    qmp = p.with_name("qmp.json")
    exiger(qmp.is_file(), "Observation QMP absente")
    memoire, g, pci = lancement(entrees, v4.lire_json(qmp.read_bytes()))
    return relire(p.read_bytes().decode(errors="replace"), p.parent.name, memoire, g, pci)
