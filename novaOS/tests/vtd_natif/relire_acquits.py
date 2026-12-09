# SPDX-License-Identifier: MIT
"""Relire la campagne 82574L complète, puis rapprocher série, QMP et trace VT-d.

Les points QMP du banc contrôlent aussi les mots hauts, IQH/IQT et le dernier
statut en mémoire. La trace WAIT du modèle précède l'écriture. Elle ne suffit
donc jamais à qualifier un acquittement ni à libérer une page.
"""
import json
from pathlib import Path
import re
import sys

from mesure_foundation import empreinte, exiger
from observer_retrait import CAS, NOMINAUX, TRACES
from relire_foundation import lire
from relire_retrait import campagne, prefixes

MARQUE = b"VTDM QI terminal"
DESC = re.compile(rb"vtd_inv_desc invalidate desc type ([a-z-]+) high 0x([0-9a-f]+) low 0x([0-9a-f]+)")
ECRIT = re.compile(rb"vtd_inv_desc_wait_sw wait invalidate status write addr 0x([0-9a-f]+) data 0x([0-9a-f]+)")
TYPES = {1: b"context-cache", 2: b"iotlb", 4: b"iec", 5: b"wait"}


def file_qi(trace):
    """Profil sans tour de file ni changement de page, comme multidomaines.tables."""
    mots, page, numero, attendu = [], None, 0, None
    for ligne in trace.splitlines():
        if not ligne.startswith(b"vtd_inv_desc"):
            continue
        if attendu is not None:
            e = ECRIT.fullmatch(ligne)
            exiger(e and tuple(int(x, 16) for x in e.groups()) == attendu,
                   "Écriture WAIT absente, déplacée ou ambiguë")
            attendu = None
            continue
        d = DESC.fullmatch(ligne)
        exiger(d, "Descripteur ou écriture QI en erreur")
        typ, haut, bas = d.groups()
        hi, lo = int(haut, 16), int(bas, 16)
        exiger(TYPES.get(lo & 15) == typ, "Type de descripteur QI")
        mots.append(lo)
        if typ == b"wait":
            numero += 1
            if page is None:
                page = hi
            exiger(hi == page and hi != 0 and hi % 4096 == 0 and lo == attente(numero),
                   "Page ou séquence WAIT")
            attendu = hi, numero
        else:
            exiger(hi == 0, "Mot haut hors profil")
    exiger(numero and attendu is None, "Trace WAIT incomplète")
    return mots, numero, page


def attente(n):
    return n << 32 | 0x65


def mots(tab):
    return [int(x, 16) for x in tab["descripteurs"]]


def instant(tab, trace, page):
    exiger(type(tab.get("page_wait")) is int and tab["page_wait"] == page,
           "Adresse WAIT différente de la page lue par QMP")
    exiger(file_qi(trace) == (mots(tab), tab["wait"], page) and tab["fsts"] == 0,
           "Désaccord QMP, trace ou état de faute")


def cycle(tour, tables, lignes):
    debut, actif, coupe, rendu = tables
    ir = debut["routes"]["56"]
    did = tour["did"]
    a = actif["wait"] + 1
    exiger(mots(debut) == mots(actif) and coupe["wait"] == a and rendu["wait"] == a+2,
           "Bornes des trois invalidations")
    exiger(all(t["routes"]["64"] == debut["routes"]["64"] and
               t["domaines"]["64"] == debut["domaines"]["64"] for t in tables),
           "Domaine ou route du stockage")
    exiger(actif["routes"]["56"] == ir and "56" not in coupe["routes"]
           and "56" not in rendu["routes"] and "56" not in rendu["domaines"]
           and all(t["domaines"]["56"]["did"] == did for t in tables[:3]),
           "Portée du retrait")
    iec = [ir["index"] << 32 | 0x14, attente(a)]
    dma = [56 << 32 | did << 16 | 0x31, did << 16 | 0xe2]
    exiger(mots(coupe) == mots(actif) + iec and
           mots(rendu) == mots(coupe) + dma + [attente(a+1)] + dma + [attente(a+2)],
           "Ordre IEC, contexte et IOTLB avec drainage")
    texte = (f"VTDM QI terminal incarnation={tour['incarnation']} epoque={tour['epoque']} "
             f"sid=56 did={did} alias=1 index={ir['index']} vecteur={ir['vecteur']} "
             f"destination={ir['destination']} WAIT={a}/{a+1}/{a+2}").encode()
    exiger([x for x in lignes.splitlines() if MARQUE in x] == [texte],
           "Quittance du noyau absente, répétée ou hors portée")
    return dict(incarnation=tour["incarnation"], epoque=tour["epoque"], did=did,
                iec=a, contexte_present=a+1, contexte_retire=a+2)


def scenario(run, cas):
    o = lire(run / "controle.json")["ovmf"]
    fichiers = {n: (run / n).read_bytes() for n in TRACES}
    exiger(all(empreinte(b) == cas["sha256"][n] for n, b in fichiers.items())
           and empreinte((run / "controle.json").read_bytes()) == cas["sha256"]["controle.json"],
           "Entrées de relecture")
    trace = fichiers["qemu.log"]
    _, n, page = file_qi(trace)
    nominal = run.name in NOMINAUX
    exiger(fichiers["serie.log"].count(MARQUE) == (2 if nominal else 0),
           "Nombre de quittances terminales")
    resultat = dict(profil=run.name, annonces_wait=n, retraits=[])
    if run.name == "irqinattendue":
        # Le banc mono-domaine ne publie pas ces tables. Aucun retour admis.
        return dict(resultat, rapprochement_page=False)
    vues = list(prefixes(o["ordre"], fichiers))
    tables = [j["tables"] for j in o["jalons"]]
    indices = (0, 1, 2, 4, 8, 9, 10, 12, 16, 17) if nominal else range(len(vues))
    for i, t in zip(indices, tables, strict=True):
        instant(t, vues[i]["qemu.log"], page)
    instant(tables[-1], trace, page)
    resultat["rapprochement_page"] = True
    if nominal:
        for i, tour in enumerate(cas["cycles"]):
            j = 1 + 8*i
            avant = vues[j+3]["serie.log"]
            apres = vues[j+4]["serie.log"]
            resultat["retraits"].append(cycle(tour, tables[1+4*i:5+4*i], apres[len(avant):]))
    return resultat


def verifier(root):
    r = campagne(root)
    exiger(tuple(c["profil"] for c in r["cas"]) == CAS, "Cinq profils obligatoires")
    return dict(revision=r["revision"], elf=r["elf"],
                profils=[scenario(root / c["profil"], c) for c in r["cas"]])


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
