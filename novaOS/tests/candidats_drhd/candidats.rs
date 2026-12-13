// SPDX-License-Identifier: MIT
//! Tests Darwin seulement. Aucun appel de lecture de périphérique.
use super::*;

unsafe extern "C" {
    fn parcourir(
        table: *const u8,
        taille: usize,
        incident: u32,
        examiner: unsafe extern "C" fn(
            *mut core::ffi::c_void,
            *const u8,
            usize,
            usize,
            *const [u64; 3],
            usize,
            u64,
        ),
        contexte: *mut core::ffi::c_void,
    ) -> u32;
}

const A: u64 = 0x101000;
const B: u64 = 0x102000;
const UC: u64 = 1;
const WB: u64 = 8;
const RT: u64 = 1 << 63;
type Descripteur = [u64; 5];
const fn page(base: u64, attributs: u64) -> Descripteur {
    [11, base, 0, 1, attributs]
}

use super::controle::{Ligne, confronter};
use std::collections::BTreeMap;
use std::ffi::c_void;
use std::mem::size_of_val;

const RP: u64 = 0x2000;
const PI_GFX: Descripteur = [0x101000, 4096, 0xc300000000026001, RT | UC, 3 | (33 << 32)];
const PI_RES: Descripteur = [0x102000, 4096, 0xc300000000026001, RT | UC, 3 | (33 << 32)];
const PARTAGE: [Descripteur; 1] = [[11, 0x101000, 0, 2, RT | UC]];
const DEUX: [Descripteur; 2] = [page(A, UC), page(B, UC)];
const TITRES: [Descripteur; 2] = [PI_GFX, PI_RES];

#[derive(Default)]
struct Essai {
    // Ces données distinctes et purement synthétiques ne sont jamais
    // initialisées à partir du constat de passe ni de la carte.
    chipset: bool,
    faits: Vec<Descripteur>,
    // Changement de génération signalé par le témoin hôte uniquement.
    generations: Vec<u64>,
    etranger: bool,
    sans_registre: bool,
    perte: bool,
    inverser: bool,
    sans_rcrb: bool,
    collision: bool,
    unite: BTreeMap<u64, Ligne>,
    revoque: Option<&'static str>,
    controle_titre_court: Option<&'static str>,
    controle_titre_exact: Option<&'static str>,
}

fn temoin(faits: &[Descripteur]) -> Essai {
    Essai {
        chipset: true,
        faits: faits.to_vec(),
        ..Default::default()
    }
}

fn mots(v: &[u64]) -> Vec<u8> {
    v.iter().flat_map(|x| x.to_le_bytes()).collect()
}

