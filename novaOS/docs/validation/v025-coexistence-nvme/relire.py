# SPDX-License-Identifier: MIT
"""Rapprocher les deux titulaires, les titres et les bilans de stockage du même démarrage."""
from contextlib import redirect_stdout
from copy import deepcopy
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
OS = "2a62731d9518c97cdb3a5ab73f370938aa00c9ca"
NOYAU = "c2f783ab49d9b005359a4f67db3a471085a73900"


pre = run_path(str(ICI.parent / "v025-vues-voisines/relire.py"))
vues = run_path(str(ICI.parents[2] / "tests/vtd_natif/vues_nvme_q35.py"))
coexistence = run_path(str(ICI.parents[2] / "tests/vtd_natif/coexistence_nvme.py"))


def valider(d):
    def lire(p):
        return (d / p).read_text(encoding="utf-8")

    def index(p):
        return {nom: h for h, nom in (s.split("  ") for s in lire(p).splitlines())}

    def composants(nom, revision):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == revision, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "8414004469ceac7074a7c74c6c4ecbcd2c11c8be")
    exiger(base["novaKernel"] == "947f7d3f115a80a62cf22c10df5022996da654b7" and
           base["novaDrivers"] == "af5747080584ada2f88130b2bdcec0f74b793dea", "bases")
    exiger(composants("recu.json", OS) == dict(base, novaKernel=NOYAU),
           "composants")
    avant, apres = map(index, ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} ==
           {"components/novakernel.lock.json"}, "verrous")
    for nom, n in (("raccords.sha256", 4), ("noyau.sha256", 5)):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == n and all(l in lire("pre2.log").splitlines()[:9] for l in lignes), nom)

    produits = index("produits")
    exiger(len(produits) == 20 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    profils = (("continuite", 1, 2), ("froid", 20, 7), ("emprunt", 44, 14), ("registre", 53, 15),
               ("alias", 70, 16), ("vues", 78, 16), ("invite", 82, 16))
    for nom, nombre, refus in profils:
        journal = lire(nom + ".log")
        blocs = re.split(r"^(aarch64|x86_64) ([a-f0-9]{64})$", journal, flags=re.M)
        exiger(blocs[1::3] == ["aarch64", "x86_64"], nom)
        for cpu, sha, partie in zip(blocs[1::3], blocs[2::3], blocs[3::3]):
            exiger(partie.count("test result:") == 1 and
                   f"test result: ok. {nombre} passed; 0 failed;" in partie, nom + cpu)
            exiger(sha == produits[f"OS-build/{nom}/{cpu}"], nom + cpu)
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == refus, cpu)
            if nom not in ("vues", "invite"):
                exiger("vues voisines cas=" not in partie, nom + " réservé")
            if nom in ("vues", "invite"):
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
            if nom != "invite":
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
    for nom in ("types-verif", "types-nvme-registre-lab", "types-nvme-lab", "types-pre1", "types-pre2", "types-nvme-titulaire-lab",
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
        exiger(sha256(bilan.encode()).hexdigest() == "2c9ad8106ca56011ac999fd000da9c7ca2251997e5e08ba79a80f43f97b76baa", "relecture antérieure " + isa)
    exclusions = lire("exclusions-vues.log").splitlines()
    exiger(len(set(exclusions)) == len(exclusions) == 14 and all(
        "nvme-vues-lab" in r and "Registre NVMe" in r for r in exclusions), "exclusions des vues")
    exclusions = lire("exclusions-titulaire.log").splitlines()
    exiger(len(set(exclusions)) == len(exclusions) == 15 and all(
        "nvme-titulaire-lab" in r and "Registre NVMe" in r for r in exclusions), "exclusions de coexistence")
    print("Sept consommateurs typés, 52 refus de construction, ABI à 48 sélecteurs, veto GM107 conservé.")


def h(data):
    return sha256(data).hexdigest()


MODES = inv["MODES"]
DEMARRAGES = (*MODES, "pertes")
CD = (*MODES[:-1], "pertes")


def produits(d):
    r = json.loads((d / "entrees.json").read_bytes())
    exiger(r["revision"] == OS and r["recu"] == h((d.parent / "recu.json").read_bytes()), "Révision")
    elf = gzip.decompress((d / "charge.elf.gz").read_bytes())
    exiger(h(elf) == r["charge"] and elf[18:20] == b"\x3e\x00", "ELF x86_64")
    indices = json.loads((d / "positions.json").read_bytes())
    exiger(set(indices) == set(r["acteurs"]) == {"driver", "client", "block", "manager", "titulaire"}, "Acteurs")
    for nom, (debut, n) in indices.items():
        exiger(0 <= debut < debut + n <= len(elf), "Emplacement")
        image = elf[debut:debut+n]
        exiger(h(image) == r["acteurs"][nom] and elf.count(image) == 1, nom)
    for mode in CD:
        choix = "lecture-pertes" if mode == "pertes" else mode
        conf = (d / mode / "limine.conf").read_bytes()
        exiger(h(conf) == r[mode]["conf"] and conf.count(b"cmdline:") == 1
               and conf.endswith((blake2b(elf).hexdigest() + "\n    cmdline: nvme-" + choix + "\n").encode()),
               "Sélection de démarrage")
    return r


commandes = run_path(str(ICI.parent / "v025-registre-nvme/relire.py"))["commandes"]


def contre_epreuves(cellules, profil):
    # La création du Child intercalaire décale les PID du deuxième bail.
    # Déterminer les deux cibles dans ce démarrage seulement, puis demander
    # au lecteur NVMe historique de rejeter chaque copie réempreintée.
    lecture = cellules[profil]
    premier, second = historique["relire"](lecture)["baux"]
    a, b = premier["pilote"], second["pilote"]
    av, ap = premier["epoque"], second["epoque"]
    exiger(a != b and av != ap, "Deux pilotes et deux époques")
    ecarts = [
        (profil, "serie.log", f"NVME emprunt prepare pid={a} ".encode(),
         f"NVME emprunt prepare pid={b} ".encode()),
        (profil, "serie.log", f"NVME emprunt actif pid={b} epoque={ap}".encode(),
         f"NVME emprunt actif pid={b} epoque={av}".encode()),
        (profil, "serie.log", b"mapping=8192", b"mapping=16384"),
        (profil, "serie.log", b"route=inconnue", b"route=0"),
        (profil, "trace.log", b"completion cid 8 cqid 1", b"completion cid 7 cqid 1"),
        (profil, "trace.log", b"sqid 1 opc 0x2", b"sqid 1 opc 0x1"),
        (profil, "trace.log", b"sqid 1 opc 0x2", b"sqid 1 opc 0x0"),
    ]
    if profil == "lecture":
        ecarts.extend([
            ("retrait", "serie.log", b"etat=quarantaine", b"etat=retire"),
            ("retrait", "serie.log", b"disponible=false", b"disponible=true"),
            ("client", "serie.log", b"retrait_confirme=true", b"retrait_confirme=false"),
            ("absent", "serie.log", b"NVME admission", b"NVME emprunt actif pid=1 epoque=1\nNVME admission"),
        ])
    for mode, nom, source, cible in ecarts:
        c = deepcopy(cellules[mode])
        historique["relire"](c)
        brut = historique["piece"](c, nom)
        exiger(source in brut and source != cible, "Mutation sans cible")
        historique["remplacer"](c, nom, brut.replace(source, cible, 1))
        try:
            historique["relire"](c)
        except ValueError:
            continue
        raise ValueError(f"Mutation acceptée {mode} {source!r}")
    print(profil, a, b, len(ecarts), "mutations NVMe rejetées après recalcul des empreintes")


def invite(d, reference):
    # La série historique sert uniquement à comparer les commandes et les
    # acteurs. Aucune identité de bail n'est transférée entre les deux séries.
    manifeste = (reference / "MANIFESTE").read_bytes()
    exiger(h(manifeste) == "8d468f913d41f3fca6d31f28144ca8e403f9188dd567b6b550f4b7006afd352e",
           "Référence 65a388d8")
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
    commun = StringIO()
    with redirect_stdout(commun):
        coexistence["relire"](d, reference)
    for isa in ("arm64", "x86_64"):
        exiger(commun.getvalue() == (d.parent / ("coexistence-" + isa)).read_text(), isa)
    exiger(commun.getvalue().startswith(mesures.getvalue()) and
           "54 mutations de coexistence rejetées sur copies." in commun.getvalue(), "coexistence")
    print(commun.getvalue()[len(mesures.getvalue()):], end="")
    entrees = produits(d)
    exiger(comparaison["revision"] == "b94fd590a6ef83e5ffc8996cb10048c2af57602b", "référence des chargeurs")
    # enroll-config inscrit le condensat de la configuration du candidat.
    # Les empreintes de PE doivent donc être vérifiées dans leur propre série.
    chargeurs = [l.split() for l in (d.parent / "chargeurs").read_text().splitlines()]
    exiger(len(chargeurs) == 4 and len({l[1] for l in chargeurs}) == 1 and
           len({l[3] for l in chargeurs}) == 1, "géométrie du chargeur")
    for mode, (n, rang, taille, brut, avant, apres) in zip(CD, chargeurs):
        initial = "lecture" if n == "pertes" else n
        exiger(n == mode and int(rang) > 0 and int(taille) == 2 * blake2b().digest_size and
               re.fullmatch("[a-f0-9]{64}", brut) and avant == comparaison[initial]["boot"] and
               apres == entrees[n]["boot"] and avant != apres, "chargeur " + mode)
    exiger({k: v for k, v in entrees["acteurs"].items() if k != "titulaire"} ==
           comparaison["acteurs"], "acteurs différents")
    print("Quatre acteurs de stockage identiques à 65a388d8 et titulaire distinct dans le même ELF.")
    f = json.loads((d / "retrait.json").read_bytes())
    exiger(f["copie_supprimee"] and f["verrou_libere"] and not f["avant_ouverture"]
           and set(f["bases"]) >= {"PK", "KEK", "db", "dbx"}
           and tuple(x["essai"] for x in f["controles"]) == DEMARRAGES, "Magasin")
    precedent = f["original"]
    cellules, resultats = {}, []
    admin = lectures = octets = livres = 0
    for mode, controle in zip(DEMARRAGES, f["controles"]):
        profil = "lecture" if mode == "pertes" else mode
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
        exiger(c["sha256_iso"] == entrees[cd]["iso"] and c["profil"] == profil, "CD du scénario")
        inv["configuration"](profil, cmd)
        cellules[mode] = c
        resultat, _ = inv["verifier"](profil, c)
        resultats.append(resultat)
        ancien_bilan = precedent_json(profil + "/bilan")
        lignes = commandes(c)
        exiger(lignes == commandes(ancien_bilan)
               and c["sha256_raw_avant"] == c["sha256_raw_apres"] == ancien_bilan["sha256_raw_avant"]
               and c["lecture_hote"] == ancien_bilan["lecture_hote"]
               and c["trace"]["read_lba_nblocs_octets"] == ancien_bilan["trace"]["read_lba_nblocs_octets"],
               "Support, commande ou octets différents " + mode)
        if mode == "pertes":
            exiger((admin, lectures, octets, livres) == (30, 7, 10752, 10240), "Quatre témoins de référence")
        admin += sum(l.startswith(b"pci_nvme_admin_cmd ") for l in lignes)
        lectures += sum(l.startswith(b"pci_nvme_io_cmd ") for l in lignes)
        tailles = [int(l.split(b" count ")[1].split()[0])
                   for l in lignes if l.startswith(b"pci_nvme_read ")]
        octets += sum(tailles)
        if resultat["read_client"]:
            exiger(len(tailles) == resultat["read_client"], "Livraison incomplète")
            livres += sum(tailles)
    for isa in ("arm64", "x86_64"):
        exiger(json.loads((d / isa).read_bytes()) == resultats[:-1], isa)
    exiger((admin, lectures, octets, livres) == (46, 13, 20992, 20480), "Activité du contrôleur")
    print("4 témoins, 30 commandes administratives et 7 READ. Variante 16 et 6. Aucun WRITE ou FLUSH.")
    # Rejouer les cibles de l'ancienne édition et de la nouvelle sans
    # transférer une identité entre deux séries.
    anciens = {m: precedent_json(m + "/bilan") for m in MODES}
    historique["contre_epreuves"](anciens)
    contre_epreuves(anciens, "lecture")
    contre_epreuves(cellules, "lecture")
    contre_epreuves(cellules, "pertes")


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    valider(archive)
    invite(archive / "q35", archive.parent / "v025-voisin-invite-1312")
