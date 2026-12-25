# SPDX-License-Identifier: MIT
"""Relire séparément l'entrée de test, les artefacts compilés et le témoin historique."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

ICI = Path(__file__).resolve().parent
PRECEDENT = ICI.parent / "v025-plan-dynabook/relire.py"
V2 = runpy.run_path(str(PRECEDENT))
V1 = V2["V1"]
exiger, sommes = V1["exiger"], V1["sommes"]
BASE = "802d2a81a593e70e3054898a6242cbf3dbbfe80e"
CANDIDAT = "b8e395454fe55e5caf5f2b61e24ba9968452d173"
HISTORIQUE = "30f21d7b021c8cf22328b95ce2095f2f681d613755445019a1dcaa1291975942"


def verifier_lot(a):
    avant, apres = (json.loads((a / n).read_text()) for n in ("recu.json", "recu-final.json"))
    for lot, rev in ((avant, BASE), (apres, CANDIDAT)):
        exiger(lot.pop("novaOS") == rev and len(lot) == 9, "Révision de l'assemblage")
        for f in lot.values():
            if "history" in f:
                commit = bytes.fromhex(f.pop("history")["commit"])
                objet = b"commit " + str(len(commit)).encode() + b"\0" + commit
                exiger(hashlib.sha1(objet).hexdigest() == rev, "Attache historique")
            if "novaOS" in f:
                exiger(f.pop("novaOS") == rev, "Attache intégrateur")
    exiger(avant == apres and apres["novaKernel"]["commit"] == V1["KERNEL"], "Fournisseurs")
    exiger(len(sommes(a,"verrous")) == 9 and sommes(a,"verrous") == sommes(a,"verrous-final"),
           "Neuf verrous")


def verifier_traces(texte):
    """Les traces énumèrent les consultations de l'objet inerte. Jamais de MMIO."""
    simple = "AABCDEEDCBA"
    complet = "AABCDEFGHIIHGFEDCBA"
    deux = complet + complet.lower()
    traces = {}
    retenus = set()

    def cas(noms, chemin="", numero=0, valide=False):
        for nom in noms.split():
            traces[nom, numero] = chemin
            if valide:
                retenus.add(nom)

    cas("SANS_SERVICE PAGE_MANQUANTE PAGE_RAM PAGE_RP SANS_UC SANS_TITRE MAUVAISE_BASE "
        "MAUVAIS_SEGMENT MEME_PAGE TITRE_COURT MAUVAIS_TYPE MAUVAIS_MODE SANS_VER EPOQUE "
        "AUTRE_BOOT FAUSSE_CLE ANCIEN FONCTION_ABSENTE SANS_ACCORD")
    for noms, trace in (("RTPS_SEUL TRADUCTION REMAPPAGE", simple), ("SANS_PMR", "AABCDDCBA"),
                        ("PMR_BASSE", "AABCDEFGGFEDCBA"), ("PMR_HAUTE", "AABCDEHIIHEDCBA"),
                        ("PE_SEUL", complet)):
        cas(noms, trace + trace.lower(), valide=True)
    cas("PAS_INCONNU LIMITE_HORS_LARGEUR PAS_MAUVAIS DESACTIVE", complet)
    cas("CAP_ABSENT STATUT IR_SANS_CAP PERTE REFERENCE_REMPLACEE", "AABCD")
    cas("SANS_ETENDUE EPM_SEUL", "AABCDE")
    cas("VER_INVALIDE VER_INSTABLE", "AA")
    cas("RETOUR_EGAL", "AABC")
    cas("CARTE_PERDUE CARTE_MEME_CLE AVANT_DECISION APRES_DECISION", simple + simple.lower())
    cas("GENERATION_CHANGE", simple + "a")
    cas("DOUBLE_APPEL", "A")
    cas("CASCADE", simple + "aab")
    for i in range(1, len(deux)+1):
        cas("PARTIEL", deux[:i], i)
    for i in range(9):
        cas("VARIATION", complet[:19-i if i else 2], i)
    exiger(len(traces) == 94 and len(retenus) == 7, "Table de contrôle")
    lignes = texte.splitlines()
    exiger(lignes.pop() == "inertes=94 EBS=0 lancement=0 minuterie=0 ecritures=0", "Bilan")
    exiger(lignes.count("exemple-boot") == lignes.count("fin-exemple") == 1, "Exemple")
    a, b = lignes.index("exemple-boot"), lignes.index("fin-exemple")
    exiger(a > 0 and b > a and lignes[a-1].startswith("etat=RTPS_SEUL "), "Origine")
    ecran = "\n".join(lignes[a+1:b])
    for fragment in ("classe NVMe, BME=1", "DRHD pages MMIO UC possibles 2 absentes 0 type 0 acces 0 conflits 0",
                     "instantane sans mandat", "RTPS/TES/IRES 2/0/0 PMR actives/PE/minimum 0/0/0",
                     "Maintien a verifier 0 traductions a preparer 2 IRQ a preparer 2",
                     "Mandat Boot absent", "Aucun ExitBootServices", "Garde DMA/IRQ et NVMe"):
        exiger(ecran.count(fragment) == 1, fragment)
    del lignes[a:b+1]
    exiger(len(lignes) == 2*len(traces), "Nombre de scénarios")
    total = 0
    for plan, etat in zip(lignes[::2], lignes[1::2]):
        m = re.fullmatch(r"etat=([A-Z_]+) rang=(\d+) demandes=(\d+) valide=([01]) trace=([A-Ia-i]*)", etat)
        exiger(m, "Trace")
        nom = m[1]
        trace = traces.pop((nom, int(m[2])), None)
        exiger(trace == m[5] and int(m[3]) == len(trace), "Ordre ou compte "+nom)
        exiger(int(m[4]) == (nom in retenus), "Observation "+nom)
        total += len(trace)
        cartes = 8 if nom in retenus or nom in ("CARTE_PERDUE", "CARTE_MEME_CLE",
                                                  "AVANT_DECISION", "APRES_DECISION") else 7
        exiger(plan == f"plan={nom} chemins=3 commandes=3 classes=1 {nom} sm=4 cartes={cartes} "
                       "liste=1 localisations=3 lectures=3 allocations=9 rendus=9 EBS=0 "
                       "lancement=0 minuterie=0 ecritures=0 retour=ABORTED", "Service "+nom)
    exiger(not traces, "Cas manquant")
    return total


