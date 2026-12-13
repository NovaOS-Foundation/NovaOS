# SPDX-License-Identifier: MIT
"""Relire le témoin DXE de stockage et la remise réseau distincte sous Q35.

query-pci observe le matériel émulé à l'arrêt du BSP. Il ne décrit ni le
détenteur d'un descripteur GCD, ni l'historique de la fonction.
"""
import json
from pathlib import Path
import re

import lire_enfant_efi as v3
from lire_remise_invitee import exiger


# Conserver les indices de variante du profil réseau. L'édition DXE ne
# sélectionne que les cinq séquences suivantes par famille.
MODES = v3.MODES
CAS = tuple(f"amont-{mode}-{famille}"
            for mode in ("ok", "concurrent", "route", "retrait-retour", "rupture")
            for famille in ("tgp", "alx"))
MAX = (1 << 64) - 1
PAGE = 4096
DISQUE = (0, 5, 0)
IDENT = 0x10011AF4
CLASSE = 0x010000


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection DXE")
    return cas


def entier(x, limite=MAX):
    exiger(type(x) is int and 0 <= x <= limite, "Entier QMP hors bornes")
    return x


def topologie(qmp):
    """Cible fixée par le banc Q35 mono-segment, sans pont aval ni NIC."""
    exiger(isinstance(qmp, list) and len(qmp) == 1, "Bus QMP absent ou ambigu")
    racine = qmp[0]
    exiger(isinstance(racine, dict) and entier(racine.get("bus")) == 0
           and isinstance(racine.get("devices"), list), "Racine QMP")
    # Inventaire du banc sans SATA. Voir banc_q35.rs et isolation_q35.py.
    attendus = {(0, 0, 0): (0x8086, 0x29C0), DISQUE: (0x1AF4, 0x1001),
                (0, 31, 0): (0x8086, 0x2918), (0, 31, 3): (0x8086, 0x2930)}
    vues = set()
    intervalles = {"io": [], "memory": []}
    cible = {}
    for d in racine["devices"]:
        exiger(isinstance(d, dict) and "pci_bridge" not in d, "Pont imprévu")
        bdf = tuple(entier(d.get(k), n) for k, n in (("bus", 255), ("slot", 31), ("function", 7)))
        exiger(bdf in attendus and bdf not in vues, "Fonction absente du profil ou répétée")
        vues.add(bdf)
        ident = d.get("id")
        classe = d.get("class_info")
        exiger(isinstance(ident, dict) and isinstance(classe, dict), "Identification QMP")
        fournisseur = entier(ident.get("vendor"), 65535)
        produit = entier(ident.get("device"), 65535)
        nature = entier(classe.get("class"), 65535)
        exiger((fournisseur, produit) == attendus[bdf] and nature >> 8 != 2, "Identité QMP")
        if bdf == DISQUE:
            exiger(nature == CLASSE >> 8, "Classe du contrôleur de démarrage")
            cible = dict(bus=bdf[0], slot=bdf[1], fonction=bdf[2], vendeur=fournisseur,
                         produit=produit, classe=nature)
        regions = d.get("regions")
        exiger(isinstance(regions, list), "Ressources QMP")
        barres = set()
        for r in regions:
            exiger(isinstance(r, dict), "BAR QMP")
            i = entier(r.get("bar"), 5)
            espace = r.get("type")
            exiger(i not in barres and espace in ("io", "memory"), "Index ou type de BAR")
            barres.add(i)
            base, octets = r.get("address"), entier(r.get("size"))
            exiger(type(base) is int and octets > 0 and not octets & (octets - 1), "BAR mal formé")
            if base != -1:
                borne = (1 << 16) if espace == "io" else (1 << 32)
                exiger(base > 0 and base % octets == 0 and base + octets <= borne, "Étendue QMP")
                exiger(all(base + octets <= a or b <= base for a, b in intervalles[espace]),
                       "Chevauchement des BAR")
                intervalles[espace].append((base, base + octets))
            if bdf == DISQUE:
                if i == 0:
                    exiger(espace == "io" and octets == 128, "Ports VirtIO-blk")
                else:
                    exiger(i == 1 and espace == "memory" and octets == PAGE
                           and r.get("mem_type_64") is False and r.get("prefetch") is False,
                           "Mémoire VirtIO-blk")
                cible[f"bar{i}"] = [base, octets]
        if bdf == DISQUE:
            exiger(barres == {0, 1}, "BAR du disque incomplets")
    exiger(vues == set(attendus), "Inventaire Q35 incomplet")
    return cible


MOTS = ("generation etape statut segment bus devfn ident classe racine chemin bar0 index "
        "registre brut hote octets traduction granularite attributs nombre").split()
GCD = "base octets genre attributs capacites image appareil".split()


