// SPDX-License-Identifier: MIT
// Projection hôte sous --emprunt-nvme. Seuls les résultats de mesure
// sortent de la portée de l'emprunt. Aucune conversion entre les deux SID.
use crate::hardware::{EcartEmprunt, nvme_domain};

#[derive(Debug, PartialEq, Eq)]
struct FaitsEmprunt {
    bail: (u64, u64),
    pci: (u64, u64),
    mapping: (u64, u64),
    identite: (u16, u16, u32, u32),
    unite: (u64, u8),
    did: Option<u16>,
    route: Option<(u16, u8, u32)>,
    actif: bool,
    titres: bool,
}

fn exercer_emprunt(cas: EcartEmprunt) -> (Option<FaitsEmprunt>, bool, Verdict<()>, usize) {
    // Mesurer le nombre d'appels réels du consommateur. La sonde ne
    // construit ni la vue ni la réponse.
    struct Compter<'a>(&'a nvme_domain::Domain, Cell<usize>);
    impl Superviseur for Compter<'_> {
        fn observer(&self) -> Option<Detention<'_>> {
            self.1.set(self.1.get() + 1);
            self.0.observer()
        }
    }

    UNITES.lock().clear();
    initialiser();
    let d = nvme_domain::exemple(cas);
    figer();
    let faits = d.emprunter_voisin().map(|v| {
        let (titres_absents, route_absente, origine_absente) = Attribution::manques(&d).unwrap();
        assert!(route_absente && origine_absente);
        FaitsEmprunt {
            bail: v.bail(),
            pci: v.bar_pci(),
            mapping: v.mapping(),
            identite: v.identite(),
            unite: v.unite(),
            did: v.did(),
            route: v.route(),
            actif: v.actif(),
            titres: !titres_absents,
        }
    });
    // Même entrée que dans le processus invité. Relire le domaine ici ne
    // constitue pas une source indépendante de titres, de route ou de garde.
    use crate::hardware::physical_dma::superviseur_nvme::{Motif, observer};
    let constat = observer(&d);
    assert_eq!(constat.is_some(), faits.is_some());
    if let (Some(c), Some(f)) = (&constat, &faits) {
        let vue = c.vue();
        assert_eq!(vue.bail(), f.bail);
        assert_eq!(vue.identite(), f.identite);
        assert_eq!(vue.bar_pci(), f.pci);
        assert_eq!(vue.mapping(), f.mapping);
        assert_eq!(vue.unite(), f.unite);
        assert_eq!(vue.did(), f.did);
        assert_eq!(vue.actif(), f.actif);
        assert_eq!(vue.route(), f.route);
        assert_eq!(c.manques(), (true, true, true, true));
        assert_eq!(c.completude(), Err(Motif::TitresAbsents));
    }
    let reference = d.observer().is_some();
    let motif = constat.as_ref().and_then(|c| c.completude().err());
    println!("superviseur NVMe cas={cas:?} motif={motif:?} reference={reference}");
    let sonde = Compter(&d, Cell::new(0));
    // Les autres conditions du relais sont les témoins historiques.
    // Ne jamais compléter les données du domaine par celles du témoin.
    let (issue, etapes) = exercer_source(Cas::Conforme, EcartNvme::Conforme, Some(&sonde), None);
    assert_eq!(sonde.1.get(), 1);
    assert_eq!(crate::hardware::block::io::bilan(), (0, 0));
    (faits, reference, issue, etapes.preparations)
}

#[test]
fn emprunt_limites_du_contexte_et_du_bail() {
    initialiser();
    crate::hardware::vtd_lab::limites();
}

#[test]
fn emprunt_conditions_independantes_sur_le_temoin_complet() {
    let source = Stockage::detenu(EcartNvme::Conforme);
    let local = source.local.borrow();
    let domaine = local.as_ref().unwrap();
    let vue = || source.attribution(domaine).unwrap();
    assert!(vue().reference().is_some());
    // Une destination APIC ou un index zéro reste une valeur disponible.
    // L'attribution reste à comparer au relevé avant toute autre décision.
    let mut zero = vue();
    zero.route = Some((0, 0x51, 0));
    let r = zero.reference().unwrap().ressources;
    assert_eq!((r.index, r.destination), (0, 0));
    for aspect in 0..5 {
        let mut v = vue();
        match aspect {
            0 => v.titres = None,
            1 => v.titres = Some(&[]),
            2 => v.route = None,
            3 => v.did = None,
            _ => v.origine = None,
        }
        assert!(v.reference().is_none());
    }
    assert!(vue().reference().is_some());
}

