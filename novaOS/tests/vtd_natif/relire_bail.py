# SPDX-License-Identifier: MIT
"""Relecture hors VM. Aucun identifiant de bail n'est déduit du contenu du fil."""
import json
from pathlib import Path
import re
import sys

import observer_retrait as implantation
import bail_q35 as banc
import memoire_bail as ram
import relire_acquits as qi
import relire_retrait as rr
from mesure_foundation import empreinte, exiger
from observer_retrait import NOMINAUX, PILOTE, PROFILS, TRACES
from qualifier import trames
from relire_foundation import comparer_anneaux, lire, relire

NOM = (*NOMINAUX, "multi-neuf", "multi-reprise")
MASQUE = (1 << 61) - 1
VIDE = bytes(4096)


def serie(v):
    return v["serie.log"].decode(errors="replace").replace("\r", "")


def baux(o, fichiers, sequence, *, supplement=()):
    b = o["baux"]
    exiger([x["etape"] for x in b] == sequence, "Bornes du bail")
    vues = list(rr.prefixes(b, fichiers))
    _, _, page = qi.file_qi(fichiers["qemu.log"])
    jalons = iter(j for j in o["jalons"] if j["etape"] in (2, 3, 4, 8, 9, *supplement))
    for x, v in zip(b, vues, strict=True):
        t = x["tables"]
        qi.instant(t, v["qemu.log"], page)
        if isinstance(x["etape"], int):
            j = next(jalons)
            exiger((j["etape"], j["tables"], j["compteurs"]) ==
                   (x["etape"], t, x["compteurs"]), "Jalon historique différent")
        a = x["anneaux"]
        # Une seule entrée et une seule trame par sens. Vérifier également
        # tous les octets hors de ces zones via les empreintes des pages.
        donnees = [bytes.fromhex(a[k]) for k in ("tx", "rx", "emis", "recu")]
        exiger([len(p) for p in donnees] == [128, 128, 60, 60]
               and not any(donnees[0][16:] + donnees[1][16:])
               and [empreinte(p.ljust(4096, b"\0")) for p in donnees] == x["pages"],
               "Pages ou entrées supplémentaires non expliquées")
        if x["etape"] == 2:
            exiger(not x["commande"] & 4 and x["pages"] == [empreinte(VIDE)] * 4,
                   "Nouvelle admission avec données résiduelles")
    exiger(next(jalons, None) is None, "Jalon manquant")
    return b, vues


def descripteurs(x, fils, rx):
    a = dict(x["anneaux"])
    for k in ("tx", "rx"):
        a[k] = a[k][:32]
    comparer_anneaux("msix" if rx else "delai", a, fils[:1+int(rx)])
    exiger(x["indices"] == [1, 1, int(rx), 1], "Indices TX/RX")
    if not rx:
        exiger(bytes.fromhex(a["recu"]) == bytes(60), "RX avant réponse")


def voisin(o):
    debut = o["compteurs_entree"]
    fin = o["compteurs_fin"]
    j = o["jalons"]
    points = [debut] + [e["compteurs"] for e in j] + [fin]
    for c in points + [e["compteurs"] for e in o.get("baux", [])]:
        exiger(set(c) == {"interne", "bootdisk", "donnees"}
               and all(c[n] == debut[n] for n in ("interne", "bootdisk")),
               "Volume protégé ou démarrage modifié")
        d = c["donnees"]
        exiger(d["wr_bytes"] == d["wr_operations"] == 0
               and d["flush_operations"] == debut["donnees"]["flush_operations"]
               and d["rd_bytes"] == 512*d["rd_operations"], "Écriture, FLUSH ou taille témoin")
    lectures = [p["donnees"]["rd_operations"] for p in points]
    exiger(lectures == sorted(lectures) and lectures[-1] > lectures[0], "Témoin immobile")
    # Les observations de perte et de coupure sont intercalées entre
    # les jalons historiques. Contrôler aussi cette série dans son ordre.
    intermediaires = [x["compteurs"]["donnees"]["rd_operations"] for x in o.get("baux", [])]
    bornes = [lectures[1], *intermediaires, lectures[-1]]
    exiger(bornes == sorted(bornes), "Recul du compteur de lecture entre deux observations")
    t = j[0]["tables"]
    for e in j[:-1]:
        for k in ("domaines", "routes"):
            exiger(e["tables"][k]["64"] == t[k]["64"], "Voisin réattribué")
    exiger(j[-2]["compteurs"]["donnees"]["rd_operations"] >
           j[-3]["compteurs"]["donnees"]["rd_operations"], "Voisin sans reprise")
    return lectures


