# SPDX-License-Identifier: MIT
"""Relire le démarrage enregistré sans relancer le firmware ni le lecteur du lot 3."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import zlib

ICI = Path(__file__).resolve().parent
V3 = runpy.run_path(str(ICI.parent/"v025-etat-boot/relire.py"))
V1 = V3["V1"]
exiger, sommes = V1["exiger"], V1["sommes"]
BASE = "f4bcfa3e85e70312e068c354952db1f8f7e91870"
CANDIDAT = "bd283073945812c6855ef64894605235484b580c"
HISTORIQUE = "7430ff806424f7aae7677e3689a1cd4a83d5e218f46fd4022b3e24f280702300"
PE = "a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467"
APPEL = "dcae82488212b6c1a2b2ec24fcd13edb9cea18ea8832071aea8ce1ec970e1d87"
CODE = "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a"
OFF = "8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0"
QEMU = "b333f1df65c746ee63425d1fee34ec5d27bd5ef8478bfe5d354e0f67a4ba221b"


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


def h(data):
    return hashlib.sha256(data).hexdigest()


def binaire(d, precedent):
    pe = (d/"diagnostic.efi").read_bytes()
    appel = (d/"BOOTX64.EFI").read_bytes()
    exiger(h(pe) == PE and h(appel) == APPEL and appel.count(pe) == 1, "Produit")
    ancien = sommes(precedent, "natif.sha256")
    obj = (d/"diag.obj").read_bytes()
    exiger(ancien["diagnostic.efi"] == PE and obj[:2] == b"\x64\x86" and
           "Sun Dec 13 18:31:58 UTC 2026" in (precedent/"espace").read_text() and
           h(obj[:4]+struct.pack("<I",1797186718)+obj[8:]) == ancien["diag.obj"], "COFF")
    for p in (appel,pe):
        n = struct.unpack_from("<I",p,60)[0]
        exiger(p[n:n+6] == b"PE\0\0\x64\x86" and struct.unpack_from("<H",p,n+92)[0] == 10 and
               struct.unpack_from("<II",p,n+144) == (0,0), "Application sans imports")
    option = "dynabook-remise-v1\0".encode("utf-16le")
    exiger(appel.count(option) == 1 and appel.index(option) >= appel.index(pe)+len(pe), "Sélection")
    asm = subprocess.check_output(["llvm-objdump","-d","--no-show-raw-insn",d/"appel.obj"],text=True)
    appels = re.findall(r"callq\s+\*(.*)",asm)
    exiger(appels.count("0xd0(%rbx)") == 1 and appels.count("0xc8(%rbx)") == 1 and
           appels.count("0xf8(%rbx)") == 1 and "$0xe4e1c0" in asm and
           "0xe8(%rbx)" not in appels and "0x100(%rbx)" not in appels, "Appels EFI")
    return dict(position=appel.index(pe), appels=appels, brut=h(obj), objet=h((d/"appel.obj").read_bytes()))


def hote(a):
    s = (a/"cas-arm64").read_bytes()
    exiger(s == (a/"cas-x86_64").read_bytes(), "ISA")
    attendu = {}
    for noms, trace in [
        ("TABLE AUCUN_DELAI",""), ("NORMAL DELAI","ETCLPTSTAT"), ("CONSOLE","E"),
        ("CRC ERREUR_CRC","ETCT"), ("ECHEC_CHARGE IDENTIQUE","ETCLT"), ("SECURITE","ETCLUT"),
        ("PROTOCOLE PARENT SYSTEME TAILLE BASE OPTION LONGUEUR REVISION","ETCLPUT"),
        ("ECHEC_DECHARGE","ETCLPUTT"), ("SORTIE","ETCLPTUT"), ("RESULTAT","ETCLPTST")
    ]:
        attendu.update(dict.fromkeys(noms.split(),trace))
    lignes = s.decode().splitlines()
    exiger(len(lignes) == 22 and lignes.pop() == "cas=21" and
           dict(l.split(" ",1) for l in lignes) == attendu,"Appelant Darwin")


def serie(s):
    lignes = [l for l in re.sub(r"\x1b\[[0-9;?=]*[A-Za-z]","",s).splitlines() if l]
    attendu = [
        "NovaOS / LAB Q35 / prediagnostic prive",
        "Selection : dynabook-remise-v1 / PE integre",
        "NovaOS - DYNABOOK - diagnostic prive avant remise",
        "Produit : discordant", "BIOS : discordant", "PCI (non lance) : non examine",
        "REFUS de cible. Hypothese non appliquee.",
        "Garde DMA/IRQ et NVMe, exclusivite BAR et repos MAC/PHY inconnus.",
        "Aucun ExitBootServices, BSP ou pilote. Retour au firmware.",
        "Retour au laboratoire : EFI_ABORTED",
        "Photo : 15 secondes. Puis retour au firmware."
    ]
    support = 'Boot0001 "UEFI QEMU DVD-ROM QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)'
    exiger(lignes == ["BdsDxe: loading "+support, "BdsDxe: starting "+support] +
           attendu + ["Fin du delai / retour au firmware",
                      "BdsDxe: failed to start "+support+": Aborted"] + attendu,
           "Ordre entrée, retour et relance par le firmware")


def firmware(j):
    v = j["verrou"]
    exiger(v["debut_attente"] <= v["acquisition"] < v["liberation"] and
           j["retrait_sous_verrou"] is True, "Verrou")
    exiger(j["original"] == j["original_final"] == OFF and j["code"] == j["code_final"] == CODE,
           "Originaux")
    p = j["passage"]
    avant, apres = p["avant"], p["apres"]
    exiger(avant["fichier"] == OFF and avant["bases"] == apres["bases"] and apres == j["final"] and
           not avant["exceptions"] and apres["exceptions"] == {"certdb":"04000000","VendorKeysNv":"01"},
           "Copie 5M")
    exiger(set(avant["bases"]) == {"PK","KEK","db","dbx","CustomMode","SecureBootEnable"} and
           all(re.fullmatch("[a-f0-9]{64}",c[k]) for c in avant["bases"].values()
               for k in ("donnees","metadonnees")),"Bases")
    exiger(p["emulateur"] == QEMU and p["sortie"] == 0, "QEMU")
    c = p["commande"]
    exiger(c[1:4] == ["-machine","q35,accel=tcg,smm=on","-global"] and
           c[c.index("-nic")+1] == "none" and c[c.index("-m")+1] == "384" and
           c[c.index("-smp")+1] == "1" and "-nodefaults" in c and c.count("-drive") == 3 and
           c.count("-device") == 2 and "-netdev" not in c and "-smbios" not in c and
           p["classes"] == [1536,768,1537,262,3077], "Topologie")
    blocs = {x["device"]:x["inserted"] for x in p["blocs"]}
    exiger(len(p["blocs"]) == 3 and set(blocs) == {"pflash0","pflash1","temoin"} and
           all(x["drv"] == "raw" and not x["backing_file_depth"] for x in blocs.values()) and
           blocs["pflash0"]["ro"] and blocs["pflash1"]["file"] == "/dev/fdset/95" and
           blocs["temoin"]["ro"] and blocs["temoin"]["file"].endswith("/produit/laboratoire.iso"),
           "Lecteurs")
    cd, = [x["stats"] for x in p["compteurs"] if x.get("device") == "temoin"]
    exiger(cd["rd_bytes"] > 0 and not any(cd[k] for k in (
        "wr_bytes","wr_operations","failed_wr_operations","invalid_wr_operations")), "CD")
    return cd["rd_bytes"]


def capture(a, ligne):
    p = (a/ligne["png"]).read_bytes()
    exiger(h(p) == ligne["sha256"] and p[:8] == b"\x89PNG\r\n\x1a\n","Capture")
    largeur, hauteur = struct.unpack_from(">II",p,16)
    exiger(ligne["dimensions"] == f"{largeur} {hauteur}" == "1280 800" and
           p[37:41] == b"IDAT" and len(p) < 65536,"Dimensions")
    n, = struct.unpack_from(">I",p,33)
    donnees = zlib.decompress(p[41:41+n])
    pas = 3*largeur+1
    exiger(len(donnees) == pas*hauteur and not any(donnees[::pas]),"Pixels")
    rgb = b"".join(donnees[i+1:i+pas] for i in range(0,len(donnees),pas))
    exiger(h(b"P6\n1280 800\n255\n"+rgb) == ligne["ppm"],"Correspondance QMP")


def photos(a,p):
    depart, retour, repli = p["ecrans"][-3:]
    capture(a, depart)
    capture(a, retour)
    duree = depart["fin"] - depart["debut"]
    exiger(depart["nombre"] >= 20 and 13 < duree < 17 and
           depart["fin"] < retour["debut"] == p["fin_serie"] < repli["debut"] and
           repli["fin"] <= p["secondes"] and
           depart["ppm"] == repli["ppm"] != retour["ppm"] and
           depart["sha256"] == repli["sha256"], "Stabilité, retour, repli")
    return depart["nombre"], duree


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--extraire",type=Path)
    args = cli.parse_args()
    a = args.archive.resolve()
    ancien = a.parent/"v025-etat-boot-1312"
    exiger(h((ancien/"MANIFESTE").read_bytes()) == HISTORIQUE,"Manifeste lot 3")
    subprocess.run(["shasum","-a","256","-c","MANIFESTE"],cwd=ancien,
                   stdout=subprocess.DEVNULL,check=True)
    verifier_lot(a)
    hote(a)
    contenu = (a/"serie.log").read_text()
    serie(contenu)
    j = json.loads((a/"controle.json").read_text())
    cd = firmware(j)
    nb,duree = photos(a,j["passage"])
    recu = j["support"]
    exiger(recu == json.loads((a/"support.json").read_text()) and recu["appel"] == APPEL and
           recu["enfant"] == PE, "Lien du CD au PE")
    f = a/"produit.json"
    d = binaire(args.extraire,ancien) if args.extraire else json.loads(f.read_text())
    hashes = sommes(a,"natif.sha256")
    exiger(d["position"] == recu["position"] and hashes["BOOTX64.EFI"] == APPEL and
           hashes["diagnostic.efi"] == PE and hashes["diag.obj"] == d["brut"] and
           hashes["appel.obj"] == d["objet"], "Produits conservés")
    for x,y in (("remise-v1","remise-v2"), ("discordant","conforme"), ("non lance","liste"),
                ("EFI_ABORTED","EFI_SUCCESS"), ("Fin du delai",""), ("BdsDxe: failed",""),
                ("REFUS de cible.",""), ("15 secondes","0 secondes")):
        try:
            serie(contenu.replace(x,y,1))
        except ValueError:
            continue
        raise ValueError("Mutation acceptée "+x)
    exemple = (ancien/"c-arm64").read_text().split("ecran-partage\n")[1].split("fin-ecran")[0]
    lignes = exemple.splitlines()
    exiger(len(lignes) == 23 and max(map(len,lignes)) < 80, "Géométrie de l’exemple conservé")
    print("Neuf verrous, PE exact à l’octet %d, 21 cas par ISA, 8 mutations refusées." % d["position"])
    print("Q35 unique, %d octets lus sur CD, zéro écriture, zéro NIC." % cd)
    print("Deux refus, un retour au firmware confirmé. %d vues identiques sur %.3f s." % (nb,duree))
    print("PK KEK db dbx identiques, originaux intacts, retrait sous verrou.")
    print("Écran de concordance historique, 23 lignes plus 5 de l’appelant avant fin de délai.")
    if args.extraire:
        with f.open("x") as sortie:
            json.dump(d,sortie,sort_keys=True,indent=2)
            sortie.write("\n")


if __name__ == "__main__":
    main()
