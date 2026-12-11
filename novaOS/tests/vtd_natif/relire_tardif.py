# SPDX-License-Identifier: MIT
"""Relire hors VM les bornes TCG, les tables et les flux du lot 6."""
import json
from pathlib import Path
import re
import sys

import relire_bail as b
from relire_bail import qi, rr, exiger, lire, serie, trames
from tardif_q35 import CAS

ATTENTE, SCELLE, PENDANT = CAS
BORNES = {
    ATTENTE: ([2, 3, "perte", "coupe", 8, 9], [0, 4, 4, 4, 5, 5]),
    SCELLE: ([2, 3, 4, 13, 14, 8, 9], [0, 4, 2, 0, 1, 1, 1]),
    PENDANT: ([2, 3, 15, 16, 17, 8, 9], [0, 4, 2, 3, 3, 3, 3]),
}


def retenir(nom, o, f, vues):
    texte = serie(f)
    t = o["baux"][0]["tables"]
    nic = t["domaines"]["56"]
    cadres = nic["arbre"] + nic["cadres"]
    exiger(len(set(cadres)) == 8 and nic["droits"] == [3, 3, 1, 2]
           and o["pages_initiales"] == nic["cadres"], "Cadres initiaux")
    fin = serie(vues[-2])[len(serie(vues[-3])):]
    sortie = {ATTENTE: 'Err("faute Ring 3")', SCELLE: "Ok(12)", PENDANT: "Ok(5)"}[nom]
    lignes = [
        f"VTDM quarantaine masque=true IEC={str(nom != SCELLE).lower()} restitution=0",
        f"VTDM pilote Ring3 resultat={sortie} retrait=false cadres=23 ",
        f"BAIL6 retenus={cadres} droit=0",
        "BAIL5 quarantaine pid=1 incarnation=1 epoque=2 admission=Quarantined retrait=Denied collecte=Denied",
    ]
    for ligne in lignes:
        exiger(texte.count(ligne) == 1 and ligne in fin, "Quarantaine ou identité des cadres")
        fin = fin.split(ligne, 1)[1]
    exiger(not o.get("reemplois") and "VTDM QI terminal" not in texte
           and re.findall(r"^VTDM admission .*", texte, re.M) == ["VTDM admission incarnation=1 epoque=2"]
           and "VTDM admission incarnation=1 epoque=2" in serie(vues[0])
           and texte.count("VTDM port pid=1 op=2 resultat=Ok(())") == 1
           and texte.count("BAIL6 retenus=") == texte.count("VTDM pilote Ring3 resultat=") == 1
           and re.findall(r"^VTDM quarantaine .*restitution=(\d+)$", texte, re.M) == ["0"] and "vtd_dmar_fault" not in f["qemu.log"].decode(errors="replace")
           and o["noyau"] == [s for s in texte.splitlines() if s.startswith(("VTDM", "PROC pid="))]
           and o["noyau"][-1] == "VTDM terminal Ok(())", "Fin, identité ou admission supplémentaire")
    b.pression(vues[0], 1)
    if nom == ATTENTE:
        intervalle = serie(vues[2])[len(serie(vues[1])):]
        exiger(re.search(rf"^PROC pid=1 niveau=Ring3 pc={b.implantation.PC_FAUTE:#x} faute=#UD ", intervalle, re.M)
               and "VTDM port pid=1 op=2 resultat=Ok(())" in intervalle
               and not re.search(r"^VTDM port .*op=[346] ", texte, re.M), "Mort effective avant collecte")
    else:
        statut, erreur = (12, "Quarantined") if nom == SCELLE else (5, "Denied")
        exiger(f"VTDM port pid=1 op=4 resultat=Err({erreur})" in texte
               and re.search(rf"^PROC pid=1 niveau=Ring3 pc=0x[0-9a-f]+ sortie={statut}$", texte, re.M)
               and texte.count("VTDM port pid=1 op=3 resultat=Ok(())") == 1, "Fermeture ou collecte")
    return cadres


