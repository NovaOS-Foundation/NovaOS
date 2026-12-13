# SPDX-License-Identifier: MIT
"""Réconcilier hors ligne la proposition I219, le domaine actif Q35 et les témoins READ."""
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
OS = "23a7ed91c2237de5e5f5c237d734ec9d7e0ccb2a"
NOYAU = "947f7d3f115a80a62cf22c10df5022996da654b7"


pre = run_path(str(ICI.parent / "v025-vues-voisines/relire.py"))
vues = run_path(str(ICI.parents[2] / "tests/vtd_natif/vues_nvme_q35.py"))


def verifier_ancienne_archive(d):
    # Aucun correctif de l'archive antérieure. Accepter exclusivement l'appendice
    # déjà identifié, après vérification octet pour octet de la partie scellée.
    dossier = d.parent / "v025-vues-voisines-1312"
    manifeste = (dossier / "MANIFESTE").read_bytes()
    exiger(h(manifeste) == "0723c72dd241110578ce20020c3790441faeb1365248b3f9b44f73a486f6c10b",
           "Manifeste bf01d041")
    for ligne in manifeste.decode().splitlines():
        sha, nom = ligne.split("  ", 1)
        contenu = (dossier / nom).read_bytes()
        if nom == "espace":
            exiger(len(contenu) == 20882 and h(contenu[:20688]) == sha and
                   h(contenu) == "7d850420477cf342a22dc1bfca51157fef73cb9c4f0998c875a4b9ebd2293042"
                   and contenu[20688:] in (d / "archive-precedente").read_bytes(), "appendice df")
        else:
            exiger(h(contenu) == sha, nom)
    print("bf01d041, 54 pièces conformes, espace conforme sur 20 688 octets puis 194 octets hors manifeste.")


