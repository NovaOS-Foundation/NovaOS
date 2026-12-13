// SPDX-License-Identifier: MIT
//! Projection hôte uniquement. Bus et pièces synthétiques, aucune entrée PC.
//! Même bus de lecture bornée que parcours_natif_tests, fenêtre isolée par SERIE.
#![cfg(test)]
use super::*;
use mmio::mac_passif::{RemiseMac, delegation::*};
use std::cell::Cell;

type R = Result<(), &'static str>;
const BASE: u64 = 0x8000_0000;
const N: u64 = 0x20000;
const RACINE: (u64, u64) = (0x6a00_0000, 0x1a42_0000);
const UNITE: u64 = 0xfed9_1000;
const EPOQUE: Epoque = Epoque {
    boot: [
        13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1,
    ],
    generation: 1,
    cle_efi: 40,
    producteur: [3; 32],
};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Cas {
    #[cfg(prise_froide)]
    Froid(Variante),
    Nominal,
    Parent,
    Segment,
    Fonction,
    Longueur,
    DernierePage,
    EfiDernierePage,
    OriginePi,
    CachePi,
    AutreTitre,
    AutreBoot,
    AutreCarte,
    AutrePeriode,
    AutreUnite,
    SansTransfert,
    Passif,
    BootEncoreActif,
    AgentPersistant,
    Bme,
    Intx,
    Msi,
    PerteAuRetour,
    Restauration,
    PasEfi,
    CarteFinale,
    VetoAuRetour,
}

