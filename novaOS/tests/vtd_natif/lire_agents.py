# SPDX-License-Identifier: MIT
"""Relire les agents EFI du seul 82574L Q35, avant toute remise.

Les deux projections du relevé traversent le même transport. query-pci
recoupe la topologie visible à l'arrêt, jamais les handles ni les usages.
"""
from pathlib import Path
import re

import lire_continuite_nvs as v2
import lire_enfant_efi as v3
import lire_dxe as v4
import lire_ouvertures as v5
from lire_remise_invitee import exiger


MODES = v3.MODES
CAS = ("amont-ok-tgp", "amont-ok-alx")
BAR = 0x20000
MAX = v4.MAX
UNSUPPORTED = (1 << 63) | 3


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection des agents EFI")
    return cas


def topologie(qmp):
    """Q35 mono-segment, sans pont aval, fonction Ethernet à part du disque."""
    exiger(isinstance(qmp, list) and len(qmp) == 1 and isinstance(qmp[0], dict), "Bus QMP")
    appareils = qmp[0].get("devices")
    exiger(isinstance(appareils, list) and all(isinstance(d, dict) for d in appareils), "PCI QMP")
    cibles = [d for d in appareils if d.get("slot") == 7]
    exiger(len(cibles) == 1, "Cible 82574L absente ou répétée")
    nic = cibles[0]
    voisins = [d for d in appareils if d is not nic]
    disque = v4.topologie([dict(qmp[0], devices=voisins)])
    exiger(nic.get("qdev_id") == "ethernet" and "pci_bridge" not in nic and
           all(d.get("qdev_id") != "ethernet" for d in voisins) and
           [v4.entier(nic.get(k)) for k in ("bus", "slot", "function")] == [0, 7, 0],
           "Emplacement 82574L")
    ident, classe = nic.get("id"), nic.get("class_info")
    exiger(isinstance(ident, dict) and isinstance(classe, dict) and
           (v4.entier(ident.get("vendor")), v4.entier(ident.get("device")),
            v4.entier(classe.get("class"))) == (0x8086, 0x10d3, 0x0200), "Identité 82574L")

    # Géométrie du banc fermé, banc_q35.rs::verifier_apertures.
    regions = nic.get("regions")
    exiger(isinstance(regions, list) and 1 <= len(regions) <= 4, "BAR du 82574L")
    plages = [(r["type"], r["address"], r["address"] + r["size"])
              for d in voisins for r in d["regions"] if r["address"] >= 0]
    barres = {}
    for r in regions:
        exiger(isinstance(r, dict), "BAR Ethernet absent")
        i = v4.entier(r.get("bar"), 3)
        adresse, taille = r.get("address"), v4.entier(r.get("size"))
        nature = "io" if i == 2 else "memory"
        exiger(i not in barres and r.get("type") == nature
               and taille == (BAR, BAR, 32, 0x4000)[i] and type(adresse) is int,
               "Étendue Ethernet")
        if nature == "memory":
            exiger(r.get("prefetch") is False and r.get("mem_type_64") is False,
                   "Type du BAR mémoire")
        if adresse != -1:
            fin = adresse + taille
            exiger(adresse > 0 and not adresse % taille and fin <= 1 << (16 if i == 2 else 32)
                   and all(t != nature or b <= adresse or fin <= a for t, a, b in plages),
                   "Chevauchement ou alignement de BAR")
            plages.append((nature, adresse, fin))
        barres[i] = [adresse, taille]
    exiger(0 in barres, "BAR0 Ethernet absent")
    return dict(bus=0, slot=7, fonction=0, vendeur=0x8086, produit=0x10d3, classe=0x0200,
                disque=disque, **{f"bar{i}": v for i, v in barres.items()})


