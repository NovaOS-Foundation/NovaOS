// SPDX-License-Identifier: MIT
// Profil Q35 projeté sur hôte. Les primitives inertes enregistrent les
// demandes, jamais une écriture dans une table de pages.
use super::super::pci_fictive::inventaire;
use super::lab::Registre;
use super::pci::Error;
use super::{Bar, EtatAlias::*, PhaseAlias, PhaseAlias::*};

const BASE: u64 = 0xc0_0000_0000;
const PAGE: u64 = 4096;
const TAILLE: u64 = 4 * PAGE;
const FONCTION: (u16, u16, u32, u32) = (0, 48, 0x0010_1b36, 0x010802);
const VA: u64 = crate::memory::IO_BASE + 324 * PAGE; // BAR_SLOT de cette édition
const BAIL: (u64, u64) = (83, 7);
type Page = (u64, u64);

fn page(i: u64) -> Page {
    (BASE + i * PAGE, VA + i * PAGE)
}

fn nouveau() -> (Bar, Registre) {
    let (bar, _, registre) = Bar::admettre_registre(&inventaire()).unwrap();
    assert_eq!(bar.mapped, 0);
    assert!(!bar.incertain());
    (bar, registre)
}

#[test]
fn identite_de_la_cle_avant_bail() {
    let (mut registre, _, _) = Registre::admettre_nvme(&inventaire()).unwrap();
    let cle = registre.cle_admission(VA).unwrap();
    let (_, autre) = nouveau();
    let valider =
        |r: &Registre| r.verifier_alias(&cle, FONCTION, 0, (BASE, TAILLE), &[page(0), page(1)]);
    assert!(registre.meme_cle(&cle));
    assert!(!autre.meme_cle(&cle));
    assert_eq!(valider(&autre), Err(Error::Identity));
    assert_eq!(registre.cle_admission(VA).err(), Some(Error::Identity));
    assert_eq!(valider(&registre), Ok(()));
    assert!(registre.retrait_alias_possible(&cle));
    registre.lier(BAIL).unwrap();
    assert_eq!(valider(&registre), Err(Error::Identity));
    let retrait =
        |r: &Registre| r.verifier_retrait(&cle, FONCTION, 0, (BASE, TAILLE), &[page(0), page(1)]);
    assert!(!registre.retrait_alias_possible(&cle));
    assert_eq!(retrait(&registre), Err(Error::Identity));
    registre.retirer_confirme(BAIL).unwrap();
    assert!(registre.retrait_alias_possible(&cle));
    assert_eq!(retrait(&registre), Ok(()));
    assert_eq!(valider(&registre), Err(Error::Identity));
    registre.conserver();
    // L'identité encore disponible pour un repli ne suffit pas à rouvrir.
    assert!(registre.meme_cle(&cle));
    assert!(!registre.retrait_alias_possible(&cle));
    assert_eq!(retrait(&registre), Err(Error::Identity));
    assert_eq!(valider(&registre), Err(Error::Identity));
}

#[test]
fn fonction_et_etendue_de_la_reservation() {
    let (bar, r) = nouveau();
    let cle = bar.cle.as_ref().unwrap();
    let valider = |f, i, b| r.verifier_alias(cle, f, i, b, &[page(0), page(1)]);
    let pci = (BASE, TAILLE);
    let (seg, sid, id, classe) = FONCTION;
    for f in [
        (seg + 1, sid, id, classe),
        (seg, sid + 1, id, classe),
        (seg, sid, id + 1, classe),
        (seg, sid, id, classe + 1),
    ] {
        assert_eq!(valider(f, 0, pci), Err(Error::Identity));
    }
    assert_eq!(valider(FONCTION, 1, pci), Err(Error::Identity));
    assert_eq!(
        valider(FONCTION, 0, (BASE + TAILLE, TAILLE)),
        Err(Error::Bar)
    );
    // Les deux pages réellement mappées ne décrivent pas toute l'affectation PCI.
    assert_eq!(valider(FONCTION, 0, (BASE, 2 * PAGE)), Err(Error::Bar));
    for invalide in [
        (0, TAILLE),
        (BASE, 0),
        (BASE + 1, TAILLE),
        (BASE, TAILLE - 1),
        (u64::MAX - PAGE + 1, TAILLE),
    ] {
        assert_eq!(valider(FONCTION, 0, invalide), Err(Error::Range));
    }
    assert_eq!(valider(FONCTION, 0, pci), Ok(()));
}

