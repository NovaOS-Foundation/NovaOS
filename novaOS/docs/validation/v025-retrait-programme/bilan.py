# SPDX-License-Identifier: MIT
"""Relire indépendamment chaque ligne de solde et les deux chemins antérieurs."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
BASE = "fe476f1cccd750fce596a0189ff0181ee98112b8"
REV = "da99d7621338da503b9499a040ac71e704ca00d0"
AVANT = "a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3"
KERNEL = "94768b06a992f1ad3d3f16d9659a90aa1d41c20b"
spec = importlib.util.spec_from_file_location("prog", ICI.parent / "v025-programmation-oem/bilan.py")
prog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prog)
exiger, somme, lire = prog.exiger, prog.somme, prog.lire


def scenarios(alx):
    n = 4 if alx else 3
    for motif in "TitreAncien TitulaireEtranger PlanEtranger FileEtrangere PretOmis".split():
        yield motif, "Plan", 0, 2
    for motif in "Origine Garde Droit Agents Inconnu ArmePuisArrete ActiviteBme TraficSolde PretRendu Cause".split():
        yield motif, "Entree", 0, 2
    if alx:
        for motif in ("ImageAbsente", "ImageDivergente"):
            yield motif, "Entree", 0, 2
    yield "PortPerdu", "Arret(0)", 0, 2
    yield "Pointeurs", "Drainage", n, 2
    yield "Incident", "PurgeApres", n, 3
    for motif in "SourcesOuvertes Contradiction DetteTx DetteRx".split():
        yield motif, "Sources", n, 5
    yield "FeuilleFinale", "AvantRetour", n, 5
    yield "FermetureAuRetour", "Rendre", n, 5
    for motif in ("PerteAuRetour", "TraitementTardif"):
        yield motif, "RetourPort", n, 5
    for genre in ("Veto", "Fin"):
        for borne in ("Entree", "Revocation", "Masque"):
            yield f"{genre}({borne})", borne, 0, 2
        for i in range(n):
            yield f"{genre}(Arret({i}))", f"Arret({i})", i, 2
        for qi, liste in enumerate(("Repos Drainage PurgeAvant", "Iec PurgeApres", "DmaAvant",
                                    "DmaApres Sources Prets AvantRetour RetourPort Rendre"), 2):
            for borne in liste.split():
                # Le veto du fournisseur précède la dernière borne du dépôt.
                derniere = "RetourPort" if (genre, borne) == ("Veto", "Rendre") else borne
                yield f"{genre}({borne})", derniere, n, qi
    for i, borne in enumerate(("Entree Revocation Repos Drainage Iec DmaApres DmaApres "
                               "Sources Sources Sources AvantRetour").split()):
        yield f"Manque({i})", borne, 0 if i < 2 else n, 2 if i < 4 else 3 if i == 4 else 5
    for i in range(n):
        yield f"Manque({11+i})", f"Arret({i})", i+1, 2


def attendus(alx):
    pages, n = (259, 4) if alx else (258, 3)
    famille = str(alx).lower()
    yield (f"RENDU alx={famille} epoque=2 did=1 index=6 vecteur=86 pages={pages} tables=5 "
           f"bornes={15+n} rappels=11 qi=[48, 80, 112, 160, 208] prets_port=1 restants=0 voisin=1")

    def ligne(motif, borne, ordres, qi, panne="Aucune"):
        total = pages + 5
        rendu = total if borne is None else 0
        sw = 0 if (alx or borne in (None, "Plan", "RetourPort", "Rendre")
                   or motif in ("PortPerdu", "Manque(10)")) else 32
        etape = "Programmation(Plan)" if borne == "Plan" else f"Retrait({borne})"
        issue = "Rendu" if rendu else f"Conserve({etape})"
        return (f"SORTIE alx={famille} ecart={motif} panne={panne} issue={issue} "
                f"ecrits={0 if borne == 'Plan' else 10} ordres={ordres} sw={sw} qi={qi} "
                f"rendu={rendu} reserve={total-rendu} voisin=1")

    yield ligne("Aucun", None, n, 5)
    for scenario in scenarios(alx):
        yield ligne(*scenario)
    for i, (avant, apres) in enumerate((("PurgeAvant", "Iec"), ("PurgeApres", "DmaAvant"),
                                         ("DmaAvant", "DmaApres")), 3):
        for panne in ("Attente", "Relire", "Fermeture"):
            yield ligne("Aucun", apres if panne == "Fermeture" else avant, n, i, f"{panne}({i})")


def verifier(bloc):
    lignes = [m + l.split(m, 1)[1] for l in bloc.splitlines()
              for m in ("SORTIE ", "RENDU ") if m in l]
    attendu = Counter([*attendus(False), *attendus(True)])
    obtenu = Counter(lignes)
    if attendu != obtenu:
        raise ValueError((list((attendu-obtenu).keys())[:2], list((obtenu-attendu).keys())[:2]))
    return {f: {"rendus": 1, "conservations": len(list(attendus(x))) - 2,
                "nominal": next(attendus(x))} for x, f in ((False, "TGP"), (True, "ALX"))}


def relire(hote):
    resultat = {}
    for cpu in ("aarch64", "x86_64"):
        marque = cpu + " sceau E0405 E0603"
        for m in ("sceau E0405 E0603", "publication seule E0599", "E0502",
                  "sans_retrait E0599", "double_port E0382"):
            exiger(hote.splitlines().count(cpu + " " + m) == 1, m)
        bloc, statut = hote.split(marque)[1].split("test result:", 1)
        exiger(statut.startswith(" ok. 40 passed; 0 failed; 0 ignored;"), cpu)
        resultat[cpu] = dict(programmation=prog.verifier(bloc.splitlines()),
                             immediat=prog.retrait.verifier(bloc.splitlines()),
                             programme=verifier(bloc))
        sorties = "\n".join(l for l in bloc.splitlines() if "SORTIE " in l or "RENDU " in l)
        for x, y in (("RENDU alx=true", "OMIS alx=true"), ("qi=5 rendu=263", "qi=4 rendu=263"),
                     ("sw=32 qi=2 rendu=0", "sw=0 qi=2 rendu=0"),
                     ("reserve=264 voisin=1", "reserve=0 voisin=1"),
                     ("prets_port=1", "prets_port=2"), ("restants=0 voisin=1", "restants=0 voisin=0"),
                     ("ecart=Inconnu ", "ecart=Garde ")):
            try:
                verifier(sorties.replace(x, y, 1))
            except ValueError:
                continue
            raise ValueError("mutation admise ou inopérante " + x)
    return resultat


def sources(root, hote):
    def git(*args):
        return subprocess.check_output(["git", "-C", root.parent / "NovaKernel", *args])

    rep = "novaOS/kernel/src/hardware/physical_dma/"
    bornes = {"natif.rs": ("pub(crate) use reservation::", "/// Retrait d'une seule feuille"),
              "port_oem.rs": ("pub(crate) mod retrait {", "#[cfg(test)]\nmod tests {")}
    exiger(git("diff", "--name-only", AVANT, KERNEL).decode().splitlines() ==
           [rep + f for f in bornes], "delta noyau")
    for fichier, (debut, fin) in bornes.items():
        def bord(rev):
            s = git("show", rev + ":" + rep + fichier).decode()
            exiger(s.count(debut) == s.count(fin) == 1, fichier)
            return s[:s.index(debut)], s[s.index(fin):]
        exiger(bord(AVANT) == bord(KERNEL), fichier)
    s = git("show", KERNEL + ":novaOS/kernel/src/sched/process/ipc/mod.rs").decode()
    i = s.index("pub(super) mod depot_prive {")
    h = hashlib.sha256(s[i:s.index("\n}", i)+2].encode()).hexdigest()
    exiger(hote.splitlines()[1] == "depot_prive " + h, "dépôt compilé")
    return h


def bilan(a):
    root = ICI.parents[3]
    avant, recu = (lire(a / f) for f in ("recu-avant.json", "recu.json"))
    exiger(len(recu) == 10 and avant["novaKernel"]["commit"] == AVANT
           and recu["novaKernel"]["commit"] == KERNEL, "révisions")
    voisins = prog.publication.voisins
    exiger(voisins(root, avant, BASE) == voisins(root, recu, REV), "voisins")
    verrou = root / "components/novakernel.lock.json"
    exiger(somme(verrou) == recu["novaKernel"]["lock_sha256"], "verrou")
    hote = (a / "reservations").read_text()
    natif = lire(verrou)["files"]["novaOS/kernel/src/hardware/physical_dma/natif.rs"]["sha256"]
    exiger(hote.splitlines()[0] == "natif.rs " + natif, "identité natif.rs")
    cycles = relire(hote)
    depot = sources(root, hote)
    produits, segments = lire(a / "produits.json"), lire(a / "segments.json")
    precedent = lire(ICI.parent / "v025-reception-elf/segments.json")
    exiger(len(produits) == 6 and produits.keys() == segments.keys() == precedent.keys(), "ELF")
    for nom, x in produits.items():
        ref = precedent[nom]["apres"]
        exiger((ref["sha256"], ref["sha_produit"]) == (x["temoin"], x["sha_temoin"]), nom)
        f = a / "candidatBuild" / nom
        g = f if f.suffix == ".elf" else f.with_suffix(".stripped")
        exiger((somme(f), somme(g)) == (x["candidat"], x["sha_candidat"]), nom)
        for cle, cote in (("avant", "temoin"), ("apres", "candidat")):
            s = segments[nom][cle]
            exiger((s["sha256"], s["sha_produit"]) == (x[cote], x["sha_"+cote]), nom)
    for cpu in ("aarch64", "x86_64"):
        for f, n in (("vtd-", 51), ("passif-", 32), ("prise-", 1)):
            path = a / (f + cpu + (".log" if f == "vtd-" else ""))
            exiger(f"test result: ok. {n} passed; 0 failed;" in path.read_text(), path.name)
    for f, msg in (("host.log", "55 passed; 0 failed; 2 ignored;"), ("dmar", "1 passed; 0 failed;")):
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
    return dict(NovaOS=REV, NovaKernel=KERNEL, natif=natif, verrou=somme(verrou), cycles=cycles,
                depot=depot, recu=somme(a / "recu.json"), produits=produits, segments=somme(a / "segments.json"),
                controles={f: somme(a / f) for f in
                ("reservations", "abi", "chaine", "host.log", "dmar", "trajets.json",
                 "prise-aarch64", "prise-x86_64", "passif-aarch64", "passif-x86_64",
                 "vtd-aarch64.log", "vtd-x86_64.log")})


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