def dxe(d, pci):
    # Les étapes avant succès ne transportent que les groupes achevés.
    e, statut = d["etape"], d["statut"]
    exiger((e, statut) == (100, 0) or (1 <= e <= 22 and statut), "Étape DXE")
    for borne, noms in ((6, "racine chemin"), (7, "segment bus devfn"),
                        (8, "ident classe"), (9, "bar0 index registre brut"),
                        (11, "hote octets traduction granularite attributs"), (21, "nombre")):
        if e <= borne:
            exiger(not any(d[k] for k in noms.split()), ("Champ après échec", borne))
    r = dict(identite="non-observe", bar0="non-observe")
    if e > 6:
        exiger(d["racine"] == d["chemin"] == 1, "Chemin PCI distinct du volume")
    if e > 7:
        exiger((d["segment"], d["bus"], d["devfn"]) ==
               (0, pci["bus"], 8 * pci["slot"] + pci["fonction"]), "Autre fonction PCI")
    if e > 8:
        # query-pci n'établit ni la révision ni l'interface PCI.
        exiger(d["ident"] == (pci["produit"] << 16 | pci["vendeur"])
               and d["classe"] >> 16 == pci["classe"]
               and d["classe"] >> 8 == 0x020000, "Identité PCI discordante")
        r["identite"] = "accord"
    if e > 9:
        exiger((d["index"], d["registre"]) == (0, 16) and d["bar0"] == d["brut"]
               and 0 < d["brut"] < 1 << 32 and d["brut"] % BAR == 0, "Autre BAR")
        if pci["bar0"][0] != -1:
            exiger(d["brut"] == pci["bar0"][0], "Base Ethernet discordante")
            r["bar0"] = "accord"
    # FreePool peut échouer après un refus du décodage de la plage.
    fenetre = ("hote", "octets", "traduction", "granularite", "attributs")
    if e > 12 or (e == 12 and any(d[k] for k in fenetre)):
        exiger(d["octets"] == pci["bar0"][1] and d["hote"] == d["brut"]
               and d["traduction"] == d["attributs"] == 0 and d["granularite"] == 32,
               "Étendue Ethernet discordante")
    if e > 21:
        exiger(1 <= len(d["gcd"]) == d["nombre"] <= 4, "Couverture GCD absente")
    if e != 100:
        return "indisponible", r
    a, b = d["hote"], d["hote"] + BAR
    curseur = a
    for g in d["gcd"]:
        x, y = g["base"], g["base"] + g["octets"]
        attribut, cache = g["attributs"], g["attributs"] & 31
        exiger(g["genre"] == 3 and 0 < x < y <= MAX and max(a, x) == curseur < min(b, y),
               "Plage GCD incohérente, trou ou chevauchement")
        exiger(not attribut & ~g["capacites"] and not cache & (cache - 1), "Attribut GCD")
        exiger(max(g["image"], g["appareil"]) <= 3, "Rôle GCD")
        curseur = min(b, y)
    exiger(curseur == b, "Fin du BAR non couverte")
    appareils = {g["appareil"] for g in d["gcd"]}
    if {1, 2} <= appareils or {1, 2} <= {g["image"] for g in d["gcd"]}:
        return "conflit", r
    return ("enfant" if appareils == {1} else "parent" if appareils == {2} else "inconnu"), r


