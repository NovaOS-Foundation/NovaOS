// SPDX-License-Identifier: MIT
// Projection hôte privée. Les seuls états fournis ici sont les entrées
// inertes des méthodes de lecture. Aucun appel de prepare, map ou publish.
#[derive(Clone, Copy, Debug)]
pub(crate) enum EcartEmprunt {
    Prepare,
    Actif,
    Retire,
    Vide,
    Quarantaine,
    Fermeture,
    EnFile,
    Proprietaire,
    Epoque,
    Memoire,
    Longueur,
    Partiel,
    SansBail,
    SansMemoire,
    SansContexte,
    MauvaisSid,
    SansUnite,
    PublicationAncienne,
    MauvaiseAdresse,
}

mod vtd_lab {
    use super::{
        EcartEmprunt,
        block::io::{EMPTY, Frame, Region},
        physical_dma::Direction,
    };
    include!("moteur.rs");

    pub(super) fn exemple(cas: EcartEmprunt, sid: u16) -> (Engine, Lease) {
        use EcartEmprunt::*;
        let initial = Lease {
            owner: 83,
            epoch: 7,
        };
        let mut service = [EMPTY; ANCHORS];
        for f in &mut service[1..3] {
            let mem = Region::neuve();
            *f = Frame {
                mem,
                pa: mem.base() as u64,
            };
        }
        let (unite, largeur) = super::dmar_fictive::unite();
        let mut moteur = Engine {
            regs: EMPTY.mem,
            service,
            record: 0,
            cache_line: 0,
            lease: Some(initial),
            drhd_nvme: (unite, sid, largeur),
            publication_nvme: None,
            state: State::Published,
            pages: [None; SLOTS],
            tail: 0,
            cookie: 0,
            in_queue: false,
            consumed_irqs: 0,
            records: 0,
        };
        // Relire les mots d'une page du banc, jamais des registres.
        service[1].mem.w64(CTX, service[2].pa | 1);
        if !matches!(cas, SansContexte) {
            service[1].mem.w64(CTX + 8, 0x102);
        }
        let did = moteur.lire_did();
        assert_eq!(moteur.context(), did.is_some());
        moteur.publication_nvme = did.map(|id| (initial, id));
        let mut titulaire = initial;
        match cas {
            Retire | Vide => moteur.state = State::Empty,
            Fermeture => moteur.state = State::Closing,
            EnFile => moteur.in_queue = true,
            Proprietaire => titulaire.owner += 1,
            Epoque => titulaire.epoch += 1,
            MauvaisSid => moteur.drhd_nvme.1 += 1,
            SansUnite => moteur.drhd_nvme.0 = 0,
            PublicationAncienne => {
                moteur.publication_nvme.as_mut().unwrap().0.epoch -= 1;
            }
            _ => {}
        }
        (moteur, titulaire)
    }

    pub(super) fn limites() {
        let (mut moteur, bail) = exemple(EcartEmprunt::Prepare, SID);
        let contexte = moteur.service[1].mem;
        assert!(moteur.emprunter_nvme(bail).is_some());
        for haut in [2, 0x103, 0x202, 0x102 | 1 << 60] {
            contexte.w64(CTX + 8, haut);
            assert!(moteur.lire_did().is_none());
        }
        contexte.w64(CTX + 8, 0x102);
        contexte.w64(CTX, moteur.service[2].pa);
        assert!(moteur.lire_did().is_none());
        // Deux copies concordantes du bail ne valident pas une époque invalide.
        for (owner, epoch) in [(0, 7), (83, 0), (83, u64::MAX)] {
            let b = Lease { owner, epoch };
            moteur.lease = Some(b);
            moteur.publication_nvme = Some((b, 1));
            assert!(moteur.emprunter_nvme(b).is_none());
        }
    }

    #[cfg(bail_emprunte)]
    fn mutation_interdite(moteur: &mut Engine, bail: Lease) -> u64 {
        let vue = moteur.emprunter_nvme(bail).unwrap();
        moteur.lease = None;
        vue.bail.owner()
    }
}

mod nvme_domain {
    use super::{
        EcartEmprunt,
        pci_inventory::{self as pci, resources::lab},
        vtd_lab::{self, Engine, Invalidation, Lease},
    };
    use crate::{hal::log, memory};
    use core::mem::ManuallyDrop;
    include!("domaine.rs");