def cadres(t):
    d = t["domaines"]["56"]
    return set(d["arbre"] + d["cadres"])


def pression(v, pid):
    exiger(re.findall(r"^BAIL5 reserve (.*)$", serie(v), re.M) ==
           [f"pid={pid} demande=5 refus=Exhausted cadres=15"], "Pression non attribuée")


def nominal(nom, o, f):
    # Le profil neuf exerce exactement la route MSI. Le distinguer pour le
    # contrôle des cadres, sans modifier la règle MSI-X.
    mode = "multi-msi" if nom in ("multi-neuf", "multi-reprise") else nom
    v = list(rr.prefixes(o["ordre"], f))
    tours = rr.nominal(mode, o, v, f, True)["cycles"]
    b, _ = baux(o, f, [2, 3, 4]*2)
    fils = trames(f["ethernet.pcap"])
    t = [j["tables"] for j in o["jalons"]]
    _, _, page = qi.file_qi(f["qemu.log"])
    for i, tab in zip((0, 1, 2, 4, 8, 9, 10, 12, 16, 17), t, strict=True):
        qi.instant(tab, v[i]["qemu.log"], page)
    qi.instant(t[-1], f["qemu.log"], page)
    for i, tour in enumerate(tours):
        k = 1+8*i
        pression({"serie.log": v[k]["serie.log"][len(v[k-1]["serie.log"]):]}, tour["pid"])
        tour["acquits"] = qi.cycle(tour, t[1+4*i:5+4*i],
                                  v[k+4]["serie.log"][len(v[k+3]["serie.log"]):])
        debut, actif, coupe = b[3*i:3*i+3]
        for x, indice in zip((debut, actif, coupe), (k, k+1, k+3)):
            exiger(x["irq"] == o["ordre"][indice]["suivi_irq"]
                   and x["traces"] == o["ordre"][indice]["traces"], "Bornes IRQ ou traces")
        exiger(actif["indices"] in ([1, 1, 0, 1], [1, 1, 1, 1]), "Indices actifs")
        descripteurs(actif, fils[2*i:], actif["indices"][2] == 1)
        exiger(actif["commande"] & 4 and not coupe["commande"] & 4, "Maîtrise du bus")
        descripteurs(coupe, fils[2*i:], True)
        domaine = debut["tables"]["domaines"]["56"]
        exiger(all(x["tables"]["domaines"]["56"] == domaine for x in (actif, coupe)),
               "Ressources changées avant drainage")
    ancien, nouveau = tours
    refus = ("BAIL5 collecte refusee pid={pid} incarnation={incarnation} epoque={epoque}"
             .format(**ancien) + f" successeur={nouveau['pid']}")
    exiger(serie(f).splitlines().count(refus) == 1
           and refus in serie(v[9])[len(serie(v[8])):].splitlines(), "Ancien titre non refusé")
    avant, apres = cadres(t[1]), cadres(t[5])
    commun = len(avant & apres)
    if nom in ("multi-neuf", "multi-reprise"):
        reprise = nom == "multi-reprise"
        marques = o["reemplois"][0]["marques"]
        borne = o["borne_cpu"]
        i = 8 if reprise else 16
        list(rr.prefixes([o["ordre"][i], borne, o["ordre"][i+1]], f))
        fin = "avant installation" if reprise else "intact"
        exiger(commun == (8 if reprise else 0) and borne["retraits"] == (1 if reprise else 2)
               and o["marques_cpu"] ==
               [empreinte(m.to_bytes(8, "little") + VIDE[8:]) for m in marques]
               and serie(f).count(f"BAIL5 temoin CPU {fin} marques=8 rendus=8") == 1,
               "Attribution des cadres ou témoin CPU")
        if reprise:
            exiger(all(t[1]["domaines"]["56"][k] == t[5]["domaines"]["56"][k]
                       for k in ("arbre", "cadres", "droits")), "Rôle différent après réemploi")
    else:
        exiger("marques_cpu" not in o and "borne_cpu" not in o, "Témoin non demandé")
    return dict(cycles=tours, communs=commun, nouveaux=len(apres-avant),
                pages_donnees_communes=len(set(t[1]["domaines"]["56"]["cadres"]) &
                                       set(t[5]["domaines"]["56"]["cadres"])),
                bilan="deux retraits de huit cadres, aucun prêt restant")


