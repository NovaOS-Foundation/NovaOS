# SPDX-License-Identifier: MIT
"""Projection privée de trois photographies Dynabook, sans décision de remise.

Chaque numéro est local au SHA-256 du fichier de sa collecte. Les origines
parallèles aux listes donnent [page, ligne utile de la page, colonne], depuis 1.
Le dictionnaire de protocoles G est local au seul extrait P25-2B.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

from plateformes_remise import DOC, PIECES, exiger, piece


def _lecteur(campagne):
    # Les lecteurs d'époque ajoutent chacun un répertoire pour leurs dépendances.
    ancien = sys.path[:]
    try:
        return runpy.run_path(str(DOC / campagne / "resultats/relire.py"))
    finally:
        sys.path[:] = ancien


def _base(empreinte):
    return dict(sha256=empreinte, sha256_corps=None, tronque=False,
                nic=None, boot=None, handles=None, lignes_globales=None,
                pci_ouvertures=None, stockage=None, zone=None, nvme=None,
                ouvertures=[], origines=[], marques=[], protocoles={},
                liaisons=[], origines_liaisons=[], versions=[], images=[],
                parents_multiples={}, images_partagees={}, offres=[],
                comptes=[], origines_comptes=[], lignes_hors_comptes=None)


def _origine(i, hauteur, colonne=0):
    page, ligne = divmod(i, hauteur)
    return [page + 1, ligne + 1, colonne + 1]


def _entiers(m):
    return [int(x) if x != "-" else None for x in m.groups()]


def _ouverture(r, origine, h, a, c, t, n, protocole):
    r["ouvertures"].append([int(h), int(a), None if c == "-" else int(c),
                            int(t, 16), int(n), protocole])
    r["origines"].append(origine)


def _liaison(r, origine, b, d, i, version, dedans):
    r["liaisons"].append([int(b), int(d), int(i), dedans])
    r["versions"].append(int(version, 16))
    r["origines_liaisons"].append(origine)


def _multiples(paires):
    groupes = defaultdict(set)
    for cle, valeur in paires:
        groupes[str(cle)].add(valeur)
    return {k: sorted(v) for k, v in groupes.items() if len(v) > 1}


def _groupes(r):
    # Un 08 décrit un arc. Un 10 ou un 30 ne décrit pas un nouveau parent.
    r["parents_multiples"] = _multiples((c, h) for h, _, c, t, _, _ in r["ouvertures"] if t == 8)
    r["images_partagees"] = _multiples((i, b) for b, _, i, _ in r["liaisons"])


def _global(r, texte):
    m = re.search(r"NIC (\d+) +BOOT (\d+) +HANDLES (\d+) +(?:OUVERTURES/)?LIGNES (\d+)", texte)
    r["nic"], r["boot"], r["handles"], r["lignes_globales"] = _entiers(m)


def _passif():
    texte = piece("P25-1-D")
    r = _base(PIECES["P25-1-D"][1])
    r["pci_ouvertures"] = int(re.search(r"PCI_IO OUVERTURES (\d+)", texte)[1])
    r["gestions"], r["enfants_pci"] = _entiers(re.search(r"DRIVER (\d+) ENFANT (\d+)", texte))
    r["racine_lignes"], r["racine_ouvertures"] = _entiers(
        re.search(r"ROOT->NIC LIGNES (\d+) OUVERTURES (\d+)", texte))
    r["lgmr_inactif"] = "LGMR INACTIF" in texte.splitlines()
    r["limites"] = ["comptes_seuls", "aucun_handle", "voisin_non_identifie"]
    return r


def _tronque():
    texte = piece("P25-2-D")
    lecture = _lecteur("v025-p25-2")
    # La vérification inclut STOP, l'ordre des photos et les six chemins FV.
    lecture["controle"](texte, lecture["D"])
    r = _base(PIECES["P25-2-D"][1])
    r.update(tronque=True, sha256_corps=lecture["D"].lower(),
             limites=["stop_tronque", "suite_inconnue", "stockage_sous_racine_seulement"])
    _global(r, texte)
    r["racines"], r["gestions"], r["enfants_pci"] = _entiers(
        re.search(r"RACINES (\d+) +GESTIONS (\d+) +ENFANTS PCI (\d+)", texte))
    r["racine"], r["autres_enfants"] = _entiers(
        re.search(r"RACINE H(\d+) AUTRES ENFANTS DIRECTS (\d+)", texte))
    r["stockage"], r["boot_dessous"] = _entiers(
        re.search(r"STOCKAGE DESSOUS (\d+) BOOT DESSOUS (\d+)", texte))
    # Les offres ne sont pas des ouvertures. La suite disparue au STOP ne
    # fournit ni le total PCI avec ses multiplicités, ni les usages extérieurs.
    lignes = [s for s in texte.splitlines() if not s.startswith(("P25-2 ", "PHOTO "))]
    for i, s in enumerate(lignes):
        if s == "STOP TRONQUE / INEXPLOITABLE":
            break
        if m := re.fullmatch(r"(ROOT|PCI) (\d+) A(\d+) C(-|\d+) (..) N(\d+)", s):
            _ouverture(r, _origine(i, 16), *m.groups()[1:], m[1])
        elif m := re.fullmatch(r"(\d+) A(\d+) C(-|\d+) (..) N(\d+) (\S+)", s):
            _ouverture(r, _origine(i, 16), *m.groups())
        elif m := re.fullmatch(r"B(\d+) D(\d+) I(\d+) VER (\w+) R=(DANS IMAGE|INCONNU)", s):
            _liaison(r, _origine(i, 16), *m.groups()[:4], m[5] == "DANS IMAGE")
        elif m := re.fullmatch(r"I(\d+) P(-|\d+) V(\d+) OCTETS (\d+)", s):
            r["images"].append(_entiers(m))
        elif m := re.fullmatch(r"ENFANT H(\d+) OFFRE (\S+)", s):
            r["offres"].append([int(m[1]), m[2]])
    exiger((len(r["ouvertures"]), len(r["liaisons"]), len(r["images"]),
            len(r["offres"])) == (49, 2, 2, 80), "Projection partielle P25-2-D")
    _groupes(r)
    return r


def _compact(pages):
    lecture = _lecteur("v025-p25-2b")
    with pages.open("rb") as f:
        contenu = f.read(24001)  # même limite d'entrée que le lecteur d'époque
    somme = sha256(contenu).hexdigest()
    exiger(len(contenu) <= 24000 and somme == lecture["FICHIER"], "Pages privées P25-2B-D")
    texte = contenu.decode("ascii")
    observations = piece("P25-2B-D")
    # Les essais de mutation d'époque sont un bilan du lecteur, pas une mesure EFI.
    attendu = {k: v for k, v in observations.items() if k != "alterations_refusees"}
    calcule = json.loads(json.dumps(lecture["lire"](texte)))
    exiger(calcule == attendu, "Écart avec observations.json")
    lignes, corps = lecture["verifier"](texte)
    r = _base(somme)
    r.update(sha256_corps=corps.lower(), sha256_observations=PIECES["P25-2B-D"][1],
             limites=["extrait_cible", "get_exterieur_sans_cible", "marques_s_b_sans_preuve_nvme"])
    _global(r, texte)
    r["zone"] = int(re.search(r"ZONE (\d+)", lignes[2])[1])
    r["racines"], r["gestions"], r["stockage"], r["agents"] = _entiers(
        re.fullmatch(r"RACINES (\d+) GESTIONS (\d+) STOCKAGE (\d+) AGENTS (\d+)", lignes[3]))
    for i, ligne in enumerate(lignes):
        for mot in re.finditer(r"\S+", ligne):
            s = mot[0]
            origine = _origine(i, 19, mot.start())
            if m := re.fullmatch(r"(\d+)(S?B?)>A(\d+)>(-|\d+)(S?B?)/(..)/(\d+)/(\w+)", s):
                _ouverture(r, origine, m[1], m[3], m[4], m[6], m[7], m[8])
                r["marques"].append([m[2], m[5]])
            elif m := re.fullmatch(r"(G\d+)=([0-9A-F-]{36})", s):
                r["protocoles"][m[1]] = m[2]
            elif m := re.fullmatch(r"A(\d+)/([XZ])(..)/(\d+)/(\d+)/(\d+)/(\d+)", s):
                r["comptes"].append([int(m[1]), m[2], int(m[3], 16), *map(int, m.groups()[3:])])
                r["origines_comptes"].append(origine)
            elif m := re.fullmatch(r"B(\d+)=D(\d+)=I(\d+)\.([0-9A-F]{8})\.R([01])", s):
                _liaison(r, origine, *m.groups()[:4], m[5] == "1")
            elif m := re.fullmatch(r"I(\d+)/(-|\d+)/(\d+)/(\d+)/[0-9A-F-]{36}", s):
                r["images"].append(_entiers(m))
    exiger((len(r["ouvertures"]), len(r["liaisons"]), len(r["images"]),
            len(r["protocoles"]), len(r["comptes"])) == (179, 25, 22, 33, 94),
           "Projection incomplète P25-2B-D")
    _groupes(r)
    r["pci_ouvertures"] = sum(n for h, _, _, _, n, p in r["ouvertures"]
                              if h == r["nic"] and p == "PCI")
    # Les comptes agrègent des relations, y compris les lignes déjà détaillées.
    # Les 129 lignes non comptées n'ont pas d'attribution dans ce format.
    r["lignes_hors_comptes"] = r["lignes_globales"] - sum(c[3] for c in r["comptes"])
    for k in ("parents_multiples", "images_partagees"):
        exiger(r[k] == observations[k], "Écart de projection " + k)
    exiger(r["pci_ouvertures"] == observations["pci"], "Multiplicités PCI")
    return r


def releves(pages: Path) -> dict:
    """Lire les dossiers indépendamment, sans recoller les numéros de handles."""
    return {"P25-1-D": _passif(), "P25-2-D": _tronque(), "P25-2B-D": _compact(pages)}
