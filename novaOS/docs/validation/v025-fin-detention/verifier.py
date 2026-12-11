# SPDX-License-Identifier: MIT
"""Relire les traces et les reçus hôtes. Aucun accès à une unité réelle."""
from pathlib import Path
import hashlib
import json
import re
import sys

OS = "0462ab34f8d3cf3ef20a582be66231035193da31"
NOYAU = "533c37957637728fee44bfb08afa91b86f1e2201"
DOSSIER = Path(__file__).resolve().parent


def h(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def attendus(alx, n):
    # Les préfixes des commandes QI sont imposés par la borne injectée.
    t = {}

    def ajouter(noms, issue, transfert, nb, rendu=0):
        qi = [48, 80, 112, 160, 208][:nb]
        for nom in noms.split():
            exiger(nom not in t, nom)
            t[nom] = (f"issue={issue} prises=1 ecrits=10 transfert={transfert} "
                      f"ranges={transfert} qi={qi} rendu={rendu} reserve={n-rendu} "
                      "voisin=ok double=refus")

    ajouter("Nominal DecisionPuisMort", "Rendu", 1, 5, n)
    ajouter("SansFin FermeAvant Mort", "Refus", 0, 2)
    ajouter("Conflit Rupture Mapping Identite Indisponible", "Conserve(Reprise)", 0, 2)
    ajouter("Inconnu Activite Ecart(Droit) Ecart(PretOmis) Ecart(PlanEtranger)",
            "Conserve(Retrait(Entree))", 0, 2)

    def ecarter(ecarts, phase, nb):
        ajouter(" ".join(f"Ecart({e})" for e in ecarts.split()),
                f"Conserve(Retrait({phase}))", 1, nb)

    ecarter("Cause ActiviteBme ArmePuisArrete TraficSolde PretRendu", "Entree", 2)
    if alx:
        ecarter("ImageAbsente ImageDivergente", "Entree", 2)
    ecarter("Pointeurs Fin(Drainage)", "Drainage", 2)
    ecarter("TraitementTardif PerteAuRetour Veto(Rendre)", "RetourPort", 5)
    ecarter("FermetureAuRetour Fin(Rendre)", "Rendre", 5)
    ecarter("SourcesOuvertes", "Sources", 5)
    ecarter("FeuilleFinale", "AvantRetour", 5)
    for i, phase in enumerate(("PurgeAvant", "PurgeApres", "DmaAvant"), 3):
        ajouter(f"Panne(Attente({i})) Panne(Relire({i}))", f"Conserve(Retrait({phase}))", 1, i)
    return t


def serie(texte):
    resultats = {}
    ancien = json.loads((DOSSIER.parent / "v025-detention-programmation/resultats.json").read_bytes())
    for isa, bloc in zip(("aarch64", "x86_64"), texte.split("x86_64 sans_retrait E0599"), strict=True):
        exiger(bloc.count("test result: ok. 43 passed; 0 failed; 0 ignored;") == 1, isa)
        for diagnostic in ("sans_fin E0277", "sans_persistant E0599", "sans_duree E0277",
                           "double_duree E0382", "alias_duree E0499", "double_port E0382",
                           "sceau E0405 E0603", "E0502"):
            exiger(bloc.count(isa + " " + diagnostic + "\n") == 1, diagnostic)
        exiger(bloc.count("OEM fin ") == 72, isa)
        familles = {}
        for flag, famille, n in (("false", "TGP", 263), ("true", "ALX", 264)):
            for nom, champ in (("detenu", "detention"), ("plan", "plans")):
                lignes = re.findall(r"OEM " + nom + " alx=" + flag + r" (\w+) (.+)$", bloc, re.M)
                ref = ancien["cas"][famille][champ]
                exiger(len(lignes) == len(ref) and dict(lignes) == ref, (isa, famille, champ))
            lignes = re.findall("OEM fin alx=" + flag + r" cas=(\S+) (.+)$", bloc, re.M)
            ref = attendus(flag == "true", n)
            exiger(len(lignes) == len(ref) and dict(lignes) == ref, (isa, famille, "fin"))
            familles[famille] = dict(lignes)
        resultats[isa] = familles
    exiger(resultats["aarch64"] == resultats["x86_64"], "accord")
    return resultats["aarch64"]


def lire(a):
    texte = (a / "reservations").read_text()
    cas = serie(texte)
    avant, apres = (json.loads((a / n).read_bytes()) for n in ("tech-avant.json", "recu.json"))
    exiger(avant["novaOS"] == "ddd85c890cac15b3358a59343728e9d5495f3c40"
           and avant["novaKernel"]["commit"] == "2d121dcda3b81e55fe573969e2e2aa922a904873", "base")
    exiger(apres["novaOS"] == OS and apres["novaKernel"]["commit"] == NOYAU, "révisions")
    exiger(avant.keys() == apres.keys() and len(avant) == 10, "assemblage")
    for k in avant.keys() - {"novaOS", "novaKernel"}:
        x, y = avant[k], apres[k]
        exiger(x.keys() == y.keys() and all(x[f] == y[f] for f in x.keys() - {"novaOS", "history"}), k)

    def verrous(nom):
        return {n: v for v, n in (l.split() for l in (a / nom).read_text().splitlines())}

    x, y = verrous("verrous-avant"), verrous("verrous-apres")
    cle = "components/novakernel.lock.json"
    exiger(len(x) == 9 and x.keys() == y.keys() and [k for k in x if x[k] != y[k]] == [cle], "delta")
    for d, e in ((x, avant), (y, apres)):
        exiger(d[cle] == e["novaKernel"]["lock_sha256"], "verrou")
    hotes = {}
    for isa in ("aarch64", "x86_64"):
        hotes[isa] = h(a / "hotes-exacts" / isa)
        exiger(re.findall("^" + isa + r" ([0-9a-f]{64})$", texte, re.M) == [hotes[isa]], isa)
        for fichier, nombre in ((f"vtd-{isa}.log", 51), (f"prise-{isa}", 1)):
            exiger(f"test result: ok. {nombre} passed; 0 failed;" in (a / fichier).read_text(), fichier)
    exiger((a / "host.log").read_text().count("55 passed; 0 failed; 2 ignored;") == 2, "ethernet")
    exiger((a / "dmar").read_text().count("declarations_privees ... ok") == 2, "DMAR")
    trajets = json.loads((a / "trajets.json").read_bytes())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[nom]
        exiger(not t["admission"] and len(t["trajets"]) == n
               and all(x["verdict"].startswith("refus") for x in t["trajets"]), nom)
    exiger("GM107" in trajets["ALX"]["exclusions"], "GM107")
    exiger("48 sélecteurs" in (a / "abi").read_text(), "ABI")
    exiger((a / "successeurs").read_text().rstrip().endswith("OK"), "successeurs")
    return dict(novaOS=OS, novaKernel=NOYAU, hotes=hotes, cas=cas, fichiers={n: h(a / n) for n in
                ("reservations", "recu.json", "tech-avant.json", "verrous-avant", "verrous-apres",
                 "abi", "trajets.json", "successeurs", "dmar", "host.log")})


if __name__ == "__main__":
    print(json.dumps(lire(Path(sys.argv[1])), indent=2, sort_keys=True))
