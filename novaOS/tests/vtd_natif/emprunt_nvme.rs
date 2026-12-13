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
    let reference = d.observer().is_some();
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
