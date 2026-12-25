# SPDX-License-Identifier: MIT
"""Relire les décisions du banc de programmation sans accès au matériel."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
REV = "71ef01bc2332e98efe9422043973636f9819fe10"
KERNEL = "a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3"
BASE = "75660c0872477d5db949e64617e9b04d4b05af7f"
ANCIEN = ICI.parent / "v025-retrait-non-arme" / "bilan.py"
spec = importlib.util.spec_from_file_location("retrait", ANCIEN)
retrait = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retrait)
publication = retrait.publication
lire, somme, exiger = retrait.lire, retrait.somme, retrait.exiger


def attendus(alx):
    n = 9 if alx else 10
    yield "Aucune", 10, 2*n
    for motif in ("Epoque Autre DernierMot BaseAnneau Largeur DerniereBase DroitFinal "
                  "TitrePrise Page Bme Moteur Agents Heritage Initialisation").split():
        yield motif, 0, 0
    yield "FeuilleModifiee", 1, 0
    yield "FermeturePage", 1, 1
    yield "Sem", 1, 1
    yield "Relecture", 5, 5
    yield "AncienMot", n, n+1
    if alx:
        yield "SansSource", 0, 0
        yield "SourcePerdue", 9, 18
        yield "SansImage", 10, 18
        yield "Image", 10, 18
    for defaut in ("Veto", "Fin"):
        for borne in ("Plan", "Prise", "Detention", "Fin", "Retour"):
            fin = borne in ("Fin", "Retour")
            yield f"{defaut}({borne})", 10 if fin else 0, 2*n if fin else 0
        # Avant le premier accès, alternance écriture/lecture, seconde
        # lecture intégrale, puis impulsion et observation distincte ALX.
        operations = ["-"] + list("EL"*n) + ["L"]*n + (["E", "I"] if alx else [])
        for i in range(len(operations)+1):
            avant = operations[:i]
            yield f"{defaut}(Acces({i+1}))", avant.count("E"), avant.count("L")


def verifier(lignes):
    cas = []
    for alx in (False, True):
        for motif, depots, lectures in attendus(alx):
            cas.append(f"alx={str(alx).lower()} cas={motif} ecrits={depots} lus={lectures} "
                       f"reserve={264 if alx else 263} rendu=0 qi=2 voisin=1")
    mesures = [s.split("PROG ", 1)[1] for s in lignes if "PROG " in s]
    exiger(len(cas) == 190 and Counter(mesures) == Counter(cas), "programmation")
    return dict(tgp=94, alx=96, nominaux=2, conservations_sur_refus=188,
                empreinte=hashlib.sha256("\n".join(sorted(mesures)).encode()).hexdigest())


def relire(hote):
    exiger(hote.count("natif::reservation_cas::") == 48, "cas privés")
    exiger(hote.count("PROG ") == 380 and hote.count("CYCLE ") == 236 and
           hote.count("EPOQUE ") == 4, "population")
    bilan = {}
    for cpu in ("aarch64", "x86_64"):
        marque = cpu + " sceau E0405 E0603"
        for m in (marque, cpu + " publication seule E0599", cpu + " E0502"):
            exiger(hote.splitlines().count(m) == 1, m)
        bloc, statut = hote.split(marque)[1].split("test result:", 1)
        exiger(statut.startswith(" ok. 38 passed; 0 failed; 0 ignored;"), cpu)
        bilan[cpu] = dict(programmation=verifier(bloc.splitlines()),
                          retrait=retrait.verifier(bloc.splitlines()))
        for a, b in (("FeuilleModifiee ecrits=1", "FeuilleModifiee ecrits=2"),
                     ("SourcePerdue ecrits=9", "SourcePerdue ecrits=10"),
                     ("reserve=264 rendu=0 qi=2 voisin=1", "reserve=264 rendu=1 qi=2 voisin=1"),
                     ("Aucune ecrits=10 lus=20", "Aucune ecrits=10 lus=19"),
                     ("qi=2 voisin=1", "qi=2 voisin=0")):
            try:
                verifier(bloc.replace(a, b, 1).splitlines())
            except ValueError:
                continue
            raise ValueError(f"mutation admise ou inopérante {a}")
    return bilan


def portee(root, hote):
    """Séparer les entrées historiques inchangées de la transition OEM."""
    base = "ecffd2ac6f36e5bd0c86c276f683efe614f26202"
    natif = "novaOS/kernel/src/hardware/physical_dma/natif.rs"
    ipc = "novaOS/kernel/src/sched/process/ipc/mod.rs"

    def git(*args):
        return subprocess.check_output(["git", "-C", root.parent / "NovaKernel", *args])

    delta = git("diff", "--no-renames", "--name-only", base, KERNEL).decode().splitlines()
    port = natif.replace("natif.rs", "port_oem.rs")
    suivi = natif.replace("natif.rs", "suivi_irq.rs")
    exiger(sorted(delta) == sorted([natif, ipc, port, suivi]), "delta fournisseur")
    avant = git("show", base + ":" + suivi)
    exiger(avant.replace(b"        fn prescription(mac:", b"        pub(crate) fn prescription(mac:")
           == git("show", KERNEL + ":" + suivi), "programmateur inchangé")
    avant, apres = (git("show", rev + ":" + port) for rev in (base, KERNEL))
    debut = apres.index(b"    // Le titre de prise et les vues actives")
    fin = apres.index(b"    // M" + "ême transition pour le domaine".encode())
    exiger((apres[:debut] + apres[fin:]).replace(b"pub(super) fn prendre_sous_garde(",
            b"fn prendre_sous_garde(") == avant, "port historique")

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
    return dict(depot=h, hors_raccord=mesures, suivi=hashlib.sha256(git("show", KERNEL + ":" + suivi)).hexdigest(),
                port=hashlib.sha256(apres).hexdigest())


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
                pilote={f: hashlib.sha256(subprocess.check_output(
                    ["git", "-C", root.parent / "NovaDrivers", "show",
                     recu["novaDrivers"]["commit"] + ":novaOS/user/ethernet-pci/" + f])).hexdigest()
                        for f in ("port.rs", "registres.rs", "lecture_bornee.rs")},
                controles={f: somme(a / f) for f in
                ("reservations", "abi", "chaine", "host.log", "dmar", "trajets.json",
                 "prise-aarch64", "prise-x86_64", "passif-aarch64", "passif-x86_64",
                 "vtd-aarch64.log", "vtd-x86_64.log")})


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
