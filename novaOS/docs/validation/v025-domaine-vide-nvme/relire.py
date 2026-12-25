# SPDX-License-Identifier: MIT
"""Relire le domaine RAM, son voisin et les preuves de construction sans VM."""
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
BASE = "1c74711e693ff4d3e329f8337c241aeaf15c617d"
NOYAU_BASE = "c2f783ab49d9b005359a4f67db3a471085a73900"
CANDIDAT = "b2f24d128aa46bdc235d6ee6bd878d89e73bfae8"
NOYAU = "31027e10b2a8374c79c7d0a7df2094c87c37b807"
ISA = ("arm64", "x86_64")
CPU = ("aarch64", "x86_64")
precedent = run_path(str(ICI.parent / "v025-coexistence-nvme/relire.py"))
domaine = run_path(str(ICI.parents[2] / "tests/vtd_natif/domaine_nvme.py"))
exiger = precedent["exiger"]
h = precedent["h"]


def empreintes(texte):
    lignes = texte.splitlines()
    table = {p: s for s, p in (l.split("  ", 1) for l in lignes)}
    exiger(len(table) == len(lignes) and all(re.fullmatch(r"[a-f0-9]{64}", s)
                                           for s in table.values()), "Empreintes")
    return table


def reference(archive):
    manifeste = (archive / "MANIFESTE").read_bytes()
    exiger(h(manifeste) == domaine["MANIFESTE"], "Référence 6439a1ef")
    index = empreintes(manifeste.decode())

    def relire(nom):
        brut = (archive / nom).read_bytes()
        exiger(h(brut) == index[nom], nom)
        return brut.decode()
    return relire


