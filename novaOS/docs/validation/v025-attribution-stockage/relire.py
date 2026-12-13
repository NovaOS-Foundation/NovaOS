# SPDX-License-Identifier: MIT
"""Relire deux témoins READ et la durée de l'attribution locale sans ouvrir de VM."""
from hashlib import blake2b
import gzip
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
historique = run_path(str(ICI.parent / "v025-alias-nvme/relire.py"))
inv, registre, alias = (historique[k] for k in ("inv", "registre", "alias"))
exiger, h, commandes = (historique[k] for k in ("exiger", "h", "commandes"))
MODES = ("lecture", "retrait")
OS = "a48ee8e18b6da4a8e8704543d673fb1dd5d2aaca"
KERNEL = "e603fad22d7bec854332311ec36810d490051a0b"


def chaine(r, texte):
    # L'identité et les périodes viennent de la relecture des commandes,
    # des acteurs et du domaine. Les comparer aussi aux bornes voisines.
    marque = "ATTRIBUTION "
    lignes = [l for l in texte.splitlines()
              if l.startswith((marque, "ALIAS NVME ", "NVME "))]
    etapes = [i for i, l in enumerate(lignes) if l.startswith(marque)]
    exiger(len(etapes) == texte.count("ATTRIBUTION"), "Marque tronquée")
    attentes = [("ATTRIBUTION admission sid=48 index=0 octets=16384 titulaire=absent",
                 None, "ALIAS NVME phase=Admission geste=map ")]
    for bail in r["baux"]:
        identite = f"pid={bail['pilote']} epoque={bail['epoque']}"
        for phase in ("prepare", "actif", "avant_fin"):
            cle = f"{phase} {identite}"
            attentes.append((f"ATTRIBUTION {cle} sid=48 did=1 octets=16384 "
                             "locale=true titres=false motif=TitresAbsents",
                             "NVME emprunt " + cle, "NVME voisin " + cle + " "))
        fin = bail["fin"]
        exiger(fin in ("retire", "quarantaine"), "État terminal")
        if fin == "retire":
            avant = "NVME retrait epoque=" + str(bail["epoque"]) + " "
            attentes.append((f"ATTRIBUTION retrait {identite} reservation=maintenue",
                             "NVME registre avant_fin " + identite + " ", avant))
        else:
            avant = "NVME quarantaine "
        attentes.append((f"ATTRIBUTION fin {identite} etat={fin} emprunt=ferme",
                         avant, f"NVME emprunt fin {identite} etat={fin} disponible=false"))
    exiger(len(etapes) == len(attentes), "Nombre de bornes d'attribution")
    for i, (valeur, avant, apres) in zip(etapes, attentes):
        exiger(lignes[i] == valeur and i + 1 < len(lignes) and lignes[i+1].startswith(apres)
               and (avant is None or (i > 0 and lignes[i-1].startswith(avant))),
               "Chronologie " + valeur)
    return [lignes[i] for i in etapes]


def mutations(r, texte):
    lignes = chaine(r, texte)
    nombre = 0

    def refuser(copie):
        nonlocal nombre
        try:
            chaine(r, copie)
        except ValueError:
            nombre += 1
        else:
            raise ValueError("Altération de l'attribution acceptée")

    for ligne in lignes:
        exiger(texte.count(ligne) == 1, "Ambiguïté")
        for autre in ("", ligne + "\n" + ligne):
            refuser(texte.replace(ligne, autre, 1))
        for cle, valeur in re.findall(r"(\w+)=([^\s]+)", ligne):
            modifie = ligne.replace(cle + "=" + valeur, cle + "=autre", 1)
            refuser(texte.replace(ligne, modifie, 1))
    if len(r["baux"]) == 2:
        refuser(texte.replace(lignes[6], lignes[1], 1))
    refuser(texte.replace(lignes[1], "").replace(lignes[2], lignes[1] + "\n" + lignes[2]))
    return nombre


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
    exiger(h(man) == "e7a87260614af0e816a76b71c844d79f788ed5da19c142860e4dc575003001c7",
           "Référence f6ff9050")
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