def valider(d):
    def lire(p):
        return (d / p).read_text(encoding="utf-8")

    def index(p):
        return {nom: h for h, nom in (s.split("  ") for s in lire(p).splitlines())}

    def composants(nom, revision):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == revision, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "d3be8c7c95e0ffe2544cd4b26a914a3d02a8e670")
    exiger(base["novaKernel"] == "81ffb2e6434619c1eddfd73a777432503f3676af" and
           base["novaDrivers"] == "af5747080584ada2f88130b2bdcec0f74b793dea", "bases")
    exiger(composants("recu.json", OS) == dict(base, novaKernel=NOYAU),
           "composants")
    avant, apres = map(index, ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} ==
           {"components/novakernel.lock.json"}, "verrous")
    for nom, n in (("raccords.sha256", 4), ("noyau.sha256", 6)):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == n and all(l in lire("pre1.log").splitlines()[:10] for l in lignes), nom)

    produits = index("produits")
    exiger(len(produits) == 20 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    profils = (("continuite", 1, 2), ("froid", 20, 7), ("emprunt", 44, 14), ("registre", 53, 15),
               ("alias", 70, 16), ("vues", 78, 16), ("invite", 82, 16), ("pre1", 82, 16))
    for nom, nombre, refus in profils:
        journal = lire(nom + ".log")
        blocs = re.split(r"^(aarch64|x86_64) ([a-f0-9]{64})$", journal, flags=re.M)
        exiger(blocs[1::3] == ["aarch64", "x86_64"], nom)
        for cpu, sha, partie in zip(blocs[1::3], blocs[2::3], blocs[3::3]):
            exiger(partie.count("test result:") == 1 and
                   f"test result: ok. {nombre} passed; 0 failed;" in partie, nom + cpu)
            if not nom.startswith("pre"):
                exiger(sha == produits[f"OS-build/{nom}/{cpu}"], nom + cpu)
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == refus, cpu)
            if nom not in ("vues", "invite", "pre1"):
                exiger("vues voisines cas=" not in partie, nom + " réservé")
            if nom in ("vues", "invite", "pre1"):
                for ligne in ("vue_io_exacte 6c47bcc35ea22e9b18d0f08219488883a82eb60bf4092460db60abccd67ef124",
                              "feuille_x86 1c95ead4eae65a43c57480c60e4bcae8ee2b04dfd6d9dba625e4e07502e819fc"):
                    exiger(journal.splitlines().count(ligne) == 1, ligne)
                pre["examiner_vues"](partie)
                pre["mutations"](partie)
                tests = re.findall(r"^test .*::relais::vues_voisines::(\w+) \.\.\.", partie, re.M)
                exiger(len(set(tests)) == len(tests) == 8 and
                       {"feuille_alx_seule_et_exacte", "reservations_integrales_meme_hors_des_feuilles",
                        "vetos_historiques_avant_les_vues"} <= set(tests), "couverture")
            essais = re.findall(r"^test .*::plan_invite::(\w+) \.\.\. ok$", partie, re.M)
            attendus = {"feuille_effective_distincte_du_recu_de_pose", "refus_avant_la_premiere_lecture",
                        "registre_origine_et_priorite_pci", "seulement_les_deux_feuilles_nvme_du_domaine"}
            if nom not in ("invite", "pre1"):
                attendus = set()
            exiger(len(essais) == len(attendus) and set(essais) == attendus, "plan invité " + nom)
            if nom in ("vues", "invite", "alias", "registre"):
                exiger(cpu + " registre_emprunte E0502" in journal, "emprunt du registre")
                for t in ("conflits_et_adjacence", "quarantaine_irreversible", "reprise_apres_retrait_confirme"):
                    exiger("::" + t + " ... ok" in partie, t)
            if nom in ("vues", "invite", "alias"):
                exiger(cpu + " cle_alias_double E0382" in journal, "seconde clé")
                for t in ("instance_nvme_sans_bouclage", "alias_nvme_unicite_et_conflit_hors_prefixe",
                          "une_feuille_identique_ne_vaut_pas_insertion",
                          "aucune_reference_ethernet_avec_un_alias_valide"):
                    exiger("::" + t + " ... ok" in partie, t)
        if nom in ("emprunt", "registre", "alias", "vues", "invite"):
            ancien["emprunt"](journal)
            cas = re.findall(r"superviseur NVMe cas=(\w+) motif=(\S+) reference=false$", journal, re.M)
            etats = re.findall(r"emprunt NVMe cas=(\w+) faits=", journal)
            exiger(len(cas) == 38 and cas == [
                (c, "Some(TitresAbsents)" if c in ("Prepare", "Actif") else "None") for c in etats
            ], "supervision sans titre")
    print("Par ISA, 82 tests, 16 refus de compilation, 34 parcours des vues dont 33 refus.")
    print("Nominal TGP et NVMe, 4 bornes et 16 descripteurs. ALX isolé. Huit mutations refusées.")
    for cle in ("relais", "voisin"):
        print(ancien["historique"][cle](lire("froid.log")))
    for mode, n in (("reservation", 62), ("cooperation", 70)):
        exiger(lire(mode + ".log").count(f"test result: ok. {n} passed; 0 failed;") == 2, mode)
    exiger(lire("cooperation.log").count("voisin_depuis_remise_jusqu_au_rendu ... ok") == 2,
           "voie de référence")
    for cpu in ("aarch64", "x86_64"):
        journal = lire(f"5u-{cpu}.log")
        exiger("test result: ok. 25 passed; 0 failed;" in journal, cpu)
        for t in ("exclusions_avant_et_apres_traduction", "refus_si_sata_change", "racine_partagee_lie_aussi_irq"):
            exiger(t in journal, t)
    for nom in ("types-verif", "types-nvme-registre-lab", "types-nvme-lab", "types-pre1",
                "types-nvme-vues-lab", "types-vtd-lab", "types-net-q35-lab", "noyau"):
        journal = lire(nom + ".log")
        exiger("Finished" in journal and not re.search(r"SIGABRT|rust-objcopy|^error|unexpected .cfg", journal, re.M), nom)
    ordre = None
    for profil in ("registre", "emprunt", "invite"):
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
        exiger(sha256(bilan.encode()).hexdigest() == "4721fdfafe2793bae7d05ed1a811f603925291c6561bc62ea58da0a74f709103", "relecture antérieure " + isa)
    exclusions = lire("exclusions-vues.log").splitlines()
    exiger(len(set(exclusions)) == len(exclusions) == 14 and all(
        "nvme-vues-lab" in r and "Registre NVMe" in r for r in exclusions), "exclusions des vues")
    print("Six consommateurs typés, 37 refus de construction, ABI à 48 sélecteurs, veto GM107 conservé.")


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
    exiger(h(manifeste) == "e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7",
           "Référence f6ff9050")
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
    mesures = StringIO()
    with redirect_stdout(mesures):
        vues["relire"](d)
    for isa in ("arm64", "x86_64"):
        exiger(mesures.getvalue() == (d.parent / ("vues-" + isa)).read_text(), isa)
        log = (d.parent / ("mutations-q35-" + isa + ".log")).read_text()
        exiger(log.rstrip().endswith("OK") and "Ran " in log, "mutations Q35 " + isa)
    exiger(mesures.getvalue().startswith(projections.getvalue()) and
           "43 mutations des vues rejetées sur copies." in mesures.getvalue(), "mutations des vues")
    print(mesures.getvalue()[len(projections.getvalue()):], end="")
    entrees = produits(d)
    exiger(comparaison["revision"] == "cdc0bfe1a1ede28d93fd5c5c395a49509efedee1", "référence des chargeurs")
    # enroll-config inscrit le condensat de la configuration du candidat.
    # Les empreintes de PE doivent donc être vérifiées dans leur propre série.
    chargeurs = [l.split() for l in (d.parent / "chargeurs").read_text().splitlines()]
    exiger(len(chargeurs) == 3 and len({l[1] for l in chargeurs}) == 1 and
           len({l[3] for l in chargeurs}) == 1, "géométrie du chargeur")
    for mode, (n, rang, taille, brut, avant, apres) in zip(MODES[:-1], chargeurs):
        exiger(n == mode and int(rang) > 0 and int(taille) == 2 * blake2b().digest_size and
               re.fullmatch("[a-f0-9]{64}", brut) and avant == comparaison[n]["boot"] and
               apres == entrees[n]["boot"] and avant != apres, "chargeur " + mode)
    exiger(entrees["acteurs"] == comparaison["acteurs"], "acteurs différents")
    print("Acteurs identiques à f6ff9050", sorted(entrees["acteurs"]))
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
            alias["sequence"](bilan, serie.decode(errors="replace"))
            try:
                vues["bornes"](bilan, serie.decode(errors="replace"))
            except ValueError as refus:
                exiger(str(refus) == mode + " prepare pid=3 epoque=1", "rejet historique inattendu")
            else:
                raise ValueError("ancien bilan accepté sans proposition I219")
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
    print("Même séquence que f6ff9050, 30 commandes administratives et 7 READ, aucun WRITE ou FLUSH.")
    historique["contre_epreuves"](cellules)


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    verifier_ancienne_archive(archive)
    valider(archive)
    invite(archive / "q35", archive.parent / "v025-alias-nvme-1312")
