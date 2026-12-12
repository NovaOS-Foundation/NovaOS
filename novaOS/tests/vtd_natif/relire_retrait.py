# SPDX-License-Identifier: MIT
"""Rapprocher les jalons observés, sans fabriquer de retour depuis le verdict terminal."""
import json
from pathlib import Path
import re
import sys

from mesure_foundation import empreinte, exiger
from observer_retrait import CAS, MESURE_MSI, NOMINAUX, PILOTE, POINTS, PROFIL, RAPPELS_MSI, TRACES
from qualifier import trames
from relire_foundation import comparer_anneaux, lire, relire


def prefixes(ordre, fichiers):
    precedent = dict.fromkeys(TRACES, 0)
    for e in ordre:
        exiger(set(e["traces"]) == set(TRACES), "Sources de chronologie")
        vue = {}
        for nom in TRACES:
            n, sha = e["traces"][nom]
            exiger(type(n) is int and precedent[nom] <= n <= len(fichiers[nom]),
                   "Ordre des observations")
            vue[nom] = fichiers[nom][:n]
            exiger(empreinte(vue[nom]) == sha, "Préfixe de trace divergent")
            precedent[nom] = n
        yield vue


def appels(e, apres):
    appel, retour, rappel, refus = e
    for v in e:
        exiger(POINTS[v["pc"]] == v["etape"] and v["cs"] & 3 == 3, "Point Ring 3")
    for v in (appel, rappel):
        exiger((v["rax"], v["operation"], v["taille"]) == (0x10040, 4, 128),
               "Appel PORTAL de fermeture")
    exiger(retour["rax"] == 0 and retour["taille"] == 128 and refus["rax"] == 10,
           "Fermeture puis REVOKED requis")
    exiger(appel["commande"] & 4 and all(not v["commande"] & 4 for v in e[1:]),
           "Bus master avant et après fermeture")
    exiger(set(apres["domaines"]) == set(apres["routes"]) == {"64"}
           and all(v["tables"] == apres for v in e[1:]), "Retrait ou voisin divergent")


def unique(motif, texte):
    valeurs = re.findall(motif, texte, re.M)
    exiger(len(valeurs) == 1, "Occurrence unique requise pour " + motif)
    return valeurs[0]


def operation(texte, numero, pid):
    """Une seule opération réussie de ce type, y compris au milieu du journal."""
    observe = unique(rf"^VTDM port pid=(\d+) op={numero} resultat=Ok\(\(\)\)$", texte)
    exiger(observe == pid, f"Opération {numero} attribuée à un autre pilote")


def route(ir):
    origine = 0xfee00010 | ir["index"] << 5
    adresse = 0xfee00000 | ir["destination"] << 12
    return (f"vtd_ir_remap_msi (addr {origine:#x}, data 0x0) -> "
            f"(addr {adresse:#x}, data {0x4000 | ir['vecteur']:#x})").encode()


def intervalle(trace, disque, nic=None, initial=False):
    """Classer par source ET destination, y compris les routes non attendues."""
    exiger(not trace or trace.endswith(b"\n"), "Borne de trace incomplète")
    annonces = []
    remappages = 0
    amorce = b"vtd_ir_remap_msi (addr 0xfee00000, data 0x0) -> (addr 0xfee00000, data 0x0)"
    for ligne in trace.splitlines():
        if ligne.startswith(b"e1000e_irq_"):
            exiger(nic is not None, "Annonce intercycle ou hors fenêtre")
            # Un rappel ITR/EITR n'est pas une nouvelle annonce. Le lecteur
            # dédié le classe sur la trace brute, dans son propre intervalle.
            if MESURE_MSI and ligne in RAPPELS_MSI.values():
                continue
            annonces.append(ligne.decode("ascii"))
        elif ligne.startswith(b"vtd_ir_remap_msi"):
            if initial and ligne == amorce:
                initial = False
                continue
            if disque is not None and ligne == disque:
                continue
            exiger(nic is not None and ligne == nic, "IRQ non attribuée ou intercycle")
            remappages += 1
    return annonces, remappages


def attribution(mode, annonces, routes, dd, drainage):
    if mode == "multi-msix":
        exiger(annonces == ["e1000e_irq_msix_notify_vec MSI-X notify vector 0x0"] * 2
               and routes == dd == 4 and drainage == [("400000", "2"), ("100000", "4")],
               "Annonces, drainage ou remappages MSI-X")
    else:
        # Même port MSI et même critère que qualifier.verifier, ici par cycle.
        exiger(mode == "multi-msi" and annonces and not drainage and all(
            re.fullmatch(r"e1000e_irq_msi_notify MSI notify 0x[0-9a-f]+", x) for x in annonces)
            and 0 < dd <= routes, "Origine ou compte MSI")


