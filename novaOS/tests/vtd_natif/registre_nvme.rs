// SPDX-License-Identifier: MIT
// Le gestionnaire employé dans le profil reçoit l'inventaire Q35 des tests
// PCI. Aucune commande, aucune simulation du drainage ou du matériel.
use super::super::pci_fictive::inventaire;
use super::lab::{Registre, ReservationNvme};
use super::pci::{Address, Bar, BarKind, Error};

// Valeurs attendues de la seule topologie Q35 de cette épreuve.
const BASE: u64 = 0xc0_0000_0000;
const PAGE: u64 = 4096;
const TAILLE: u64 = 4 * PAGE;
const FIN: u64 = BASE + TAILLE;
const COURANT: (u64, u64) = (83, 7);
const SUIVANT: (u64, u64) = (84, 8);

fn nouveau() -> Registre {
    let (registre, base, commande) = Registre::admettre_nvme(&inventaire()).unwrap();
    assert_eq!((base, commande), (BASE, 7));
    registre
}

fn verifier(vue: ReservationNvme<'_>, bail: (u64, u64)) {
    assert_eq!(
        vue.adresse(),
        Address {
            segment: 0,
            bus: 0,
            device: 6,
            function: 0,
        }
    );
    assert_eq!(vue.identite(), (0x0010_1b36, 0x010802));
    assert_eq!(vue.index(), 0);
    assert_eq!(vue.plage(), (BASE, TAILLE));
    assert_eq!(vue.bail(), bail);
}

#[test]
fn conflits_et_adjacence() {
    let mut registre = nouveau();
    // L'affectation PCI précède le bail. L'emprunt ne la crée pas.
    assert!(registre.observer(COURANT).is_none());
    assert_eq!(registre.reserver(84, BASE, TAILLE), Err(Error::Bar));
    registre.lier(COURANT).unwrap();
    verifier(registre.observer(COURANT).unwrap(), COURANT);
    assert_eq!(
        registre.reserver(COURANT.0, FIN, PAGE),
        Err(Error::Identity)
    );
    for (base, octets) in [
        (BASE, TAILLE),
        (BASE - PAGE, PAGE + 1),
        (BASE - 1, TAILLE + 2),
        (BASE + PAGE, 2 * PAGE),
        (FIN - PAGE, PAGE),
        (FIN - 1, 1),
        (FIN - 1, PAGE),
    ] {
        assert_eq!(registre.reserver(84, base, octets), Err(Error::Bar));
        verifier(registre.observer(COURANT).unwrap(), COURANT);
    }
    registre.reserver(84, BASE - PAGE, PAGE).unwrap();
    registre.reserver(85, FIN, PAGE).unwrap();
    // Les deux demandes admises ont pris effet dans le même registre.
    assert_eq!(registre.reserver(84, BASE - PAGE, PAGE), Err(Error::Bar));
    assert_eq!(registre.reserver(85, BASE - 1, 1), Err(Error::Bar));
    assert_eq!(registre.reserver(84, FIN, 1), Err(Error::Bar));
    verifier(registre.observer(COURANT).unwrap(), COURANT);
}

#[test]
fn bornes_inclusives_et_debordement() {
    let mut registre = nouveau();
    assert_eq!(registre.reserver(0, FIN, PAGE), Err(Error::Identity));
    for (base, octets) in [
        (0, PAGE),
        (FIN, 0),
        (u64::MAX, 2),
        (u64::MAX - PAGE + 2, PAGE),
    ] {
        assert_eq!(registre.reserver(84, base, octets), Err(Error::Range));
    }
    registre.reserver(84, u64::MAX - PAGE + 1, PAGE).unwrap();
    assert_eq!(registre.reserver(85, u64::MAX, 1), Err(Error::Bar));
    registre.reserver(85, u64::MAX - PAGE, 1).unwrap();
}

