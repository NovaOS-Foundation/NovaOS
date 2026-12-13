# SPDX-License-Identifier: MIT
"""Relire séparément l'entrée de test, les artefacts compilés et le témoin historique."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys

ICI = Path(__file__).resolve().parent
PRECEDENT = ICI.parent / "v025-dynabook-remise/relire.py"
V1 = runpy.run_path(str(PRECEDENT))
exiger, sommes = V1["exiger"], V1["sommes"]
BASE = "ad90c1dcdb8c81fc368a80109e41404c6e735b17"
CANDIDAT = "1fd2f7ff8947978a6f874a96f40ee31d580f7e18"
HISTORIQUE = "463e6f9edd92ae71a6db4bd584f93afbcfb9c9f177b210986ab6edb209a95380"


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


def parcours(texte):
    lignes = texte.splitlines()
    V1["relire_hote"]("\n".join(lignes[:49]))
    vus = Counter()
    lectures = classes = 0
    for ligne in lignes[49:]:
        if not ligne.startswith("plan="):
            continue
        m = re.fullmatch(r"plan=([A-Z0-9_]+) chemins=(\d+) commandes=(\d+) classes=(\d+) "
                         r"\1 sm=4 cartes=(\d+) liste=1 localisations=(\d+) lectures=3 "
                         r"allocations=(\d+) rendus=(\d+) EBS=0 lancement=0 minuterie=0 "
                         r"ecritures=0 retour=ABORTED",ligne)
        exiger(m, "Compteurs")
        nom = m[1]
        vus[nom] += 1
        chemins, commandes, mots, cartes, n, allocations, rendus = map(int,m.groups()[1:])
        nc = nm = 0
        if nom in ("COMPLET", "DIRECT", "PORT_RACINE", "RENDU", "SANS_IR"):
            nc = 3
        elif nom in ("PARTAGE", "ACTIFS_NULS", "STOCKAGE_INCONNU", "CLE_APRES"):
            nc, nm = 3, 1
        elif nom in ("PLUSIEURS", "AUTRE_CLASSE"):
            nc, nm = 4, 2
        elif nom in ("VALEUR_COMMANDE", "ERREUR_COMMANDE"):
            nc = vus[nom]
        elif nom in ("VALEUR_CLASSE", "ERREUR_CLASSE"):
            nc, nm = 4, vus[nom]
        exiger((commandes,mots) == (nc,nm) and n == (4 if nc == 4 else 3), "Lectures " + nom)
        exiger(allocations == rendus and 4 <= rendus <= 9 and
               chemins == (n if allocations >= 6 else 0), "Libérations " + nom)
        if nc:
            exiger(cartes == (6 if nom.startswith(("ERREUR_", "VALEUR_")) or
                              nom == "PLUSIEURS" else 7), "Bornes " + nom)
        lectures += nc
        classes += nm
    repetes = {k: v for k,v in vus.items() if v != 1}
    exiger(sum(vus.values()) == 88 and repetes == dict(ALLOCATION=5, RENDU=5,
           ERREUR_COMMANDE=3, VALEUR_COMMANDE=3, ERREUR_CLASSE=2, VALEUR_CLASSE=2), "Cas")
    for nom in ("FILS_I219","PARTAGE","CARTE_CLE","SANS_PARENT","PREFIXE","TRONCATURE","SCOPE_DOUBLE",
                "FILS_I219","CARTE_CONTENU","DRHD_DOUBLE","INSTANCE","DOUBLE_IRQ","CLE_APRES"):
        exiger(vus[nom] == 1, nom)
    exiger(lignes[-1] == "plans=88 EBS=0 reprise=0 lancement=0 minuterie=0 ecritures=0", "Bilan")
    exiger(texte.count("ecran-partage") == texte.count("fin-ecran") == 1, "Écran")
    ecran = texte.split("ecran-partage")[1].split("fin-ecran")[0]
    for mot in ("Chemins PCI : conforme (decodes/localises) 3/3", "I219 : INCLUDE_ALL",
                "BME a 1 / lus 2/3", "I219=0", "classe NVMe, BME=1", "5 pages, plages 1",
                "REFUS : DMA possible, confinement inconnu", "Mandat Boot absent",
                "obtenir l'etat VT-d sous Boot", "Aucun ExitBootServices"):
        exiger(ecran.count(mot) == 1, mot)
    return lectures, classes


def hotes(a):
    for cpu in ("arm64", "x86_64"):
        texte = (a/("c-"+cpu)).read_text()
        bilan = parcours(texte)
        exiger(texte == (a/"c-arm64").read_text(), cpu)
        exiger((a/("accord-"+cpu)).read_text().splitlines() == [
            "archive-seule revision=2 DRHD=4 INCLUDE_ALL=1 RMRR=1 IRQ=2 localisations=0 BME=non-lu I219=inconnue",
            "table-COMPLET 5U explicites=1 residuelles=2 irq=1",
            "table-DIRECT 5U explicites=1 residuelles=2 irq=1",
            "table-PORT_RACINE 5U explicites=2 residuelles=1 irq=1"], "Comparaison 5U")
    for x,y in (("commandes=3","commandes=4"),("classes=1","classes=0"),("rendus=9","rendus=8"),
                ("EBS=0","EBS=1"),("FILS_I219","FILS_X219"),("SANS_PARENT","COMPLET"),("I219=0","I219=1"),
                ("chemins=3","chemins=2"),("cartes=7","cartes=6")):
        try:
            parcours(texte.replace(x,y,1))
        except ValueError:
            continue
        raise ValueError("Mutation acceptée "+x)
    print("Par ISA, 48 cas antérieurs et 88 du plan, Command=%d classes voisines=%d." % bilan)
    print("Neuf mutations refusées. Aucune exécution EFI. Trois comparaisons 5U et une DMAR isolée.")

def natif(d):
    pe = (d/"diagnostic.efi").read_bytes()
    obj = d/"diag.obj"
    debut, = struct.unpack_from("<I",pe,60)
    exiger(pe[:2] == b"MZ" and pe[debut:debut+6] == b"PE\0\0\x64\x86", "PE x86_64")
    h = debut+24
    texte = h+struct.unpack_from("<H",pe,debut+20)[0]
    exiger(pe[texte:texte+6] == b".text\0" and struct.unpack_from("<H",pe,h)[0] == 523 and
           struct.unpack_from("<H",pe,h+68)[0] == 10 and
           struct.unpack_from("<II",pe,h+120) == (0,0), "Application sans imports")
    entree, = struct.unpack_from("<I",pe,h+16)
    taille, base, brut, position = struct.unpack_from("<IIII",pe,texte+8)
    nm = subprocess.check_output(["llvm-nm",obj],text=True)
    t = dict((s,int(x,16)) for x,s in re.findall(r"^([0-9a-f]+) T (\w+)$",nm,re.M))
    exiger(" U " not in nm and entree == base+t["nova_prequalification"],"Entrée")
    rel = subprocess.check_output(["llvm-objdump","-r",obj],text=True)
    offsets = re.findall(r"^([0-9a-f]+)\s+IMAGE_REL_AMD64_REL32\s+nova_preparer$",rel,re.M)
    exiger(len(offsets)==1,"Référence au gestionnaire")
    off = int(offsets[0],16)
    exiger(1 <= off < min(taille,brut)-3 and pe[position+off-1] == 0xe8,"Appel relatif")
    cible = off+4+struct.unpack_from("<i",pe,position+off)[0]
    exiger(cible == t["nova_preparer"] and 0 <= cible < taille,"Destination liée")
    for fragment in ("Chemins PCI", "DRHD/INCLUDE_ALL", "I219=1", "BME a 1 / lus",
                     "carte apres PCI", "obtenir l'etat VT-d sous Boot", "Aucun ExitBootServices"):
        exiger(fragment.encode("utf-16le") in pe,fragment)
    elf = d/"cargo/x86_64-unknown-none/release/novaos"
    debut_bsp = (d/"bsp.mir").read_text().split("\nfn nova_start() -> ! {",1)[1].split("\n}",1)[0]
    exiger("nova_dynabook_refus" in debut_bsp and "main_thread" not in debut_bsp,"BSP")
    for f in (elf,d/"diagnostic.efi",obj):
        exiger(f.stat().st_size>0,str(f))
    return dict(entree=entree,appel=base+off-1,gestionnaire=base+cible,
                pe=hashlib.sha256(pe).hexdigest(),objet=hashlib.sha256(obj.read_bytes()).hexdigest(),
                noyau=hashlib.sha256(elf.read_bytes()).hexdigest())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--extraire",type=Path)
    args = cli.parse_args()
    a = args.archive.resolve()
    precedent = a.parent/"v025-dynabook-remise-1312"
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
        exiger((a/nom).read_text().splitlines()[:49] == (precedent/nom).read_text().splitlines(),
               "Compteurs lot 1")
    hotes(a)
    print("Neuf verrous identiques. Lot 1 relu, BSP 5 cas par ISA, 93 exclusions.")
    print("Historique, 40 + 30 refus, GM107, 48 sélecteurs, Live inchangé.")
    f = a/"constat.json"
    d = natif(args.extraire) if args.extraire else json.loads(f.read_text())
    hashes = sommes(a,"natif.sha256")
    avant = sommes(precedent,"natif.sha256")
    elf = "cargo/x86_64-unknown-none/release/novaos"
    exiger(d["noyau"] == hashes[elf] == avant[elf] and
           d["pe"] == hashes["diagnostic.efi"] != avant["diagnostic.efi"] and
           d["objet"] == hashes["diag.obj"],"Produits")
    exiger(d["gestionnaire"]<d["entree"]<d["appel"],"Position COFF du candidat")
    print("PE x86_64, RVA entrée {entree:#x}, appel {appel:#x} vers {gestionnaire:#x}. ELF identique.".format(**d))
    if args.extraire:
        with f.open("x") as sortie:
            json.dump(d,sortie,sort_keys=True,indent=2)
            sortie.write("\n")


if __name__ == "__main__":
    main()