def phases_suivi(cycle):
    # Le format est fixé par l'implantation contrôlée, jamais déduit de la trace.
    exiger(cycle in (0, 1), "Cycle du suivi IRQ")
    sceau = 6 if PROFIL in ("irq82574-prise", "irq82574-vitesses", "irq82574-renegociation", "irq82574-observation") else 0
    return (sceau if cycle else 0), sceau


def compteur(mots, dd, routes, *, cycle=0):
    # Suivi(AtomicU64) au verrou Kernel. Valider aussi les phases, le bit
    # incident et la continuité avec la sortie précédente, sans remise à zéro.
    precedent, admission, actif, gel, sortie, suivant = mots
    masque = (1 << 61) - 1
    entree, fin = phases_suivi(cycle)
    exiger(all(type(v) is int and 0 <= v < 1 << 64 for v in mots)
           and precedent == admission and admission >> 61 == entree
           and (not fin or cycle or admission == 0)
           and actif >> 61 == 4 and gel >> 61 == 2
           and sortie == suivant and sortie >> 61 == fin
           and gel & masque == sortie & masque
           and 0 <= (actif & masque) - (admission & masque) <= dd
           <= (sortie & masque) - (admission & masque) <= routes,
           "Suivi IRQ, attribution ou drainage")
    return dict(avant=admission & masque, actif=actif & masque, gel=gel & masque, sortie=sortie & masque)




def nominal(mode, o, vues, fichiers, mesure):
    sequence = [2, 3, "appel", 4, "retour", "rappel", "refus", 5]
    ordre = o["ordre"]
    exiger([e["etape"] for e in ordre] == [1] + sequence * 2 + [6], "Ordre des deux cycles")
    frames = trames(fichiers["ethernet.pcap"])
    tours = []
    disque = route(o["jalons"][0]["tables"]["routes"]["64"])
    intervalle(vues[0]["qemu.log"], disque, initial=True)
    for e in ordre:
        attendu = mesure and isinstance(e["etape"], int)
        exiger(("suivi_irq" in e) == attendu, "Couverture des bornes IRQ")
    if mesure:
        exiger(ordre[0]["suivi_irq"] == 0, "Compteur initial")
    for i in range(2):
        j = 1 + 8*i
        admission, active, appel, coupe, retour, rappel, refus, sorti = vues[j:j+8]
        tab = [v["tables"] for v in o["jalons"][1+4*i:5+4*i]]
        avant, apres = tab[0], tab[-1]
        appels([ordre[j+k] for k in (2, 4, 5, 6)], apres)

        def serie(v):
            return v["serie.log"].decode(errors="replace").replace("\r", "")

        debut = serie(vues[j-1])
        inc, epoch = unique(r"^VTDM admission incarnation=(\d+) epoque=(\d+)$",
                            serie(admission)[len(debut):])
        provisoire, actif = unique(r"^VTDM source fermee restitution=6 racine=[0-9a-f]+ GSTS=[0-9a-f]+ epochs=(\d+)/(\d+)$",
                                    serie(admission)[len(debut):])
        exiger(int(inc) == i+1 and int(provisoire) < int(actif) == int(epoch)
               and (not tours or tours[-1]["epoque"] < int(provisoire)), "Incarnation ou époque")
        travail = serie(appel)[len(serie(admission)):]
        pid = unique(r"^VTDM port pid=(\d+) op=2 resultat=Ok\(\(\)\)$", travail)
        operation(travail, 3, pid)
        notifications = int(unique(r"^VTDM 82574 DD TX/RX=1/1 octets=60/60 IRQ=(\d+) ICR=[0-9a-f]+ index=0$", travail))
        msix = re.findall(r"^VTDM MSI-X cause=([0-9a-f]+) IRQ=(\d+) IMS=0 PBA=0$", travail, re.M)
        fin = serie(retour)[len(serie(coupe)):]
        operation(fin, 4, pid)
        exiger(serie(retour) == serie(rappel) == serie(refus), "Série modifiée pendant le rappel")
        sortie = serie(sorti)[len(serie(refus)):]
        exiger(unique(r"^PROC pid=(\d+) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0$", sortie) == pid
               and "VTDM pilote Ring3 resultat=Ok(0) retrait=true cadres=15 " in sortie,
               "Sortie du pilote ou restitution")
        exiger(trames(admission["ethernet.pcap"]) == frames[:2*i], "Trafic avant admission")
        for v in (appel, retour, rappel, refus, sorti):
            exiger(trames(v["ethernet.pcap"]) == frames[:2*i+2], "Capture hors du cycle")
        # Le lecteur antérieur nomme « msix » la forme DD TX/RX de 60 octets.
        # Ce contrôle de descripteurs est commun. Le mode IRQ est vérifié à part.
        comparer_anneaux("msix", ordre[j+2]["anneaux"], frames[2*i:2*i+2])
        ir = avant["routes"]["56"]
        exiger(ir == tab[1]["routes"]["56"] and ir["vecteur"] == 0x56
               and ir["destination"] == o["apics"][0], "IRQ non attribuée ou route modifiée")
        intervalle(admission["qemu.log"][len(vues[j-1]["qemu.log"]):], disque)
        debut_irq, n = intervalle(active["qemu.log"][len(admission["qemu.log"]):],
                                  disque, route(ir))
        fin_irq, m = intervalle(appel["qemu.log"][len(active["qemu.log"]):],
                                disque, route(ir))
        annonces, bloc = debut_irq + fin_irq, n + m
        attribution(mode, annonces, bloc, notifications, msix)
        intervalle(sorti["qemu.log"][len(appel["qemu.log"]):], disque)
        suivi = None
        if mesure:
            suivi = compteur([ordre[j+k]["suivi_irq"] for k in (-1, 0, 1, 3, 7, 8)],
                             notifications, bloc, cycle=i)
            exiger(suivi["actif"] - suivi["avant"] <= n, "IRQ avant remappage")
        tours.append(dict(incarnation=int(inc), epoque=int(epoch), pid=int(pid),
                          did=avant["domaines"]["56"]["did"], index_irq=ir["index"],
                          annonces=annonces, remappages=bloc, irq_invite=notifications,
                          drainage=msix, suivi=suivi, remappages_au_jalon_actif=n,
                          wait_avant=avant["wait"], wait_apres=apres["wait"],
                          retour=ordre[j+4]["rax"], rappel=ordre[j+6]["rax"],
                          cadres_rendus=len(o["reemplois"][i]["marques"]),
                          trames=[empreinte(x) for x in frames[2*i:2*i+2]]))
    exiger(tours[0]["pid"] != tours[1]["pid"] and tours[0]["did"] != tours[1]["did"],
           "Absence de nouveau pilote ou domaine")
    exiger(re.findall(r"^VTDM port pid=(\d+) op=4 resultat=.*$", "\n".join(o["noyau"]), re.M)
           == [str(t["pid"]) for t in tours], "Nombre de fermetures traitées")
    intervalle(vues[-1]["qemu.log"][len(vues[-2]["qemu.log"]):], disque)
    intervalle(fichiers["qemu.log"][len(vues[-1]["qemu.log"]):], None)
    return dict(cycles=tours)


