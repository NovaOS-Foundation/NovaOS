# SPDX-License-Identifier: MIT
"""Contrôler le raccord sur hôte, les deux produits NVMe et les seuls READ exécutés."""
from hashlib import blake2b
import gzip
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
historique = run_path(str(ICI.parent / "v025-attribution-stockage/relire.py"))
inv, registre, alias = (historique[k] for k in ("inv", "registre", "alias"))
exiger, h, commandes, mutations = (historique[k] for k in ("exiger", "h", "commandes", "mutations"))
MODES = ("lecture", "retrait")
OS = "53c0cdac1d7083a6554c3e9766db2670a183196b"
FINAL = "8d797c65e2fedea68729d17c9ced2a6211b24705"
KERNEL = "ae396dff56ba9bb69fea199a77187011b7dcf70e"
TEMOIN = "bf5fa268d3783d4a7578db1675adc3f39e3b4fb208cfedb98b2d816b68e017a4"


def produits(q):
    entrees = json.loads((q / "entrees.json").read_bytes())
    exiger(set(entrees) == set(MODES) | {"acteurs", "revision", "recu", "charge", "noyau"}
           and entrees["revision"] == OS
           and entrees["recu"] == h((q.parent / "recu.json").read_bytes()), "Sélection")
    elf = gzip.decompress((q / "charge.elf.gz").read_bytes())
    exiger(h(elf) == entrees["charge"] and elf[:6] == b"\x7fELF\x02\x01"
           and elf[18:20] == b"\x3e\x00", "Noyau chargé")
    positions = json.loads((q / "positions.json").read_bytes())
    exiger(set(positions) == set(entrees["acteurs"]) == {"driver", "block", "client", "manager"},
           "Acteurs")
    for acteur, (debut, n) in positions.items():
        bloc = elf[debut:debut+n]
        exiger(0 <= debut < debut + n <= len(elf) and elf.count(bloc) == 1
               and h(bloc) == entrees["acteurs"][acteur], acteur)
    for nom in MODES:
        config = (q / nom / "limine.conf").read_bytes()
        exiger(h(config) == entrees[nom]["conf"] and config.count(b"cmdline:") == 1
               and config.endswith((blake2b(elf).hexdigest() + "\n    cmdline: nvme-" + nom + "\n").encode()),
               "Sélection de démarrage")
    return entrees


