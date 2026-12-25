# SPDX-License-Identifier: MIT
"""Rapprochement hors ligne des paliers OEM automatiques et de leurs témoins. Aucun démarrage."""
import hashlib
import json
from pathlib import Path
import sys
import runpy

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "tests/vtd_natif"))
from lire_renegociation import verifier as transitions
from oem_avis_q35 import relire
from test_auto_oem import campagne as mutations_oem
from isolation_q35 import relire as isolation


OS = "67310f6c4afcb75981feb540aa8a76a78e99c386"
FIXE = "trames capacite longueur mort-trames incomplet cent proposition relecture copie retour resolution coupure fermeture bmsr-final perte-active perte-due perte-breve suivi-incomplet".split()
AUTO = "dix cent mille descente remontee breve due vide perime relecture resolution changement".split()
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
    exiger("SMP arret motif=normal" in s.read_text(), s)
    ex = rep / "lecture"
    avis = lire(ex / "notifications")
    pages = lire(ex / "pages")
    exiger(pages["sha256"] == avis["sha256"] == sha(s) and len(pages["baux"]) == 37, rep)
    exiger((avis["récoltes"], avis["réveils"], avis["doublons"]) == (8140, 10, 12), rep)
    exiger((avis["purges"], avis["refus_hors_ligne"], pages["refus_hors_ligne"]) == (37, 20, 54), rep)
    for nom, total in (("refus-isolation", 30), ("refus-net4", 793)):
        exiger((ex / nom).read_text().rstrip().endswith(f"{total} altérations refusées"), rep)
    if profil == "net4":
        r = isolation(s.read_text(), niveau)
        exiger("vitesses" not in r and len(r["net4"]) == 10, rep)
        return avis
    exiger(profil == "renegociation", profil)
    bilan = transitions(s.read_bytes(), niveau)
    exiger(json.loads(json.dumps(bilan)) == lire(ex / "renegociation.json"), rep)
    refus = lire(ex / "refus-renegociation.json")
    exiger(refus["sha256"] == sha(s) and not refus["historique"], rep)
    mutations = [refus["refus_chronologie"], len(refus["refus_serie"])]
    exiger(mutations == [626, 47], rep)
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


HYBRIDE = runpy.run_path(str(NOVA / "docs/validation/v025-voisin-autonome/verifier.py"))


def gel(d):
    lignes = [x.split("  ", 1) for x in (d / "fige").read_text().splitlines()]
    attendus = [x[1] + ": OK" for x in lignes]
    exiger(lignes and all((d / n).read_text().splitlines() == attendus for n in ("avant", "apres")),
             "entrées figées")
    return {Path(nom).name: empreinte for empreinte, nom in lignes}


def hybride(a, mode):
    h = a / "hybride" / mode
    fige = gel(h)
    exiger((h.parent / "mesure-acteur").read_text().strip() == "f81e2080ec302504aa7c81ccf00f80c838494735", mode)
    acteur = h.parent / "acteur.elf"
    elf = h / "kernel.elf"
    image = lire(h / "entrees.json")
    pe = image["images"]["3"]["pe"]
    exiger(image["revision"] == OS and image["receipt"] == sha(a / "provenance-2.json")
             and sha(acteur) == HYBRIDE["ACTEUR"] == fige["acteur.elf"]
             and elf.read_bytes().count(acteur.read_bytes()) == 1
             and sha(elf) == image["kernel"] == fige["kernel.elf"]
             and pe == sha(h / "temoin.efi") == fige[f"hybride_{mode}-3.efi"], "produits hybrides")
    c = lire(h / "controle.json")
    p, = c["passages"]
    exiger(c["verrou"]["liberation"] and c["retrait_sous_verrou"]
             and c["original"] == c["original_final"] == p["avant"]["fichier"]
             and c["final"]["fichier"] == p["apres"]["fichier"]
             and c["final"]["bases"] == p["avant"]["bases"] == p["apres"]["bases"]
             and {"PK", "KEK", "db", "dbx"} <= c["final"]["bases"].keys()
             and not p["avant"]["exceptions"] and p["apres"]["exceptions"] == HYBRIDE["INIT"]
             and p["suite"] == "n" and p["sortie"] == 33 and p["image"] == pe
             and p["trace"] == sha(h / "trace"), "fermeture du banc hybride")
    args = p["commande"]
    exiger(args[args.index("-m")+1] == "384" and args[args.index("-smp")+1] == "1"
             and args[args.index("-nic")+1] == "none" and "q35,accel=tcg,smm=on,sata=off" in args
             and any(v.startswith("nvme,id=controleur" if mode == "nvme" else "ich9-ahci,") for v in args)
             and not any("virtio-blk" in v for v in args), "transport hybride")
    exiger((h / "lba14-source.bin").read_bytes() == bytes((14*19+j*7) % 256 for j in range(512)),
             "source du secteur témoin")
    return dict(elf=sha(elf), acteur=sha(acteur), pe=pe, serie=sha(h / "serie.log"),
                essai=HYBRIDE["parcours"](h, mode, "n"))


