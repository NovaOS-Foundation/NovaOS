# SPDX-License-Identifier: MIT
"""Relire les séries et les identités de ce lot sans exécuter de code archivé."""
import hashlib
import runpy
import importlib.util
import json
from pathlib import Path
import sys

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
OUTILS = RACINE / "novaOS/tests/vtd_natif"
sys.path.insert(0, str(OUTILS))
import isolation_q35
import oem_avis_q35
from test_independant_oem import campagne as mutations, SERIES
from lire_independant_oem import ESSAIS
from test_separation_oem import NATIF, REGIE, FIN

# Les mêmes formats de preuve sont employés par NovaNet OEM historique.
spec = importlib.util.spec_from_file_location("preuves_oem", ICI.parent / "v025-novanet-oem/verifier.py")
preuves = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preuves)
CLES, FAMILLES = preuves.CLES, preuves.FAMILLES
exiger, lire, paires, sha = preuves.exiger, preuves.lire, preuves.paires, preuves.sha
chargeur, controle_q35, gel = preuves.chargeur, preuves.controle_q35, preuves.gel
verifier_vm = preuves.verifier_vm
MESURE = "90b8f80d58a33a2002a2bd8284529ade61f3e712"
FOURNISSEURS = {
    "novaKernel": "4efb8463ea67d2aa363840ee2202a8664c144d96",
    "novaDrivers": "3ccb5f0c3de6202dc599861cb7264b2215062b93",
    "novaNet": "f821372f76c44f89a065c9a6647e17bbfa3eb38b",
}
RX = ["rx-" + nom + "-" + f for nom in ("long", "coupe-tx", "coupe-rx", "due") for f in FAMILLES]
ANCIENS = ["nova-" + p + "-" + f for p in ("mille", "cent", "dix", "reprise", "due") for f in FAMILLES]


OBS = [p + "-" + f for p in ESSAIS for f in FAMILLES]
FIXES = [p + "-" + f for p in ("trames", "tx-tardif") for f in FAMILLES]
HYBRIDE = runpy.run_path(str(ICI.parent / "v025-voisin-autonome/verifier.py"))


def produits(a, numero, arm=False):
    rep = a / (f"elf-{numero}" + ("-arm" if arm else ""))
    noms = ("novaos", "acteur.elf")
    elf = {n: sha(rep / n) for n in noms}
    exiger(elf == {n: s for s, n in paires(rep / "empreintes")}, rep)
    noyau, acteur = [(rep / n).read_bytes() for n in noms]
    for b in (noyau, acteur):
        exiger(b[:6] == b"\x7fELF\x02\x01" and int.from_bytes(b[18:20], "little")
               == (183 if arm else 62), rep)
    exiger(noyau.count(acteur) == 1, rep)
    for marque, numeros in ((b"NOVA descripteur", {1, 2, 3}), (b"NOVA fragments", {1, 2}),
                             (b"OBS programme", {1}), (b"OBS retrait", {1})):
        exiger((marque in noyau) == (numero in numeros), (rep, marque))
    return elf


def q35(a, d, p, i, elf, fige):
    e = lire(p / "entrees.json")
    v = lire(p / "controle.json")["ovmf"]
    verifier_vm(v["commande"], False)
    exiger(e["revision"] == MESURE, p)
    exiger(e[".novacoreutils.json"] == sha(a / f"provenance-{i}.json"), p)
    exiger(e["NOVAOS.ELF"] == sha(d / "NOVAOS.ELF"), p)
    for k, valeur in elf.items():
        exiger(valeur == e[k] and any(Path(n).name == k and s == valeur for s, n in fige), p)
    modele = a / "limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], p)
    chargeur(modele.read_bytes(), (p / "limine.conf").read_bytes(), e["BOOTX64.EFI"])
    if i in (4, 5):
        exiger(sha(p / "BOOTX64.EFI") == e["BOOTX64.EFI"], p)
    return dict(image=e["image"], efi=e["BOOTX64.EFI"], charge=e["NOVAOS.ELF"])


def oem(a, i, nom, cas):
    d = a / f"{nom}-{i}"
    controle_q35(d, cas)
    fige = gel(d, [d])
    elf = produits(a, i)
    exiger({x.parent.name for x in d.glob("*/serie.log")} == set(cas), d)
    cas_lus = {}
    for x in cas:
        p = d / x
        res = q35(a, d, p, i, elf, fige)
        conf = (p / "limine.conf").read_text()
        exiger("cmdline: ethernet-oem-ram-" + x + "\n" in conf and
               hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf, x)
        serie = p / "serie.log"
        t = serie.read_text(errors="replace")
        res["serie"] = sha(serie)
        bilan = oem_avis_q35.relire(t, x, lien_requis=True)
        exiger(json.loads(json.dumps(bilan)) == lire(p / "controle.json")["ovmf"]["resultat"], x)
        exiger(res["charge"] == sha(a / f"noyau-{i}.elf"), x)
        res["bilan"] = bilan
        cas_lus[x] = res
    return dict(elf=elf, cas=cas_lus)


