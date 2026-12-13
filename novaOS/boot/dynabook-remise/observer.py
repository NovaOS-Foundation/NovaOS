#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Complément à qualifier.py. Aucun lien du lecteur avec le PE, aucun démarrage."""
from pathlib import Path
import subprocess as sp
import sys

from qualifier import ICI, empreinte, faire, verifier


def isoler(o, commun, lecteur):
    clang = ["/opt/homebrew/opt/llvm/bin/clang", "--target=x86_64-pc-windows-msvc",
             *commun, "-fshort-wchar", "-ffreestanding", "-fno-stack-protector", "-mno-red-zone"]
    inert = "-DNOVA_LECTEUR_INERTE=1"
    for src, options, motif in (
        (ICI/"prequalification.c", ["-DNOVA_TEST_BOOT=1"], b"Services inertes reserves"),
        (lecteur, [], b"Lecteur separe obligatoire"),
        (lecteur, [inert, "-DNOVA_PE_DISTRIBUABLE=1"], b"Lecteur separe obligatoire"),
    ):
        r = sp.run([*clang, *options, "-fsyntax-only", src], capture_output=True)
        verifier(r.returncode != 0 and motif in r.stderr, "Exclusion du lecteur " + src.name)
        print("exclusion", src.name, *options)
    obj = o/"lecteur.obj"
    faire(*clang, inert, "-O2", "-c", lecteur, "-o", obj)
    print(empreinte(obj), obj.name)
    verifier(not sp.check_output(["llvm-nm", "-u", obj]).strip(), "Dépendance du lecteur")
    pe = sp.check_output(["llvm-nm", o/"diag.obj"])
    for nom in (b"nova_observer_boot", b"nova_consommable", b"service_hote"):
        verifier(nom not in pe, "Lecteur dans le diagnostic")


def main():
    o = Path(sys.argv[1]).resolve()
    verifier("OS-build" in o.parts and (o/"diagnostic.efi").is_file() and
             not (o/"lecteur.obj").exists(), "Utiliser la sortie neuve de qualifier.py")
    commun = ["-std=c17", "-Wall", "-Wextra", "-Werror", "-DNOVA_DYNABOOK_REMISE_V1=1",
              "-isystem", o/"inc"]
    lecteur = ICI/"lecteur_boot.c"
    isoler(o, commun, lecteur)
    for isa in ("arm64", "x86_64"):
        base = (o/("c-"+isa)).read_bytes()
        etat = o/("etat-"+isa)
        for nom, flags in (("inerte", ["-O2"]),
                           ("controle", ["-O1", "-fsanitize=undefined", "-fno-sanitize-recover=all"])):
            exe = o/(nom+"-"+isa)
            faire("/usr/bin/clang", "-arch", isa, *commun, *flags, "-DNOVA_TEST_BOOT=1",
                  "-DNOVA_LECTEUR_INERTE=1", ICI/"essai.c", lecteur, "-lz", "-o", exe)
            sortie = sp.check_output(["/usr/bin/arch", "-"+isa, exe])
            verifier(sortie.startswith(base), "Écart du parcours hérité")
            if nom == "inerte":
                with etat.open("xb") as f:
                    f.write(sortie)
            else:
                verifier(sortie == etat.read_bytes(), "Écart sous UBSan")
            print(empreinte(exe), exe.name, sortie.splitlines()[-1].decode())
    verifier((o/"etat-arm64").read_bytes() == (o/"etat-x86_64").read_bytes(), "Écart entre ISA")


if __name__ == "__main__":
    main()
