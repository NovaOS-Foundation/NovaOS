# SPDX-License-Identifier: MIT
"""Réconcilier hors ligne les alias CPU et le registre PCI, le noyau chargé et le banc READ."""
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
registre = run_path(str(ICI.parents[2] / "tests/vtd_natif/registre_nvme.py"))
alias = run_path(str(ICI.parents[2] / "tests/vtd_natif/alias_nvme.py"))
exiger = ancien["exiger"]
OS = "5b8d29125c1bd51ced90098466c41e4d9ec31c86"
NOYAU = "45604b28220d68dc242eaf71eca787180ed47b29"


def hotes(rep):
    def lire(nom):
        return (rep / nom).read_text(encoding="utf-8")

    def composants(nom, os, noyau):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == os
               and recu["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "1472aee63cffc56608323df45d61915047ba1d5b", "93a05b1092f5452310b1ebdb1dc0aea1fb7fd33f")
    exiger(composants("recu.json", OS, NOYAU) == dict(base, novaKernel=NOYAU), "composition")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "verrous")
    for nom, nombre in (("raccords.sha256", 6), ("noyau.sha256", 3)):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == nombre and
               all(l in lire("pre1.log").splitlines()[:9] for l in lignes), nom)
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 44), ("registre", 53), ("alias", 70), ("pre1", 70)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    courant = lire("registre.log")
    cas_registre = {
        "autres_affectations_et_espaces_distincts", "bornes_inclusives_et_debordement",
        "concordance_avec_le_domaine", "conflits_et_adjacence", "derniere_generation_du_registre_seul",
        "emprunt_du_domaine", "quarantaine_irreversible", "reprise_apres_retrait_confirme",
        "transition_du_domaine_sous_emprunt_exclusif",
    }
    cas_alias = {
        "identite_de_la_cle_avant_bail",
        "fonction_et_etendue_de_la_reservation",
        "prefixe_cpu_exact",
        "deux_passages_et_arret_apres_retrait",
        "refus_avant_premiere_pose_de_chaque_passage",
        "echec_de_pose_aucun_retrait_de_la_page_refusee",
        "echec_de_retrait_sans_seconde_tentative",
        "interruption_avant_confirmation_du_retrait",
        "revalidation_avant_le_premier_retrait",
        "aucun_retrait_sur_bail_encore_ouvert",
        "echec_du_repli_de_pose_partielle",
        "aucune_reference_ethernet_avec_un_alias_valide",
        "abandon_apres_deux_poses",
        "autre_registre_avec_meme_bail",
    }
    for nom in ("pre1", "alias", "registre", "emprunt"):
        journal = lire(nom + ".log")
        blocs = re.split(r"^(aarch64|x86_64) [a-f0-9]{64}$", journal, flags=re.M)
        exiger(blocs[1::2] == ["aarch64", "x86_64"], nom)
        for cpu, partie in zip(blocs[1::2], blocs[2::2]):
            tests = re.findall(r"^test hardware::nvme_domain::registre_nvme::(\w+) \.\.\. ok$", partie, re.M)
            attendus = set() if nom == "emprunt" else cas_registre
            exiger(set(tests) == attendus and len(tests) == len(attendus), nom + " " + cpu)
            prive = nom in ("pre1", "alias")
            alias_testes = re.findall(r"^test hardware::nvme_domain::alias_nvme::(\w+) \.\.\. ok$", partie, re.M)
            exiger(len(alias_testes) == len(set(alias_testes)) and
                   set(alias_testes) == (cas_alias if prive else set()), nom)
            exiger(journal.count(cpu + " cle_alias_double E0382") == int(prive), cpu)
            for test in ("instance_nvme_sans_bouclage", "alias_nvme_unicite_et_conflit_hors_prefixe",
                         "une_feuille_identique_ne_vaut_pas_insertion"):
                exiger(partie.count("::" + test + " ... ok") == int(prive), test)
            exiger(journal.count(cpu + " registre_emprunte E0502") == int(bool(attendus)), cpu)
    print("Neuf tests du registre et refus E0502 par ISA, exclus du profil historique.")
    print("Par ISA, 70 tests du parcours complet, dont 17 nouveaux. Clé non copiable E0382.")
    bloc = "superviseur_nvme da721dca743287b6f5f77fee2e6ce3d8a6b4ab5b603bea8863dd3066e436020a"
    for nom in ("froid", "emprunt", "registre", "alias", "pre1"):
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
    exiger(len(produits) == 16 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    for cpu in ("aarch64", "x86_64"):
        for mode, nombre in (("continuite", 2), ("froid", 7), ("emprunt", 14), ("registre", 15), ("alias", 16)):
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
    for nom in ("types-verif", "types-nvme-registre-lab", "types-nvme-lab", "types-pre1", "types-vtd-lab", "types-net-q35-lab", "noyau"):
        journal = lire(nom + ".log")
        exiger("Finished" in journal and not re.search(r"SIGABRT|rust-objcopy|^error|unexpected .cfg", journal, re.M), nom)
    ordre = None
    for profil in ("registre", "emprunt"):
        for isa in ("arm64", "x86_64"):
            pci = lire(f"pci-{profil}-{isa}.log")
            executes = re.findall(r"^test hardware::pci_inventory::tests::(\w+) \.\.\. ok$", pci, re.M)
            exiger("test result: ok. 18 passed; 0 failed;" in pci
                   and len(set(executes)) == 18
                   and "profil_relu_refuse_recouvrements_rom_msi_et_objet_etranger" in executes
                   and (ordre is None or ordre == executes), profil + " " + isa)
            ordre = executes
    print("Mêmes 18 témoins d’inventaire par ISA, avec et sans conservation du registre.")
    exiger(len(set(lire("exclusions.log").splitlines())) == 13, "exclusions")
    rejets = lire("exclusions-registre.log").splitlines()
    exiger(len(set(rejets)) == 10 and all("Registre NVMe" in r for r in rejets), "profils")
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
        exiger(sha256(bilan.encode()).hexdigest() == "9ac5fa7e384dc04068938d250f7ae5d0cfba39ab8aed0a76fd3237525285f2bc", "relecture antérieure " + isa)
        tests = lire(f"mutations-q35-{isa}.log")
        exiger("Ran 9 tests" in tests and tests.rstrip().endswith("OK"), isa)
    print("Bilan 088168cd relu sur les deux ISA.")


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


commandes = run_path(str(ICI.parent / "v025-registre-nvme/relire.py"))["commandes"]


def invite(d, reference):
    # La série historique sert uniquement à comparer les commandes et les
    # acteurs. Aucune identité de bail n'est transférée entre les deux séries.
    manifeste = (reference / "MANIFESTE").read_bytes()
    exiger(h(manifeste) == "0f49ec4a5df648a9b51bf255af11222755d880a46f059828ece90869b89bdd98",
           "Référence 088168cd")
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
    controles = StringIO()
    with redirect_stdout(controles):
        registre["relire"](d)
    for isa in ("arm64", "x86_64"):
        exiger(controles.getvalue() == (d.parent / ("registre-" + isa)).read_text(), isa)
    exiger(controles.getvalue().startswith(sortie.getvalue()) and
           "24 mutations du registre rejetées sur copies." in controles.getvalue(), "mutations")
    print(controles.getvalue()[len(sortie.getvalue()):], end="")
    projections = StringIO()
    with redirect_stdout(projections):
        alias["relire"](d)
    for isa in ("arm64", "x86_64"):
        exiger(projections.getvalue() == (d.parent / ("alias-" + isa)).read_text(), isa)
    exiger(projections.getvalue().startswith(controles.getvalue()) and
           "33 mutations d'alias rejetées sur copies." in projections.getvalue(), "mutations d'alias")
    print(projections.getvalue()[len(controles.getvalue()):], end="")
    entrees = produits(d)
    exiger(entrees["acteurs"] == comparaison["acteurs"], "acteurs différents")
    print("Acteurs identiques à 088168cd", sorted(entrees["acteurs"]))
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
        exiger(lignes == commandes(ancien_bilan)
               and c["sha256_raw_avant"] == c["sha256_raw_apres"] == ancien_bilan["sha256_raw_avant"]
               and c["lecture_hote"] == ancien_bilan["lecture_hote"]
               and c["trace"]["read_lba_nblocs_octets"] == ancien_bilan["trace"]["read_lba_nblocs_octets"],
               "Support, commande ou octets différents " + mode)
        if mode != "absent":
            bilan, _ = inv["verifier"](mode, ancien_bilan)
            serie = inv["piece"](ancien_bilan, "serie.log", bilan["sha256_serie"])
            try:
                alias["sequence"](bilan, serie.decode(errors="replace"))
            except ValueError as refus:
                exiger(str(refus) == "Nombre de bornes de projection " + mode, "rejet historique inattendu")
            else:
                raise ValueError("ancien bilan accepté sans contrôle des alias")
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
    print("Même séquence que 088168cd, 30 commandes administratives et 7 READ, aucun WRITE ou FLUSH.")
    historique["contre_epreuves"](cellules)


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    hotes(archive)
    invite(archive / "q35", archive.parent / "v025-registre-nvme-1312")
