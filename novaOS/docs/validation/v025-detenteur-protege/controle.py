# SPDX-License-Identifier: MIT
"""Relire le trajet Live à partir des sources, de rustc et des deux ELF passifs."""
import argparse
from hashlib import sha256
import json
from os.path import normpath
from pathlib import Path
import re
import runpy
import shlex
import subprocess

OS = "00700964660cbb9390528881a559f902acab65e3"
KERNEL = "ae396dff56ba9bb69fea199a77187011b7dcf70e"
PROFILS = ("live-admission-a8", "photo-decodeurs")
NATIF = "novaos::hardware::physical_dma::natif"
REGISTRE = NATIF + "::UNITES"
SOLDE = "<" + NATIF + "::reservation::Recu>::annuler_pour"
CAPTURE = "novaos::admission_a8::capturer"
PASSE = "novaos::hardware::pci_inventory::attribution_pci::passe::recenser_sans_stockage"
FRONTIERES = ("installer", "confier_oem", "prendre_et_rendre_oem_ferme", "recenser_avec_stockage")
EXCLUS = ("hardware/physical_dma/banc_q35.rs", "hardware/nvme_domain.rs",
          "sched/process/nvme.rs", "sched/process/ipc/thread_probe.rs",
          "tests/vtd_natif/invite_oem.rs")


def exiger(valide, message):
    if not valide:
        raise ValueError(message)


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def ordre(texte, *etapes):
    for etape in etapes:
        _, trouve, texte = texte.partition(etape)
        exiger(trouve, "Étape absente ou ordre modifié " + etape)


def sources(base, dep):
    import tomllib

    n = base / "novaOS"
    docs = n / "docs/validation"
    lecteur = docs / "v025-affectation-stockage/parcours.py"
    exiger(digest(lecteur) == "5f82956b00343d1da16d98bbc54e8450ad62147c3c5d243b30fca552281db7ae",
           "Lecteur historique")
    runpy.run_path(str(lecteur))["relire"](base, dep=dep)
    k = n / "kernel/src"
    fichiers = {p.relative_to(k).as_posix(): p.read_text() for p in k.rglob("*.rs")}
    h = "hardware/"
    p = h + "physical_dma/"
    natif = fichiers[p + "natif.rs"]
    ancien = runpy.run_path(str(docs / "v025-attribution-stockage/parcours.py"))
    ancien["gestionnaire"](fichiers[h + "pci_inventory.rs"], fichiers[h + "mod.rs"],
                          fichiers[h + "nvme_domain.rs"], KERNEL)
    cfg = tomllib.loads((n / "kernel/Cargo.toml").read_text())["features"]
    for profil in PROFILS + ("collecte-pci",):
        actifs, file = set(), [profil]
        while file:
            item = file.pop()
            if item not in actifs:
                actifs.add(item)
                file.extend(j for j in cfg[item] if j in cfg)
        exiger("live-admission-a8" in actifs and actifs.isdisjoint(
            {"nvme-lab", "vtd-natif-q35", "ethernet-oem-ram", "thread-probe"}), profil)

    def sites(motif):
        return sorted(f for f, texte in fichiers.items() for _ in re.finditer(motif, texte))

    exiger(sites(r"\bnatif\s*::\s*installer\b") == [p + "banc_q35.rs"] * 2, "Appel installer")
    exiger(sites(r"\bconfier_oem\b") == ["sched/process/ipc/mod.rs",
                                          "sched/process/ipc/thread_probe.rs"], "Création du dépôt")
    exiger(sites(r"\brecenser_avec_stockage\b") == [h + "pci_inventory.rs"] * 2,
           "Réexaminer le consommateur de la passe")
    ordre(fichiers["admission_a8.rs"], "capturer_avec_gel(None)", "titulaire: None",
          "decrire_localise(", "recenser_sans_stockage(", "obs.relever_mac(")
    ordre(fichiers[p + "banc_q35.rs"], 'return Err("propriete NVMe non remise")',
          "0x1af4, 0x1042", "natif::installer(", "natif::installer(")
    ordre(natif, "static UNITES:", "Mutex::new(Vec::new())", "unsafe fn installer(",
          ".groupe_avec_ponts(", "inventaire.classe(source)", "identite_fermee(classe)",
          "UNITES.lock()", "Region::map(", "match classe", "0x020000 =>", "0x010000 =>",
          "_ => return Err(Error::Denied)", ".perimetre_froid(", "find(|u| u.base == unit)",
          "Origine::Froide", "Origine::Dormante", "slot.push(Unite {")
    ordre(natif, "fn annuler(token:", "UNITES.lock()", "chercher(", "verifier_sous_verrou(",
          "liberer_pages(", "fn prendre_et_rendre_oem_ferme(", "UNITES.lock()",
          "domaine_oem_vide(", "u.verifier()?", "Port::lier(", "port.cycle_ferme(",
          "verifier_domaine_oem_vide(", "quarantaine = false")
    ordre(fichiers["sched/process/ipc/mod.rs"], "fn confier_oem(", "s.ipc.oem = Some(depot)",
          "fn solder_oem(", "s.ipc.oem.as_mut()?", "d.reprendre()?", "irq.was_enabled()",
          "r.annuler_pour(", "oem: None")
    lib = n / "boot/diagnostic-5u"
    ordre((lib / "groupes.rs").read_text(), "fn groupe_avec_ponts(", "fn groupe_controle(",
          "self.valider_titulaires()?", "verifier(parent.adresse, plage)?",
          "fn racine_neuve_possible(", "f.pont.is_some()", "Err(Refus::Portee)")
    ordre((lib / "garde.rs").read_text(), "fn perimetre_froid(", "self.valider_titulaires()?",
          "self.racine_neuve_possible(source)?")
    print("Ordre des contrôles, appels du banc et du dépôt vérifiés")