pub(crate) fn exercer(alx: bool, action: impl FnOnce(&RemiseMac<'_>) -> R) -> R {
    projection(alx, Cas::Nominal, None, |_| Ok(()), |(), m| action(m))
}

#[cfg(remise_fermee)]
pub(crate) fn avec_unite<T>(
    alx: bool,
    registres: [u64; 8],
    preparer: impl FnOnce(&Etat<'_>) -> Result<T, &'static str>,
    action: impl FnOnce(T, &RemiseMac<'_>) -> R,
) -> R {
    projection(alx, Cas::Nominal, Some(registres), preparer, action)
}

#[cfg(prise_froide)]
#[derive(Clone, Copy, PartialEq, Debug)]
pub(crate) enum Variante {
    Conforme,
    SansGel,
    Concurrent,
    DernierePage,
    Manque(u8),
    EpoqueRetour,
}

#[cfg(prise_froide)]
pub(crate) fn sans_acces<T>(
    alx: bool,
    registres: [u64; 8],
    variante: Variante,
    preparer: impl FnOnce(&Etat<'_>) -> Result<T, &'static str>,
    action: impl FnOnce(T, &mmio::mac_passif::TitreFroid<'_>) -> R,
) -> R {
    projeter(
        alx,
        Cas::Froid(variante),
        Some(registres),
        preparer,
        |p, constat| match constat {
            Constat::Froid(titre) => action(p, titre),
            Constat::Lu(_) => Err("lecture inattendue"),
        },
    )
}

fn projection<T>(
    alx: bool,
    cas: Cas,
    registres: Option<[u64; 8]>,
    preparer: impl FnOnce(&Etat<'_>) -> Result<T, &'static str>,
    action: impl FnOnce(T, &RemiseMac<'_>) -> R,
) -> R {
    projeter(alx, cas, registres, preparer, |p, constat| match constat {
        Constat::Lu(mac) => action(p, mac),
        #[cfg(prise_froide)]
        Constat::Froid(_) => Err("lecture MAC manquante"),
    })
}

enum Constat<'a, 'b> {
    Lu(&'a RemiseMac<'b>),
    #[cfg(prise_froide)]
    Froid(&'a mmio::mac_passif::TitreFroid<'b>),
}

fn projeter<T>(
    alx: bool,
    cas: Cas,
    registres: Option<[u64; 8]>,
    preparer: impl FnOnce(&Etat<'_>) -> Result<T, &'static str>,
    action: impl FnOnce(T, Constat<'_, '_>) -> R,
) -> R {
    let _g = SERIE.lock().unwrap();
    // Les deux profils sont énumérés séparément sur la même topologie fictive.
    let h = fonction(0, 0x9a148086, 0x06000001);
    let spi = fonction(253, 0xa0a48086, 0x0c800020);
    let mac = if alx {
        fonction(8, 0xe0a1_1969, 0x0200_0010)
    } else {
        fonction(8, 0x15fc_8086, 0x0200_0020)
    };
    let fs = [h, spi, mac];
    let enfant = Enfant {
        racine: RACINE,
        bar: (BASE, N),
        adresse: (0, 0, 8),
        ident: mac.ident,
        classe: mac.classe,
    };
    let ecam = 0xc0000000;
    let mch = 0xfedc0000;
    let cfg = ecam + (8 << 12);
    let spi_cfg = ecam + (253 << 12);
    let cmd = match cas {
        Cas::Bme => 0x406,
        Cas::Intx => 2,
        _ => 0x402,
    };
    let mut b = Bus {
        ecam,
        ..Default::default()
    };
    for (p, v) in [
        (ecam, h.ident.into()),
        (ecam + 8, h.classe.into()),
        (ecam + 0x40, 0xfeda1001),
        (ecam + 0x48, mch + 1),
        (ecam + 0x60, ecam + 1),
        (ecam + 0x68, 0xfeda0001),
        (ecam + 0xe0, 0xf2006410 << 32),
        (ecam + 0xb8, 0x60000001 << 32),
        (mch + 0x7000, 0),
        (spi_cfg, u64::from(spi.ident) | (0x402 << 32)),
        (spi_cfg + 8, spi.classe.into()),
        (spi_cfg + 16, 0xfe010000),
        (cfg, u64::from(mac.ident) | ((0x100000 | cmd) << 32)),
        (cfg + 8, mac.classe.into()),
        (cfg + 16, BASE),
        (cfg + 48, 0xc8 << 32),
        (cfg + 0xc8, 0xc823d001),
        (
            cfg + 0xd0,
            if cas == Cas::Msi { 0x810005 } else { 0x800005 },
        ),
    ] {
        b.mot(p, v)
    }
    if alx {
        b.mot(BASE + 0x1000, 0);
    } else {
        b.mot(BASE, 0);
        b.mot(BASE + 0x5f00, 4096 << 32);
    }
    let unites = CouvertureDeclaree {
        unites: vec![0xfed90000, UNITE, 0xfed84000, 0xfed85000],
        reservations: vec![],
    };
    for (&p, off) in unites.unites.iter().zip([0x5400, 0x5410, 0x7888, 0x7890]) {
        b.mot(mch + off, p | 1);
        b.mot(p, 0x10);
        b.mot(p + 8, 0x1234);
        b.mot(p + 16, 10);
        b.mot(p + 32, 0xdead0000);
    }
    if let Some(registres) = registres {
        for (off, v) in [0, 8, 16, 24, 32, 48, 0x90, 0xb8]
            .into_iter()
            .zip(registres)
        {
            b.mot(UNITE + off, v);
        }
    }
    heap::M.with_borrow_mut(|m| m.space = b);
    let mut origines = vec![];
    let mut pci = vec![];
    for (base, n, champs) in [
        (0xfe010000, PAGE, [0, 0, 0, 253, 5, 6, 16, 0]),
        (RACINE.0, RACINE.1, [0, 0, 0, 0, 0, 4, 0, 0]),
        (BASE, N, [0, 0, 0, 8, 1, 1, 16, 0]),
    ] {
        origines.extend([base, base, n].map(u64::to_le_bytes).concat());
        origines.extend(champs);
        pci.extend([base, n].map(u64::to_le_bytes).concat());
    }
    let mut fixes = [0; 24];
    fixes[..8].copy_from_slice(&0xfe010000u64.to_le_bytes());
    fixes[8..12].copy_from_slice(&0xfe010000u32.to_le_bytes());
    fixes[12..14].copy_from_slice(&0x402u16.to_le_bytes());
    fixes[17] = 253;
    let registre = Registre::lire(&origines, &pci, &fixes, &fs).unwrap();
    let code = if cas == Cas::OriginePi { 33 } else { 4097 };
    let attr = if cas == Cas::CachePi { 8 } else { 1 };
    let faits = [
        RACINE.0,
        RACINE.1,
        0xc300000000026001,
        attr,
        3 | (code << 32),
    ]
    .map(u64::to_le_bytes)
    .concat();
    let ressources = Ressources {
        faits_pi: Some(&faits),
        pci: &pci,
        fixes: &pci[..16],
        plateforme: &[],
        interdits: &faits[..16],
        pi_complet: true,
        ecam_reserve: false,
        pont: Some((ecam + 1, mch + 1)),
    };
    let mut carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
    if cas == Cas::EfiDernierePage {
        carte.extend(
            [11, BASE + N - PAGE, 0, 1, 8]
                .map(u64::to_le_bytes)
                .concat(),
        );
    }
    let mcfg = [hardware::acpi::Ecam {
        base: ecam,
        segment: 0,
        first_bus: 0,
        last_bus: 88,
    }];
    let traces = mmio::Traces::default();
    let o = mmio::Observation {
        traces: &traces,
        carte: &carte,
        pas: 40,
        unites: &unites,
        ecam: &mcfg,
        ressources: Some(ressources),
        exclusions: &[],
        pairs: None,
        natif: Some(registre),
        fonctions: &fs,
    };
    let h = o.pont(&fs).unwrap();
    let inventaire = o.recenser(&h).unwrap();
    let mut photo = rapport::photo_decodeurs::Photo::default();
    let d = o.relever_decodeurs(&h, &mut photo).unwrap();
    let mut releve = [(UNITE, Err("lecture DRHD manquante"))];
    o.lot_drhd(Some(&h), Ok(d), &mut releve, |p| {
        (p == UNITE)
            .then_some(Portee::Defaut)
            .ok_or("portee inconnue")
    });
    releve[0].1.unwrap();
    let mut affectations = [UNITE; 3];
    if cas == Cas::AutreUnite {
        affectations[2] = unites.unites[0];
    }

    let conflit = [(BASE + N - 1, 1)];
    #[cfg(prise_froide)]
    let premier = [(BASE, PAGE)];
    let mut etat = Etat {
        epoque: EPOQUE,
        carte: &carte,
        pas: 40,
        enfant,
        concurrents: &[],
    };
    match cas {
        Cas::Parent => etat.enfant.racine.1 -= PAGE,
        Cas::Segment => etat.enfant.adresse.0 = 1,
        Cas::Fonction => etat.enfant.adresse.2 = 9,
        Cas::Longueur => etat.enfant.bar.1 /= 2,
        Cas::DernierePage => etat.concurrents = &conflit,
        #[cfg(prise_froide)]
        Cas::Froid(Variante::Concurrent) => etat.concurrents = &premier,
        #[cfg(prise_froide)]
        Cas::Froid(Variante::DernierePage) => etat.concurrents = &conflit,
        _ => (),
    }
    let epoque = Cell::new(EPOQUE);
    let courant = || Ok(epoque.get());
    let verifier = |condition, cible| {
        assert!(cible == enfant);
        #[cfg(prise_froide)]
        if let Cas::Froid(Variante::Manque(i)) = cas {
            let absente = [
                Protection::SortieServices,
                Protection::FinProducteurBoot,
                Protection::AgentsPersistantsExclus,
                Protection::MemoireContinue,
                Protection::RouteEtCacheExclusifs,
            ][usize::from(i)];
            if condition == absente {
                return Err("protection absente");
            }
        }
        match (condition, cas) {
            (Protection::FinProducteurBoot, Cas::BootEncoreActif)
            | (Protection::AgentsPersistantsExclus, Cas::AgentPersistant) => {
                Err("exclusion absente")
            }
            _ => Ok(epoque.get()),
        }
    };
    let mut autre = carte.clone();
    autre[0] ^= 1;
    let mut transferts = 0;
    let mut entrees = 0;
    let mut diagnostic = Vec::new();
    let pret = preparer(&etat).inspect_err(|_| {
        heap::M.with_borrow(|m| {
            assert!(m.space.presente.is_none());
            assert!(
                !m.space
                    .lectures
                    .iter()
                    .any(|p| (BASE..BASE + N).contains(p))
            );
        })
    })?;
    #[cfg(prise_froide)]
    if let Cas::Froid(variante) = cas {
        let resultat = o.avec_titre_froid(
            &h,
            d,
            &photo,
            inventaire.fonctions == fs.len(),
            etat,
            &affectations,
            &releve,
            |titre| {
                if variante == Variante::SansGel {
                    return Err("absence de gel");
                }
                // SAFETY: tous les faits sont confinés au bus hôte synthétique.
                Ok(unsafe { Gel::reprendre(titre, &courant, &verifier) })
            },
            |titre| {
                let r = action(pret, Constat::Froid(titre));
                if variante == Variante::EpoqueRetour {
                    epoque.set(Epoque {
                        generation: 2,
                        ..EPOQUE
                    });
                }
                r
            },
        );
        heap::M.with_borrow(|m| {
            assert!(m.space.presente.is_none());
            assert!(
                !m.space
                    .lectures
                    .iter()
                    .any(|p| (BASE..BASE + N).contains(p))
            );
        });
        return resultat;
    }
    let verdict = o.avec_remise_mac(
        &h,
        Ok(d),
        &photo,
        inventaire.fonctions == fs.len(),
        &mut diagnostic,
        (etat, &affectations, &releve),
        |mut titre| {
            transferts += 1;
            match cas {
                Cas::SansTransfert => return Err("absence de gel"),
                Cas::AutreTitre => titre.enfant.adresse.2 ^= 1,
                Cas::AutreBoot => titre.epoque.boot[31] ^= 1,
                Cas::AutreCarte => titre.carte = &autre,
                Cas::AutrePeriode => titre.epoque.generation += 1,
                _ => (),
            }
            // Seules des pages du bus de projection sont accessibles.
            Ok(unsafe {
                if cas == Cas::Passif {
                    Gel::recevoir(titre, &courant)
                } else {
                    Gel::reprendre(titre, &courant, &verifier)
                }
            })
        },
        |preuve| {
            entrees += 1;
            assert!(
                preuve.epoque() == EPOQUE && preuve.enfant() == enfant && preuve.unite() == UNITE
            );
            preuve.verifier_carte(&carte, 40)?;
            heap::M.with_borrow(|m| assert!(m.space.presente.is_none()));
            let r = action(pret, Constat::Lu(preuve));
            let perime = Epoque {
                generation: 2,
                ..EPOQUE
            };
            match cas {
                Cas::PerteAuRetour => epoque.set(perime),
                Cas::Restauration => {
                    epoque.set(perime);
                    assert!(preuve.verifier().is_err());
                    epoque.set(EPOQUE);
                    assert!(preuve.verifier().is_err());
                }
                Cas::CarteFinale => assert!(preuve.verifier_carte(&autre, 40).is_err()),
                Cas::PasEfi => assert!(preuve.verifier_carte(&carte, 48).is_err()),
                Cas::VetoAuRetour => traces.refus_pci.set(Some("veto de projection")),
                _ => (),
            }
            r
        },
    );
    let tardif = matches!(
        cas,
        Cas::Nominal
            | Cas::PerteAuRetour
            | Cas::Restauration
            | Cas::CarteFinale
            | Cas::PasEfi
            | Cas::VetoAuRetour
    );
    let transmis = !matches!(
        cas,
        Cas::Parent
            | Cas::Segment
            | Cas::Fonction
            | Cas::Longueur
            | Cas::DernierePage
            | Cas::EfiDernierePage
            | Cas::OriginePi
            | Cas::CachePi
            | Cas::AutreUnite
    );
    assert_eq!(transferts, usize::from(transmis), "{cas:?} {verdict:?}");
    assert_eq!(entrees, usize::from(tardif), "{cas:?} {verdict:?}");
    let pages = heap::M.with_borrow(|m| {
        assert!(m.space.presente.is_none());
        m.space
            .lectures
            .iter()
            .filter(|&&p| (BASE..BASE + N).contains(&p))
            .copied()
            .collect::<Vec<_>>()
    });
    let attendues = if !tardif {
        vec![]
    } else if alx {
        vec![BASE + 0x1000; 2]
    } else {
        vec![BASE, BASE + 0x5000, BASE, BASE + 0x5000]
    };
    assert_eq!(pages, attendues, "{cas:?} {verdict:?}");
    if std::env::var_os("NOVA_PREUVE_REMISE").is_some() {
        println!(
            "Remise-PI {} {cas:?} transferts={transferts} pages={pages:x?} appels={entrees} {verdict:?}",
            if alx { "ALX" } else { "TGP" }
        );
    }
    verdict
}

#[test]
fn transfert_uefi_cible_et_duree() {
    use Cas::*;
    for alx in [false, true] {
        exercer(alx, |p| p.verifier()).unwrap();
        for cas in [
            Parent,
            Segment,
            Fonction,
            Longueur,
            DernierePage,
            EfiDernierePage,
            OriginePi,
            CachePi,
            AutreTitre,
            AutreBoot,
            AutreCarte,
            AutrePeriode,
            AutreUnite,
            SansTransfert,
            Passif,
            BootEncoreActif,
            AgentPersistant,
            Bme,
            Intx,
            Msi,
            PerteAuRetour,
            Restauration,
            PasEfi,
            CarteFinale,
            VetoAuRetour,
        ] {
            let motif = match cas {
                Nominal => unreachable!(),
                #[cfg(prise_froide)]
                Froid(_) => unreachable!(),
                Parent | Longueur => "affectation du gestionnaire discordante",
                Segment | Fonction => "cible MAC absente",
                DernierePage => "titre concurrent",
                EfiDernierePage => "cache EFI autre que UC seul",
                OriginePi | CachePi => "parent PI ambigu, inconnu ou non UC",
                AutreTitre | AutreBoot | AutreCarte | AutrePeriode => {
                    "transfert du gestionnaire discordant"
                }
                AutreUnite => "DRHD de la cible MAC absente ou ambigue",
                SansTransfert => "absence de gel",
                Passif => "remise native absente",
                BootEncoreActif | AgentPersistant => "exclusion absente",
                Bme | Intx | Msi => "configuration PCI non fermee",
                PerteAuRetour | Restauration => "delegation ou carte EFI changee",
                PasEfi | CarteFinale => "carte finale ou pas discordant",
                VetoAuRetour => "veto de projection",
            };
            assert_eq!(
                projection(alx, cas, None, |_| Ok(()), |(), _| Ok(())),
                Err(motif),
                "{cas:?}"
            );
        }
    }
}
