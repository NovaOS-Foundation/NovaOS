// SPDX-License-Identifier: MIT
//! Calcul hors ligne. Aucune adresse de cette pièce n'est déréférencée.
//! IOVA, incarnations, doubles bornes et réponses IPC de test sont fictives.
use ethernet_pci::{
    domaine::{Carte, Region, Sens::*},
    port::{Cycle, Etat, Port},
    registres::{Ecriture, implantation::*},
    selection::Profil::{self, *},
    silicium::Erreur,
};
use ethernet_v1::Binding;

const D: Implantation = Implantation {
    id: 0x15fc8086,
    classe_revision: 0x02000020,
    compagnon: (0xa0828086, 0x06010020),
    base: 0x84400000,
    taille: 0x20000,
    decodeur: Decodeur::Tgp { lgmr: 0 },
};
const M: Implantation = Implantation {
    id: 0xe0a11969,
    classe_revision: 0x02000010,
    compagnon: (0xa1138086, 0x060400f1),
    base: 0xdf100000,
    taille: 0x40000,
    decodeur: Decodeur::Alx {
        pont_3c: 0x001004ff,
        entete: 0x000f0011,
        table: 0x2000,
        pba: 0x3000,
    },
};
fn bail() -> Binding {
    Binding {
        boot: *b"LAB-PRIVE-RAM-01",
        port: 1,
        owner: 2,
        incarnation: 3,
        channel: 4,
        epoch: 5,
    }
}
fn carte(p: Profil) -> Carte {
    let r = |base, pages, sens| Region { base, pages, sens };
    let s = if p == AlxB0 { Lire } else { DescripteurMixte };
    Carte {
        tx: r(4096, 1, s),
        rx: r(8192, 1, s),
        retours: (p == AlxB0).then_some(r(12288, 1, Ecrire)),
        donnees_tx: r(0x100000, 128, Lire),
        donnees_rx: r(0x200000, 128, Ecrire),
    }
}
fn port(p: Profil) -> Port {
    Port::ouvrir(
        p,
        bail(),
        carte(p),
        [2, 0, 0, 0, 0, 1],
        [2, 0, 0, 0, 0, 2],
        0x88b5,
    )
    .unwrap()
}
fn lot(p: Profil) -> [Ecriture; 10] {
    let mut v = None;
    let mut x = port(p);
    x.soumettre_anneaux(bail(), |e| {
        assert!(v.replace(*e).is_none());
        true
    })
    .unwrap();
    assert!(x.soumettre_anneaux(bail(), |_| panic!()).is_err());
    assert!(Cycle::prendre(x, bail()).is_ok());
    v.unwrap()
}
fn plan(p: Profil, x: Implantation) -> Result<Empreinte, Refus> {
    verifier(p, [x, x], &carte(p), &lot(p))
}
#[test]
fn plans_conditionnels() {
    assert_eq!(
        plan(I219Tgp, D),
        Ok(Empreinte {
            pages: 0x2d,
            exclusions_msix: None
        })
    );
    assert_eq!(
        plan(AlxB0, M),
        Ok(Empreinte {
            pages: 2,
            exclusions_msix: Some([(0x2000, 0x2100), (0x3000, 0x3008)])
        })
    );
}
#[test]
fn fil_inchange() {
    for p in [I219Tgp, AlxB0] {
        let mut x = port(p);
        for (i, e) in lot(p).iter().enumerate() {
            assert_eq!(x.configuration_anneaux(bail(), i), Ok(Some(*e)));
        }
        assert_eq!(x.configuration_anneaux(bail(), 10), Ok(None));
        assert!(Cycle::prendre(x, bail()).is_ok());
    }
}
#[test]
fn echec_sans_reprise_partielle() {
    for p in [I219Tgp, AlxB0] {
        let mut x = port(p);
        let mut autre = bail();
        autre.incarnation += 1;
        assert_eq!(
            x.soumettre_anneaux(autre, |_| panic!()),
            Err(Erreur::Liaison)
        );
        let mut appels = 0;
        assert_eq!(
            x.soumettre_anneaux(bail(), |_| {
                appels += 1;
                false
            }),
            Err(Erreur::Quarantaine)
        );
        assert_eq!(appels, 1);
        assert!(x.configuration_anneaux(bail(), 0).is_err());
        assert!(x.soumettre_anneaux(bail(), |_| panic!()).is_err());
        assert_eq!(x.retirer(bail()), Ok(Etat::Quarantaine));
        assert!(Cycle::prendre(x, bail()).is_err());
        let mut y = port(p);
        y.configuration_anneaux(bail(), 0).unwrap();
        assert!(y.soumettre_anneaux(bail(), |_| panic!()).is_err());
    }
}
#[test]
fn propositions_exactes() {
    for (p, x) in [(I219Tgp, D), (AlxB0, M)] {
        let bon = lot(p);
        let refuse =
            |v: &[Ecriture]| assert_eq!(verifier(p, [x, x], &carte(p), v), Err(Refus::Anneaux));
        for n in 0..10 {
            refuse(&bon[..n]);
            for champ in 0..3 {
                let mut v = bon;
                match champ {
                    0 => v[n].offset ^= 4,
                    1 => v[n].bits = 16,
                    _ => v[n].valeur ^= 1,
                }
                refuse(&v);
            }
        }
        let mut inv = bon;
        inv.swap(0, 1);
        refuse(&inv);
        let mut long = bon.to_vec();
        long.push(bon[0]);
        refuse(&long);
        let mut autre = carte(p);
        autre.tx.base = 0x8000;
        assert_eq!(verifier(p, [x, x], &autre, &bon), Err(Refus::Anneaux));
        autre.tx.base = autre.rx.base;
        assert_eq!(verifier(p, [x, x], &autre, &bon), Err(Refus::Anneaux));
    }
}
#[test]
fn identites_et_bornes() {
    for (p, x) in [(I219Tgp, D), (AlxB0, M)] {
        for y in [
            Implantation { id: x.id ^ 1, ..x },
            Implantation {
                classe_revision: x.classe_revision ^ 1,
                ..x
            },
            Implantation {
                compagnon: (0, 0),
                ..x
            },
        ] {
            assert_eq!(plan(p, y), Err(Refus::Identite));
        }
        for base in [0, x.base + 4096, u64::MAX - x.taille + 1] {
            assert_eq!(plan(p, Implantation { base, ..x }), Err(Refus::Bar));
        }
        for taille in [0, 4096, x.taille - 1, x.taille * 2] {
            assert_eq!(plan(p, Implantation { taille, ..x }), Err(Refus::Bar));
        }
        assert_eq!(
            verifier(
                p,
                [
                    x,
                    Implantation {
                        base: x.base + x.taille,
                        ..x
                    }
                ],
                &carte(p),
                &lot(p)
            ),
            Err(Refus::Instable)
        );
    }
    assert_eq!(plan(AlxB0, D), Err(Refus::Identite));
    assert_eq!(plan(I219Tgp, M), Err(Refus::Identite));
    assert_eq!(
        verifier(I82574L, [D, D], &carte(I219Tgp), &[]),
        Err(Refus::Identite)
    );
}
#[test]
fn decodeur_entier() {
    let f = |lgmr| {
        plan(
            I219Tgp,
            Implantation {
                decodeur: Decodeur::Tgp { lgmr },
                ..D
            },
        )
    };
    for v in [0x84400001, 0x84410001] {
        assert_eq!(f(v), Err(Refus::ConflitLgmr));
    }
    for v in [0x843f0001, 0x84420001, 0x84400000, 0xffff0001] {
        assert!(f(v).is_ok());
    }
    for bit in 1..16 {
        assert_eq!(f(1 << bit), Err(Refus::Reserve));
    }
    assert_eq!(
        plan(
            I219Tgp,
            Implantation {
                base: 1u64 << 32,
                ..D
            }
        ),
        Err(Refus::Bar)
    );
}
#[test]
fn pages_et_limites_msix() {
    use Refus::*;
    let f = |pont_3c, entete, table, pba| {
        plan(
            AlxB0,
            Implantation {
                decodeur: Decodeur::Alx {
                    pont_3c,
                    entete,
                    table,
                    pba,
                },
                ..M
            },
        )
    };
    let g = |t, p| f(0x001004ff, 0xf0011, t, p);
    assert_eq!(f(0x005004ff, 0xf0011, 8192, 12288), Err(Pont));
    for e in [0x800f0011, 0xe0011, 0xf0010] {
        assert_eq!(f(0x001004ff, e, 8192, 12288), Err(Capacite));
    }
    for i in 1..8 {
        assert_eq!(g(8192 + i, 12288), Err(Bir));
        assert_eq!(g(8192, 12288 + i), Err(Bir));
    }
    for (t, p) in [
        (0xf08, 12288),
        (0x1ff8, 12288),
        (8192, 0x1000),
        (8192, 0x1ff8),
    ] {
        assert_eq!(g(t, p), Err(PageInterruptions));
    }
    assert!(g(0xf00, 0x2000).is_ok());
    assert!(g(0x2000, 0xff8).is_ok());
    assert_eq!(g(8192, 0x20f8), Err(Chevauchement));
    assert!(g(8192, 0x2100).is_ok());
    assert!(g(0x3ff00, 0x3f000).is_ok());
    assert!(g(8192, 0x3fff8).is_ok());
    assert_eq!(g(0xfffffff8, 12288), Err(HorsBar));
    assert_eq!(g(8192, 0x40000), Err(HorsBar));
}

