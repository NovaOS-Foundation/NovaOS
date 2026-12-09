#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Régression Darwin et constructions hors ligne. Aucune image, VM ou activation."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parents[3]
NOVA = ROOT / "novaOS"
LAB = ROOT.parent
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def run(*cmd, env, cwd=NOVA):
    print("+", *cmd, flush=True)
    sp.run(cmd, check=True, env=env, cwd=cwd)


def save(src, dest, env, keep=()):
    shutil.copyfile(src, dest)
    stripped = dest.with_suffix(".stripped")
    run("llvm-objcopy", "--strip-all", *("--keep-symbol=" + k for k in keep),
        src, stripped, env=env)
    for path in (dest, stripped):
        with path.open("rb") as f:
            print(hashlib.file_digest(f, "sha256").hexdigest(), path.name, flush=True)


def passive(out, env, compiler_paquets):
    # Même entrée de compilation que preparation-a8/candidat.py, arrêt au noyau.
    out.mkdir()
    packages = out / "paquets"
    compiler_paquets(packages, 68 << 20, identification=True, paquets_seuls=True)
    target = "x86_64-unknown-none"
    release = out / "cargo" / target / "release"
    flags = ["-C", "no-redzone=yes", "-C", "relocation-model=static"]
    for path, replacement in ((ROOT, "/nova"), (out, "/build"),
                              (Path.home() / ".cargo", "/cargo"), (Path.home() / ".rustup", "/rustup")):
        flags.extend(["--remap-path-prefix", f"{path}={replacement}"])
    env = dict(env, CARGO_TARGET_DIR=str(out / "cargo"), TMPDIR=str(out),
               NOVA_PAQUETS_ETHERNET=str(packages))
    cargo = ["cargo", "build", "--offline", "--locked", "--release", "--target", target]
    actor = NOVA / "user/gestionnaire-4d/acteur.ld"
    env["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(
        flags + ["-C", "link-arg=-zmax-page-size=4096", "-C", f"link-arg=-T{actor}"])
    run(*cargo, "--manifest-path", "user/gestionnaire-4d/Cargo.toml",
        "--bin", "inventaire", "--features", "inventaire-passif", env=env)
    env.update(NOVA_A8_GESTIONNAIRE=str(release / "inventaire"),
               CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
    for feature in ("photo-decodeurs", "live-admission-a8"):
        run(*cargo, "-p", "novaos", "--features", feature, env=env)
        save(release / "novaos", out / feature, env,
             ("nova_start", "nova_a8_terminal", "nova_a8_identifier_pilote"))


def main():
    nc.verify(ROOT / "components")
    if not any(p.name == "OS-build" for p in LAB.parents) or shutil.disk_usage(LAB).free < 36 << 30:
        raise ValueError("Répertoire dédié sous OS-build et 36 Gio libres requis")
    # Le constructeur historique place ses paquets sous ce frère de l'assemblage.
    sibling = LAB / "OS-build"
    products = LAB / "products"
    for path in (sibling, LAB / "tmp"):
        path.mkdir(mode=0o700, exist_ok=True)
        if path.resolve(strict=True) != path:
            raise ValueError(path)
    for path in (products, LAB / "cargo", sibling / "passif"):
        if os.path.lexists(path):
            raise FileExistsError(path)
    products.mkdir(mode=0o700)
    env = dict(nc.ENV, TMPDIR=str(LAB / "tmp"), CARGO_TARGET_DIR=str(LAB / "cargo"),
               CARGO_NET_OFFLINE="true", RUSTUP_AUTO_INSTALL="0", PYTHONDONTWRITEBYTECODE="1")
    env["RUSTC"] = sp.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                                   env=env, text=True).strip()
    env["PATH"] = str(Path(env["RUSTC"]).parent) + os.pathsep + env["PATH"]
    os.environ.clear()
    os.environ.update(env)
    os.chdir(ROOT)
    sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
    import construire
    import hotes

    run(env["RUSTC"], "-vV", env=env)
    run("cargo", "-V", env=env)
    run("llvm-objcopy", "--version", env=env)
    hotes.compiler(products / "host", None)
    for profile, target, features in (
        ("x86", "x86_64-unknown-none", []),
        ("arm", "aarch64-unknown-none-softfloat", []),
        ("q35", "x86_64-unknown-none", ["--features", "vtd-natif-q35"]),
    ):
        run("cargo", "build", "--release", "--locked", "--offline", "--target", target,
            "-p", "novaos", *features, env=env)
        save(LAB / "cargo" / target / "release/novaos", products / profile, env)
    # Même consommateur du port partagé que dans ethernet_pci/invite.py.
    model = products / "modele.elf"
    run(env["RUSTC"], "--edition=2024", "--target=x86_64-unknown-none", "-Cpanic=abort",
        "-Copt-level=s", "-Coverflow-checks=yes", "-Crelocation-model=static", "-Cno-redzone=yes",
        "-Cstrip=symbols", "-Clink-arg=-zmax-page-size=4096",
        f"-Clink-arg=-T{NOVA}/user/gestionnaire-4d/acteur.ld",
        NOVA / "tests/ethernet_pci/courtier_invite.rs", "-o", model, env=env)
    passive(sibling / "passif", env, construire.compile)
    run(sys.executable, "-B", "boot/collecte-pci/verifier_pile.py",
        sibling / "passif/photo-decodeurs", env=env)


if __name__ == "__main__":
    main()
