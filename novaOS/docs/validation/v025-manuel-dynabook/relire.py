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
BASE = "51fab581e40c6cdffcf9416198c7b333f895ad03"
CANDIDAT = "c1c2b6190b391459efe689f83aae67113b122a0b"
HISTORIQUE = "bb64fa49fdff06a3f7a1d02bd925beba7c708068b6f05cea76656a3abcf319f7"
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
    pe = (d/"diagnostic.efi").read_bytes()
    appel = (d/"BOOTX64.EFI").read_bytes()
    exiger(h(pe) == PE and h(appel) == APPEL and appel.count(pe) == 1, "Produit")
    exiger(h((d/"lot3.efi").read_bytes()) == V4["PE"], "Lot 3 modifié")
    tailles = []
    for p in (appel,pe):
        n = struct.unpack_from("<I",p,60)[0]
        exiger(p[n:n+6] == b"PE\0\0\x64\x86" and struct.unpack_from("<H",p,n+92)[0] == 10 and
               struct.unpack_from("<II",p,n+144) == (0,0), "Application sans imports")
        # PE32+, entrée de répertoire 4. Aucune signature intégrée au produit testé.
        exiger(struct.unpack_from("<II",p,n+168) == (0,0), "Certificat inattendu")
        tailles.append(struct.unpack_from("<I",p,n+80)[0])
    option = "dynabook-remise-v1\0".encode("utf-16le")
    exiger(appel.count(option) == 1 and appel.index(option) >= appel.index(pe)+len(pe), "Sélection")
    asm = subprocess.check_output(["llvm-objdump","-d","--no-show-raw-insn",d/"appel.obj"],text=True)
    appels = re.findall(r"callq\s+\*(.*)",asm)
    exiger(all(sum(x.startswith("0x"+n+"(") for x in appels) == 1 for n in ("d0","c8")) and
           not any(x.startswith(("0xe8(","0x100(")) for x in appels) and "$0xe4e1c0" in asm,
           "Appels EFI")
    return dict(position=appel.index(pe),tailles=tailles,certificats=0,appels=appels,
                brut=h((d/"diag.obj").read_bytes()),objet=h((d/"appel.obj").read_bytes()))


def extraire(s):
    avant, milieu = s.split(b"ecran-partage\n")
    ecran, fin = milieu.split(b"fin-ecran\n")
    return avant+fin.split(b"photo=80x25")[0],ecran


