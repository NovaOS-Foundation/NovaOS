# SPDX-License-Identifier: MIT
"""Relire séparément les décisions hôtes, le produit NVMe et les preuves antérieures."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
reference = run_path(str(ICI.parent / "v025-alias-nvme/relire.py"))
ancien = reference["ancien"]
exiger = ancien["exiger"]
OS = "c25b3f9a36547955d16a57e01221661299401a27"
NOYAU = "81ffb2e6434619c1eddfd73a777432503f3676af"
PILOTES = "af5747080584ada2f88130b2bdcec0f74b793dea"


def examiner_vues(partie):
    """Les attentes suivent les bornes, indépendamment de l'ordre des tests."""
    attendus = {}
    phases = ["Entree", "Passage", "Decision", "Retour"]

    def cas(nom, i, feuilles, motif=None, historique=False):
        releves = i + int(not historique)
        comptes = [4] * i + [feuilles] + [0] * (3 - i)
        descripteurs = sum(comptes) - int(nom.startswith("Feuille("))
        etapes = [int(j < i or motif is None) for j in range(4)]
        resultat = "Ok(())" if motif is None else f'Err("{motif}")'
        cle = (nom, phases[i])
        exiger(cle not in attendus, nom)
        attendus[cle] = (f"releves={releves} feuilles={comptes} descripteurs={descripteurs} "
                         f"bornes={etapes} issue={resultat}")

    cas("Conforme", 3, 4)
    ethernet = "feuille Ethernet discordante"
    nvme = "feuille NVMe discordante"
    for i in range(4):
        cas("Absence", i, 0, "vues absentes")
        cas(f"Feuille({i})", 0, i + 1, ethernet if i < 2 else nvme)
    cas("DescripteurTgp", 0, 2, ethernet)
    for nom in ("DescripteurPa", "DescripteurDroit"):
        cas(nom, 0, 4, nvme)
    cas("PerteFeuille", 3, 2, ethernet)
    cas("Feuille(3)", 3, 4, nvme)
    cas("Registre", 3, 0, "registre remplace")
    cas("ChangementVa", 3, 0, "bases virtuelles remplacees")
    cas("Provenance", 3, 0, "vues Provenance")
    cas("Suffixe", 3, 0, "vues Pages")
    for nom in ("BaseStockage", "PageEnTrop", "PageManquante", "Suffixe", "Translation", "Decalage"):
        cas(nom, 0, 0, "vues Pages")
    for nom, motif in (("Largeur", "Plage"), ("Parent", "Affectation"), ("Index", "Indice"),
                       ("AutreFonction", "Identite"), ("Provenance", "Provenance"),
                       ("AliasVirtuel", "ConflitVirtuel")):
        cas(nom, 0, 0, "vues " + motif)
    cas("SansReference", 0, 0, "reference NVMe absente", True)
    cas("Trou", 0, 0, "detention NVMe discordante", True)
    cas("RetourRoute", 3, 0, "detention NVMe discordante", True)
    cas("SendRetour", 3, 0, "Child ou SEND indisponible", True)
    lignes = re.findall(r"vues voisines cas=(\S+) cible=(\w+) (.+)$", partie, re.M)
    exiger(len(lignes) == partie.count("vues voisines cas=") == len(attendus) == 34, "série de vues")
    for nom, phase, constat in lignes:
        exiger(attendus.pop((nom, phase), None) == constat, nom + " / " + phase)
    exiger(not attendus, "série incomplète")