def invalidations(nom, o, f):
    xs = o["baux"]
    t = xs[0]["tables"]
    r, n = t["routes"], t["domaines"]
    exiger(set(r) == set(n) == {"56", "64"} and r["56"]["vecteur"] == 86
           and r["64"]["vecteur"] == 81 and r["56"]["index"] != r["64"]["index"]
           and all(x["destination"] == o["apics"][0] for x in r.values()), "Périmètre des routes")
    exiger(len({p for d in n.values() for p in d["arbre"] + d["cadres"]}) == 18
           and n["56"]["did"] != n["64"]["did"] and n["64"]["droits"] == [1, 1, 3, 1, 2, 2],
           "Disjonction des domaines")
    def iec(s, w):
        return [r[s]["index"] << 32 | 0x14, qi.attente(w)]
    def dma(s, w):
        did = n[s]["did"]
        paire = [int(s) << 32 | did << 16 | 0x31, did << 16 | 0xe2]
        return paire + [qi.attente(w)] + paire + [qi.attente(w+1)]
    w = t["wait"]
    for x in xs:
        e, u = x["etape"], x["tables"]
        route = e in (8, 9) or nom == SCELLE and e in (4, 13, 14)
        retire = nom == SCELLE and e in (13, 14, 8, 9)
        attendu = qi.mots(t) + (iec("56", w+1) if route else []) + (dma("56", w+2) if retire else [])
        if e == 9:
            a = w + (4 if retire else 2)
            attendu += iec("64", a) + dma("64", a+1)
        exiger(qi.mots(u) == attendu and all(u[k] == t[k] for k in ("racine", "irta", "queue", "page_wait"))
               and u["routes"] == {s: v for s, v in r.items() if not (route if s == "56" else e == 9)}
               and u["domaines"] == {s: v for s, v in n.items() if not (retire if s == "56" else e == 9)},
               "Invalidations ou domaines à la borne " + str(e))
    qi.instant(xs[-1]["tables"], f["qemu.log"], t["page_wait"])
    return [x["tables"]["wait"] for x in xs]


def interruptions(nom, o, f, vues):
    xs = o["baux"]
    r = xs[0]["tables"]["routes"]
    disque, nic = rr.route(r["64"]), rr.route(r["56"])
    rr.intervalle(vues[0]["qemu.log"], disque, initial=True)
    stats, annonces, remaps = [], [], 0
    comptes = [x["irq"] & b.MASQUE for x in xs]
    exiger([x["irq"] >> 61 for x in xs] == BORNES[nom][1] and comptes[0] == 0
           and comptes == sorted(comptes), "Phase ou recul IRQ")
    for i, (avant, apres) in enumerate(zip(vues, vues[1:]), 1):
        segment = apres["qemu.log"][len(avant["qemu.log"]):]
        actif = nom != ATTENTE and i <= 2
        injection = nom == PENDANT and i == 3
        a, n = rr.intervalle(segment, disque, nic if actif or injection else None)
        if injection:
            exiger(a == ["e1000e_irq_msix_notify_vec MSI-X notify vector 0x0"] and n == 0,
                   "La cause masquée doit rester pendante")
        elif actif:
            annonces.extend(a)
            remaps += n
        stats.append([len(a), n])
        exiger(comptes[i] <= remaps and (actif or comptes[i] == comptes[i-1]), "Crédit IRQ indu")
    rr.intervalle(f["qemu.log"][len(vues[-1]["qemu.log"]):], None)
    if nom == ATTENTE:
        exiger(not any(comptes) and "DD TX/RX" not in serie(f), "Complétion inattendue")
    else:
        texte = serie(vues[2])
        dd = re.findall(r"^VTDM 82574 DD TX/RX=1/1 octets=60/60 IRQ=(\d+) ICR=[0-9a-f]+ index=0$", texte, re.M)
        exiger(dd == [str(comptes[2])], "Compte invité au DD")
        drainage = re.findall(r"^VTDM MSI-X cause=([0-9a-f]+) IRQ=(\d+) IMS=0 PBA=0$", texte, re.M)
        rr.attribution("multi-msix" if nom == PENDANT else "multi-msi", annonces, remaps, comptes[2], drainage)
    return dict(annonces_remappages=stats, compteurs=comptes)


