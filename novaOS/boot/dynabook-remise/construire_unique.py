#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Édition autonome privée. L'édition manuelle antérieure est qualifiée à part."""
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
from construire_appel import construire, taille
from qualifier import ICI, empreinte, entetes, faire, verifier

UNIQUE = "6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b"
PARENT = "95b6c68db4ad4abba6423e61c84dd83e3a94bcb1091399d3193c2fc32a9bc3cf"
OPTIONS = ["-DNOVA_MANUEL=1", "-DNOVA_DYNABOOK_REMISE_V1=1",
           "-DNOVA_DYNABOOK_PHOTO=1", "-DNOVA_PE_UNIQUE=1"]


def structure(pe):
    n = taille(pe)
    # Les séquences MZ et PE peuvent aussi apparaître dans les instructions
    # de comparaison. Chercher les paires reliées par e_lfanew.
    entetes_pe = []
    for m in re.finditer(b"MZ", pe):
        i = m.start()
        if i+64 <= len(pe):
            pos = i + struct.unpack_from("<I",pe,i+60)[0]
            if pe[pos:pos+4] == b"PE\0\0":
                entetes_pe.append((i,pos))
    verifier(len(entetes_pe) == 1 and entetes_pe[0][0] == 0, "Autre PE")
    pos = entetes_pe[0][1]
    verifier(struct.unpack_from("<H",pe,pos+20)[0] == 240 and
             struct.unpack_from("<I",pe,pos+132)[0] == 16, "PE32+")
    # Seul répertoire admis ici, les relocalisations du binaire lui-même.
    repertoires = [i for i in range(16) if any(pe[pos+136+8*i:pos+144+8*i])]
    verifier(repertoires == [5], "Répertoires PE inattendus")
    sections = struct.unpack_from("<H",pe,pos+6)[0]
    noms, sommet, fin = [], 0, 0
    for i in range(sections):
        p = pos+264+40*i
        nom, longueur, rva, brut, fichier = struct.unpack_from("<8sIIII",pe,p)
        verifier(rva % 4096 == 0 and sommet <= rva < rva+longueur <= n and
                 fin <= fichier < fichier+brut <= len(pe), "Section")
        noms.append(nom.rstrip(b"\0"))
        sommet, fin = rva+longueur, fichier+brut
    verifier(noms == [b".text",b".rdata",b".reloc"] and fin == len(pe)
             and (sommet+4095)//4096 == n//4096, "Dernière page ou annexe")
    return n


def construire_unique(archive, o):
    verifier("OS-build" in o.parts and not o.exists(), "Sortie privée neuve sous OS-build")
    o.mkdir(mode=0o700)
    entetes(archive,o/"inc")
    sysroot = Path(sp.check_output([os.environ["RUSTC"],"--print","sysroot"],text=True).strip())
    lld = sysroot/"lib/rustlib/aarch64-apple-darwin/bin/rust-lld"
    commun = ["-std=c17","-Wall","-Wextra","-Werror","-O2","-isystem",o/"inc"]
    cc = ["/opt/homebrew/opt/llvm/bin/clang","--target=x86_64-pc-windows-msvc",*commun,
          "-fshort-wchar","-ffreestanding","-fno-stack-protector","-mno-red-zone"]
    source = ICI/"unique.c"
    for opts in ([x for x in OPTIONS if x != option] for option in OPTIONS):
        r = sp.run([*cc,*opts,"-DNOVA_ETENDUE=65536","-fsyntax-only",source],capture_output=True)
        verifier(r.returncode != 0, "Sélection implicite")
    for option in ("NOVA_TEST_BOOT","NOVA_APPEL_DYNABOOK_Q35","NOVA_ESSAI_DARWIN"):
        r = sp.run([*cc,*OPTIONS,"-DNOVA_ETENDUE=65536","-D"+option,"-fsyntax-only",source],
                   capture_output=True)
        verifier(r.returncode and b"Edition autonome explicite" in r.stderr,"Séparation")
    objet, exe = o/"unique.obj", o/"BOOTX64.EFI"
    # Première édition de mesure, puis réédition avec le SizeOfImage mesuré.
    n = 65536
    for tour in range(2):
        options = [*OPTIONS,"-DNOVA_ETENDUE="+str(n)]
        faire(*cc,*options,"-c",source,"-o",objet)
        faire(lld,"-flavor","link","/subsystem:efi_application","/entry:nova_unique",
              "/nodefaultlib","/machine:x64","/timestamp:0","/out:"+str(exe),objet)
        attendu = structure(exe.read_bytes())
        if tour:
            verifier(attendu == n, "Taille non stabilisée")
        n = attendu
    s = sp.check_output([*cc,*options,"-E","-P",source],text=True)
    appels = set(re.findall(r"(?:->|\.)\s*(\w+)\s*\(",s))
    verifier(appels == set("AllocatePool ClearScreen FreePool GetLocation GetMemoryMap "
                            "HandleProtocol LocateHandleBuffer OutputString QueryMode "
                            "Read ReadKeyStroke Stall next".split()),"Services de l'édition")
    verifier(len(re.findall(r"->Pci\.Read\(",s)) == 3, "Sites PCI")
    verifier(not re.search(r"->\s*(LoadImage|StartImage|ExitBootServices|SetVariable|SetWatchdogTimer|"
                           r"SetMode|LoadOptions\w*|Write)\b|nova_prequalification|dynabook-remise-v1",s),
             "Service étranger ou sélection héritée")
    verifier(empreinte(exe) == UNIQUE and not (o/"diagnostic.efi").exists(), "Produit")
    print("PE",UNIQUE,"fichier",exe.stat().st_size,"charge",n,"pages",n//4096,
          "entetes=1 imports=0 certificats=0")
    print("Appels directs", *sorted(appels))
    for cpu in ("arm64","x86_64"):
        trace = o/("unique-"+cpu)
        for controle in (False,True):
            binaire = o/(("ubsan-" if controle else "hote-")+cpu)
            flags = ["-fsanitize=undefined","-fno-sanitize-recover=all"] if controle else []
            faire("/usr/bin/clang","-arch",cpu,*commun,*options,*flags,"-DNOVA_ESSAI_AFFICHAGE",
                  ICI/"essai_unique.c","-lz","-o",binaire)
            texte = sp.check_output(["/usr/bin/arch","-"+cpu,binaire],input=exe.read_bytes()[:4096])
            if controle:
                verifier(texte == trace.read_bytes(),"Écart UBSan")
            else:
                trace.write_bytes(texte)
            print(cpu,controle,texte.splitlines()[-1].decode())
    verifier((o/"unique-arm64").read_bytes()==(o/"unique-x86_64").read_bytes(),"Écart ISA")
    # Aucune entrée de l'ancien couple dans la construction autonome.
    precedent = o/"historique"
    construire(archive,precedent)
    verifier(empreinte(precedent/"BOOTX64.EFI") == PARENT,"Lot 5 changé")
    for nom in ("BOOTX64.EFI","diagnostic.efi","lot3.efi"):
        verifier((precedent/nom).read_bytes() not in exe.read_bytes(),"Ancien PE inclus")
    try:
        structure((precedent/"BOOTX64.EFI").read_bytes())
    except RuntimeError as err:
        verifier(str(err)=="Autre PE","Motif témoin double")
    else:
        raise RuntimeError("Double PE accepté")


if __name__ == "__main__":
    verifier(sys.argv[3:]==["--unique"],"Arguments")
    construire_unique(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