def ouvertures(o, d, constat):
    # Les quatre listes portent cette fois sur le pont et la fonction 07.0.
    # Les contrôles indépendants des adresses reprennent les deltas de v5.
    if o["etape"] != 100:
        exiger(1 <= o["etape"] <= 7 and o["statut"] and
               not any(o["images"] + o["appareils"] + o["nombres"]), "Ouvertures après échec")
        return "indisponible", 0, 0
    exiger(o["statut"] == 0, "Statut des ouvertures")
    if constat not in ("enfant", "parent", "inconnu"):
        return "dxe", 0, 0
    n = d["nombre"]
    exiger(not any(o["images"][n:] + o["appareils"][n:]), "Rôle au-delà du dernier segment")
    for identites, role in (("images", "image"), ("appareils", "appareil")):
        for i, g in zip(o[identites], d["gcd"]):
            exiger(i <= v5.DERNIER and {0: 0, 2: 1, 3: 2}.get(i, 3) == g[role], "Rôle GCD")
    tables = []
    for source, lignes in zip((3, 2, 3, 2), o["listes"]):
        table = {}
        for ligne in lignes:
            a, c, u, nb = (ligne[k] for k in v5.CHAMPS)
            if not (1 <= a <= v5.DERNIER and c <= v5.DERNIER):
                return "identite", 0, 0
            if not nb:
                return "compte", 0, 0
            if u not in (1, 2, 4, 8, 16, 32, 48):
                return "attribut", 0, 0
            if u in (32, 48):
                return ("exclusif" if u == 32 else "pilote-exclusif"), 0, 0
            if u in (8, 16):
                permis = c == source if u == 16 else c >= 4 or (source, c) == (3, 2)
                if a < 4 or a == c or not permis:
                    return "controleur", 0, 0
            if (a, c, u) in table:
                return "doublon", 0, 0
            table[a, c, u] = nb
        tables.append(table)
    if any(v5.variation(tables[i], tables[i + 2]) is None for i in (0, 1)):
        return "changement", 0, 0
    candidats = [[(a, nb) for (a, c, u), nb in tables[i].items() if (c, u) == (cible, usage)]
                 for i, cible, usage in ((2, 3, 16), (2, 2, 8), (3, 2, 16))]
    if any(len(g) > 1 or (g and g[0][1] != 1) for g in candidats):
        return "ambigu", 0, 0
    pont, enfant, pilote = (g[0][0] if g else 0 for g in candidats)
    bus = pont if enfant else 0
    if (bus and enfant != bus) or (bus and bus == pilote):
        return "ambigu", 0, 0
    return ("ok" if bus and pilote else "incomplet"), bus, pilote


AGENT = "agent binding image parent version etape statut octets code direct statut_image".split()


def relever(lignes, origine, generation):
    d = v4.observation(lignes, origine, generation)
    o = v5.observation(lignes, origine, generation)
    prefixe = f"AGT {origine} "
    a = v4.champs(lignes, prefixe, ("generation", "etape", "statut", "nombre"))
    exiger(a["generation"] == generation and a["nombre"] <= 32, "Génération ou capacité AGT")
    a["agents"] = [v4.champs(lignes, prefixe + f"rang={i} ", AGENT)
                   for i in range(a["nombre"])]
    exiger(all(v <= v5.U32 for l in a["agents"] for k, v in l.items()
               if k not in ("statut", "statut_image", "octets")), "Champ AGT hors u32")
    return d, o, a


def coherent(l):
    a, b, i, p, v, e, s, n, code, direct, si = (l[k] for k in AGENT)
    if direct != int(s == UNSUPPORTED) or v > v5.U32:
        return False
    if direct:
        if b or v or code or i != (0 if e == 4 else a):
            return False
    elif (s and e != 1) or (e >= 4 and (b != a or not i)):
        return False
    if e in (1, 2):
        return not any((direct, b, i, v, p, n, code)) and si == MAX
    if e == 3:
        return not direct and si == MAX and not (p or n or code) and (b != a or not i)
    if e in (4, 5):
        return not (p or n or code) and (e == 4 or si == 0)
    if e == 6:
        return si == code == 0
    if e == 7:
        return not direct and si == 0 and n > 0 and code < 7
    return (e == 100 and not si and n > 0 and p != i
            and (direct or i != 1) and code == (0 if direct else 7))


def inventaire(a, o, admis):
    # La liste des cibles n'inclut ni les contrôleurs seuls, ni les seuls
    # DeviceHandle GCD. Une consultation en échec ne résout pas la cible.
    if a["etape"] in (5, 6, 7) and a["statut"] == MAX and not (a["nombre"] or a["agents"]):
        return "indisponible", {}
    if (a["etape"], a["statut"]) != (100, 0):
        return "statut", {}
    if not admis:
        return "ouvertures", {}
    if a["nombre"] > 32:
        return "capacite", {}
    if len(a["agents"]) != a["nombre"]:
        return "queue", {}
    cibles = {l["agent"] for liste in o["listes"] for l in liste}
    cibles.update(x for x in o["images"] if x)
    vus = set()
    valides = {}
    vues = {}
    for ligne in a["agents"]:
        cle = ligne["agent"]
        if not (1 <= cle <= v5.DERNIER) or max(ligne[k] for k in ("binding", "image", "parent")) > 235:
            return "identite", {}
        if cle in vus:
            return "doublon", {}
        if not coherent(ligne):
            return "relation", {}
        vus.add(cle)
        if ligne["etape"] == 100:
            image = ligne["image"]
            faits = (ligne["parent"], ligne["octets"])
            if vues.setdefault(image, faits) != faits:
                return "contradiction", {}
            valides[cle] = ligne
    return ("ok", valides) if vus == cibles else ("cibles", {})