def net4(a, i, nom):
    d = a / f"{nom}-{i}"
    controle_q35(d / "q35", ["isolation"])
    fige = gel(d, [d / "q35", d / "arm"])
    resultats = {}
    for arch in ("q35", "arm"):
        p = d / arch
        arm = arch == "arm"
        elf = produits(a, i, arm)
        v = lire(p / "controle.json")
        if arm:
            exiger(v["revision"] == MESURE and v["recu"] == sha(a / f"provenance-{i}.json"), p)
            exiger(v["avant"] == v["apres"] and v["retrait"] and "liberation" in v["verrou"], p)
            for x in ("avant", "apres"):
                exiger(v["controle"][x]["bases"] == dict.fromkeys(CLES, "absente"), p)
            verifier_vm(v["commande"], True)
            exiger((v["kernel"], v["acteur"]) == (elf["novaos"], elf["acteur.elf"]), p)
            exiger(all(any(Path(n).name == k and s == h for s, n in fige) for k, h in elf.items()), p)
            res = dict(image=v["cd"])
        else:
            res = q35(a, d, p, i, elf, fige)
            v = v["ovmf"]
        s = p / "serie.log"
        b = isolation_q35.relire(s.read_text(errors="replace"), "EL0" if arm else "Ring3")
        exiger(json.loads(json.dumps(b)) == v["resultat"] and b["net4"], p)
        exiger(("renegociation" in b) == (i == 5), p)
        res.update(serie=sha(s), elf=elf, cycles=b["cycles"], processus=b["processus"],
                   net4=len(b["net4"]), prives=b["prives"], vitesses=len(b.get("vitesses", [])),
                   renegociation=len(b.get("renegociation", [])))
        resultats[arch] = res
    return resultats


def hotes(a):
    d = a / "hotes-1"
    abi = (d / "abi").read_text()
    exiger("Ran 9 tests" in abi and "Ran 5 tests" in abi and "48 sélecteurs" in abi
           and abi.count("\nOK\n") == 2, "registre ABI")
    exiger("auto familles=2 modes=3 transitions=6" in (d / "dialogue.log").read_text(), "lien")
    exiger((d / "service.log").read_text().count("ok. 3 passed; 0 failed") == 2, "statut")
    chaine = (a / "chaine-1.log").read_text()
    exiger("Ran 3 tests" in chaine and chaine.rstrip().endswith("OK"), "filiation")
    exclusions = {"arm": "réservé à Q35", "live-admission-a8": "incompatible avec LIVE_ADMISSION_A8",
                  "photo-decodeurs": "incompatible avec COLLECTE_PCI",
                  "vtd-natif-q35": "incompatible avec MATERIEL_LAB",
                  "voisin-oem-q35": "incompatible avec le voisin hybride",
                  "ethernet-net4-ram": "incompatible avec ETHERNET_NET2_RAM"}
    for nom, motif in exclusions.items():
        exiger(motif in (a / "isolement-1" / nom).read_text(), nom)
    tests = {"fixe": 4, "automatique": 6, "renegociation": 10, "oem": 3,
             "auto-oem": 7, "nova-oem": 12, "service": 3, "novanet": 5,
             "autonome": 8, "rx-oem": 16, "bords": 3, "observe": 8, "fin": 25}
    produits_hotes = {}
    for cpu in ("aarch64", "x86_64"):
        p = d / cpu
        for nom, nombre in tests.items():
            exiger(f"ok. {nombre} passed; 0 failed" in (p / (nom + ".log")).read_text(), nom)
        h = {n: sha(p / n) for n in [*tests, "vitesse_service"]}
        exiger(h == {n: s for s, n in paires(p / "empreintes")}, p)
        produits_hotes[cpu] = h
    return dict(binaires=produits_hotes, tests_par_isa=dict(**tests, vitesse_service=3),
                exclusions=exclusions, registre=sha(d / "abi"), filiation=sha(a / "chaine-1.log"))


