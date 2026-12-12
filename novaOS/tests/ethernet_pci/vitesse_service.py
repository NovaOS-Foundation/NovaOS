# SPDX-License-Identifier: MIT
"""Tester les conversions et le service Ethernet sur les deux ISA Darwin."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess

from contexte_temp import repertoire


ICI = Path(__file__).resolve().parent
NOVA = ICI.parents[1]


def empreinte(path):
    print(sha256(path.read_bytes()).hexdigest(), path.name, flush=True)


def service(out):
    # L'entrée de Ring 3, son assembleur et son panic_handler ne sont pas
    # exécutables ici. Conserver les méthodes concernées, sans les réécrire.
    source = NOVA / "user/ethernet/service.rs"
    texte = source.read_text()

    def extrait(debut, fin):
        if texte.count(debut) != 1 or texte.count(fin) != 1:
            raise ValueError(f"Revoir les bornes du service : {debut} / {fin}")
        a = texte.index(debut)
        return texte[a : texte.index(fin, a)]

    fragment = out / "service_extrait.rs"
    fragment.write_text(
        extrait("struct Service {", "    fn publier(&mut self, n: usize)")
        + "fn ouvrir(&mut self, h: wire::Header) -> Result<()> {\n"
        + extrait("if h.op == wire::OPEN && !self.ouverts {", "if h.op == wire::CLOSE {")
        + "Ok(())\n}\n}\n"
    )
    print("Source puis extrait du service")
    empreinte(source)
    empreinte(fragment)
    return fragment


def verifier(out):
    rustc = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    subprocess.run([rustc, "-Vv"], check=True)
    env = dict(os.environ, NOVA_EXTRAIT=str(service(out)), TMPDIR=str(out))
    for cpu, mode in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        dest = out / cpu
        dest.mkdir()
        target = cpu + "-apple-darwin"
        rust = [rustc, "--edition=2024", "--target", target, "-Coverflow-checks=yes", "-O"]
        for name, src in (
            ("ethernet_v1", NOVA / "tests/ethernet_v1/lib.rs"),
            ("ethernet_pci", NOVA / "user/ethernet-pci/lib.rs"),
        ):
            lib = dest / f"lib{name}.rlib"
            subprocess.run(
                [*rust, "--crate-name", name, "--crate-type=rlib", src, "-o", lib],
                check=True, env=env,
            )
            rust += ["--extern", f"{name}={lib}"]
        exe = dest / "vitesse_service"
        subprocess.run(
            [*rust, "-L", dest, "--cfg", "ethernet_82574", "--test",
             ICI / "vitesse_service.rs", "-o", exe],
            check=True, env=env,
        )
        print(target)
        empreinte(exe)
        subprocess.run(
            ["/usr/bin/arch", mode, exe, "--test-threads=1", "--nocapture"],
            check=True, env=env,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    verifier(repertoire(p.parse_args().sortie, neuf=True))
