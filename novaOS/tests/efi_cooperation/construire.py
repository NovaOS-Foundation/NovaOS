# SPDX-License-Identifier: MIT
"""Images jetables exclusivement pour le banc Q35, depuis l'assemblage."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess as sp
import sys
import tarfile
import tomllib

ICI = Path(__file__).resolve().parent
NOVA = ICI.parents[1]
OUT = NOVA.parents[1]/"OS-build"
sys.path.insert(0, str(NOVA/"boot/passif-cible"))
import image


def licences():
    cache = Path.home()/".cargo/registry/cache"
    texte = (NOVA/"LICENSE").read_bytes()
    for dep in tomllib.loads((ICI/"Cargo.lock").read_text())["package"]:
        if "checksum" not in dep:
            continue
        nom = dep["name"] + "-" + dep["version"]
        fichier, = cache.glob("*/" + nom + ".crate")
        image.require(hashlib.sha256(fichier.read_bytes()).hexdigest() == dep["checksum"], nom)
        with tarfile.open(fichier) as t:
            pieces = [m for m in t if m.isfile() and Path(m.name).parent == Path(nom)
                      and Path(m.name).name.upper().startswith(("LICENSE", "LICENCE", "AUTHORS", "COPYRIGHT"))]
            image.require(pieces, nom)
            texte += b"\n" + nom.encode() + b"\n"
            for m in pieces:
                texte += t.extractfile(m).read() + b"\n"
    return texte


def construire():
    cible = OUT/"cargo-efi"
    cible.mkdir(mode=0o700)
    env = dict(os.environ, CARGO_TARGET_DIR=str(cible), CARGO_INCREMENTAL="0",
               RUSTFLAGS=" ".join(["--remap-path-prefix="+str(NOVA.parent)+"=/src",
                                   "--remap-path-prefix="+str(Path.home())+"=/home",
                                   "-C", "link-arg=/timestamp:0", "-C", "link-arg=/debug:none"]))
    image.require("CARGO_ENCODED_RUSTFLAGS" not in env, "Options ambiguës")
    triple = "x86_64-unknown-uefi"
    legal = licences()
    result = {}

    def compiler(nom, *options):
        sp.run(["cargo", "rustc", "--release", "--offline", "--locked", "--target", triple,
                "--bin", nom, *options], cwd=ICI, env=env, check=True)
        return (cible/triple/"release"/(nom+".efi")).read_bytes()

    for role, options in (("BUS", ["--features", "bus"]), ("NIC", [])):
        pe = compiler("agent", *options, "--", "-C", "link-arg=/subsystem:efi_boot_service_driver")
        o, = struct.unpack_from("<I", pe, 60)
        image.require(pe[o+92:o+94] == bytes([11, 0]), "Pilote résident")
        # La vérification commune attend le sous-système application. Examiner
        # une vue normalisée après contrôle de la valeur réelle. Charger le PE original.
        image.verifier_pe(pe[:o+92]+bytes([10, 0])+pe[o+94:])
        p = cible/(role+".efi")
        p.write_bytes(pe)
        env[role] = str(p)
        result[role] = image.sha(pe)
    image.require(result["BUS"] != result["NIC"], "Deux images distinctes")
    for cas in range(6):
        env["CAS"] = str(cas)
        pe = compiler("releve", "--features", "vtd")
        result[str(cas)] = image.creer(OUT/f"efi-{cas}.raw", pe, legal)
    (OUT/"images.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    construire()
