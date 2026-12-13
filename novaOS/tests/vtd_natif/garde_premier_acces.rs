// SPDX-License-Identifier: MIT
// Exécuter le courtier sur les pages du banc de réservation existant.
// Le détenteur de test ne tire aucune valeur des pages qu'il va présenter.
use crate::hardware::block::io::{preter, reprendre};
use crate::hardware::physical_dma::port_oem::{VeilleTgp, trace_froide as trace};

const ORDRES: [(usize, u32); 5] = [
    (0xf00, 0x12340020),
    (0xd8, u32::MAX),
    (0x100, 0),
    (0x400, 0),
    (0xf00, 0x12340000),
];

fn origine(t: Token) -> GardeTgp {
    GardeTgp {
        titulaire: t,
        did: 1,
        enfant: reservation::RemiseFermee {
            boot: [13; 16],
            unite: 4096,
            adresse: (0, 0, 8),
            pci: (0x15fc8086, 0x02000020),
            bar: (0x80000000, 131072),
        },
        veille: VeilleTgp::temoin(0x80100402, 0x2008, [0, 0, 0, 0, 0x12340000, 0, 0, 4096]),
        phy: [0x015403a1; 2],
        mdic: 1 << 28,
        anneaux: 0,
    }
}

fn presenter(
    t: Token,
    g: Option<&GardeTgp>,
    perte: Option<trace::Perte>,
    ecart: fn(&RegionRam, &RegionRam),
) -> (Result<()>, trace::Trace, usize) {
    let cfg = {
        let mut slot = UNITES.lock();
        let nic = &mut slot[0].domaines[0].identites[0];
        nic.commande = 0x402;
        nic.vue
    };
    let ecam = Box::new(RegionRam(UnsafeCell::new([0; 32768])));
    let bar = Box::new(RegionRam(UnsafeCell::new([0; 32768])));
    for (o, v) in TGP {
        ecam.poser(o as usize, v);
    }
    ecam.poser(132, 0x2008);
    bar.poser(0x5f04, 4096);
    bar.poser(0xf00, 0x12340000);
    ecart(&ecam, &bar);
    let initial = bar.lire(0xf00);
    let pages = preter(cfg, ecam, bar, [0, 0x5000]);
    let avant = bilan();
    trace::debut(perte);
    // L'ECAM et le BAR ne désignent que deux zones RAM vivantes de ce fil.
    let r = unsafe { prendre_et_rendre_oem_ferme(t, &pages, 131072, 0x80000000, &TGP, g) };
    let journal = trace::fin();
    let (controles, bar) = reprendre();
    assert_eq!(bilan(), avant);
    temoin();
    assert_eq!(
        &journal.ordres[..journal.ecritures],
        &ORDRES[..journal.ecritures]
    );
    let dernier = match journal.ecritures {
        0 => initial,
        5 => 0x12340000,
        _ => 0x12340020,
    };
    assert_eq!(bar.lire(0xf00), dernier);
    (r, journal, controles)
}

fn sain(_: &RegionRam, _: &RegionRam) {}

fn conserve() -> bool {
    UNITES.lock()[0].domaines[0].quarantaine
}

#[test]
fn ordre_et_consommation_unique() {
    let t = fixture(false);
    let g = origine(t);
    let (r, j, vues) = presenter(t, Some(&g), None, sain);
    assert_eq!(r, Ok(()), "{j:?} vues={vues}");
    assert_eq!(
        j,
        trace::Trace {
            pci: 288,
            lectures: 164,
            premiere: Some(0x5b54),
            ecritures: 5,
            ordres: ORDRES
        }
    );
    assert_eq!(vues, 16);
    assert!(!conserve());
    assert_eq!(
        presenter(t, Some(&g), None, sain),
        (Err(Error::Denied), trace::Trace::default(), 0)
    );
    assert!(!conserve());
    println!(
        "D5 courtier PCI={} MAC={} ecritures={} feuilles={vues} reutilisation=refusee",
        j.pci, j.lectures, j.ecritures
    );
}

#[test]
fn veto_avant_liaison() {
    let t = fixture(false);
    let nul = trace::Trace::default();
    let refus = (Err(Error::Quarantined), nul, 0);
    assert_eq!(presenter(t, None, None, sain), refus);
    assert!(conserve());
    let t = fixture(false);
    let g = origine(t);
    g.rompre();
    assert_eq!(
        presenter(t, Some(&g), None, sain),
        (Err(Error::Denied), nul, 0)
    );
    assert!(!conserve());
    let fautes: &[(&str, fn(&mut GardeTgp))] = &[
        ("boot", |g| g.enfant.boot[0] ^= 1),
        ("unite", |g| g.enfant.unite += 4096),
        ("domaine", |g| g.did += 1),
        ("sid", |g| g.enfant.adresse.2 += 1),
        ("profil", |g| g.enfant.pci.1 ^= 1),
        ("bar", |g| g.enfant.bar.0 += 131072),
        ("taille", |g| g.enfant.bar.1 *= 2),
        ("titulaire", |g| g.titulaire.owner += 1),
        ("generation", |g| g.titulaire.incarnation += 1),
        ("epoque", |g| g.titulaire.epoch += 1),
        ("commande", |g| g.veille.commande_statut ^= 0x40),
        ("intx", |g| g.veille.commande_statut |= 1 << 19),
        ("d3", |g| g.veille.pmcsr |= 3),
        ("gestion", |g| g.veille.mots[6] |= 2),
        ("semaphore", |g| g.veille.mots[4] |= 32),
        ("source", |g| g.veille.mots[1] = 1),
        ("rx", |g| g.veille.mots[2] = 2),
        ("tx", |g| g.veille.mots[3] = 2),
        ("vidange", |g| g.veille.mots[7] = 0),
        ("mdic", |g| g.mdic = 0),
        ("erreur", |g| g.mdic |= 1 << 30),
        ("e4", |g| g.anneaux = 0x100),
        ("inconnu", |g| g.anneaux = u16::MAX),
        ("phy", |g| g.phy[1] ^= 1),
        ("absent", |g| g.phy = [u32::MAX; 2]),
    ];
    for &(nom, changer) in fautes {
        let t = fixture(false);
        let mut g = origine(t);
        changer(&mut g);
        assert_eq!(presenter(t, Some(&g), None, sain), refus, "{nom}");
        assert!(conserve());
        assert!(g.veille.commencer().is_none());
    }
    println!(
        "D5 avant_liaison absente=1 perimee=1 alterations={} acces_port=0 feuilles=0",
        fautes.len()
    );
}