def oem(a, n, profils):
    racine = a / f"q35-{n}"
    elf = a / f"elf-{n}"
    fige = gel(racine)
    for nom in ("oem_avis_q35.py", "test_auto_oem.py", "lire_auto_oem.py"):
        exiger(fige[nom] == sha(racine / nom) == sha(NOVA / "tests/vtd_natif" / nom), nom)
    exiger(fige[".novacoreutils.json"] == sha(a / f"provenance-{n}.json"), fige)
    actif = n == 1
    charge = elf / "NOVAOS.ELF"
    code = (elf / "acteur.elf").read_bytes()
    for nom in ("novaos", "acteur.elf"):
        exiger(fige[nom] == sha(elf / nom), nom)
    for binaire in (elf / "novaos", charge):
        data = binaire.read_bytes()
        exiger(data.count(code) == 1 and (b"AUTO offre" in data) == actif, binaire)
    noms = [f"{c}-{f}" for c in profils for f in ("tgp", "alx")]
    controles(racine, noms)
    limine = hashlib.blake2b(charge.read_bytes()).hexdigest()
    series = {}
    decisions = []
    for nom in noms:
        rep = racine / nom
        empreinte = produit(a, n, rep, charge)
        selection = (rep / "limine.conf").read_text()
        exiger(f"boot():/NOVAOS.ELF#{limine}" in selection
               and selection.splitlines()[-1].strip() == f"cmdline: ethernet-oem-ram-{nom}", nom)
        controle = lire(rep / "controle.json")["ovmf"]
        cmd = controle["commande"]
        exiger(cmd[cmd.index("-m")+1] == "384" and cmd[cmd.index("-smp")+1] == "1"
               and cmd[cmd.index("-nic")+1] == "none" and "q35,accel=tcg,smm=on,sata=off" in cmd
               and [cmd[i+1].split(",")[0] for i, v in enumerate(cmd) if v == "-device"] == ["virtio-blk-pci"], nom)
        serie = (rep / "serie.log").read_text(errors="replace")
        exiger("SMP arret motif=normal" in serie, nom)
        bilans = [x for x in serie.splitlines() if x.startswith("OEM bilan ")]
        exiger(bilans and all(x.endswith(("voisin=true rendu=true", "voisin=true rendu=false")) for x in bilans), nom)
        decisions.extend(x.endswith("rendu=true") for x in bilans)
        bilan = relire(serie, nom, lien_requis=True)
        exiger(json.loads(json.dumps(bilan)) == controle["resultat"], nom)
        series[nom] = dict(sha256=empreinte, bilan=bilan)
    exiger((len(decisions), sum(decisions)) == ((30, 20) if actif else (38, 8)), n)
    if actif:
        tests = mutations_oem(racine, noms)
        exiger(tests == lire(racine / "mutations"), "Mutations")
        for nom, chiffres in tests.items():
            exiger(chiffres["sha256"] == series[nom]["sha256"], nom)
            series[nom]["refus"] = [chiffres[k] for k in ("chronologie", "champs")]
        for f in ("tgp", "alx"):
            baux = [b for nom, s in series.items() if nom.endswith("-"+f) for b in s["bilan"]["baux"]]
            exiger(len(baux) == 15 and sum(b["rendu"] for b in baux) == 10, f)
            exiger([sum(b["comptes"][i] for b in baux) for i in range(6)] == [21]*4+[20]*2, f)
            exiger({b["mbits"] for b in baux if b["rendu"]} == {10, 100, 1000}, f)
    return dict(elf=sha(charge), noyau=sha(elf / "novaos"), acteur=sha(elf / "acteur.elf"),
                baux=len(decisions), rendus=sum(decisions), series=series)


def empreintes(a):
    fichiers = [a / f"elf-{n}{s}" / nom for n in (1, 2, 3, 4)
                for s in (("", "-arm") if n > 2 else ("",))
                for nom in ("novaos", "acteur.elf")]
    fichiers += [a / p / "NOVAOS.ELF" for p in ("elf-1", "elf-2", "renegociation-3", "net4-4")]
    fichiers += [a / ligne.split()[1] for ligne in (a / "produits.sha256").read_text().splitlines()]
    fichiers += [a / "hotes-1" / cpu / prog for cpu in ("aarch64", "x86_64")
                 for prog in ("vitesse_service", "automatique", "fixe", "renegociation",
                              "service", "oem", "auto-oem")]
    fichiers += [a / "hotes-1/dialogue" / f"{cpu}-{mode}" for cpu in ("aarch64", "x86_64")
                for mode in ("auto", "fixe")]
    fichiers += list(a.glob("*/q35/BOOTX64.EFI")) + list(a.glob("q35-*/*/BOOTX64.EFI"))
    fichiers += list(a.glob("temoin82574/*.efi"))
    exiger(sum(f.suffix.lower() == ".efi" for f in fichiers) == 67, "Chargeurs")
    return {str(x.relative_to(a)): sha(x) for x in sorted(fichiers)}


