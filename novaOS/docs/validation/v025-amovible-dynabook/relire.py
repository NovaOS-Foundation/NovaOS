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
from copy import deepcopy

ICI = Path(__file__).resolve().parent
V4 = runpy.run_path(str(ICI.parent/"v025-appel-dynabook/relire.py"))
exiger, sommes, h = V4["exiger"], V4["sommes"], V4["h"]
V5 = runpy.run_path(str(ICI.parent/"v025-manuel-dynabook/relire.py"))
V6 = runpy.run_path(str(ICI.parent/"v025-unique-dynabook/relire.py"))
BASE = "66e4e69a53bcce70437810c34970455e04bb7b3e"
SUPPORT = "057410c7a4d745eaa2833ae609fb823a863dec7c"
CANDIDAT = "35d326b5ca259282ccd1448fbe71ad4437fe5bff"
HISTORIQUE = "f25fbf33076db15c7cfcd4ec1daad8629c1d420e61388a6e83bde4eaa1af0056"
UNIQUE = "6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b"
DISQUE = "67150890450aeee2f323102f11b120b69d5ae8ff042437eb98d912bfccc7253f"


def verifier_lot(a):
    avant, disque, apres = (json.loads((a/n).read_text()) for n in
                              ("recu.json","recu-disque.json","recu-final.json"))
    for lot, rev in ((avant, BASE), (disque, SUPPORT), (apres, CANDIDAT)):
        exiger(lot.pop("novaOS") == rev and len(lot) == 9, "Révision de l'assemblage")
        for f in lot.values():
            if "history" in f:
                commit = bytes.fromhex(f.pop("history")["commit"])
                objet = b"commit " + str(len(commit)).encode() + b"\0" + commit
                exiger(hashlib.sha1(objet).hexdigest() == rev, "Attache historique")
            if "novaOS" in f:
                exiger(f.pop("novaOS") == rev, "Attache intégrateur")
    exiger(avant == disque == apres and apres["novaKernel"]["commit"] == V4["V1"]["KERNEL"], "Fournisseurs")
    exiger(len(sommes(a,"verrous")) == 9 and sommes(a,"verrous") == sommes(a,"verrous-final"),
           "Neuf verrous")


def historique(a, ancien):
    exiger(h((ancien/"MANIFESTE").read_bytes())==HISTORIQUE,"Manifeste du lot 6")
    subprocess.run(["shasum","-a","256","-c","MANIFESTE"],cwd=ancien,
                   stdout=subprocess.DEVNULL,check=True)
    V6["verifier_lot"](ancien)
    exiger(sommes(a,"verrous")==sommes(ancien,"verrous-final"),"Fournisseurs précédents")
    hashes = sommes(a,"natif.sha256")
    avant = sommes(ancien,"natif.sha256")
    for nom in ("BOOTX64.EFI","unique-arm64","unique-x86_64"):
        exiger(hashes[nom]==avant[nom],nom)
    exiger(hashes["BOOTX64.EFI"]==UNIQUE,"Autre PE")
    produit = json.loads((ancien/"produit.json").read_text())
    exiger(produit["taille"]==49152 and produit["fichier"]==37888 and produit["images"]==1 and
           produit["imports"]==produit["certificats"]==0,"Édition antérieure")


def politique(j):
    v = j["verrou"]
    exiger(v["debut_attente"] <= v["acquisition"] < v["liberation"] and
           j["retrait_sous_verrou"] is True, "Verrou")
    exiger(j["original"] == j["original_final"] == V4["OFF"] and
           j["code"] == j["code_final"] == V4["CODE"], "Originaux")
    p = j["passage"]
    avant, apres = p["avant"], p["apres"]
    exiger(avant["fichier"] == V4["OFF"] and avant["bases"] == apres["bases"] and apres == j["final"]
           and not avant["exceptions"] and apres["exceptions"] == {"certdb":"04000000","VendorKeysNv":"01"},
           "Copie 5M")
    exiger(set(avant["bases"]) == {"PK","KEK","db","dbx","CustomMode","SecureBootEnable"} and
           all(re.fullmatch("[a-f0-9]{64}",c[k]) for c in avant["bases"].values()
               for k in ("donnees","metadonnees")),"Bases")
    exiger(p["emulateur"] == V4["QEMU"] and p["sortie"] == 0, "QEMU")
    return p