def perte(nom, o, f):
    exiger([j["etape"] for j in o["ordre"]] == [1, 2, 3, 8, 9]
           and not o.get("reemplois"), "Quarantaine terminale attendue")
    b, v = baux(o, f, [2, 3, "perte", "coupe", 8, 9])
    entree, actif, mort, coupe, apres, fin = b
    texte = serie(f)
    pression(v[0], 1)
    exiger("VTDM admission incarnation=1 epoque=2" in serie(v[0])
           and re.findall(rf"^PROC pid=1 niveau=Ring3 pc={implantation.PC_FAUTE:#x} faute=#UD .*",
                          serie(v[2])[len(serie(v[1])):], re.M)
           and "VTDM port pid=1 op=2 resultat=Ok(())" in serie(v[2])
           and not re.search(r"^VTDM port .*op=[346] ", texte, re.M), "Mort ou collecte du pilote")
    suite = serie(v[4])[len(serie(v[3])):]
    for ligne in ("VTDM quarantaine masque=true IEC=true restitution=0",
                  'VTDM pilote Ring3 resultat=Err("faute Ring 3") retrait=false cadres=23 ',
                  "BAIL5 quarantaine pid=1 incarnation=1 epoque=2 admission=Quarantined retrait=Denied collecte=Denied"):
        exiger(ligne in suite and texte.count(ligne) == 1, "Quarantaine ou refus manquant")
    list(rr.prefixes([o["ordre"][0], entree, actif, mort, coupe, apres, fin], f))
    initial = entree["tables"]
    route = initial["routes"]["56"]
    exiger(route["vecteur"] == 0x56 and route["destination"] == o["apics"][0], "Destination IRQ")
    exiger(mort["compteurs"]["donnees"]["rd_operations"] < apres["compteurs"]["donnees"]["rd_operations"],
           "Aucune progression du voisin après disparition")
    exiger(all(x["tables"] == initial for x in (actif, mort, coupe))
           and all(x["tables"]["domaines"]["56"] == initial["domaines"]["56"]
                   and "56" not in x["tables"]["routes"] for x in (apres, fin))
           and len(cadres(initial)) == 8, "Retrait prématuré, route ou domaine")
    exiger(all(bool(x["commande"] & 4) == (i in (1, 2)) for i, x in enumerate(b)),
           "Coupure du bus")
    w = initial["wait"]+1
    exiger(qi.mots(apres["tables"]) == qi.mots(initial) +
           [route["index"] << 32 | 0x14, qi.attente(w)], "IEC non acquittée")
    _, _, page = qi.file_qi(f["qemu.log"])
    qi.instant(fin["tables"], f["qemu.log"], page)
    disque = rr.route(initial["routes"]["64"])
    nic = rr.route(route)
    rr.intervalle(v[0]["qemu.log"], disque, initial=True)
    stats = []
    for i in range(1, 4):
        annonces, n = rr.intervalle(v[i]["qemu.log"][len(v[i-1]["qemu.log"]):], disque, nic)
        exiger(all(re.fullmatch(r"e1000e_irq_msi_notify MSI notify 0x[0-9a-f]+", x)
                   for x in annonces), "Origine MSI")
        stats.append([len(annonces), n])
    rr.intervalle(v[-1]["qemu.log"][len(v[3]["qemu.log"]):], disque)
    rr.intervalle(f["qemu.log"][len(v[-1]["qemu.log"]):], None)
    fils = trames(f["ethernet.pcap"])
    exiger(len(fils) == 2 and actif["indices"][:2] == [1, 1], "Trafic du pair")
    if nom == "multi-piloteperdu":
        exiger(actif["indices"] in ([1, 1, 0, 1], [1, 1, 1, 1]), "Indices avant perte")
        descripteurs(actif, fils, actif["indices"][2] == 1)
        descripteurs(mort, fils, True)
    if nom == "retard":
        for i in (1, 2):
            descripteurs(b[i], fils, False)
            exiger(trames(v[i]["ethernet.pcap"]) == fils[:1], "Réponse avant révocation")
        exiger(trames(v[3]["ethernet.pcap"]) == fils and min(stats[-1]) > 0,
               "Réception tardive et remappage non démontrés")
    for x in (coupe, apres, fin):
        descripteurs(x, fils, True)
        exiger(x["pages"] == coupe["pages"], "Pages modifiées après coupure")
    exiger([x["irq"] >> 61 for x in b] == [0, 4, 4, 4, 5, 5], "Phases du suivi IRQ")
    comptes = [x["irq"] & MASQUE for x in b]
    exiger(all(comptes[i+1] <= sum(n for _, n in stats[:i+1]) for i in range(3)),
           "IRQ avant remappage")
    if nom == "retard":
        exiger(0 < comptes[2] <= sum(n for _, n in stats[:2])
               and 0 < comptes[3]-comptes[2] <= stats[-1][1], "IRQ tardive non observée")
    exiger(comptes == sorted(comptes) and comptes[0] == 0 and comptes[-1] == comptes[-2] == comptes[-3]
           and comptes[-1] <= sum(n for _, n in stats)
           and all(x["irq"] >> 61 & 1 for x in (apres, fin)), "Suivi de quarantaine IRQ")
    return dict(pid=1, incarnation=1, epoque=2, annonces_remappages=stats, compteurs=comptes,
                indices=[x["indices"] for x in b], wait_iec=w, conserves=8, rendus=0,
                bilan="TX soumis sans collecte, RX offert sans livraison, aucune nouvelle admission")


