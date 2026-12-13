# SPDX-License-Identifier: MIT
"""Relire la tranche NVMe, y compris les refus sur copies des mesures réelles."""
import copy
import gzip
from hashlib import blake2b, sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2] / "tests"))
from nvme_emprunt import piece, relire
from nvme_emprunt_test import remplacer

ancien = run_path(str(ICI.parent / "v025-emprunt-nvme/relire.py"))
exiger = ancien["exiger"]
MODES = ("lecture", "retrait", "client", "absent")
HOTE = "5078ce2b9fcbd0ae00d305263a87970b677c3df7"
INVITE = "1679e1cc57e8ee8afa775457ac1d91ba5c148502"
NOYAU = "9abc9382443319f1e8ba5dac765bf50184740447"


def h(brut):
    return sha256(brut).hexdigest()


def hotes(d):
    def lire(p):
        return (d / p).read_text()

    def recu(nom, os, noyau):
        r = json.loads(lire(nom))
        exiger(len(r) == 10 and r["novaOS"] == os and r["novaKernel"]["commit"] == noyau, nom)
        return {k: v["commit"] for k, v in r.items() if k != "novaOS"}

    base = recu("base-recu.json", "6f6e164099dd3b8a778d8d1f422413d6b064a8e3", "ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556")
    actif = recu("recu.json", HOTE, NOYAU)
    exiger(actif == recu("recu-q35.json", INVITE, NOYAU) == dict(base, novaKernel=NOYAU), "Fournisseurs")
    avant, apres = ({p: s for s, p in (l.split("  ") for l in lire(n).splitlines())}
                    for n in ("verrous", "verrous-final"))
    exiger(len(avant) == 9 and avant.keys() == apres.keys() and
           {k for k in avant if avant[k] != apres[k]} == {"components/novakernel.lock.json"}, "Verrous")
    for nom, n in (("froid", 20), ("reservation", 62), ("continuite", 1), ("cooperation", 70),
                   ("emprunt", 32), ("pre1", 32)):
        journal = lire(nom + ".log")
        exiger(journal.count("test result:") == 2 and
               journal.count(f"test result: ok. {n} passed; 0 failed;") == 2, nom)
    for nom in ("froid", "emprunt"):
        journal = lire(nom + ".log")
        for controle in ("relais", "voisin"):
            resultat = ancien["historique"][controle](journal)
            if nom == "emprunt":
                print(resultat)
    courant = lire("emprunt.log")
    ancien["emprunt"](courant)
    for cas in ("avant_controleur", "fermeture_et_quarantaine", "retrait_sans_confusion_de_bail"):
        exiger(courant.count("::titulaire_" + cas + " ... ok") == 2, cas)
    produits = {p: s for s, p in (l.split("  ") for l in lire("produits").splitlines())}
    exiger(len(produits) == 10, "Produits hôtes")
    for cpu in ("aarch64", "x86_64"):
        exiger(courant.splitlines().count(cpu + " suivi_double E0382") == 1, cpu)
        for mode, nombre in (("froid", 7), ("emprunt", 10)):
            journal = lire(mode + ".log")
            exiger(len(re.findall("^" + cpu + r" \w+ E\d{4}$", journal, re.M)) == nombre, cpu)
            exiger(journal.splitlines().count(cpu + " " + produits[f"OS-build/{mode}/{cpu}"]) == 1, cpu)
    for isa in ("arm64", "x86_64"):
        for prefixe in ("mutations-", "mutations-q35-"):
            j = lire(prefixe + isa + ".log")
            exiger("Ran 9 tests" in j and j.rstrip().endswith("OK"), isa)
    for profil in ("types-verif", "types-vtd-lab", "types-net-q35-lab", "verification-q35"):
        journal = lire(profil + ".log")
        exiger("Finished" in journal and "SIGABRT" not in journal and "error[" not in journal, profil)
    # La première construction a terminé malgré un avertissement sur
    # l'outil hôte. Exiger une seconde liaison propre du produit exact.
    exiger("R_X86_64_64" in lire("noyau.log") and "SIGABRT" in lire("noyau-q35.log")
           and "Finished" in lire("noyau-q35.log"), "Journaux initiaux")
    entrees = json.loads(lire("q35/entrees.json"))
    exiger([l.split()[0] for l in lire("reconstruction").splitlines()] ==
           [entrees["noyau"]] * 2 + [entrees["charge"]] * 2, "Reconstruction différente")
    exiger(len(set(lire("exclusions.log").splitlines())) == 13, "Exclusions")
    exiger("48 sélecteurs" in lire("abi") and lire("abi").count("\nOK\n") == 2, "Registre")
    trajets = json.loads(lire("trajets.log"))
    for famille, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[famille]
        exiger(t["admission"] is False and n == len(t["trajets"])
               and all(x["verdict"] == "refus_alias_non_etablis" for x in t["trajets"]), famille)
        exiger(("GM107" in t["exclusions"]) == (famille == "ALX"), "GM107")
        print(famille, n, "refus")
    print("Par ISA, 19 emprunts sans référence Ethernet, aucune préparation")


