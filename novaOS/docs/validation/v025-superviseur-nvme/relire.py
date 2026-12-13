# SPDX-License-Identifier: MIT
"""Réconcilier hors ligne le contrôle commun, le noyau chargé et le banc READ."""
from contextlib import redirect_stdout
import gzip
from hashlib import blake2b, sha256
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
historique = run_path(str(ICI.parent / "v025-titulaire-nvme/relire.py"))
ancien = historique["ancien"]
inv = run_path(str(ICI.parents[2] / "tests/vtd_natif/superviseur_nvme.py"))
exiger = ancien["exiger"]
OS = "1c47985da98ab53867a21674dc72bc941a050f88"
NOYAU = "6100be4ea2f4ca708a97bd2d76df752effedfefb"


def hotes(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "3be3464ed5980e6082951abebcefaf5ee665f4c8", "618f627e28e6b7d5a372501da6679ef14873dd4d")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    for nom, nombre in (("raccords.sha256", 4), ("noyau.sha256", 2)):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == nombre and
               all(l in lire("pre1.log").splitlines()[:6] for l in lignes), nom)
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 44), ("pre1", 44)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    courant = lire("emprunt.log")
    bloc = "superviseur_nvme da721dca743287b6f5f77fee2e6ce3d8a6b4ab5b603bea8863dd3066e436020a"
    for nom in ("froid", "emprunt", "pre1"):
        journal = lire(nom + ".log")
        exiger(journal.splitlines().count(bloc) == 1, nom)
        if nom == "froid":
            continue
        ancien["emprunt"](journal)
        cas = re.findall(r"superviseur NVMe cas=(\w+) motif=(\S+) reference=false$", journal, re.M)
        etats = re.findall(r"emprunt NVMe cas=(\w+) faits=", journal)
        exiger(len(cas) == 38 and cas == [
            (c, "Some(TitresAbsents)" if c in ("Prepare", "Actif") else "None") for c in etats
        ], "vues courantes et périmées")
        exiger(journal.count("::emprunt_priorite_du_controle_commun ... ok") == 2, "priorité")
    for cle in ("relais", "voisin"):
        print(ancien["historique"][cle](lire("froid.log")))
    print("Par ISA, 19 cas sur hôte, deux vues courantes, aucune référence et aucune préparation Ethernet.")
    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 12 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    for cpu in ("aarch64", "x86_64"):
        for mode, nombre in (("continuite", 2), ("froid", 7), ("emprunt", 14)):
            journal = lire(mode + ".log")
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
        cinq = lire(f"5u-{cpu}.log")
        exiger("test result: ok. 25 passed; 0 failed;" in cinq, "5U " + cpu)
        for test in ("exclusions_avant_et_apres_traduction", "refus_si_sata_change",
                     "racine_partagee_lie_aussi_irq", "dormante_sans_cession"):
            exiger(test in cinq, test)
        exiger(courant.count(cpu + " projection_perimee E0505") == 1, "emprunt périmé " + cpu)
        for cfg in ("constat_emprunte E0506", "passe_double E0382", "passe_echappee E0521"):
            exiger(courant.count(cpu + " " + cfg) == 1, cpu + " " + cfg)
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie de référence")
    for test in ("avant_controleur", "fermeture_et_quarantaine", "retrait_sans_confusion_de_bail"):
        exiger(courant.count("::titulaire_" + test + " ... ok") == 2, test)
    for nom in ("types-verif", "types-nvme-lab", "types-pre1", "types-vtd-lab", "types-net-q35-lab", "noyau"):
        journal = lire(nom + ".log")
        exiger("Finished" in journal and not re.search(r"SIGABRT|rust-objcopy|^error|unexpected .cfg", journal, re.M), nom)
    exiger(len(set(lire("exclusions.log").splitlines())) == 13, "exclusions")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "registre")
    trajets = json.loads(lire("trajets.log"))
    for famille, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[famille]
        exiger(t["admission"] is False and n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"]), famille)
        exiger(("GM107" in t["exclusions"]) == (famille == "ALX"), "GM107")
        print(famille, n, "refus sur dossier")
    for isa in ("arm64", "x86_64"):
        bilan = lire("historique-" + isa)
        exiger(sha256(bilan.encode()).hexdigest() == "9cef72dff1d4c5e16c260b50b9628efba9fedbc495b8c2eba9e2741acf389f07", "relecture antérieure " + isa)
        exiger(sha256(lire("titulaire-" + isa).encode()).hexdigest() ==
               "917376e691d36b23d4992976e236ed2140055a11078369d01b243342626db9fc", "titulaire")
        tests = lire(f"mutations-q35-{isa}.log")
        exiger("Ran 9 tests" in tests and tests.rstrip().endswith("OK"), isa)
    print("Bilans 207e9ce6 et fc21ba4a relus sur les deux ISA.")


def h(data):
    return sha256(data).hexdigest()


MODES = inv["MODES"]


def produits(d):
    r = json.loads((d / "entrees.json").read_bytes())
    exiger(r["revision"] == OS and r["recu"] == h((d.parent / "recu.json").read_bytes()), "Révision")
    elf = gzip.decompress((d / "charge.elf.gz").read_bytes())
    exiger(h(elf) == r["charge"] and elf[18:20] == b"\x3e\x00", "ELF x86_64")
    indices = json.loads((d / "positions.json").read_bytes())
    exiger(set(indices) == set(r["acteurs"]) == {"driver", "client", "block", "manager"}, "Acteurs")
    for nom, (debut, n) in indices.items():
        exiger(0 <= debut < debut + n <= len(elf), "Emplacement")
        image = elf[debut:debut+n]
        exiger(h(image) == r["acteurs"][nom] and elf.count(image) == 1, nom)
    for mode in MODES[:-1]:
        conf = (d / mode / "limine.conf").read_bytes()
        exiger(h(conf) == r[mode]["conf"] and conf.count(b"cmdline:") == 1
               and conf.endswith((blake2b(elf).hexdigest() + "\n    cmdline: nvme-" + mode + "\n").encode()),
               "Sélection de démarrage")
    return r


def commandes(cellule):
    trace = inv["piece"](cellule, "trace.log")
    return [l for l in trace.splitlines()
            if l.startswith((b"pci_nvme_admin_cmd ", b"pci_nvme_io_cmd ", b"pci_nvme_read "))]


def invite(d, reference):
    # La série historique sert uniquement à comparer les commandes et les
    # acteurs. Aucune identité de bail n'est transférée entre les deux séries.
    manifeste = (reference / "MANIFESTE").read_bytes()
    exiger(h(manifeste) == "1021af3beb3f0e07b30dbebfebd34e36b2bf2fb763185aa749784fb5f753ae10",
           "Référence 207e9ce6")
    fichiers = {p: s for s, p in (l.split("  ", 1) for l in manifeste.decode().splitlines())}

    def precedent_json(nom):
        chemin = "q35/" + nom + ".json"
        data = (reference / chemin).read_bytes()
        exiger(h(data) == fichiers[chemin], nom)
        return json.loads(data)

    comparaison = precedent_json("entrees")
    sortie = StringIO()
    with redirect_stdout(sortie):
        inv["relire"](d)
    for isa in ("arm64", "x86_64"):
        exiger(sortie.getvalue() == (d.parent / ("superviseur-" + isa)).read_text(), isa)
    print(sortie.getvalue(), end="")
    entrees = produits(d)
    # Un acteur reconstruit peut changer d'octets. Vérifier son inclusion
    # dans le produit courant et mesurer séparément l'identité historique.
    print("Acteurs identiques à 207e9ce6", sorted(nom for nom, sha in entrees["acteurs"].items()
                                              if comparaison["acteurs"].get(nom) == sha))
    f = json.loads((d / "retrait.json").read_bytes())
    exiger(f["copie_supprimee"] and f["verrou_libere"] and not f["avant_ouverture"]
           and set(f["bases"]) >= {"PK", "KEK", "db", "dbx"}
           and tuple(x["essai"] for x in f["controles"]) == MODES, "Magasin")
    precedent = f["original"]
    cellules, resultats = {}, []
    admin = lectures = octets = livres = 0
    for mode, controle in zip(MODES, f["controles"]):
        def charger(nom):
            return json.loads((d / mode / (nom + ".json")).read_bytes())
        cmd, j, c = charger("commande"), charger("controle"), charger("bilan")
        avant, apres = (j["ovmf"][k] for k in ("avant", "apres"))
        exiger(j["verrou_libere"] and controle["bases_verifiees"]
               and j["originaux"]["avant"] == j["originaux"]["apres"] ==
               {"code": f["firmware"], "magasin": f["original"]}
               and avant["bases"] == apres["bases"] == f["bases"]
               and avant["fichier"] == controle["avant"] == precedent
               and apres["fichier"] == controle["apres"], "Continuité OVMF")
        for etat in (avant, apres):
            exiger(all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                       for k, v in etat["exceptions"].items()), "Initialisation du magasin")
        precedent = controle["apres"]
        cd = "lecture" if mode == "absent" else mode
        exiger(c["sha256_iso"] == entrees[cd]["iso"] and c["profil"] == mode, "CD du scénario")
        inv["configuration"](mode, cmd)
        cellules[mode] = c
        resultat, _ = inv["verifier"](mode, c)
        resultats.append(resultat)
        ancien_bilan = precedent_json(mode + "/bilan")
        lignes = commandes(c)
        exiger(lignes == commandes(ancien_bilan), "Commandes différentes " + mode)
        if mode != "absent":
            try:
                inv["verifier"](mode, ancien_bilan)
            except ValueError as refus:
                exiger(str(refus) == "Nombre de bornes", "rejet historique inattendu")
            else:
                raise ValueError("ancien bilan accepté sans interrogation du superviseur")
        admin += sum(l.startswith(b"pci_nvme_admin_cmd ") for l in lignes)
        lectures += sum(l.startswith(b"pci_nvme_io_cmd ") for l in lignes)
        tailles = [int(l.split(b" count ")[1].split()[0])
                   for l in lignes if l.startswith(b"pci_nvme_read ")]
        octets += sum(tailles)
        if resultat["read_client"]:
            exiger(len(tailles) == resultat["read_client"], "Livraison incomplète")
            livres += sum(tailles)
    for isa in ("arm64", "x86_64"):
        exiger(json.loads((d / isa).read_bytes()) == resultats, isa)
    exiger((admin, lectures, octets, livres) == (30, 7, 10752, 10240), "Activité du contrôleur")
    print("Même séquence que 207e9ce6, 30 commandes administratives et 7 READ, aucun WRITE ou FLUSH.")
    historique["contre_epreuves"](cellules)


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    hotes(archive)
    invite(archive / "q35", archive.parent / "v025-titulaire-nvme-1312")
