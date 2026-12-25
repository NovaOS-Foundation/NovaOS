# SPDX-License-Identifier: MIT
"""Relire après les lecteurs métier, sans ouvrir de copie de travail firmware."""
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import re

ICI = Path(__file__).resolve().parent
REV = "59a6b165937af3fbe66654ea8c1fc71240ab8a7d"
KERNEL = "0ba3c14ae30ef643833912215eaeffddab92cc09"


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def somme(p):
    exiger(p.is_file() and not p.is_symlink(), p.name)
    return sha(p.read_bytes())


def lire(p):
    return json.loads(p.read_bytes())


def voisins(racine, recu, rev):
    def objet(genre, ref):
        return subprocess.check_output(["git", "-C", racine, "cat-file", genre, ref]).hex()

    exiger(recu["novaOS"] == rev, rev)
    voisins = {}
    for nom, valeur in recu.items():
        if nom in ("novaOS", "novaKernel"):
            continue
        copie = dict(valeur)
        exiger(copie.pop("novaOS", rev) == rev, nom)
        if "history" in copie:
            h = copie.pop("history")
            exiger(set(h) == {"commit", "trees"} and h["commit"] == objet("commit", rev), nom)
            for path, data in h["trees"].items():
                exiger(objet("tree", rev + ":" + ("" if path == "." else path)) == data, nom)
        voisins[nom] = copie
    return voisins


def suite(a):
    recu = lire(a / "recu.json")
    exiger(len(recu) == 10 and recu["novaOS"] == REV and recu["novaKernel"]["commit"] == KERNEL
           and recu["novaDrivers"]["commit"] == "e166f119f2294446e3767ccb8ce14d7d8847be97"
           and recu["novaNet"]["commit"] == "2ec802c3eac30bafda509eaa32a383b2714567de", "reçu")
    racine = ICI.parents[3]
    avant = lire(a / "recu-avant.json")
    exiger(voisins(racine, avant, "1ebf865143f28fcb5220ac5c9b9c66aec8b54f9d") ==
           voisins(racine, recu, REV), "huit fournisseurs voisins")
    verrou = racine / "components/novakernel.lock.json"
    exiger(somme(verrou) == recu["novaKernel"]["lock_sha256"], "verrou")
    natif = lire(verrou)["files"]["novaOS/kernel/src/hardware/physical_dma/natif.rs"]["sha256"]
    hote = (a / "reservations").read_text()
    exiger(hote.splitlines()[0] == "natif.rs " + natif, "identité natif.rs")
    exiger(hote.count("natif::reservation_cas::") == 34, "cas privés")
    # Même multiensemble de bornes sur chaque ISA, même si les tests
    # élémentaires changent d'ordre. Aucune lecture des noms de cas seuls.
    from collections import Counter
    for cpu in ("aarch64", "x86_64"):
        marque = cpu + " sceau E0405 E0603"
        exiger(hote.splitlines().count(marque) == 1, cpu)
        bloc = hote.split(marque)[1].split("test result:")[0]
        relevés = [l.split("OEM ", 1)[1] for l in bloc.splitlines() if "OEM " in l]
        attendus = []
        for alx, n in (("false", 258), ("true", 259)):
            prefixe = f"alx={alx} "
            attendus.extend([prefixe + f"annulation={n + 5} depots=0"] * 2)
            def ajouter(panne, veto, issue, qi):
                attendus.append(prefixe + f"panne={panne} veto={veto} issue={issue} pages={n} qi={qi} rendu=0")
            ajouter("Aucune", "None", "Publie", [48, 80])
            ajouter("Aucune", "None", "Conserve(Avant)", [])
            for i, phase, qi in ((1, "Contextes", [48]), (2, "Route", [48, 80])):
                issue = f"Conserve({phase})"
                ajouter("Aucune", f"Some({phase})", issue, qi)
                for nom in ("Attente", "Relire", "Fermeture"):
                    ajouter(f"{nom}({i})", "None", issue, qi)
        exiger(Counter(relevés) == Counter(attendus), "publication " + cpu)
    for cpu in ("aarch64", "x86_64"):
        exiger(hote.splitlines().count(cpu + " E0502") == 1, cpu)
        for f, n in (("vtd-", 51), ("passif-", 32), ("prise-", 1)):
            path = a / (f + cpu + (".log" if f == "vtd-" else ""))
            exiger(f"test result: ok. {n} passed; 0 failed;" in path.read_text(), path.name)
    for f, msg in (("reservations", "31 passed; 0 failed; 0 ignored;"),
                   ("host.log", "55 passed; 0 failed; 2 ignored;"),
                   ("dmar", "1 passed; 0 failed;")):
        exiger((a / f).read_text().count(msg) == 2, f)
    exiger((a / "chaine").read_text().splitlines()[-1] == "OK", "successeurs")
    abi = (a / "abi").read_text()
    exiger("48 sélecteurs" in abi and abi.splitlines().count("OK") == 2, "registre")
    trajets = lire(a / "trajets.json")
    for famille, n in (("TGP", 40), ("ALX", 30)):
        p = trajets[famille]
        exiger(p["admission"] is False and len(p["trajets"]) == n
               and all(t["verdict"].startswith("refus") for t in p["trajets"]), famille)
    exiger("GM107" in trajets["ALX"]["exclusions"], "veto")
    return dict(NovaOS=REV, NovaKernel=KERNEL, natif=natif, verrou=somme(verrou),
                recu=somme(a / "recu.json"), controles={f: somme(a / f) for f in
                ("reservations", "abi", "chaine", "host.log", "dmar", "trajets.json",
                 "prise-aarch64", "prise-x86_64", "passif-aarch64", "passif-x86_64",
                 "vtd-aarch64.log", "vtd-x86_64.log")})