#[test]
fn divergence_independante_sur_les_pages_presentees() {
    let cas: &[(fn(&RegionRam, &RegionRam), usize)] = &[
        (|c, _| c.poser(132, 0), 0),
        (|_, b| b.poser(0x5b54, 64), 2),
        (|_, b| b.poser(0x5820, 4), 2),
        (|_, b| b.poser(0xf00, 0x22340000), 9),
    ];
    for &(changer, lectures) in cas {
        let t = fixture(false);
        let g = origine(t);
        let (r, j, _) = presenter(t, Some(&g), None, changer);
        assert_eq!(r, Err(Error::Quarantined), "{j:?}");
        assert_eq!((j.lectures, j.ecritures), (lectures, 0));
        assert!(conserve());
    }
    println!("D5 divergences={} ecritures=0", cas.len());
}

#[test]
fn rupture_a_chaque_geste_du_port_et_au_retour() {
    // Nombre de gestes déjà terminés juste avant chaque ordre. Le contrôle
    // d'une rupture tardive inclut le retour après le dernier geste.
    let avant = [99, 179, 248, 317, 398];
    for n in 0..=457 {
        let t = fixture(false);
        let g = origine(t);
        let (r, j, vues) = presenter(t, Some(&g), Some(trace::Perte::Apres(n)), sain);
        assert_eq!(r, Err(Error::Quarantined), "coupure {n} {j:?}");
        assert!(conserve());
        assert_eq!(j.pci + j.lectures + j.ecritures, n, "coupure {n} {j:?}");
        assert_eq!(
            j.ecritures,
            avant.iter().filter(|&&b| b < n).count(),
            "coupure {n}"
        );
        assert_eq!(j.premiere, (n > 8).then_some(0x5b54));
        if [8, 99, 100, 398, 399, 457].contains(&n) {
            println!(
                "D5 rupture={n} PCI={} MAC={} ecritures={} feuilles={vues} quarantaine=1",
                j.pci, j.lectures, j.ecritures
            );
        }
        if n == 457 {
            // Les mots finaux sont redevenus identiques. Une répétition
            // ne peut ni réutiliser la période ni contourner la quarantaine.
            for autre in [&g, &origine(t)] {
                assert_eq!(
                    presenter(t, Some(autre), None, sain),
                    (Err(Error::Denied), trace::Trace::default(), 0)
                );
            }
            assert!(conserve());
        }
    }
    println!("D5 pertes=458 compensation=0 voisin=intact");
}

#[test]
fn rupture_a_la_decision_apres_les_sept_rappels() {
    let t = fixture(false);
    let g = origine(t);
    let (r, j, vues) = presenter(t, Some(&g), Some(trace::Perte::Retour), sain);
    assert_eq!(r, Err(Error::Quarantined));
    assert_eq!((j.pci, j.lectures, j.ecritures, vues), (288, 164, 5, 16));
    assert!(conserve());
    assert!(g.veille.commencer().is_none());
    println!(
        "D5 decision feuilles={vues} ecritures={} quarantaine=1",
        j.ecritures
    );
}

#[test]
fn alx_conserve_son_propre_contrat() {
    for etrangere in [false, true] {
        let t = fixture(true);
        let g = etrangere.then(|| origine(t));
        let cfg = UNITES.lock()[0].domaines[0].identites[0].vue;
        let ecam = Box::new(RegionRam(UnsafeCell::new([0; 32768])));
        for (o, v) in ALX {
            ecam.poser(o as usize, v);
        }
        let bar = Box::new(RegionRam(UnsafeCell::new([0; 32768])));
        let pages = preter(cfg, ecam, bar, [0x1000]);
        trace::debut(None);
        let r =
            unsafe { prendre_et_rendre_oem_ferme(t, &pages, 131072, 0x80000000, &ALX, g.as_ref()) };
        let j = trace::fin();
        let (vues, _) = reprendre();
        if etrangere {
            assert_eq!(r, Err(Error::Quarantined));
            assert_eq!((j, vues), (trace::Trace::default(), 0));
        } else {
            assert_eq!(r, Ok(()), "{j:?}");
            assert_eq!((j.ecritures, vues), (4, 9));
        }
        assert_eq!(conserve(), etrangere);
        temoin();
    }
    println!("D5 ALX nominal=1 garde_etrangere=refusee");
}