def trafic(nom, o, f, vues):
    xs = o["baux"]
    fil = trames(f["ethernet.pcap"])
    tx = bytes.fromhex(xs[1]["anneaux"]["emis"])
    exiger(tx[:18] == bytes.fromhex("024e5600000152540012345688b54e565431")
           and any(tx[18:34]) and tx[34:] == bytes(26), "Trame soumise")
    for x in xs:
        e = x["etape"]
        actif = e in (3, "perte", 15, 16)
        exiger(bool(x["commande"] & 4) == actif
               and [bool(m & 2) for m in x["moteurs"]] == [actif and nom != ATTENTE, actif],
               "BME ou moteurs")
    if nom == ATTENTE:
        exiger(not fil and not o["pair"], "Émission ou réponse inattendue")
        for x in xs[1:]:
            a = x["anneaux"]
            exiger(x["indices"] == [0, 1, 0, 1] and x["pages"] == xs[1]["pages"]
                   and a["tx"][:32] == "00300000000000003c00000b00000000"
                   and a["rx"][:32] == "00400000000000000000000000000000"
                   and not any(bytes.fromhex(a["recu"])), "File avancée, DD ou réception")
        return 0
    rx = tx[6:12] + tx[:6] + tx[12:14] + b"NVR1" + tx[18:]
    exiger(o["pair"] == [tx.hex(), rx.hex()], "Pair différent")
    attendues = [tx, rx]
    if nom == SCELLE:
        tardive = rx[:14] + b"TARD" + bytes(42)
        exiger(o["stimulus_pair"] == tardive.hex()
               and trames(vues[3]["ethernet.pcap"]) == attendues, "Borne du stimulus")
        attendues.append(tardive)
    exiger(fil == attendues, "Capture du fil")
    for i, x in enumerate(xs[1:], 1):
        b.descripteurs(x, fil, i > 1 or x["indices"][2] == 1)
        if i >= 2:
            exiger(x["pages"] == xs[2]["pages"], "Modification tardive de cadre")
    return len(fil)


def verifier(run):
    nom = run.name
    o = lire(run / "controle.json")["ovmf"]
    f = {n: (run / n).read_bytes() for n in b.TRACES}
    sequence = BORNES[nom][0]
    entiers = [1] + [e for e in sequence if isinstance(e, int)]
    exiger([j["etape"] for j in o["jalons"]] == [e["etape"] for e in o["ordre"]] == entiers,
           "Chronologie du courtier")
    xs, vues = b.baux(o, f, sequence, supplement=(13, 14, 15, 16, 17))
    list(rr.prefixes([o["ordre"][0], *xs], f))
    qi.instant(o["jalons"][0]["tables"], next(rr.prefixes(o["ordre"], f))["qemu.log"], xs[0]["tables"]["page_wait"])
    for j in o["ordre"][1:]:
        exiger(j["traces"] == xs[sequence.index(j["etape"])]["traces"], "Bornes indépendantes")
    if nom == PENDANT:
        for i, x in enumerate(xs):
            exiger(x["msix"] == dict(cap=160, ctl=[4, 32772, 32772, 32772, 16388, 16388, 16388][i],
                                    table=3, pba=8195, masque=int(i != 1), attente=int(i >= 3)),
                   "Capacité, masque ou PBA du profil Q35")
        exiger("VTDM refus PBA mot=0 valeur=1" in serie(vues[4])[len(serie(vues[3])):],
               "Refus PBA non localisé")
    return dict(profil=nom, pid=1, incarnation=1, epoque=2, bornes=sequence,
                retenus=retenir(nom, o, f, vues), rendus=0, lectures=b.voisin(o),
                wait=invalidations(nom, o, f), trames=trafic(nom, o, f, vues),
                indices=[x["indices"] for x in xs], **interruptions(nom, o, f, vues))


def vivant(run):
    exiger(run.name == "multi-neuf", "Profil de coexistence")
    resultat = b.multi(run)
    o = lire(run / "controle.json")["ovmf"]
    f = {n: (run / n).read_bytes() for n in b.TRACES}
    vues = [serie(x) for x in rr.prefixes(o["ordre"], f)]
    lignes = []
    for i, tour in enumerate(resultat["cycles"]):
        k = 4 + 8*i
        pid = tour["pid"]
        ligne = (f"BAIL6 vivant pid={pid} incarnation={tour['incarnation']} "
                 "droit=0 admission=occupee installateur=0")
        exiger(ligne in vues[k+1][len(vues[k]):].splitlines()
               and tour["retour"] == 0 and tour["rappel"] == 10
               and re.search(rf"^PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0$",
                             vues[k+4][len(vues[k+3]):], re.M), "Ordre refus, rappel, sortie")
        lignes.append(ligne)
    exiger([x for x in serie(f).splitlines() if x.startswith("BAIL6 ")] == lignes
           and resultat["communs"] == 0, "Coexistence ou réemploi inattendu")
    return resultat


if __name__ == "__main__":
    exiger(len(sys.argv) == 3, "Dossiers tardif et campagne complète lot 5")
    bilan = b.campagne(Path(sys.argv[1]), supplement=(CAS, verifier))
    autre = Path(sys.argv[2])
    p = lire(autre / "provenance.json")
    exiger(all(p[k] == bilan["provenance"][k] for k in ("revision", "elf", "pilote")),
           "Révisions ou exécutables différents")
    bilan["vivant"] = vivant(autre / "multi-neuf")
    print(json.dumps(bilan, indent=2, sort_keys=True))