def champs(lignes, prefixe, noms):
    ligne = next(lignes, "")
    exiger(ligne.startswith(prefixe), ("Trace DXE manquante ou décalée", prefixe))
    termes = ligne[len(prefixe):].split(" ")
    exiger(len(termes) == len(noms), "Nombre de champs DXE")
    resultat = {}
    for terme, nom in zip(termes, noms):
        k, sep, v = terme.partition("=")
        exiger(k == nom and sep and re.fullmatch(r"0|[1-9][0-9]{0,19}", v)
               and int(v) <= MAX, ("Champ DXE", nom))
        resultat[k] = int(v)
    return resultat


def observation(lignes, source, generation):
    prefixe = f"DXE {source} "
    d = champs(lignes, prefixe, MOTS)
    exiger(d["generation"] == generation and d["nombre"] <= 4, "Origine ou capacité DXE")
    d["gcd"] = [champs(lignes, prefixe + f"gcd={i} ", GCD) for i in range(d["nombre"])]
    return d


def decider(d):
    """Calcul local du verdict transporté, sans admettre l'accès au BAR."""
    if 1 <= d["etape"] <= 22 and d["statut"]:
        return "indisponible"
    if (d["etape"], d["statut"]) != (100, 0):
        return "statut"
    if (d["racine"], d["chemin"]) != (1, 1):
        return "origine"
    if (d["segment"], d["bus"], d["devfn"]) != (0, 0, 40):
        return "fonction"
    if d["ident"] != IDENT or d["classe"] >> 8 != CLASSE:
        return "identite"
    if not (1 < d["bar0"] <= 65535 and d["bar0"] % 128 == 1):
        return "ports"
    if (d["index"], d["registre"]) != (1, 20):
        return "index"
    if not (0 < d["brut"] < 1 << 32 and d["brut"] % PAGE == 0):
        return "bar"
    debut, octets = d["hote"], d["octets"]
    fin = debut + octets
    if not (octets == PAGE and d["granularite"] == 32 and 0 < debut < fin <= 1 << 32):
        return "etendue"
    if d["traduction"] or debut != d["brut"]:
        return "traduction"
    if d["attributs"]:
        return "attribut"
    if not 1 <= d["nombre"] == len(d["gcd"]) <= 4:
        return "nombre"

    # Descripteurs entiers, ordonnés. Seule leur intersection avec la
    # page du BAR1 contribue à la couverture du témoin.
    curseur = debut
    for g in d["gcd"]:
        a = g["base"]
        b = a + g["octets"]
        if g["genre"] != 3:
            return "type"
        if not 0 < a < b <= MAX:
            return "plage"
        if fin <= a or b <= debut:
            return "hors"
        if a > curseur:
            return "trou"
        if max(a, debut) < curseur:
            return "ambigu"
        attributs = g["attributs"]
        cache = attributs & 31
        if attributs & ~g["capacites"] or cache & (cache - 1):
            return "attribut"
        if max(g["image"], g["appareil"]) > 3:
            return "role"
        curseur = min(fin, b)
    if curseur != fin:
        return "trou"

    appareils = {g["appareil"] for g in d["gcd"]}
    images = {g["image"] for g in d["gcd"]}
    if {1, 2} <= appareils or {1, 2} <= images:
        return "conflit"
    if appareils == {1}:
        return "enfant"
    if appareils == {2}:
        return "parent"
    return "inconnu"


def confronter(d, pci):
    # Le PE ne publie chaque groupe qu'après réussite de son étape.
    # Les étapes 18 à 21 ne publient aucun segment sans relecture stable.
    e = d["etape"]
    for borne, noms in ((6, "racine chemin"), (7, "segment bus devfn"),
                        (8, "ident classe"), (9, "bar0 index registre brut"),
                        (11, "hote octets traduction granularite attributs"), (21, "nombre")):
        if e <= borne:
            exiger(not any(d[k] for k in noms.split()), ("Champ après échec", borne))

    r = dict(identite="non-observe", bar0="non-observe", bar1="non-observe")
    if e > 6:
        exiger(d["racine"] == d["chemin"] == 1, "Origine PCI du volume EFI")
    if e > 7:
        exiger((d["segment"], d["bus"], d["devfn"]) ==
               (0, pci["bus"], 8 * pci["slot"] + pci["fonction"]), "Autre fonction")
    if e > 8:
        # query-pci n'inclut ni l'interface ni la révision PCI.
        exiger(d["ident"] == (pci["produit"] << 16 | pci["vendeur"])
               and d["classe"] >> 16 == pci["classe"], "Identité PCI discordante")
        exiger(d["classe"] >> 8 == CLASSE, "Interface PCI hors profil")
        r["identite"] = "accord"
    if e > 9:
        exiger((d["index"], d["registre"]) == (1, 20), "Autre BAR")
        for nom, valeur in (("bar0", d["bar0"] & ~3), ("bar1", d["brut"] & ~15)):
            adresse = pci[nom][0]
            if adresse != -1:
                exiger(valeur == adresse, ("Adresse QMP discordante", nom))
                r[nom] = "accord"
        exiger(1 < d["bar0"] <= 65535 and d["bar0"] % 128 == 1
               and 0 < d["brut"] < 1 << 32 and not d["brut"] & 15, "Type de BAR discordant")
    # FreePool (étape 12) est aussi appelé après échec du décodage de la
    # ressource. Dans ce cas précis les champs peuvent être tous absents.
    fenetre = ("hote", "octets", "traduction", "granularite", "attributs")
    if e > 12 or (e == 12 and any(d[k] for k in fenetre)):
        exiger(d["octets"] == pci["bar1"][1] and d["hote"] == d["brut"]
               and d["granularite"] == 32, "Étendue de BAR discordante")
    if e > 21:
        exiger(d["nombre"] > 0, "Aucun descripteur GCD après relecture")
    return r