def hote(a):
    for nom in ("cas-{}","photo-{}.log","ancien-{}.log"):
        exiger((a/nom.format("arm64")).read_bytes()==(a/nom.format("x86_64")).read_bytes(),"ISA")
    ancien, _ = extraire((a/"ancien-arm64.log").read_bytes())
    suite = (a/"photo-arm64.log").read_bytes()
    nouveau, ecran = extraire(suite)
    exiger(ancien==nouveau and suite.endswith(b"photo=80x25 largeur=79 lignes=22\n") and
           ancien.count(b"retour=ABORTED\n")==136 and ancien.count(b"plan=")==88 and
           ancien.count(b"EBS=0 lancement=0 minuterie=0 ecritures=0 retour=ABORTED")==136,
           "Parcours PE")
    exiger(b"inerte RTPS" not in ancien and b"scenarios=48 " in ancien and
           b"plans=88 " in ancien,"Périmètre")
    retour = "Retour au parent / EFI_ABORTED / Photo 15 s puis retour au firmware."
    vue, traces = (a/"cas-arm64").read_text().split("fin-photo\n")
    exiger(vue=="photo-parent\n"+ecran.decode().replace("\r\n","\n")+retour+"\n","Rendu complet")
    lignes=vue.splitlines()[1:]
    exiger(len(lignes)==23 and max(map(len,lignes))==74 and all(l.isascii() for l in lignes) and
           b"classe NVMe, BME=1" in ecran and b"REFUS : DMA possible" in ecran and
           b"Etat Boot : ressource non etablie" in ecran,"Écran hôte")
    lignes=traces.splitlines()
    exiger(len(lignes)==54 and lignes[-1]=="cas=53","Nombre de cas")
    cas={}
    for l in lignes[:-1]:
        m = re.fullmatch(r"(\w+) polls=(\d+) charge=(\d) enfant=(\d) photo=(\d) petit=(\d) "
                         r"grille=(\d+)x(\d+) ordre=(\w*)",l)
        exiger(m and m[1] not in cas,"Événements")
        polls,charge,appel,photo,court,x,y=map(int,m.groups()[1:-1])
        ordre=m[9]
        exiger(x<80 and y<=25 and ordre.count("L")==charge and ordre.count("S")==appel and
               photo<=appel<=charge<=1 and polls<=1081,"Bornes")
        cas[m[1]]=(polls,charge,appel,photo,court,ordre)
    enfants={k for k,v in cas.items() if v[2]}
    exiger(enfants==set("ACCEPTATION MAJUSCULE MODIF_RETOUR RETOUR_ABSENT PHOTO_ERREUR SORTIE_PHOTO RESULTAT".split())
           and all(cas[k][5]=="CLPS" for k in enfants),"Appels")
    exiger({k for k,v in cas.items() if v[3]}=={"ACCEPTATION","MAJUSCULE","PHOTO_ERREUR"} and
           {k for k,v in cas.items() if v[4]}=={"COURT","ETROIT","MINUSCULE","UNE_COLONNE"},
           "Délais")
    for k in ("ENTREE_INITIALE FILE_DV D_PRECOCE V_PRECOCE REPETE_D REPETE_V REPETE_TARD INVERSE "
              "AMBIGU ANNULER ANNULER_V ERREUR_CLAVIER CLAVIER_ABSENT CLAVIER_PERDU UN_SEUL "
              "SANS_TOUCHE ETROIT COURT SANS_MODE PROMPT").split():
        exiger(not cas[k][1],k)
    exiger(cas["SANS_TOUCHE"][0]==520 and cas["RESIDU"]==(129,1,0,0,0,"CLPU") and
           cas["SECURITE"][5]=="CLU" and cas["CRC"][5]=="C","Refus avant appel")


def serie(s):
    lignes = [l for l in re.sub(r"\x1b\[[0-9;?=]*[A-Za-z]","",s).splitlines() if l]
    support = 'Boot0001 "UEFI QEMU DVD-ROM QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)'
    invitation = [
        "NovaOS / LAB 5 / DYNABOOK / confirmation manuelle",
        "Relacher les touches. Attendre les invitations. Echap annule.",
        "1/2 Appuyer sur D puis relacher (12 s)."
    ]
    suivant = [
        "2/2 Appuyer sur V puis relacher pour un diagnostic (12 s).",
        "NovaOS v0.25 / LAB 5 / DYNABOOK A50-J 2.90 / I219-V13 / dynabook-remise-v1",
        "Produit : discordant  BIOS : discordant", "PCI (non lance) : non examine",
        "REFUS de cible. Hypothese non appliquee.",
        "Garde DMA/IRQ et NVMe, exclusivite BAR et repos MAC/PHY inconnus.",
        "Arret avant tout ExitBootServices. Aucun BSP ni pilote. Retour au parent.",
        "Retour au parent / EFI_ABORTED / Photo 15 s puis retour au firmware.",
        "Fin photo.BdsDxe: failed to start "+support+": Aborted"
    ]
    exiger(lignes == ["BdsDxe: loading "+support, "BdsDxe: starting "+support] +
           invitation + suivant + invitation + ["Expiration / aucun diagnostic",
           "BdsDxe: No bootable option or device was found.",
           "BdsDxe: Press any key to enter the Boot Manager Menu."],"Ordre du retour EFI")


