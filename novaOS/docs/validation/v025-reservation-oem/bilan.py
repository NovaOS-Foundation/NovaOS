# SPDX-License-Identifier: MIT
"""Relire après les lecteurs métier, sans ouvrir de copie de travail firmware."""
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tarfile

ICI = Path(__file__).resolve().parent
REV = "a9cbdce8908c38ea248e7874cb162c9166383725"
KERNEL = "4899b67aaf4d8aebdb90a8504d49dcb56fc392b1"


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
    exiger(voisins(racine, avant, "017c5e21fd26ed4a7d451a260e7900ec71805bc0") ==
           voisins(racine, recu, REV), "huit fournisseurs voisins")
    verrou = racine / "components/novakernel.lock.json"
    exiger(somme(verrou) == recu["novaKernel"]["lock_sha256"], "verrou")
    natif = lire(verrou)["files"]["novaOS/kernel/src/hardware/physical_dma/natif.rs"]["sha256"]
    hote = (a / "reservations").read_text()
    exiger(hote.splitlines()[0] == "natif.rs " + natif, "identité natif.rs")
    exiger(hote.count("natif::reservation_cas::") == 18, "cas privés")
    for cpu in ("aarch64", "x86_64"):
        exiger(hote.splitlines().count(cpu + " E0502") == 1, cpu)
        for f, n in (("vtd-", 51), ("passif-", 32), ("prise-", 1)):
            path = a / (f + cpu + (".log" if f == "vtd-" else ""))
            exiger(f"test result: ok. {n} passed; 0 failed;" in path.read_text(), path.name)
    for f, msg in (("reservations", "23 passed; 0 failed; 0 ignored;"),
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


def groupes(a, sortie):
    q = a / "q35"
    archive = ICI.parent / "diagnostic-uefi-5m/supports.tar.gz"
    with tarfile.open(archive, "r:gz") as source:
        original = sha(source.extractfile("inactif.fd").read())
    firmware = somme(Path("/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd"))
    details, avis = lire(q / "resultats.json"), lire(q / "avis.json")
    exiger(len(avis["refus_hors_vm"]) == 24, "mutations IRQ")
    sortie["lectures"] = {f: somme(q / f) for f in ("resultats.json", "avis.json", "negatifs5", "negatifs6")}
    binaires = set()
    for nom, n in (("complet", 12), ("tardif", 3), ("matrice", 10)):
        d = q / nom / "preuves"
        p, cas = details[nom]["provenance"], details[nom]["cas"]
        exiger(p["revision"] == REV and somme(d / "tech.json") == p["recu"] == sortie["recu"], nom)
        exiger(len(set(p["profils"])) == n == len(cas) and set(p["profils"]) == set(avis[nom]), nom)
        binaires.add((p["elf"], p["pilote"], details[nom]["noyau"]))
        retrait = lire(d / "retrait.json")
        exiger(retrait["copie_supprimee"] and retrait["verrou_libere"]
               and retrait["archive_originale"] == somme(archive) and retrait["original"] == original
               and retrait["firmware"] == firmware and len(retrait["controles"]) == n, nom)
        dernier = original
        essais = set()
        for c in retrait["controles"]:
            cle = c["essai"]
            exiger(cle in p["profils"] and cle not in essais and Path(cle).name == cle, cle)
            essais.add(cle)
            v = lire(d / cle / "controle.json")
            exiger(c["bases_verifiees"] and v["verrou_libere"] and v["ovmf"]["avant"]["fichier"] == dernier
                   and v["ovmf"]["apres"]["fichier"] == c["apres"], cle)
            dernier = c["apres"]
        resultat = sortie[nom] = dict(retrait=somme(d / "retrait.json"), cas={})
        for cle, ligne in zip(p["profils"], cas, strict=True):
            for f, valeur in ligne["sources"].items():
                exiger(Path(f).name == f and somme(d / cle / f) == valeur, cle)
            for cycle, evenement in zip(ligne.get("cycles", []), avis[nom][cle] if "cycles" in ligne else [], strict=True):
                exiger((cycle["incarnation"], cycle["pid"], cycle["index_irq"]) ==
                       (evenement["generation"], evenement["pid"], evenement["index"]), cle)
            r = {k: ligne[k] for k in ("mio", "communs", "nouveaux", "lectures", "rendus", "conserves",
                                      "tx_dd", "rx_dd", "livrees", "wait", "wait_iec") if k in ligne}
            if "retenus" in ligne:
                r["retenus"] = len(ligne["retenus"])
            resultat["cas"][cle] = r
    exiger(len(binaires) == 1, "identité des exécutables")
    sortie["elf"], sortie["pilote"], sortie["charge"] = binaires.pop()


if __name__ == "__main__":
    preuves = Path(sys.argv[1])
    bilan = suite(preuves)
    groupes(preuves, bilan)
    print(json.dumps(bilan, sort_keys=True, indent=2))