// La voie réelle n'a pas de titres. Vérifier également l'ordre des
// conditions en retirant successivement les preuves du témoin complet.
#[test]
fn emprunt_priorite_du_controle_commun() {
    use p::voisin::CouvertureBar::{Absente, Invalide};
    use remise_froide::relais_froid::MotifAttribution::*;

    let source = Stockage::detenu(EcartNvme::Conforme);
    let local = source.local.borrow();
    let vue = || source.attribution(local.as_ref().unwrap()).unwrap();
    assert!(vue().examiner().is_ok());
    let mut a = vue();
    a.route = None;
    assert_eq!(a.examiner().err(), Some(Route));
    let mut a = vue();
    a.route = None;
    a.preuve_bar.as_mut().unwrap().bail.1 += 1;
    assert_eq!(a.examiner().err(), Some(Periode));
    let mut a = vue();
    a.route = None;
    a.origine = None;
    assert_eq!(a.examiner().err(), Some(Origine));
    let incomplet = || {
        let mut a = vue();
        a.preuve_bar = None;
        a.origine = None;
        a.route = None;
        a
    };
    assert_eq!(incomplet().examiner().err(), Some(SansAffectation));
    let mut a = incomplet();
    a.titres = Some(&[]);
    assert_eq!(a.examiner().err(), Some(Titres(Invalide)));
    let mut a = incomplet();
    a.titres = None;
    assert_eq!(a.examiner().err(), Some(Titres(Absente)));
    let mut a = incomplet();
    a.titres = None;
    a.did = None;
    assert_eq!(a.examiner().err(), Some(Domaine));
}

include!("avant_titres.rs");
include!("titres_nvme.rs");

// Le dernier octet peut atteindre la limite d'adressage. Une plage
// débordante rend le registre des titres inexploitable.
#[test]
fn titres_nvme_bornes_inclusives_et_registre_ordonne() {
    use p::voisin::{CouvertureBar, couverture_bar};
    for bits in [32, 48, 64] {
        let dernier = u64::MAX >> (64 - bits);
        let bar = Plage {
            debut: dernier - 8191,
            octets: 8192,
        };
        let page = |debut, octets| TitreBar {
            adresse: adresse(24),
            did: 3,
            plage: Plage { debut, octets },
            proprietaire: 0x423e,
            generation: 1,
        };
        let a = page(dernier - 8191, 4096);
        let b = page(dernier - 4095, 4096);
        let verifier = |titres: &[TitreBar]| {
            couverture_bar(adresse(24), 3, bar, bits, 0x423e, 1, Some(titres))
        };
        assert_eq!(verifier(&[a, b]), CouvertureBar::Complete);
        assert_eq!(verifier(&[b, a]), CouvertureBar::Invalide);
        assert_eq!(verifier(&[a, b, b]), CouvertureBar::Invalide);
        for n in [0, 4095, 8192] {
            assert_eq!(
                verifier(&[a, page(dernier - 4095, n)]),
                CouvertureBar::Invalide
            );
        }
    }
}

#[test]
fn affectation_conditions_independantes_sur_le_temoin_complet() {
    use remise_froide::relais_froid::MotifAttribution::{Affectation, Periode};
    let source = Stockage::detenu(EcartNvme::Conforme);
    let mut translatee = source.decodeur;
    translatee[0].cpu += 4096;
    let local = source.local.borrow();
    let vue = || source.attribution(local.as_ref().unwrap()).unwrap();
    let controles = [
        ("Producteur", Periode),
        ("Titulaire", Periode),
        ("TailleCPU", Affectation),
        ("Translation", Affectation),
        ("AutreBase", Affectation),
    ];
    for (cas, attendu) in controles {
        let mut v = vue();
        let p = v.preuve_bar.as_mut().unwrap();
        match cas {
            "Producteur" => p.origine.1[31] ^= 1,
            "Titulaire" => p.bail.0 += 1,
            "TailleCPU" => p.affectation.pci.octets = v.mapping.octets,
            "Translation" => p.zones = &translatee,
            "AutreBase" => p.mots[2] = 0x9000_4000,
            _ => unreachable!(),
        }
        let motif = v.examiner().err();
        println!("champs affectation NVMe cas={cas} motif={motif:?}");
        assert_eq!(motif, Some(attendu));
    }
    assert!(vue().reference().is_some());
}

include!("affectation_nvme.rs");
include!("projection_nvme.rs");
include!("passe_froide.rs");
