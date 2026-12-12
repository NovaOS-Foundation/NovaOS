# SPDX-License-Identifier: MIT
"""Rapprochement hors ligne des séries du mandat vitesses. Aucun démarrage."""
import hashlib
import json
from pathlib import Path
import sys

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "tests/vtd_natif"))
from lire_vitesses import verifier
from oem_avis_q35 import relire
from isolation_q35 import relire as isolation


OS = "0e125748ed41dea2ab3fdb944c408461e4000a2b"
LECTURE = "c471076e36b4ccb375890ba189140386e8a3ff81"
CAS = "trames incomplet cent proposition relecture retour fermeture perte-active perte-due".split()
IRQ = ["multi-msi", "multi-msix", "multi-reprise", "multi-neuf", "retard"]
CLES = {"PK", "KEK", "db", "dbx"}


def lire(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def controles(rep, noms):
    r = lire(rep / "retrait.json")
    exiger(r["copie_supprimee"] and r["verrou_libere"] and not r["avant_ouverture"], rep)
    exiger([c["essai"] for c in r["controles"]] == noms, rep)
    precedent = r["original"]
    for c in r["controles"]:
        essai = rep if noms == ["isolation"] else rep / c["essai"]
        v = lire(essai / "controle.json")
        exiger(c["bases_verifiees"] and v["verrou_libere"] and c["avant"] == precedent, essai)
        exiger(c["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, essai)
        for k in ("avant", "apres"):
            m = v["ovmf"][k]
            exiger(m["fichier"] == c[k] and CLES <= m["bases"].keys()
                   and m["bases"] == r["bases"], essai)
        precedent = c["apres"]
    return len(noms)


def produit(a, n, rep, elf):
    s = rep / "serie.log"
    e = lire(rep / "entrees.json")
    exiger(e["revision"] == (a / f"mesure-{n}").read_text().strip(), rep)
    for k, fichier in [("NOVAOS.ELF", elf), ("BOOTX64.EFI", rep / "BOOTX64.EFI"),
                       (".novacoreutils.json", a / f"provenance-{n}.json"),
                       ("novaos", a / f"elf-{n}/novaos"), ("acteur.elf", a / f"elf-{n}/acteur.elf")]:
        exiger(e[k] == sha(fichier), fichier)
    return sha(s)


def serie(a, n, profil, isa):
    racine = a / f"{profil}-{n}"
    rep = racine / isa
    arm = isa == "arm"
    niveau = "EL0" if arm else "Ring3"
    elf = a / (f"elf-{n}-arm" if arm else f"elf-{n}")
    s = rep / "serie.log"
    exiger((rep / "avant").read_bytes() == (rep / "apres").read_bytes(), rep)
    exiger((elf / "novaos").read_bytes().count((elf / "acteur.elf").read_bytes()) == 1, elf)
    if arm:
        m = lire(rep / "controle.json")
        exiger(m["retrait"] and m["avant"] == m["apres"] and "liberation" in m["verrou"], rep)
        exiger(m["kernel"] == sha(elf / "novaos") and m["acteur"] == sha(elf / "acteur.elf")
               and m["revision"] == OS and m["recu"] == sha(a / f"provenance-{n}.json"), elf)
        for k in ("avant", "apres"):
            exiger(m["controle"][k]["bases"] == dict.fromkeys(CLES, "absente"), rep)
        cmd = m["commande"]
        exiger("virt,gic-version=2" in cmd, cmd[0])
    else:
        controles(rep, ["isolation"])
        produit(a, n, rep, racine / "NOVAOS.ELF")
        cmd = lire(rep / "controle.json")["ovmf"]["commande"]
    exiger(cmd[cmd.index("-m")+1] == "384" and cmd[cmd.index("-smp")+1] == "1", rep)
    ex = rep / "examen"
    avis = lire(ex / "notifications")
    pages = lire(ex / "pages")
    exiger(pages["sha256"] == avis["sha256"] == sha(s) and len(pages["baux"]) == 37, rep)
    exiger((avis["récoltes"], avis["réveils"], avis["doublons"]) == (8140, 10, 12), rep)
    for nom, total in (("refus-isolation", 30), ("refus-net4", 793)):
        exiger((ex / nom).read_text().rstrip().endswith(f"{total} altérations refusées"), rep)
    if profil == "net4":
        r = isolation(s.read_text(), niveau)
        exiger("vitesses" not in r and len(r["net4"]) == 10, rep)
        exiger(lire(rep / "historique.json")["sha256"] == sha(s), rep)
        return avis
    bilan = verifier(s.read_bytes(), niveau)
    # Les clés numériques de par_mbits deviennent des chaînes dans le JSON du lecteur.
    sortie = json.dumps(bilan, indent=2, ensure_ascii=False) + "\n"
    exiger(sortie.encode() == (ex / "vitesses.json").read_bytes(), rep)
    refus = lire(ex / "refus-vitesses.json")
    exiger(refus["sha256"] == sha(s) and not refus["historique"], rep)
    exiger(refus["refus_chronologie"] == 152 and len(refus["refus_série"]) == 27, rep)
    baux = bilan["baux"]
    exiger([e["g"] for e in baux if not e["rendu"]] == [12, 13, 16, 17], rep)
    for e in baux:
        exiger(e["tx_dus"] == e["rx_dus"] == int(not e["rendu"])
               and (e["tx_octets"], e["rx_octets"]) == (71434, 71066), e["g"])
    return dict(serie=sha(s), avis=avis, baux=baux, refus=[152, 27])


def verifier_archive(a):
    entrees = lire(a / "provenance-3.json")
    exiger(entrees["novaOS"] == OS and lire(a / "provenance-lecture.json")["novaOS"] == LECTURE, OS)
    for n in (4, 5):
        exiger(entrees == lire(a / f"provenance-{n}.json"), n)
    verrous = (a / "locks-3").read_text().splitlines()
    exiger(len(verrous) == 9, "Verrous")
    for ligne in verrous:
        h, f = ligne.split()
        exiger(sha(NOVA.parent / f) == h, f)
    for cpu in ("aarch64", "x86_64"):
        p = a / "hotes-3" / cpu
        for f, n in [("fixe.log", 4), ("automatique.log", 6)]:
            exiger(f"ok. {n} passed; 0 failed" in (p / f).read_text(), p / f)
        exiger("FAILED. 5 passed; 1 failed" in
               (a / f"regression-bail/avant-{cpu}.log").read_text(), cpu)
        exiger("ok. 67 passed; 0 failed" in
               (a / f"produits/{cpu}/validation.txt").read_text(), cpu)
    for f, n in (("service.log", 3), ("reservations", 55)):
        exiger((a / "hotes-3" / f).read_text().count(f"ok. {n} passed; 0 failed") == 2, f)
    exiger("Ran 5 tests" in (a / "hotes-3/abi").read_text(), "ABI")
    exiger((a / "dmar").read_text().count("ok. 1 passed; 0 failed") == 2, "DMAR")
    exiger(sha(a / "trajets.json") == sha(NOVA / "docs/validation/v025-trajets/trajets.json"), "Trajets")
    for k, n in [("TGP", 40), ("ALX", 30)]:
        tv = lire(a / "trajets.json")[k]
        exiger(not tv["admission"] and len(tv["trajets"]) == n
               and all(x["verdict"].startswith("refus_") for x in tv["trajets"]), k)
    initial = {}
    for n in (1, 2):
        p = a / f"vitesses-{n}/q35"
        controles(p, ["isolation"])
        exiger("SMP arret motif=panique" in (p / "serie.log").read_text(), p)
        initial[(a / f"mesure-{n}").read_text().strip()] = produit(a, n, p, p.parent / "NOVAOS.ELF")
    vitesses = {k: serie(a, 3, "vitesses", k) for k in ("q35", "arm")}
    fixe = {k: serie(a, 4, "net4", k) for k in ("q35", "arm")}
    oem = {}
    noms = [f"{c}-{f}" for c in CAS for f in ("tgp", "alx")]
    controles(a / "q35-5", noms)
    for nom in noms:
        rep = a / "q35-5" / nom
        relire((rep / "serie.log").read_text(), nom, lien_requis=True)
        oem[nom] = produit(a, 5, rep, a / "elf-5/NOVAOS.ELF")
    p = a / "temoin82574"
    controles(p / "preuves", IRQ)
    r = lire(p / "resultats.json")
    pr = r["provenance"]
    exiger(pr["revision"] == LECTURE and pr["elf"] == sha(a / "produits/q35")
           and pr["pilote"] == sha(a / "82574-candidat.elf"), pr["revision"])
    exiger("virtio-blk-pci,addr=06.0,drive=interne" in
           (a / "implantation-banc/banc_courant.py").read_text(), "VirtIO-blk")
    for nom in IRQ:
        q = p / "preuves" / nom
        e = lire(q / "entrees.json")
        # bail_q35.profil : retard exerce la perte du pilote avec avis en attente.
        mode = "multi-piloteperdu" if nom == "retard" else nom
        exiger(e["noyau"] == sha(a / "produits/q35.stripped") and e["image"] == pr["images"][nom], nom)
        exiger(lire(q / "controle.json")["profil"] == e["profil"] == mode, nom)
    exiger(r["avis"]["retard"][0]["dette"] == r["avis"]["retard"][0]["attente_purgee"] == 1,
           "Avis tardif")
    fichiers = [a / f"elf-{n}{s}" / nom for n in (1, 2, 3, 4, 5)
                for s in (("", "-arm") if n in (3, 4) else ("",))
                for nom in ("novaos", "acteur.elf")]
    fichiers += [a / f"{profil}-{n}/NOVAOS.ELF" for n, profil in
                 ((1, "vitesses"), (2, "vitesses"), (3, "vitesses"), (4, "net4"))]
    fichiers += [a / "elf-5/NOVAOS.ELF", a / "82574-candidat.elf"]
    fichiers += [a / ligne.split()[1] for ligne in (a / "produits.sha256").read_text().splitlines()]
    fichiers += [a / "hotes-3" / cpu / prog for cpu in ("aarch64", "x86_64")
                 for prog in ("vitesse_service", "automatique", "fixe", "reservation")]
    fichiers += list(a.glob("*/q35/BOOTX64.EFI")) + list(a.glob("q35-5/*/BOOTX64.EFI"))
    fichiers += list(p.glob("*.efi"))
    return dict(mesure=OS, lecteurs=LECTURE, verrous=verrous, echecs=initial,
                firmware=dict(q35=27, arm=2), automatique=vitesses, fixe=fixe, oem=oem,
                irq82574={n: sha(p / "preuves" / n / "serie.log") for n in IRQ},
                produits={str(f.relative_to(a)): sha(f) for f in fichiers})


if __name__ == "__main__":
    print(json.dumps(verifier_archive(Path(sys.argv[1])), ensure_ascii=False,
                     indent=2, sort_keys=True))
