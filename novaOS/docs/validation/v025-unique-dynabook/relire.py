# SPDX-License-Identifier: MIT
"""Relire sans démarrer la VM. --produit contrôle les fichiers avant retrait."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess

ICI = Path(__file__).resolve().parent
V4 = runpy.run_path(str(ICI.parent/"v025-appel-dynabook/relire.py"))
exiger, sommes, h = V4["exiger"], V4["sommes"], V4["h"]
V5 = runpy.run_path(str(ICI.parent/"v025-manuel-dynabook/relire.py"))
BASE = "97f3ef62391cccb4bae1ca3dedeb2ec954e7c301"
CANDIDAT = "ed2436978f81c92deff28fd7dbe985f52081e23b"
HISTORIQUE = "69eba4a008c3f15435ceccb85f74e946e9ee02ff2090ca840a62a9853ba70fec"
UNIQUE = "6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b"
PE = "379658b9f3717a77affe74ce3ca8b612e333c9f296e33345373c0e02932a1b6f"
APPEL = "95b6c68db4ad4abba6423e61c84dd83e3a94bcb1091399d3193c2fc32a9bc3cf"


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
    exiger(avant == apres and apres["novaKernel"]["commit"] == V4["V1"]["KERNEL"], "Fournisseurs")
    exiger(len(sommes(a,"verrous")) == 9 and sommes(a,"verrous") == sommes(a,"verrous-final"),
           "Neuf verrous")


def binaire(d):
    pe = (d/"BOOTX64.EFI").read_bytes()
    exiger(h(pe) == UNIQUE and not (d/"diagnostic.efi").exists(), "Application")
    anciens = d/"historique"
    paire = V5["binaire"](anciens)
    exiger(paire["tailles"] == [49152,45056], "Anciens PE")
    for nom in ("BOOTX64.EFI","diagnostic.efi","lot3.efi"):
        exiger((anciens/nom).read_bytes() not in pe, "PE inclus")
    def images(p):
        for i in range(len(p)-63):
            if p[i:i+2] == b"MZ":
                k = i + int.from_bytes(p[i+60:i+64],"little")
                if p[k:k+4] == b"PE\0\0":
                    yield i
    exiger(list(images(pe)) == [0] and
           list(images((anciens/"BOOTX64.EFI").read_bytes())) == [0,paire["position"]],
           "Nombre de PE")
    k = struct.unpack_from("<I",pe,60)[0]
    exiger(pe[k:k+6] == b"PE\0\0\x64\x86" and struct.unpack_from("<H",pe,k+92)[0] == 10 and
           struct.unpack_from("<H",pe,k+24)[0]==523 and not any(pe[k+144:k+152]) and
           not any(pe[k+168:k+176]) and not any(pe[k+240:k+248]),"Type, imports, certificat")
    exiger("dynabook-remise-v1".encode("utf-16le") not in pe, "Ancienne sélection")
    asm = subprocess.check_output(["llvm-objdump","-d","--no-show-raw-insn",d/"unique.obj"],text=True)
    appels = re.findall(r"callq\s+\*(.*)",asm)
    exiger(all(not x.startswith(("0xc8(","0xd0(","0xe8(","0x100(")) for x in appels) and
           "$0xe4e1c0" in asm and "<nova_unique>:" in asm and "nova_appel" not in asm,
           "Appels EFI à déplacement direct ou point d'entrée")
    # Les objets COFF intermédiaires portent une date. Contre-épreuve sur
    # octets en mémoire, sans modifier un seul fichier de l'ancien lot.
    objets = {}
    for nom,t in (("diag.obj",1797189586),("appel.obj",1797189587)):
        brut = (anciens/nom).read_bytes()
        objets[nom] = h(brut[:4]+struct.pack("<I",t)+brut[8:])
    return dict(historiques=objets, taille=struct.unpack_from("<I",pe,k+80)[0], fichier=len(pe), images=1,
                imports=0, certificats=0, sites=len(appels), objet=h((d/"unique.obj").read_bytes()))


def hote(a,precedent):
    V5["hote"](precedent)
    traces = (a/"unique-arm64").read_bytes()
    exiger(traces == (a/"unique-x86_64").read_bytes(), "ISA")
    vue, suite = traces.decode().split("\nphoto-fin\n")
    ecran = vue.splitlines()[1:]
    exiger(len(ecran)==24 and max(map(len,ecran))==74 and "12 pages" in ecran[0] and
           ecran[-1]=="Fin photo." and "Photo 15 s" in ecran[-2],"Écran")
    ancien = (precedent/"cas-arm64").read_text().split("fin-photo\n")[0].splitlines()[1:]
    exiger(ancien[1:12] == ecran[1:12] and ancien[14:21] == ecran[14:21] and
           ecran[12:14] == ["Pages PE/Boot/Runtime 12/14/0",
                           "Minimum Boot/Runtime/ACPI 15 pages, plages 1"],"Constats")
    lignes = suite.splitlines()
    exiger(len(lignes)==51 and lignes[-1]=="essais=50 EBS=0 lancement=0 minuterie=0 ecritures=0",
           "Nombre ou effets")
    cas = {}
    for ligne in lignes[:-1]:
        m = re.fullmatch(r"cas=(\w+) image=(\d) cartesPE=(\d) SMBIOS=(\d) PCI=(\d) cmd=(\d) "
                         r"classes=(\d) photo=(\d) largeur=(\d+)",ligne)
        exiger(m and int(m[9]) <= 79, "Structure")
        cas.setdefault(m[1],[]).append(tuple(map(int,m.groups()[1:-1])))
    exiger(len(cas)==49 and len(cas["NORMAL"])==2 and
           cas["PRESENT"]==cas["SANS_OPTIONS"]==[(2,6,4,3,3,1,1)],"Parcours complet")
    for nom in "ATTENDRE ANNULER RESIDU REPETITION TROISIEME PETIT".split():
        exiger(cas[nom]==[(0,)*7],nom)
    for nom in ("DERNIERE LACUNE DOUBLE TYPE RP RUNTIME CLE CHANGEMENT LIBERER ALLOUER "
                "BASE_LI TAILLE_LI CODE_LI DONNEES_LI ENTREE_PE TAILLE_PE SIGNATURE_PE").split():
        exiger(cas[nom][0][0]==1 and cas[nom][0][2:]==(0,0,0,0,1),nom)
    for nom in "SUBSTITUTION_LI RETOUR_FIN RETOUR_LI RETOUR_CARTE_PE RETOUR_CLE".split():
        exiger(cas[nom][0][0]==2 and cas[nom][0][2:]==(4,3,3,1,1),nom)
    for nom in "PRODUIT_MSI BIOS_DIFFERENT SANS_BIOS INDEX".split():
        exiger(cas[nom][0][3:]==(0,0,0,1),nom)
    for i,nom in enumerate(("ID_ECHEC","CLASSE_ECHEC","ENTETE_ECHEC"),1):
        exiger(cas[nom][0][3:]==(i,0,0,1),nom)


def serie(s):
    lignes = [l for l in re.sub(r"\x1b\[[0-9;?=]*[A-Za-z]","",s).splitlines() if l]
    support = 'Boot0001 "UEFI QEMU DVD-ROM QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)'
    invitation = [
        "NovaOS / LAB 6 / DYNABOOK / confirmation manuelle",
        "Relacher les touches. Attendre les invitations. Echap annule.",
        "1/2 Appuyer sur D puis relacher (12 s)."
    ]
    suivant = [
        "2/2 Appuyer sur V puis relacher pour un diagnostic (12 s).",
        "NovaOS v0.25 / LAB 6 / DYNABOOK A50-J 2.90 / I219-V13 / PE unique 12 pages",
        "Produit : discordant  BIOS : discordant", "PCI (non lance) : non examine",
        "REFUS de cible. Hypothese non appliquee.",
        "Garde DMA/IRQ et NVMe, exclusivite BAR et repos MAC/PHY inconnus.",
        "Arret avant tout ExitBootServices. Aucun BSP ni pilote. Aucune reprise.",
        "Photo 15 s puis retour au firmware / EFI_ABORTED.",
        "Fin photo.BdsDxe: failed to start "+support+": Aborted"
    ]
    exiger(lignes == ["BdsDxe: loading "+support, "BdsDxe: starting "+support] +
           invitation + suivant + invitation + ["Expiration / aucun diagnostic",
           "BdsDxe: No bootable option or device was found.",
           "BdsDxe: Press any key to enter the Boot Manager Menu."],"Ordre du retour EFI")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--produit",type=Path)
    args=cli.parse_args()
    a=args.archive.resolve()
    precedent=a.parent/"v025-manuel-dynabook-1312"
    exiger(h((precedent/"MANIFESTE").read_bytes())==HISTORIQUE,"Manifeste lot 5")
    subprocess.run(["shasum","-a","256","-c","MANIFESTE"],cwd=precedent,
                   stdout=subprocess.DEVNULL,check=True)
    verifier_lot(a)
    hote(a,precedent)
    j=json.loads((a/"controle.json").read_text())
    cd=V4["firmware"](j)
    s=(a/"serie.log").read_text()
    serie(s)
    n,duree=V5["photos"](a,j["passage"])
    recu=j["support"]
    exiger(recu==json.loads((a/"support.json").read_text()) and recu["unique"]==UNIQUE and
           set(recu)=={"unique","taille","esp","iso"},"Filiation")
    f=a/"produit.json"
    d=binaire(args.produit) if args.produit else json.loads(f.read_text())
    hashes=sommes(a,"natif.sha256")
    exiger(d["taille"]==recu["taille"]==49152 and d["fichier"]==37888 and d["images"]==1 and
           d["imports"]==d["certificats"]==0 and hashes["BOOTX64.EFI"]==UNIQUE and
           hashes["unique.obj"]==d["objet"],"Produit autonome")
    for nom in ("unique-arm64","unique-x86_64"):
        exiger(h((a/nom).read_bytes())==hashes[nom],nom)
    for nom,valeur in sommes(precedent,"natif.sha256").items():
        if nom in ("diag.obj","appel.obj"):
            exiger(d["historiques"][nom]==valeur,nom)
        elif "historique/"+nom in hashes:
            exiger(hashes["historique/"+nom]==valeur,nom)
    exiger(hashes["historique/BOOTX64.EFI"]==APPEL and hashes["historique/diagnostic.efi"]==PE and
           hashes["historique/lot3.efi"]==V4["PE"],"Anciens PE")
    for x,y in (("sur D","sur V"), ("sur V","sur D"), ("discordant","conforme"),
                ("non lance","liste"), ("EFI_ABORTED","EFI_SUCCESS"), ("Fin photo.",""),
                ("REFUS de cible.",""), ("15 s","0 s"), ("Expiration","Relance"),
                ("aucun diagnostic","dynabook-remise-v1")):
        try:
            serie(s.replace(x,y,1))
        except ValueError:
            continue
        raise ValueError("Altération acceptée "+x)
    print("Neuf verrous, trois PE historiques conservés. Une application sans imports ni certificat intégré.")
    print("Par ISA, 50 cas autonomes et 53 + 48 + 88 cas historiques. Écran 74 x 24 sur 80 x 25.")
    print("Un démarrage, deux entrées autonomes, D puis V, un seul diagnostic, expiration au repli.")
    print(f"{n} captures identiques sur {duree:.3f} s, dix altérations rejetées.")
    print(f"CD {cd} octets lus, zéro écriture, zéro NIC, bases EFI et originaux intacts, retrait vérifié.")
    if args.produit:
        with f.open("x") as sortie:
            json.dump(d,sortie,sort_keys=True,indent=2)
            sortie.write("\n")


if __name__=="__main__":
    main()