def dependances(texte):
    regle = texte.replace("\\\n", " ").splitlines()[0]
    noms = [normpath(p) for p in shlex.split(regle.split(": ", 1)[1])]
    for nom in EXCLUS:
        exiger(not any(s.endswith("/" + nom) for s in noms), "Inclusion " + nom)
    for nom in ("hardware/physical_dma/natif.rs", "sched/process/ipc/mod.rs",
                "admission_a8.rs", "hardware/pci_inventory.rs"):
        exiger(any(s.endswith("/" + nom) for s in noms), "Module absent " + nom)


def relever_mir(fichier):
    # Format textuel de la version de rustc relevée. Les corps génériques
    # peuvent être présents sans appel ni symbole dans un produit lié.
    lignes = []
    etape = ""
    with fichier.open() as donnees:
        for ligne in donnees:
            if ligne.startswith(("fn ", "static ")):
                etape = ligne.split("(", 1)[0] if ligne.startswith("fn ") else ligne.split(": ", 1)[0]
                if etape.removeprefix("fn ") in FRONTIERES:
                    lignes.append([etape, "definition"])
            elif ligne.startswith("}"):
                etape = ""
            elif etape and " = " in ligne and any(m in ligne for m in (
                "capturer()", "capturer_avec_gel(", "Option::<Gel", "titulaire: ",
                "Option::<novaos_vtd_multi::Adresse>::None", "decrire_localise(",
                "recenser_sans_stockage(", "constater_passe::<", "delegation exclusive absente",
                "Vec::<natif::Unite>::new(", " = natif::Unite {", "installer(",
                "confier_oem(", "recenser_avec_stockage", "prendre_et_rendre_oem_ferme(",
                " = solder_oem(", " = reservation::Recu::annuler_pour(")):
                if "titulaire: " in ligne and "novaos_vtd_multi::Fonction {" not in ligne:
                    continue
                lignes.append([etape, ligne.strip()])
    return lignes


def verifier_mir(lignes):
    def corps(nom):
        return "\n".join(l for f, l in lignes if f == nom)

    for nom in FRONTIERES:
        exiger(["fn " + nom, "definition"] in lignes, "Définition " + nom)
        appel = r" = (?:\w+::)*" + nom + r"(?:::<.*>)?\("
        exiger(not any(re.search(appel, l) for _, l in lignes), "Appel direct " + nom)
    exiger("capturer()" in corps("fn main_thread"), "Capture du BSP")
    exiger(re.search(r"(_\d+) = Option::<Gel<'_>>::None;\s*_\d+ = capturer_avec_gel\(move \1\)",
                     corps("fn capturer")), "Gel absent")
    exiger(re.search(r"(_\d+) = Option::<novaos_vtd_multi::Adresse>::None;.*?titulaire: move \1,",
                     corps("fn capturer_avec_gel::{closure#2}"), re.S), "Titulaire d’alias inconnu")
    exiger("decrire_localise(" in corps("fn capturer_avec_gel::{closure#4}"), "Description DMAR")
    exiger("recenser_sans_stockage(" in corps("fn capturer_avec_gel"), "Branche Live")
    exiger("Option::<&attribution_pci::Emprunt<'_>>::None" in corps("fn recenser_sans_stockage"),
           "Emprunt absent")
    exiger("Vec::<natif::Unite>::new(" in corps("static natif::UNITES"), "Registre initial")
    exiger([f for f, l in lignes if " = natif::Unite {" in l] == ["fn installer"],
           "Construction d’unité")
    exiger(any("sonder_mac" in f and "delegation exclusive absente" in l for f, l in lignes),
           "Veto avant lecture")
    exiger(any(f.endswith("::join") and " = solder_oem(" in l for f, l in lignes),
           "Solde à la sortie du processus")
    exiger("reservation::Recu::annuler_pour(" in corps("fn solder_oem"), "Solde")