def multi(run):
    from multidomaines import verifier
    verifier(run)
    o = lire(run / "controle.json")["ovmf"]
    f = {n: (run / n).read_bytes() for n in TRACES}
    exiger(o["noyau"] == [x for x in serie(f).splitlines() if x.startswith(("VTDM", "PROC pid="))],
           "Série et relevé divergent")
    lectures = voisin(o)
    nom = ram.CAS[run.name][0] if run.name in ram.CAS else run.name
    if nom in NOM:
        r = nominal(nom, o, f)
    elif nom == "multi-faute":
        cas = rr.scenario(run, True)
        r = dict(faute=cas, acquits=qi.scenario(run, cas))
    else:
        r = perte(nom, o, f)
    return dict(profil=nom, lectures=lectures, **r)


def campagne(root, matrice=False, *, supplement=None):
    p = lire(root / "provenance.json")
    r = lire(root / "retrait.json")
    noms = tuple(ram.CAS) if matrice else banc.COMPLET
    if supplement is not None:
        exiger(not matrice, "Profils incompatibles")
        noms, verifier = supplement
    exiger(implantation.PROFIL in ("bail5", *implantation.PLAGES_IRQ)
           and PILOTE == PROFILS[implantation.PROFIL] == p["pilote"] and tuple(p["profils"]) == noms
           and set(p["images"]) == set(noms), "Pilote ou campagne")
    exiger(r["copie_supprimee"] and r["verrou_libere"] and not r["avant_ouverture"]
           and {"PK", "KEK", "db", "dbx"} <= r["bases"].keys()
           and [c["essai"] for c in r["controles"]] == list(noms), "Cycle du magasin")
    precedent = r["original"]
    noyaux = set()
    resultats = []
    for c in r["controles"]:
        nom = c["essai"]
        run = root / nom
        d = lire(run / "controle.json")
        e = lire(run / "entrees.json")
        o = d["ovmf"]
        mode, taille = ram.CAS[nom] if matrice else (banc.profil(nom), 384)
        if matrice:
            exiger(o["memoire"]["base-memory"] == taille << 20 and o["memoire"]["plugged-memory"] == 0,
                   "Taille QMP")
        exiger(d["essai"] == d["profil"] == mode
               and all(d[k] == e[k] for k in ("profil", "noyau", "image"))
               and d["image"] == p["images"][nom], "Image ou profil")
        exiger(d["verrou_libere"] and o["confinement_ip"] is True
               and o["liaison_locale"] == "AF_UNIX sous verrou NovaOS", "Isolement")
        exiger(c["bases_verifiees"] and c["avant"] == precedent == o["avant"]["fichier"]
               and c["apres"] == o["apres"]["fichier"] and c["initialisations"] == o["apres"]["exceptions"]
               and o["avant"]["bases"] == o["apres"]["bases"] == r["bases"]
               and all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                       for x in ("avant", "apres") for k, v in o[x]["exceptions"].items()),
               "Chaîne firmware")
        precedent = c["apres"]
        noyaux.add(d["noyau"])
        if supplement is not None:
            resultat = verifier(run)
        elif mode in NOM or nom in ("multi-piloteperdu", "retard", "multi-faute"):
            resultat = multi(run)
        elif nom == "irqinattendue":
            resultat = rr.scenario(run, True)
        else:
            resultat = relire(run)
        fichiers = (*TRACES, "controle.json", "entrees.json")
        if nom == "suite":
            fichiers += ("livraison.pcap",)
        resultat["mio"] = taille
        resultat["sources"] = {n: empreinte((run / n).read_bytes()) for n in fichiers}
        resultats.append(resultat)
    exiger(len(noyaux) == 1, "Noyaux différents")
    return dict(provenance=p, noyau=noyaux.pop(), cas=resultats)


if __name__ == "__main__":
    exiger(len(sys.argv) in (2, 3) and sys.argv[2:] in ([], ["--matrice"]), "Dossier [--matrice]")
    print(json.dumps(campagne(Path(sys.argv[1]), len(sys.argv) == 3), indent=2, sort_keys=True))
