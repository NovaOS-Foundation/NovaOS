# SPDX-License-Identifier: MIT
"""Relire les traces et les reçus hôtes. Aucun accès à une unité réelle."""
from pathlib import Path
import hashlib
import json
import re
import sys

OS = "c214cb984c0bcd4fb404ae962bc4a1f9e618ee8b"
NOYAU = "baefdd93792ba07eea714bb2304108d848779c3c"
DOSSIER = Path(__file__).resolve().parent


def h(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


DRIVERS = "08cd874e0e1d09a7bddf27edc492485c585638a8"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


def attendus(alx, n):
    # Journal par sens dans l'ordre dépôt, fin observée, solde.
    t = {}
    vide = [0] * 6
    plein = [1] * 6
    deux = [1, 0, 0, 1, 0, 0]
    tx = [1, 1, 1, 1, 0, 0]
    rx = [1, 0, 0, 1, 1, 1]

    def ajouter(noms, journal, indices=(0, 0), issue="Conserve(Reprise)", phase=None,
                nb=2, purges=0, armes=1, avis=0, partiel=None):
        for nom in noms.split():
            exiger(nom not in t, nom)
            prefixe = [48, 80, 112, 160, 208][:nb]
            fins = [2, 0] if nom == "MauvaisRang" else list(indices)
            rendu = n if issue == "Rendu" else 0
            transfert = int(bool(phase or rendu))
            verdict = f"Conserve(Retrait({phase}))" if phase else issue
            t[nom] = (f"issue={verdict} armements={armes} partiel={partiel or vide} "
                      f"journal={journal} avis={avis} fins={fins} indices={list(indices)} "
                      f"incarnation=1 did=1 index=6 pages={n} prises={transfert} ranges={transfert} "
                      f"purges={purges} qi={prefixe} rendu={rendu} reserve={n-rendu} voisin=ok double=refus")

    ajouter("AvantArmement", vide, issue="Refus", armes=0)
    ajouter("Rupture ActivationIncertaine FermetureEnCours AdresseTx", vide)
    ajouter("Revocation", [1, 0, 0, 0, 0, 0], issue="Refus")
    ajouter("LargeurRx", [1, 0, 0, 0, 0, 0])
    ajouter("MortEncours", deux, issue="Refus")
    ajouter("MortAvecCause", deux, (1, 0), issue="Refus")
    ajouter("AvisSansFin HorsCase DernierePage", deux)
    ajouter("RefusSansAvis ObservationAbsente MauvaisRang", deux, (1, 0))
    ajouter("RetourAltere", deux, (0, 1), avis=1)
    ajouter("TamponAltere", [1, 0, 0, 1, 1, 0], (0, 1), avis=1)
    ajouter("TxDu", rx, (0, 1), avis=1, partiel=rx)
    ajouter("RxDu", tx, (1, 0), avis=1, partiel=tx)

    def solder(noms, phase=None, nb=5, purges=2, issue="Conserve(Reprise)", premier=tx):
        ajouter(noms, plein, (1, 1), issue, phase, nb, purges, avis=2, partiel=premier)

    solder("TxPuisRx DecisionPuisMort", issue="Rendu")
    solder("RxPuisTx", issue="Rendu", premier=rx)
    solder("CauseTardive PerteAutorite", nb=2, purges=0)
    solder("FermetureAvantDecision", "Rendre")
    solder("Purge", "Iec", 3)
    solder("PerteRangement", "RetourPort")
    solder("Pointeurs", "Drainage", 2, 0)
    solder("ReposIncertain", "Arret(3)" if alx else "Arret(2)", 2, 0)
    for i, phase in enumerate(("PurgeAvant", "PurgeApres", "DmaAvant"), 3):
        solder(f"Attente({i}) Relecture({i})", phase, i, 1 if i == 3 else 2)
    return t


def serie(texte):
    resultats = {}
    ancien = json.loads((DOSSIER.parent / "v025-detention-programmation/resultats.json").read_bytes())
    fin = json.loads((DOSSIER.parent / "v025-fin-detention/resultats.json").read_bytes())
    for isa, bloc in zip(("aarch64", "x86_64"), texte.split("x86_64 sans_retrait E0599"), strict=True):
        exiger(bloc.count("test result: ok. 44 passed; 0 failed; 0 ignored;") == 1, isa)
        for diagnostic in ("sans_activite E0277", "sans_fin E0277", "sans_persistant E0599", "sans_duree E0277",
                           "double_duree E0382", "alias_duree E0499", "double_port E0382",
                           "sceau E0405 E0603", "E0502"):
            exiger(bloc.count(isa + " " + diagnostic + "\n") == 1, diagnostic)
        exiger(bloc.count("OEM fin ") == 72 and bloc.count("OEM actif ") == 70, isa)
        familles = {}
        for flag, famille, n in (("false", "TGP", 263), ("true", "ALX", 264)):
            for nom, champ in (("detenu", "detention"), ("plan", "plans")):
                lignes = re.findall(r"OEM " + nom + " alx=" + flag + r" (\w+) (.+)$", bloc, re.M)
                ref = ancien["cas"][famille][champ]
                exiger(len(lignes) == len(ref) and dict(lignes) == ref, (isa, famille, champ))
            lignes = re.findall("OEM fin alx=" + flag + r" cas=(\S+) (.+)$", bloc, re.M)
            ref = fin["cas"][famille]
            exiger(len(lignes) == len(ref) and dict(lignes) == ref, (isa, famille, "fin"))
            lignes = re.findall("OEM actif alx=" + flag + r" cas=(\S+) (.+)$", bloc, re.M)
            ref = attendus(flag == "true", n)
            exiger(len(lignes) == len(ref) and dict(lignes) == ref, (isa, famille, "actif"))
            familles[famille] = dict(lignes)
        resultats[isa] = familles
    exiger(resultats["aarch64"] == resultats["x86_64"], "accord")
    return resultats["aarch64"]


def versions(avant, apres):
    exiger(avant["novaOS"] == "0462ab34f8d3cf3ef20a582be66231035193da31"
           and avant["novaKernel"]["commit"] == "533c37957637728fee44bfb08afa91b86f1e2201", "base")
    exiger(apres["novaOS"] == OS and apres["novaKernel"]["commit"] == NOYAU, "révisions")
    exiger(avant.keys() == apres.keys() and len(avant) == 10, "assemblage")
    exiger(avant["novaDrivers"]["commit"] == "e166f119f2294446e3767ccb8ce14d7d8847be97"
           and apres["novaDrivers"]["commit"] == DRIVERS and apres["novaNet"]["commit"] == NET, "pilotes")
    for k in avant.keys() - {"novaOS", "novaKernel", "novaDrivers"}:
        x, y = avant[k], apres[k]
        if k == "novaNet":
            # Le reçu enregistre aussi les fournisseurs effectivement assemblés.
            for recu in (avant, apres):
                exiger(recu[k]["providers"] == {
                    nom: recu[nom[0].lower() + nom[1:]]["commit"]
                    for nom in ("NovaNet", "NovaDrivers", "NovaSDK")
                }, "fournisseurs NovaNet")
        autres = x.keys() - {"novaOS", "history"}
        if k == "novaNet":
            autres.remove("providers")
        exiger(x.keys() == y.keys() and all(x[f] == y[f] for f in autres), k)


def lire(a):
    texte = (a / "reservations").read_text()
    cas = serie(texte)
    avant, apres = (json.loads((a / n).read_bytes()) for n in ("tech-avant.json", "recu.json"))
    versions(avant, apres)

    def verrous(nom):
        return {n: v for v, n in (l.split() for l in (a / nom).read_text().splitlines())}

    x, y = verrous("verrous-avant"), verrous("verrous-apres")
    cle = "components/novakernel.lock.json"
    pilotes = "components/novadrivers.lock.json"
    exiger(len(x) == 9 and x.keys() == y.keys() and {k for k in x if x[k] != y[k]} == {cle, pilotes}, "delta")
    for d, e in ((x, avant), (y, apres)):
        exiger(d[pilotes] == e["novaDrivers"]["lock_sha256"], "pilotes")
        exiger(d[cle] == e["novaKernel"]["lock_sha256"], "verrou")
    hotes = {}
    for isa in ("aarch64", "x86_64"):
        hotes[isa] = h(a / "hotes-exacts" / isa)
        exiger(re.findall("^" + isa + r" ([0-9a-f]{64})$", texte, re.M) == [hotes[isa]], isa)
        for fichier, nombre in ((f"vtd-{isa}.log", 51), (f"prise-{isa}", 1)):
            exiger(f"test result: ok. {nombre} passed; 0 failed;" in (a / fichier).read_text(), fichier)
    # Les deux appels via RefMut<Bus> doivent compiler et être réellement parcourus.
    host = (a / "host.log").read_text()
    exiger(host.count("55 passed; 0 failed; 2 ignored;") == 2, "ethernet")
    for test in ("restitution_courte", "bilan_par_famille_et_reemploi"):
        exiger(host.count("test fin_bail::partage::" + test + " ... ok\n") == 2, test)
    exiger((a / "dmar").read_text().count("declarations_privees ... ok") == 2, "DMAR")
    trajets = json.loads((a / "trajets.json").read_bytes())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[nom]
        exiger(not t["admission"] and len(t["trajets"]) == n
               and all(x["verdict"].startswith("refus") for x in t["trajets"]), nom)
    exiger("GM107" in trajets["ALX"]["exclusions"], "GM107")
    exiger("48 sélecteurs" in (a / "abi").read_text(), "ABI")
    exiger((a / "successeurs").read_text().rstrip().endswith("OK"), "successeurs")
    return dict(novaOS=OS, novaKernel=NOYAU, novaDrivers=DRIVERS, novaNet=NET, hotes=hotes, cas=cas, fichiers={n: h(a / n) for n in
                ("reservations", "recu.json", "tech-avant.json", "verrous-avant", "verrous-apres",
                 "abi", "trajets.json", "successeurs", "dmar", "host.log")})


if __name__ == "__main__":
    print(json.dumps(lire(Path(sys.argv[1])), indent=2, sort_keys=True))
