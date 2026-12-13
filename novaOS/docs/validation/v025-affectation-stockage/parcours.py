# SPDX-License-Identifier: MIT
"""Relire les frontières Live, prise sans trame et retrait avec stockage."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import tomllib


ENTREE = "12c088d853aa921179c6a94ac486ffbbbec9a198"
NOYAU = "e603fad22d7bec854332311ec36810d490051a0b"
DIGEST = "ba5e2d8e612998a0336f03db008bc4fec3462eedaa59864caca36d5f95d56085"
LECTEUR = "4425235ba730ed0e5bb8dfc319829c74cc231a5875335e585948cdc3b398ca89"
# Périmètre relu dans l'assemblage 48b0a103, sans figer les nouveaux
# consommateurs de la géométrie. Toute évolution ici appelle une revue.
BORNES = {
    "kernel/src/admission_a8.rs": ("pub(super) fn capturer()",),
    "kernel/src/sched/process.rs": ("pub(crate) fn observer_pci(",),
    "kernel/src/memory/mac_passif.rs": ("fn sonder_mac<'a>(",),
    "kernel/src/hardware/physical_dma.rs": (
        "fn couvrir(&mut self, nvme:", "fn continuite_depuis(",
    ),
    "kernel/src/hardware/physical_dma/natif.rs": (
        "pub(in crate::hardware) unsafe fn installer(",
        "fn verifier_tables(&self) -> Result<()>",
        "fn verifier_etat_oem_vide(",
        "pub(in crate::hardware) unsafe fn prendre_et_rendre_oem_ferme(",
    ),
    "boot/diagnostic-5u/garde.rs": ("pub fn perimetre_froid(",),
    "boot/diagnostic-5u/groupes.rs": ("pub fn racine_neuve_possible(",),
    "boot/diagnostic-5u/remise_plateforme.rs": (
        "pub(super) fn controler(&self, lien: Liaison, maintenant:",
        "pub(super) fn depuis_retrait(", "pub fn reprendre_avec_stockage",
        "pub fn commencer_retrait_stockage(", "pub fn verifier_fin_stockage(",
    ),
}


def exiger(valide, message):
    if not valide:
        raise ValueError(message)


def empreinte(os):
    # Limité aux fonctions relues, dont l'accolade finale est seule à ce
    # niveau d'indentation. Aucun essai d'interprétation du code Rust.
    h = sha256()
    for nom, reperes in BORNES.items():
        texte = (os / nom).read_text()
        for debut in reperes:
            blocs = re.findall(r"^([ ]*)(" + re.escape(debut) + r".*?^\1\})$",
                               texte, re.S | re.M)
            exiger(len(blocs) == 1, nom + " " + debut)
            h.update(nom.encode() + b"\0" + blocs[0][1].encode() + b"\0")
    return h.hexdigest()


def assemblage(base, entree):
    compos = base / "components"
    recu = compos / ".novacoreutils.json"
    brut = recu.read_bytes()
    exiger(sha256(brut).hexdigest() == recu.with_suffix(".sha256").read_text().strip(),
           "Reçu d’assemblage")
    refs = json.loads(brut)
    verrou = json.loads((compos / "novakernel.lock.json").read_bytes())
    rev = refs["novaOS"], refs["novaKernel"]["commit"]
    exiger(verrou["commit"] == rev[1], "NovaKernel")
    if entree:
        exiger(rev == (ENTREE, NOYAU), "L’entrée doit être celle de 48b0a103")
    for nom, info in verrou["files"].items():
        if nom.startswith(("novaOS/kernel/", "novaOS/boot/diagnostic-5u/")):
            exiger(sha256((base / nom).read_bytes()).hexdigest() == info["sha256"], nom)
    print("Révisions NovaOS et NovaKernel", *rev)
    return base / "novaOS"


def appels(noyau, entree):
    # Recensement lexical des appels directs. Les deux appels du gestionnaire
    # dans ses propres tests ne sont pas des demandes du Live.
    textes = {p.relative_to(noyau).as_posix(): p.read_text() for p in noyau.rglob("*.rs")}

    def sites(motif):
        return sorted(nom for nom, texte in textes.items() for _ in re.finditer(motif, texte))

    admission = "admission_a8.rs"
    exiger(sites(r"\bcapturer_avec_gel\b") == [admission, admission], "Entrée du gel")
    exiger(sites(r"\bprendre_et_rendre_oem_ferme\b") == ["hardware/physical_dma/natif.rs"],
           "Nouvelle référence au cycle sans trafic")
    inventaire = "hardware/pci_inventory.rs"
    prise = r"\bSource\s*::\s*prendre\b"
    debut_tests = re.search(r"#\[cfg\(test\)\]\s*mod\s+tests\s*\{", textes[inventaire])
    exiger(debut_tests and not re.search(prise, textes[inventaire][:debut_tests.start()])
           and [n for n in sites(prise) if n != inventaire] == ["hardware/nvme_domain.rs"],
           "Acquisition du gestionnaire")
    appel = r"\battribution_pci\s*::\s*recenser_sans_stockage\s*\("
    if entree:
        exiger(not sites(appel) and not sites(r"\.\s*recenser_stockage\b"),
               "Appel déjà présent à l’entrée")
    else:
        live = textes[admission]
        exiger(len(re.findall(appel, live)) == 1
               and re.search(r'#\[cfg\(target_os\s*=\s*"none"\)\]\s*[^;{}]*' + appel, live)
               and not re.search(r"\brecenser_avec_stockage\b", live), "Passe du Live")
        pci = textes[inventaire]
        for nom in ("recenser_sans_stockage", "recenser_avec_stockage", "constater_passe"):
            exiger(re.search(r"\bfn\s+" + nom + r"\b", pci), "Entrée du gestionnaire " + nom)
        exiger(re.search(r"\bfn\s+recenser_sans_stockage\b[^{}]*\{[^{}]*?"
                         r"\bconstater_passe\s*\(\s*\w+\s*,\s*\w+\s*,\s*None\b", pci),
               "Réservation introduite dans la branche sans stockage")
        exiger(re.search(r"\.\s*recenser_stockage\s*\(", pci), "Parcours partagé")
    print("Appels directs contrôlés, passe de stockage", "absente" if entree else "présente")


def relire(base, entree=False, dep=None):
    os = assemblage(base, entree)
    lecteur = os / "docs/validation/v025-attribution-stockage/parcours.py"
    exiger(sha256(lecteur.read_bytes()).hexdigest() == LECTEUR, "Lecteur historique")
    historique = runpy.run_path(str(lecteur))
    historique["profils"](tomllib.loads((os / "kernel/Cargo.toml").read_text())["features"])
    exiger(empreinte(os) == DIGEST, "Borne modifiée depuis 48b0a103")
    print("Fonctions relues", sum(map(len, BORNES.values())), DIGEST)
    appels(os / "kernel/src", entree)
    if dep is not None:
        texte = dep.read_text()
        historique["dependances"](texte)
        regle = texte.replace("\\\n", " ").splitlines()[0]
        for nom in ("hardware/pci_inventory.rs", "memory/mmio_passif.rs",
                    "preparation-a8/ressources_natives.rs"):
            exiger("/" + nom in regle, "Dépendance de la passe absente " + nom)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assemblage", type=Path)
    cli.add_argument("--entree", action="store_true", help="Référence historique 48b0a103")
    cli.add_argument("--dep-live", type=Path, help="Fichier dep-info du typage Live A8")
    args = cli.parse_args()
    relire(args.assemblage, args.entree, args.dep_live)
