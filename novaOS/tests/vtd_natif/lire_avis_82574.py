# SPDX-License-Identifier: MIT
"""Complément aux lecteurs QI/retrait. Ne lance aucune VM."""
import json
from pathlib import Path
import re
import struct
import sys

import observer_retrait as implantation
import relire_bail as bail
from relire_bail import lire, rr, exiger, serie, TRACES, MASQUE
from relire_tardif import ATTENTE, SCELLE, PENDANT

PERTE = ("multi-piloteperdu", "retard", ATTENTE)
FAUTE = ("multi-faute", "irqinattendue")
AVIS = struct.pack("<IIQQQ", 2, 0, 0, 0, 1) + bytes(128)


def verifier_receptions(o, fichiers, cycles):
    """Intercaler les points TCG des deux RECEIVE dans la chronologie du lot 5."""
    points = o["receptions"]
    exiger(len(points) == 8 and len(cycles) == 2, "Deux cycles Ring 3 requis")
    for i, cycle in enumerate(cycles):
        k = 1 + 8*i
        ordre = o["ordre"][k:k+8]
        mesures = points[4*i:4*i+4]
        attente, livraison, ancienne, perimee = mesures
        for e, (pc, phase), resultat in zip(mesures, implantation.RECEPTIONS.items(),
                                           (0x10025, 0, 0x10025, 5), strict=True):
            exiger((e["phase"], e["pc"], e["cs"] & 3, e["rax"]) == (phase, pc, 3, resultat),
                   "Site, privilège ou retour RECEIVE")
            exiger(bytes.fromhex(e["sortie"]) == (AVIS if e is livraison else bytes(160)),
                   "Message RECEIVE")
        suite = [*ordre[:2], attente, livraison, *ordre[2:7], ancienne, perimee, ordre[7]]
        vues = list(rr.prefixes(suite, fichiers))
        a, b, appel, refus, fin = map(serie, (vues[2], vues[3], vues[4], vues[8], vues[10]))
        g = cycle["generation"]
        p = cycle["pid"]
        prefixe = f"N825 avis pid={p} g={g} n=1 "
        controle = f"N825 refus pid={p} g={g} soldes=0 engage=1 "
        exiger(controle in a and prefixe in b and (prefixe in a) == (cycle["reveils"] == 0)
               and f"N825 solde pid={p} g={g} " in appel[len(b):]
               and f"N825 purge pid={p} g={g} " in refus[len(appel):] and fin == refus,
               "Ordre attente, notification, collecte, retrait")
        # Lire l'atomique sur les bornes TCG. Le suivi, la route et les trames
        # sont contrôlés indépendamment par les lecteurs des lots 5 et 6.
        counts = [e["suivi_irq"] for e in suite if "suivi_irq" in e]
        entree, sceau = rr.phases_suivi(i)
        exiger(all(type(v) is int and 0 <= v < 1 << 64 for v in counts)
               and [v >> 61 for v in counts] == [entree, 4, 4, 4, 2, sceau, sceau, sceau]
               and [v & MASQUE for v in counts] == sorted(v & MASQUE for v in counts)
               and counts[-1] == counts[-2] == counts[-3]
               and (counts[-1] & MASQUE) == (counts[-4] & MASQUE),
               "Phases du suivi IRQ")
        ir = o["jalons"][1+4*i]["tables"]["routes"]["56"]
        disque = o["jalons"][0]["tables"]["routes"]["64"]
        borne = vues[3]["qemu.log"][len(vues[0]["qemu.log"]):]
        annonces, routes = rr.intervalle(borne, rr.route(disque), rr.route(ir))
        exiger(annonces and cycle["index"] == ir["index"] and ir["vecteur"] == 86
               and ir["destination"] == o["apics"][0] and (counts[0] & MASQUE) == cycle["base"]
               and cycle["base"] < cycle["irq"] <= (counts[3] & MASQUE) <= cycle["base"]+routes,
               "IRQ au retour de RECEIVE ou route")
        if not cycle["reveils"]:
            exiger(cycle["irq"] <= (counts[2] & MASQUE), "Publication avant attente")
        cycle["tcg"] = dict(avant=counts[2] & MASQUE, apres=counts[3] & MASQUE,
                            remappages_au_retour=routes, ancien=perimee["rax"])