def hotes(a):
    def lire(n):
        return (a / n).read_text()

    rep = a.parent / "v025-domaine-vide-nvme-1312"
    man = (rep / "MANIFESTE").read_bytes()
    exiger(h(man) == "df7445bf760e02ad776aaf453a85f26b8f70097fe1912c6336e89385048c7a43",
           "Référence e1aae20b")
    fichiers = {n: digest for digest, n in (l.split("  ", 1) for l in man.decode().splitlines())}

    def ancien(n):
        data = (rep / n).read_bytes()
        exiger(h(data) == fichiers[n], n)
        return data.decode()

    base, recu = (json.loads(lire(n)) for n in ("base-recu.json", "recu.json"))
    # Les preuves Git incluses dans quatre reçus font référence au commit
    # de l'intégrateur. Épingler chaque reçu complet à sa propre édition.
    exiger(h((a / "base-recu.json").read_bytes()) ==
           "fd46cc64885dd9ce3671aa29010c8c5c0c6cda65f516bb9a7e9f725da7c91474"
           and h((a / "recu.json").read_bytes()) ==
           "3a6a6da2cd8f306ce25d5a56390b38c7c77942a091ee538433de98b78592695d", "Reçus")
    exiger(len(base) == len(recu) == 10 and base["novaOS"] == "f5d3f9c82f9c98b05d5ddd2cba625b341daa3d80"
           and base["novaKernel"]["commit"] == "31027e10b2a8374c79c7d0a7df2094c87c37b807"
           and recu["novaOS"] == OS and recu["novaKernel"]["commit"] == KERNEL
           and all(recu[k]["commit"] == base[k]["commit"] for k in base if k not in ("novaOS", "novaKernel")), "Filiation")
    avant, apres = ({n: s for s, n in (l.split("  ", 1) for l in lire(nom).splitlines())}
                    for nom in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys()
           and {k for k in apres if avant[k] != apres[k]} == {"components/novakernel.lock.json"},
           "Verrous")
    for cle in (OS, KERNEL, "Périmètre relu 16", "Dépendances du typage Live vérifiées",
                "arm64 deux tests hôtes réussis", "x86_64 deux tests hôtes réussis"):
        exiger(cle in lire("parcours.log"), cle)
    dep = lire("live.d")
    exiger("pci_inventory.rs" in dep and "admission_a8.rs" in dep and "nvme_domain.rs" not in dep,
           "Filière passive")
    for ligne in lire("passif.sha256").splitlines():
        digest, n = ligne.split("  ")
        if n.startswith(("live-", "photo-")):
            exiger(digest + " " + n in lire("passif.log"), n)

    def comparer(nom, n, ignores=0, repetitions=2, supplement=False):
        fichier = nom + ".log"
        s, source = lire(fichier), ancien(fichier)
        noms = r"^test (\S+) \.\.\. (ignored)?"
        nouveaux = re.findall(noms, s, re.M)
        exiger(s.count("test result:") == repetitions ==
               s.count(f"test result: ok. {n} passed; 0 failed; {ignores} ignored;")
               and len(nouveaux) == repetitions * (n + ignores), nom)
        ajouts = [p for p in nouveaux if p[0].startswith((
            "hardware::nvme_domain::titulaire_attribution_et_duree",
            "hardware::pci_inventory::attribution_pci::tests::",
            "hardware::physical_dma::superviseur_nvme::tests::dossier_"))]
        exiger([p for p in nouveaux if p not in ajouts] == re.findall(noms, source, re.M),
               "Tests antérieurs " + nom)
        exiger((not supplement and not ajouts) or
               (supplement and len(set(ajouts)) == 13 and len(ajouts) == 26 and
                ajouts[:13] == ajouts[13:] and all(not ignore for _, ignore in ajouts)), "Tests ajoutés " + nom)
        refus = r"^(?:aarch64|x86_64) .*\bE\d{4}$"
        sondes = re.findall(refus, s, re.M)
        nouvelles = [l for l in sondes if "titre_emprunte" in l]
        exiger([l for l in sondes if l not in nouvelles] == re.findall(refus, source, re.M)
               and nouvelles == (["aarch64 titre_emprunte E0502", "x86_64 titre_emprunte E0502"]
                                  if supplement else []), "Sondes " + nom)

    for nom, n in (("emprunt", 57), ("registre", 66), ("alias", 83), ("invite", 95)):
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
    print("Deux ISA, 13 nouveaux tests distincts, emprunt exclusif E0502, 8 typages et 68 exclusions.")
    print("Dossiers inchangés, 40 + 30 refus, veto GM107, 48 sélecteurs.")


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    invite(archive / "q35", archive.parent / "v025-alias-nvme-1312")
    hotes(archive)