def hors_session(tables, trace):
    # Profil simple de qualifier.py, sans voisin. La trace entière est
    # disponible ici, sans préfixes permettant de dater un IRQ après retrait.
    exiger((tables["sid"], tables["contexte"], tables["vecteur"], tables["routes"],
            tables["eim"]) == (0x38, 0x38, 0x56, 1, False), "Route hors session")
    nic = route(dict(index=5, destination=0, vecteur=0x56))
    annonces, n = intervalle(trace, None, nic, initial=True)
    exiger(n > 0 and annonces and all(x == "e1000e_irq_msi_notify MSI notify 0x4"
                                      for x in annonces), "Origine LSC")


def panne(mode, o, vues, fichiers):
    faute = mode == "multi-faute"
    exiger([e["etape"] for e in o["ordre"]] == ([1, 7, 8, 9] if faute else [1, 2, 3, 8, 9]),
           "Ordre de quarantaine")
    j = o["jalons"]
    initial = j[1]["tables"]["domaines"]["56"]
    retenus = len(initial["arbre"] + initial["cadres"])
    exiger(retenus == (6 if faute else 8) and not o.get("reemplois")
           and all(x["tables"]["domaines"]["56"] == initial for x in j[1:])
           and all("56" not in x["tables"]["routes"] for x in j[-2:]), "Cadres ou route de quarantaine")
    disque = route(j[0]["tables"]["routes"]["64"])
    intervalle(vues[1]["qemu.log"], disque, initial=True)
    debut = len(vues[1]["qemu.log"])
    if not faute:
        ir = j[1]["tables"]["routes"]["56"]
        exiger(ir == j[2]["tables"]["routes"]["56"] and ir["vecteur"] == 0x56,
               "Route du pilote perdu")
        annonces, n = intervalle(vues[2]["qemu.log"][debut:], disque, route(ir))
        exiger(n > 0 and annonces and all(
            re.fullmatch(r"e1000e_irq_msi_notify MSI notify 0x[0-9a-f]+", x) for x in annonces),
            "Origine du pilote perdu")
        # Sans borne plus fine, tout événement NIC entre activité et constat
        # de quarantaine empêche de conclure à son attribution dans ce profil.
        debut = len(vues[2]["qemu.log"])
    fin = len(vues[-1]["qemu.log"])
    intervalle(fichiers["qemu.log"][debut:fin], disque)
    intervalle(fichiers["qemu.log"][fin:], None)
    avant, apres = vues[-3]["serie.log"], vues[-2]["serie.log"]
    serie = apres[len(avant):].decode(errors="replace")
    if faute:
        exiger("VTDM faute DMA materielle rid=0038 iova=10000 cause=6 quarantaine=true" in serie,
               "Faute non attribuée avant poursuite du voisin")
    else:
        exiger("VTDM quarantaine masque=true IEC=true restitution=0" in serie
               and 'resultat=Err("faute Ring 3")' in serie and "faute=#UD" in serie, "Pilote perdu")
    exiger(f"retrait=false cadres={15+retenus} " in serie, "Bilan de quarantaine")
    return dict(retenus=retenus, did=initial["did"])