    #[cfg(vues_voisines)]
    pub(crate) fn base_vues() -> Option<usize> {
        usize::try_from(Bar::va(0)).ok()
    }

    #[cfg(alias_nvme)]
    mod feuille_alias {
        include!("feuille.rs");

        #[test]
        fn une_feuille_identique_ne_vaut_pas_insertion() {
            use Error::*;
            for (etat, historique, prive) in [
                (Ok(7), Ok(()), Err(Occupied)),
                (Ok(8), Err(Occupied), Err(Occupied)),
                (Err(Geometry), Err(Geometry), Err(Geometry)),
                (Err(Missing), Ok(()), Ok(())),
            ] {
                let mut appels = 0;
                let mut insertion = || {
                    appels += 1;
                    Ok(())
                };
                assert_eq!(installer_feuille_io::<false>(etat, |x| x == 7, &mut insertion), historique);
                assert_eq!(installer_feuille_io::<true>(etat, |_| panic!(), insertion), prive);
                assert_eq!(appels, if etat == Err(Missing) { 2 } else { 0 });
            }
            assert_eq!(
                installer_feuille_io::<true>(Err(Missing), |_| panic!(), || Err(Exhausted)),
                Err(Exhausted)
            );
        }
    }

    pub(crate) fn exemple(cas: EcartEmprunt) -> ManuallyDrop<Domain> {
        construire_exemple(cas, true)
    }

    fn construire_exemple(cas: EcartEmprunt, _lier: bool) -> ManuallyDrop<Domain> {
        use EcartEmprunt::*;
        #[cfg(not(feature = "nvme-registre-lab"))]
        let (mut bar, ancien) = Bar::admitted(&super::pci_fictive::inventaire()).unwrap();
        #[cfg(feature = "nvme-registre-lab")]
        let (mut bar, ancien, mut registre) =
            Bar::admettre_registre(&super::pci_fictive::inventaire()).unwrap();
        assert_eq!((ancien, bar.command, bar.mapped), (7, 0x403, 0));
        #[cfg(not(feature = "nvme-registre-lab"))]
        {
            bar.mapped = 2;
        }
        #[cfg(feature = "nvme-registre-lab")]
        {
            // Les deux passages emploient la même admission. Les opérations
            // de table de pages sont représentées sur hôte.
            bar.mapper_avec(&mut registre, PhaseAlias::Admission, |_, _| true).unwrap();
            bar.retirer_avec(&mut registre, PhaseAlias::Admission, |_, _| true).unwrap();
            bar.mapper_avec(&mut registre, PhaseAlias::Domaine, |_, _| true).unwrap();
            // Le bail initial est celui du moteur de cette fixture, avant
            // les substitutions volontaires côté consommateur.
            let initial = (83, 7);
            if _lier && !matches!(cas, Vide | SansBail) {
                registre.lier(initial).unwrap();
                match cas {
                    Retire => registre.retirer_confirme(initial).unwrap(),
                    Quarantaine => registre.conserver(),
                    _ => {}
                }
            }
        }
        assert_eq!(bar.mapped, 2);
        let (moteur, bail) = vtd_lab::exemple(cas, bar.identity.1);
        let mut memoire = Memory {
            phase2_media: false,
            epoch: bail.epoch(),
            bar: Bar::va(0) as usize,
            len: 8192,
            cpu: [0; 6],
            iova: [0; 6],
        };
        let mut etat = State::Prepared;
        match cas {
            Actif => etat = State::Active,
            Quarantaine => etat = State::Quarantine,
            Retire => etat = State::Parked,
            Memoire => memoire.epoch += 1,
            Longueur => memoire.len -= 4096,
            MauvaiseAdresse => memoire.bar += 4096,
            Partiel => bar.mapped -= 1,
            _ => {}
        }
        ManuallyDrop::new(Domain {
            #[cfg(feature = "nvme-registre-lab")]
            registre: Some(registre),
            source: None,
            phase2_media: false,
            retirement: Invalidation::Global,
            data_page: DataPage::Mapped,
            bar,
            engine: ManuallyDrop::new(moteur),
            lease: (!matches!(cas, Retire | SansBail)).then_some(bail),
            memory: (!matches!(cas, Retire | SansMemoire)).then_some(memoire),
            state: etat,
            reuse: None,
        })
    }