def hotes(d, relire):
    def lire(p):
        return (d / p).read_text(encoding="utf-8")

    def composants(nom, revision):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == revision, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", BASE)
    exiger(base["novaKernel"] == NOYAU_BASE and
           base["novaDrivers"] == "af5747080584ada2f88130b2bdcec0f74b793dea" and
           base["novaNet"] == "bf3f5920e43b8e17a1a4924e844ef6739a362742", "Bases")
    exiger(composants("recu.json", CANDIDAT) == dict(base, novaKernel=NOYAU), "Filiation")
    avant, apres = (empreintes(lire(n)) for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}
           and avant == empreintes(relire("verrous-final")), "Verrous")
    fichiers = empreintes(lire("noyau.sha256"))
    raccords = empreintes(lire("raccords.sha256"))
    exiger(len(fichiers) == 4 and len(raccords) == 3 and
           {**fichiers, **raccords} == empreintes(lire("pre1.log")), "Projection de typage")
    exiger(h(lire("predicats").encode()) ==
           "8b280bfb05a68d9afcd235f7fba5cf7092df774eb846350216603a0d39f7ed03",
           "Prédicats de la voie froide et sources inchangées")
    produits = empreintes(lire("produits"))
    exiger(len(produits) == 22, "Produits hôtes")
    for isa in ISA:
        exiger(lire("historique-" + isa) == relire("bilan-" + isa), "Relecture de référence")
    # Chaque occurrence de test et chaque motif de refus historique reste
    # rattaché à sa propre suite. Les effectifs comprennent les recouvrements.
    def noms(s):
        return re.findall(r"^test (\S+) \.\.\. (ignored)?", s, re.M)

    def verifier(nom, n, ignores=0, repetitions=2):
        fichier = nom + ".log"
        s, historique = lire(fichier), relire(fichier)
        exiger(noms(s) == noms(historique) and len(noms(s)) == repetitions * (n + ignores), nom)
        exiger(s.count("test result:") == repetitions ==
               s.count(f"test result: ok. {n} passed; 0 failed; {ignores} ignored;"), nom)
        refus = r"^(?:aarch64|x86_64) .*\bE\d{4}$"
        exiger(re.findall(refus, s, re.M) == re.findall(refus, historique, re.M), "Sondes " + nom)
        return s

    natif = fichiers["novaOS/kernel/src/hardware/physical_dma/natif.rs"]
    profils = (("continuite", 1, 0), ("froid", 20, 1), ("emprunt", 44, 2),
               ("registre", 53, 2), ("alias", 70, 2), ("vues", 78, 2), ("invite", 82, 2),
               ("reservation", 62, 0))
    for nom, n, ignores in profils:
        journal = verifier(nom, n, ignores)
        exiger(journal.splitlines()[0] == "natif.rs " + natif, "Source " + nom)
        for cpu in CPU:
            exiger(cpu + " " + produits[f"OS-build/{nom}/{cpu}"] in journal.splitlines(), cpu)
    verifier("cooperation", 70, 2)
    for cpu, isa in zip(CPU, ISA):
        verifier("5u-" + cpu, 25, repetitions=1)
        for nom in ("registre", "emprunt", "invite"):
            verifier(f"pci-{nom}-{isa}", 18, repetitions=1)
    journal = lire("domaine.log")
    exiger(journal.splitlines()[0] == "natif.rs " + natif, "Prédicat partagé")
    tests = ["appelant_etranger_et_perte_memorisee_aux_deux_bornes",
             "domaine_seul_jeton_precedent_et_fin_unique",
             "refus_a_la_constitution_et_epoque_sans_bouclage",
             "vetos_du_domaine_avant_constat_et_au_retour"]
    sondes = ["doubler E0382", "fabriquer E0451", "jeton_lu E0616", "ancien_lu E0616",
              "ancien_double E0382", "domaine_emprunt_actif E0499"]
    for cpu in CPU:
        somme = produits[f"OS-build/domaine/{cpu}"]
        prefixe, suite = journal.split(cpu + " " + somme + "\n")
        exiger(prefixe.splitlines()[-6:] == [cpu + " " + s for s in sondes], "Prêts " + cpu)
        tests_cpu, suite = suite.split("test result:", 1)
        exiger(suite.startswith(" ok. 5 passed; 0 failed; 0 ignored;"), cpu)
        exiger(re.findall(r"^test hardware::physical_dma::natif::domaine_vide::tests::(\w+) \.\.\. ok$",
                          tests_cpu, re.M) == tests, cpu)
    print("Par ISA, 5 tests du profil dont 4 du domaine RAM, 6 usages refusés par le compilateur.")
    print("559 passages historiques réussis par ISA, 13 ignorés, suites avec recouvrements.")
    for nom in ("verif", "pre1", "nvme-domaine-lab", "nvme-titulaire-lab", "nvme-vues-lab",
                "nvme-registre-lab", "nvme-lab", "net-q35-lab", "vtd-lab"):
        s = lire("types-" + nom + ".log")
        exiger("Finished" in s and not re.search(r"^error|SIGABRT|rust-objcopy|unexpected .cfg", s, re.M), nom)
    for suffixe, n in (("", 13), ("-registre", 10), ("-vues", 14), ("-titulaire", 15), ("-domaine", 16)):
        lignes = lire("exclusions" + suffixe + ".log").splitlines()
        exiger(len(lignes) == len({tuple(l.split()[:2]) for l in lignes}) == n, "Profils " + suffixe)
        if suffixe == "-domaine":
            exiger(all("nvme-domaine-lab" in l and "Registre NVMe" in l for l in lignes), "Sélection")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "ABI")
    trajets = json.loads(lire("trajets.log"))
    exiger(trajets == json.loads(relire("trajets.log")), "Écart des dossiers")
    for famille, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[famille]
        exiger(t["admission"] is False and n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"]), famille)
        exiger(("GM107" in t["exclusions"]) == (famille == "ALX"), "GM107")
    print("Huit profils typés, 68 constructions exclues, ABI 48, refus sur dossiers 40 + 30, veto GM107.")


MODES = precedent["MODES"]
DEMARRAGES = domaine["CAS"]
CD = precedent["CD"]
inv = precedent["inv"]
commandes = precedent["commandes"]
stockage = precedent["historique"]


def alterer(cellule, nom, evenement, champ, remplacement):
    # Modifier une seule ligne du producteur choisi. Sur deux vCPU,
    # plusieurs producteurs peuvent employer le même nom de champ.
    copie = deepcopy(cellule)
    lignes = stockage["piece"](copie, nom).splitlines(keepends=True)
    rang = next((i for i, l in enumerate(lignes) if l.startswith(evenement) and champ in l), None)
    exiger(rang is not None and champ != remplacement and lignes[rang].count(champ) == 1,
           f"Cible de mutation {evenement!r} {champ!r}")
    lignes[rang] = lignes[rang].replace(champ, remplacement, 1)
    stockage["remplacer"](copie, nom, b"".join(lignes))
    return copie


def contre_epreuves(cellules, profil):
    premier, second = stockage["relire"](cellules[profil])["baux"]
    a, b = premier["pilote"], second["pilote"]
    av, ap = premier["epoque"], second["epoque"]
    exiger(a != b and av != ap, "Deux pilotes et deux époques")
    debut = f"NVME emprunt prepare pid={a} ".encode()
    suite = f"NVME emprunt actif pid={b} ".encode()
    ecarts = [
        (profil, debut, f"pid={a} ".encode(), f"pid={b} ".encode()),
        (profil, suite, f"epoque={ap}".encode(), f"epoque={av}".encode()),
        (profil, debut, b"mapping=8192", b"mapping=16384"),
        (profil, debut, b"route=inconnue", b"route=0"),
        (profil, b"pci_nvme_enqueue_req_completion ", b"cid 8 cqid 1", b"cid 7 cqid 1"),
        (profil, b"pci_nvme_io_cmd ", b"sqid 1 opc 0x2", b"sqid 1 opc 0x1"),
        (profil, b"pci_nvme_io_cmd ", b"sqid 1 opc 0x2", b"sqid 1 opc 0x0"),
    ]
    if profil == "lecture":
        ecarts.extend([
            ("retrait", b"NVME emprunt fin ", b"etat=quarantaine", b"etat=retire"),
            ("retrait", b"NVME emprunt fin ", b"disponible=false", b"disponible=true"),
            ("client", b"NVME fermeture ", b"retrait_confirme=true", b"retrait_confirme=false"),
            ("absent", b"NVME admission PCI ", b"NVME admission",
             b"NVME emprunt actif pid=1 epoque=1\nNVME admission"),
        ])
        # Même champ à une autre borne. L'emprunt NVMe doit encore être
        # recevable et le contrôle RAM doit diagnostiquer la substitution.
        copie = alterer(cellules["retrait"], "serie.log", b"DOMAINE RAM avant_fin retour ",
                        b"disponible=false", b"disponible=true")
        bilan, serie, _ = domaine["stockage"]("retrait", copie)
        try:
            domaine["confronter"]("retrait", bilan, serie)
        except ValueError as refus:
            exiger("DOMAINE RAM avant_fin retour" in str(refus), "Premier refus du domaine RAM")
        else:
            raise ValueError("Disponibilité RAM substituée")
        print("Champ disponible isolé sur copie réempreintée, stockage intact et refus RAM.")
    for mode, evenement, champ, remplacement in ecarts:
        nom = "trace.log" if evenement.startswith(b"pci_nvme_") else "serie.log"
        copie = alterer(cellules[mode], nom, evenement, champ, remplacement)
        try:
            stockage["relire"](copie)
        except ValueError:
            continue
        raise ValueError(f"Mutation acceptée {mode} {evenement!r} {champ!r}")
    print(profil, a, b, len(ecarts), "mutations NVMe rejetées après recalcul des empreintes")


def produits(d):
    r = json.loads((d / "entrees.json").read_bytes())
    exiger(r["revision"] == CANDIDAT and r["recu"] == h((d.parent / "recu.json").read_bytes()), "Révision")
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


def invite(d, archive):
    relire = reference(archive)

    def precedent_json(nom):
        return json.loads(relire("q35/" + nom + ".json"))

    comparaison = precedent_json("entrees")
    sortie = StringIO()
    with redirect_stdout(sortie):
        domaine["relire"](d, archive)
    bilan = sortie.getvalue()
    for isa in ISA:
        for module in ("superviseur", "registre", "alias", "vues", "coexistence", "domaine"):
            preuve = (d.parent / (module + "-" + isa)).read_text()
            exiger(preuve and (bilan == preuve if module == "domaine" else bilan.startswith(preuve)),
                   "Relecture " + module + " " + isa)
        log = (d.parent / ("mutations-q35-" + isa + ".log")).read_text()
        exiger(log.rstrip().endswith("OK") and "Ran " in log, "Mutations Q35 " + isa)
    exiger("62 mutations du domaine RAM rejetées sur copies." in bilan, "Couverture des mutations")
    print(bilan, end="")
    entrees = produits(d)
    exiger(comparaison["revision"] == domaine["MESURE"], "Référence des chargeurs")
    # enroll-config inscrit le condensat de la configuration du candidat.
    # Les empreintes de PE doivent donc être vérifiées dans leur propre série.
    chargeurs = [l.split() for l in (d.parent / "chargeurs").read_text().splitlines()]
    exiger(len(chargeurs) == 4 and len({l[1] for l in chargeurs}) == 1 and
           len({l[3] for l in chargeurs}) == 1, "géométrie du chargeur")
    for mode, (n, rang, taille, brut, avant, apres) in zip(CD, chargeurs):
        exiger(n == mode and int(rang) > 0 and int(taille) == 2 * blake2b().digest_size and
               re.fullmatch("[a-f0-9]{64}", brut) and avant == comparaison[n]["boot"] and
               apres == entrees[n]["boot"] and avant != apres, "chargeur " + mode)
    exiger(entrees["acteurs"] == comparaison["acteurs"], "Cinq acteurs identiques")
    f = json.loads((d / "retrait.json").read_bytes())
    exiger(f["copie_supprimee"] and f["verrou_libere"] and not f["avant_ouverture"]
           and set(f["bases"]) >= {"PK", "KEK", "db", "dbx"}
           and tuple(x["essai"] for x in f["controles"]) == DEMARRAGES, "Magasin")
    precedent_magasin = f["original"]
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
               and avant["fichier"] == controle["avant"] == precedent_magasin
               and apres["fichier"] == controle["apres"], "Continuité OVMF")
        for etat in (avant, apres):
            exiger(all({"certdb": "04000000", "VendorKeysNv": "01"}.get(k) == v
                       for k, v in etat["exceptions"].items()), "Initialisation du magasin")
        precedent_magasin = controle["apres"]
        cd = "lecture" if mode == "absent" else mode
        exiger(c["sha256_iso"] == entrees[cd]["iso"] and c["profil"] == profil, "CD du scénario")
        inv["configuration"](profil, cmd)
        cellules[mode] = c
        resultat, _ = inv["verifier"](profil, c)
        resultats.append(resultat)
        ancien_bilan = precedent_json(mode + "/bilan")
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
    for profil in ("lecture", "pertes"):
        contre_epreuves(cellules, profil)
    lignes = []
    for mode, c in cellules.items():
        serie = domaine["piece"](c, "serie.log", c["sha256_serie"]).decode(errors="replace")
        bornes = [l for l in serie.splitlines() if l.startswith("DOMAINE RAM ") and " retour eth=" in l]
        exiger(len(bornes) == serie.count("motif=TitresAbsents reference=false"), "Nombre de refus " + mode)
        oui = sum(" decision=true " in l for l in bornes)
        retour = sum(" retour=true " in l for l in bornes)
        print(mode, "bornes / décisions / retours", len(bornes), oui, retour)
        lignes.extend(bornes)
    exiger(len(lignes) == 18, "Trois bornes par bail")
    print("TitresAbsents aux 18 bornes, aucun transfert Ethernet.")


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    comparaison = archive.parent / "v025-coexistence-nvme-1312"
    hotes(archive, reference(comparaison))
    invite(archive / "q35", comparaison)