def invite(q, precedent):
    man = (precedent / "MANIFESTE").read_bytes()
    exiger(h(man) == TEMOIN,
           "Référence 48b0a103")
    fichiers = {n: digest for digest, n in (l.split("  ", 1) for l in man.decode().splitlines())}

    def ancien(nom):
        chemin = "q35/" + nom + ".json"
        data = (precedent / chemin).read_bytes()
        exiger(h(data) == fichiers[chemin], nom)
        return json.loads(data)

    original, produit = ancien("entrees"), produits(q)
    exiger(original["revision"] == historique["OS"] and original["acteurs"] == produit["acteurs"],
           "Quatre acteurs de référence")
    magasin = json.loads((q / "retrait.json").read_bytes())
    exiger(magasin["copie_supprimee"] and magasin["verrou_libere"] and not magasin["avant_ouverture"]
           and set(magasin["bases"]) >= {"PK", "KEK", "db", "dbx"}
           and tuple(x["essai"] for x in magasin["controles"]) == MODES, "Magasin")
    etat = magasin["original"]
    for mode, controle in zip(MODES, magasin["controles"]):
        def charger(nom):
            return json.loads((q / mode / (nom + ".json")).read_bytes())
        cmd, j, c = charger("commande"), charger("controle"), charger("bilan")
        avant, apres = (j["ovmf"][k] for k in ("avant", "apres"))
        exiger(j["verrou_libere"] and controle["bases_verifiees"]
               and j["originaux"]["avant"] == j["originaux"]["apres"] ==
               {"code": magasin["firmware"], "magasin": magasin["original"]}
               and avant["bases"] == apres["bases"] == magasin["bases"]
               and avant["fichier"] == controle["avant"] == etat
               and apres["fichier"] == controle["apres"], "Continuité OVMF")
        for vue in (avant, apres):
            exiger(all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                       for k, v in vue["exceptions"].items()), "Initialisation du magasin")
        etat = controle["apres"]
        exiger(c["sha256_iso"] == produit[mode]["iso"], "CD de démarrage")
        inv["configuration"](mode, cmd)
        r, _ = inv["verifier"](mode, c)
        serie = inv["piece"](c, "serie.log", r["sha256_serie"]).decode(errors="replace")
        registre["bornes"](r, serie)
        alias["sequence"](r, serie)
        temoin = ancien(mode + "/bilan")
        lignes = commandes(c)
        exiger(lignes == commandes(temoin)
               and c["sha256_raw_avant"] == c["sha256_raw_apres"] == temoin["sha256_raw_avant"]
               and c["lecture_hote"] == temoin["lecture_hote"]
               and c["trace"]["read_lba_nblocs_octets"] == temoin["trace"]["read_lba_nblocs_octets"],
               "Commandes ou données discordantes " + mode)
        admin = sum(l.startswith(b"pci_nvme_admin_cmd ") for l in lignes)
        octets = sum(int(l.split(b" count ")[1].split()[0])
                     for l in lignes if l.startswith(b"pci_nvme_read "))
        compte = (admin, r["read_qemu"], octets, r["read_client"])
        exiger(compte == ((16, 6, 10240, 6) if mode == "lecture" else (6, 1, 512, 0)),
               "Flux NVMe " + mode)
        print(mode, compte, r["baux"], "CQE", r["cqe_read_qemu"],
              "mutations refusées", mutations(r, serie))


