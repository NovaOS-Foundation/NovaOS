# SPDX-License-Identifier: MIT
"""MSI et MSI-X du 82574L Q35. Relecture sans VM des deux cycles, par intervalle."""
import argparse
import json
from pathlib import Path
import re

import lire_avis_82574 as avis
import observer_retrait as obs
import relire_bail as bail
from mesure_foundation import empreinte, exiger
from relire_bail import MASQUE, lire, rr, serie


HISTORIQUE = "81505647937228e7f6a5188109adc097836699e5"
REFERENCE = "67310f6c4afcb75981feb540aa8a76a78e99c386"
ANNONCE = {
    "multi-msi": rb"e1000e_irq_msi_notify MSI notify 0x([0-9a-f]+)",
    "multi-msix": rb"e1000e_irq_msix_notify_vec MSI-X notify vector 0x(0)",
}
APIC = re.compile(rb"apic_deliver_irq dest (\d+) dest_mode (\d+) delivery_mode (\d+) "
                  rb"vector (\d+) trigger_mode (\d+)")
FERMETURE = ("appel", "retour")


def evenements(mode, trace, ir, voisin, actif):
    """Séparer le vecteur du port du vecteur du disque. Le nom de l'essai
    ne suffit pas à attribuer un remappage. Pas de lecture supplémentaire d'ICR.
    """
    exiger(not trace or trace.endswith(b"\n"), "Fragment de trace IRQ")
    suite = []
    disque = 0
    nic = rr.route(ir)
    for ligne in trace.splitlines():
        if ligne.startswith(b"e1000e_irq_"):
            exiger(actif, "Signal contrôleur hors bail")
            if obs.MESURE_MSI and ligne == obs.RAPPELS_MSI[mode]:
                suite.append("rappel")
            else:
                annonce = re.fullmatch(ANNONCE[mode], ligne)
                exiger(annonce, "Source ou mode de notification")
                bits = int(annonce[1], 16)
                if mode == "multi-msi":
                    exiger(bits and not bits & ~0x81, "Cause non armée")
                suite.append(f"annonce:{bits:x}")
        elif ligne.startswith(b"vtd_ir_remap_msi"):
            if ligne == voisin:
                disque += 1
            else:
                exiger(actif and ligne == nic, "Remappage étranger ou tardif")
                suite.append("remappage")
        elif ligne.startswith(b"apic_deliver_irq"):
            m = APIC.fullmatch(ligne)
            exiger(obs.MESURE_MSI and m, "Trace APIC inconnue")
            dest, logique, livraison, vecteur, niveau = map(int, m.groups())
            if vecteur == ir["vecteur"]:
                exiger(actif and dest == ir["destination"] and not (logique or livraison or niveau),
                       "APIC hors route")
                suite.append("apic")
    return suite, disque


def rapprocher(mode, observations):
    """L'ordre des traces est celui du banc. Un rappel n'est ni une nouvelle
    cause, ni la preuve d'une entrée de l'invité dans le gestionnaire.
    """
    annonces = rappels = remappages = apic = 0
    for point in observations:
        for nature in point["evenements"]:
            if nature.startswith("annonce:"):
                annonces += 1
            elif nature == "rappel":
                exiger(annonces, "Rappel sans annonce")
                rappels += 1
            elif nature == "remappage":
                exiger(annonces, "Remappage avant annonce")
                remappages += 1
            else:
                exiger(nature == "apic" and remappages, "APIC sans remappage")
                apic += 1
        point["remappages_depuis_admission"] = remappages
        n = point["irq_depuis_admission"]
        exiger(n is None or 0 <= n <= remappages, "IRQ sans remappage à sa borne")
    exiger(annonces and remappages, "Route non sollicitée")
    if mode == "multi-msix":
        exiger(annonces == 2 and remappages == 4, "Deux séquences MSI-X attendues")
    bilan = dict(annonces=annonces, remappages=remappages,
                 rappels=rappels if obs.MESURE_MSI else None,
                 appels_apic=apic if obs.MESURE_MSI else None)
    if obs.MESURE_MSI:
        exiger(apic and (mode != "multi-msix" or rappels), "Mesure complémentaire absente")
    return bilan


def compteur(point, phase):
    mot = point["irq_portal" if point.get("etape") in FERMETURE else "suivi_irq"]
    exiger(type(mot) is int and 0 <= mot < 1 << 64 and mot >> 61 == phase,
           "Phase, incident ou compteur IRQ invalide")
    return mot & MASQUE