fn controle(r: &Essai, carte: &[u8], pas: usize, lignes: &[[u64; 3]], cle: u64) -> Essai {
    let mut bilan = Essai::default();
    let mut points = lignes.to_vec();
    if r.inverser {
        points.reverse();
    }
    let unites = CouvertureDeclaree {
        unites: points.iter().map(|f| f[0]).collect(),
        reservations: vec![],
    };
    let role = |p| {
        let q = points.iter().find(|f| f[0] == p).ok_or("hors périmètre")?;
        // La portée directe de la fixture est contrôlée dans passe.c.
        Ok(decodeurs::portee(
            q[2] != 0,
            (q[2] == 0).then_some((1, 2, 0)),
        ))
    };
    let traces = Traces::default();
    let pci = mots(&[0x80000000, 0x100000]);
    let origine = mots(&[0x80000000, 0x80000000, 0x100000, 0]);
    let fs = [crate::fonction(0, 0x9a148086, 0x06000001)];
    let pi: Vec<_> = r.faits.iter().flat_map(|x| mots(x)).collect();
    let limites: Vec<_> = r.faits.iter().flat_map(|x| mots(&x[..2])).collect();
    let ressources = Ressources {
        pci: &pci,
        fixes: &[],
        plateforme: &[],
        interdits: &limites,
        faits_pi: Some(&pi),
        pi_complet: true,
        ecam_reserve: false,
        pont: Some((0xc0000001, 0xfedc0001)),
    };
    let mut o = Observation {
        traces: &traces,
        carte,
        pas,
        unites: &unites,
        ecam: &[],
        ressources: None,
        exclusions: &[],
        pairs: None,
        natif: None,
        fonctions: &[],
    };
    let exclusions = [0x102000..0x103000];
    if r.collision {
        o.exclusions = &exclusions;
    }
    let decodeur = if r.chipset {
        // Déclarations de test indépendantes, jamais une lecture de matériel.
        // La racine PCI, les exclusions et les titres sont des entrées distinctes.
        if !r.sans_registre {
            o.natif = Some(natives::Registre::lire(&origine, &pci, &[], &fs).unwrap());
        }
        o.fonctions = &fs;
        o.ressources = Some(ressources);
        if !r.sans_rcrb {
            traces.etendues.replace(Some(vec![]));
        }
        let a = if r.etranger {
            [0x102001, 0x101001, 0, 0, 0, 0, 0]
        } else {
            [0x101001, 0x102001, 0, 0, 0, 0, 0]
        };
        // Un même jeu synthétique dans les deux positions de la fonction.
        // Ceci n'exerce ni la relecture d'un registre ni sa stabilité.
        Some(Decodeurs::lire(Famille::TigerLake, &a, &a).unwrap())
    } else {
        None
    };

    // Contre-épreuve ECAM de taille uniquement. Jamais utilisée pour une DRHD.
    if carte
        .chunks_exact(pas)
        .any(|x| x[..40] == mots(&[0, B, 0, 1, 0]))
    {
        assert_eq!(
            lecture::description_region(carte, pas, B, Some((B, PAGE))),
            Ok(Some((B, B + PAGE, 1)))
        );
        assert_eq!(
            lecture::description_region(carte, pas, B, Some((B, PAGE * 2))),
            Err("EFI type autre que MMIO")
        );
    }
    let debut = traces.retraits.get();
    for &p in &points {
        let vue = confronter(&o, p, decodeur, &role);
        assert!(bilan.unite.insert(p[0], vue).is_none());
    }
    if r.chipset
        && !r.sans_registre
        && !r.etranger
        && r.faits == TITRES
        && carte
            .chunks_exact(pas)
            .any(|x| x[..40] == mots(&PARTAGE[0]))
    {
        // Comparaison isolée, sans admission. Les deux intervalles sont
        // déclarés séparément. Le précontrôle PI reste exigé ci-dessus.
        bilan.controle_titre_court = o
            .efi_native(B, "DRHD", (0x102000, 4096), natives::Nature::Vtd)
            .err();
        bilan.controle_titre_exact = o
            .efi_native(B, "DRHD", (0x101000, 8192), natives::Nature::Vtd)
            .err();
    }
    // Les événements d'invalidation ne valent jamais preuve de maintien.
    let mut perte = false;
    for etape in r.generations.windows(2) {
        perte |= etape[0] != etape[1];
    }
    if r.perte || perte {
        // Le noyau coupe avant l'exigence de pont. Ne jamais en construire
        // un, ni laisser cette contre-épreuve atteindre un mapping.
        let mut lot: Vec<_> = points
            .iter()
            .map(|p| (p[0], Err("non parcourue")))
            .collect();
        if r.perte {
            traces.doute.set(true);
        }
        if perte {
            traces.refus_pci.set(Some("changement de période signalé"));
        }
        o.lot_drhd(None, Ok(decodeur.unwrap()), &mut lot, role);
        let motif = lot[0].1.unwrap_err();
        assert!(lot.iter().all(|v| v.1 == Err(motif)));
        // Une nouvelle présentation dans les mêmes conditions apparentes
        // ne peut consommer ni effacer le veto déjà inscrit dans Traces.
        for v in &mut lot {
            v.1 = Err("non parcourue");
        }
        o.lot_drhd(None, Ok(decodeur.unwrap()), &mut lot, role);
        assert!(lot.iter().all(|v| v.1 == Err(motif)));
        bilan.revoque = Some(motif);
    }
    assert_eq!(traces.retraits.get(), debut);
    assert!(traces.versions.borrow().is_empty());
    assert_eq!(cle, 700); // Clé du service synthétique. Aucun droit n'en découle.
    crate::heap::M
        .with_borrow(|m| assert!(m.space.presente.is_none() && m.space.lectures.is_empty()));
    bilan
}

