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

pub(crate) use pci_inventory::attribution_pci;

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

    use novaos_vtd_multi::remise_plateforme::partage::voisin::TitreBar;

    // Faits de l'exemple déterminés par le fabric PCI, la table de test
    // et les mots de contexte préparés séparément dans vtd_lab::exemple.
    pub(crate) fn exemple_avec_titres(
        cas: EcartEmprunt,
        titres: Option<&[TitreBar]>,
    ) -> ManuallyDrop<Domain> {
        let mut d = exemple(cas);
        let unite = super::dmar_fictive::unite();
        let mut s =
            Stockage::reserver(attribution_pci::Source::essai().unwrap(), &d.bar, unite).unwrap();
        let (modele, bail) = super::vtd_lab::exemple(EcartEmprunt::Prepare, 48);
        let moteur = modele.emprunter_nvme(bail).unwrap();
        assert!(s.lier(&d.bar, &moteur));
        if let Some(titres) = titres {
            let fourniture = attribution_pci::Attribution {
                demarrage: [13; 16],
                identite: (0, 48, 0x0010_1b36, 0x010802),
                index: 0,
                bar: (0xc0_0000_0000, 16_384),
                unite,
                did: 1,
                bail: (83, 7),
            };
            s.source
                .deleguer_essai(&s.jeton, fourniture, titres)
                .unwrap();
        }
        match cas {
            EcartEmprunt::Retire => assert!(s.retirer(&d.bar, (83, 7))),
            EcartEmprunt::Quarantaine => s.conserver(),
            _ => {}
        }
        d.stockage = Some(s);
        d
    }

    pub(crate) fn revoquer(d: &mut Domain) {
        let s = d.stockage.as_mut().unwrap();
        s.source.revoquer(&s.jeton).unwrap();
    }

    #[cfg(titre_emprunte)]
    fn revoquer_pendant_emprunt(d: &mut Domain) -> u16 {
        let vue = d.emprunter_voisin().unwrap();
        let t = vue.titres().unwrap().unwrap();
        revoquer(d);
        t.local().did
    }

    #[cfg(affectation_echappee)]
    fn retenir_affectation(
        d: &Domain,
        obs: &crate::amont::mmio::Observation<'_>,
        h: &crate::amont::mmio::Pont,
    ) {
        let v = d.emprunter_voisin().unwrap();
        let r = v.titres().unwrap().unwrap();
        let mut retenue = None;
        let _ = attribution_pci::recenser_avec_stockage(obs, h, &r, |preuve| {
            retenue = Some(preuve);
            Ok(())
        });
        drop(retenue);
    }

    #[test]
    fn titulaire_diagnostic_de_passe_sans_stockage() {
        use crate::amont::passe_nvme::{Essai::*, Fabric::*, sur_stockage};
        for cas in [Conforme, Aval, Epuise, Retrait, Tardif, Veto] {
            sur_stockage(cas, Historique, |obs, h| {
                let bilan = attribution_pci::recenser_sans_stockage(obs, h);
                let issue = obs.traces.corroboration_nvme().unwrap();
                match cas {
                    Conforme | Aval => {
                        assert!(bilan.is_ok());
                        assert_eq!(issue, Ok(()));
                    }
                    Epuise => {
                        assert!(bilan.is_ok());
                        assert_eq!(issue, Err("memoire visites NVMe"));
                    }
                    _ => {
                        assert!(bilan.is_err());
                        assert_eq!(issue, Err(bilan.err().unwrap()));
                    }
                }
                let n = obs.traces.retraits.get();
                assert!(n > 0);
                assert!(attribution_pci::recenser_sans_stockage(obs, h).is_err());
                assert_eq!(n, obs.traces.retraits.get());
            });
        }
        sur_stockage(Conforme, Historique, |obs, h| {
            assert!(obs.recenser_stockage(h, |_, _| Ok(())).is_ok());
            assert_eq!(obs.traces.corroboration_nvme(), Some(Err("projection NVMe non demandee")));
        });
    }

    fn titre_passe() -> TitreBar {
        TitreBar {
            adresse: novaos_vtd_multi::Adresse { segment: 0, rid: 48 },
            did: 1,
            proprietaire: 83,
            generation: 7,
            plage: novaos_vtd_multi::Plage { debut: 0xc0_0000_0000, octets: 16384 },
        }
    }

    #[test]
    fn titulaire_affectation_et_priorite() {
        use super::{block::io, physical_dma::superviseur_nvme::{Motif::*, observer, observer_avec}};
        use crate::amont::passe_nvme::{Essai::Conforme, Fabric::*, sur_stockage};
        use attribution_pci::Refus;
        io::initialiser();
        let valide = titre_passe();
        let autre = TitreBar { generation: 6, ..valide };
        for (fabric, page, attendu) in [
            (Stockage, Some(valide), Origine),
            (Taille, Some(valide), AffectationInvalide(Refus::Discordance)),
            (Identite, Some(valide), AffectationInvalide(Refus::Discordance)),
            (Historique, Some(valide), AffectationInvalide(Refus::Discordance)),
            (Identite, None, TitresAbsents),
            (Identite, Some(autre), TitresInvalides(Refus::TitresInvalides)),
        ] {
            let d = exemple_avec_titres(EcartEmprunt::Prepare, page.map(|v| [v]).as_ref().map(|t| &t[..]));
            let v = d.emprunter_voisin().unwrap();
            let r = v.titres().unwrap().unwrap();
            let mut appels = 0;
            sur_stockage(Conforme, fabric, |obs, h| {
                let bilan = attribution_pci::recenser_avec_stockage(obs, h, &r, |preuve| {
                    let constat = observer_avec(&d, preuve).unwrap();
                    for _ in 0..2 {
                        let (manques, decision) = constat.examiner();
                        assert_eq!(decision, Err(attendu));
                        assert_eq!(manques.0, matches!(attendu, TitresAbsents | TitresInvalides(_)));
                        assert_eq!(manques.1, attendu != Origine);
                        assert!(manques.2 && manques.3);
                        appels += 1;
                    }
                    Ok(())
                });
                assert_eq!(bilan.is_ok(), attendu == Origine);
                assert_eq!(bilan.err(), obs.traces.corroboration_nvme().unwrap().err());
            });
            assert_eq!(appels, 2);
            if attendu == Origine {
                assert_eq!(observer(&d).unwrap().examiner().1, Err(SansAffectation));
            }
        }
        assert_eq!(io::bilan(), (0, 0));
    }

    #[test]
    fn titulaire_consommation_obligatoire_et_controle_du_retour() {
        use super::physical_dma::superviseur_nvme::{Motif::Origine, observer_avec};
        use crate::amont::passe_nvme::{Essai::Conforme, Fabric::Stockage, sur_stockage};
        for omission in [true, false] {
            let d = exemple_avec_titres(EcartEmprunt::Prepare, Some(&[titre_passe()]));
            let v = d.emprunter_voisin().unwrap();
            let r = v.titres().unwrap().unwrap();
            let mut appels = 0;
            sur_stockage(Conforme, Stockage, |obs, h| {
                let bilan = attribution_pci::recenser_avec_stockage(obs, h, &r, |preuve| {
                    appels += 1;
                    if !omission {
                        assert_eq!(observer_avec(&d, preuve).unwrap().examiner().1, Err(Origine));
                        let n = obs.traces.retraits.get();
                        assert!(obs.recenser(h).is_err());
                        assert_eq!(obs.traces.retraits.get(), n);
                    }
                    Ok(())
                });
                let motif = if omission {
                    "affectation NVMe non examinee"
                } else {
                    "reentree pendant la passe NVMe"
                };
                assert_eq!(bilan.err(), Some(motif));
            });
            assert_eq!(appels, 1);
        }
    }

    #[test]
    fn titulaire_passe_revoquee_ou_etrangere() {
        use super::{block::io, physical_dma::superviseur_nvme::{Motif::*, observer_avec}};
        use crate::amont::passe_nvme::{Essai::*, Fabric::*, sur_stockage};
        use attribution_pci::Refus;
        io::initialiser();
        for (cas, fabric) in [
            (Conforme, MotHaut), (Tardif, Stockage), (Retrait, Stockage),
            (Veto, Stockage), (Epuise, Stockage), (Reentree, Stockage), (Etrangere, Stockage),
        ] {
            let d = exemple_avec_titres(EcartEmprunt::Actif, Some(&[titre_passe()]));
            let v = d.emprunter_voisin().unwrap();
            let r = v.titres().unwrap().unwrap();
            let mut appels = 0;
            sur_stockage(cas, fabric, |obs, h| {
                let bilan = attribution_pci::recenser_avec_stockage(obs, h, &r, |preuve| {
                    appels += 1;
                    let constat = observer_avec(&d, preuve).unwrap();
                    assert_eq!(constat.examiner().1, Err(Origine));
                    let cause = match cas {
                        Reentree => {
                            let n = obs.traces.retraits.get();
                            assert_eq!(obs.recenser(h).err(), Some("reentree pendant la passe NVMe"));
                            assert_eq!(obs.traces.retraits.get(), n);
                            Refus::PasseRevoquee
                        }
                        Etrangere => {
                            // Champs identiques, mais autre gestionnaire et autre réservation.
                            let autre = exemple_avec_titres(EcartEmprunt::Actif, Some(&[titre_passe()]));
                            assert_eq!(observer_avec(&autre, preuve).unwrap().examiner().1,
                                       Err(AffectationInvalide(Refus::Discordance)));
                            Refus::Discordance
                        }
                        _ => panic!("appel après perte de la passe"),
                    };
                    assert_eq!(constat.examiner().1, Err(AffectationInvalide(cause)));
                    Ok(())
                });
                let issue = obs.traces.corroboration_nvme().unwrap();
                assert!(issue.is_err());
                assert_eq!(bilan.err(), issue.err());
            });
            assert_eq!(appels, usize::from(matches!(cas, Reentree | Etrangere)));
        }
        assert_eq!(io::bilan(), (0, 0));
    }

    #[test]
    fn titulaire_attribution_et_duree() {
        use super::EcartEmprunt::*;
        use attribution_pci::Refus;
        for cas in [Prepare, Actif] {
            let mut d = exemple_avec_titres(cas, None);
            let vue = d.emprunter_voisin().unwrap();
            let t = vue.titres().unwrap().unwrap();
            assert_eq!(t.local().bail, vue.bail());
            assert_eq!(t.local().bar, vue.bar_pci());
            assert_eq!(vue.mapping().1, 8192);
            assert_eq!(t.local().bar.1, 16384);
            assert_eq!(t.confronter(t.local()), Err(Refus::TitresAbsents));
            let s = d.stockage.as_mut().unwrap();
            // Autre demandeur, intersection limitée à la dernière page non mappée.
            let autre = (0, 56, 0x0010_1b36, 0x010802);
            let suffixe = (0xc0_0000_3000, 4096);
            assert!(matches!(
                s.source.reserver(autre, 0, suffixe, s.unite),
                Err(Refus::Conflit)
            ));
            revoquer(&mut d);
            assert!(matches!(
                d.emprunter_voisin().unwrap().titres(),
                Err(Refus::Conservee)
            ));
            let s = d.stockage.as_mut().unwrap();
            assert!(matches!(
                s.source.reserver(autre, 0, suffixe, s.unite),
                Err(Refus::Conflit)
            ));
        }
        for cas in [
            Retire,
            Quarantaine,
            Fermeture,
            SansBail,
            Epoque,
            PublicationAncienne,
        ] {
            let d = exemple_avec_titres(cas, None);
            assert!(d.emprunter_voisin().is_none());
        }
        assert!(exemple_avec_titres(Retire, None).fin_emprunt(false, (83, 7), 1));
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
            stockage: None,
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

    #[cfg(feature = "nvme-vues-lab")]
    mod plan_invite {
        use super::*;
        use lab::vues::{Affectation, Plan, Refus};
        const BAIL: (u64, u64) = (83, 7);
        const BASE: u64 = 0xc0_0000_0000;
        const UC: u64 = (1 << 63) | 0x1b;

        fn table() -> [(usize, u64); 2] {
            let va = memory::IO_BASE as usize + 324 * PAGE;
            [(va, BASE | UC), (va + PAGE, (BASE + 4096) | UC)]
        }

        #[test]
        fn seulement_les_deux_feuilles_nvme_du_domaine() {
            for cas in [EcartEmprunt::Prepare, EcartEmprunt::Actif] {
                let d = exemple(cas);
                memory::feuilles(&table());
                let v = d.verifier_vues(BAIL).unwrap().unwrap();
                assert_eq!(
                    (v.index, v.base, v.octets, v.mapping),
                    (0, BASE, 16384, 8192)
                );
                assert_eq!((v.sid, v.tgp, v.tiers), (48, 0x81000000, BASE + 12288));
                assert_eq!((v.offsets, v.feuilles), ([0, 0x5000], 2));
                assert_eq!(v.alias, Refus::ConflitVirtuel);
                assert_eq!(v.suffixe, Refus::ConflitPci);
                assert_eq!(memory::lectures(), 2);
                // Deuxième appel sur le même registre, après les deux conflits.
                assert!(d.verifier_vues(BAIL).unwrap().is_some());
                assert_eq!(memory::lectures(), 4);
                assert_eq!(d.registre_nvme().unwrap().bail(), BAIL);
            }
        }

        #[test]
        fn refus_avant_la_premiere_lecture() {
            memory::feuilles(&[]);
            let d = exemple(EcartEmprunt::Prepare);
            for b in [(82, 6), (83, 6), (82, 7), (0, 0)] {
                assert!(d.verifier_vues(b).unwrap().is_none());
            }
            for cas in [EcartEmprunt::Retire, EcartEmprunt::Quarantaine] {
                let d = exemple(cas);
                assert!(d.verifier_vues(BAIL).unwrap().is_none());
            }
            for cas in [
                EcartEmprunt::Partiel,
                EcartEmprunt::MauvaiseAdresse,
                EcartEmprunt::SansBail,
                EcartEmprunt::PublicationAncienne,
                EcartEmprunt::Memoire,
            ] {
                assert!(exemple(cas).verifier_vues(BAIL).is_err());
            }
            let mut incoherent = exemple(EcartEmprunt::Actif);
            incoherent.bar.poses[1] = None;
            assert!(incoherent.verifier_vues(BAIL).is_err());
            assert_eq!(memory::lectures(), 0);
        }

        #[test]
        fn feuille_effective_distincte_du_recu_de_pose() {
            let d = exemple(EcartEmprunt::Prepare);
            for i in 0..2 {
                for masque in [0x1000, 2, 8, 1 << 63] {
                    let mut pages = table();
                    pages[i].1 ^= masque;
                    memory::feuilles(&pages);
                    assert_eq!(
                        d.verifier_vues(BAIL).err(),
                        Some("feuille NVMe discordante")
                    );
                    assert_eq!(memory::lectures(), i + 1);
                }
            }
        }

        #[test]
        fn registre_origine_et_priorite_pci() {
            let mut d = exemple(EcartEmprunt::Prepare);
            // La fixture PCI hôte n'a pas le BAR5 AHCI de QMP. Inscrire
            // ici un demandeur de test distinct à cette seule adresse.
            d.demander_bar(84, 0x80000000, 4096).unwrap();
            let autre = exemple(EcartEmprunt::Prepare);
            let registre = d.registre.as_ref().unwrap();
            let reservation = d.registre_nvme().unwrap();
            let etrangere = autre.registre_nvme().unwrap();
            assert_eq!(reservation.bail(), etrangere.bail());
            let va = table()[0].0;
            let nvme = Plan {
                base_cpu: va,
                offsets: &[0, PAGE],
                pages: &[(0, BASE, va), (PAGE, BASE + 4096, va + PAGE)],
            };
            let tgp = Affectation {
                fonction: (0, 8, 0x15fc_8086, 0x020000),
                index: 0,
                bus: 0x8100_0000,
                physique: 0x8100_0000,
                octets: 128 * 1024,
                parent: (0x8100_0000, 128 * 1024),
            };
            let tester = |r: &lab::ReservationNvme<'_>, base: u64, v: usize| {
                let nic = Affectation {
                    bus: base,
                    physique: base,
                    parent: (base, tgp.octets),
                    ..tgp
                };
                let mac = Plan {
                    base_cpu: v,
                    offsets: &[0, 0x5000],
                    pages: &[(0, base, v), (0x5000, base + 0x5000, v + 0x5000)],
                };
                registre.separer_vues(r, 48, nic, &[], mac, nvme)
            };
            let libre = va + 2 * PAGE;
            assert_eq!(tester(&reservation, tgp.bus, libre), Ok(()));
            assert_eq!(tester(&etrangere, tgp.bus, libre), Err(Refus::Provenance));
            assert_eq!(
                tester(&reservation, tgp.bus, va),
                Err(Refus::ConflitVirtuel)
            );
            assert_eq!(tester(&reservation, BASE, va), Err(Refus::ConflitPci));
            assert_eq!(
                tester(&reservation, 0x80000000, libre),
                Err(Refus::ConflitPci)
            );
        }
    }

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
