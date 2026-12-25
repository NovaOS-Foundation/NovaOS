# SPDX-License-Identifier: MIT
"""Rapprochement hors ligne des séries de renégociation. Aucun démarrage."""
import hashlib
import json
from pathlib import Path
import sys

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "tests/vtd_natif"))
from lire_vitesses import verifier
from lire_renegociation import verifier as transitions
from oem_avis_q35 import relire
from isolation_q35 import relire as isolation


OS = "20e9675d8c7a280d316ea837eddb4e9ab3c8d9c3"
LECTURE = "ff95e5f2f2b1fa46836076da7ed8f8c9c50a0d72"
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
    memoire = profil == "renegociation4g"
    taille = "4096" if memoire else "384"
    exiger(cmd[cmd.index("-m")+1] == taille and cmd[cmd.index("-smp")+1] == "1", rep)
    exiger("SMP arret motif=normal" in s.read_text(), s)
    ex = rep / "lecture"
    avis = lire(ex / "notifications")
    pages = lire(ex / "pages")
    exiger(pages["sha256"] == avis["sha256"] == sha(s) and len(pages["baux"]) == 37, rep)
    exiger((avis["récoltes"], avis["réveils"], avis["doublons"]) == (8140, 10, 12), rep)
    exiger((avis["purges"], avis["refus_hors_ligne"], pages["refus_hors_ligne"]) == (37, 20, 54), rep)
    if not memoire:
        for nom, total in (("refus-isolation", 30), ("refus-net4", 793)):
            exiger((ex / nom).read_text().rstrip().endswith(f"{total} altérations refusées"), rep)
    if profil == "net4":
        r = isolation(s.read_text(), niveau)
        exiger("vitesses" not in r and len(r["net4"]) == 10, rep)
        return avis
    ren = profil.startswith("renegociation")
    parser = transitions if ren else verifier
    nom = "renegociation" if ren else "vitesses"
    bilan = parser(s.read_bytes(), niveau)
    exiger(json.loads(json.dumps(bilan)) == lire(ex / f"{nom}.json"), rep)
    mutations = []
    if not memoire:
        refus = lire(ex / f"refus-{nom}.json")
        exiger(refus["sha256"] == sha(s) and not refus["historique"], rep)
        mutations = [refus["refus_chronologie"], len(refus["refus_serie" if ren else "refus_série"])]
        exiger(mutations == ([626, 47] if ren else [152, 27]), rep)
    if ren:
        totaux = {10: (410, 404), 100: (820, 808), 1000: (410, 404), 2500: (418, 408),
                  5000: (410, 404), 10000: (410, 404), 100000: (1222, 1208)}
        exiger(bilan["soldes_par_mbits"] == {v: dict(tx=t, rx=r) for v, (t, r) in totaux.items()}, rep)
        for t in bilan["renegociation"]:
            p = t["paliers_dialogue"]
            exiger([x["cfg"] for x in p] == [1, 2, 3, 4], t["g"])
            exiger([x["dernier_client"]["rx"] for x in p] == [4, 6, 9, 13], t["g"])
    baux = bilan["baux"]
    exiger([e["g"] for e in baux if not e["rendu"]] == [12, 13, 16, 17], rep)
    for e in baux:
        exiger(e["tx_dus"] == e["rx_dus"] == int(not e["rendu"])
               and (e["tx_octets"], e["rx_octets"]) == (71434, 71066), e["g"])
    return dict(serie=sha(s), avis=avis, baux=baux, refus=mutations, modes=bilan["par_mbits"],
                transitions=bilan.get("renegociation"), soldes=bilan.get("soldes_par_mbits"))