#[test]
fn reprise_apres_retrait_confirme() {
    let mut registre = nouveau();
    for bail in [(0, 7), (83, 0)] {
        assert_eq!(registre.lier(bail), Err(Error::Identity));
    }
    registre.lier(COURANT).unwrap();
    // La fin de l'emprunt ne vaut ni retrait ni cession de la plage.
    verifier(registre.observer(COURANT).unwrap(), COURANT);
    assert_eq!(registre.lier(COURANT), Err(Error::Identity));
    for autre in [(84, 7), (83, 8), SUIVANT] {
        assert!(registre.observer(autre).is_none());
        assert_eq!(registre.retirer_confirme(autre), Err(Error::Identity));
        assert_eq!(registre.lier(autre), Err(Error::Identity));
        verifier(registre.observer(COURANT).unwrap(), COURANT);
    }
    // Seule la borne de retrait est fournie sur hôte.
    registre.retirer_confirme(COURANT).unwrap();
    assert_eq!(registre.retirer_confirme(COURANT), Err(Error::Identity));
    assert!(registre.observer(COURANT).is_none());
    assert_eq!(registre.reserver(84, FIN - PAGE, PAGE), Err(Error::Bar));
    for ancien in [COURANT, (84, 7), (84, 6)] {
        assert_eq!(registre.lier(ancien), Err(Error::Identity));
    }
    registre.lier(SUIVANT).unwrap();
    assert!(registre.observer(COURANT).is_none());
    assert_eq!(registre.retirer_confirme(COURANT), Err(Error::Identity));
    verifier(registre.observer(SUIVANT).unwrap(), SUIVANT);
}

#[test]
fn derniere_generation_du_registre_seul() {
    // Le moteur VT-d a sa propre limite, plus basse, dans format::next_epoch.
    let mut registre = nouveau();
    let dernier = (83, u64::MAX);
    registre.lier(dernier).unwrap();
    verifier(registre.observer(dernier).unwrap(), dernier);
    registre.retirer_confirme(dernier).unwrap();
    for autre in [(84, 0), (84, 1), (84, u64::MAX)] {
        assert_eq!(registre.lier(autre), Err(Error::Identity));
    }
}

#[test]
fn quarantaine_irreversible() {
    let mut registre = nouveau();
    registre.lier(COURANT).unwrap();
    verifier(registre.observer(COURANT).unwrap(), COURANT);
    registre.conserver();
    assert!(registre.observer(COURANT).is_none());
    assert_eq!(
        registre.reserver(COURANT.0, FIN, PAGE),
        Err(Error::Identity)
    );
    assert_eq!(registre.retirer_confirme(COURANT), Err(Error::Identity));
    for bail in [COURANT, SUIVANT] {
        assert_eq!(registre.lier(bail), Err(Error::Identity));
        assert!(registre.observer(bail).is_none());
    }
    assert_eq!(registre.reserver(84, BASE, TAILLE), Err(Error::Bar));
    assert_eq!(registre.reserver(84, FIN - 1, 1), Err(Error::Bar));
}

#[test]
fn autres_affectations_et_espaces_distincts() {
    // Ces BAR optionnels sont décrits par le profil du contrôleur AHCI Q35.
    let mut pci = inventaire();
    let (_, ahci) = pci
        .iter_mut()
        .find(|(a, _)| (a.device, a.function) == (31, 2))
        .unwrap();
    ahci.bars[4] = Some(Bar {
        kind: BarKind::Io,
        base: 0xc000,
        prefetchable: false,
    });
    ahci.bars[5] = Some(Bar {
        kind: BarKind::Memory32,
        base: 0xdfe0_0000,
        prefetchable: false,
    });
    pci.reverse();
    let (mut registre, _, _) = Registre::admettre_nvme(&pci).unwrap();
    registre.lier(COURANT).unwrap();
    assert_eq!(registre.reserver(84, 0xdfe0_0fff, 1), Err(Error::Bar));
    registre.reserver(84, 0xc000, 32).unwrap();
    verifier(registre.observer(COURANT).unwrap(), COURANT);
    // Une affectation inconnue interdit l'admission de cet inventaire entier.
    let (_, nvme) = pci.iter_mut().find(|(a, _)| a.device == 6).unwrap();
    nvme.bars[2] = nvme.bars[0];
    assert_eq!(Registre::admettre_nvme(&pci).err(), Some(Error::Bar));
}