def produits(d):
    r = json.loads((d / "entrees.json").read_bytes())
    exiger(r["revision"] == INVITE and r["recu"] == h((d.parent / "recu-q35.json").read_bytes()), "Révision")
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


def contre_epreuves(cellules):
    ecarts = [
        ("lecture", "serie.log", b"prepare pid=3", b"prepare pid=6"),
        ("lecture", "serie.log", b"actif pid=6 epoque=2", b"actif pid=6 epoque=1"),
        ("lecture", "serie.log", b"mapping=8192", b"mapping=16384"),
        ("lecture", "serie.log", b"route=inconnue", b"route=0"),
        ("lecture", "trace.log", b"completion cid 8 cqid 1", b"completion cid 7 cqid 1"),
        ("lecture", "trace.log", b"sqid 1 opc 0x2", b"sqid 1 opc 0x1"),
        ("lecture", "trace.log", b"sqid 1 opc 0x2", b"sqid 1 opc 0x0"),
        ("retrait", "serie.log", b"etat=quarantaine", b"etat=retire"),
        ("retrait", "serie.log", b"disponible=false", b"disponible=true"),
        ("client", "serie.log", b"retrait_confirme=true", b"retrait_confirme=false"),
        ("absent", "serie.log", b"NVME admission", b"NVME emprunt actif pid=3 epoque=1\nNVME admission"),
    ]
    for mode, nom, source, cible in ecarts:
        c = copy.deepcopy(cellules[mode])
        brut = piece(c, nom)
        exiger(source in brut, "Mutation sans cible")
        remplacer(c, nom, brut.replace(source, cible, 1))
        try:
            relire(c)
        except ValueError:
            continue
        raise ValueError(f"Mutation acceptée {mode} {source!r}")
    print(len(ecarts), "mutations des mesures rejetées après recalcul des empreintes")


def invite(d):
    entrees = produits(d)
    f = json.loads((d / "retrait.json").read_bytes())
    exiger(f["copie_supprimee"] and f["verrou_libere"] and not f["avant_ouverture"]
           and set(f["bases"]) >= {"PK", "KEK", "db", "dbx"}
           and tuple(x["essai"] for x in f["controles"]) == MODES, "Magasin")
    precedent = f["original"]
    cellules, resultats = {}, []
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
        disques = [cmd[i+1] for i, v in enumerate(cmd) if v == "-drive"]
        exiger(cmd[0] == "qemu-system-x86_64" and cmd[cmd.index("-nic")+1] == "none"
               and "-netdev" not in cmd and "-net" not in cmd and cmd[cmd.index("-m")+1] == "256M"
               and len(disques) == (3 if mode == "absent" else 4)
               and disques[2].startswith("if=none,id=cd,format=raw,media=cdrom,readonly=on,file=")
               and disques[2].endswith("/" + cd + ".iso")
               and (mode == "absent" or disques[3].startswith("if=none,id=source,format=raw,readonly=on,file="))
               and c["sha256_iso"] == entrees[cd]["iso"] and c["profil"] == mode
               and c["vcpus"] == 2 and c["secteur"] == 512, "Produit ou support")
        cellules[mode] = c
        resultat = relire(c)
        resultats.append(resultat)
        print(mode, "READ / CQE QEMU / client", resultat["read_qemu"], resultat["cqe_read_qemu"],
              resultat["read_client"], "baux", resultat["baux"])
    for isa in ("arm64", "x86_64"):
        exiger(json.loads((d / isa).read_bytes()) == resultats, isa)
    contre_epreuves(cellules)


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    hotes(archive)
    invite(archive / "q35")