def verifier_archive(a):
    entrees = lire(a / "provenance-3.json")
    exiger(entrees["novaOS"] == OS, OS)
    fournisseurs = {k: v["commit"] for k, v in entrees.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9, "Provenance")
    for nom, revision in fournisseurs.items():
        base = "novacoreutils" if nom == "coreutils" else nom.lower()
        piece = lire(NOVA.parent / "components" / (base + ".lock.json"))
        if nom == "coreutils":
            piece = piece["trees"]["coreutils"]
        exiger(revision == piece["commit"], nom)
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
        for f, n in [("auto-oem.log", 7), ("oem.log", 3), ("fixe.log", 4), ("automatique.log", 6), ("renegociation.log", 10), ("service.log", 3)]:
            exiger(f"ok. {n} passed; 0 failed" in (p / f).read_text(), p / f)
        exiger("ok. 67 passed; 0 failed" in
               (a / f"produits/{cpu}/validation.txt").read_text(), cpu)
    exiger((a / "hotes-1/service.log").read_text().count("ok. 3 passed; 0 failed") == 2, "Statut")
    exiger("Ran 3 tests" in (a / "chaine-1.log").read_text()
           and (a / "chaine-1.log").read_text().rstrip().endswith("OK"), "Filiations")
    exclusions = (a / "exclusions-1").read_text()
    exiger(exclusions.count("OEM RAM incompatible avec") == 4 and "OEM automatique incompatible" in exclusions
           and "OEM RAM réservé à Q35" in exclusions, "Profils")
    abi = (a / "hotes-1/abi").read_text()
    exiger("Ran 5 tests" in abi and "Ran 9 tests" in abi and "48 sélecteurs" in abi
           and abi.count("\nOK\n") == 2, "ABI")
    exiger((a / "hotes-1/dialogue.log").read_text().count("auto familles=2 modes=3 transitions=6") == 2, "Dialogue")
    exiger((a / "dmar").read_text().count("ok. 1 passed; 0 failed") == 2, "DMAR")
    exiger(sha(a / "trajets.json") == sha(NOVA / "docs/validation/v025-trajets/trajets.json"), "Trajets")
    for k, n in [("TGP", 40), ("ALX", 30)]:
        tv = lire(a / "trajets.json")[k]
        exiger(not tv["admission"] and len(tv["trajets"]) == n
               and all(x["verdict"].startswith("refus_") for x in tv["trajets"]), k)
    p = a / "temoin82574"
    controles(p / "preuves", IRQ)
    gel(p)
    r = lire(p / "resultats.json")
    pr = r["provenance"]
    exiger(pr["revision"] == OS and pr["elf"] == sha(a / "produits/q35")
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
    for f, n in (("implantations-irq-final", 2), ("suivi-irq", 10)):
        resultat = (a / f).read_text()
        exiger(f"Ran {n} tests" in resultat and resultat.rstrip().endswith("OK"), f)
    ren = {k: serie(a, 3, "renegociation", k) for k in ("q35", "arm")}
    fixe = {k: serie(a, 4, "net4", k) for k in ("q35", "arm")}
    automatique = oem(a, 1, ["auto-" + c for c in AUTO])
    historique = oem(a, 2, FIXE)
    voisin = {k: hybride(a, k) for k in ("nvme", "ahci")}
    resumes = {}
    for nom, v in lire(a / "comparaisons.json").items():
        exiger(sha(a / nom) == v["apres"]["sha256"], nom)
        resumes[nom] = dict(reference=v["reference"], sha256=v["apres"]["sha256"],
                            identique=v["avant"]["sha256"] == v["apres"]["sha256"],
                            charge_identique=v["avant"]["load"] == v["apres"]["load"],
                            entree_identique=v["avant"]["entry"] == v["apres"]["entry"])
    exiger(len(resumes) == 24 and [nom for nom, x in resumes.items()
           if x["charge_identique"]] == ["82574-candidat.elf"], "Produits")
    inclus = lire(a / "incorpores.json")
    for nom in ("produits/arm", "produits/x86", "produits/q35",
                "passifs/photo-decodeurs", "passifs/live-admission-a8"):
        exiger(inclus[nom]["autres"] == 0 and inclus[nom]["differents"] > 0, nom)
    return dict(revision=OS, fournisseurs=fournisseurs, automatique=automatique, fixe=historique,
                commun=resumes, incorpores=inclus, hybride=voisin, net4=fixe, renegociation=ren,
                irq82574=sha(p / "resultats.json"), executables=empreintes(a))


if __name__ == "__main__":
    print(json.dumps(verifier_archive(Path(sys.argv[1])), indent=2, ensure_ascii=False))
