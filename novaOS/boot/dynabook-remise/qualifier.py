#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Construit le diagnostic et sa contre-épreuve BSP. Aucun démarrage."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess as sp
import tarfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
NOYAU = RACINE / "novaOS/kernel"
LIMINE = "84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d"
PROFIL = "dynabook-remise"


def verifier(ok, raison):
    if not ok:
        raise RuntimeError(raison)


def faire(*commande, **args):
    return sp.run(commande, check=True, **args)


def empreinte(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def entetes(archive, cible):
    verifier(empreinte(archive) == LIMINE, "Source Limine non conforme")
    # Seuls les en-têtes sont nécessaires. Aucun lancement du chargeur.
    with tarfile.open(archive, "r:xz") as t:
        for m in t:
            if not m.isfile():
                continue
            chemin = Path(m.name)
            if chemin.parts[1:3] != ("picoefi", "inc"):
                continue
            verifier(not chemin.is_absolute() and ".." not in chemin.parts, "Chemin inattendu")
            p = cible.joinpath(*chemin.parts[3:])
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                f.write(t.extractfile(m).read())
    verifier((cible / "efi.h").is_file(), "En-têtes EFI")


def programme(o, lld, *, photo=False):
    options = ["-std=c17", "-Wall", "-Wextra", "-Werror", "-O2", "-isystem", o / "inc"]
    option = "-DNOVA_DYNABOOK_REMISE_V1=1"
    clang = ["/opt/homebrew/opt/llvm/bin/clang", "--target=x86_64-pc-windows-msvc",
             *options, "-fshort-wchar", "-ffreestanding", "-fno-stack-protector", "-mno-red-zone"]
    if photo:
        options.append("-DNOVA_DYNABOOK_PHOTO=1")
        clang.append(options[-1])
    source = ICI / "prequalification.c"
    for extra in ([], ["-DNOVA_DYNABOOK_REMISE_V1=0"]):
        r = sp.run([*clang, *extra, "-fsyntax-only", source], capture_output=True)
        verifier(r.returncode != 0 and b"Selection privee obligatoire" in r.stderr, "PE par défaut")
    faire(*clang, option, "-c", source, "-o", o / "diag.obj")
    faire(lld, "-flavor", "link", "/subsystem:efi_application", "/entry:nova_prequalification",
          "/nodefaultlib", "/machine:x64", "/timestamp:0", "/out:" + str(o / "diagnostic.efi"),
          o / "diag.obj")
    return options + [option]


def sonde_bsp(o):
    # Compiler le corps effectif avec des réponses de chargeur contrôlées.
    # Ni exécution du noyau ni double du jugement.
    s = (NOYAU / "src/boot.rs").read_text()
    debut = s.index("pub(crate) fn nova_dynabook_refus()")
    fin = s.index("\n}", debut) + 2
    source = o / "refus.rs"
    source.write_text('''
static BASE: Revision = Revision;
struct Revision;
impl Revision {
    fn loaded_revision(&self) -> Option<u64> {
        std::env::args().nth(1).unwrap().parse().ok()
    }
}
fn scenario() -> Vec<u8> { std::env::args().nth(2).unwrap().into_bytes() }
fn maintien_demande() -> bool { std::env::args().nth(3).as_deref() == Some("keep") }
''' + s[debut:fin] + '''
fn main() {
    println!("{}", std::str::from_utf8(nova_dynabook_refus()).unwrap());
}
''')
    return source


def hotes(o, options, rustc):
    source = sonde_bsp(o)
    for arch, rust in (("arm64", "aarch64"), ("x86_64", "x86_64")):
        cible = o / ("hote-" + arch)
        faire("/usr/bin/clang", "-arch", arch, *options, ICI / "essai.c", "-lz", "-o", cible)
        with (o / ("c-" + arch)).open("xb") as f:
            faire("/usr/bin/arch", "-" + arch, cible, stdout=f)
        bsp = o / ("bsp-" + arch)
        faire(rustc, "--edition=2024", "--target", rust + "-apple-darwin", source, "-o", bsp)
        with (o / ("rust-" + arch)).open("xb") as f:
            for rev, ligne, maintien, attendu in (
                ("2", "dynabook-remise-v1", "keep", "Selection refusee"),
                ("3", "smp-test", "keep", "Selection refusee"),
                ("3", "dynabook-remise-v1 autre", "keep", "Selection refusee"),
                ("3", "dynabook-remise-v1", "-", "Keep IOMMU absent"),
                ("3", "dynabook-remise-v1", "keep", "Transition non justifiee"),
            ):
                msg = sp.check_output(["/usr/bin/arch", "-" + arch, bsp, rev, ligne, maintien])
                verifier(msg == (attendu + "\n").encode(), "Décision BSP")
                f.write(msg)
        print(arch, (o / ("c-" + arch)).read_text().splitlines()[-1], "BSP=5", flush=True)


def exclusions(o, rustc):
    import tomllib
    # Exercer le verrou de build.rs avant toute autre logique d'assemblage.
    source = NOYAU / "build.rs"
    exe = o / "selection"
    faire(rustc, "--edition=2024", source, "-o", exe)
    features = tomllib.loads((NOYAU / "Cargo.toml").read_text())["features"]
    verifier(features[PROFIL] == ["live-video-6a"] and PROFIL not in features.get("default", []),
             "Dépendances du profil")
    env = {k: v for k, v in os.environ.items() if not k.startswith("CARGO_FEATURE_")}
    env.update(CARGO_FEATURE_DYNABOOK_REMISE="1", CARGO_FEATURE_LIVE_VIDEO_6A="1",
               TARGET="x86_64-unknown-none")
    with (o / "exclusions").open("w") as f:
        for autre in sorted(set(features) - {PROFIL, "live-video-6a"}):
            var = autre.upper().replace("-", "_")
            r = sp.run([exe], cwd=o, env=dict(env, **{"CARGO_FEATURE_" + var: "1"}), capture_output=True)
            verifier(r.returncode and ("Diagnostic Dynabook incompatible avec " + var).encode()
                     in r.stderr, autre)
            print("refus", autre, file=f)
        env["TARGET"] = "aarch64-unknown-none"
        r = sp.run([exe], cwd=o, env=env, capture_output=True)
        verifier(r.returncode and b"Diagnostic Dynabook" in r.stderr and b"x86_64 natif" in r.stderr,
                 "Architecture")
        print("refus aarch64-unknown-none", file=f)


def noyau(o):
    flags = ["-C", "no-redzone=yes", "-C", "relocation-model=static"]
    for p, cible in ((RACINE, "/nova"), (o, "/build"), (Path.home()/".cargo", "/cargo"),
                     (Path.home()/".rustup", "/rustup")):
        flags.extend(["--remap-path-prefix", f"{p}={cible}"])
    env = dict(os.environ, CARGO_TARGET_DIR=str(o / "cargo"), TMPDIR=str(o),
               CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
    faire("cargo", "rustc", "--offline", "--locked", "--release", "--target", "x86_64-unknown-none",
          "-p", "novaos", "--bin", "novaos", "--features", PROFIL, "--", "-Dunexpected_cfgs",
          "--emit=mir=" + str(o / "bsp.mir"), cwd=RACINE / "novaOS", env=env)
    elf = o / "cargo/x86_64-unknown-none/release/novaos"
    for p in (elf, o / "diagnostic.efi", o / "bsp.mir", o / "diag.obj"):
        print(empreinte(p), p.relative_to(o))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("sortie", type=Path)
    args = cli.parse_args()
    o = args.sortie.resolve()
    verifier("OS-build" in o.parts and not o.exists(), "Sortie privée neuve sous OS-build")
    o.mkdir(mode=0o700)
    rustc = os.environ["RUSTC"]
    sysroot = Path(sp.check_output([rustc, "--print", "sysroot"], text=True).strip())
    lld = sysroot / "lib/rustlib/aarch64-apple-darwin/bin/rust-lld"
    entetes(args.archive, o / "inc")
    options = programme(o, lld)
    hotes(o, options, rustc)
    exclusions(o, rustc)
    noyau(o)


if __name__ == "__main__":
    main()