def attribution(mode, o, fichiers, cycle, message):
    """Contrôle croisé des bornes du noyau, des arrêts Ring 3, des traces
    QEMU, des tables observées et des compteurs. Toutes les valeurs absentes
    des anciens produits restent nulles, y compris au premier cycle.
    """
    i = cycle["incarnation"] - 1
    j, k = 1 + 8*i, 1 + 4*i
    admission, actif, gel, sortie = o["jalons"][k:k+4]
    exiger([x["etape"] for x in (admission, actif, gel, sortie)] == [2, 3, 4, 5],
           "Jalons du bail")
    t = admission["tables"]
    ir = t["routes"]["56"]
    voisin = t["routes"]["64"]
    domaine = t["domaines"]["56"]
    exiger(ir == dict(index=6, vecteur=86, destination=0)
           and voisin == dict(index=5, vecteur=81, destination=0)
           and o["apics"] == [0] and ir == actif["tables"]["routes"]["56"]
           and domaine == actif["tables"]["domaines"]["56"] == gel["tables"]["domaines"]["56"]
           and "56" not in gel["tables"]["routes"] and "56" not in sortie["tables"]["routes"]
           and "56" not in sortie["tables"]["domaines"]
           and cycle["did"] == domaine["did"] != t["domaines"]["64"]["did"]
           and cycle["index_irq"] == ir["index"], "Identité, domaine ou route")
    lectures = [x["compteurs"]["donnees"]["rd_operations"] for x in (admission, actif, gel, sortie)]
    exiger(all(x < y for x, y in zip(lectures, lectures[1:])), "Lecture du voisin sans progression")

    # En particulier, la première mesure suivant le scellement est le retour
    # de PORTAL 4. Le point 4 du noyau est postérieur au gel et au retrait IR.
    entree = 0 if not i else 6
    ordre = o["ordre"][j:j+8]
    points = [("admission", ordre[0], entree), ("actif", ordre[1], 4)]
    if message:
        a, b, c, d = o["receptions"][4*i:4*i+4]
        points.extend([("attente", a, 4), ("livraison", b, 4)])
    points.extend([("appel", ordre[2], 4), ("gel", ordre[3], 2), ("retour", ordre[4], 6)])
    if message:
        points.extend([("ancienne", c, 6), ("perimee", d, 6)])
    points.append(("sortie", ordre[7], 6))
    vues = list(rr.prefixes([p for _, p, _ in points], fichiers))
    texte = {nom: serie(v) for (nom, _, _), v in zip(points, vues, strict=True)}
    identite = f"VTDM admission incarnation={i+1} epoque={cycle['epoque']}"
    admissions = [x for x in texte["admission"].splitlines() if x.startswith("VTDM admission ")]
    exiger(len(admissions) == i+1 and admissions[-1] == identite, "Époque ou incarnation étrangère")
    if message:
        liaison = (f"N825 lie pid={cycle['pid']} g={i+1} sid=56 index={ir['index']} "
                   f"vecteur={ir['vecteur']} msix={int(mode == 'multi-msix')} reception=seule")
        exiger(liaison in texte["actif"][len(texte["admission"]):].splitlines(),
               "Titre ou propriétaire de la route")
    apres = texte["appel"][len(texte["livraison" if message else "actif"]):]
    tx, rx, dd, icr = rr.unique(
        r"^VTDM 82574 DD TX/RX=(1)/(1) octets=60/60 IRQ=(\d+) ICR=([0-9a-f]+) index=0$", apres)
    rr.operation(apres, 3, str(cycle["pid"]))
    dd, icr = int(dd), int(icr, 16)
    exiger(dd == cycle["irq_invite"] and 0 < dd <= cycle["remappages"]
           and 0 <= icr < 1 << 32, "DD non attribué")
    if mode == "multi-msix":
        exiger(icr & 0x500000 == 0x500000, "Causes TXQ0/RXQ0 absentes")
    else:
        exiger(icr & 0x81, "Cause MSI absente")

    base = compteur(ordre[0], entree) if message else None
    mesures, phases = [], {}
    avant = vues[0]["qemu.log"]
    for (nom, p, phase), v in zip(points, vues, strict=True):
        exiger(("irq_portal" in p) == (obs.MESURE_MSI and nom in FERMETURE),
               "Point de mesure PORTAL inattendu ou manquant")
        n = compteur(p, phase) if message and (obs.MESURE_MSI or nom not in FERMETURE) else None
        phases[nom] = n
        trace = v["qemu.log"]
        even, disque = evenements(mode, trace[len(avant):], ir, rr.route(voisin),
                                  nom in ("actif", "attente", "livraison", "appel"))
        mesures.append(dict(borne=nom, octets_trace=len(trace), irq_cumule=n,
                            irq_depuis_admission=None if n is None else n-base,
                            evenements=even, remappages_voisin=disque))
        avant = trace
    bilan = rapprocher(mode, mesures)
    exiger(bilan["annonces"] == len(cycle["annonces"]) and bilan["remappages"] == cycle["remappages"],
           "Divergence avec les bornes du retrait")
    if message:
        compteurs = [n for n in phases.values() if n is not None]
        exiger(compteurs == sorted(compteurs)
               and base == message["base"] and message["pid"] == cycle["pid"]
               and message["generation"] == i+1 and message["index"] == ir["index"]
               and base < message["irq"] <= phases["livraison"] <= base+dd <= phases["gel"]
               and phases["gel"] == phases["sortie"]
               and message["soumissions"] == message["soldes"] == 1 and not message["dette"],
               "Avis, DD, attribution ou solde incohérent")
        if obs.MESURE_MSI:
            exiger(base+dd <= phases["appel"] <= phases["gel"] == phases["retour"],
                   "Compteur à la fermeture ou après scellement")
            bilan.update(apres_dd=phases["appel"]-base-dd,
                         apres_appel=phases["gel"]-phases["appel"],
                         apres_gel=phases["sortie"]-phases["gel"])
    bilan.update(pid=cycle["pid"], incarnation=i+1, epoque=cycle["epoque"], sid=56,
                 did=domaine["did"], route=ir, dd=dd, icr=hex(icr), drainage=cycle["drainage"],
                 ecart_au_dd=bilan["remappages"]-dd,
                 ecart_a_la_sortie=None if base is None else bilan["remappages"]-(phases["sortie"]-base),
                 avis=message, recoltes=dict(tx=int(tx), rx=int(rx)),
                 trames=cycle["trames"], cadres_rendus=cycle["cadres_rendus"],
                 lectures_voisin=lectures, bornes=mesures)
    return bilan