def verifier_archive(a):
    entrees = lire(a / "provenance-3.json")
    lecteurs = lire(a / "provenance-lecture.json")
    exiger(entrees["novaOS"] == OS and lecteurs["novaOS"] == LECTURE, OS)
    fournisseurs = {k: v["commit"] for k, v in entrees.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9, "Provenance")
    for nom, revision in fournisseurs.items():
        base = "novacoreutils" if nom == "coreutils" else nom.lower()
        piece = lire(NOVA.parent / "components" / (base + ".lock.json"))
        if nom == "coreutils":
            piece = piece["trees"]["coreutils"]
        exiger(lecteurs[nom]["commit"] == revision == piece["commit"], nom)
    for n in (1, 2, 3, 4):
        exiger((a / f"mesure-{n}").read_text().strip() == OS, n)
        exiger(sha(a / f"locks-{n}") == sha(a / "locks-1"), n)
        exiger(entrees == lire(a / f"provenance-{n}.json"), n)
    verrous = (a / "locks-3").read_text().splitlines()
    exiger(len(verrous) == 9, "Verrous")
    for ligne in verrous:
        h, f = ligne.split()
        exiger(sha(NOVA.parent / f) == h, f)
    for cpu in ("aarch64", "x86_64"):
        p = a / "hotes-1" / cpu
        for f, n in [("fixe.log", 4), ("automatique.log", 6), ("renegociation.log", 10), ("service.log", 3)]:
            exiger(f"ok. {n} passed; 0 failed" in (p / f).read_text(), p / f)
        exiger("ok. 67 passed; 0 failed" in
               (a / f"produits/{cpu}/validation.txt").read_text(), cpu)
    exiger((a / "hotes-1/service.log").read_text().count("ok. 3 passed; 0 failed") == 2, "Statut")
    exiger("Ran 3 tests" in (a / "chaine-1.log").read_text()
           and (a / "chaine-1.log").read_text().rstrip().endswith("OK"), "Filiations")
    exiger((a / "exclusions-1").read_text().count("Vitesses RAM incompatibles avec") == 4, "Profils")
    abi = (a / "hotes-1/abi").read_text()
    exiger("Ran 5 tests" in abi and "Ran 9 tests" in abi and "48 sélecteurs" in abi
           and abi.count("\nOK\n") == 2, "ABI")
    for f, n in (("implantations-irq", 2), ("suivi-irq", 10)):
        resultat = (a / f).read_text()
        exiger(f"Ran {n} tests" in resultat and resultat.rstrip().endswith("OK"), f)
    exiger((a / "dmar").read_text().count("ok. 1 passed; 0 failed") == 2, "DMAR")
    exiger(sha(a / "trajets.json") == sha(NOVA / "docs/validation/v025-trajets/trajets.json"), "Trajets")
    for k, n in [("TGP", 40), ("ALX", 30)]:
        tv = lire(a / "trajets.json")[k]
        exiger(not tv["admission"] and len(tv["trajets"]) == n
               and all(x["verdict"].startswith("refus_") for x in tv["trajets"]), k)
    ren = {nom: {k: serie(a, 1, nom, k) for k in ("q35", "arm")}
           for nom in ("renegociation", "renegociation4g")}
    exiger(sha(a / "renegociation-1/NOVAOS.ELF") == sha(a / "renegociation4g-1/NOVAOS.ELF"), OS)
    vitesses = {k: serie(a, 3, "vitesses", k) for k in ("q35", "arm")}
    fixe = {k: serie(a, 2, "net4", k) for k in ("q35", "arm")}
    oem = {}
    noms = [f"{c}-{f}" for c in CAS for f in ("tgp", "alx")]
    controles(a / "q35-4", noms)
    for nom in noms:
        rep = a / "q35-4" / nom
        relire((rep / "serie.log").read_text(), nom, lien_requis=True)
        oem[nom] = produit(a, 4, rep, a / "elf-4/NOVAOS.ELF")
    p = a / "temoin82574"
    controles(p / "preuves", IRQ)
    r = lire(p / "resultats.json")
    pr = r["provenance"]
    exiger(pr["revision"] == LECTURE and pr["elf"] == sha(a / "produits/q35")
           and pr["pilote"] == sha(a / "82574-candidat.elf"), pr["revision"])
    exiger("virtio-blk-pci,addr=06.0,drive=interne" in
           (NOVA / "tests/vtd_natif/banc.py").read_text(), "VirtIO-blk")
    for nom in IRQ:
        q = p / "preuves" / nom
        e = lire(q / "entrees.json")
        # bail_q35.profil : retard exerce la perte du pilote avec avis en attente.
        mode = "multi-piloteperdu" if nom == "retard" else nom
        exiger(e["noyau"] == sha(a / "produits/q35.stripped") and e["image"] == pr["images"][nom], nom)
        exiger(lire(q / "controle.json")["profil"] == e["profil"] == mode, nom)
    exiger(r["avis"]["retard"][0]["dette"] == r["avis"]["retard"][0]["attente_purgee"] == 1,
           "Avis tardif")
    fichiers = [a / f"elf-{n}{s}" / nom for n in (1, 2, 3, 4)
                for s in (("", "-arm") if n < 4 else ("",))
                for nom in ("novaos", "acteur.elf")]
    fichiers += [a / f"{profil}-{n}/NOVAOS.ELF" for n, profil in
                 ((1, "renegociation"), (1, "renegociation4g"), (2, "net4"), (3, "vitesses"))]
    fichiers += [a / "elf-4/NOVAOS.ELF", a / "82574-candidat.elf"]
    fichiers += [a / ligne.split()[1] for ligne in (a / "produits.sha256").read_text().splitlines()]
    fichiers += [a / "hotes-1" / cpu / prog for cpu in ("aarch64", "x86_64")
                 for prog in ("vitesse_service", "automatique", "fixe", "renegociation", "service")]
    fichiers += list(a.glob("*/q35/BOOTX64.EFI")) + list(a.glob("q35-4/*/BOOTX64.EFI"))
    fichiers += list(p.glob("*.efi"))
    exiger(len(list(p.glob("*.efi"))) == len(IRQ), p)
    for ligne in (a / "produits.sha256").read_text().splitlines():
        h, nom = ligne.split()
        exiger(sha(a / nom) == h, nom)
    differences = lire(a / "comparaisons.json")
    exiger(len(differences) == 26, "Produits comparés")
    for f, delta in differences.items():
        exiger(sha(a / f) == delta["apres"]["sha256"], f)
    scripts = {f.name: sha(f) for motif in ("*.py", "*.zsh") for f in a.glob(motif)}
    return dict(mesure=OS, lecteurs=LECTURE, verrous=verrous,
                fournisseurs=fournisseurs, renegociation=ren,
                scripts=scripts, comparaison=sha(a / "comparaisons.json"),
                firmware=dict(q35=27, arm=4), automatique=vitesses, fixe=fixe, oem=oem,
                irq82574={n: sha(p / "preuves" / n / "serie.log") for n in IRQ},
                produits={str(f.relative_to(a)): sha(f) for f in fichiers})


if __name__ == "__main__":
    print(json.dumps(verifier_archive(Path(sys.argv[1])), ensure_ascii=False,
                     indent=2, sort_keys=True))
