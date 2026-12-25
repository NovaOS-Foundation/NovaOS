# SPDX-License-Identifier: MIT
"""Relire sans VM les produits et les bilans. N'exécute aucun fichier de l'archive."""
from pathlib import Path
import hashlib
import json
import runpy
import sys

ICI = Path(__file__).resolve().parent
VALIDATION = ICI.parent
OUTILS = ICI.parents[3] / "novaOS/tests/vtd_natif"
sys.path.insert(0, str(OUTILS))
source = runpy.run_path(str(VALIDATION / "v025-novanet-oem/verifier.py"))
elf = runpy.run_path(str(VALIDATION / "v025-reception-elf/analyser.py"))["lire"]
voisin = runpy.run_path(str(VALIDATION / "v025-voisin-autonome/verifier.py"))
exiger, sha, lire, paires = (source[k] for k in ("exiger", "sha", "lire", "paires"))
from test_mixte_oem import charger, comparer, campagne
from oem_avis_q35 import relire

REVISION = "8f9fd27a01a21556af8d66756ee94dba3a595c7d"
VERROUS = {
    "novaKernel": "be51c64025ca9e56079e624824bd52813a0d8a81",
    "novaDrivers": "7929b2b5ab7454f6ccdde8e34993b20811839247",
    "novaNet": "bf3f5920e43b8e17a1a4924e844ef6739a362742"
}
FAMILLES = ("tgp", "alx")
LOTS = {
    1: ("mixte", "mix-", "tt rr tr rt tour separe rx due ferme sans"),
    2: ("observe", "obs-", "rx court mini asym long due absent discordant etranger curseur"),
    3: ("fixe", "", "trames tx-tardif"),
    4: ("novanet", "nova-", "mille cent dix reprise due"),
    5: ("autonome", "rx-", "long coupe-tx coupe-rx due"),
}


def produit(a, i, d):
    dossier = a / f"elf-{i}"
    h = {n: sha(dossier / n) for n in ("novaos", "acteur.elf")}
    exiger(h == {n: s for s, n in paires(dossier / "empreintes")}, dossier)
    brut, noyau, _ = elf(dossier / "novaos")
    charge, memoire, _ = elf(d / "NOVAOS.ELF")
    acteur, contenu, _ = elf(dossier / "acteur.elf")
    exiger(brut["isa"] == charge["isa"] == acteur["isa"] == 62, d)
    for k in ("type", "entry", "load"):
        exiger(brut[k] == charge[k], (d, k))
    for image in (noyau, memoire):
        exiger(image.count(contenu) == 1, dossier)
        debut = image.index(contenu)
        exiger(any(s["flags"] == 4 and s["offset"] <= debut
                   and debut + len(contenu) <= s["offset"] + s["filesz"]
                   for s in charge["load"]), "acteur hors segment R")
    for marque, numeros in ((b"NOVA descripteur", {1, 2, 4, 5}), (b"NOVA fragments", {1, 2, 5}),
                             (b"OBS programme", {1, 2}), (b"OBS retrait", {1, 2}),
                             (b"MIX profil cas=", {1})):
        exiger((marque in noyau) == (i in numeros), (d, marque))
    return dict(**h, charge=charge["sha256"])


def provenance(a, i):
    exiger((a / f"mesure-{i}").read_text().strip() == REVISION, i)
    verrou = a / f"locks-{i}"
    exiger(sha(verrou) == sha(a / "locks-1") and len(paires(verrou)) == 9, verrou)
    for h, nom in paires(verrou):
        exiger(sha(ICI.parents[3] / nom) == h, nom)
    piece = a / f"provenance-{i}.json"
    p = lire(piece)
    exiger(p["novaOS"] == REVISION and all(p[nom]["commit"] == h for nom, h in VERROUS.items()), piece)
    return sha(piece)