// Les tranches n'échappent pas à la portée synchrone de l'appel C.
// Le contexte est opaque pour C. Aucun pointeur de page n'est conservé.
unsafe extern "C" fn examiner(
    ctx: *mut c_void,
    data: *const u8,
    taille: usize,
    pas: usize,
    lignes: *const [u64; 3],
    n: usize,
    cle: u64,
) {
    let (b, carte, unites) = unsafe {
        (
            &mut *ctx.cast::<Essai>(),
            core::slice::from_raw_parts(data, taille),
            core::slice::from_raw_parts(lignes, n),
        )
    };
    *b = controle(b, carte, pas, unites, cle);
}

fn essai(table: &[Descripteur], mut e: Essai, defaut: u32) -> Essai {
    let retour = unsafe {
        parcourir(
            table.as_ptr().cast(),
            size_of_val(table),
            defaut,
            examiner,
            (&raw mut e).cast(),
        )
    };
    match retour {
        0 => assert_eq!(e.unite.len(), 2),
        1 => {
            assert!(e.unite.is_empty());
            e.revoque = Some("carte initiale refusée avant confrontation");
        }
        2 => {
            assert_eq!(e.unite.len(), 2);
            e.revoque = Some("carte ou clé modifiée au retour");
        }
        _ => panic!("sortie du banc"),
    }
    if let Some(motif) = e.revoque {
        // Ne pas laisser non plus les comparaisons isolées d'une passe périmée.
        return Essai {
            revoque: Some(motif),
            ..Default::default()
        };
    }
    e
}

fn noter(nom: &str, e: &Essai) {
    if let Some(motif) = e.revoque {
        assert!(e.unite.is_empty());
        println!("DRHD {nom} | lot écarté | {motif}");
        return;
    }
    assert_eq!(e.unite.len(), 2);
    for (p, l) in &e.unite {
        let unite = match *p {
            A => "GFX",
            B => "DÉFAUT",
            _ => panic!("adresse étrangère"),
        };
        let etat = |r: Result<(), &'static str>| r.err().unwrap_or("concordant");
        println!(
            "DRHD {nom} {unite} | Boot={} | EFI={} | ouverture={} | exclusion-EFI={} | décodeur={} | chipset={} | PI={} | enveloppe={} | description-native={} | réserve={} | bilan={} | méthode=non établie | continuité=inconnue",
            etat(l.boot),
            etat(l.ordinaire),
            etat(l.ouverture),
            etat(l.exclusion),
            etat(l.decodeur),
            etat(l.chipset),
            etat(l.producteur),
            etat(l.enveloppe),
            etat(l.natif),
            etat(l.reservation),
            l.concordance.err().unwrap_or("accord descriptif seul")
        );
    }
}

