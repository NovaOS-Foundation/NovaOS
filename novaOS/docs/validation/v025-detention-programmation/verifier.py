# SPDX-License-Identifier: MIT
"""Relire le bilan du dépôt hôte, sans appeler de pilote ni démarrer de VM."""
from pathlib import Path
import hashlib
import json
import re
import sys

OS = "ddd85c890cac15b3358a59343728e9d5495f3c40"
KERNEL = "2d121dcda3b81e55fe573969e2e2aa922a904873"


def empreinte(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def exiger(test, nom):
    if not test:
        raise ValueError(nom)


def plans(bloc, alx, n):
    # Attendus du contrat et des injections. Aucun calcul à partir des soldes lus.
    attendus = {}
    lectures = 18 if alx == "true" else 20
    def cas(noms, resultat, reprise="None", e=0, l=0, c=0):
        for nom in noms.split():
            attendus[nom] = (
                f"publication=ok programme={resultat} reprise={reprise} prises={int(e > 0)} "
                f"consultations={c} ecrits={e} lus={l} retenus={n} rendu=0 qi=[48, 80] voisin=ok"
            )
    cas("Nominal", "Programme", "Some(Maintenu)", 10, lectures, 4)
    cas("SansDroit AvantFermeture Sortie", "Refus")
    cas("Etranger DernierMot RuptureAvant ConflitFerme", "Conserve(Reprise)")
    cas("RupturePendant FermerPendant Sem", "Conserve(Programmation(Acces(4)))", e=1, l=1)
    cas("Feuille", "Conserve(Programmation(Acces(3)))", e=1)
    cas("RuptureRetour", "Conserve(Programmation(Retour))", e=10, l=lectures, c=1)
    cas("Retour", "Conserve(Route)", e=10, l=lectures, c=1)
    cas("RuptureApres PrisePerdue", "Programme", "Some(Conserve(Reprise))", 10, lectures, 1)
    cas("PortVide Occupe Etat Omission", "Programme", "Some(Conserve(Reprise))", 10, lectures, 2)
    cas("ApresFermeture", "Programme", "Some(Refus)", 10, lectures, 1)
    if alx == "true":
        cas("Source", "Conserve(Programmation(Plan))")
        cas("Image", "Conserve(Programmation(Acces(30)))", e=10, l=lectures)
    observations = re.findall(r"OEM plan alx="+alx+r" (\w+) (.+)$", bloc, re.M)
    exiger(len(observations) == len(attendus) and dict(observations) == attendus, "plan "+alx)
    return dict(observations)


def lire(a):
    texte = (a / "reservations").read_text()
    avant, apres = (json.loads((a / f).read_bytes()) for f in ("tech-avant.json", "recu.json"))
    exiger(avant["novaOS"] == "bdbe260888219a49b7abcd0253e05e34c3985df9"
           and avant["novaKernel"]["commit"] == "ab0d48c2ff556ef5ee64ac26bc9908c06abd9750", "base")
    exiger(apres["novaOS"] == OS and apres["novaKernel"]["commit"] == KERNEL, "assemblage")
    exiger(avant.keys() == apres.keys() and len(avant) == 10, "fournisseurs")
    for k in avant.keys() - {"novaOS", "novaKernel"}:
        x, y = avant[k], apres[k]
        exiger(x.keys() == y.keys() and
               all(x[f] == y[f] for f in x.keys() - {"novaOS", "history"}), k)
    def verrous(nom):
        return {n: h for h, n in (l.split() for l in (a / nom).read_text().splitlines())}
    x, y = verrous("verrous-avant"), verrous("verrous-apres")
    exiger(len(x) == 9 and x.keys() == y.keys() and
           [k for k in x if x[k] != y[k]] == ["components/novakernel.lock.json"], "delta")
    for d, e in ((x, avant), (y, apres)):
        exiger(d["components/novakernel.lock.json"] == e["novaKernel"]["lock_sha256"], "verrou")
    exiger(texte.count("test result: ok. 42 passed; 0 failed; 0 ignored;") == 2, "suites")
    visites = dict(DeuxReprises=5, FermetureAvant=None, AnnulationIncertaine=2,
                   OrigineAbsente=1, Partiel=1, RuptureReparee=5, FermetureIntercalee=4,
                   Sortie=4, Remplacement=4, Revocation=4, FermetureEnCours=5,
                   FermetureAuRetour=5, DernierePage=4, Route=4, Epoque=4, Identite=4,
                   Historique=0)
    bilan = {}
    for cpu, bloc in zip(("aarch64", "x86_64"), texte.split("x86_64 sans_retrait E0599"), strict=True):
        for statut in ("sans_persistant E0599", "sans_duree E0277", "double_duree E0382", "alias_duree E0499", "E0502"):
            exiger(bloc.count(cpu+" "+statut+"\n") == 1, statut)
        binaire, = re.findall("^"+cpu+r" ([0-9a-f]{64})$", bloc, re.M)
        exiger(empreinte(a / "hotes-exacts" / cpu) == binaire, cpu)
        lignes = re.findall(r"OEM detenu alx=(true|false) (\w+) (.+)$", bloc, re.M)
        exiger(len(lignes) == 2 * len(visites), cpu)
        familles = {}
        for alx, famille, n in (("false", "TGP", 263), ("true", "ALX", 264)):
            cas = {k: v for flag, k, v in lignes if flag == alx}
            exiger(cas.keys() == visites.keys(), famille)
            for k, valeur in visites.items():
                prefixe = f"avant=({n+10}, 0) apres="
                if k == "FermetureAvant":
                    attendu = f"(10, {n}) rendu={n} qi=[]"
                else:
                    qi = [] if k in ("AnnulationIncertaine", "OrigineAbsente") else (
                        [48] if k == "Partiel" else [48, 80])
                    attendu = (f"({n+10}, 0) visites={valeur} retenus={n} "
                               f"rendu=0 qi={qi} voisin=ok")
                exiger(cas[k] == prefixe+attendu, cpu+" "+famille+" "+k)
            familles[famille] = dict(detention=cas, plans=plans(bloc, alx, n))
        bilan[cpu] = dict(sha256=binaire, familles=familles)
    exiger(bilan["aarch64"]["familles"] == bilan["x86_64"]["familles"], "accord")
    trajets = json.loads((a / "trajets.json").read_bytes())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[nom]
        exiger(not t["admission"] and len(t["trajets"]) == n
               and all(x["verdict"].startswith("refus") for x in t["trajets"]), nom)
    exiger("GM107" in trajets["ALX"]["exclusions"], "GM107")
    exiger("48 sélecteurs" in (a / "abi").read_text(), "ABI")
    exiger((a / "successeurs").read_text().rstrip().endswith("OK"), "verrous")
    return dict(novaOS=OS, novaKernel=KERNEL, cas=bilan["aarch64"]["familles"],
                hotes={k: v["sha256"] for k, v in bilan.items()},
                fichiers={n: empreinte(a / n) for n in
                          ("recu.json", "reservations", "abi", "trajets.json", "successeurs",
                           "verrous-avant", "verrous-apres", "build-avant", "build-apres")})


if __name__ == "__main__":
    print(json.dumps(lire(Path(sys.argv[1])), indent=2, sort_keys=True))