def jonction(a):
    def lire(n):
        return (a / n).read_text()

    def recu(nom):
        return json.loads(lire(nom))

    direct, final = recu("recu.json"), recu("recu-final.json")
    exiger(h((a / "recu-final.json").read_bytes()) ==
           "b51e60e6ce964d546b6d08350524f2e0f9dbbbefdf6fe13319d980da27990072"
           and final["novaOS"] == FINAL and direct["novaOS"] == OS
           and all(direct[k]["commit"] == final[k]["commit"] for k in direct if k != "novaOS"),
           "Intégrité des deux éditions")

    # Une compilation refusée du premier candidat doit rester identifiable.
    # Aucun abaissement du contrôle des sélecteurs dans la nouvelle édition.
    echec = lire("types-refus-21f945cb.log")
    exiger("error: unexpected `cfg` condition name: `emprunt_nvme`" in echec
           and "ressources_natives.rs:374" in echec, "Contre-exemple de sélection")
    for nom in ("types-verif.log", "passif-final.log", "noyau-final.log"):
        s = lire(nom)
        exiger("Finished" in s and not re.search(r"^error|unexpected .cfg", s, re.M), nom)
    exiger("passe de stockage absente" in lire("parcours-entree"), "Référence avant raccord")
    for suffixe, rev in (("", OS), ("-final", FINAL)):
        parcours = lire("parcours" + suffixe + ".log")
        exiger(all(x in parcours for x in (
            rev, KERNEL, "Fonctions relues 16", "Dépendances du typage Live vérifiées",
            "passe de stockage présente")), "Appels du Live" + suffixe)
        dep = lire("live" + suffixe + ".d")
        exiger(all(x in dep for x in ("pci_inventory.rs", "admission_a8.rs", "mmio_passif.rs",
                                      "ressources_natives.rs")) and "nvme_domain.rs" not in dep,
               "Filière passive" + suffixe)
        for ligne in lire("passif" + suffixe + ".sha256").splitlines():
            digest, n = ligne.split("  ")
            if n.startswith(("live-", "photo-")):
                exiger(digest + " " + n in lire("passif" + suffixe + ".log"), n)
        for isa in ("arm64", "x86_64"):
            texte = lire("points" + suffixe + "-" + isa)
            exiger("2 passed; 0 failed" in texte and all(
                "test amont::" + n + " ... ok" in texte for n in
                ("decodeurs_jusqu_aux_registres_sans_gcd",
                 "remise_mac_tests::transfert_uefi_cible_et_duree")), "Points " + isa)
        dep = lire("nvme" + suffixe + ".d")
        exiger("physical_dma.rs" in dep and "nvme_domain.rs" in dep
               and "ressources_natives.rs" not in dep, "Filière NVMe" + suffixe)
    def empreintes(nom):
        return [s.split("  ")[0] for s in lire(nom).splitlines()]

    charges = recu("q35/entrees.json")
    depart = [charges["noyau"], charges["charge"]]
    exiger(empreintes("chemins-constants") == depart and "Finished" in lire("noyau-constant.log"),
           "Reconstruction à chemins constants")
    for fichier, initial in zip(("produits-nvme", "charges-nvme"), depart):
        paire = empreintes(fichier)
        exiger(len(paire) == 2 and paire[0] == initial and paire[1] != initial,
               "Conserver l’écart initial de chemins " + fichier)
    exiger("NOBITS" in lire("sections") and "605677" in lire("sections"), "Sections ELF")
    a1, a2 = (lire(n) for n in ("emprunt.log", "emprunt-final.log"))
    produits = {n: d for d, n in (s.split("  ", 1) for s in lire("produits").splitlines())}

    def totaux(s, profil):
        for isa in ("aarch64", "x86_64"):
            digest = produits["OS-build/" + profil + "/" + isa]
            exiger(re.findall("^" + isa + r" ([0-9a-f]{64})$", s, re.M) == [digest], profil + isa)
        return re.findall(r"^(?:test (?!result:).+|(?:aarch64|x86_64) .*\bE\d{4})$", s, re.M)
    exiger(totaux(a1, "emprunt") == totaux(a2, "emprunt-final")
           and a2.count("61 passed; 0 failed; 2 ignored;") == 2,
           "Réexécution de la jonction")
    print("Profils Live et NVMe distincts, même noyau NVMe à chemins constants.")