#[test]
fn rapprocher() {
    let _g = crate::SERIE.lock().unwrap();
    println!(
        "\nDRHD Témoins Darwin indépendants. Méthode non établie. Continuité inconnue. Aucun accès."
    );
    let mut total = 0;
    let mut cas = |nom, table: &[Descripteur], b: Essai, incident| {
        let e = essai(table, b, incident);
        noter(nom, &e);
        total += 1;
        e
    };
    let sans = || Essai::default();
    let cache = "cache EFI autre que UC seul";
    let runtime = "ressource runtime EFI";
    let inconnu = "décodeur non fourni";
    let origine = cas("UC", &DEUX, sans(), 0);
    for l in origine.unite.values() {
        assert_eq!(
            (l.boot, l.ordinaire, l.exclusion, l.concordance),
            (Ok(()), Ok(()), Ok(()), Err(inconnu))
        );
    }
    let ambigue = [page(A, UC), page(B, UC | WB)];
    let mixte = cas("UC+WB", &ambigue, sans(), 0);
    assert!(mixte.unite.values().all(|l| l.boot.is_ok()));
    assert_eq!(mixte.unite[&A].concordance, Err(inconnu));
    assert_eq!(mixte.unite[&B].concordance, Err(cache));
    let inverse = cas("ordre-carte", &[ambigue[1], ambigue[0]], sans(), 0);
    assert_eq!(inverse.unite, mixte.unite);
    let inverse = cas(
        "ordre-unités",
        &ambigue,
        Essai {
            inverser: true,
            ..sans()
        },
        0,
    );
    assert_eq!(inverse.unite, mixte.unite);
    let mixte = cas("UC+WB-avec-décodeurs", &ambigue, temoin(&[]), 0);
    assert_eq!(mixte.unite[&B].natif, Err(cache));
    for (nom, attr, motif) in [("RP", UC | RP, "lecture interdite EFI"), ("WB", WB, cache)] {
        let v = cas(nom, &[page(A, UC), page(B, attr)], temoin(&[]), 0);
        let b = &v.unite[&B];
        assert_eq!((b.boot, b.natif), (Err("UC absente ou RP"), Err(motif)));
    }
    let v = cas("absente", &[page(A, UC)], sans(), 0);
    assert_eq!(v.unite[&B].concordance, Err("page absente"));
    assert_eq!(v.unite[&B].ordinaire, Err("carte muette"));
    let v = cas("RAM", &[page(A, UC), [7, B, 0, 1, UC]], temoin(&[]), 0);
    assert_eq!(v.unite[&B].exclusion, Err("RAM sur aperture"));

    // Le type 0 ne bénéficie pas du cas particulier par défaut. La branche
    // chipset peut décrire une réserve et ne confère pas d'attribution.
    for (nom, attr, attendu) in [
        ("réservé", 0, Ok(())),
        ("réservé-WB", WB, Err("EFI type autre que MMIO")),
        ("réservé-RT", RT | UC, Err("EFI type autre que MMIO")),
    ] {
        let v = cas(nom, &[page(A, UC), [0, B, 0, 1, attr]], temoin(&[]), 0);
        let b = &v.unite[&B];
        assert_eq!(
            (b.boot, b.ordinaire, b.chipset, b.natif),
            (
                Err("type hors MMIO"),
                Err("EFI type autre que MMIO"),
                attendu,
                attendu
            )
        );
        assert!(b.reservation.is_err() && b.concordance.is_err());
    }
    let v = cas(
        "réservé-sans-décodeur",
        &[page(A, UC), [0, B, 0, 1, 0]],
        sans(),
        0,
    );
    assert_eq!(v.unite[&B].chipset, Err(inconnu));
    let v = cas(
        "réservé-sans-registre",
        &[page(A, UC), [0, B, 0, 1, 0]],
        Essai {
            sans_registre: true,
            ..temoin(&[])
        },
        0,
    );
    assert_eq!(v.unite[&B].chipset, Err("registre absent"));
    let rt = [page(A, UC), page(B, RT | UC)];
    let v = cas("Runtime-sans-titre", &rt, sans(), 0);
    assert_eq!(v.unite[&B].concordance, Err(runtime));
    let v = cas("Runtime-sans-PI", &rt, temoin(&[]), 0);
    let b = &v.unite[&B];
    assert_eq!(
        (b.ordinaire, b.natif, b.reservation),
        (Err(runtime), Ok(()), Err("titre PI individuel absent"))
    );
    let v = cas("Runtime-titre", &rt, temoin(&[PI_RES]), 0);
    assert!(v.unite[&B].reservation.is_ok());
    let mut alias = rt;
    alias[1][2] = 4096;
    let v = cas("Runtime-alias", &alias, temoin(&[]), 0);
    assert_eq!(v.unite[&B].natif, Err(runtime));
    let mut faux = PI_RES;
    faux[1] = 8192;
    let v = cas("taille-PI", &rt, temoin(&[faux]), 0);
    assert_eq!(
        v.unite[&B].producteur,
        Err("PI et decodeur de tailles ou bases differentes")
    );
    assert!(v.unite[&B].natif.is_err());

    let v = cas("partage", &PARTAGE, temoin(&TITRES), 0);
    for l in v.unite.values() {
        assert_eq!(l.ordinaire, Err(runtime));
        assert_eq!(l.chipset, Err(runtime));
        assert!(l.enveloppe.is_ok() && l.natif.is_ok() && l.reservation.is_ok());
        assert_eq!(l.concordance, Ok(()));
    }
    assert_eq!(v.controle_titre_court, Some(runtime));
    assert_eq!(v.controle_titre_exact, None);
    let inverse = cas(
        "partage-inversé",
        &PARTAGE,
        Essai {
            inverser: true,
            ..temoin(&TITRES)
        },
        0,
    );
    assert_eq!(v.unite, inverse.unite);
    let v = cas("dernière-sans-PI", &PARTAGE, temoin(&[PI_GFX]), 0);
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("titre PI individuel absent dans MMIO Runtime"))
    );
    let mut autre = PI_RES;
    autre[4] = 3 | (129 << 32);
    let v = cas("dernière-étrangère", &PARTAGE, temoin(&[PI_GFX, autre]), 0);
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("PI autre image Boot, producteur non etabli"))
    );
    let v = cas("alias-PI", &PARTAGE, temoin(&[PI_GFX, PI_RES, PI_RES]), 0);
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("geometrie faits PI"))
    );
    let v = cas(
        "portées-échangées",
        &PARTAGE,
        Essai {
            etranger: true,
            ..temoin(&TITRES)
        },
        0,
    );
    assert!(
        v.unite
            .values()
            .all(|l| l.decodeur == Err("portee DMAR contraire au decodeur"))
    );
    let v = cas(
        "sans-inventaire-RCRB",
        &PARTAGE,
        Essai {
            sans_rcrb: true,
            ..temoin(&TITRES)
        },
        0,
    );
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("inventaire RCRB absent"))
    );
    let v = cas(
        "dernière-exclue",
        &PARTAGE,
        Essai {
            collision: true,
            ..temoin(&TITRES)
        },
        0,
    );
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("registre HPET/APIC"))
    );
    let v = cas("trop-large", &[[11, A, 0, 3, RT | UC]], temoin(&TITRES), 0);
    assert!(
        v.unite
            .values()
            .all(|l| l.enveloppe == Err("MMIO Runtime plus large que les unites prouvees"))
    );
    let v = cas("plage-ordinaire", &[[11, A, 0, 3, UC]], temoin(&[]), 0);
    assert!(v.unite.values().all(|l| l.ordinaire.is_ok()
        && l.natif.is_ok()
        && l.ouverture == Err("aperture EFI non attribuee")
        && l.reservation.is_err()));

    for (nom, table) in [
        ("chevauchement", [[11, A, 0, 2, UC], page(B, UC)]),
        ("fin", [page(A, UC), page(u64::MAX - 4095, UC)]),
    ] {
        let v = cas(nom, &table, sans(), 0);
        assert_eq!(
            v.revoque,
            Some("carte initiale refusée avant confrontation")
        );
    }
    for (nom, incident) in [("clé", 1), ("carte-même-clé", 2)] {
        let v = cas(nom, &PARTAGE, temoin(&TITRES), incident);
        assert_eq!(v.revoque, Some("carte ou clé modifiée au retour"));
    }
    let v = cas(
        "retrait-incertain",
        &PARTAGE,
        Essai {
            perte: true,
            ..temoin(&TITRES)
        },
        0,
    );
    assert_eq!(v.revoque, Some("retrait precedent incertain"));
    let v = cas(
        "retour-à-la-même-époque",
        &PARTAGE,
        Essai {
            generations: vec![11, 12, 11],
            ..temoin(&TITRES)
        },
        0,
    );
    assert_eq!(v.revoque, Some("changement de période signalé"));
    println!(
        "DRHD {total} passes hôtes. Aucun titre délivré, aucun mapping, aucune lecture de registre VT-d."
    );
}
