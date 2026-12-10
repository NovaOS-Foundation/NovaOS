// SPDX-License-Identifier: MIT
//! Réponses du courtier RAM. Adresses et retours fictifs, aucune restitution physique.
use ethernet_pci::{
    domaine::{Carte, Region, Sens::*},
    port::{
        Cycle, Port,
        remise_ram::{commande, retour},
    },
    selection::Profil::{self, *},
};
use ethernet_v1::Binding;

fn bail() -> Binding {
    Binding {
        boot: *b"LAB-PRIVE-RAM-01",
        port: 1,
        owner: 2,
        incarnation: 7,
        channel: 4,
        epoch: 7,
    }
}

fn cycle(p: Profil, b: Binding) -> Cycle {
    let r = |base, pages, sens| Region { base, pages, sens };
    let s = if p == AlxB0 { Lire } else { DescripteurMixte };
    let carte = Carte {
        tx: r(4096, 1, s),
        rx: r(8192, 1, s),
        retours: (p == AlxB0).then_some(r(12288, 1, Ecrire)),
        donnees_tx: r(0x100000, 128, Lire),
        donnees_rx: r(0x200000, 128, Ecrire),
    };
    let mut x = Port::ouvrir(p, b, carte, [2, 0, 0, 0, 0, 1], [2, 0, 0, 0, 0, 2], 0x88b5).unwrap();
    x.soumettre_anneaux(b, |_| true).unwrap();
    Cycle::prendre(x, b).unwrap()
}

#[test]
fn arret_exact_et_pret_non_solde() {
    let b = bail();
    for p in [I219Tgp, AlxB0] {
        let attendu: &[(u32, u32, u32)] = if p == I219Tgp {
            &[(0xd8, u32::MAX, u32::MAX), (0x100, 2, 0), (0x400, 2, 0)]
        } else {
            &[
                (0x1604, u32::MAX, 0),
                (0x15a0, 1 << 31, 0),
                (0x1590, 32, 0),
                (0x1480, 3, 0),
            ]
        };
        let mut ordre = [0u8; 128];
        ordre[0] = 8;
        ordre[8..16].copy_from_slice(&7u64.to_le_bytes());
        for (z, (a, m, v)) in ordre[16..].chunks_exact_mut(12).zip(attendu) {
            z[..4].copy_from_slice(&a.to_le_bytes());
            z[4..8].copy_from_slice(&m.to_le_bytes());
            z[8..].copy_from_slice(&v.to_le_bytes());
        }
        let mut c = cycle(p, b);
        c.preter_rx(b).unwrap();
        let soldes = c.arreter_et_sceller_ram(b, |x| {
            assert_eq!(x, ordre);
            Ok::<_, ()>((x, 128))
        });
        assert_eq!(soldes, Ok(Some([0, 1])));
    }
}

#[test]
fn retour_incertain_ou_corrompu_aucun_solde() {
    for p in [I219Tgp, AlxB0] {
        let b = bail();
        for i in 0..128 {
            let r = cycle(p, b).arreter_et_sceller_ram(b, |mut x| {
                x[i] ^= 1;
                Ok::<_, ()>((x, 128))
            });
            assert_eq!(r, Ok(None), "octet {i}");
        }
        for n in [0, 127, 129, u64::MAX] {
            assert_eq!(
                cycle(p, b).arreter_et_sceller_ram(b, |x| Ok::<_, ()>((x, n))),
                Ok(None)
            );
        }
        assert_eq!(cycle(p, b).arreter_et_sceller_ram(b, |_| Err(17)), Err(17));
    }
}

#[test]
fn mauvais_titulaire_ou_epoque_aucun_appel() {
    let b = bail();
    for p in [I219Tgp, AlxB0] {
        for autre in [
            Binding { owner: 5, ..b },
            Binding { channel: 8, ..b },
            Binding {
                incarnation: 8,
                ..b
            },
            Binding { boot: [0; 16], ..b },
        ] {
            assert_eq!(
                cycle(p, b).arreter_et_sceller_ram::<()>(autre, |_| panic!()),
                Ok(None)
            );
        }
        let autre = Binding { epoch: 8, ..b };
        assert_eq!(
            cycle(p, autre).arreter_et_sceller_ram::<()>(autre, |_| panic!()),
            Ok(None)
        );
        assert!(commande(p, 0, None).is_none());
    }
    assert!(commande(I82574L, 7, None).is_none());
}

#[test]
fn echo_sans_drainage_local() {
    let b = bail();
    for p in [I219Tgp, AlxB0] {
        let mut c = cycle(p, b);
        c.signaler(b, 1, if p == I219Tgp { 0x81 } else { 0x18000 })
            .unwrap();
        assert_eq!(
            c.arreter_et_sceller_ram(b, |x| Ok::<_, ()>((x, 128))),
            Ok(None)
        );
    }
    let mut c = cycle(AlxB0, b);
    c.attendre_alx(b, 10, 12).unwrap();
    assert_eq!(
        c.arreter_et_sceller_ram(b, |x| Ok::<_, ()>((x, 128))),
        Ok(None)
    );
}

#[test]
fn limites_des_sorties_par_operation() {
    for op in 1..=9 {
        let mut d = [0u8; 128];
        d[0] = op;
        d[8] = 7;
        let mut z = d;
        if op == 1 {
            d[48] = 42;
            assert!(!retour(&d, &d, 128));
        }
        assert!(retour(&d, &z, 128));
        for i in 0..128 {
            z[i] ^= 1;
            let variable = match op {
                2 => i >= 16,
                4 => (24..32).contains(&i),
                6 => (24..28).contains(&i),
                _ => false,
            };
            assert_eq!(retour(&d, &z, 128), variable, "op {op}, octet {i}");
            z[i] ^= 1;
        }
    }
    let mut d = [0u8; 128];
    d[0] = 8;
    assert!(!retour(&d, &d, 128));
    d[8] = 1;
    d[2] = 1;
    assert!(!retour(&d, &d, 128));
    d[2] = 0;
    d[0] = 10;
    assert!(!retour(&d, &d, 128));
}
