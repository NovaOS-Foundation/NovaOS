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


def incorporer(chemin, dst):
    import hashlib
    pe = chemin.read_bytes()
    verifier(hashlib.sha256(pe).hexdigest() == PIN, "PE étranger au lot 3")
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
    pe = incorporer(o/"diagnostic.efi",o/"diagnostic.inc")
    commun = ["-std=c17","-Wall","-Wextra","-Werror","-O2","-I",o,"-isystem",o/"inc"]
    clang = ["/opt/homebrew/opt/llvm/bin/clang","--target=x86_64-pc-windows-msvc",*commun,
             "-fshort-wchar","-ffreestanding","-fno-stack-protector","-mno-red-zone"]
    for options in ([],["-DNOVA_APPEL_DYNABOOK_Q35=0"]):
        r = sp.run([*clang,*options,"-fsyntax-only",ICI/"appel.c"],capture_output=True)
        verifier(r.returncode != 0 and b"Selection explicite du laboratoire obligatoire" in r.stderr,
                 "Sélection laboratoire")
    option = "-DNOVA_APPEL_DYNABOOK_Q35=1"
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
        verifier(str(err) == "PE étranger au lot 3" and not (o/"refus.inc").exists(), "Motif")
    else:
        raise ValueError("Altération acceptée")
    print("Enfant",PIN,"position",donnees.index(pe),"appelant",empreinte(appel))
    for cpu in ("arm64","x86_64"):
        for controle in (False,True):
            exe = o/(("ubsan-" if controle else "hote-")+cpu)
            flags = ["-fsanitize=undefined","-fno-sanitize-recover=all"] if controle else []
            faire("/usr/bin/clang","-arch",cpu,*commun,*flags,option,ICI/"essai_appel.c","-lz","-o",exe)
            lignes = sp.check_output(["/usr/bin/arch","-"+cpu,exe])
            trace = o/("cas-"+cpu)
            if controle:
                verifier(lignes == trace.read_bytes(), "Écart UBSan")
            else:
                with trace.open("xb") as f:
                    f.write(lignes)
            print(cpu,controle,lignes.splitlines()[-1].decode())
    verifier((o/"cas-arm64").read_bytes() == (o/"cas-x86_64").read_bytes(), "Écart ISA")


if __name__ == "__main__":
    construire(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
