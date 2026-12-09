# SPDX-License-Identifier: MIT
"""Rapprocher les jalons observés, sans fabriquer de retour depuis le verdict terminal."""
import json
from pathlib import Path
import re
import sys

from mesure_foundation import empreinte, exiger
from observer_retrait import CAS, NOMINAUX, PILOTE, POINTS, TRACES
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


def interruptions(trace):
    return [l for l in trace.splitlines() if l.startswith(b"vtd_ir_remap_msi ")
            and l.endswith(b"data 0x4056)")]


def nominal(mode, o, vues, fichiers):
    sequence = [2, 3, "appel", 4, "retour", "rappel", "refus", 5]
    ordre = o["ordre"]
    exiger([e["etape"] for e in ordre] == [1] + sequence * 2 + [6], "Ordre des deux cycles")
    frames = trames(fichiers["ethernet.pcap"])
    tours = []
    total_irq = 0
    for i in range(2):
        j = 1 + 8*i
        admission, _, appel, coupe, retour, rappel, refus, sorti = vues[j:j+8]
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
        msix = re.findall(r"^VTDM MSI-X cause=[0-9a-f]+ IRQ=(\d+) IMS=0 PBA=0$", travail, re.M)
        exiger(notifications > 0 and (notifications == 4 and msix == ["2", "4"]
                                    if mode == "multi-msix" else not msix), "IRQ invitée")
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
        source = 0xfee00010 | ir["index"] << 5
        attendu = f"vtd_ir_remap_msi (addr {source:#x}, data 0x0) -> (addr 0xfee00000, data 0x4056)".encode()
        exiger(len(interruptions(admission["qemu.log"])) == total_irq, "IRQ intercycle")
        bloc = interruptions(appel["qemu.log"])[total_irq:]
        exiger(len(bloc) == notifications and all(l == attendu for l in bloc), "IRQ non attribuée")
        total_irq += len(bloc)
        exiger(len(interruptions(sorti["qemu.log"])) == total_irq, "IRQ pendant le retrait")
        tours.append(dict(incarnation=int(inc), epoque=int(epoch), pid=int(pid),
                          did=avant["domaines"]["56"]["did"], index_irq=ir["index"],
                          irq_invite=notifications, remappages=len(bloc),
                          wait_avant=avant["wait"], wait_apres=apres["wait"],
                          retour=ordre[j+4]["rax"], rappel=ordre[j+6]["rax"],
                          cadres_rendus=len(o["reemplois"][i]["marques"]),
                          trames=[empreinte(x) for x in frames[2*i:2*i+2]]))
    exiger(tours[0]["pid"] != tours[1]["pid"] and tours[0]["did"] != tours[1]["did"],
           "Absence de nouveau pilote ou domaine")
    exiger(re.findall(r"^VTDM port pid=(\d+) op=4 resultat=.*$", "\n".join(o["noyau"]), re.M)
           == [str(t["pid"]) for t in tours], "Nombre de fermetures traitées")
    exiger(len(interruptions(fichiers["qemu.log"])) == total_irq, "IRQ après sortie")
    return dict(cycles=tours)


def panne(mode, o, vues):
    faute = mode == "multi-faute"
    exiger([e["etape"] for e in o["ordre"]] == ([1, 7, 8, 9] if faute else [1, 2, 3, 8, 9]),
           "Ordre de quarantaine")
    j = o["jalons"]
    initial = j[1]["tables"]["domaines"]["56"]
    retenus = len(initial["arbre"] + initial["cadres"])
    exiger(retenus == (6 if faute else 8) and not o.get("reemplois")
           and all(x["tables"]["domaines"]["56"] == initial for x in j[1:])
           and all("56" not in x["tables"]["routes"] for x in j[-2:]), "Cadres ou route de quarantaine")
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


def scenario(run):
    exiger(run.name in CAS, "Profil inconnu")
    if run.name == "irqinattendue":
        r = relire(run)
        return dict(profil=run.name, terminal=r["terminal"], trames=r["trames"], sha256=r["sha256"])
    from multidomaines import verifier
    verifier(run)
    o = lire(run / "controle.json")["ovmf"]
    fichiers = {n: (run / n).read_bytes() for n in (*TRACES, "controle.json", "entrees.json")}
    serie = fichiers["serie.log"].decode(errors="replace").splitlines()
    exiger(o["noyau"] == [x for x in serie if x.startswith(("VTDM", "PROC pid="))], "Série")
    vues = list(prefixes(o["ordre"], fichiers))
    resultat = (nominal(run.name, o, vues, fichiers) if run.name in NOMINAUX
                else panne(run.name, o, vues))
    return dict(profil=run.name, terminal=o["noyau"][-1], trames=len(o["pair"]),
                lectures=[j["compteurs"]["donnees"]["rd_operations"] for j in o["jalons"]],
                sha256={k: empreinte(v) for k, v in fichiers.items()}, **resultat)


def campagne(root):
    p = lire(root / "provenance.json")
    r = lire(root / "retrait.json")
    exiger({"PK", "KEK", "db", "dbx"} <= r["bases"].keys(), "Bases protégées")
    exiger(p["pilote"] == PILOTE and set(p["images"]) == set(CAS), "Pilote et images")
    exiger(r["copie_supprimee"] and r["verrou_libere"] and not r["avant_ouverture"]
           and tuple(x["essai"] for x in r["controles"]) == CAS, "Cycle du magasin")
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
        resultats.append(scenario(run))
    exiger(len(noyaux) == 1, "Noyaux différents")
    return dict(revision=p["revision"], elf=p["elf"], noyau=noyaux.pop(), pilote=PILOTE, cas=resultats)


if __name__ == "__main__":
    print(json.dumps(campagne(Path(sys.argv[1])), indent=2, sort_keys=True))