def mutations(partie):
    # Les témoins historiques impriment eux aussi « bornes=[1, 1, 1, 1] ».
    # Altérer la première occurrence du journal entier toucherait une autre série.
    partie = "\n".join(l for l in partie.splitlines() if "vues voisines cas=" in l)
    cible = next(l for l in partie.splitlines() if "vues voisines cas=Conforme " in l)
    for origine, copie in [
        ("descripteurs=16", "descripteurs=15"),
        ("feuilles=[4, 4, 4, 4]", "feuilles=[4, 3, 4, 4]"),
        ("bornes=[1, 1, 1, 1]", "bornes=[1, 1, 1, 0]"),
        ("registre remplace", "vues absentes"),
        ("vues ConflitVirtuel", "vues Pages"),
        ("cas=Absence cible=Passage", "cas=Absence cible=Retour"),
        (cible, ""), (cible, cible + "\n" + cible),
    ]:
        exiger(origine in partie, "mutation sans cible")
        try:
            modifiee = partie.replace(origine, copie, 1)
            examiner_vues(modifiee)
        except ValueError:
            continue
        raise ValueError("mutation acceptée " + origine)


def valider(d):
    def lire(p):
        return (d / p).read_text(encoding="utf-8")

    def index(p):
        return {nom: h for h, nom in (s.split("  ") for s in lire(p).splitlines())}

    def composants(nom, revision):
        recu = json.loads(lire(nom))
        exiger(len(recu) == 10 and recu["novaOS"] == revision, nom)
        return {k: v["commit"] for k, v in recu.items() if k != "novaOS"}

    base = composants("base-recu.json", "eea73837a0f6734e665102a90e927eaf71ce5220")
    exiger(base["novaKernel"] == "45604b28220d68dc242eaf71eca787180ed47b29" and
           base["novaDrivers"] == "7929b2b5ab7454f6ccdde8e34993b20811839247", "bases")
    exiger(composants("recu.json", OS) == dict(base, novaKernel=NOYAU, novaDrivers=PILOTES),
           "composants")
    avant, apres = map(index, ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} ==
           {"components/novakernel.lock.json", "components/novadrivers.lock.json"}, "verrous")
    for nom, n in (("raccords.sha256", 5), ("noyau.sha256", 2), ("pilote.sha256", 1)):
        lignes = lire(nom).splitlines()
        exiger(len(lignes) == n and all(l in lire("pre2.log").splitlines()[:8] for l in lignes), nom)

    produits = index("produits")
    exiger(len(produits) == 18 and all(re.fullmatch("[a-f0-9]{64}", s)
                                      for s in produits.values()), "produits")
    profils = (("continuite", 1, 2), ("froid", 20, 7), ("emprunt", 44, 14), ("registre", 53, 15),
               ("alias", 70, 16), ("vues", 78, 16), ("pre2", 78, 16), ("pre1", 77, 16))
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
            if nom not in ("vues", "pre2", "pre1"):
                exiger("vues voisines cas=" not in partie, nom + " réservé")
            if nom in ("vues", "pre2"):
                for ligne in ("vue_io_exacte 6c47bcc35ea22e9b18d0f08219488883a82eb60bf4092460db60abccd67ef124",
                              "feuille_x86 1c95ead4eae65a43c57480c60e4bcae8ee2b04dfd6d9dba625e4e07502e819fc"):
                    exiger(journal.splitlines().count(ligne) == 1, ligne)
                examiner_vues(partie)
                mutations(partie)
                tests = re.findall(r"^test .*::relais::vues_voisines::(\w+) \.\.\.", partie, re.M)
                exiger(len(set(tests)) == len(tests) == 8 and
                       {"feuille_alx_seule_et_exacte", "reservations_integrales_meme_hors_des_feuilles",
                        "vetos_historiques_avant_les_vues"} <= set(tests), "couverture")
            if nom in ("vues", "alias", "registre"):
                exiger(cpu + " registre_emprunte E0502" in journal, "emprunt du registre")
                for t in ("conflits_et_adjacence", "quarantaine_irreversible", "reprise_apres_retrait_confirme"):
                    exiger("::" + t + " ... ok" in partie, t)
            if nom in ("vues", "alias"):
                exiger(cpu + " cle_alias_double E0382" in journal, "seconde clé")
                for t in ("instance_nvme_sans_bouclage", "alias_nvme_unicite_et_conflit_hors_prefixe",
                          "une_feuille_identique_ne_vaut_pas_insertion",
                          "aucune_reference_ethernet_avec_un_alias_valide"):
                    exiger("::" + t + " ... ok" in partie, t)
        if nom in ("emprunt", "registre", "alias", "vues"):
            ancien["emprunt"](journal)
            cas = re.findall(r"superviseur NVMe cas=(\w+) motif=(\S+) reference=false$", journal, re.M)
            etats = re.findall(r"emprunt NVMe cas=(\w+) faits=", journal)
            exiger(len(cas) == 38 and cas == [
                (c, "Some(TitresAbsents)" if c in ("Prepare", "Actif") else "None") for c in etats
            ], "supervision sans titre")
    print("Par ISA, 78 tests, 16 refus de compilation, 34 parcours des vues dont 33 refus.")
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
                "types-pre2", "types-vtd-lab", "types-net-q35-lab", "noyau"):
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
        exiger(sha256(bilan.encode()).hexdigest() == "4721fdfafe2793bae7d05ed1a811f603925291c6561bc62ea58da0a74f709103", "relecture antérieure " + isa)
    trace = lire("contre-exemple-lecteur")
    exiger(trace.count("ancienne mutation hors série ") == 2 and
           trace.count("affectation NVMe cas=Conforme") == 2, "cible de la première mutation")
    print("Cinq consommateurs typés, 23 exclusions, ABI à 48 sélecteurs, veto GM107 conservé.")


