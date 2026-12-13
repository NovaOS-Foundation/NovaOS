// SPDX-License-Identifier: MIT
//! Régression du texte P25-2/2B sur le même jeu fictif avant et après
//! le raccord. Les photos et les identités des PC n'interviennent pas ici.
#![cfg(all(test, not(target_os = "uefi")))]
extern crate alloc;
use p252::*;

#[cfg(integre)]
#[path = "../../boot/passif-gestion/src/raccord.rs"]
mod raccord;

mod rendu {
    // Réutiliser les données de l'édition examinée. Les tests de la
    // bibliothèque sont exécutés séparément par cargo.
    include!(env!("P25_CAS"));

    #[test]
    fn ecrans() {
        let mut sortie = Vec::new();
        let pcs: &[&str] = if cfg!(feature = "complement") {
            &["D"]
        } else {
            &["D", "M"]
        };
        for pc in pcs {
            for variante in 0..4 {
                let (mut b, mut v) = cas();
                b.proto
                    .extend([(4, DB), (11, DB), (5, LI), (12, LI), (3, DP), (7, DP)]);
                match variante {
                    0 => (),
                    1 => {
                        b.lignes.insert(Ligne {
                            n: 12,
                            ..l(2, PCI, 9, 0, 1)
                        });
                    }
                    2 => {
                        b.proto.insert((9, DB));
                        v.bindings.insert(
                            9,
                            Binding {
                                declare: 9,
                                ..v.bindings[&4].clone()
                            },
                        );
                        b.lignes.insert(l(3, DP, 9, 7, 8));
                    }
                    3 => {
                        // Dépasser le nombre de lignes d'une édition standard.
                        let n = MAX_PAGES * LIGNES + 1;
                        for h in 13..13 + n {
                            b.handles.insert(h);
                            b.proto.insert((h, DP));
                            b.lignes.insert(l(3, DP, 4, h, 8));
                        }
                    }
                    _ => unreachable!(),
                }
                #[cfg(integre)]
                let texte = raccord::observer_puis_rapport(&b, 2, &v, 10, pc, "SS").1;
                #[cfg(all(not(integre), feature = "complement"))]
                let texte = complement::rapport(&b, 2, &v, pc, "SS");
                #[cfg(all(not(integre), not(feature = "complement")))]
                let texte = rapport(&b, 2, &v, pc, "SS");
                let mut lignes = texte.expect("rapport de la fixture");
                // Comparer les lignes avant et après la borne d'écran. Les
                // deux marqueurs constants remplacent uniquement l'habillage.
                lignes.insert(1, "SEG".into());
                lignes.push("FIN".into());
                sortie.push(format!("{} {} {}", pc, variante, lignes.len()));
                sortie.extend(lignes.iter().cloned());
                #[cfg(feature = "complement")]
                complement::cadrer(&mut lignes);
                #[cfg(not(feature = "complement"))]
                {
                    let stop = borner(&mut lignes);
                    assert_eq!(stop, variante == 3);
                }
                sortie.push(format!("CADRAGE {}", lignes.len()));
                sortie.extend(lignes);
            }
        }
        let mut fichier = std::fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(std::env::var_os("P25_TEXTE").expect("sortie de test"))
            .unwrap();
        std::io::Write::write_all(&mut fichier, sortie.join("\n").as_bytes()).unwrap();
    }
}
