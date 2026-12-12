# SPDX-License-Identifier: MIT
"""Relire le dialogue cuivre OEM RAM sur hôtes Darwin, sans privilège ni VM.

L'extrait s'arrête avant les accès MAC. L'état Consommee est une entrée de
test du suivi, sans qualification d'armement, d'IPC ni de restitution.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "ethernet_pci"))
from contexte_temp import repertoire


ESSAIS = r"""
    fn observer(d: &mut Dialogue) {
        let image = d.source.observer(false).unwrap();
        d.original = Some((d.source.epoque, image));
    }

    #[cfg(not(feature = "ethernet-oem-auto-ram"))]
    pub fn verifier() {
        for alx in [false, true] {
            for mode in [10, 15, 20] {
                let mut d = Dialogue::neuf(alx, mode);
                observer(&mut d);
                assert_eq!(d.applicable().is_some(), mode == 10);
            }
            let mut d = Dialogue::neuf(alx, 24);
            observer(&mut d);
            d.etape = Etape::Consommee;
            d.injecter(24, Some(1), false).unwrap();
            assert_eq!(d.suivre(1), Some(true));
            for _ in 0..2 {
                d.injecter(24, Some(2), false).unwrap();
                assert_eq!(d.suivre(1), Some(false));
            }
        }
        println!("fixe familles=2 refus_cent=2");
    }

    #[cfg(feature = "ethernet-oem-auto-ram")]
    pub fn verifier() {
        for nom in ["trames-tgp", "auto-inconnu-tgp", "auto-dix-inconnu", "auto-cent-tgp-alx", "auto-cent"] {
            assert!(Stimulus::scenario(nom.as_bytes(), false).is_none());
        }
        for suffixe in ["tgp", "alx"] {
            let creer = |nom: &str| {
                let nom = format!("auto-{nom}-{suffixe}");
                let (alx, mode, stimulus) = Stimulus::scenario(nom.as_bytes(), false).unwrap();
                assert_eq!(alx, suffixe == "alx");
                assert_eq!(Stimulus::scenario(nom.as_bytes(), true).is_some(), mode == 24);
                let mut d = Dialogue::automatique(alx, stimulus);
                observer(&mut d);
                (mode, d)
            };
            let plein = |mbits| Some(Lien::Actif { mbits, duplex: true });
            for (nom, attendu) in [("dix", 10), ("cent", 100), ("mille", 1000)] {
                let (_, mut d) = creer(nom);
                assert_eq!(d.applicable(), plein(attendu));
                assert!(d.revalider().is_some());
                d.source.transition(0).unwrap();
                d.source.transition(0x24).unwrap();
                assert!(d.revalider().is_none());
                assert!(d.applicable().is_none()); // mêmes mots, époque rompue
                let (_, mut d) = creer(nom);
                d.source.resolution ^= 1;
                assert!(d.revalider().is_none());
                let (_, mut d) = creer(nom);
                d.source.annonce ^= 0x40;
                assert!(d.revalider().is_none());
                let (_, mut d) = creer(nom);
                d.source.coupure = true;
                assert!(d.revalider().is_none());
            }
            for nom in ["vide", "resolution"] {
                let (_, mut d) = creer(nom);
                assert_eq!(d.applicable(), None);
                assert!(d.revalider().is_none());
            }
            for (nom, premier, suivant, epoque) in [
                ("descente", 1000, 100, 3),
                ("remontee", 100, 1000, 3),
                ("changement", 1000, 100, 2),
            ] {
                let (mode, mut d) = creer(nom);
                assert_eq!(d.applicable(), plein(premier));
                d.etape = Etape::Consommee;
                for rang in 1..=2 {
                    d.injecter(mode, Some(rang), false).unwrap();
                    assert_eq!(d.suivre(1), Some(true));
                }
                for _ in 0..2 {
                    d.injecter(mode, Some(3), false).unwrap();
                    assert_eq!(d.suivre(1), Some(false));
                }
                assert_eq!(d.suivre(1), Some(false));
                let mut reprise = d.succession().unwrap();
                assert_eq!(reprise.source.epoque, epoque);
                assert_eq!(reprise.applicable(), None);
                observer(&mut reprise);
                assert_eq!(reprise.applicable(), plein(suivant));
                assert!(reprise.revalider().is_some());
                assert!(reprise.succession().is_none());
            }
            let (mode, mut d) = creer("breve");
            d.etape = Etape::Consommee;
            d.injecter(mode, Some(3), false).unwrap();
            assert_eq!(d.suivre(1), Some(false));
            assert_eq!(d.suivre(1), Some(false));
            let (mode, mut d) = creer("due");
            d.etape = Etape::Consommee;
            d.injecter(mode, None, true).unwrap();
            assert_eq!(d.suivre(1), Some(false));
            let (_, mut d) = creer("mille");
            d.etape = Etape::Consommee;
            d.source.dernier_absent = true;
            assert_eq!(d.suivre(1), None);
        }
        println!("auto familles=2 modes=3 transitions=6");
    }
}
fn main() { dialogue::verifier(); }
"""


def source(sortie):
    fichier = ICI / "lien_oem.rs"
    texte = fichier.read_text()
    debut = "use core::cell::Cell;"
    fin = "    fn fermes(&self, f: &Fenetre)"
    if texte.count(debut) != 1 or texte.count(fin) != 1:
        raise ValueError("Revoir les bornes du dialogue de production")
    extrait = texte[texte.index(debut):texte.index(fin)]

    def chemin(m):
        p = (ICI / m[1]).resolve(strict=True)
        if ICI.parents[1] not in p.parents:
            raise ValueError(p)
        print(sha256(p.read_bytes()).hexdigest(), m[1])
        return "#[path = " + json.dumps(str(p), ensure_ascii=False) + "]"

    code, n = re.subn(r'#\[path = "([^"]+)"\]', chemin, extrait)
    if n != 7:
        raise ValueError("Revoir les dépendances du dialogue")
    rust = sortie / "dialogue.rs"
    rust.write_text(
        '#![allow(dead_code)]\n'
        'mod hal { pub fn log(a: std::fmt::Arguments) { println!("{a}"); } }\n'
        'mod dialogue {\n' + code + '}\n' + ESSAIS
    )
    ids = ICI.parents[1] / "user/ethernet-pci/identifiants.rs"
    print(sha256(ids.read_bytes()).hexdigest(), ids.name)
    print(sha256(fichier.read_bytes()).hexdigest(), fichier.name)
    print(sha256(rust.read_bytes()).hexdigest(), rust.name, flush=True)
    return rust


def verifier(sortie):
    rust = source(sortie)
    rustc = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    env = dict(os.environ, TMPDIR=str(sortie))
    subprocess.run([rustc, "-Vv"], env=env, check=True)
    for cpu, mode in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        for profil in ("fixe", "auto"):
            exe = sortie / f"{cpu}-{profil}"
            args = [rustc, "--edition=2024", "-Dwarnings", "-Coverflow-checks=yes",
                    "--target", cpu + "-apple-darwin"]
            if profil == "auto":
                args.extend(["--cfg", 'feature="ethernet-oem-auto-ram"'])
            subprocess.run([*args, rust, "-o", exe], env=env, check=True)
            print(sha256(exe.read_bytes()).hexdigest(), exe.name, flush=True)
            subprocess.run(["/usr/bin/arch", mode, exe], env=env, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path)
    verifier(repertoire(parser.parse_args().sortie, neuf=True))