#[test]
fn rapprochement_des_transcriptions() {
    // Recomposer avec le formateur historique. Les handles sont fictifs et
    // invisibles. Cette comparaison ne mesure aucun agent ni le binaire démarré.
    use sonde::{Dossier, Ouverts, Photo};
    for (x, commande, total, texte) in [
        (D, 0x00100006, 43, include_str!("D.txt")),
        (M, 0x00100007, 15, include_str!("M.txt")),
    ] {
        let mut ouverts = Ouverts::default();
        ouverts.total = total;
        ouverts.pilote = 1;
        ouverts.enfant = 1;
        ouverts.racine.ajouter(1, 1, 8, 1, 2, 3).unwrap();
        let dossier = match x.decodeur {
            Decodeur::Tgp { lgmr } => {
                assert_eq!(x.base, 0x84400000);
                Dossier::D { lgmr }
            }
            Decodeur::Alx {
                pont_3c,
                entete,
                table,
                pba,
            } => {
                assert_eq!((x.base, entete), (0xdf100000, 0xf0011));
                Dossier::M {
                    pont: pont_3c,
                    table,
                    pba,
                }
            }
        };
        let mut rendu = String::from("NOVAOS P25-1 PASSIF / ARRET DEMANDE APRES 90 S\n");
        sonde::afficher(
            &mut rendu,
            Ok(Photo {
                dossier,
                commande,
                ouverts,
            }),
        )
        .unwrap();
        assert_eq!(rendu, texte);
        assert_ne!(commande & 4, 0); // BME observé, incompatible avec la prise fermée.
        assert_ne!(commande & 7, 2);
        assert_eq!(commande & 0x400, 0);
    }
}