def controles(root, profil="mesure"):
    # La sélection des témoins antérieurs est explicite et ne se déduit
    # jamais de champs éventuellement absents du candidat à vérifier.
    p = lire(root / "provenance.json")
    ancien = profil == "historique"
    if obs.PROFIL == obs.OBSERVE:
        exiger(profil == "mesure", "La mesure observée exige son propre produit")
        obs.verifier_entrees_observees(p)
    else:
        exiger(obs.PROFIL == ("historique" if ancien else "irq82574-renegociation"),
               "Sélection historique du pilote")
    exiger(profil in ("mesure", "historique", "reference")
           and obs.MESURE_MSI == (profil == "mesure")
           and p["pilote"] == obs.PILOTE, "Sélection ou binaire du pilote")
    if ancien:
        ref = lire(Path(__file__).resolve().parents[2] /
                   "docs/validation/v025-retrait-q35/81505647.json")
        exiger(p["revision"] == HISTORIQUE == ref["revision"] and p["elf"] == ref["elf"],
               "Identité de l'archive historique")
    elif profil == "reference":
        exiger(p["revision"] == REFERENCE, "Référence avant instrumentation")
    elif p["revision"] in (HISTORIQUE, REFERENCE):
        raise ValueError("Mesure absente des anciens produits")
    resultats = {}
    for mode in obs.NOMINAUX:
        run = root / mode
        controle = lire(run / "controle.json")
        o = controle["ovmf"]
        exiger(controle["profil"] == mode and p["images"][mode] == controle["image"],
               "Profil ou image de campagne")
        sources = {f: (run / f).read_bytes() for f in (*obs.TRACES, "controle.json", "entrees.json")}
        exiger(all(("irq_portal" in point) == (obs.MESURE_MSI and point["etape"] in FERMETURE)
                   for point in o["ordre"]), "Sites d’observation de la fermeture")
        lectures = bail.voisin(o)
        if ancien:
            # Le lecteur historique retourne les couples de drainage en tuples.
            verdict = json.loads(json.dumps(rr.scenario(run, False)))
            exiger(verdict == next(x for x in ref["cas"] if x["profil"] == mode)
                   and "receptions" not in o, "Écart du cas historique scellé")
            messages = [None, None]
        else:
            verdict = bail.multi(run)
            messages = avis.relire(run)
        cycles = [attribution(mode, o, sources, c, msg)
                  for c, msg in zip(verdict["cycles"], messages, strict=True)]
        exiger(len(cycles) == 2 and cycles[0]["pid"] != cycles[1]["pid"]
               and cycles[0]["epoque"] < cycles[1]["epoque"]
               and cycles[0]["bornes"][-1]["irq_cumule"] == cycles[1]["bornes"][0]["irq_cumule"]
               and all(c["cadres_rendus"] == 8 for c in cycles),
               "Continuité à la réadmission")
        resultats[mode] = dict(cycles=cycles, lectures=lectures,
                               sources={k: empreinte(v) for k, v in sources.items()})
    return dict(revision=p["revision"], noyau=p["elf"], pilote=p["pilote"],
                profil=profil, scenarios=resultats)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("--profil", choices=("historique", "reference", "mesure"), default="mesure")
    options = cli.parse_args()
    print(json.dumps(controles(options.dossier, options.profil), ensure_ascii=False, indent=2))
