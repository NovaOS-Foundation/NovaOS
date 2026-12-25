# SPDX-License-Identifier: MIT
"""Relire la qualification du cycle immédiat. Aucun démarrage ni accès matériel."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
REV = "2ffa3c7c259c56e002196318246a1faad2431cd3"
KERNEL = "ecffd2ac6f36e5bd0c86c276f683efe614f26202"
BASE = "439764ca11c9a99b2c9cca3aee4e3515b5cef7df"
ANCIEN = ICI.parent / "v025-publication-oem" / "bilan.py"
spec = importlib.util.spec_from_file_location("publication", ANCIEN)
publication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publication)
lire, somme, exiger = publication.lire, publication.somme, publication.exiger


def attendus(alx, n):
    def ligne(issue, commandes, ecart="Aucun", panne="Aucune"):
        retour = n if issue == "Rendu" else 0
        return (f"alx={alx} ecart={ecart} panne={panne} issue={issue} qi={commandes} "
                f"rendu={retour} reserve={n-retour}")

    yield ligne("Rendu", 5)
    yield ligne("Conserve(Contextes)", 1, panne="Attente(1)")
    yield ligne("Conserve(Route)", 2, panne="Attente(2)")

    def refus(borne, ecart="Aucun", panne="Aucune"):
        return ligne(f"Conserve(Retrait({borne}))", bornes[borne], ecart, panne)

    bornes = dict(Entree=2, Revocation=2, Masque=2, Drainage=2, PurgeAvant=2,
                  Iec=3, PurgeApres=3, DmaAvant=4, DmaApres=5, Sources=5, Prets=5, Rendre=5)
    for borne in bornes:
        for cas in ("Veto", "Fin"):
            yield refus(borne, f"{cas}({borne})")
    for e in ("Origine", "Garde", "Agents", "Droit", "Inconnu", "ArmePuisArrete",
              "TraficSolde", "PretRendu"):
        yield refus("Entree", e)
    for e in ("DetteTx", "DetteRx"):
        yield refus("Prets", e)
    yield refus("PurgeApres", "Incident")
    yield refus("Rendre", "Contradiction")
    for i, b in enumerate(("Revocation", "Masque", "Drainage", "PurgeAvant", "PurgeApres",
                           "Sources", "Sources", "Sources", "Prets", "Rendre", "Rendre")):
        yield refus(b, f"Manque({i})")
    for i, b in enumerate(("Iec", "DmaAvant", "DmaApres"), 3):
        for panne in ("Attente", "Relire", "Fermeture"):
            yield refus(b, panne=f"{panne}({i})")


def verifier(lignes):
    cas = []
    epoques = []
    for alx, n in (("false", 263), ("true", 264)):
        cas.extend(attendus(alx, n))
        epoques.append(f"alx={alx} ancienne=1 courante=2 refus=1 rendu={n} qi=5")
    for cle, valeurs in (("CYCLE ", cas), ("EPOQUE ", epoques)):
        mesure = [l.split(cle, 1)[1] for l in lignes if cle in l]
        exiger(Counter(mesure) == Counter(valeurs), cle)
    return dict(cycles=len(cas), anciennes=len(epoques),
                observations=hashlib.sha256("\n".join(sorted(cas + epoques)).encode()).hexdigest())


def relire(hote):
    exiger(hote.count("natif::reservation_cas::") == 44, "cas privés")
    exiger(hote.count("CYCLE ") == 236 and hote.count("EPOQUE ") == 4, "population")
    bilan = {}
    for cpu in ("aarch64", "x86_64"):
        marque = cpu + " sceau E0405 E0603"
        exiger(hote.splitlines().count(marque) == 1, cpu)
        bloc, statut = hote.split(marque)[1].split("test result:", 1)
        exiger(statut.startswith(" ok. 36 passed; 0 failed; 0 ignored;"), cpu)
        exiger(bloc.splitlines().count(cpu + " E0502") == 1, cpu)
        bilan[cpu] = verifier(bloc.splitlines())
        for a, b in (("issue=Rendu qi=5", "issue=Rendu qi=4"), ("reserve=263", "reserve=0"),
                     ("ancienne=1", "ancienne=2"), ("rendu=264", "rendu=263")):
            try:
                verifier(bloc.replace(a, b, 1).splitlines())
            except ValueError:
                continue
            raise ValueError(f"mutation admise ou inopérante {a}")
    return bilan


def portee(root, hote):
    """Séparer les entrées historiques inchangées de la transition OEM."""
    base = "0ba3c14ae30ef643833912215eaeffddab92cc09"
    natif = "novaOS/kernel/src/hardware/physical_dma/natif.rs"
    ipc = "novaOS/kernel/src/sched/process/ipc/mod.rs"

    def git(*args):
        return subprocess.check_output(["git", "-C", root.parent / "NovaKernel", *args])

    delta = git("diff", "--no-renames", "--name-only", base, KERNEL).decode().splitlines()
    exiger(sorted(delta) == sorted([natif, ipc]), "delta fournisseur")
    mesures = {}
    for nom, debut, fin in (
        (natif, "pub(crate) use reservation::", "/// Retrait d'une seule feuille"),
        (ipc, "    pub(super) use crate::hardware::physical_dma::natif::",
         "    // Appelé par le superviseur en contexte de thread"),
    ):
        def invariant(rev):
            s = git("show", rev + ":" + nom).decode()
            exiger(s.count(debut) == s.count(fin) == 1, nom)
            return s[:s.index(debut)].encode(), s[s.index(fin):].encode()
        morceaux = invariant(KERNEL)
        exiger(morceaux == invariant(base), "hors raccord " + nom)
        mesures[nom] = [hashlib.sha256(m).hexdigest() for m in morceaux]
    s = git("show", KERNEL + ":" + ipc).decode()
    i = s.index("pub(super) mod depot_prive {")
    h = hashlib.sha256(s[i:s.index("\n}", i)+2].encode()).hexdigest()
    exiger(hote.splitlines()[1] == "depot_prive " + h, "dépôt compilé")
    return dict(depot=h, hors_raccord=mesures)


def bilan(a):
    recu, avant = lire(a / "recu.json"), lire(a / "recu-avant.json")
    root = ICI.parents[3]
    exiger(len(recu) == 10 and recu["novaKernel"]["commit"] == KERNEL, "révisions")
    exiger(publication.voisins(root, avant, BASE) == publication.voisins(root, recu, REV), "voisins")
    verrou = root / "components/novakernel.lock.json"
    exiger(somme(verrou) == recu["novaKernel"]["lock_sha256"], "verrou")
    natif = lire(verrou)["files"]["novaOS/kernel/src/hardware/physical_dma/natif.rs"]["sha256"]
    hote = (a / "reservations").read_text()
    exiger(hote.splitlines()[0] == "natif.rs " + natif, "identité natif.rs")
    exiger(subprocess.check_output(["git", "-C", root, "show", BASE + ":" +
                                    str(ANCIEN.relative_to(root))]) == ANCIEN.read_bytes(), "lecteur")
    cycles = relire(hote)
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
    return dict(NovaOS=REV, NovaKernel=KERNEL, natif=natif, verrou=somme(verrou), cycles=cycles, portee=portee(root, hote),
                recu=somme(a / "recu.json"), produits=lire(a / "produits.json"),
                controles={f: somme(a / f) for f in
                ("reservations", "abi", "chaine", "host.log", "dmar", "trajets.json",
                 "prise-aarch64", "prise-x86_64", "passif-aarch64", "passif-x86_64",
                 "vtd-aarch64.log", "vtd-x86_64.log")})


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