def analyser(d, o, a, pci):
    constat, comparaison = dxe(d, pci)
    ouv, bus, pilote = ouvertures(o, d, constat)
    admis = ouv in ("ok", "incomplet")
    inv, valides = inventaire(a, o, admis)
    exiger(inv != "statut", "Statut du dictionnaire des agents")
    if d["etape"] != 100:
        exiger((o["etape"], o["statut"]) == (6, MAX), "Ouvertures après interruption DXE")
    if o["etape"] != 100:
        exiger((a["etape"], a["statut"]) == (6, MAX), "Agents sans ouvertures")

    pont, nic = o["listes"][2:] if admis else ([], [])
    freres = {l["controleur"] for l in pont if l["attributs"] == 8}
    enfants = [l for l in nic if l["attributs"] == 8]
    enfant = 0
    if len(enfants) == 1:
        l = enfants[0]
        if (l["agent"] == pilote and l["compte"] == 1 and
                l["controleur"] not in freres | {bus, pilote}):
            enfant = l["controleur"]
    autres = [l for l in nic if not ((pilote and l["attributs"] == 16)
                                     or (enfant and l["attributs"] == 8))]
    # Les autres enfants du pont restent visibles dans les listes brutes.
    for l in pont:
        cible = l["controleur"]
        if bus and cible == 2 and l["attributs"] == 8:
            continue
        if cible == 2 or (enfant and cible == enfant) or l["agent"] == pilote:
            autres.append(l)
    inconnus = sum(l["agent"] not in valides for l in autres)
    # Une image chargée directement laisse la liaison à établir.
    images = {k: l["image"] for k, l in valides.items() if not l["direct"]}
    liaisons = sum(k in images for k in (bus, pilote))
    lignes = sum(bool(k) for k in (bus, pilote, enfant))
    cibles = {3, 2, enfant, bus, pilote}
    commun = (lignes == 3 and liaisons == 2 and len(cibles) == 5
              and images[bus] != images[pilote]
              and all(images[k] not in cibles - {k} for k in (bus, pilote)))

    def uniforme(nom):
        valeurs = set(o[nom][:d["nombre"]]) if admis else set()
        return next(iter(valeurs)) if len(valeurs) == 1 else 0

    image, appareil = uniforme("images"), uniforme("appareils")
    affectation = appareil == 2
    # Les conditions absentes restent des veto. La sonde ne fournit pas
    # les mesures indépendantes, une fin des usages ni un gel du titre.
    refus = (("dxe", constat not in ("enfant", "parent", "inconnu")),
             ("ouvertures", not admis), ("inventaire", inv != "ok"),
             ("bus", not bus), ("pilote", not pilote), ("enfant", not enfant),
             ("inconnus", inconnus), ("liaisons", liaisons < 2), ("autres", autres),
             ("graphe", not commun), ("affectation", not affectation))
    motif = next((nom for nom, vrai in refus if vrai), "provenance")
    graphe = dict(dxe=constat, ouvertures=ouv, inventaire=inv, bus=bus, pilote=pilote,
                  enfant=enfant, lignes=lignes, autres=len(autres), inconnus=inconnus,
                  liaisons=liaisons, commun=int(commun))
    remise = dict(motif=motif, image=image, appareil=appareil, affectation=int(affectation),
                  image_bus=int(image == images.get(bus)), image_pilote=int(image == images.get(pilote)),
                  mesures=0, exhaustif=0, gel=0, fin=0, transfert=0, droit="aucun")
    return graphe, remise, comparaison


def evenements(texte):
    gardes = set(v3.evenements(texte))
    return [s for s in texte.splitlines()
            if s in gardes or s.lstrip().startswith(("DXE", "OUV", "AGT", "VTDM ", "N825 "))]


