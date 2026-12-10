# SPDX-License-Identifier: MIT
"""Complément QMP. Les quatre événements sont activés au jalon 2, TCG arrêté."""
import copy
import json
from pathlib import Path
import re
import sys

import campagne as c

sys.path.insert(0, str(c.ICI.parents[2] / "tests/vtd_natif"))
import relire_tardif as t
from relire_tardif import exiger, lire, rr

EV = ("e1000e_core_write", "e1000e_tx_disabled", "e1000e_tx_descr", "e1000e_rx_descr")
TX = "e1000e_tx_descr 0x3000 : b00003c 0"
RX = "e1000e_rx_descr Next RX descriptor: ring #0, PA: 0x2000, length: 16"
OFF = "e1000e_tx_disabled TX Disabled"
ECRIT = re.compile(r"e1000e_core_write Write to register (0x[0-9a-f]+), 4 byte\(s\), value: (0x[0-9a-f]+)")


def reduire(segment):
    resultat = []
    for ligne in segment.decode("ascii").splitlines():
        if ligne.startswith("e1000e_core_write "):
            m = ECRIT.fullmatch(ligne)
            exiger(m, "Largeur ou trace MMIO différente")
            reg, valeur = (int(s, 16) for s in m.groups())
            if reg in (0x3818, 0x2818, 0x400, 0x100, 0xc8):
                resultat.append([reg, valeur])
        elif ligne.startswith(EV[1:]):
            resultat.append(ligne)
    return resultat


def contrat(nom, intervalles):
    arret = [[0x100, 0x4000000], [0x400, 0x400f8]]
    bloque = nom == t.ATTENTE
    for i, events in enumerate(intervalles):
        for j, e in enumerate(events):
            if isinstance(e, list) and e[0] in (0x400, 0x3818):
                if e != [0x400, 0x400fa] and (e != [0x3818, 1] or bloque):
                    exiger(events[j+1:j+2] == [OFF], "Refus TX absent")
    utiles = [[e for e in events if e != OFF] for events in intervalles]
    depot = [[0x3818, 0], [0x2818, 0], [0x100, 0x4000002],
             [0x400, 0x400f8 if bloque else 0x400fa], [0x2818, 1], [0x3818, 1]]
    if bloque:
        exiger(utiles == [depot, [], arret, [], [], []], "Dépôt, consommation ou coupure")
    else:
        # La réponse peut précéder ou suivre le jalon 3. La lecture TX
        # doit être observée dès ce jalon. RX doit précéder la coupure.
        exiger(utiles[0] in (depot + [TX], depot + [TX, RX]), "Lecture TX")
        suite = [] if RX in utiles[0] else [RX]
        attendu = ([suite + arret, [], [], arret, [], []] if nom == t.SCELLE
                   else [suite, [[0xc8, 0x400000]], arret, arret, [], []])
        exiger(utiles[1:] == attendu, "Lecture RX, cause, arrêt ou accès tardif")