#[test]
fn prefixe_cpu_exact() {
    for invalide in [0, VA + 1, u64::MAX - PAGE + 1] {
        let (mut registre, _, _) = Registre::admettre_nvme(&inventaire()).unwrap();
        assert_eq!(registre.cle_admission(invalide).err(), Some(Error::Range));
    }
    let (bar, r) = nouveau();
    let cle = bar.cle.as_ref().unwrap();
    let valider = |pages: &[Page]| r.verifier_alias(cle, FONCTION, 0, (BASE, TAILLE), pages);
    let (p, v) = page(1);
    // MSI-X et PBA restent hors de l'alias même si leurs pages sont réservées.
    let ecarts: &[&[Page]] = &[
        &[],
        &[page(0)],
        &[page(0), page(1), page(2)],
        &[page(0), page(0)],
        &[page(1), page(0)],
        &[page(1), page(2)],
        &[page(2), page(3)],
        &[page(0), (p + PAGE, v)],
        &[page(0), (p, v + PAGE)],
        &[page(0), (p + 1, v)],
        &[page(0), (p, v + 1)],
        &[page(0), (u64::MAX, v)],
        &[page(0), (p, u64::MAX)],
    ];
    for pages in ecarts {
        assert_eq!(valider(pages), Err(Error::Range));
    }
    assert_eq!(valider(&[page(0), page(1)]), Ok(()));
}

// Ces fonctions passent exclusivement par les boucles communes à discover
// et Domain. Une trace est enregistrée même pour un appel qui échoue.
fn poser(b: &mut Bar, r: &mut Registre, phase: PhaseAlias) {
    let mut vus = Vec::new();
    assert_eq!(b.alias, Attente(phase));
    b.mapper_avec(r, phase, |p, v| {
        vus.push((p, v));
        true
    })
    .unwrap();
    assert_eq!(vus, [page(0), page(1)]);
    assert_eq!((b.alias, b.mapped, b.incertain()), (Pose(phase), 2, false));
    assert_eq!(b.poses, [Some(page(0)), Some(page(1))]);
}

fn retirer(b: &mut Bar, r: &mut Registre, phase: PhaseAlias) {
    let mut vus = Vec::new();
    b.retirer_avec(r, phase, |p, v| {
        vus.push((p, v));
        true
    })
    .unwrap();
    assert_eq!(vus, [page(1), page(0)]);
    let suivant = if phase == Admission {
        Attente(Domaine)
    } else {
        Ferme
    };
    assert_eq!((b.alias, b.mapped, b.incertain()), (suivant, 0, false));
    assert_eq!(b.poses, [None; 2]);
}

fn entree(phase: PhaseAlias) -> (Bar, Registre) {
    let (mut b, mut r) = nouveau();
    if phase == Domaine {
        poser(&mut b, &mut r, Admission);
        retirer(&mut b, &mut r, Admission);
    }
    (b, r)
}

fn interdit(_: u64, _: u64) -> bool {
    panic!("Accès hors de la séquence autorisée")
}

#[test]
fn deux_passages_et_arret_apres_retrait() {
    let (mut b, mut r) = entree(Domaine);
    poser(&mut b, &mut r, Domaine);
    // Les deux baux se succèdent dans le même domaine, sans autre alias.
    for bail in [BAIL, (84, 8)] {
        r.lier(bail).unwrap();
        assert_eq!(r.observer(bail).unwrap().plage(), (BASE, TAILLE));
        r.retirer_confirme(bail).unwrap();
    }
    retirer(&mut b, &mut r, Domaine);
    assert_eq!(r.reserver(85, BASE + TAILLE - 1, 1), Err(Error::Bar));
    assert_eq!(r.lier((85, 9)), Err(Error::Identity));
    for phase in [Admission, Domaine] {
        assert_eq!(b.mapper_avec(&mut r, phase, interdit), Err(Error::Identity));
    }
}

#[test]
fn refus_avant_premiere_pose_de_chaque_passage() {
    for phase in [Admission, Domaine] {
        for cas in 0..7 {
            let (mut b, mut r) = entree(phase);
            let motif = match cas {
                0 => {
                    b.cle = None;
                    Error::Identity
                }
                1 => {
                    b.cle = nouveau().0.cle;
                    Error::Identity
                }
                2 => {
                    b.identity.1 ^= 1;
                    Error::Identity
                }
                3 => {
                    b.extent /= 2;
                    Error::Bar
                }
                4 => {
                    b.physical += TAILLE;
                    Error::Bar
                }
                5 => {
                    // L'ancienne clé reste comparable pour la dépose seule.
                    r.lier(BAIL).unwrap();
                    r.retirer_confirme(BAIL).unwrap();
                    Error::Identity
                }
                _ => {
                    r.conserver();
                    Error::Identity
                }
            };
            assert_eq!(b.mapper_avec(&mut r, phase, interdit), Err(motif));
            assert_eq!((b.alias, b.mapped), (Retenu, 0));
            assert_eq!(b.poses, [None; 2]);
            assert_eq!(r.reserver(85, BASE, 1), Err(Error::Bar));
        }
    }
    let (mut b, mut r) = nouveau();
    assert_eq!(
        b.mapper_avec(&mut r, Domaine, interdit),
        Err(Error::Identity)
    );
}

