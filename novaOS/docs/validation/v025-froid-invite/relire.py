# SPDX-License-Identifier: MIT
"""Relire les séries froides et réservées depuis l'archive privée, sans lancer de VM."""
import argparse
import hashlib
from pathlib import Path
import sys


def verifier(condition, contexte):
    if not condition:
        raise ValueError(contexte)


def sha(fichier):
    return hashlib.sha256(fichier.read_bytes()).hexdigest()


def verifier_series(archive, systeme):
    sys.path.insert(0, str(systeme / "novaOS/tests/vtd_natif"))
    import froid_q35
    from test_froid_invite import campagne, charger, lire_json, v3

    def lire(p):
        return lire_json(p.read_bytes())

    reference = archive.parent / "v025-agents-1213"
    acteur = reference / "elf-2/acteur.elf"
    pe = reference / "relais-2.efi"
    candidat = "4bca060d1bb9021ada0004534c8f9f6fceae9e5f"
    recu = archive / "recu.json"
    verifier(lire(recu)["novaOS"] == candidat, "révision de l'assemblage")
    verifier(sha(systeme / "components/.novacoreutils.json") == sha(recu), "assemblage")
    verifier(sha(acteur) == "ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3", "acteur")
    verifier(sha(pe) == "75d299600d991153fff2e7a414984755b30fb25c7e9667be33689f489ee77a06", "PE")
    modes = ("ok", "sans", "rupture", "epoque", "sortie-avant", "retrait-retour", "rupture-retour")
    generations = set()
    for nom, profil, memoire, essais in [
        ("froid-384", "froid", 384, modes),
        ("froid-4096", "froid", 4096, ("ok",)),
        ("historique-384", "amont", 384, ("ok",)),
    ]:
        d = archive / nom
        elf = archive / ("elf-" + profil)
        cas = [f"{profil}-{m}-{fam}" for m in essais for fam in ("tgp", "alx")]
        verifier(cas == (d / "selection").read_text().splitlines(), nom)
        verifier((d / "avant").read_bytes() == (d / "apres").read_bytes(), "produits")
        retrait = lire(d / "retrait.json")
        verifier(retrait["copie_supprimee"] and retrait["verrou_libere"], "retrait")
        verifier(len(retrait["controles"]) == len(cas), "série incomplète")
        verifier(set(retrait["bases"]) >= {"PK", "KEK", "db", "dbx"}, "bases")
        precedent = retrait["original"]
        froid = profil == "froid"
        rejets = positifs = 0
        if froid:
            for produit in ("novaos", "NOVAOS.ELF"):
                froid_q35.produits((elf / produit).read_bytes(), pe.read_bytes(), acteur.read_bytes())
            bilans = campagne(d, cas, acteur, memoire)
            rejets = sum(sum(x["rejets"].values()) for x in bilans.values())
            for isa in ("arm64", "x86_64"):
                verifier(bilans == lire(archive / f"relecture-{memoire}-{isa}.json"), isa)
        for k, c in zip(cas, retrait["controles"]):
            e = lire(d / k / "entrees.json")
            r = lire(d / k / "controle.json")
            o = r["ovmf"]
            cmd = o["commande"]
            verifier(r["verrou_libere"] and c["essai"] == k and c["bases_verifiees"], k)
            verifier(o["avant"]["bases"] == o["apres"]["bases"] == retrait["bases"], k)
            verifier(precedent == c["avant"] == o["avant"]["fichier"], k)
            verifier(c["apres"] == o["apres"]["fichier"], k)
            precedent = c["apres"]
            permis = {"certdb": "04000000", "VendorKeysNv": "01"}
            verifier(c["initialisations"].items() <= permis.items(), k)
            for option, valeur in (("-nic", "none"), ("-smp", "1"), ("-m", str(memoire))):
                verifier(cmd.count(option) == 1 and cmd[cmd.index(option)+1] == valeur, k)
            verifier(cmd[cmd.index("-machine")+1].split(",")[0] == "q35", k)
            verifier(not {"-net", "-netdev", "-qmp"}.intersection(cmd), k)
            verifier(e["revision"] == candidat and e["format_nvs"] == 3, k)
            verifier(e["memoire_mio"] == memoire and e["generation"] not in generations, k)
            generations.add(e["generation"])
            for cle, p in (("novaos", elf / "novaos"), ("NOVAOS.ELF", elf / "NOVAOS.ELF"),
                           ("acteur.elf", acteur), ("BOOTX64.EFI", pe), (".novacoreutils.json", recu)):
                verifier(sha(p) == e[cle], (k, cle))
            if froid:
                resultat = bilans[k]["bilan"]
                verifier(resultat["pages"] == resultat["tables"] == resultat["depots"] == 0, k)
                verifier(resultat["index"] is None and not resultat["route"] and not resultat["contexte"], k)
                verifier(resultat["eligible"] == k.startswith("froid-ok-"), k)
            else:
                texte, _ = charger(d, k)
                resultat = v3.relire(texte, k, memoire, e["generation"])
                verifier(resultat["pages"] == (258 if k.endswith("-tgp") else 259), k)
            verifier(resultat == o["resultat"], (k, "relecture"))
            verifier(resultat["voisin"] and not resultat["rendu"] and not resultat["depots"], k)
            positifs += int(resultat["eligible"])
        print(nom, len(cas), "éligibilités", positifs, "mutations froides refusées", rejets)
    trajets = lire(archive / "trajets.log")
    for famille, total in (("TGP", 40), ("ALX", 30)):
        lignes = trajets[famille]["trajets"]
        verifier(len(lignes) == total and not trajets[famille]["admission"], famille)
        verifier(all(x["verdict"] == "refus_alias_non_etablis" for x in lignes), famille)
    verifier("GM107" in trajets["ALX"]["exclusions"], "GM107")
    print(len(generations), "générations distinctes, 40 + 30 refus de trajets, veto GM107")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("assemblage", type=Path)
    args = parser.parse_args()
    verifier_series(args.archive.resolve(), args.assemblage.resolve())