def historique(texte):
    """Retirer les seules traces DXE. Les autres contrôles restent ceux de v3."""
    return "\n".join(x for x in texte.splitlines() if not x.startswith("DXE "))


def chronologie(texte, amont, generation):
    # Le BSP relit la pièce transportée, sans refaire l'interrogation EFI.
    bornes = [i for i, x in enumerate(amont) if x.startswith("AMONT bsp ")]
    exiger(len(bornes) == 1 and bornes[0] > 0 and
           amont[0].startswith("NVS amont lecture=1 ") and
           amont[bornes[0] - 1].startswith("NVS limine "), "Bornes DXE")
    utiles = set(amont)
    traces = iter(x for x in texte.splitlines()
                  if x in utiles or x.lstrip().startswith("DXE"))
    efi = observation(traces, "efi", generation)
    for ligne in amont[:bornes[0]]:
        exiger(next(traces, None) == ligne, "Chronologie DXE")
    bsp = observation(traces, "bsp", generation)
    exiger(bsp == efi, "Transport du relevé DXE discordant")
    constat = decider(bsp)
    exiger(constat != "statut", "Étape ou statut DXE impossible")
    exiger(next(traces, None) ==
           f"DXE bsp constat={constat} exclusivite=inconnue droit=aucun",
           "Verdict du BSP ou portée de la preuve")
    exiger(list(traces) == amont[bornes[0]:], "Observation DXE tardive")
    return efi, bsp, constat


def relire(texte, cas, memoire_mio, generation, qmp):
    exiger(cas in CAS and (memoire_mio == 384 or cas in CAS[:2]), "Scénario DXE")
    exiger(type(generation) is int and 0 < generation <= MAX, "Génération DXE")
    pci = topologie(qmp)
    reseau = historique(texte)
    bilan = v3.relire(reseau, cas, memoire_mio, generation)
    efi, bsp, constat = chronologie(texte, v3.evenements(reseau), generation)
    comparaison = confronter(efi, pci)
    return dict(bilan, dxe=dict(efi=efi, bsp=bsp, constat=constat,
                                exclusivite="inconnue", droit="aucun", qmp=pci,
                                comparaison=comparaison))


def paires(elements):
    resultat = dict(elements)
    exiger(len(resultat) == len(elements), "Champ JSON en double")
    return resultat


def lire_json(brut):
    donnees = json.loads(brut, object_pairs_hook=paires)
    exiger(isinstance(donnees, dict), "Pièce de campagne DXE")
    return donnees


def lancement(entrees, mesures):
    v = entrees.get("format_nvs")
    exiger(type(v) is int and v == 4 and entrees.get("usage_dxe") == "DXE001",
           "Édition ou usage DXE discordant")
    g = entrees.get("generation")
    exiger(type(g) is int and 0 < g <= MAX and type(mesures.get("generation")) is int
           and mesures["generation"] == g, "Lancement du témoin QMP")
    image = entrees.get("image")
    exiger(isinstance(image, str) and re.fullmatch(r"[a-f0-9]{64}", image)
           and mesures.get("image") == image, "Image du témoin QMP")
    exiger(mesures.get("phase") == "arret-bsp", "Borne du témoin QMP")
    memoire = entrees.get("memoire_mio")
    exiger(type(memoire) is int and memoire in (384, 4096), "Mémoire Q35 hors campagne")
    return memoire, g, mesures.get("pci")


def relire_serie(p):
    p = Path(p)
    exiger(p.name == "serie.log", "Chemin de la série")
    entrees = lire_json(p.with_name("entrees.json").read_bytes())
    qmp = p.with_name("qmp.json")
    exiger(qmp.is_file(), "Observation QMP absente")
    memoire, g, pci = lancement(entrees, lire_json(qmp.read_bytes()))
    return relire(p.read_bytes().decode(errors="replace"), p.parent.name, memoire, g, pci)