def hotes(a):
    for cpu in ("arm64", "x86_64"):
        base = (a/("c-"+cpu)).read_text()
        V2["parcours"](base)
        tout = (a/("etat-"+cpu)).read_text()
        exiger(base == (a/"c-arm64").read_text() and tout == (a/"etat-arm64").read_text()
               and tout.startswith(base), cpu)
        reste = tout[len(base):]
        total = verifier_traces(reste)
    for x, y in (("trace=AABCDEEDCBA", "trace=AABCEDCBA"), ("valide=0", "valide=1"),
                 ("valide=1", "valide=0"), ("EBS=0", "EBS=1"), ("rendus=9", "rendus=8"),
                 ("cartes=8", "cartes=7"), ("rang=38", "rang=37"), ("trace=AA", "trace=aA"),
                 ("RTPS/TES/IRES 2/0/0", "RTPS/TES/IRES 2/2/0"), ("BME=1", "BME=0"),
                 ("etat=APRES_DECISION", "etat=AVANT_DECISION"), ("demandes=0", "demandes=1")):
        try:
            verifier_traces(reste.replace(x, y, 1))
        except ValueError:
            continue
        raise ValueError("Mutation acceptée "+x)
    print(f"Par ISA, 48 + 88 cas conservés, 94 contrôles, {total} consultations inertes.")
    print("7 observations sans mandat, 87 écartées. 12 mutations refusées. Aucune exécution EFI.")


def natif(d):
    constat = V2["natif"](d)
    pe = (d/"diagnostic.efi").read_bytes()
    for texte in ("DRHD pages MMIO UC possibles", "aucun canal du detenteur"):
        exiger(texte.encode("utf-16le") in pe, texte)
    obj = d/"lecteur.obj"
    noms = subprocess.check_output(["llvm-nm", obj], text=True)
    diag = subprocess.check_output(["llvm-nm", d/"diag.obj"], text=True)
    attendus = {"nova_observer_boot", "nova_consommable"}
    exiger(set(re.findall(r" T (\w+)$", noms, re.M)) == attendus and " U " not in noms, "Objet isolé")
    exiger(all(nom not in diag for nom in attendus | {"service_hote"}), "Séparation")
    constat["lecteur"] = hashlib.sha256(obj.read_bytes()).hexdigest()
    return constat


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--extraire",type=Path)
    args = cli.parse_args()
    a = args.archive.resolve()
    precedent = a.parent/"v025-plan-dynabook-1312"
    exiger(hashlib.sha256((precedent/"MANIFESTE").read_bytes()).hexdigest()==HISTORIQUE,
           "Manifeste historique")
    subprocess.run(["shasum","-a","256","-c","MANIFESTE"],cwd=precedent,
                   stdout=subprocess.DEVNULL,check=True)
    trace = subprocess.check_output([sys.executable,"-B",PRECEDENT,precedent])
    exiger(trace == (precedent/"bilan-arm64").read_bytes(),"Relecture antérieure")
    verifier_lot(a)
    for nom in ("rust-arm64","rust-x86_64","exclusions","noyau.sha256"):
        exiger((a/nom).read_bytes() == (precedent/nom).read_bytes(),nom)
    for cpu in ("arm64","x86_64"):
        nom = "c-"+cpu
        exiger((a/nom).read_text().splitlines()[:49] == (precedent/nom).read_text().splitlines()[:49],
               "Compteurs lot 1")
    hotes(a)
    print("Neuf verrous identiques. Lots 1 et 2 relus, BSP 5 cas par ISA, 93 exclusions.")
    print("Historique, 40 + 30 refus, GM107, 48 sélecteurs, Live inchangé.")
    f = a/"constat.json"
    d = natif(args.extraire) if args.extraire else json.loads(f.read_text())
    hashes = sommes(a,"natif.sha256")
    avant = sommes(precedent,"natif.sha256")
    elf = "cargo/x86_64-unknown-none/release/novaos"
    exiger(d["noyau"] == hashes[elf] == avant[elf] and
           d["pe"] == hashes["diagnostic.efi"] != avant["diagnostic.efi"] and
           d["objet"] == hashes["diag.obj"] and d["lecteur"] == hashes["lecteur.obj"],"Produits")
    exiger(d["gestionnaire"]<d["entree"]<d["appel"],"Position COFF du candidat")
    print("PE x86_64, RVA entrée {entree:#x}, appel {appel:#x} vers {gestionnaire:#x}. ELF identique.".format(**d))
    if args.extraire:
        with f.open("x") as sortie:
            json.dump(d,sortie,sort_keys=True,indent=2)
            sortie.write("\n")


if __name__ == "__main__":
    main()