def parcours(nom, texte):
    evenements = [x for x in texte.splitlines() if x.startswith(
        ("N825 ", "VTDM admission ", "VTDM port ", "VTDM 82574 DD ", "VTDM QI terminal "))]
    if nom in FAUTE:
        exiger(not any(x.startswith("N825 ") for x in evenements), "Livraison hors admission")
        return []
    cycles = []
    def prendre(motif):
        exiger(evenements and re.fullmatch(motif, evenements[0]), f"{nom} attendu {motif}, reçu {evenements[:1]}")
        return re.fullmatch(motif, evenements.pop(0))

    def commence(prefixe):
        return bool(evenements and evenements[0].startswith(prefixe))

    for g in range(1, 3 if nom in bail.NOM else 2):
        ep = prendre(rf"VTDM admission incarnation={g} epoque=(\d+)")[1]
        lien = prendre(rf"N825 lie pid=(\d+) g={g} sid=56 index=(\d+) vecteur=86 msix=([01]) reception=seule")
        p, index, msix = map(int, lien.groups())
        exiger(p > 0 and p not in [c["pid"] for c in cycles] and msix == (nom in ("multi-msix", PENDANT)),
               "Identité ou profil")
        port = f"VTDM port pid={p} op="
        ok = r" resultat=Ok\(\(\)\)"
        ident = f"pid={p} g={g}"
        prendre(port+"1"+ok)
        prendre(port+"5"+ok)
        n = reveils = soldes = rx = rendu = 0
        base = irq = dernier = None
        while commence(port+"2") or commence("VTDM 82574 DD RX "):
            if commence("VTDM 82574 DD RX "):
                exiger(nom == "suite", "RX indépendant")
                prendre(rf"VTDM 82574 DD RX octets=\d+ IRQ=\d+ cause=80 index={rx%8}")
                prendre(port+"6"+ok)
                rx += 1
                continue
            prendre(port+r"2 resultat=Err\(Denied\)")
            prendre(port+"2"+ok)
            n += 1
            if g > 1 and n == 1:
                prendre(f"N825 ancien g={g} rejet={g-1} bits=0")
            if nom not in PERTE and nom != "suite" and commence("N825 refus "):
                prendre(f"N825 refus {ident} soldes={soldes} engage=1 bits=0")
                bloque = True
            else:
                bloque = False
            if nom in PERTE and not commence("N825 avis "):
                break
            v = prendre(rf"N825 avis {ident} n={n} base=(\d+) irq=(\d+) reveil=([01])")
            avant, irq, reveil = map(int, v.groups())
            exiger(avant < irq <= MASQUE and (dernier is None or avant >= dernier), "Compteur IRQ")
            if base is None:
                base = avant
            dernier = irq
            reveils += reveil
            if nom in PERTE:
                rendu = 1
                break
            if nom != "suite" and not bloque:
                prendre(f"N825 refus {ident} soldes={soldes} engage=1 bits=1")
            if nom == "delai":
                prendre(port+r"3 resultat=Err\(Quarantined\)")
                break
            if nom == "suite":
                dd = prendre(rf"VTDM 82574 DD TX octets=\d+ IRQ=(\d+) cause=1 index={(n-1)%8}")
                exiger(int(dd[1]) >= irq, "IRQ après récolte")
            else:
                dd = prendre(rf"VTDM 82574 DD TX/RX=1/1 octets=\d+/\d+ IRQ=(\d+) ICR=[0-9a-f]+ index={(n-1)%8}")
                exiger(irq-avant <= int(dd[1]), "Progression avant DD")
            prendre(port+"3"+ok)
            prendre(f"N825 solde {ident} n={n} bits=0")
            soldes += 1
            if nom != "suite":
                prendre(f"N825 refus {ident} soldes={soldes} engage=0 bits=0")
        exiger(n > 0 and (nom == "suite" or n == 1), "Nombre de soumissions")
        perte = nom in PERTE or nom == "delai"
        exiger(soldes == n-int(perte) and (not msix or reveils == 1), "Solde ou réveil")
        prendre(f"N825 purge {ident} soldes={soldes} mort={int(perte)} engage={int(perte)} "
                f"bits_avant={rendu} attente=0 ancien=refuse")
        if perte:
            exiger("quarantaine" in texte and "restitution=0" in texte, "Conservation absente")
        elif nom in (SCELLE, PENDANT):
            prendre(port+"4 resultat="+(r"Err\(Quarantined\)" if nom == SCELLE else r"Err\(Denied\)"))
        else:
            if commence("VTDM QI terminal"):
                prendre(rf"VTDM QI terminal incarnation={g} epoque={ep} sid=56 did=\d+ alias=1 index={index} vecteur=86 destination=\d+ WAIT=\d+/\d+/\d+")
            prendre(port+"4"+ok)
        cycles.append(dict(pid=p, generation=g, index=index, base=base, irq=irq,
                           soumissions=n, soldes=soldes, reveils=reveils, rx_separes=rx,
                           attente_purgee=rendu, dette=int(perte)))
    exiger(not evenements, f"Événements excédentaires {evenements[:2]}")
    return cycles


