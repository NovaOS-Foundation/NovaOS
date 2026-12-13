// SPDX-License-Identifier: MIT
// Lecture d'un relevé figé uniquement. Il n'y a pas de BAR d'admission,
// de bail ou de titulaire de pages à comparer dans cette entrée.
use std::io::{self, Read};
use vtd::remise_plateforme::partage::{Exclusions, Fenetre, RegistresBar};
use vtd::{Adresse, Plage};

fn main() {
    let mut texte = String::new();
    io::stdin().read_to_string(&mut texte).unwrap();
    let mut valeurs = texte
        .split_ascii_whitespace()
        .map(|x| x.parse::<u64>().unwrap());
    let mut lire = || valeurs.next().expect("relevé incomplet");
    let adresse = Adresse {
        segment: lire().try_into().unwrap(),
        rid: lire().try_into().unwrap(),
    };
    let mots: [u32; 6] = std::array::from_fn(|_| lire().try_into().unwrap());
    let bar = Plage {
        debut: lire(),
        octets: lire(),
    };
    let r = RegistresBar {
        adresse,
        mots: &mots,
    };
    let bases = r.bases().unwrap();
    assert_eq!(bases[0], Some(bar.debut));
    assert_eq!(bases.iter().flatten().count(), 1);
    assert_eq!(mots[0] & 7, 4);
    assert!(bar.octets.is_power_of_two() && bar.debut % bar.octets == 0);
    for niveau in ["racine", "pont"] {
        let n = lire();
        let zones: Vec<_> = (0..n)
            .map(|_| Fenetre {
                pci: Plage {
                    debut: lire(),
                    octets: lire(),
                },
                cpu: lire(),
            })
            .collect();
        // 64 borne les calculs du format. Aucune largeur d'unité n'est déduite.
        assert!(Exclusions::verifier(&zones, u64::BITS as u8, bar).is_ok());
        let retrait: Vec<_> = zones
            .iter()
            .copied()
            .filter(|z| bar.debut < z.pci.debut || bar.debut - z.pci.debut >= z.pci.octets)
            .collect();
        assert_eq!(retrait.len() + 1, zones.len());
        assert!(Exclusions::verifier(&retrait, u64::BITS as u8, bar).is_err());
        println!("R05 {niveau} fenetres={n} couverture=1 omission=refus");
    }
    assert!(valeurs.next().is_none());
    println!(
        "R05 BAR0 mots=6 bits=64 octets={} admission=absente",
        bar.octets
    );
}