def scenario(run, mesure):
    exiger(run.name in CAS, "Profil inconnu")
    if run.name == "irqinattendue":
        r = relire(run)
        hors_session(lire(run / "controle.json")["ovmf"]["tables_avant"],
                     (run / "qemu.log").read_bytes())
        return dict(profil=run.name, terminal=r["terminal"], trames=r["trames"], sha256=r["sha256"])
    from multidomaines import verifier
    verifier(run)
    o = lire(run / "controle.json")["ovmf"]
    fichiers = {n: (run / n).read_bytes() for n in (*TRACES, "controle.json", "entrees.json")}
    serie = fichiers["serie.log"].decode(errors="replace").splitlines()
    exiger(o["noyau"] == [x for x in serie if x.startswith(("VTDM", "PROC pid="))], "Série")
    vues = list(prefixes(o["ordre"], fichiers))
    resultat = (nominal(run.name, o, vues, fichiers, mesure) if run.name in NOMINAUX
                else panne(run.name, o, vues, fichiers))
    return dict(profil=run.name, terminal=o["noyau"][-1], trames=len(o["pair"]),
                lectures=[j["compteurs"]["donnees"]["rd_operations"] for j in o["jalons"]],
                sha256={k: empreinte(v) for k, v in fichiers.items()}, **resultat)


def campagne(root):
    p = lire(root / "provenance.json")
    r = lire(root / "retrait.json")
    exiger({"PK", "KEK", "db", "dbx"} <= r["bases"].keys(), "Bases protégées")
    mesure = p["revision"] not in (
        "d701c6531a770fd06748e7945de8dbda78908a02",
        "2dec6d854c6fa208ae1f2fef9913d12cfdf60545",
    )
    profils = tuple(p["profils"]) if mesure else CAS
    exiger(profils in (CAS, NOMINAUX), "Liste des profils")
    exiger(p["pilote"] == PILOTE and set(p["images"]) == set(profils), "Pilote et images")
    exiger(r["copie_supprimee"] and r["verrou_libere"] and not r["avant_ouverture"]
           and tuple(x["essai"] for x in r["controles"]) == profils, "Cycle du magasin")
    precedent = r["original"]
    noyaux = set()
    resultats = []
    for m in r["controles"]:
        run = root / m["essai"]
        d = lire(run / "controle.json")
        o = d["ovmf"]
        e = lire(run / "entrees.json")
        exiger(d["essai"] == run.name == d["profil"] and all(d[k] == e[k] for k in
               ("profil", "noyau", "image")) and e["image"] == p["images"][run.name], "Identité")
        exiger(o["confinement_ip"] is True and o["liaison_locale"] == "AF_UNIX sous verrou NovaOS",
               "Liaison locale")
        exiger(m["initialisations"] == o["apres"]["exceptions"], "Initialisations")
        exiger(m["bases_verifiees"] and m["avant"] == precedent == o["avant"]["fichier"]
               and m["apres"] == o["apres"]["fichier"]
               and o["avant"]["bases"] == o["apres"]["bases"] == r["bases"], "Chaîne de confiance")
        precedent = m["apres"]
        noyaux.add(d["noyau"])
        resultats.append(scenario(run, mesure))
    exiger(len(noyaux) == 1, "Noyaux différents")
    return dict(revision=p["revision"], elf=p["elf"], noyau=noyaux.pop(), pilote=PILOTE, cas=resultats)


if __name__ == "__main__":
    print(json.dumps(campagne(Path(sys.argv[1])), indent=2, sort_keys=True))
