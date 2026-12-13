// SPDX-License-Identifier: MIT
// Projection hôte. R05 et DMAR privée n'ont aucune époque commune établie.
use super::{Periode, origine, remise_froide};
use crate::amont::mmio::mac_passif::delegation::Etat as Gestion;
use remise_froide::partage_froid::Releve;
use std::io::Read;
use vtd_reelle::{Adresse, Fonction, Inventaire};

const NIC: Adresse = Adresse {
    segment: 0,
    rid: 0xfe,
};
const NVME: Adresse = Adresse {
    segment: 0,
    rid: 0x5800,
};

// Contre-épreuve sur l'ancienne entrée du laboratoire. Ces données fictives
// ne servent ni à renseigner le relevé privé ni à émettre un titre.
#[test]
fn pas_de_raccourci_vers_le_gel() {
    let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
    let mut d = origine(false, &carte);
    d.enfant.adresse = (0, 0, 0xfe);
    let gestion = Gestion {
        epoque: d.epoque,
        carte: &carte,
        pas: d.pas,
        enfant: d.enfant,
        concurrents: &[],
    };
    let periode = Periode::laboratoire();
    let mut piece = Some(periode.emettre(d).unwrap());
    let prise = remise_froide::prendre(&mut piece).unwrap();
    assert_eq!(
        prise.confronter(&gestion).err(),
        Some("perimetre partage requis")
    );
    assert!(remise_froide::prendre(&mut piece).is_err());
}

#[test]
#[ignore = "table privée transmise uniquement par perimetre_dynabook.py"]
fn deux_acquisitions_sans_origine() {
    let mut entree = std::io::stdin().lock();
    let mut taille = [0u8; 4];
    entree.read_exact(&mut taille).unwrap();
    let n = u32::from_le_bytes(taille);
    assert!((48..=16384).contains(&n));
    let mut dmar = vec![0; n as usize];
    entree.read_exact(&mut dmar).unwrap();
    assert_eq!(entree.read(&mut taille).unwrap(), 0);

    let (_, tgp) = include_str!("../ethernet_pci/population_partage.txt")
        .split_once("TGP\n")
        .unwrap();
    let mut bases = Vec::new();
    let mut fs = Vec::new();
    let mut affectations = Vec::new();
    let mut pci = None;
    let mut actifs = 0;
    for ligne in tgp.lines() {
        let w: Vec<_> = ligne.split_whitespace().collect();
        if let ["DRHD", b] = &w[..] {
            bases.push(u64::from_str_radix(b, 16).unwrap());
            continue;
        }
        let [sid, id, cr, bme, pont] = w[..] else {
            panic!("ligne R05")
        };
        let adresse = Adresse {
            segment: 0,
            rid: u16::from_str_radix(sid, 16).unwrap(),
        };
        let identite = (
            u32::from_str_radix(id, 16).unwrap(),
            u32::from_str_radix(cr, 16).unwrap(),
        );
        if adresse == NIC {
            assert!(pci.replace(identite).is_none());
        }
        if adresse == NVME {
            assert_eq!(identite, (0x0001_1e0f, 0x0108_0200));
        }
        let pont = (pont != "-").then(|| {
            let [p, a, z, haut] = u32::from_str_radix(pont, 16).unwrap().to_le_bytes();
            assert!(haut == 0 && u16::from(p) == adresse.rid >> 8 && p < a && a <= z);
            (a, z)
        });
        let unite = *bases.last().unwrap();
        affectations.push(unite);
        actifs += usize::from(unite == 0xfed9_1000 && bme == "1");
        fs.push(Fonction {
            adresse,
            titulaire: None,
            classe: identite.1 >> 8,
            pont,
        });
    }
    assert_eq!(pci, Some((0x15fc_8086, 0x0200_0020)));
    let mut couverture = vtd_reelle::decrire(&dmar, &fs).unwrap();
    couverture.unites.sort_unstable();
    assert_eq!(couverture.unites, bases);
    assert_eq!(couverture.affectations, affectations);
    assert_eq!(
        Inventaire::decouvrir_groupes(&[&dmar], &fs).err(),
        Some(vtd_reelle::Refus::Alias)
    );
    let releve = Releve {
        dmar: &dmar,
        fonctions: &fs,
        cible: NIC,
        nvme: NVME,
        pci,
        epoque: None,
    };
    let d = releve.examiner(None, None).unwrap();
    assert_eq!(
        (bases.len(), fs.len(), d.unite, d.fonctions, actifs),
        (4, 21, 0xfed9_1000, 18, 10)
    );
    assert_eq!((d.irq, d.reservations), (2, 0));
    assert!(!d.source && !d.alias);
    assert_eq!((d.couverture, d.nvme, d.epoque), (None, None, None));
    assert_eq!(d.motif(), Some("source de perimetre absente"));
    // Même rapprochement après permutation. Le diagnostic descriptif
    // requiert lui aussi un vrai voisin de la classe attendue.
    let mut copie = fs.clone();
    copie.reverse();
    let relire = |liste: &[Fonction]| {
        Releve {
            fonctions: liste,
            ..releve
        }
        .examiner(None, None)
    };
    assert_eq!(relire(&copie).unwrap(), d);
    copie.retain(|f| f.adresse != NVME);
    assert_eq!(relire(&copie), Err(vtd_reelle::Refus::Stockage));
    assert_eq!(relire(&fs).unwrap(), d);
    println!(
        "TGP archives DRHD={} fonctions={} unite={:x} partage={} BME={} IRQ={} RMRR={} source={} alias={} couverture={:?} NVMe={:?} epoque={:?} refus={:?}",
        bases.len(),
        fs.len(),
        d.unite,
        d.fonctions,
        actifs,
        d.irq,
        d.reservations,
        d.source,
        d.alias,
        d.couverture,
        d.nvme,
        d.epoque,
        d.motif()
    );
}