def donnees(recu, j, texte):
    exiger(recu==j["support"]==j["apres_disque"] and
           recu["unique"]==UNIQUE and recu["disque"]==DISQUE and
           (recu["taille"],recu["charge"],recu["octets"])==(37888,49152,71303168) and
           recu["notices"]=="cb3cccc75709db3704a1e401a96c4243d142d3afb77b220f4faad2703df156a3",
           "Empreintes du disque")
    refus = ["Capacité","MBR protecteur"] + ["En-tête GPT"]*2 + ["CRC GPT"]*2 + \
            ["Miroir ou autre partition"]*2 + ["BPB FAT32","FSInfo","Miroirs FAT","Chaîne FAT",
            "Chaîne orpheline","Autre entrée","Entrée FAT","Filiation","Affectation FAT"] + \
            ["EFI/BOOT/BOOTX64.EFI"]*2 + ["LICENCES.TXT"] + ["Espace libre"]*4 + \
            ["Sortie occupée"]*4 + ["Sélection incompatible","Sortie privée","Fichier ambigu"]
    lignes = [f"disque {DISQUE} ESP {recu['esp']}",f"EFI/BOOT/BOOTX64.EFI 37888 {UNIQUE}",
              f"LICENCES.TXT 278433 {recu['notices']}"] + ["refus "+m for m in refus]
    exiger(texte.splitlines()==lignes+["copies 24 sorties 7 original intact"],"Résultats hôte")


def modele(p):
    cmd = p["commande"]
    # Forme fermée. Épingler aussi les trois descriptions de fichiers,
    # les numéros attribués par le processus hôte restent locaux.
    exiger(len(cmd)>1 and cmd[0].endswith("/qemu-system-x86_64"),"Exécutable")
    attendu = ["-machine","q35,accel=tcg,smm=on,sata=off",
               "-global","driver=cfi.pflash01,property=secure,value=on","-cpu","max,-x2apic",
               "-smp","1","-m","384","-nodefaults","-nic","none","-display","none",
               "-monitor","none","-serial","file:serie.log","-no-reboot","-qmp","stdio",
               "-drive",r"if=pflash,unit=0,format=raw,readonly=on,file=/[^,]+",
               "-add-fd",r"fd=(\d+),set=95,opaque=banque-privee",
               "-add-fd",r"fd=(\d+),set=95,opaque=lecture-banque",
               "-drive","if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
               "-device","VGA,addr=02.0","-add-fd",r"fd=(\d+),set=96,opaque=disque-prive",
               "-drive","if=none,id=temoin,format=raw,readonly=on,file.driver=file,"
               "file.filename=/dev/fdset/96,file.locking=off",
               "-device","qemu-xhci,id=xhci,addr=05.0",
               "-device","usb-storage,id=amovible,drive=temoin,bus=xhci.0,port=1,bootindex=1,removable=on"]
    exiger(len(cmd)==len(attendu)+1,"Nombre d'arguments")
    fds = set()
    for arg,modele in zip(cmd[1:],attendu):
        if modele.startswith(("fd=","if=pflash,unit=0,")):
            m = re.fullmatch(modele,arg)
            exiger(m,"Firmware ou fichier")
            if m.groups():
                fds.add(int(m[1]))
        else:
            exiger(arg==modele,"Sélection QEMU")
    exiger(len(fds)==3 and min(fds)>2,"Descripteurs")
    exiger(p["classes"]==[1536,768,3075,1537,3077] and
           re.fullmatch(r"Device 0\.1, Port 1, Speed 5000 Mb/s, Product QEMU USB MSD, ID: amovible",
                        p["usb"].strip()),"Contrôleur et unité USB")
    temoin, = [x for x in p["blocs"] if x.get("device")=="temoin"]
    exiger(temoin["removable"] and not temoin["tray_open"] and temoin["io-status"]=="ok"
           and temoin["qdev"].startswith("/machine/peripheral/amovible/"),"Support amovible")
    blocs = {x["device"]:x["inserted"] for x in p["blocs"]}
    exiger(len(p["blocs"]) == 3 and set(blocs)=={"pflash0","pflash1","temoin"} and
           all(x["drv"]=="raw" and not x["backing_file_depth"] for x in blocs.values()) and
           blocs["pflash0"]["ro"] and blocs["pflash1"]["file"]=="/dev/fdset/95" and
           blocs["temoin"]["ro"] and blocs["temoin"]["file"]=="/dev/fdset/96" and
           blocs["temoin"]["image"]["virtual-size"]==71303168,"Lecteurs")
    stats, = [x["stats"] for x in p["compteurs"] if x.get("device")=="temoin"]
    exiger(stats["rd_bytes"]>0 and stats["rd_operations"]>0 and not any(stats[k] for k in (
           "wr_bytes","wr_operations","failed_wr_operations","invalid_wr_operations",
           "failed_rd_operations","invalid_rd_operations","flush_operations","unmap_operations",
           "failed_flush_operations","invalid_flush_operations","zone_append_operations")),"Compteurs du disque")
    return stats["rd_bytes"],stats["rd_operations"]


