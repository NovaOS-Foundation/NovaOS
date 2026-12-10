# SPDX-License-Identifier: MIT
"""P25-2. Seule commun.raw est livrable. Autres images réservées au banc TCG."""
import hashlib
import json
import os
from pathlib import Path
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


def construire(complement=False):
    cible = OUT/"cargo-p252"
    cible.mkdir(mode=0o700)
    env = dict(os.environ, CARGO_TARGET_DIR=str(cible), CARGO_INCREMENTAL="0",
               RUSTFLAGS=" ".join(["--remap-path-prefix="+str(NOVA.parent)+"=/src",
                                   "--remap-path-prefix="+str(Path.home())+"=/home",
                                   "-C", "link-arg=/timestamp:0", "-C", "link-arg=/debug:none"]))
    image.require("CARGO_ENCODED_RUSTFLAGS" not in env, "Options ambiguës")
    triple = "x86_64-unknown-uefi"
    legal = licences()
    result = {}

    def compiler(nom):
        sp.run(["cargo", "build", "--release", "--offline", "--locked", "--target", triple,
                "--bin", nom, *(["--features", "complement"] if complement else [])], cwd=ICI, env=env, check=True)
        return (Path(env["CARGO_TARGET_DIR"])/triple/"release"/(nom+".efi")).read_bytes()

    obs = compiler("observation")
    result["commun"] = image.creer(OUT/"commun.raw", obs, legal)
    env["CARGO_TARGET_DIR"] = str(cible/"bis")
    bis = compiler("observation")
    image.require(obs == bis, "PE différent")
    image.require(image.creer(OUT/"bis.raw", bis, legal) == result["commun"], "Image différente")
    env["OBS"] = str(cible/triple/"release/observation.efi")
    for cas in "DMXY":
        env["CAS"] = cas
        pe = compiler("fixture")
        image.require(pe.count(obs) == 1, "Application livrée absente ou répétée")
        result[cas] = image.creer(OUT/(cas+".raw"), pe, legal)
    (OUT/"images.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--complement", action="store_true", help="P25-2B Dynabook, dossier neuf")
    construire(cli.parse_args().complement)