LECTEUR = "59a6b165937af3fbe66654ea8c1fc71240ab8a7d"


def invite(a, k, recu):
    p = a / "net4" / k
    arm = k == "arm"
    isa = "EL0" if arm else "Ring3"
    c = lire(p / "controle.json")
    e = c if arm else lire(p / "entrees.json")
    v = c if arm else c["ovmf"]
    exiger(e["revision"] == REV and e["recu" if arm else ".novacoreutils.json"] == recu, isa)
    cmd = v["commande"]
    exiger(cmd[cmd.index("-m") + 1] == "384", "mémoire")
    if arm:
        exiger(c["retrait"] and c["avant"] == c["apres"] and c["verrou"]["liberation"], isa)
    else:
        exiger(c["verrou_libere"], isa)
    fw = c["controle"] if arm else v
    bases = {"PK", "KEK", "db", "dbx"}
    if not arm:
        bases.update(("SecureBootEnable", "CustomMode"))
    exiger(fw["avant"]["bases"] == fw["apres"]["bases"] and
           set(fw["avant"]["bases"]) == bases, "bases")
    r = v["resultat"]
    exiger(r["prives"] == 10 and [x["generation"] for x in r["net4"]] == list(range(10, 20)), isa)
    exiger(all((x["tx"], x["rx"], x["niveau"]) == (410, 404, isa) for x in r["net4"]), isa)
    h = somme(p / "serie.log")
    for f, n in (("notifications", 20), ("pages-valides", 54)):
        t = lire(p / f)
        exiger(t["sha256"] == h and t["refus_hors_ligne"] == n, f)
    for f, n in (("contre-valides", 793), ("negatifs-valides", 30)):
        exiger((p / f).read_text().strip().endswith(f"{n} altérations refusées"), f)
    # isolation_q35.relire a contrôlé chaque processus, ordre, clef et origine.
    soldes = []
    for ligne in (p / "serie.log").read_text().splitlines():
        if ligne.startswith("TIT solde "):
            m = re.fullmatch(r"TIT solde g=(\d+) (?:pid=(\d+) sortie=(\d+) motif=(\w+)|garde=perdue) rendus=(\d+) retenus=(\d+)", ligne)
            exiger(m, "syntaxe solde")
            g, pid, sortie, motif, rendus, retenus = m.groups()
            g = int(g)
            n = 259 + g % 2
            exiger((int(rendus), int(retenus)) == ((n, 0) if g < 10 else (0, n)), "comptes")
            soldes.append(dict(g=g, profil="ALX" if g % 2 else "TGP", motif=motif or "perte",
                               pid=int(pid) if pid else None, sortie=int(sortie) if sortie else None,
                               rendus=int(rendus), retenus=int(retenus)))
    exiger([s["g"] for s in soldes] == [*range(2, 10), 20, 21], "générations")
    return dict(niveau=isa, serie=h, controle=somme(p / "controle.json"), soldes=soldes,
                noyau=e["kernel" if arm else "novaos"], acteur=e["acteur" if arm else "acteur.elf"],
                reseau=[(x["generation"], x["dialogue_sha256"]) for x in r["net4"]])


def bilan(a):
    s = suite(a)
    s["lecteur"] = LECTEUR
    repo = ICI.parents[3]
    test = "novaOS/tests/vtd_natif/tester_net4.py"
    exiger((repo / test).read_bytes() == subprocess.check_output(
        ["git", "-C", repo, "show", LECTEUR + ":" + test]), "lecteur NET4")
    exiger(somme(a / "net4/tech.json") == s["recu"], "assemblage NET4")
    s["invites"] = {k: invite(a, k, s["recu"]) for k in ("q35", "arm")}
    exiger(s["invites"]["arm"]["reseau"] == s["invites"]["q35"]["reseau"], "dialogue")
    for d, profils in (("net4/q35", ["isolation"]),
                       ("temoin82574/preuves", ["multi-reprise", "multi-neuf", "retard"])):
        t = lire(a / d / "retrait.json")
        exiger(t["copie_supprimee"] and t["verrou_libere"] and
               [x["essai"] for x in t["controles"]] == profils and
               all(x["bases_verifiees"] for x in t["controles"]), d)
    f = a / "temoin82574/resultats.json"
    r = lire(f)
    exiger(r["provenance"]["revision"] == REV and r["provenance"]["recu"] == s["recu"], "82574")
    l, n, t = r["cas"]
    exiger(l["communs"] == n["nouveaux"] == t["conserves"] == 8 and
           r["avis"]["retard"][0]["attente_purgee"] == 1, "témoins")
    s["82574"] = dict(rapport=somme(f), elf=r["provenance"]["elf"])
    s["produits"] = lire(a / "produits.json")
    return s


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