def relever_elf(elf):
    with elf.open("rb") as f:
        debut = f.read(20)
    exiger(debut.startswith(b"\x7fELF\x02\x01") and debut[18:] == b"\x3e\x00", "ELF x86_64")
    noms = subprocess.check_output(["llvm-nm", "-C", elf], text=True)
    symboles = [l.split(" ", 2)[2] for l in noms.splitlines()
                if l.endswith((REGISTRE, SOLDE, CAPTURE, PASSE, "::main_thread", " nova_start",
                               *("::" + nom for nom in FRONTIERES)))]
    code = subprocess.check_output(["llvm-objdump", "--demangle", "-d",
                                    "--no-show-raw-insn", elf], text=True)
    references, appels = [], []
    fonction = None
    for ligne in code.splitlines():
        if ligne.endswith(">:"):
            titre = re.match(r"^[0-9a-f]+ <(.+)>:$", ligne)
            if titre:
                fonction = titre[1]
        elif REGISTRE in ligne:
            references.append(fonction)
        elif ligne.endswith((CAPTURE + ">", PASSE + ">", SOLDE + ">")):
            appel = re.search(r"\b(?:callq?|jmpq?)\s+0x[0-9a-f]+ <(.+)>$", ligne)
            if appel:
                appels.append([fonction, appel[1]])
    return dict(sha256=digest(elf), symboles=symboles, references=references, appels=appels)


def verifier_elf(e):
    exiger(sorted(e["symboles"]) == sorted([REGISTRE, SOLDE, CAPTURE, PASSE,
                                             "nova_start", "novaos::main_thread"]), "Symboles")
    exiger(e["references"] and set(e["references"]) == {SOLDE}, "Référence annotée de UNITES")
    for lien in (["novaos::main_thread", CAPTURE], [CAPTURE, PASSE]):
        exiger(lien in e["appels"], "Appel manquant " + lien[1])
    exiger(any(cible == SOLDE for _, cible in e["appels"]), "Aucun appel de solde")


def verifier(a, pieces):
    recu = json.loads((a / "recu.json").read_text())
    exiger(recu["novaOS"] == OS and recu["novaKernel"]["commit"] == KERNEL, "Révisions")
    dependances((a / "live.d").read_text())
    exiger(pieces["mir"] == (a / "mir.sha256").read_text().split()[0], "Empreinte MIR")
    verifier_mir(pieces["lignes"])
    sommes = {nom: sha for sha, nom in (l.split() for l in (a / "passif.sha256").read_text().splitlines())}
    exiger(set(pieces["elf"]) == set(PROFILS), "Profils")
    for profil in PROFILS:
        elf = pieces["elf"][profil]
        exiger(elf["sha256"] == sommes[profil], "Édition ELF")
        verifier_elf(elf)
        print(profil, len(elf["references"]), "références annotées de UNITES sous annuler_pour")
    print("Aucun chemin de peuplement du registre observé dans la sélection Live.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--extraire", type=Path, help="Assemblage vérifié sous OS-build")
    args = cli.parse_args()
    a = args.archive
    trace = a / "constat.json"
    if args.extraire:
        base = args.extraire
        exiger((a / "recu.json").read_bytes() == (base / "components/.novacoreutils.json").read_bytes(),
               "Reçu différent")
        sources(base, a / "live.d")
        p = base.parent / "OS-build/passif"
        faits = dict(mir=digest(p / "live.mir"), lignes=relever_mir(p / "live.mir"),
                     elf={nom: relever_elf(p / nom) for nom in PROFILS})
        verifier(a, faits)
        with trace.open("x") as f:
            json.dump(faits, f, ensure_ascii=False, indent=2)
            f.write("\n")
    else:
        verifier(a, json.loads(trace.read_text()))


if __name__ == "__main__":
    main()
