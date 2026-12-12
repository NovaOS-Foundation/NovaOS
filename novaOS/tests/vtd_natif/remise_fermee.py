# SPDX-License-Identifier: MIT
"""Relier les deux projections Rust dans un seul processus hôte, hors Live."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import reservation as r


def unique(data, tag, replacement):
    if data.count(tag) != 1:
        raise ValueError(tag)
    return data.replace(tag, replacement)


def preparer(dest):
    dest.mkdir(parents=True, exist_ok=False)
    r.module(dest)
    source = (r.HW / "physical_dma.rs").read_text()
    start = source.index("pub(in crate::hardware) mod continuite {")
    end = source.index("// Fin de la remise fermée.", start)
    # Inclure intégralement le contrôle, sans le cfg de cible bare-metal.
    module = source[start:end]
    chemin = r.NOVA / "boot/preparation-a8/parcours_natif_tests.rs"
    banc = (dest / "banc.rs").read_text()
    banc = unique(banc, "mod hardware {", """mod hardware {
    pub(crate) use crate::amont::hardware::acpi;""")
    banc = unique(banc, "pub mod physical_dma {", """pub mod physical_dma {
        pub(crate) use crate::lecture;
""" + module + """
    #[cfg(doubler)]
    fn deux_fois<S: vtd_reelle::remise_plateforme::partage::cooperation::Destinataire>(
        suivi: continuite::Suivi<'_, S>, etat: &crate::amont::mmio::mac_passif::delegation::Etat<'_>,
    ) {
        let _ = suivi.confronter(etat);
        let _ = suivi.confronter(etat);
    }
    #[cfg(fabriquer)]
    fn fabriquer<'a>(designation: continuite::Designation<'a>, periode: &'a continuite::Periode) {
        let _ = continuite::Piece { designation, periode };
    }
""")
    banc = unique(banc, "mod memory {", """mod memory {
    pub(crate) mod firmware { pub(crate) use crate::amont::mmio; }""")
    # Les doubles A8 ne projettent que les champs lus de CouvertureDeclaree.
    # Tous les validateurs d'inventaire et de coopération viennent de la rlib.
    banc += """
extern crate self as novaos_vtd_multi;
use vtd_reelle::*;
use amont::{CouvertureDeclaree, admission_a8, annexe_optique, heap, lecture, rapport, smp};
#[path = """ + json.dumps(str(chemin)) + """] mod amont;
"""
    path = dest / "chaine.rs"
    path.write_text(banc)
    print("continuite", sha256(module.encode()).hexdigest(), flush=True)
    return path


def main(dest):
    path = preparer(dest)
    for cpu, mode in (("aarch64", "arm64"), ("x86_64", "x86_64")):
        rust = [os.environ["RUSTC"], "--edition=2024", "--target", cpu + "-apple-darwin",
                "-Dwarnings", "-Coverflow-checks=yes", "-O"]
        deps = dest / ("deps-" + cpu)
        deps.mkdir()
        ext = ["-L", "dependency=" + str(deps)]
        for nom, src in (("novaos_vtd_multi", "boot/diagnostic-5u/lib.rs"),
                         ("ethernet_v1", "tests/ethernet_v1/lib.rs"),
                         ("ethernet_pci", "user/ethernet-pci/lib.rs"),
                         ("oracle_nic", "tests/ethernet_pci/modele.rs")):
            fichier = deps / ("lib" + nom + ".rlib")
            subprocess.run([*rust, "--crate-name", nom, "--crate-type=rlib",
                            *ext, r.NOVA / src, "-o", fichier], check=True)
            usage = "vtd_reelle" if nom == "novaos_vtd_multi" else nom
            ext.extend(["--extern", usage + "=" + str(fichier)])
        out = dest / cpu
        subprocess.run([*rust, *ext, "--cfg", "remise_fermee", "--test",
                        path, "-o", out], check=True)
        for cfg, code in (("doubler", "E0382"), ("fabriquer", "E0451")):
            refus = subprocess.run([*rust, *ext, "--cfg", "remise_fermee", "--test",
                                    "--cfg", cfg, path, "--emit=metadata", "--error-format=json",
                                    "-o", dest / "refus.rmeta"], text=True, stderr=subprocess.PIPE)
            erreurs = [json.loads(x) for x in refus.stderr.splitlines()]
            codes = [x["code"]["code"] for x in erreurs if x.get("code") and x["level"] == "error"]
            if refus.returncode == 0 or codes != [code]:
                raise RuntimeError(refus.stderr)
            print(cpu, cfg, code, flush=True)
        subprocess.run(["lipo", "-verify_arch", mode, out], check=True)
        print(cpu, sha256(out.read_bytes()).hexdigest(), flush=True)
        subprocess.run(["/usr/bin/arch", "-" + mode, out, "--test-threads=1",
                        "--nocapture", "continuite_efi::"], check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