def examiner(run):
    nom = run.name
    o = lire(run / "controle.json")["ovmf"]
    exiger(o["traces_controleur"] == [dict(name=n, state="enabled") for n in EV], "Activation QMP")
    f = {n: (run / n).read_bytes() for n in t.b.TRACES}
    series = t.serie(f)
    # Les six cadres froids ont un propriétaire et une borne différents.
    # Vérifier les deux soldes, sans les compenser ni fusionner leurs comptes.
    soldes = re.findall(r"^VTDM (source fermee|quarantaine) .*?restitution=(\d+)", series, re.M)
    exiger(soldes == [("source fermee", "6"), ("quarantaine", "0")], "Soldes froid et terminal")
    bars = {rid + "/" + idx: [int(io), int(base, 16), int(n)]
            for rid, idx, io, base, n in re.findall(
                r"^VTDM BAR rid=(\w+) index=(\d+) io=(\d) base=(\w+) octets=(\d+)$", series, re.M)}
    exiger(bars == o["bars"] and o["apics"] == [0] and o["cpu"] == 1
           and "VTDM PCI RID=0038 8086:10d3 " in series, "BAR, fonction ou destination")
    vues = list(rr.prefixes(o["baux"], f))
    logs = [x["qemu.log"] for x in vues] + [f["qemu.log"]]
    traces = [reduire(y[len(x):]) for x, y in zip(logs, logs[1:])]
    contrat(nom, traces)
    # Mutations hors VM de la chronologie décodée, après lecture positive.
    faux = copy.deepcopy(traces)
    if nom == t.ATTENTE:
        faux[1].append(TX)
    elif nom == t.SCELLE:
        faux[3].append(RX)
    else:
        faux[2], faux[3] = faux[3], faux[2]
    try:
        contrat(nom, faux)
    except ValueError as exc:
        rejet = str(exc)
    else:
        raise ValueError("Chronologie altérée acceptée")
    if nom == t.SCELLE:
        exiger(t.trames(vues[4]["ethernet.pcap"]) == t.trames(f["ethernet.pcap"]),
               "Entrée du pair non bornée entre les jalons 13 et 14")
    return dict(apres_bornes=traces, mutation_refusee=rejet)


def verifier(serie, trace):
    a, b = [p / "tardif/preuves" for p in (serie, trace)]
    base = t.b.campagne(a, supplement=(t.CAS, t.verifier))
    ajout = t.b.campagne(b, supplement=(t.CAS, t.verifier))
    for root, bilan, rev in ((a, base, c.REV), (b, ajout, c.TRACE)):
        p = bilan["provenance"]
        exiger(p["revision"] == lire(root / "tech.json")["novaOS"] == rev
               and p["recu"] == c.conserver.sha(root / "tech.json"), "Identité Foundation")
        for n in t.CAS:
            artefacts = lire(root / "artefacts.json")[n]
            exiger(artefacts["demarrage.img"] == p["images"][n]
                   and artefacts["stage/NOVAOS.ELF"] == bilan["noyau"]
                   and artefacts["sata.raw"] == lire(root / n / "controle.json")["sata_sha256"],
                   "Support, noyau ou témoin")
    exiger(lire(a / "artefacts.json") == lire(b / "artefacts.json")
           and all(base["provenance"][k] == ajout["provenance"][k] for k in ("elf", "pilote", "images"))
           and all(lire(a / "retrait.json")[k] == lire(b / "retrait.json")[k]
                   for k in ("original", "firmware", "bases")), "Entrées du complément")
    for x in ajout["cas"]:
        x.update(examiner(b / x["profil"]))
    # Le refus vivant est exigé aux six tailles, dans les deux générations.
    vivants = []
    for repertoire in ("complet", "matrice"):
        root = serie / repertoire / "preuves"
        for nom in lire(root / "provenance.json")["profils"]:
            if nom.split("-")[:2] != ["multi", "neuf"]:
                continue
            run = root / nom
            o = lire(run / "controle.json")["ovmf"]
            f = {n: (run / n).read_bytes() for n in t.b.TRACES}
            v = [t.serie(y) for y in rr.prefixes(o["ordre"], f)]
            cycles = t.b.multi(run)["cycles"]
            for i, tour in enumerate(cycles):
                k = 4 + 8*i
                pid = tour["pid"]
                ligne = (f"BAIL6 vivant pid={pid} incarnation={tour['incarnation']} "
                         "droit=0 admission=occupee installateur=0")
                exiger(t.serie(f).count(ligne) == 1 and ligne in v[k+1][len(v[k]):].splitlines()
                       and tour["rappel"] == 10 and tour["retour"] == 0
                       and re.search(rf"^PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0$",
                                     v[k+4][len(v[k+3]):], re.M), "Titulaire ou ordre")
            vivants.append(nom)
    exiger(vivants == ["multi-neuf"] + [f"multi-neuf-{n}" for n in t.b.ram.TAILLES], "Couverture mémoire")
    ajout["vivants"] = vivants
    return ajout


if __name__ == "__main__":
    print(json.dumps(verifier(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
