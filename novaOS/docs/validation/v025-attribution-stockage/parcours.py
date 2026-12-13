# SPDX-License-Identifier: MIT
"""Relire les frontières Live et laboratoire sur l'assemblage contrôlé, sans compiler."""
import argparse
from hashlib import sha256
import json
from os.path import normpath
from pathlib import Path
import re
import shlex
import tomllib


# Les seize fichiers examinés à e1aae20b sont inchangés. Cette empreinte
# lie le relevé manuel aux sources et impose une nouvelle revue en cas d'écart.
FRONTIERE = (
    "kernel/src/main.rs", "kernel/src/boot.rs", "kernel/src/admission_a8.rs",
    "kernel/src/memory/firmware.rs", "kernel/src/sched/process.rs",
    "kernel/src/memory/mmio_passif.rs", "kernel/src/memory/mac_passif.rs",
    "kernel/src/memory/delegation_mac.rs", "kernel/src/hardware/physical_dma/natif.rs",
    "kernel/src/hardware/physical_dma/port_oem.rs",
    "user/ethernet-pci/lecture_bornee.rs", "user/ethernet-pci/identifiants.rs",
    "boot/preparation-a8/limine.patch", "boot/preparation-a8/inventaire.h",
    "boot/preparation-a8/parcours_natif_tests.rs", "boot/preparation-a8/remise_mac_tests.rs",
)
BASE = "cb2d5c809a5fcdf4fcae39650b701a659eb00930e91d65345a1a399576ffd517"
TESTS = {"amont::decodeurs_jusqu_aux_registres_sans_gcd",
         "amont::remise_mac_tests::transfert_uefi_cible_et_duree"}


def exiger(valide, message):
    if not valide:
        raise ValueError(message)


def profils(features):
    def requis(nom):
        actifs, file = set(), [nom]
        while file:
            cle = file.pop()
            if cle not in actifs:
                actifs.add(cle)
                file.extend(dep for dep in features[cle] if dep in features)
        return actifs

    live = requis("live-admission-a8")
    labo = requis("nvme-domaine-lab")
    froid = requis("ethernet-oem-froid-ram")
    exiger("live-video-6a" in live and live <= requis("collecte-pci"), "Entrée A8")
    exiger({"nvme-lab", "nvme-registre-lab", "nvme-vues-lab", "nvme-titulaire-lab"} <= labo,
           "Profils NVMe")
    exiger({"ethernet-oem-amont-ram", "ethernet-oem-ferme-ram"} <= froid, "Prise froide")
    for entree in ("live-admission-a8", "collecte-pci", "photo-decodeurs"):
        exiger(requis(entree).isdisjoint(labo | froid), "Dépendance de laboratoire " + entree)
    exiger(froid.isdisjoint(labo), "Profils de laboratoire confondus")
    print("Graphe Cargo des profils x86_64 distincts", sorted(live), sorted(labo), sorted(froid))


def gestionnaire(inventaire, modules, domaine, kernel):
    if kernel == "31027e10b2a8374c79c7d0a7df2094c87c37b807":
        exiger("mod attribution_pci" not in inventaire, "Référence de départ")
        print("Point d'entrée sans gestionnaire local à cette révision")
        return
    # Contrôle des sites d'entrée, sans réinterpréter la décision Rust.
    test = r"#\s*\[\s*cfg\(\s*test\s*\)\s*\]\s*"
    for constructeur in (r"impl\s+Delegation\b", r"pub\(crate\)\s+fn\s+essai\b",
                         r"pub\(crate\)\s+fn\s+deleguer_essai\b"):
        exiger(len(re.findall(constructeur, inventaire)) == 1
               and re.search(test + constructeur, inventaire), "Constructeur de test " + constructeur)

    # La suite interne de pci_inventory.rs exerce elle-même Source::prendre.
    # Dans l'intégration seule la demande de discover doit rester présente.
    suite = re.split(test + r"mod\s+tests\s*\{", inventaire.partition("mod attribution_pci")[2])[0]
    exiger(suite and not re.search(r"\bSource\s*::\s*prendre\b", suite),
           "Prise du gestionnaire dans l'inventaire")
    exiger('#[cfg(all(target_arch="x86_64",feature="nvme-lab"))]pub(crate)modnvme_domain;'
           in re.sub(r"\s+", "", modules),
           "Sélection du consommateur NVMe")
    prise = r"\battribution_pci\s*::\s*Source\s*::\s*prendre\s*\("
    exiger(len(re.findall(prise, domaine)) == 1, "Demande du gestionnaire")
    print("Constructeurs de délégation d'essai et sélection du consommateur NVMe vérifiés")


