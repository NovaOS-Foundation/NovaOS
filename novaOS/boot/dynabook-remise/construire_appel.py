#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Construit le seul appelant de laboratoire et vérifie son enfant embarqué."""
from pathlib import Path
import os
import struct
import subprocess as sp
import sys
import zlib
from qualifier import ICI, empreinte, entetes, faire, programme, verifier

# diagnostic.efi mesuré à 83af3a0ae5d59b2e98c3a43ff72f5b78662d5c70.
PIN = "a09faa2978c1712d38d07c4525c9cd57ecdfcd8d7130efaf176704b03d111467"


def taille(pe):
    debut, = struct.unpack_from("<I",pe,60)
    entete = debut+24
    verifier(pe[:2] == b"MZ" and pe[debut:debut+6] == b"PE\0\0\x64\x86" and
             struct.unpack_from("<H",pe,entete)[0] == 523 and
             struct.unpack_from("<H",pe,entete+68)[0] == 10 and
             struct.unpack_from("<II",pe,entete+120) == (0,0), "Application EFI x64 sans imports")
    n, = struct.unpack_from("<I",pe,entete+56)
    verifier(n and n % 4096 == 0, "SizeOfImage")
    return n


PHOTO = "379658b9f3717a77affe74ce3ca8b612e333c9f296e33345373c0e02932a1b6f"


def incorporer(chemin, dst):
    import hashlib
    pe = chemin.read_bytes()
    verifier(hashlib.sha256(pe).hexdigest() == PHOTO, "PE étranger à la sélection")
    with dst.open("x") as f:
        print("#define TAILLE_CHARGEE", taille(pe), file=f)
        print("#define CRC_ATTENDU", hex(zlib.crc32(pe))+"u", file=f)
        print('_Alignas(16) static const UINT8 diagnostic[] = {', file=f)
        for i in range(0,len(pe),32):
            print(",".join(map(str,pe[i:i+32]))+",",file=f)
        print("};", file=f)
    return pe


def construire(archive, o):
    verifier("OS-build" in o.parts and not o.exists(), "Sortie privée neuve sous OS-build")
    o.mkdir(mode=0o700)
    sysroot = Path(sp.check_output([os.environ["RUSTC"],"--print","sysroot"], text=True).strip())
    lld = sysroot/"lib/rustlib/aarch64-apple-darwin/bin/rust-lld"
    entetes(archive,o/"inc")
    programme(o,lld)
    verifier(empreinte(o/"diagnostic.efi") == PIN,"Ancienne présentation modifiée")
    (o/"diagnostic.efi").rename(o/"lot3.efi")
    options_pe = programme(o,lld,photo=True)
    pe = incorporer(o/"diagnostic.efi",o/"diagnostic.inc")
    commun = ["-std=c17","-Wall","-Wextra","-Werror","-O2","-I",o,"-isystem",o/"inc"]
    clang = ["/opt/homebrew/opt/llvm/bin/clang","--target=x86_64-pc-windows-msvc",*commun,
             "-fshort-wchar","-ffreestanding","-fno-stack-protector","-mno-red-zone"]
    for options in ([],["-DNOVA_APPEL_DYNABOOK_Q35=0"]):
        r = sp.run([*clang,*options,"-fsyntax-only",ICI/"appel.c"],capture_output=True)
        verifier(r.returncode != 0 and b"Selection explicite du laboratoire obligatoire" in r.stderr,
                 "Sélection laboratoire")
    option = "-DNOVA_APPEL_DYNABOOK_Q35=1"
    for extra in ([],["-DNOVA_MANUEL=0"]):
        r = sp.run([*clang,option,*extra,"-fsyntax-only",ICI/"appel.c"],capture_output=True)
        verifier(r.returncode != 0 and b"Selection manuelle invalide" in r.stderr, "Appel automatique")
    clang.append("-DNOVA_MANUEL=1")
    presentations(clang,o)
    faire(*clang, option,"-c",ICI/"appel.c","-o",o/"appel.obj")
    appel = o/"BOOTX64.EFI"
    faire(lld,"-flavor","link","/subsystem:efi_application","/entry:nova_appel",
          "/nodefaultlib","/machine:x64","/timestamp:0","/out:"+str(appel),o/"appel.obj")
    donnees = appel.read_bytes()
    verifier(taille(donnees) > taille(pe) and donnees.count(pe) == 1, "Présence exacte du PE")
    faux = o/"alteration.bin"
    faux.write_bytes(pe[:-1]+bytes([pe[-1]^1]))
    try:
        incorporer(faux,o/"refus.inc")
    except RuntimeError as err:
        verifier(str(err) == "PE étranger à la sélection" and not (o/"refus.inc").exists(), "Motif")
    else:
        raise ValueError("Altération acceptée")
    print("Enfant",PHOTO,"position",donnees.index(pe),"appelant",empreinte(appel))
    for cpu in ("arm64","x86_64"):
        for controle in (False,True):
            exe = o/(("ubsan-" if controle else "hote-")+cpu)
            flags = ["-fsanitize=undefined","-fno-sanitize-recover=all"] if controle else []
            entree = comparaison(o, cpu, options_pe, flags)
            faire("/usr/bin/clang","-arch",cpu,*commun,*flags,option,"-DNOVA_MANUEL=1",
                  ICI/"essai_appel.c","-lz","-o",exe)
            lignes = sp.check_output(["/usr/bin/arch","-"+cpu,exe],input=entree)
            trace = o/("cas-"+cpu)
            if controle:
                verifier(lignes == trace.read_bytes(), "Écart UBSan")
            else:
                with trace.open("xb") as f:
                    f.write(lignes)
            print(cpu,controle,lignes.splitlines()[-1].decode())
    verifier((o/"cas-arm64").read_bytes() == (o/"cas-x86_64").read_bytes(), "Écart ISA")