def verifier_historique(d):
    # L'ancienne campagne reste l'unique source des commandes invitées.
    ancienne = d.parent / "v025-alias-nvme-1312"
    exiger(sha256((ancienne / "MANIFESTE").read_bytes()).hexdigest() ==
           "e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7", "manifeste historique")
    texte = StringIO()
    with redirect_stdout(texte):
        reference["hotes"](ancienne)
        reference["invite"](ancienne / "q35", d.parent / "v025-registre-nvme-1312")
    exiger(texte.getvalue() == (d / "historique-arm64").read_text(), "relecture historique")
    preuve = json.loads((ancienne / "q35/entrees.json").read_bytes())
    exiger(preuve["revision"] == "cdc0bfe1a1ede28d93fd5c5c395a49509efedee1", "produit historique")
    lignes = (d / "comparaison").read_text().splitlines()
    def comparer(champ):
        avant, apres = lignes[champ].split()[1:]
        exiger(avant == preuve[("noyau", "charge")[champ]] and
               re.fullmatch(r"[a-f0-9]{64}", apres), "produit " + str(champ))
        return avant == apres

    brut, elf = comparer(0), comparer(1)
    comparaison = (d / "comparaison-elf.json").read_bytes()
    exiger(sha256(comparaison).hexdigest() ==
           "9d9def9f4e052bd004a576b47d4518567d55d292aa05cf2365c19609928f3c4d", "relevé ELF")
    detail = json.loads(comparaison)
    exiger(lignes[0].split()[2] == "303f9af9c74838f3cfcf8c6eaf126fd7c240bd2fc18dd9f06a19d25864f4a543" and
           lignes[1].split()[2] == detail["candidat"] ==
           "d608f1cc1f3f876a9eddc64b87ed3366b705f9bdb0641d2f94c2d35ba28dc5b7" and
           detail["avant"] == preuve["charge"] and
           lignes[2] == "taille 6533072 6533072", "empreintes du candidat")
    exiger(detail["longueur_texte"] == 1298212 and detail["objets"] == 33 and
           len(detail["differences"]) == 12 and detail["total"] == 713548 and
           set(detail["acteurs"]) == {"driver", "block", "manager", "client"}, "périmètre READ")
    print("Texte et quatre acteurs READ identiques, 713548 octets différents dans 12 objets hors READ.")
    exiger(lignes[3] == "identique " + str(int(elf)), "comparaison ELF")
    print(f"Comparaison hors ligne, noyau brut identique={brut}, ELF dépouillé identique={elf}.")
    print("Q35 historique uniquement, produit af7373c2, 30 commandes administratives et 7 READ.")


if __name__ == "__main__":
    rep = Path(sys.argv[1])
    valider(rep)
    verifier_historique(rep)
