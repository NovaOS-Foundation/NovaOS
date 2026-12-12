# SPDX-License-Identifier: MIT
"""Relire le lot sans exécuter de programme provenant des archives."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import zipfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
OUTILS = RACINE / "novaOS/tests/vtd_natif"
precedent = runpy.run_path(str(ICI.parent / "v025-remise-fermee/verifier.py"))
source = precedent["source"]
exiger, sha, lire, paires = (source[x] for x in ("exiger", "sha", "lire", "paires"))
elf = precedent["mixte"]["elf"]
from lire_remise_invitee import CAS
from test_remise_invitee import campagne as fermes
from test_mixte_oem import campagne as mixtes, charger
from oem_avis_q35 import relire

MESURE = "33b6b7b2a45c56d9b34e90ccf650cd8eeb445802"
COMPOSANTS = {
    "novaKernel": "9622ecf3dacbfde7d407eaedeae0f97c745b769e",
    "novaDrivers": "7929b2b5ab7454f6ccdde8e34993b20811839247",
    "novaNet": "bf3f5920e43b8e17a1a4924e844ef6739a362742",
}
MIX = ["mix-" + m + "-" + f for m in ("tt", "rr", "due", "sans") for f in ("tgp", "alx")]
FERME = (b"FERME debut", b"FERME bilan", b"REMISE piece")
ACTIF = (b"OEM debut", b"OEM portal", b"MIX profil cas=", b"OBS retrait", b"NOVA fragments")


def composition(a, ref):
    for nom in ("mesure-{}", "locks-{}", "provenance-{}.json"):
        exiger(sha(a / nom.format(1)) == sha(a / nom.format(2)), nom)
    exiger((a / "mesure-1").read_text().strip() == MESURE, "candidat invité")
    recu = a / "provenance-1.json"
    r = lire(recu)
    exiger(r["novaOS"] == MESURE and all(r[k]["commit"] == s for k, s in COMPOSANTS.items()), recu)
    verrous = {n: h for h, n in paires(a / "locks-1")}
    avant = {n: h for h, n in paires(a / "verrous-entree")}
    exiger(len(verrous) == 9 and avant.keys() == verrous.keys(), "verrous")
    exiger([k for k in avant if avant[k] != verrous[k]] == ["components/novakernel.lock.json"], "delta")
    exiger(verrous == {str(p.relative_to(RACINE)): sha(p)
                       for p in (RACINE / "components").glob("*.lock.json")}, "projection")
    produits = lire(a / "produits.json")
    archive = ref / "produits.zip"
    origine = sha(archive)
    with zipfile.ZipFile(a / "produits.zip") as z, zipfile.ZipFile(archive) as autre:
        propres = {n for n, x in produits.items() if "precedent" not in x}
        exiger(len(produits) == 21 and len(z.namelist()) == len(propres)
               and set(z.namelist()) == propres, "produits")
        for nom, info in produits.items():
            if nom not in propres:
                exiger(info["precedent"] == origine, "référence externe")
            b = (z if nom in propres else autre).read(nom)
            exiger(len(b) == info["taille"] and hashlib.sha256(b).hexdigest() == info["sha256"], nom)
            if b.startswith(b"\x7fELF"):
                exiger(not any(x in b for x in FERME), nom)
    return dict(novaOS=MESURE, **COMPOSANTS, recu=sha(recu), produits=produits)


def charge(a, d, numero):
    racine = a / f"elf-{numero}"
    h = {x: sha(racine / x) for x in ("novaos", "acteur.elf")}
    exiger(h == {n: s for s, n in paires(racine / "empreintes")}, racine)
    brut, noyau, _ = elf(racine / "novaos")
    chargeable, memoire, _ = elf(d / "NOVAOS.ELF")
    acteur, contenu, _ = elf(racine / "acteur.elf")
    exiger(brut["isa"] == chargeable["isa"] == acteur["isa"] == 62, d)
    for k in ("type", "entry", "load"):
        exiger(brut[k] == chargeable[k], (d, k))
    for image in (noyau, memoire):
        exiger(image.count(contenu) == 1, "incorporation")
        debut = image.index(contenu)
        exiger(any(s["flags"] == 4 and s["offset"] <= debut
                   and debut + len(contenu) <= s["offset"] + s["filesz"]
                   for s in chargeable["load"]), "acteur hors segment R")
        for mot in FERME + ACTIF:
            exiger((mot in image) == ((mot in FERME) == (numero == 1)), mot)
    return dict(**h, charge=chargeable["sha256"])


def campagne(a, numero, recu):
    ferme = numero == 1
    dossier, noms = ("ferme", list(CAS)) if ferme else ("oem", MIX)
    d = a / dossier
    exiger((a / ("cas-" + dossier)).read_text().splitlines() == noms and
           {p.parent.name for p in d.glob("*/serie.log")} == set(noms), "sélection")
    source["controle_q35"](d, noms)
    fige = source["gel"](d, [d])
    h = charge(a, d, numero)
    modele = a.parent / "v025-observateur-suite-1212/limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], "Limine")
    if ferme:
        tests = fermes(d, noms, a / "elf-1/acteur.elf")
        for cpu in ("arm64", "x86_64"):
            exiger(tests == lire(a / f"mutations-{cpu}.json"), cpu)
    else:
        tests = mixtes(d, a.parent / "v025-mixte-1212/observe-2", noms)
        exiger(tests == lire(a / "mutations.json"), "mutations OEM")
    resultats = {}
    for nom in noms:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        source["verifier_vm"](v["commande"], False)
        e = lire(p / "entrees.json")
        exiger(e["revision"] == MESURE and e[".novacoreutils.json"] == recu, nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and (h[k], k) in [(s, Path(n).name) for s, n in fige], k)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["BOOTX64.EFI"])
        exiger("cmdline: ethernet-oem-ram-" + nom + "\n" in conf.decode()
               and hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        texte, trace = charger(d, nom)
        if ferme:
            bilan = resultat = tests[nom]["bilan"]
        else:
            bilan = relire(texte, nom, lien_requis=True)
            bail, = bilan["baux"]
            resultat = {k: bail[k] for k in ("pid", "client", "incarnation", "epoque",
                                             "mbits", "comptes", "rendu", "retenues", "invalidations")}
        exiger(json.loads(json.dumps(bilan)) == v["resultat"], nom)
        resultats[nom] = dict(trace=trace, image=e["image"], efi_image=e["BOOTX64.EFI"], **resultat)
    if ferme:
        exiger({n for n, x in resultats.items() if x["eligible"]} ==
               {"ferme-ok-tgp", "ferme-ok-alx"}, "éligibilité finale")
        exiger(all(not x["rendu"] and not x["depots"] and x["voisin"]
                   for x in resultats.values()), "domaine fermé")
    return dict(produits=h, cas=resultats,
                rejets=sum(sum(r["rejets"].values()) for r in tests.values()))


def exclusions(a):
    lignes = (a / "exclusions-1-suite").read_text().splitlines()
    attendus = {"live-admission-a8", "photo-decodeurs", "collecte-pci", "vtd-natif-q35",
                "voisin-oem-q35,voisin-nvme", "voisin-oem-q35,voisin-ahci", "suite-pcie",
                "ethernet-oem-auto-ram", "ethernet-oem-mixte-ram", "ethernet-net4-ram", "mmio-temoin-q35"}
    exiger(len(lignes) == 13 and "OEM RAM réservé à Q35" in lignes[0]
           and "un seul voisin Q35" in lignes[1], "garde de cible")
    prefixe = "x86_64-unknown-none ethernet-oem-ferme-ram,"
    for ligne in lignes[2:]:
        nom, sep, raison = ligne.removeprefix(prefixe).partition(" Remise fermée incompatible avec ")
        exiger(ligne.startswith(prefixe) and sep and raison and nom in attendus, ligne)
        attendus.remove(nom)
    exiger(not attendus and lire(a / "separation-1")["mutations"] == 9, "exclusions")
    for cpu in ("arm64", "x86_64"):
        for profil, nombre in (("normal", 5), ("ferme", 6)):
            log = (a / f"epoch/{cpu}-{profil}.log").read_text()
            exiger(f"{nombre} passed; 0 failed" in log and
                   ("origine_fermee_une_seule_fois ... ok" in log) == (profil == "ferme"), cpu)
    return len(lignes)


def sondes(a):
    for dossier in ("depot", "projection"):
        for digest, nom in paires(a / dossier / "SHA256SUMS"):
            exiger(Path(nom).name == nom and sha(a / dossier / nom) == digest, nom)
    depot = (a / "depot/controle.log").read_text()
    projection = (a / "projection/t3.log").read_text()
    for alx in ("true", "false"):
        for i in range(18):
            exiger(depot.count(f"Fermé alx={alx} cas={i} ") == 2, (alx, i))
        for i in range(7):
            exiger(projection.count(f"Projection alx={alx} cas={i} ") == 2, (alx, i))
    exiger(depot.count("retour=true") == 4 and depot.count("voisin=intact") == 72, "dépôt")
    for cpu in ("aarch64", "x86_64"):
        for mode, code in (("mut", "E0596"), ("fuite", "E0521")):
            exiger(f"{cpu} emprunt_{mode} {code}" in depot, (cpu, mode))
    with zipfile.ZipFile(a / "sondes.zip") as z:
        exiger(len(z.namelist()) == 6 and z.testzip() is None, "sondes")
        for nom in z.namelist():
            log = depot if nom.startswith("depot/") else (a / "epoch/empreintes").read_text()
            exiger(hashlib.sha256(z.read(nom)).hexdigest() in log, nom)
    exiger("Le témoin de remise fermée exige le profil privé" in (a / "refus.log").read_text(),
           "garde de l'acteur")
    return dict(depot=72, projection=28, emprunts=4, boot_id=22)


def verifier(a):
    ref = a.parent / "v025-remise-fermee-1212"
    h = composition(a, ref)
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(ref / "pieces/plateformes.json"), "dossiers séparés")
    ferme = campagne(a, 1, h["recu"])
    oem = campagne(a, 2, h["recu"])
    exiger(sha(ref / "elf-1/acteur.elf") == oem["produits"]["acteur.elf"], "acteur mixte")
    analyser = runpy.run_path(str(ICI.parent / "v025-reception-elf/analyser.py"))
    ecarts = analyser["comparer"](ref / "elf-1/novaos", a / "elf-2/novaos")
    exiger(ecarts == lire(a / "ecarts-elf.json"), "écarts de segments")
    return dict(assemblage=h, sondes=sondes(a), hotes=precedent["hotes"](a), exclusions=exclusions(a),
                ferme=ferme, oem=oem, dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                                               for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