class Serie(v2.Continuite):
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))

    def attendre(self, attendu):
        # Conserver intégralement le contrôle des refus BSP de la v2,
        # complété par les deux compteurs de poses et de lectures de la v3.
        if attendu.startswith("FERME preuve "):
            super().attendre("ENFANT avant poses=0 mots=0")
        elif attendu.startswith("FERME retour "):
            super().attendre("ENFANT fin poses=0 mots=0")
        super().attendre(attendu)


def ligne_bsp(nom, champs):
    return f"AGT bsp {nom} " + " ".join(f"{k}={v}" for k, v in champs.items())


def comptage(o, motif):
    # Somme des OpenCount sur chaque instantané, puis différence par
    # protocole après validation des clés et de chaque variation. Aucune
    # attribution implicite du delta au programme d'observation.
    if motif not in ("ok", "incomplet"):
        return dict(comptes=None, observateur=None, delta=None)
    comptes = [sum(l["compte"] for l in liste) for liste in o["listes"]]
    pe = [sum(l["compte"] for l in liste if l["agent"] == 1) for liste in o["listes"]]
    delta = [comptes[i + 2] - comptes[i] for i in (0, 1)]
    return dict(comptes=comptes, observateur=pe, delta=delta)


def relire(texte, cas, memoire_mio, generation, qmp):
    exiger(cas in CAS and type(generation) is int and 0 < generation <= MAX, "Origine des agents")
    pci = topologie(qmp)
    s = Serie(texte)
    efi = relever(s.lignes, "efi", generation)
    lectures = [s.carte(f"amont lecture={n}") for n in (1, 2)]
    exiger(lectures[0] == lectures[1], "Lectures amont discordantes")
    famille = cas.rsplit("-", 1)[1]
    description, = s.lire(r"ENFANT efi (.+)")
    enfant = v3.designation(description, "ok", famille, generation)
    origine = f"famille={famille} variante=0 generation={generation}"
    s.attendre(f"AMONT efi {origine} etape=avant-relais")
    s.lire(r"NovaOS v0\.(?:20\.0|25\.3|26\.[0-3])")  # preuves archivées, puis version courante
    bsp, limine = s.carte("bsp"), s.carte("limine")
    for nom in v2.PAGES:
        exiger(limine[nom]["attributs"] == lectures[0][nom]["attributs"], "Attributs NVS discordants")
    copies = relever(s.lignes, "bsp", generation)
    exiger(copies == efi, "Transport des agents EFI discordant")
    graphe, remise, comparaison = analyser(*copies, pci)
    s.attendre(ligne_bsp("graphe", graphe))
    s.attendre(ligne_bsp("remise", remise))
    s.attendre(f"AMONT bsp {origine} decision=non motif=controle-efi")
    bilan = v2.refus(s, cas, famille, memoire_mio, generation, "controle-efi")
    for borne in ("premier", "dernier"):
        cadre = int(bilan[borne], 16)
        exiger(cadre < 1 << 48, "Cadre du domaine hors masque physique")
        for nom in v2.PAGES:
            p = bsp[nom]
            exiger(not p["debut"] <= cadre < p["debut"] + p["octets"], "Cadre dans les plages NVS")
    return dict(bilan, enfant=dict(efi=enfant, gestionnaire=None, poses=0, mots=0),
                nvs=dict(amont=lectures, bsp=bsp, limine=limine, injection=None),
                dxe=dict(efi=efi[0], bsp=copies[0], constat=graphe["dxe"], qmp=pci,
                         rapprochement=comparaison),
                ouvertures=dict(efi=efi[1], bsp=copies[1], constat=graphe["ouvertures"],
                                **comptage(copies[1], graphe["ouvertures"])),
                agents=dict(efi=efi[2], bsp=copies[2], graphe=graphe, remise=remise))


def lancement(entrees, mesures):
    version = entrees.get("format_nvs")
    exiger(type(version) is int and version == 6 and entrees.get("usage_dxe") == "NICDX001"
           and entrees.get("usage_ouvertures") == "NICOUV01"
           and entrees.get("usage_agents") == "AGT001", "Édition ou usages EFI")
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
