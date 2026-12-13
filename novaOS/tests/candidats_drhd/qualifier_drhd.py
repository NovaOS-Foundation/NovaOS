#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Relier les deux parcours hôtes sans modifier leurs sources ni construire de PE."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys

ICI = Path(__file__).resolve().parent
NOVA = Path.cwd() / "novaOS"
R = NOVA / "boot/dynabook-remise"
A = NOVA / "boot/preparation-a8"
K = NOVA / "kernel/src"
sys.path.insert(0, str(R))
from qualifier import entetes, verifier, empreinte

VERROU = "1125e002c50faa0c605ce2cf6ac429963b076989"


def chemins(source, origine):
    # Seuls les attributs de localisation sont réécrits dans l'unité
    # de compilation jetable. Les modules pointent vers l'assemblage.
    def chemin(m):
        p = (origine / m[1]).resolve(strict=True)
        verifier(p.is_relative_to(NOVA), "Référence hors assemblage")
        return "#[path=" + json.dumps(str(p),ensure_ascii=False) + "]"
    return re.sub(r'#\[path\s*=\s*"([^"]+)"\]', chemin, source)


def programme(o):
    racine = (A / "parcours_natif_tests.rs").read_text()
    fichier = K / "memory/mmio_passif.rs"
    # Une révision distincte demande une nouvelle revue des appels privés.
    verifier(empreinte(fichier)=="34b2381590456c7cfc4b7de07eb11e0d8af009af7ed023b48e7a254129b79b10" and
             empreinte(K/"hardware/physical_dma/lecture.rs")=="e03ffac2193cc2dd4265e778d2883ec565be6df390dfd4fabb367e10324b5e02" and
             empreinte(A/"parcours_natif_tests.rs")=="2ee0d71d845309580592a569e82eb38767685b07d1fa86b3e0fee0f289ef5628",
             "Révision du lecteur ou du banc")
    module = fichier.read_text()
    # Un seul sous-module de test privé, accès aux méthodes pures.
    # Aucune modification de visibilité ou de corps dans le fournisseur.
    contenu = chemins(module, fichier.parent)
    sortie = o / "mmio.rs"
    sortie.write_text(contenu + '\n#[path=' + json.dumps(str(ICI / "candidats.rs"),ensure_ascii=False)
                      + ']\nmod candidats;\n')
    with sortie.open("a") as f:
        f.write('#[path=' + json.dumps(str(ICI / "controle.rs"),ensure_ascii=False)
                + ']\nmod controle;\n')
    racine = chemins(racine, A)
    chemin = json.dumps(str(fichier),ensure_ascii=False)
    verifier(racine.count(chemin) == 1, "Module MMIO")
    racine = racine.replace(chemin, json.dumps(str(sortie),ensure_ascii=False))
    for nom in ("garde_tas", "remise_mac_tests", "rapport", "annexe_optique", "passe_nvme"):
        p = A / (nom + ".rs")
        motif = r'(?m)^((?:pub\(crate\) )?mod ' + nom + ';)$'
        racine, n = re.subn(motif, '#[path='+json.dumps(str(p),ensure_ascii=False)+r']\n\1',racine)
        verifier(n == 1,"Module " + nom)
    (o / "racine.rs").write_text(racine)
    for f in (fichier, K / "hardware/physical_dma/lecture.rs", A / "parcours_natif_tests.rs",
              A / "ressources_natives.rs", A / "apertures.rs", A / "decodeurs.rs",
              R / "inventaire.h", R / "pages_boot.h", R / "essai.c"):
        print(empreinte(f), f.relative_to(NOVA),flush=True)


def main(o, limine):
    verifier(sys.platform == "darwin" and o.resolve()==o and o.parent==NOVA.parents[1]/"OS-build"
             and o.parents[3].name=="OS-build" and o.parents[2].name=="NovaOS","Temporaire Darwin")
    recu = json.loads((NOVA.parent / "components/.novacoreutils.json").read_text())
    verifier(len(recu)==10 and recu["novaKernel"]["commit"] == VERROU, "Fournisseur")
    verifier(shutil.disk_usage(o.parent).free > 31 * 2**30, "Réserve")
    o.mkdir(mode=0o700)
    entetes(limine,o / "inc")
    programme(o)
    for cpu, mode in (("aarch64","arm64"),("x86_64","x86_64")):
        verifier(shutil.disk_usage(o).free > 31 * 2**30, "Réserve")
        cible = cpu+"-apple-darwin"
        objet = o / ("passe-"+mode+".o")
        exe = o / ("lecture-"+mode)
        sp.run(["/usr/bin/clang","-arch",mode,"-std=c17","-Wall","-Wextra","-Werror",
                "-O2","-UNDEBUG","-DNOVA_DYNABOOK_REMISE_V1=1","-I",R,"-isystem",o/"inc",
                "-c",ICI/"passe.c","-o",objet],check=True)
        sp.run([os.environ["RUSTC"],"--edition=2024","--test",o/"racine.rs",
                "--target",cible,"-Dwarnings","-C",f"link-arg={objet}","-l","z",
                "-C","overflow-checks=yes","-o",exe],check=True)
        sp.run(["/usr/bin/lipo","-verify_arch",mode,exe],check=True)
        print(mode,empreinte(exe),flush=True)
        with (o / mode).open("xb") as f:
            sp.run(["/usr/bin/arch","-"+mode,exe,"--test-threads=1","--nocapture",
                    "--exact","mmio::candidats::rapprocher"],stdout=f,check=True)
        log = (o / mode).read_bytes()
        verifier(b"1 passed; 0 failed" in log and b"DRHD 35 passes" in log, "Test non exécuté")
    def bilan(mode):
        return [s for s in (o / mode).read_text().splitlines() if s.startswith("DRHD ")]
    verifier(bilan("arm64") and bilan("arm64")==bilan("x86_64"),"Écart entre ISA")
    print(*bilan("arm64"),sep="\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