def sources(assemblage):
    compos = assemblage / "components"
    recu = compos / ".novacoreutils.json"
    brut = recu.read_bytes()
    exiger(sha256(brut).hexdigest() == recu.with_suffix(".sha256").read_text().strip(),
           "Reçu d'assemblage")
    revisions = json.loads(brut)
    racine = assemblage / "novaOS"
    for nom in ("novaKernel", "novaDrivers"):
        verrou = json.loads((compos / (nom.lower() + ".lock.json")).read_bytes())
        exiger(verrou["commit"] == revisions[nom]["commit"], nom)
        for chemin, entree in verrou["files"].items():
            if chemin.startswith("novaOS/kernel/") or chemin.removeprefix("novaOS/") in FRONTIERE:
                exiger(sha256((assemblage / chemin).read_bytes()).hexdigest() == entree["sha256"],
                       "Source discordante " + chemin)
    print("Révisions NovaOS et NovaKernel", revisions["novaOS"], revisions["novaKernel"]["commit"])
    empreinte = sha256()
    for nom in FRONTIERE:
        empreinte.update(nom.encode() + b"\0" + sha256((racine / nom).read_bytes()).digest())
    exiger(empreinte.hexdigest() == BASE, "Frontière Live modifiée depuis e1aae20b")
    print("Périmètre relu", len(FRONTIERE), BASE)

    # Relever les références directes supplémentaires dans le noyau, y
    # compris les chemins qualifiés. Un site nouveau demande une revue.
    # Ce recensement lexical ne résout ni macros ni appels indirects.
    motif = re.compile(r"\b(?:capturer_avec_gel|prendre_et_rendre_oem_ferme|"
                       r"avec_remise_mac|avec_titre_froid|Gel\s*::\s*(?:reprendre|recevoir))\b")
    noyau = racine / "kernel/src"
    gestionnaire((noyau / "hardware/pci_inventory.rs").read_text(),
                 (noyau / "hardware/mod.rs").read_text(),
                 (noyau / "hardware/nvme_domain.rs").read_text(),
                 revisions["novaKernel"]["commit"])
    exceptions = {"hardware/nvme_domain.rs", "hardware/pci_inventory.rs"}
    for source in noyau.rglob("*.rs"):
        texte = source.read_text()
        if source.relative_to(noyau).as_posix() not in exceptions:
            exiger(not re.search(r"\bSource\s*::\s*prendre\b", texte),
                   "Demande supplémentaire " + str(source))
        if source.relative_to(racine).as_posix() not in FRONTIERE:
            exiger(not motif.search(texte), "Référence supplémentaire " + str(source))
    profils(tomllib.loads((racine / "kernel/Cargo.toml").read_text())["features"])


def dependances(texte):
    # Première règle dep-info émise par rustc. Accepter les chemins absolus
    # ou relatifs au workspace et résoudre les #[path] contenant « .. ».
    regle = texte.replace("\\\n", " ").splitlines()[0]
    cible, sep, donnees = regle.partition(": ")
    exiger(sep and "novaos" in Path(cible).name, "Cible Rust Live absente")
    chemins = {"/" + normpath(p) for p in shlex.split(donnees)}

    def contient(nom):
        return any(p.endswith("/" + nom) for p in chemins)

    for nom in ("kernel/src/admission_a8.rs", "kernel/src/memory/mac_passif.rs",
                "kernel/src/memory/delegation_mac.rs", "kernel/src/hardware/physical_dma/natif.rs",
                "user/ethernet-pci/lecture_bornee.rs"):
        exiger(contient(nom), "Dépendance Live absente " + nom)
    for nom in ("kernel/src/hardware/nvme_domain.rs", "kernel/src/sched/process/nvme.rs",
                "tests/vtd_natif/projection_fermee.rs", "tests/vtd_natif/titulaire_froid.rs"):
        exiger(not contient(nom), "Dépendance de laboratoire dans le Live " + nom)
    print("Dépendances du typage Live vérifiées")


def points(dossier):
    for isa in ("arm64", "x86_64"):
        texte = (dossier / ("points-" + isa)).read_text()
        noms = re.findall(r"^test (\S+) \.\.\.", texte, re.M)
        valides = re.findall(r"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", texte, re.M)
        exiger(len(noms) == len(TESTS) and set(noms) == TESTS
               and len(valides) == texte.count("test result:")
               and sum(map(int, valides)) == len(TESTS), "Tests des deux chemins " + isa)
        print(isa, "deux tests hôtes réussis")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assemblage", type=Path)
    cli.add_argument("--dep-live", type=Path, help="Fichier dep-info du noyau Live A8")
    cli.add_argument("--points", type=Path, help="Journaux des deux tests Rust ciblés par ISA")
    args = cli.parse_args()
    sources(args.assemblage)
    if args.dep_live:
        dependances(args.dep_live.read_text())
    if args.points:
        points(args.points)
