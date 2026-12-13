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

    pub(crate) fn exemple(cas: EcartEmprunt) -> ManuallyDrop<Domain> {
        use EcartEmprunt::*;
        let (mut bar, ancien) = Bar::admitted(&super::pci_fictive::inventaire()).unwrap();
        assert_eq!((ancien, bar.command, bar.mapped), (7, 0x403, 0));
        let (moteur, bail) = vtd_lab::exemple(cas, bar.identity.1);
        let mut memoire = Memory {
            phase2_media: false,
            epoch: bail.epoch(),
            bar: Bar::va(0) as usize,
            len: 8192,
            cpu: [0; 6],
            iova: [0; 6],
        };
        bar.mapped = 2;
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

    #[cfg(domaine_emprunte)]
    fn mutation_interdite(d: &mut Domain) -> bool {
        let vue = d.emprunter_voisin().unwrap();
        d.state = State::Quarantine;
        vue.actif()
    }
}