fn aucun_reemploi(b: &mut Bar, r: &mut Registre) {
    let restant = (b.mapped, b.incertain());
    assert_eq!(b.alias, Retenu);
    for phase in [Admission, Domaine] {
        assert_eq!(b.retirer_avec(r, phase, interdit), Err(Error::Identity));
        assert_eq!(b.mapper_avec(r, phase, interdit), Err(Error::Identity));
    }
    assert_eq!((b.mapped, b.incertain()), restant);
    assert_eq!(r.lier((84, 8)), Err(Error::Identity));
    assert_eq!(r.reserver(85, BASE, TAILLE), Err(Error::Bar));
    assert_eq!(r.reserver(85, BASE + TAILLE - 1, 1), Err(Error::Bar));
}

#[test]
fn echec_de_pose_aucun_retrait_de_la_page_refusee() {
    for phase in [Admission, Domaine] {
        for echec in 0..2 {
            let (mut b, mut r) = entree(phase);
            let mut vus = Vec::new();
            assert_eq!(
                b.mapper_avec(&mut r, phase, |p, v| {
                    vus.push((p, v));
                    vus.len() <= echec
                }),
                Err(Error::NotReady)
            );
            assert_eq!(vus, [page(0), page(1)][..=echec]);
            assert_eq!(
                (b.alias, b.mapped, b.incertain()),
                (Repli(phase), echec, false)
            );
            vus.clear();
            b.retirer_avec(&mut r, phase, |p, v| {
                vus.push((p, v));
                true
            })
            .unwrap();
            assert_eq!(vus, [page(0)][..echec]);
            assert_eq!((b.mapped, b.incertain()), (0, false));
            aucun_reemploi(&mut b, &mut r);
        }
    }
}

#[test]
fn echec_de_retrait_sans_seconde_tentative() {
    for phase in [Admission, Domaine] {
        for echec in 0..2 {
            let (mut b, mut r) = entree(phase);
            poser(&mut b, &mut r, phase);
            let mut vus = Vec::new();
            assert_eq!(
                b.retirer_avec(&mut r, phase, |p, v| {
                    vus.push((p, v));
                    vus.len() <= echec
                }),
                Err(Error::NotReady)
            );
            assert_eq!(vus, [page(1), page(0)][..=echec]);
            assert_eq!((b.mapped, b.incertain()), (2 - echec, true));
            assert_eq!(b.poses, [Some(page(0)), (echec == 0).then_some(page(1))]);
            aucun_reemploi(&mut b, &mut r);
        }
    }
}

// Une primitive du banc quitte la pile entre suppression et confirmation.
// Sur la cible l'arrêt sur défaut TLB ne revient pas au superviseur.
#[cfg(panic = "unwind")]
#[test]
fn interruption_avant_confirmation_du_retrait() {
    use std::panic::{AssertUnwindSafe, catch_unwind, resume_unwind};

    for phase in [Admission, Domaine] {
        let (mut b, mut r) = entree(phase);
        poser(&mut b, &mut r, phase);
        let mut feuilles = b.poses;
        let interruption = catch_unwind(AssertUnwindSafe(|| {
            b.retirer_avec(&mut r, phase, |p, v| {
                assert_eq!(feuilles[1].take(), Some((p, v)));
                resume_unwind(Box::new((p, v)))
            })
        }));
        let motif = interruption.unwrap_err();
        assert_eq!(motif.downcast_ref::<Page>(), Some(&page(1)));
        assert_eq!(feuilles, [Some(page(0)), None]);
        assert_eq!(b.poses, [Some(page(0)), Some(page(1))]);
        assert_eq!((b.mapped, b.incertain()), (2, true));
        assert_eq!(
            b.retirer_avec(&mut r, phase, interdit),
            Err(Error::Identity)
        );
        aucun_reemploi(&mut b, &mut r);
    }
}