def serie(a, i):
    groupe, prefixe, noms = LOTS[i]
    d = a / f"{groupe}-{i}"
    cas = [prefixe+n+"-"+f for n in noms.split() for f in FAMILLES]
    if i == 1:
        cas.append("mix-intercale-alx")
    source["controle_q35"](d, cas)
    fige = source["gel"](d, [d])
    h = produit(a, i, d)
    marque = provenance(a, i)
    modele = a.parent / "v025-observateur-suite-1212/limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], modele)
    exiger({x.parent.name for x in d.glob("*/serie.log")} == set(cas), d)
    bilans = {}
    for nom in cas:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        source["verifier_vm"](v["commande"], False)
        e = lire(p / "entrees.json")
        exiger(e["revision"] == REVISION and e[".novacoreutils.json"] == marque, nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and any(Path(n).name == k and s == h[k] for s, n in fige), nom)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["BOOTX64.EFI"])
        exiger("cmdline: ethernet-oem-ram-" + nom + "\n" in conf.decode()
               and hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        texte, empreinte = charger(d, nom)
        bilan = relire(texte, nom, lien_requis=True)
        exiger(json.loads(json.dumps(bilan)) == v["resultat"], nom)
        if i == 1:
            profil, famille = nom.rsplit("-", 1)
            if profil in {"mix-tt", "mix-rr", "mix-tr", "mix-rt"}:
                autre = f"mix-separe-{famille}"
                ref, _ = charger(d, autre)
                comparer(texte, bilan, ref, relire(ref, autre, lien_requis=True))
        bilans[nom] = dict(serie=empreinte, image=e["image"], efi=e["BOOTX64.EFI"],
                           bilan=bilan if i == 1 else "ok")
    return dict(elf=h, provenance=marque, cas=bilans)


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
             "autonome": 8, "rx-oem": 16, "bords": 3, "observe": 8, "fin": 27,
             "service-mixte": 9, "fin-mixte": 28}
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
    fige = {Path(n).name: s for s, n in source["gel"](h, [h])}
    exiger((h.parent / "mesure-acteur").read_text().strip() == "f81e2080ec302504aa7c81ccf00f80c838494735", mode)
    acteur = a.parent / "v025-quatre-blocs-1212/elf-2/acteur.elf"
    exiger([s for s, _ in paires(h.parent / "reference-acteur")] == [sha(acteur)], acteur)
    elf = h / "kernel.elf"
    image = lire(h / "entrees.json")
    pe = image["images"]["3"]["pe"]
    exiger(image["revision"] == REVISION and image["receipt"] == sha(a / "provenance-3.json")
             and sha(acteur) == voisin["ACTEUR"] == fige["acteur.elf"]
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
             and not p["avant"]["exceptions"] and p["apres"]["exceptions"] == voisin["INIT"]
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
                essai=voisin["parcours"](h, mode, "n"))



def contre_epreuves(a):
    import test_independant_oem
    import test_autonome_oem
    import test_novanet_oem
    historique = a.parent / "v025-observateur-suite-1212"
    exiger(sha(historique / "MANIFESTE") ==
           "e4b5398421c1743c343c8916a3f72ce3c110c4eb96265dc0d0b3f75ff1b231da", historique)
    index = {n.removeprefix("./"): h for h, n in paires(historique / "MANIFESTE")}
    for p in ("court", "asym"):
        for f in FAMILLES:
            chemin = f"observe-1/obs-{p}-{f}/serie.log"
            exiger(sha(historique / chemin) == index[chemin], chemin)
    mixte = campagne(a / "mixte-1", historique / "observe-1", [])
    exiger(mixte == lire(a / "contre-1.json"), "mutations mixtes")
    refus = dict(mixte=sum(sum(c["rejets"].values()) for c in mixte.values()))
    for i, module in ((2, test_independant_oem), (4, test_novanet_oem), (5, test_autonome_oem)):
        nom = LOTS[i][0]
        cas = module.campagne(a / f"{nom}-{i}", [])
        exiger(cas == lire(a / f"contre-{i}.json"), nom)
        refus[nom] = sum(v for s in cas.values() for k, v in s.items() if k not in ("sha256", "baux"))
    return refus


def verifier(a):
    profils = {v[0]: serie(a, i) for i, v in LOTS.items()}
    co = profils["mixte"]["cas"]
    rendus = sum(c["bilan"]["baux"][0]["rendu"] for c in co.values())
    exiger(len(co) == 21 and rendus == 14, "réception mixte")
    exiger(len({x["elf"]["charge"] for x in profils.values()}) == len(LOTS), "profils confondus")
    exiger(lire(a / "independance-1.json")["mutations"] == 9, "séparation")
    exiger(sha(a / "locks-1") == "8302922e1def0d2c2de79eb7b320655c1691427ac266608281f0aa21698b1bb9",
           "neuf verrous")
    return dict(mesure=REVISION, fournisseurs=VERROUS, profils=profils,
                hotes=hotes(a), mutations=contre_epreuves(a),
                hybrides={m: hybride(a, m) for m in ("nvme", "ahci")})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), sort_keys=True, indent=2))