def hotes(a):
    def lire(n):
        return (a / n).read_text()

    rep = a.parent / "v025-attribution-stockage-1312"
    man = (rep / "MANIFESTE").read_bytes()
    exiger(h(man) == TEMOIN,
           "Référence 48b0a103")
    fichiers = {n: digest for digest, n in (l.split("  ", 1) for l in man.decode().splitlines())}

    def ancien(n):
        data = (rep / n).read_bytes()
        exiger(h(data) == fichiers[n], n)
        return data.decode()

    base, recu = (json.loads(lire(n)) for n in ("base-recu.json", "recu.json"))
    # Les preuves Git incluses dans quatre reçus font référence au commit
    # de l'intégrateur. Épingler chaque reçu complet à sa propre édition.
    exiger(h((a / "base-recu.json").read_bytes()) ==
           "9d92dc41701fc4311c45e4db2d8515f3d12c1f9256efde836edacc713f59f1b5"
           and h((a / "recu.json").read_bytes()) ==
           "80d0e8519ac1047881165295bb007d56c7d30dad88bb94b10a7745455f49fedc", "Reçus")
    exiger(len(base) == len(recu) == 10 and base["novaOS"] == "9e3bc8695c474df388bef3552cc296dd67dde8fb"
           and base["novaKernel"]["commit"] == "e603fad22d7bec854332311ec36810d490051a0b"
           and recu["novaOS"] == OS and recu["novaKernel"]["commit"] == KERNEL
           and all(recu[k]["commit"] == base[k]["commit"] for k in base if k not in ("novaOS", "novaKernel")), "Filiation")
    avant, apres = ({n: s for s, n in (l.split("  ", 1) for l in lire(nom).splitlines())}
                    for nom in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys()
           and {k for k in apres if avant[k] != apres[k]} == {"components/novakernel.lock.json"},
           "Verrous")
    jonction(a)

    def comparer(nom, n, ignores=0, repetitions=2, supplement=False):
        fichier = nom + ".log"
        s, source = lire(fichier), ancien(fichier)
        noms = r"^test (\S+) \.\.\. (ignored)?"
        nouveaux = re.findall(noms, s, re.M)
        exiger(s.count("test result:") == repetitions ==
               s.count(f"test result: ok. {n} passed; 0 failed; {ignores} ignored;")
               and len(nouveaux) == repetitions * (n + ignores), nom)
        attendus = {"hardware::nvme_domain::titulaire_" + k for k in (
            "diagnostic_de_passe_sans_stockage", "affectation_et_priorite",
            "passe_revoquee_ou_etrangere", "consommation_obligatoire_et_controle_du_retour")}
        ajouts = [p for p in nouveaux if p[0] in attendus]
        exiger([p for p in nouveaux if p not in ajouts] == re.findall(noms, source, re.M),
               "Tests antérieurs " + nom)
        exiger((not supplement and not ajouts) or
               (supplement and {p[0] for p in ajouts} == attendus and len(ajouts) == 8 and
                ajouts[:4] == ajouts[4:] and all(not ignore for _, ignore in ajouts)), "Tests ajoutés " + nom)
        refus = r"^(?:aarch64|x86_64) .*\bE\d{4}$"
        sondes = re.findall(refus, s, re.M)
        nouvelles = [l for l in sondes if "affectation_echappee" in l]
        exiger([l for l in sondes if l not in nouvelles] == re.findall(refus, source, re.M)
               and nouvelles == (["aarch64 affectation_echappee E0521", "x86_64 affectation_echappee E0521"]
                                  if supplement else []), "Sondes " + nom)

    for nom, n in (("emprunt", 61), ("registre", 70), ("alias", 87), ("invite", 99)):
        comparer(nom, n, 2, supplement=True)
    for nom, n, ignores in (("froid", 20, 1), ("continuite", 1, 0), ("reservation", 62, 0),
                            ("cooperation", 70, 2)):
        comparer(nom, n, ignores)
    for cpu, isa in (("aarch64", "arm64"), ("x86_64", "x86_64")):
        comparer("5u-" + cpu, 25, repetitions=1)
        for nom in ("registre", "emprunt", "invite"):
            comparer("pci-" + nom + "-" + isa, 18, repetitions=1)
    for nom in ("verif", "nvme-domaine-lab", "nvme-titulaire-lab", "nvme-vues-lab",
                "nvme-registre-lab", "nvme-lab", "net-q35-lab", "vtd-lab"):
        s = lire("types-" + nom + ".log")
        exiger("Finished" in s and not re.search(r"^error|SIGABRT|rust-objcopy|unexpected .cfg", s, re.M), nom)
    for suffixe, n in (("", 13), ("-registre", 10), ("-vues", 14), ("-titulaire", 15), ("-domaine", 16)):
        f = "exclusions" + suffixe + ".log"
        exiger(len(lire(f).splitlines()) == n and lire(f) == ancien(f), f)
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "ABI")
    trajets = json.loads(lire("trajets.log"))
    exiger(trajets == json.loads(ancien("trajets.log")), "Dossiers")
    for famille, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[famille]
        exiger(t["admission"] is False and n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"])
               and ("GM107" in t["exclusions"]) == (famille == "ALX"), famille)
    print("Deux ISA, 4 tests de jonction, sortie d’emprunt refusée E0521, 8 typages et 68 exclusions.")
    print("Dossiers inchangés, 40 + 30 refus, veto GM107, 48 sélecteurs.")


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    invite(archive / "q35", archive.parent / "v025-attribution-stockage-1312")
    hotes(archive)