def photos(a,p):
    t1,t2=p["invitations"]
    saisie=p["saisie"]
    exiger([(x[0],x[1]) for x in saisie]==[("d",True),("d",False),("v",True),("v",False)],
           "Une seule séquence")
    d,l,v,r=[x[2] for x in saisie]
    debut,fin,exp=p["photo"],p["retour"],p["expiration"]
    exiger(0<t1<t1+1<=d<l<t2<t2+1<=v<r<debut<fin<exp<=p["secondes"] and
           d-t1<12 and v-t2<12 and 14<=fin-debut<=17 and exp-fin>=12,"Chronologie")
    groupes=p["ecrans"]
    exiger(all(0<=g["debut"]<=g["fin"]<=p["secondes"] and g["nombre"]>=1 for g in groupes) and
           all(g["fin"]<h["debut"] for g,h in zip(groupes,groupes[1:])),"Ordre des captures")
    def correspondant(t):
        (g,)=[x for x in groupes if x["debut"]<=t<=x["fin"]]
        return g
    attente,validation,vue,retour,expiration=map(correspondant,(t1,t2,debut,fin,exp))
    (repli,)=[x for x in groupes if fin<x["debut"]<exp and x["ppm"]==attente["ppm"]]
    for g in (attente,validation,vue,retour,expiration):
        V4["capture"](a,g)
    duree=round(vue["fin"]-vue["debut"],3)
    exiger(len({x["ppm"] for x in (attente,validation,vue,retour,expiration)})==5 and
           14<=duree<=17 and vue["nombre"]>=25 and attente["fin"]>=d and
           validation["fin"]>=v and repli["fin"]-repli["debut"]>10 and
           repli["sha256"]==attente["sha256"],"Stabilité et reprise du parent")
    return vue["nombre"],duree


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--produit",type=Path)
    args=cli.parse_args()
    a=args.archive.resolve()
    precedent=a.parent/"v025-appel-dynabook-1312"
    exiger(h((precedent/"MANIFESTE").read_bytes())==HISTORIQUE,"Manifeste lot 4")
    subprocess.run(["shasum","-a","256","-c","MANIFESTE"],cwd=precedent,
                   stdout=subprocess.DEVNULL,check=True)
    verifier_lot(a)
    hote(a)
    j=json.loads((a/"controle.json").read_text())
    cd=V4["firmware"](j)
    s=(a/"serie.log").read_text()
    serie(s)
    n,duree=photos(a,j["passage"])
    recu=j["support"]
    exiger(recu==json.loads((a/"support.json").read_text()) and recu["appel"]==APPEL and
           recu["enfant"]==PE,"Filiation")
    f=a/"produit.json"
    d=binaire(args.produit) if args.produit else json.loads(f.read_text())
    hashes=sommes(a,"natif.sha256")
    exiger(d["position"]==recu["position"] and d["tailles"]==[recu["taille"],recu["charge"]] and
           d["certificats"]==0 and hashes["BOOTX64.EFI"]==APPEL and hashes["diagnostic.efi"]==PE
           and hashes["lot3.efi"]==V4["PE"] and hashes["diag.obj"]==d["brut"] and
           hashes["appel.obj"]==d["objet"],"Produits")
    for nom in ("ancien-arm64.log","ancien-x86_64.log","photo-arm64.log","photo-x86_64.log",
                "cas-arm64","cas-x86_64"):
        exiger(h((a/nom).read_bytes())==hashes[nom],nom)
    for x,y in (("sur D","sur V"), ("sur V","sur D"), ("discordant","conforme"),
                ("non lance","liste"), ("EFI_ABORTED","EFI_SUCCESS"), ("Fin photo.",""),
                ("REFUS de cible.",""), ("15 s","0 s"), ("Expiration","Relance"),
                ("aucun diagnostic","dynabook-remise-v1")):
        try:
            serie(s.replace(x,y,1))
        except ValueError:
            continue
        raise ValueError("Altération acceptée "+x)
    print("Neuf verrous, PE lot 3 conservé, parent et enfant sans certificat intégré.")
    print("Par ISA, 53 cas parent, 48 sélections et 88 plans comparés, photo 74 x 23 sur 80 x 25.")
    print("Un démarrage, deux entrées parent, D puis V, un seul diagnostic, expiration au repli.")
    print(f"{n} captures identiques sur {duree:.3f} s, dix altérations rejetées.")
    print(f"CD {cd} octets lus, zéro écriture, zéro NIC, bases EFI et originaux intacts, retrait vérifié.")
    if args.produit:
        with f.open("x") as sortie:
            json.dump(d,sortie,sort_keys=True,indent=2)
            sortie.write("\n")


if __name__=="__main__":
    main()