    mod suivi {
        include!("suivi.rs");
    }
    use suivi::Suivi;

    fn origine() -> Origine {
        Origine::fictive(
            &super::pci_fictive::inventaire(),
            super::dmar_fictive::unite(),
            48,
            false,
        )
        .unwrap()
    }

    #[test]
    fn titulaire_avant_controleur() {
        let o = origine();
        let d = exemple(EcartEmprunt::Prepare);
        let m = d.memory.unwrap();
        assert!(Suivi::ouvrir(&d, &o, 83, &m).is_some());
        assert!(Suivi::ouvrir(&d, &o, 84, &m).is_none());
        for i in 0..6 {
            let mut autre = origine();
            match i {
                0 => autre.identite.2 ^= 1,
                1 => autre.bar.0 += 16384,
                2 => autre.bar.1 /= 2,
                3 => autre.unite.0 += 4096,
                4 => autre.sid ^= 1,
                _ => autre.phase2_media = true,
            }
            assert!(Suivi::ouvrir(&d, &autre, 83, &m).is_none());
            let mut r = m;
            match i {
                0 => r.epoch += 1,
                1 => r.phase2_media = true,
                2 => r.bar += 4096,
                3 => r.len -= 4096,
                4 => r.cpu[4] ^= 4096,
                _ => r.iova[4] ^= 4096,
            }
            assert!(Suivi::ouvrir(&d, &o, 83, &r).is_none());
        }
    }

    #[test]
    fn titulaire_fermeture_et_quarantaine() {
        let o = origine();
        let mut d = exemple(EcartEmprunt::Prepare);
        let m = d.memory.unwrap();
        let suivi = Suivi::ouvrir(&d, &o, 83, &m).unwrap();
        assert!(!suivi.actif(&d));
        d.state = State::Active;
        assert!(suivi.actif(&d));
        assert!(Suivi::ouvrir(&d, &o, 83, &m).is_none());
        assert!(!suivi.actif(&exemple(EcartEmprunt::PublicationAncienne)));
        d.memory.as_mut().unwrap().iova[4] ^= 4096;
        assert!(!suivi.actif(&d));
        d.memory = Some(m);
        // Le témoin impose l'état local et appelle le vrai close logiciel.
        d.state = State::Quarantine;
        assert!(!d.fin_emprunt(true, (83, 7), 1));
        let bail = d.lease.unwrap();
        d.engine.close(bail).unwrap();
        assert!(!suivi.actif(&d));
        assert!(!d.fin_emprunt(false, (83, 7), 1));
        assert!(!d.fin_emprunt(true, (83, 6), 1));
        assert!(suivi.ferme(&d, true));
    }

    #[test]
    fn titulaire_retrait_sans_confusion_de_bail() {
        let o = origine();
        let d = exemple(EcartEmprunt::Prepare);
        let m = d.memory.unwrap();
        // L'état final est fourni. Le drainage n'est pas exercé sur hôte.
        let fin = exemple(EcartEmprunt::Retire);
        assert!(fin.emprunter_voisin().is_none());
        for (bail, did) in [((82, 7), 1), ((83, 8), 1), ((83, 7), 2)] {
            assert!(!fin.fin_emprunt(false, bail, did));
        }
        assert!(!fin.fin_emprunt(true, (83, 7), 1));
        assert!(!exemple(EcartEmprunt::Vide).fin_emprunt(false, (83, 7), 1));
        let suivi = Suivi::ouvrir(&d, &o, 83, &m).unwrap();
        assert!(suivi.ferme(&fin, false));
    }

    #[cfg(suivi_double)]
    fn double(s: Suivi<'_>, d: &Domain) {
        s.ferme(d, false);
        s.ferme(d, true);
    }

    // Le refus de référence ne doit pas rendre le constat indépendant
    // de la vie du domaine, même si les champs descriptifs sont copiables.
    #[cfg(constat_emprunte)]
    fn constat_perime(d: &mut Domain) -> (u64, u64) {
        let c = super::physical_dma::superviseur_nvme::observer(d).unwrap();
        d.state = State::Quarantine;
        c.vue().bail()
    }

    #[cfg(domaine_emprunte)]
    fn mutation_interdite(d: &mut Domain) -> bool {
        let vue = d.emprunter_voisin().unwrap();
        d.state = State::Quarantine;
        vue.actif()
    }
}
