// SPDX-License-Identifier: MIT
// Projection hôte. Les deux valeurs, le canal et le lecteur de pages sont
// fictifs. L'interpréteur de format et la liaison aval sont ceux du profil.
#![allow(dead_code)]

#[path = "../../../tests/vtd_natif/amont_bsp.rs"]
mod amont;
#[path = "../../../tests/efi_cooperation/liaison.rs"]
mod liaison;

mod hal {
    pub fn log(_: core::fmt::Arguments<'_>) {}
}

mod boot_id {
    pub fn current() -> Option<[u8; 16]> {
        Some([9; 16])
    }

    pub fn retirer_origine_ram() -> Result<[u8; 32], ()> {
        Ok([9; 32])
    }
}

fn pages(d: &liaison::Demande) -> ([u8; 4096], [u8; 4096]) {
    let c = liaison::Carte {
        cle: 17,
        taille: 240,
        pas: 48,
        version: 1,
        empreinte: [7; 32],
    };
    let (mut p, mut t) = ([0; 4096], [0; 4096]);
    liaison::emettre(&mut p, d, &c);
    liaison::temoin(&mut t, d, &c);
    liaison::signaler(&mut t);
    (p, t)
}

mod memory {
    pub mod firmware {
        pub mod remise_oem {
            use crate::{liaison, pages};

            pub fn importer(d: &liaison::Demande) -> Result<liaison::Import, &'static str> {
                let (p, t) = pages(d);
                liaison::verifier(d, &p, &t)
            }
        }
    }
}

#[test]
fn passage_compact_apres_lecture() {
    use core::mem::size_of;
    let passage = size_of::<amont::Passage>();
    let lien = size_of::<amont::Lien>();
    std::println!("BSP import={} passage={passage} lien={lien}", size_of::<liaison::Import>());
    assert!(passage <= 512 && lien <= 512);
}

#[test]
fn usage_education_et_reseau_distincts() {
    let edu: &[u8; 288] = include_bytes!(env!("RECU_EDU"));
    for famille in [1, 2] {
        let d = liaison::Demande {
            defi: [1; 16],
            generation: 1,
            famille,
            variante: 0,
            dxe: false,
            ouvertures: false,
            agents: false,
        };
        let (p, t) = pages(&d);
        let mut autre = [0; 4096];
        autre[..edu.len()].copy_from_slice(edu);
        assert!(liaison::verifier(&d, &p, &t).is_ok());
        for (a, b) in [(&autre, &t), (&p, &autre), (&autre, &autre)] {
            assert_eq!(liaison::verifier(&d, a, b).err(), Some("usage"));
        }
    }
}

fn entree(alx: bool) -> String {
    let (nom, famille) = if alx { ("alx", 2) } else { ("tgp", 1) };
    let defi = "01".repeat(16);
    format!("ethernet-oem-ram-amont-ok-{nom}:{defi}0100000000000000{famille:02x}00000000000000")
}

#[test]
fn tentative_definitive_meme_si_la_liaison_echoue() {
    for alx in [true, false] {
        let s = entree(alx);
        let mut p = amont::initialiser(s.as_bytes()).unwrap();
        assert!(p.paire());
        assert!(p.rattacher([7; 16], alx, 0xfed91000, 1, 1, 12).is_err());
        assert!(p.rattacher([9; 16], alx, 0xfed91000, 1, 1, 12).is_err());
        for fragment in [
            &s[..s.len() - 2],
            &format!("{s}00"),
            &s.replace("ok-", "sans-"),
        ] {
            assert!(amont::initialiser(fragment.as_bytes()).is_none());
        }
    }
}

#[test]
fn consommation_unique_et_identites_completes() {
    for alx in [true, false] {
        let pci = if alx {
            (0xe0a11969, 0x02000010)
        } else {
            (0x15fc8086, 0x02000020)
        };
        for erreur in 0..=6 {
            let mut p = amont::initialiser(entree(alx).as_bytes()).unwrap();
            let lien = p.rattacher([9; 16], alx, 0xfed91000, 1, 1, 12).unwrap();
            assert!(p.rattacher([9; 16], alx, 0xfed91000, 1, 1, 12).is_err());
            let mut longue = lien.longue();
            let mut courte = [9; 16];
            let mut cible = pci;
            let (mut unite, mut pid, mut canal) = (0xfed91000, 1, 12);
            match erreur {
                1 => longue[31] ^= 1,
                2 => courte[15] ^= 1,
                3 => cible.1 ^= 1,
                4 => unite ^= 4096,
                5 => pid += 1,
                6 => canal += 1,
                _ => (),
            }
            assert!(!lien.consomme());
            assert_eq!(
                lien.consommer(courte, longue, cible, unite, pid, canal),
                erreur == 0
            );
            assert!(lien.consomme());
            assert!(!lien.consommer([9; 16], lien.longue(), pci, 0xfed91000, 1, 12));
        }
    }
}
