# SPDX-License-Identifier: MIT
"""Relire les séries du retrait Ethernet sans VM ni nouveau geste de contrôle."""
import hashlib
import json
from pathlib import Path
import runpy
import os
import subprocess
import sys

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "tests/vtd_natif"))
from oem_avis_q35 import relire


OS = "23c82150309614760671b023f932e6b7d4e52f2e"
LECTEURS = "a4a33f2855d652f7a79a5abc0ebd2df1d8805088"
MSI = "b1e206901336e0cdbb91f24ef1f7f636bbe079cb"
FIXE = "tx-avant tx-sans-fin tx-tardif tx-apres mort-trames perte-active perte-due wait-avis".split()
AUTO = ["auto-descente", "auto-due"]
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
    exiger(image["revision"] == OS and image["receipt"] == sha(a / "provenance-1.json")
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


def oem(a, n, profils, initial=False):
    racine = a / ("q35-1" if initial else f"q35-suite-{n}")
    elf = a / f"elf-{n}"
    fige = gel(racine)
    for nom in ("oem_avis_q35.py", "test_auto_oem.py", "lire_auto_oem.py"):
        exiger(fige[nom] == sha(racine / nom) == sha(NOVA / "tests/vtd_natif" / nom), nom)
    exiger(fige[".novacoreutils.json"] == sha(a / f"provenance-{n}.json"), fige)
    if not initial:
        for nom in ("lire_sortie_tx.py", "test_sortie_tx.py"):
            exiger(fige[nom] == sha(racine / nom) == sha(NOVA / "tests/vtd_natif" / nom), nom)
    actif = n == 2
    charge = elf / "NOVAOS.ELF"
    code = (elf / "acteur.elf").read_bytes()
    for nom in ("novaos", "acteur.elf"):
        exiger(fige[nom] == sha(elf / nom), nom)
    for binaire in (elf / "novaos", charge):
        data = binaire.read_bytes()
        exiger(data.count(code) == 1 and (b"AUTO offre" in data) == actif, binaire)
    noms = [f"{c}-{f}" for c in profils for f in ("tgp", "alx")]
    controles(racine, noms + (["tx-avant-tgp"] if initial else []))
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
    if initial:
        # Arrêt du premier lecteur. Conserver cette trace et son contrôle
        # firmware séparément du rejeu. Ne pas lui ajouter un verdict.
        rep = racine / "tx-avant-tgp"
        produit(a, n, rep, charge)
        exiger("resultat" not in lire(rep / "controle.json")["ovmf"], rep)
        erreur = (racine / "run").read_text(errors="replace")
        exiger("ValueError:" in erreur and "LIEN reprise prematuree refusee" in erreur, "contre-exemple")
        j = relire((rep / "serie.log").read_text(errors="replace"), rep.name, lien_requis=True)
        exiger(j == lire(a / "q35-suite-1" / rep.name / "controle.json")["ovmf"]["resultat"], rep)
    elif not actif:
        refus = (racine / "mutations").read_text().splitlines()
        attendus = [f"{nom} {34 if nom.startswith('tx-avant') else 36} mutations refusées"
                    for nom in noms if nom.startswith("tx-")]
        exiger(refus == attendus, "contre-épreuves TX")
    exiger((len(decisions), sum(decisions)) == ((2, 2) if initial else (6, 4) if actif else (18, 4)), n)
    return dict(elf=sha(charge), noyau=sha(elf / "novaos"), acteur=sha(elf / "acteur.elf"),
                baux=len(decisions), rendus=sum(decisions), series=series)


def fins(a):
    p = a / "reservation-1"
    texte = (p / "journal").read_text()
    exiger(texte.count("ok. 56 passed; 0 failed") == 2, "réservations")
    lignes = [l[l.index("VOL "):] if "VOL " in l else l for l in texte.splitlines()
              if "VOL " in l or "cas=Vol(" in l]
    etapes = {}
    for cpu in ("aarch64", "x86_64"):
        exiger(f"{cpu} {sha(p/cpu)}" in texte.splitlines(), cpu)
        for alx in (False, True):
            nom = "alx" if alx else "tgp"
            for canal in ("Lecture", "Interruption"):
                for borne in ("Avant", "Inconnue", "Apres"):
                    irq = canal == "Interruption"
                    tard = borne == "Apres"
                    livre = borne != "Inconnue"
                    scelle = tard or (livre and not irq)
                    phase = "Sources" if tard else "Rendre" if scelle else "Repos"
                    identite = "pid=8 inc=1 epoque=1 sid=8 did=1 index=6 vecteur=86 rang=1"
                    exiger(lignes.pop(0) == f"VOL depart canal={canal} fin={borne} {identite}", "départ")
                    if livre:
                        type_retour = "IRQ" if irq else "DMA"
                        constat = (f"cause={32768 if alx else 1:x} irte=[10000560001, 40008] incident=true compte=2"
                                   if irq else "octets_exacts=64")
                        exiger(lignes.pop(0) == f"VOL arrivee {type_retour} inc=1 scelle={str(tard).lower()} {constat}", canal)
                    exiger(lignes.pop(0) == f"VOL decision inc=1 livre={str(livre).lower()} scelle={str(scelle).lower()} "
                           f"cadres={258+alx} tables=5 rendu=0 voisin=intact", "ressources")
                    ligne = lignes.pop(0)
                    prefixe = f"OEM actif alx={str(alx).lower()} cas=Vol({canal}, {borne}) issue=Conserve(Retrait({phase})) "
                    qi = [48, 80, 112, 160, 208] if scelle else [48, 80]
                    exiger(ligne.startswith(prefixe) and "journal=[1, 1, 1, 1, 1, 1] avis=2" in ligne
                           and ligne.endswith(f"qi={qi} rendu=0 reserve={263+alx} voisin=ok double=refus"), ligne)
                    etapes[f"{cpu}/{nom}/{canal}/{borne}"] = phase
    exiger(not lignes, "série supplémentaire")
    return dict(journal=sha(p/"journal"), phases=etapes)


def empreintes(a):
    fichiers = [a / f"elf-{n}" / nom for n in (1, 2)
                for nom in ("novaos", "acteur.elf")]
    fichiers += [a / p / "NOVAOS.ELF" for p in ("elf-1", "elf-2")]
    fichiers += [a / ligne.split()[1] for ligne in (a / "produits.sha256").read_text().splitlines()]
    fichiers += [a / "hotes-1" / cpu / prog for cpu in ("aarch64", "x86_64")
                 for prog in ("vitesse_service", "automatique", "fixe", "renegociation",
                              "service", "oem", "auto-oem")]
    fichiers += [a / "hotes-1/dialogue" / f"{cpu}-{mode}" for cpu in ("aarch64", "x86_64")
                for mode in ("auto", "fixe")]
    fichiers += list(a.glob("*/q35/BOOTX64.EFI")) + list(a.glob("q35-*/*/BOOTX64.EFI"))
    fichiers += list(a.glob("temoin82574/*.efi"))
    exiger(sum(f.suffix.lower() == ".efi" for f in fichiers) == 28, "Chargeurs")
    fichiers += [a / "reservation-1" / cpu for cpu in ("aarch64", "x86_64")]
    exiger(len(set(fichiers)) == len(fichiers), "double entrée de produit")
    return {str(x.relative_to(a)): sha(x) for x in sorted(fichiers)}


def verifier_archive(a):
    entrees = lire(a / "provenance-1.json")
    exiger(entrees["novaOS"] == OS, OS)
    fournisseurs = {k: v["commit"] for k, v in entrees.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9, "Provenance")
    for nom, revision in fournisseurs.items():
        base = "novacoreutils" if nom == "coreutils" else nom.lower()
        piece = lire(NOVA.parent / "components" / (base + ".lock.json"))
        if nom == "coreutils":
            piece = piece["trees"]["coreutils"]
        exiger(revision == piece["commit"], nom)
    for n in (1, 2):
        exiger((a / f"mesure-{n}").read_text().strip() == OS, n)
        exiger(sha(a / f"locks-{n}") == sha(a / "locks-1"), n)
        exiger(entrees == lire(a / f"provenance-{n}.json"), n)
    verrous = (a / "locks-1").read_text().splitlines()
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
    # Contrôles propres à cette réception, sans hypothèse générale sur
    # la correspondance entre interruptions, annonces et récoltes.
    exiger([c["profil"] for c in r["cas"]] == IRQ, "sélection 82574L")
    for cas in r["cas"]:
        exiger(cas["mio"] == 384, cas["profil"])
        if cas["profil"] == "retard":
            exiger((cas["conserves"], cas["rendus"]) == (8, 0), "bail retenu")
        else:
            exiger([c["cadres_rendus"] for c in cas["cycles"]] == [8, 8], cas["profil"])
    perte = lire(p / "preuves/retard/controle.json")["ovmf"]["baux"]
    exiger([b["etape"] for b in perte] == [2, 3, "perte", "coupe", 8, 9], "bornes du retard")
    exiger([bytes.fromhex(b["anneaux"]["tx"])[12] & 1 for b in perte] == [0, 1, 1, 1, 1, 1],
           "retard avec fin TX déjà visible")
    for f, n in (("implantations-irq-final", 2), ("suivi-irq", 10), ("test-attribution", 4)):
        resultat = (a / f).read_text()
        exiger(f"Ran {n} tests" in resultat and resultat.rstrip().endswith("OK"), f)
    initial = oem(a, 1, ["trames"], True)
    fixe = oem(a, 1, FIXE)
    automatique = oem(a, 2, AUTO)
    voisin = {k: hybride(a, k) for k in ("nvme", "ahci")}
    mesures = lire(p / "msi.json")
    env = dict(os.environ, NOVA_PROFIL_RETRAIT_Q35="irq82574-renegociation", NOVA_MESURE_MSI="1")
    outils = NOVA / "tests/vtd_natif"
    for script, fichier in (("attribuer_msi", "msi.json"), ("test_attribuer_msi", "mutations")):
        recalcul = subprocess.check_output([sys.executable, "-B", outils / (script + ".py"),
                                            p / "preuves"], env=env)
        exiger(json.loads(recalcul) == lire(p / fichier), script)
    exiger(len(lire(p / "mutations")) == 80, "contre-épreuves MSI")
    tx = a / "q35-suite-1"
    attendus = subprocess.check_output([sys.executable, "-B", outils / "test_sortie_tx.py", tx])
    exiger(attendus == (tx / "mutations").read_bytes(), "régression du lecteur TX")
    precedent = lire(a / "historiques/ancien.json")
    reference = lire(a / "historiques/reference.json")
    for nom, donnees in (("historique.json", precedent), ("reference.json", reference)):
        exiger(lire(a / "msi" / nom) == donnees, nom)
    exiger((a / "msi/revision").read_text().strip() == MSI, "filiation MSI")
    exiger(mesures["revision"] == OS and mesures["noyau"] == pr["elf"]
           and mesures["pilote"] == pr["pilote"], "produit 82574L")
    ancien, second = precedent["scenarios"]["multi-msi"]["cycles"]
    exiger([ancien[k] for k in ("annonces", "remappages", "dd")] == [2, 4, 3]
           and ancien["ecart_a_la_sortie"] is None and second["ecart_au_dd"] == 0, "borne historique")
    fen = lire(a / "historiques/fenetres.json")
    exiger(fen["provenance"]["revision"] == "e5e285321c0dfda0f10842ae3a4b7f581d075b00"
           and [c["trames"] for c in fen["cas"]] == [0, 3, 2]
           and not any(c["rendus"] for c in fen["cas"]), "historiques 82574L")
    resumes = {}
    for nom, v in lire(a / "comparaisons.json").items():
        exiger(sha(a / nom) == v["apres"]["sha256"], nom)
        resumes[nom] = dict(reference=v["reference"], sha256=v["apres"]["sha256"],
                            identique=v["avant"]["sha256"] == v["apres"]["sha256"],
                            charge_identique=v["avant"]["load"] == v["apres"]["load"],
                            entree_identique=v["avant"]["entry"] == v["apres"]["entry"])
    exiger(len(resumes) == 16 and resumes["82574-candidat.elf"]["identique"], "comparaisons")
    loc = lire(a / "lignes.json")
    inclus = lire(a / "incorpores.json")
    exiger(len(loc) == 10 and all(inclus[k]["autres"] == v["octets"] for k, v in loc.items()),
           "localisations")
    return dict(revision=OS, lecteurs=LECTEURS, agent_msi=MSI, fournisseurs=fournisseurs,
                trames=initial, fixe=fixe, automatique=automatique, voisin=voisin, fins=fins(a),
                initial_tx_avant_tgp=sha(a / "q35-1/tx-avant-tgp/serie.log"),
                precedent=precedent, reference=reference, fenetres=fen["cas"], mesures=mesures,
                mutations_msi=len(lire(p / "mutations")), irq82574=sha(p / "resultats.json"),
                localisations={k: len(v["lignes"]) for k, v in loc.items()},
                comparaisons=resumes, incorpores=inclus, executables=empreintes(a))


if __name__ == "__main__":
    print(json.dumps(verifier_archive(Path(sys.argv[1])), indent=2, ensure_ascii=False))
