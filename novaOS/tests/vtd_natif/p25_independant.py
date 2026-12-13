# SPDX-License-Identifier: MIT
"""Recouper le rapport P25 hors ligne, pièce par pièce.

Aucun import du collecteur ni de son adaptateur. L'unité de comparaison
est l'enregistrement avec son ancre dans la pièce. Un ordre différent en
mémoire est admis si l'ancre voyage avec lui. Les résultats retournés ici
sont des décomptes, jamais la transcription privée ni un titre de remise.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID


DOC = Path(__file__).resolve().parents[2] / "docs" / "validation"
B = "P25-2B-D"
SOMMES = {
    "P25-1-D": "da541b987b96d1e51e006843387992896e114d62119d25cc0b3ad9a1b585a11b",
    "P25-1-M": "4f9ff89ef86363e9fd33a190661411f11bd576cc727d85d9e408e0ee8e7e9fab",
    "P25-2-D": "21fd3edfd559468198cceef3bd10cb5bb4cf6482dd0458150f1b8632d9c26978",
    "P25-2-M": "99b36728dcb085e2f6edccc5ae6e20d71c15a921ff2b07971fffa87ec415c65e",
    B: "01a57a7f1989887c5b8d873bfab34991b5925845f46901e3f83909bf583f038c",
}
PUBLIC = "7dcc18f6875d63dace77fafc7ccbe57e6fc65407325d0fa53bea999205591f44"


def exiger(condition, detail):
    if not condition:
        raise ValueError(detail)


def lecture(chemin, empreinte):
    # Plafond du corpus figé, y compris les pages compactes.
    try:
        with chemin.open("rb") as fichier:
            contenu = fichier.read(24001)
    except OSError as erreur:
        raise ValueError("Pièce P25 indisponible") from erreur
    exiger(len(contenu) <= 24000 and sha256(contenu).hexdigest() == empreinte,
           "Empreinte fichier")
    return contenu.decode("ascii")


def corps(texte, nom):
    lignes, numero = [], 0
    edition = nom.rsplit("-", 1)[0]
    pas = 19 if nom == B else 16
    for ligne in texte.splitlines():
        if ligne.startswith(edition + "  PAGE "):
            numero += 1
            exiger(ligne.startswith(f"{edition}  PAGE {numero}/") and len(lignes) == (numero - 1) * pas,
                   "Pagination")
        elif not ligne.startswith(("PHOTO ", "SHA256 ", "FIN P25-")):
            lignes.append(ligne)
    somme = sha256("\n".join(lignes).encode("ascii")).hexdigest()
    exiger(f"SHA256 {somme.upper()}" in texte.splitlines()
           and texte.count(f" ID {somme[:12].upper()} ") == numero, "Empreinte corps")
    return lignes, somme


def ident(valeur):
    return None if valeur == "-" else int(valeur)


def detail(f, lignes, d):
    f["offres"] = []
    if d:
        f.update(versions=[], origines=[], origines_liaisons=[])
    else:
        f.update(numeros_ouvertures=[], numeros_liaisons=[], dependances=[], versions_liaisons=[],
                 numeros_images=[], fichiers_fv=[], reserves=[])
    chemin = b""
    for rang, ligne in enumerate(lignes, 1):
        if ligne.startswith(("FICHIER FV ", "VOLUME FV ")):
            balise = 6 if ligne.startswith("FICHIER ") else 7
            chemin += bytes((4, balise, 20, 0)) + UUID(ligne.split()[-1]).bytes_le
        if ligne.startswith("PATH SHA256 "):
            # Somme du chemin EFI déclaré, sans attester le contenu de l'image.
            exiger(sha256(chemin + bytes.fromhex("7fff0400")).hexdigest() == ligne.split()[-1].lower(),
                   "Chemin FV")
            chemin = b""
        if ligne.startswith("RESERVE "):
            f["reserves"].append(ligne[8:])
        ancre = [(rang - 1) // 16 + 1, (rang - 1) % 16 + 1, 1]
        lien = re.fullmatch(r"(?:(ROOT|PCI) )?(\d+) A(\d+) C(-|\d+) (..) N(\d+)(?: (\S+))?", ligne)
        if lien:
            prefixe, h, a, c, t, n, suffixe = lien.groups()
            f["ouvertures"].append([int(h), int(a), ident(c), int(t, 16), int(n), prefixe or suffixe])
            if d:
                f["origines"].append(ancre)
            else:
                f["numeros_ouvertures"].append(rang)
        binding = re.fullmatch(r"B(\d+) D(\d+) I(\d+) VER (\w+) R=(.*)", ligne)
        if binding:
            b, declare, image, version, rappels = binding.groups()
            f["liaisons"].append([int(b), int(declare), int(image), rappels == "DANS IMAGE"])
            if d:
                f["versions"].append(int(version, 16))
                f["origines_liaisons"].append(ancre)
            else:
                f["numeros_liaisons"].append(rang)
                f["versions_liaisons"].append(int(version, 16))
        image = re.fullmatch(r"I(\d+) P(\d+|-) V(\d+) OCTETS (\d+)", ligne)
        if image:
            entree = list(map(ident, image.groups()))
            if not d:
                entree.append(lignes[rang + 2] == "CHARGEMENT I" + image[1])
                f["numeros_images"].append(rang)
                f["fichiers_fv"].append([entree[0], lignes[rang].split()[-1],
                                          lignes[rang + 1].split()[-1].lower()])
            f["images"].append(entree)
        offre = re.fullmatch(r"ENFANT H(\d+) OFFRE (\S+)", ligne)
        if offre:
            f["offres"].append([int(offre[1]), offre[2]])
        dep = re.fullmatch(r"DEPENDANCE H(\d+) BLOC=(.) DISQUE=(.) FS=(.) BOOT=(.)", ligne)
        if dep:
            f["dependances"].append([int(dep[1]), *(x == "1" for x in dep.groups()[1:])])


def compact(f, lignes):
    f.update(protocoles={}, marques=[], comptes=[], versions=[], origines=[],
             origines_liaisons=[], origines_comptes=[])
    for rang, ligne in enumerate(lignes):
        page, numero = divmod(rang, 19)
        for mot in re.finditer(r"\S+", ligne):
            token = mot[0]
            ancre = [page + 1, numero + 1, mot.start() + 1]
            if token[:1].isdigit() and ">A" in token:
                chaine, t, n, proto = token.split("/")
                h, a, c = chaine.split(">")
                f["ouvertures"].append([int(h.rstrip("SB")), int(a[1:]), ident(c.rstrip("SB")),
                                        int(t, 16), int(n), proto])
                f["marques"].append([h.lstrip("0123456789"), c.lstrip("-0123456789")])
                f["origines"].append(ancre)
            elif token.startswith("A") and re.match(r"A\d+/", token):
                a, zt, k, n, s, b = token.split("/")
                f["comptes"].append([int(a[1:]), zt[0], int(zt[1:], 16), int(k), int(n), int(s), int(b)])
                f["origines_comptes"].append(ancre)
            elif re.match(r"B\d+=D", token):
                chaine, version, rappels = token.split(".")
                f["liaisons"].append([int(x[1:]) for x in chaine.split("=")] + [rappels == "R1"])
                f["versions"].append(int(version, 16))
                f["origines_liaisons"].append(ancre)
            elif re.match(r"I\d+/", token):
                f["images"].append(list(map(ident, token[1:].split("/")[:4])))
            elif re.match(r"G\d+=", token):
                cle, guid = token.split("=")
                f["protocoles"][cle] = guid
    # Recouper également la projection publiée, qui ne contient pas les pages.
    publie = json.loads(lecture(DOC / "v025-p25-2b/resultats/observations.json", PUBLIC))
    groupes(f)
    exiger(f["sha256_corps"].upper() == publie["sha256"] and len(f["protocoles"]) == 33
           and f["parents_multiples"] == publie["parents_multiples"]
           and f["images_partagees"] == publie["images_partagees"]
           and f["pci_ouvertures"] == publie["pci"], "Projection 2B")


def groupes(f):
    parents, images = defaultdict(set), defaultdict(set)
    for h, a, c, t, n, p in f["ouvertures"]:
        if t == 8:
            parents[str(c)].add(h)
    for a, _, image, _ in f["liaisons"]:
        images[str(image)].add(a)
    for nom, regroupement in (("parents_multiples", parents), ("images_partagees", images)):
        f[nom] = {k: sorted(v) for k, v in regroupement.items() if len(v) > 1}


def source(nom, pages):
    premier = nom.startswith("P25-1-")
    d = nom.endswith("-D")
    dossier = "v025-passif-cible" if premier else "v025-p25-2"
    chemin = pages if nom == B else DOC / dossier / "resultats" / (nom[-1] + ".txt")
    texte = lecture(chemin, SOMMES[nom])
    f = dict(sha256=SOMMES[nom], tronque=False, ouvertures=[], liaisons=[],
             nic=None, boot=None, handles=None, lignes_globales=None)
    if d:
        f.update(sha256_corps=None, pci_ouvertures=None, stockage=None, zone=None, nvme=None,
                 origines=[], origines_liaisons=[], marques=[], protocoles={}, versions=[], images=[],
                 parents_multiples={}, images_partagees={}, offres=[], comptes=[],
                 origines_comptes=[], lignes_hors_comptes=None)
    else:
        f.update(bdf="0000:03:00.0", pci_io=15)
    if premier:
        # DRIVER/ENFANT sont ici des comptes. Aucun identifiant n'est disponible.
        compte = int(re.search(r"PCI_IO OUVERTURES (\d+)", texte)[1])
        exiger("A8 FERME / AUCUNE ADMISSION" in texte and "DRIVER 1 ENFANT 1" in texte
               and "ROOT->NIC LIGNES 1 OUVERTURES 1" in texte, "P25-1")
        if d:
            f.update(pci_ouvertures=compte, gestions=1, enfants_pci=1, racine_lignes=1,
                     racine_ouvertures=1, lgmr_inactif=True,
                     limites=["comptes_seuls", "aucun_handle", "voisin_non_identifie"])
        else:
            f.update(bar0=0xdf100000, nic_04=0x100007, commande=7, intx_masque=False,
                     agregats=dict(driver=1, enfant=1, racine_lignes=1,
                                   racine_ouvertures=1, autres=compte - 2))
        return f
    lignes, f["sha256_corps"] = corps(texte, nom)
    h = list(map(int, re.findall(r"\b\d+\b", lignes[2])))
    f["nic"], f["boot"], f["handles"], f["lignes_globales"] = h[:4]
    f["tronque"] = "STOP TRONQUE / INEXPLOITABLE" in lignes
    f["images"] = []
    if nom == B:
        f.update(racines=1, gestions=1, stockage=7, agents=28, zone=h[4],
                 sha256_observations=PUBLIC, pci_ouvertures=43, lignes_hors_comptes=129,
                 limites=["extrait_cible", "get_exterieur_sans_cible", "marques_s_b_sans_preuve_nvme"])
        compact(f, lignes)
    elif d:
        f.update(racines=1, gestions=1, enfants_pci=1, racine=406, autres_enfants=20,
                 stockage=7, boot_dessous=1,
                 limites=["stop_tronque", "suite_inconnue", "stockage_sous_racine_seulement"])
        detail(f, lignes, d)
        groupes(f)
    else:
        f.update(racine=219, lignes=len(lignes), stockage_dessous=13,
                 boot_dessous=1, autres_enfants_racine=15)
        detail(f, lignes, d)
    return f


def forme(f):
    """Trio attesté dans le seul extrait, premier veto du dossier entier à part."""
    c = dict(portee="absente", premier="identifiants", commun=None, racine=None, nic=None,
             enfant=None, bus=None, pilote=None, lignes=0, liaisons=0, autres_pci=0,
             comptes_pci=0, transfert=False)
    nic = f["nic"]
    if nic is None:
        return c
    racines = [x for x in f["ouvertures"] if x[5] == "ROOT" and x[2:4] == [nic, 8]]
    pci = [x for x in f["ouvertures"] if x[0] == nic and x[5] == "PCI"]
    gestion = [x for x in pci if x[3] == 16]
    enfants = [x for x in pci if x[3] == 8]
    exiger(len(racines) == len(gestion) == len(enfants) == 1, "Trio ambigu")
    racine, bus = racines[0][:2]
    enfant, pilote = enfants[0][2], gestion[0][1]
    exiger(gestion[0][2] == nic and enfants[0][1] == pilote and enfant != f["boot"]
           and all(x[4] == 1 for x in (racines[0], gestion[0], enfants[0])), "Cible, agent ou compte")
    roles = {racine, nic, enfant, bus, pilote}
    exiger(len(roles) == 5 and all(roles), "Alias de rôles")
    couples = []
    for agent in (bus, pilote):
        liens = [x for x in f["liaisons"] if x[0] == agent]
        exiger(len(liens) == 1, "Liaison manquante ou répétée")
        _, declare, image, ok = liens[0]
        exiger(declare == agent and ok and image and image not in roles - {agent}
               and sum(img[0] == image for img in f["images"]) == 1,
               "Liaison locale ou image manquante")
        couples.append([agent, image])
    exiger(couples[0][1] != couples[1][1], "Images du trio confondues")
    autres = len(pci) - 2
    exiger(f["tronque"] or autres, "Absence de veto hors corpus")
    c.update(portee="extrait" if f["tronque"] else "relations",
             premier="tronque" if f["tronque"] else "autres", commun=True,
             racine=racine, nic=nic, enfant=enfant, bus=couples[0], pilote=couples[1],
             lignes=3, liaisons=2, autres_pci=autres, comptes_pci=sum(x[4] for x in pci))
    return c


def texte_json(valeur):
    # La comparaison Python native confond False, 0 et 0.0.
    try:
        return json.dumps(valeur, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as erreur:
        raise ValueError("Format du rapport") from erreur


def normaliser(f, nom):
    out = dict(f)
    # Les colonnes d'origine ne sont jamais triées indépendamment de la relation.
    familles = {
        "ouvertures": ("origines", "marques", "numeros_ouvertures"),
        "liaisons": ("origines_liaisons", "versions", "versions_liaisons", "numeros_liaisons"),
        "comptes": ("origines_comptes",),
        "images": ("numeros_images", "fichiers_fv"),
        "offres": (),
        "dependances": (),
    }
    for cle, associees in familles.items():
        if cle not in out:
            continue
        lignes = out.pop(cle)
        exiger(type(lignes) is list, cle)
        colonnes = [lignes]
        for k in associees:
            if k not in out or (k == "marques" and nom != B):
                continue
            annexe = out.pop(k)
            exiger(type(annexe) is list and len(annexe) == len(lignes), "Origines incomplètes")
            colonnes.append(annexe)
        out[cle] = Counter(map(texte_json, zip(*colonnes)))
    return out


def comparer(attendu, obtenu, objet):
    exiger(type(obtenu) is dict and obtenu.keys() == attendu.keys(), objet + " champs")
    for cle, valeur in attendu.items():
        exiger(texte_json(valeur) == texte_json(obtenu[cle]), objet + " " + cle)


def bilan(f):
    lignes = f["ouvertures"]
    ids = {x for r in lignes for x in r[:3] if x is not None}
    agents = {r[1] for r in lignes}
    sans_liaison = agents - {b[0] for b in f["liaisons"]}
    # Les étiquettes numériques P25 n'utilisent pas le dictionnaire Q35.
    # Les bornes v6 sont des repères de comparaison, pas des limites de lecture.
    r = dict(enregistrements=len(lignes), somme_n=sum(x[4] for x in lignes),
             agents_distincts=len(agents), agents_sans_liaison_visible=len(sans_liaison),
             maximum_local=max(ids, default=None), etiquettes_sup_139=len({i for i in ids if i > 139}),
             etiquettes_sup_235=len({i for i in ids if i > 235}), identifiants_distincts=len(ids),
             au_dela_235_identifiants=len(ids) > 235,
             au_dela_64=len(lignes) > 64, au_dela_32_agents=len(agents) > 32,
             liaisons=len(f["liaisons"]), images=len(f.get("images", ())))
    if f.get("comptes"):
        # Les groupes et le détail se recouvrent, aucune addition entre ces vues.
        groupes = f["comptes"]
        total = sum(g[3] for g in groupes)
        exiger(f["lignes_globales"] - total == f["lignes_hors_comptes"], "Périmètre des comptes")
        r.update(groupes=len(groupes), lignes_agregees=total,
                 somme_agregee=sum(g[4] for g in groupes), hors_comptes=f["lignes_hors_comptes"])
    return r


def verifier(pages: Path, rapport: dict) -> dict:
    exiger(type(rapport) is dict and rapport.keys() == SOMMES.keys(), "Périmètre P25")
    resultat = {}
    for nom in SOMMES:
        entree = rapport[nom]
        exiger(type(entree) is dict and entree.keys() == {"faits", "controle"}
               and type(entree["faits"]) is dict, nom + " sections")
        f = source(nom, pages)
        exiger(entree["faits"].keys() == f.keys(), nom + " champs du relevé")
        comparer(normaliser(f, nom), normaliser(entree["faits"], nom), nom)
        comparer(forme(f), entree["controle"], nom + " contrôle")
        resultat[nom] = bilan(f)
    return resultat