def hybride(a, mode):
    h = a / "hybride" / mode
    fige = {Path(n).name: s for s, n in gel(h, [h])}
    exiger((h.parent / "mesure-acteur").read_text().strip() == "364129b5caa23b1486e0134730fc8281530667b9", mode)
    acteur = h.parent / "acteur.elf"
    elf = h / "kernel.elf"
    image = lire(h / "entrees.json")
    pe = image["images"]["3"]["pe"]
    exiger(image["revision"] == MESURE and image["receipt"] == sha(a / "provenance-6.json")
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


def rapprocher(cas):
    exiger(set(cas) == set(OBS), "Sélection observée")
    resultats = {}
    for famille in FAMILLES:
        pages = 258 + int(famille == "alx")
        totaux = [0]*6
        rendus = 0
        for profil, essai in ESSAIS.items():
            identifiant = f"{profil}-{famille}"
            b, = cas[identifiant]["bilan"]["baux"]
            tx, rx = (0, 0) if essai.dette else (essai.fin_tx, essai.offres + max(0, essai.fin_tx - 6))
            exiger(b["comptes"] == [tx]*3 + [rx + int(essai.dette), rx, rx], identifiant)
            service = b["service"]
            mbits = 100 if essai.dette else 1000
            exiger([service["tx"], service["rx"]] == [tx, rx] and b["pid"] != b["client"]
                   and b["incarnation"] == b["epoque"] == b["prises"] == 1
                   and service["bps"] == mbits * 1_000_000 and b["mbits"] == mbits
                   and b["commun"] == b["observe"] == b["proposition"] == mbits
                   and b["incident"] == essai.incident
                   and service["etat"] == ("annule" if essai.dette else "ferme"), identifiant)
            if profil in SERIES:
                t, r, octets, fragments, empreintes = SERIES[profil]
                exiger((t, r) == (tx, rx) and service["octets"] == octets and
                       service["fragments"][1:3] == fragments and
                       service["empreintes"] == [f"{n:016x}" for n in empreintes], identifiant)
            if not tx and rx:
                exiger(b["spontanees"] == [[1, 0, 1514]], identifiant)
            if profil == "obs-long":
                for sens in (0, 1):
                    exiger([(n, i) for d, n, i, _ in b["indices"] if d == sens] ==
                           [(n, (n-1) % 256) for n in (255, 256, 257, 511, 512, 513)], identifiant)
            rendu = not (essai.dette or essai.incident)
            exiger(b["rendu"] is rendu and b["retenues"] == (0 if rendu else pages)
                   and b["invalidations"] == (5 if rendu else 2), identifiant)
            rendus += int(rendu)
            totaux = [x+y for x, y in zip(totaux, b["comptes"], strict=True)]
        exiger(rendus == 5 and totaux[0] == totaux[2] and totaux[3] == totaux[5]+1, famille)
        resultats[famille] = dict(journal=totaux, rendus=rendus, conservations=len(ESSAIS)-rendus)
    return resultats



def premier(a, initial):
    # Le treizième démarrage n'a pas terminé le dialogue. Ne pas
    # l'additionner aux douze témoins, ni les mêler au produit corrigé.
    d = initial / "observe-1"
    elfs = produits(initial, 1)
    revision = "8524d9add5c95269c8771d5b5143b00689d4dc2a"
    p = lire(initial / "provenance-1.json")
    exiger(p["novaOS"] == revision and p["novaDrivers"]["commit"] ==
           "fe33e1967ed57e481573dd837e19ccf969d67f86", "Premier pilote")
    cible = lire(a / "provenance-1.json")
    exiger(len(p) == 10 and all(cible[k][champ] == v[champ] for k, v in p.items()
           if k not in ("novaOS", "novaDrivers") for champ in ("commit", "tree")), "Autres fournisseurs")
    avant_locks, apres_locks = [dict((nom, h) for h, nom in paires(r / "locks-1")) for r in (initial, a)]
    exiger(len(avant_locks) == 9 and avant_locks.keys() == apres_locks.keys()
           and [n for n in avant_locks if avant_locks[n] != apres_locks[n]] ==
           ["components/novadrivers.lock.json"], "Delta de verrou")
    for x in (p, cible):
        exiger(x["novaNet"]["providers"]["NovaDrivers"] == x["novaDrivers"]["commit"], "Liaison pilote")
    avant = OBS[:13]
    controle_q35(d, avant)
    fige = paires(d / "fige")
    for x in ("avant", "apres"):
        exiger((d / x).read_text().splitlines() == [n + ": OK" for _, n in fige], x)
    for x in d.glob("*.py"):
        exiger(any(Path(n).name == x.name and h == sha(x) for h, n in fige), x)
    cas = {}
    for nom in avant:
        r = d / nom
        v = lire(r / "controle.json")["ovmf"]
        e = lire(r / "entrees.json")
        verifier_vm(v["commande"], False)
        exiger(e["revision"] == revision and e[".novacoreutils.json"] == sha(initial / "provenance-1.json")
               and e["NOVAOS.ELF"] == sha(d / "NOVAOS.ELF") and
               all(e[n] == h for n, h in elfs.items()), r)
        chargeur((a / "limine-modele.efi").read_bytes(), (r / "limine.conf").read_bytes(), e["BOOTX64.EFI"])
        serie = r / "serie.log"
        t = serie.read_text(errors="replace")
        cas[nom] = sha(serie)
        if nom != "obs-absent-tgp":
            lu = oem_avis_q35.relire(t, nom, lien_requis=True)
            exiger(json.loads(json.dumps(lu)) == v["resultat"], r)
            continue
        exiger("resultat" not in v and "op=8 rx=false issue=Conserve(Reprise)" in t
               and "NOVA bilan role=client" not in t and "issue=Rendu" not in t
               and t.rstrip().endswith("sortie=12") and cas[nom] ==
               "aacc45387af252e69dcfc866b5be8155ae9f96df75c49f2d589c046a9b6ad791", r)
        try:
            oem_avis_q35.relire(t, nom, lien_requis=True)
        except ValueError:
            pass
        else:
            raise ValueError("Échec initial compté comme réussite")
    return dict(mesure=revision, elf=elfs, charge=sha(d / "NOVAOS.ELF"), series=cas,
                complets=12, incomplet="obs-absent-tgp")


def irq_au_dd(cycle, serie):
    # Le jalon « actif » et le retour de RECEIVE précèdent la récolte.
    # N'attribuer à DD que la ligne du pilote, entre deux admissions.
    import re
    debut = f"VTDM admission incarnation={cycle['incarnation']} epoque={cycle['epoque']}"
    exiger(serie.count(debut) == 1, "Admission 82574L")
    extrait = serie.split(debut, 1)[1].split("VTDM admission ", 1)[0]
    lignes = [s for s in extrait.splitlines() if s.startswith("VTDM 82574 DD ")]
    exiger(len(lignes) == 1, "Nombre de DD")
    m = re.fullmatch(r"VTDM 82574 DD TX/RX=1/1 octets=60/60 IRQ=(\d+) ICR=([0-9a-f]+) index=0", lignes[0])
    exiger(m and int(m[1]) == cycle["dd"] and int(m[2], 16) == int(cycle["icr"], 16),
           "Lecture IRQ au DD")
    return int(m[1])


def irq82574(a):
    import os
    import subprocess
    d = a / "temoin82574"
    preuves_irq = d / "preuves"
    artefacts = lire(preuves_irq / "artefacts.json")
    noms = ["multi-msi", "multi-msix", "multi-reprise", "multi-neuf", "retard"]
    controle_q35(preuves_irq, noms)
    fige = gel(d, [d])
    exiger((a / "revision-lecteurs").read_text().strip() == "4d82684b895bec63b0a6954f18f4a0b3d98c3a51", "Lecteurs")
    for f in ("observer_retrait.py", "relire_retrait.py"):
        b = a / "mesure-irq" / f
        exiger(sha(b) == sha(OUTILS / f) and any(n.endswith("/mesure-irq/"+f) and h == sha(b)
               for h, n in fige), b)
    exiger("Pilote ou implantation différente" in (a / "implantations-irq-final").read_text()
           and "Pilote ou campagne" in (a / "refus-lecteur").read_text(), "Refus d'origine")
    for nom in noms:
        desc = lire(preuves_irq / nom / "controle.json")
        z = artefacts[nom]
        exiger(desc["ovmf"]["confinement_ip"] and desc["ovmf"]["liaison_locale"] ==
               "AF_UNIX sous verrou NovaOS" and desc["image"] == z["demarrage.img"]
               and sha(d / (nom + ".efi")) == z["stage/BOOTX64.EFI"]
               and desc["noyau"] == z["stage/NOVAOS.ELF"] == sha(a / "produits/q35.stripped"), nom)
    prog = ICI / "lire_observation.py"
    env = dict(os.environ, NOVA_MESURE_MSI="1", NOVA_PROFIL_RETRAIT_Q35="irq82574-observation")
    exiger(sha(prog) == sha(a / prog.name), "Lecteur corrigé")
    commande = [sys.executable, "-B", prog, a]
    refus = subprocess.run(commande, cwd=RACINE, capture_output=True,
                            env=dict(env, NOVA_PROFIL_RETRAIT_Q35="irq82574-renegociation"))
    exiger(refus.returncode != 0 and "Lecture réservée à la mesure 82574L observée" in refus.stderr.decode(), "Ancien profil accepté")
    exiger(subprocess.check_output(commande, cwd=RACINE, env=env) == (d / "resultats.json").read_bytes(),
           "Relecture 82574L")
    for script, fichier in (("attribuer_msi", "msi.json"), ("test_attribuer_msi", "mutations")):
        v = subprocess.check_output([sys.executable, "-B", OUTILS / (script + ".py"), preuves_irq], env=env)
        exiger(json.loads(v) == lire(d / fichier), script)
    exiger(len(lire(d / "mutations")) == 80, "Contre-épreuves IRQ")
    x = lire(a / "points-82574.json")
    exiger(x["avant"]["symboles"] == x["apres"]["symboles"] and
           x["avant"]["plages"] == x["apres"]["plages"] and
           sum(x["zones"].values()) == 11142, "Sites du pilote")
    series = {}
    mesures = lire(d / "msi.json")
    for nom, donnees in mesures["scenarios"].items():
        serie = (preuves_irq / nom / "serie.log").read_text()
        series[nom] = [dict(annonces=c["annonces"], remappages=c["remappages"],
                            irq_au_dd=irq_au_dd(c, serie), icr=c["icr"],
                            apic=c["appels_apic"], rappels=c["rappels"], pid=c["pid"],
                            incarnation=c["incarnation"], epoque=c["epoque"],
                            lectures=[(b["borne"], b["irq_depuis_admission"]) for b in c["bornes"]])
                       for c in donnees["cycles"]]
    return dict(pilote=mesures["pilote"], noyau=mesures["noyau"], charge=sha(a / "produits/q35.stripped"),
                lectures=series, series={n: sha(preuves_irq/n/"serie.log") for n in noms},
                zones=x["zones"], sites=sha(a/"points-82574.json"), mutations=80,
                resultats=sha(d/"resultats.json"), attribution=sha(d/"msi.json"))


def verifier(a, initial):
    exiger(sys.flags.optimize == 0, "assertions nécessaires aux lecteurs")
    cible = lire(a / "provenance-1.json")
    fournisseurs = {k: v["commit"] for k, v in cible.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9 and all(fournisseurs[k] == v for k, v in FOURNISSEURS.items()), cible)
    for i in range(1, 7):
        exiger(lire(a / f"provenance-{i}.json") == cible and
               (a / f"mesure-{i}").read_text().strip() == MESURE == cible["novaOS"], i)
        lignes = paires(a / f"locks-{i}")
        exiger(len(lignes) == 9 and {k: h for h, k in lignes} == {
            str(p.relative_to(RACINE)): sha(p) for p in (RACINE / "components").glob("*.lock.json")
        }, i)
    observe = oem(a, 1, "observe", OBS)
    totaux = rapprocher(observe["cas"])
    rejets = mutations(a / "observe-1", OBS)
    exiger(rejets == lire(a / "contre-1.json"), "Mutations")
    separation = lire(a / "separation-1.json")
    exiger(separation["mutations"] == 9 and len(separation["fonctions"]) == 24 and
           separation["sha256"] == {"natif.rs": lire(RACINE / "components/novakernel.lock.json")["files"][NATIF]["sha256"],
                                   "invite_oem.rs": sha(RACINE / REGIE),
                                   "fin_activite.rs": sha(RACINE / FIN)}, "Séparation")
    autonome = oem(a, 2, "autonome", RX)
    historique = oem(a, 3, "novanet", ANCIENS)
    fixes = oem(a, 6, "fixe", FIXES)
    communs = {nom: net4(a, i, nom) for i, nom in ((4, "net4"), (5, "renegociation"))}
    voisins = {mode: hybride(a, mode) for mode in ("nvme", "ahci")}
    comparaisons = {}
    for nom, m in lire(a / "comparaisons.json").items():
        x, y = m["avant"], m["apres"]
        exiger(sha(a / nom) == y["sha256"] and x["isa"] == y["isa"], nom)
        comparaisons[nom] = dict(reference=m["reference"], revision=m["revision"],
                                  avant=x["sha256"], apres=y["sha256"],
                                  entree_identique=x["entry"] == y["entry"],
                                  charges_identiques=x["load"] == y["load"])
    exiger(len(comparaisons) == 16, "comparaisons ELF")
    return dict(mesure=MESURE, initial=premier(a, initial), fournisseurs=fournisseurs, observe=observe, totaux=totaux,
                autonome=autonome, fixes=fixes, hybrides=voisins, separation=separation,
                mutations=rejets, novanet=historique, communs=communs, hotes=hotes(a),
                comparaisons=comparaisons, irq82574=irq82574(a))


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True, ensure_ascii=False))