def relire(run):
    o = lire(run / "controle.json")["ovmf"]
    nom = run.name.rsplit("-", 1)[0] if run.name in bail.ram.CAS else run.name
    fichiers = {f: (run / f).read_bytes() for f in TRACES}
    cycles = parcours(nom, serie(fichiers))
    if nom in bail.NOM:
        verifier_receptions(o, fichiers, cycles)
    else:
        exiger("receptions" not in o, "Points TCG hors profil")
    if nom == "suite":
        c, = cycles
        exiger(c["soldes"] == o["liaison"]["tx"] and c["soldes"] + c["rx_separes"] ==
               len(bail.trames(fichiers["ethernet.pcap"])), "Crédits et capture")
    return cycles


def contre_epreuves(root):
    import copy
    run = root / "multi-msix"
    o = lire(run / "controle.json")["ovmf"]
    f = {k: (run / k).read_bytes() for k in TRACES}
    texte = serie(f)
    cycles = parcours(run.name, texte)
    verifier_receptions(o, f, cycles)
    refus = []

    def rejet(nom, appel):
        try:
            appel()
        except ValueError:
            refus.append(nom)
        else:
            raise ValueError(f"{nom} admis")

    for nom, motif, valeur in (
        ("source", "sid=56", "sid=64"), ("incarnation", "avis pid=1 g=1", "avis pid=1 g=2"),
        ("titulaire", "solde pid=1", "solde pid=2"), ("progression", r"base=0 irq=\d+", "base=0 irq=0"),
        ("ancien", "rejet=1", "rejet=2"), ("double", r"^N825 solde .*?$", r"\g<0>\n\g<0>"),
        ("DD", r"^VTDM 82574 DD .*$", ""), ("réveil", "reveil=1", "reveil=0"),
        ("purge", "attente=0", "attente=1"), ("dette", "engage=0 bits_avant=", "engage=1 bits_avant="),
        ("collecte anticipée", r"^N825 refus .*?engage=1.*$", ""),
        ("solde perdu", r"^N825 solde .*?$", ""),
    ):
        faux = re.sub(motif, valeur, texte, count=1, flags=re.M)
        exiger(faux != texte, "Contre-épreuve inopérante")
        rejet(nom, lambda: parcours(run.name, faux))

    for nom, rang, cle, valeur in (
        ("appel", 0, "rax", 0), ("privilège", 1, "cs", 0),
        ("bit", 1, "sortie", bytes(160).hex()), ("retour", 1, "rax", 5),
        ("vecteur", 1, "suivi_irq", 4 << 61), ("site", 1, "pc", 0),
        ("racine périmée", 3, "rax", 0), ("retard", 7, "suivi_irq", 0),
        ("préfixe intercycle", 4, "traces", o["receptions"][0]["traces"]),
    ):
        autre = copy.deepcopy(o)
        exiger(autre["receptions"][rang][cle] != valeur, nom)
        autre["receptions"][rang][cle] = valeur
        rejet(nom, lambda: verifier_receptions(autre, f, cycles))
    autre = copy.deepcopy(cycles)
    autre[0]["index"] += 1
    rejet("route", lambda: verifier_receptions(o, f, autre))
    for nom in ("retard", "multi-piloteperdu"):
        original = (root / nom / "serie.log").read_text()
        parcours(nom, original)
        exiger("mort=1 engage=1" in original, "Mort engagée")
        rejet(nom, lambda: parcours(nom, original.replace("mort=1 engage=1", "mort=1 engage=0")))
    return refus


def bilan(root):
    exiger(implantation.PROFIL in implantation.PLAGES_IRQ, "Profil de collecte")
    out = {}
    for campagne in ("complet", "tardif", "matrice"):
        a = root / campagne / "preuves"
        p = lire(a / "provenance.json")
        exiger(p["pilote"] == implantation.PILOTE, "Identité du pilote")
        out[campagne] = {n: relire(a / n) for n in p["profils"]}
    exiger(any(c["reveils"] == 0 for c in out["complet"]["multi-msi"]), "Pas d'avis avant attente")
    exiger(any(out["complet"][n][0]["attente_purgee"] for n in ("retard", "multi-piloteperdu")),
           "Mort sans bit en attente")
    out["refus_hors_vm"] = contre_epreuves(root / "complet/preuves")
    return out


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
