# SPDX-License-Identifier: MIT
"""Ajouter seulement les tests D5 au module privé d’origine, sous OS-build."""
from pathlib import Path
from hashlib import sha256
import os
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
import reservation as r

dest = Path(sys.argv[1])
dest.mkdir()
r.module(dest)
original = r.DMA / "port_oem.rs"
copie = dest / original.relative_to(r.NOVA)
copie.parent.mkdir(parents=True)
marque = "    #[test]\n    fn veto_gestion_titre_et_alimentation()"
texte = original.read_text()
assert texte.count(marque) == 1
assert sha256(original.read_bytes()).hexdigest() == "43031978cd66237bf44fe945bf64d222c858855882b6364d9d29ca172d75f413"
nouveau = Path(sys.argv[2]).read_text()
debut = nouveau.index("    #[test]\n    fn d5_irq_pci_sous_masque_avant_liaison()")
sondes = nouveau[debut:nouveau.index(marque, debut)]
assert sondes.count("#[test]") == 5
print("Sondes", sha256(sondes.encode()).hexdigest(), flush=True)
copie.write_text(texte.replace(marque, sondes + marque))
pilote = dest / "user/ethernet-pci"
pilote.mkdir(parents=True)
for nom in ("lecture_bornee.rs", "selection.rs", "identifiants.rs"):
    shutil.copyfile(r.NOVA / "user/ethernet-pci" / nom, pilote / nom)
f = dest / "banc.rs"
contenu = f.read_text()
assert contenu.count(str(original)) == 1
f.write_text(contenu.replace(str(original), str(copie)))
for cpu, mode in (("aarch64", "arm64"), ("x86_64", "x86_64")):
    deps = dest / ("deps-" + cpu)
    deps.mkdir()
    rust = [os.environ["RUSTC"], "--edition=2024", "--target", cpu + "-apple-darwin",
            "-Dwarnings", "-Coverflow-checks=yes", "-O", "-L", "dependency=" + str(deps)]
    for nom, src in (("novaos_vtd_multi", "boot/diagnostic-5u/lib.rs"),
                     ("ethernet_v1", "tests/ethernet_v1/lib.rs"),
                     ("ethernet_pci", "user/ethernet-pci/lib.rs"),
                     ("oracle_nic", "tests/ethernet_pci/modele.rs")):
        fichier = deps / ("lib" + nom + ".rlib")
        subprocess.run([*rust, "--crate-name", nom, "--crate-type=rlib",
                        r.NOVA / src, "-o", fichier], check=True)
        rust.extend(["--extern", nom + "=" + str(fichier)])
    exe = dest / cpu
    subprocess.run([*rust, "--test", f, "-o", exe], check=True)
    subprocess.run(["lipo", "-verify_arch", mode, exe], check=True)
    res = subprocess.run(["/usr/bin/arch", "-" + mode, exe, "--test-threads=1", "::d5_"],
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(cpu, res.stdout, flush=True)
    assert res.returncode == 101 and "1 passed; 4 failed" in res.stdout
    assert "SWFLAG perdu pendant la lecture de repos" in res.stdout
    assert res.stdout.count("bornes=7 rendu=Some(())") == 3
    assert "d5_selection_et_etat_courant_tgp ... ok" in res.stdout