#[test]
fn revalidation_avant_le_premier_retrait() {
    for phase in [Admission, Domaine] {
        for cas in 0..4 {
            let (mut b, mut r) = entree(phase);
            poser(&mut b, &mut r, phase);
            if phase == Domaine {
                r.lier(BAIL).unwrap();
                r.retirer_confirme(BAIL).unwrap();
            }
            // Les deux poses du test ont été confirmées. Une donnée
            // manque ou diverge au moment de justifier leur retrait.
            let motif = match cas {
                0 => {
                    b.poses[1] = None;
                    Error::Identity
                }
                1 => {
                    b.poses[1] = Some(page(2));
                    Error::Identity
                }
                2 => {
                    b.identity.2 ^= 1;
                    Error::Identity
                }
                _ => {
                    b.extent /= 2;
                    Error::Bar
                }
            };
            assert_eq!(b.retirer_avec(&mut r, phase, interdit), Err(motif));
            assert_eq!((b.mapped, b.incertain()), (2, false));
            b.poses[1] = Some(page(1));
            b.identity = FONCTION;
            b.extent = TAILLE;
            aucun_reemploi(&mut b, &mut r);
        }
    }
}

#[test]
fn aucun_retrait_sur_bail_encore_ouvert() {
    let (mut b, mut r) = entree(Domaine);
    poser(&mut b, &mut r, Domaine);
    r.lier(BAIL).unwrap();
    assert_eq!(
        b.retirer_avec(&mut r, Domaine, interdit),
        Err(Error::Identity)
    );
    assert_eq!(b.poses, [Some(page(0)), Some(page(1))]);
    assert!(r.observer(BAIL).is_none());
    assert_eq!(r.retirer_confirme(BAIL), Err(Error::Identity));
    aucun_reemploi(&mut b, &mut r);
}

#[test]
fn echec_du_repli_de_pose_partielle() {
    for phase in [Admission, Domaine] {
        let (mut b, mut r) = entree(phase);
        assert_eq!(
            b.mapper_avec(&mut r, phase, |p, v| (p, v) == page(0)),
            Err(Error::NotReady)
        );
        let mut vus = Vec::new();
        assert_eq!(
            b.retirer_avec(&mut r, phase, |p, v| {
                vus.push((p, v));
                false
            }),
            Err(Error::NotReady)
        );
        assert_eq!(vus, [page(0)]);
        assert_eq!((b.mapped, b.incertain()), (1, true));
        aucun_reemploi(&mut b, &mut r);
    }
}

#[test]
fn aucune_reference_ethernet_avec_un_alias_valide() {
    use super::{EcartEmprunt::*, exemple};
    use crate::hardware::physical_dma::superviseur_nvme::{Motif, observer};
    for cas in [Prepare, Actif] {
        let d = exemple(cas);
        assert_eq!(d.registre_nvme().unwrap().plage(), (BASE, TAILLE));
        let constat = observer(&d).unwrap();
        assert_eq!(constat.vue().mapping(), (VA, 2 * PAGE));
        assert_eq!(constat.manques(), (true, true, true, true));
        assert_eq!(constat.completude(), Err(Motif::TitresAbsents));
    }
}

#[test]
fn abandon_apres_deux_poses() {
    // Une borne ultérieure a refusé la poursuite. Même un repli confirmé
    // n'autorise pas de deuxième admission de cette réservation.
    for phase in [Admission, Domaine] {
        let (mut b, mut r) = entree(phase);
        poser(&mut b, &mut r, phase);
        let mut vus = Vec::new();
        b.abandonner_avec(&mut r, phase, |p, v| {
            vus.push((p, v));
            true
        })
        .unwrap();
        assert_eq!(vus, [page(1), page(0)]);
        assert_eq!((b.mapped, b.incertain()), (0, false));
        aucun_reemploi(&mut b, &mut r);
    }
}

#[test]
fn autre_registre_avec_meme_bail() {
    use super::{EcartEmprunt::Prepare, exemple};
    let mut domaine = exemple(Prepare);
    let mut autre = exemple(Prepare);
    assert_eq!(domaine.registre_nvme().unwrap().bail(), BAIL);
    assert_eq!(autre.registre_nvme().unwrap().bail(), BAIL);
    core::mem::swap(&mut domaine.registre, &mut autre.registre);
    assert!(domaine.registre_nvme().is_none());
    assert!(autre.registre_nvme().is_none());
}

#[cfg(cle_alias_double)]
fn deplacement_interdit(bar: Bar) -> (super::lab::CleAdmission, super::lab::CleAdmission) {
    let cle = bar.cle.unwrap();
    (cle, cle)
}