#[test]
fn emprunt_du_domaine() {
    use super::{EcartEmprunt::*, exemple};
    for cas in [Prepare, Actif] {
        let mut domaine = exemple(cas);
        verifier(domaine.registre_nvme().unwrap(), COURANT);
        assert_eq!(domaine.demander_bar(84, FIN - PAGE, PAGE), Err(Error::Bar));
        verifier(domaine.registre_nvme().unwrap(), COURANT);
    }
    for cas in [Retire, Quarantaine] {
        let mut domaine = exemple(cas);
        assert!(domaine.registre_nvme().is_none());
        assert_eq!(domaine.demander_bar(84, FIN - PAGE, PAGE), Err(Error::Bar));
        assert!(domaine.registre_nvme().is_none());
    }
}

#[test]
fn concordance_avec_le_domaine() {
    use super::{EcartEmprunt::*, exemple};
    for i in 0..6 {
        let mut domaine = exemple(Prepare);
        verifier(domaine.registre_nvme().unwrap(), COURANT);
        assert!(domaine.registre_concordant());
        let identite = domaine.bar.identity;
        match i {
            0 => domaine.bar.identity.0 ^= 1,
            1 => domaine.bar.identity.1 ^= 1,
            2 => domaine.bar.identity.2 ^= 1,
            3 => domaine.bar.identity.3 ^= 1,
            4 => domaine.bar.physical += TAILLE,
            _ => domaine.bar.extent /= 2,
        }
        // Un SID altéré échoue déjà devant le moteur. Les autres écarts
        // laissent la vue moteur ouverte et sont détectés par le registre.
        assert_eq!(domaine.emprunter_voisin().is_some(), i != 1);
        assert!(domaine.registre_nvme().is_none());
        assert!(!domaine.registre_concordant());
        domaine.bar.identity = identite;
        domaine.bar.physical = BASE;
        domaine.bar.extent = TAILLE;
        assert!(domaine.emprunter_voisin().is_some());
        assert!(!domaine.registre_concordant());
        assert_eq!(domaine.demander_bar(84, FIN - PAGE, PAGE), Err(Error::Bar));
    }
    for cas in [Proprietaire, Epoque, SansBail] {
        assert!(exemple(cas).registre_nvme().is_none());
    }
}

#[test]
fn transition_du_domaine_sous_emprunt_exclusif() {
    use super::{EcartEmprunt::Prepare, State, exemple};
    let mut domaine = exemple(Prepare);
    let bail = domaine.lease.unwrap();
    // Seulement sur hôte, isoler la liaison et la décision sur les états
    // fournis. Le vrai retrait VT-d n'est pas exécuté par cette projection.
    domaine.registre = Some(nouveau());
    assert!(domaine.registre_nvme().is_none());
    assert!(!domaine.lier_registre(bail));
    domaine.state = State::Quarantine;
    assert!(domaine.lier_registre(bail));
    assert!(domaine.registre_nvme().is_none());
    domaine.state = State::Prepared;
    verifier(domaine.registre_nvme().unwrap(), COURANT);
    assert!(!domaine.retirer_registre(bail));
    domaine.state = State::Quarantine;
    assert!(domaine.retirer_registre(bail));
    assert!(!domaine.lier_registre(bail));
    assert_eq!(domaine.demander_bar(84, BASE, TAILLE), Err(Error::Bar));

    // Même si les valeurs redeviennent identiques après conservation,
    // le registre ne permet plus au domaine d'observer ce bail.
    let mut abandon = exemple(Prepare);
    abandon.state = State::Quarantine;
    abandon.conserver_registre();
    abandon.state = State::Prepared;
    assert!(abandon.emprunter_voisin().is_some());
    assert!(abandon.registre_nvme().is_none());
    assert_eq!(abandon.demander_bar(84, BASE, TAILLE), Err(Error::Bar));
}

#[cfg(registre_emprunte)]
fn mutation_interdite(registre: &mut Registre) -> (u64, u64) {
    let vue = registre.observer(COURANT).unwrap();
    registre.conserver();
    vue.bail()
}