def presentations(clang,o):
    # Comparer les deux unités de traduction réellement destinées au PE
    # hors corps des deux fonctions d'affichage et titre d'entrée.
    import hashlib
    textes = []
    commun = [*clang,"-DNOVA_DYNABOOK_REMISE_V1=1"]
    for options,titre in (([],r"\r\nNovaOS - DYNABOOK - diagnostic prive avant remise\r\n"),
        (["-DNOVA_DYNABOOK_PHOTO=1"],
         r"NovaOS v0.25 / LAB 5 / DYNABOOK A50-J 2.90 / I219-V13 / dynabook-remise-v1\r\n")):
        s = sp.check_output([*commun,*options,"-E","-P",ICI/"prequalification.c"]).decode()
        verifier(s.count(titre)==1,"Bannière")
        s = s.replace(titre,"TITRE")
        for nom in ("bilan_plan","afficher"):
            a = s.index("static void "+nom+"(")
            b = s.index("\n}",a)
            s = s[:a]+s[b+2:]
        textes.append(s)
    verifier(textes[0]==textes[1],"Changement hors présentation")
    print("Corps commun",hashlib.sha256(textes[0].encode()).hexdigest())
    for opts in (["-DNOVA_DYNABOOK_PHOTO=0"],["-DNOVA_DYNABOOK_PHOTO=1","-DNOVA_TEST_BOOT"]):
        r = sp.run([*commun,*opts,"-fsyntax-only",ICI/"prequalification.c"],capture_output=True)
        verifier(r.returncode and b"Presentation manuelle sans fournisseur" in r.stderr,"Séparation")
    verifier(empreinte(o/"lot3.efi")==PIN,"Ancien produit")


def comparaison(o,cpu,options,flags):
    # Le témoin appelle les deux présentations de la même entrée native.
    # Les scénarios historiques contrôlent aussi les motifs affichés.
    traces = []
    for nom in ("ancien","photo"):
        cible = o/((nom+"-ubsan-" if flags else nom+"-")+cpu)
        opts = [x for x in options if nom == "photo" or x != "-DNOVA_DYNABOOK_PHOTO=1"]
        faire("/usr/bin/clang","-arch",cpu,*opts,*flags,"-DNOVA_ESSAI_AFFICHAGE",
              ICI/("essai_photo.c" if nom=="photo" else "essai.c"),"-lz","-o",cible)
        sortie = sp.check_output(["/usr/bin/arch","-"+cpu,cible])
        ref = o/(nom+"-"+cpu+".log")
        if flags:
            verifier(sortie == ref.read_bytes(),"Écart UBSan dans le diagnostic")
        else:
            with ref.open("xb") as f:
                f.write(sortie)
        avant, ecran = sortie.split(b"ecran-partage\n")
        rendu, fin = ecran.split(b"fin-ecran\n")
        traces.append(avant+fin.split(b"photo=80x25")[0])
    verifier(traces[0] == traces[1],"Changement de séquence des services")
    return rendu


if __name__ == "__main__":
    verifier(sys.argv[3:]==["--manuel"],"Arguments")
    construire(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