def serie(s):
    lignes = [l for l in re.sub(r"\x1b\[[0-9;?=]*[A-Za-z]","",s).splitlines() if l]
    support = 'Boot0001 "UEFI QEMU QEMU USB HARDDRIVE 1-0000:00:05.0-1" from PciRoot(0x0)/Pci(0x5,0x0)/USB(0x0,0x0)'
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


def valider(a,j,texte,recu,essais):
    p = politique(j)
    octets, operations = modele(p)
    donnees(recu,j,essais)
    serie(texte)
    n,duree = V5["photos"](a,p)
    return octets, operations, n,duree


def negatif(a,j,s,recu,essais):
    cas = []
    for x,y in (("USB HARDDRIVE","DVD-ROM"),("USB(0x0","Sata(0x0"),("sur D","sur V"),
                ("non lance","liste"),("EFI_ABORTED","EFI_SUCCESS"),("Fin photo.",""),
                ("Expiration","Relance")):
        cas.append((j,s.replace(x,y,1)))
    for champ in ("disque","unique","ro","removable","usb","wr_bytes","nic","V","dbx"):
        essai = deepcopy(j)
        p = essai["passage"]
        if champ in ("disque","unique"):
            essai["apres_disque"][champ]="0"*64
        elif champ in ("ro","removable"):
            support, = [x for x in p["blocs"] if x["device"]=="temoin"]
            if champ=="ro":
                support["inserted"]["ro"]=False
            else:
                support["removable"]=False
        elif champ=="usb":
            p["usb"]=""
        elif champ=="wr_bytes":
            stats, = [x["stats"] for x in p["compteurs"] if x.get("device")=="temoin"]
            stats[champ]=1
        elif champ=="nic":
            p["classes"].append(512)
        elif champ=="V":
            p["saisie"][2][0]="d"
        else:
            p["apres"]["bases"]["dbx"]["donnees"]="f"*64
        cas.append((essai,s))
    for essai,texte in cas:
        try:
            valider(a,essai,texte,recu,essais)
        except ValueError:
            continue
        raise RuntimeError("Mutation ignorée")
    return len(cas)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--produit",type=Path)
    args=cli.parse_args()
    a=args.archive.resolve()
    ancien=a.parent/"v025-unique-dynabook-1312"
    verifier_lot(a)
    historique(a,ancien)
    exiger("No module named 'tomllib'" in (a/"import-initial").read_text(),"Premier échec")
    exiger((a/"essai-arm64").read_bytes()==(a/"essai-x86_64").read_bytes(),"ISA")
    essais=(a/"essai-arm64").read_text()
    recu=json.loads((a/"support.json").read_text())
    j=json.loads((a/"controle.json").read_text())
    s=(a/"serie.log").read_text()
    octets,operations,n,duree=valider(a,j,s,recu,essais)
    # Le dernier écran de retour contient la désignation du périphérique par OVMF.
    for i in (4,5,6,10):
        exiger((a/f"vue-{i}.png").read_bytes()==(ancien/f"vue-{i}.png").read_bytes(),"Rendu historique")
    exiger((a/"vue-7.png").read_bytes()!=(ancien/"vue-7.png").read_bytes(),"Retour USB")
    if args.produit:
        d=args.produit
        lecteur = runpy.run_path(str(ICI.parents[2]/"boot/dynabook-remise/lire_amovible.py"))
        disque = (d/"amovible.raw").read_bytes()
        fichiers = lecteur["extraire"](disque)
        exiger(h(disque)==DISQUE and fichiers[lecteur["EFI"]]==(d/"BOOTX64.EFI").read_bytes()
               and h(disque[1<<20:34<<20])==recu["esp"],"Disque final")
        exiger(V6["binaire"](d)["images"]==1,"Édition")
    mutations=negatif(a,j,s,recu,essais)
    print("Neuf verrous identiques. PE reconstruit et réextrait, 37 888 octets, une seule ESP.")
    print("Darwin ARM64 et Rosetta, 24 copies et 7 sorties refusées par ISA.")
    print("Q35 xHCI USB amovible sans NIC ni CD, un démarrage et un diagnostic après D puis V.")
    print(f"{operations} lectures, {octets} octets. Zéro écriture. Disque inchangé.")
    print(f"{n} captures identiques sur {duree:.3f} s, retour OVMF et expiration sans relance.")
    print(f"Copie retirée, bases et originaux intacts. {mutations} mutations de traces rejetées.")


if __name__=="__main__":
    main()
