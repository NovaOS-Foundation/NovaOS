// SPDX-License-Identifier: MIT
// Inclus seulement par la régie hôte. Aucun appel de processus invité.
use reservation::{BorneDetention, Detention, Persistance};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};

#[derive(Default)]
struct Observations {
    extraits: AtomicUsize,
    ranges: AtomicUsize,
    scelles: AtomicUsize,
    activites: AtomicUsize,
    rouvrir_apres_scellement: std::sync::atomic::AtomicBool,
    couvert: std::sync::atomic::AtomicBool,
    ruptures: AtomicUsize,
    visites: AtomicUsize,
    positions: [AtomicUsize; 5],
}
struct Intervalle {
    origine: usize,
    historique: Arc<Observations>,
    veto: Option<BorneDetention>,
}
impl Persistance<u64> for Regie {
    type Temoin = Intervalle;

    fn verifier_intervalle(
        &self,
        cle: &u64,
        lot: &Lot,
        t: &Intervalle,
        vue: &VuePubliee<'_>,
        borne: BorneDetention,
    ) -> Option<()> {
        // Adresses utilisées exclusivement pour comparer l'identité des
        // objets du banc. Aucun déréférencement ou fournisseur matériel.
        let h = &t.historique;
        let n = h.visites.fetch_add(1, SeqCst);
        for (memoire, adresse) in h.positions.iter().zip([
            std::ptr::from_ref(self).addr(),
            std::ptr::from_ref(lot).addr(),
            std::ptr::from_ref(t).addr(),
            lot.pages.as_ptr().addr(),
            vue.cartes.as_ptr().addr(),
        ]) {
            assert_ne!(adresse, 0);
            if n == 0 {
                memoire.store(adresse, SeqCst);
            } else {
                assert_eq!(memoire.load(SeqCst), adresse);
            }
        }
        let attendu =
            self.verifier_lot(cle, lot, vue.canal, vue.cible, vue.destination, vue.cartes)?;
        if let Some(ram) = &self.ram {
            ram.continuite(borne)?;
        }
        (t.veto != Some(borne)
            && h.ruptures.load(SeqCst) == t.origine
            && attendu == vue.bar
            && self.alias == vue.cible.sid
            && self.appels.get()
                == if borne == BorneDetention::Annulation {
                    1
                } else {
                    (n + 1).min(3) as u8
                })
        .then_some(())
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Cas {
    DeuxReprises,
    FermetureAvant,
    AnnulationIncertaine,
    OrigineAbsente,
    DejaScelle,
    Partiel,
    RuptureReparee,
    FermetureIntercalee,
    Sortie,
    Remplacement,
    Revocation,
    FermetureEnCours,
    FermetureAuRetour,
    DernierePage,
    Route,
    Epoque,
    Identite,
    Historique,
}

fn exercer_duree(alx: bool, cas: Cas) {
    use Cas::*;
    let (token, mut l) = preparer(
        alx,
        if cas == Partiel {
            Panne::Attente(1)
        } else {
            Panne::Aucune
        },
    );
    let avant = bilan();
    let historique = Arc::new(Observations::default());
    let temoin_duree = Intervalle {
        historique: Arc::clone(&historique),
        origine: 0,
        veto: match cas {
            OrigineAbsente => Some(BorneDetention::Publication(Phase::Avant)),
            AnnulationIncertaine => Some(BorneDetention::Annulation),
            _ => None,
        },
    };
    let n = if alx { 264 } else { 263 };
    if cas == Historique {
        assert_eq!(
            ipc::lancer(Some((&mut regie(None), &mut l)), 71, false),
            Issue::Publie
        );
        assert_eq!(ipc::reprendre(), Issue::Refus);
        ipc::expose(true);
    } else {
        if matches!(cas, FermetureAvant | AnnulationIncertaine) {
            ipc::programmer_fermeture();
        }
        let regie = regie(None);
        if cas == DejaScelle {
            // Le compteur nul appartient à une prise achevée et non à ce lot.
            assert!(regie.suivi.ouvrir_pour_prise());
            assert!(regie.suivi.geler());
            assert!(regie.suivi.sceller());
            assert_eq!(regie.suivi.nombre(), 0);
        }
        let objet = Box::new(Detention::nouvelle(71, regie, l, temoin_duree));
        let issue = ipc::installer(objet);
        match cas {
            FermetureAvant => {
                assert_eq!(issue, Issue::Annule);
                assert_eq!(historique.visites.load(SeqCst), 2);
                ipc::vide();
                assert_eq!(ipc::reprendre(), Issue::Refus);
                assert_eq!(bilan(), (avant.0 - n, avant.1 + n));
                assert!(depots().is_empty());
                temoin();
                println!(
                    "OEM detenu alx={alx} {cas:?} avant={avant:?} apres={:?} rendu={n} qi=[]",
                    bilan()
                );
                return;
            }
            AnnulationIncertaine | OrigineAbsente | DejaScelle => {
                assert_eq!(issue, Issue::Conserve(Phase::Avant));
                assert!(depots().is_empty());
            }
            Partiel => assert_eq!(issue, Issue::Conserve(Phase::Contextes)),
            _ => {
                assert_eq!(issue, Issue::Publie);
                assert_eq!(historique.visites.load(SeqCst), 3);
                let mut initial = depots();
                let cadres = || {
                    let slot = UNITES.lock();
                    let d = &slot[0].domaines[0];
                    d.pages
                        .iter()
                        .chain(&d.arbre)
                        .map(|p| p.pa)
                        .collect::<Vec<_>>()
                };
                let debut = cadres();
                assert_eq!(debut.len(), n);
                // Ce verrou non réentrant a été libéré après la publication.
                assert_eq!(ipc::reprendre(), Issue::Maintenu);
                assert_eq!(historique.visites.load(SeqCst), 4);
                assert_eq!(cadres(), debut);
                ipc::perimes();
                match cas {
                    DeuxReprises => ipc::conflit(false),
                    FermetureEnCours => ipc::conflit(true),
                    FermetureAuRetour => ipc::fermer_au_retour(),
                    FermetureIntercalee => ipc::fermeture(),
                    Revocation => ipc::revoquer(),
                    Sortie => ipc::perte_processus(),
                    Remplacement => ipc::remplacer_processus(),
                    RuptureReparee => {
                        // La garde instantanée est de nouveau bonne, mais
                        // le témoin garde la rupture de l'intervalle.
                        historique.ruptures.fetch_add(1, SeqCst);
                    }
                    DernierePage => UNITES.lock()[0].domaines[0]
                        .arbre
                        .last()
                        .unwrap()
                        .mem
                        .w64(4088, 1),
                    Route => {
                        UNITES.lock()[0].service[2].mem.w64(96, 0);
                        // La trace inclut précisément cette injection du banc.
                        initial.push((1, 96, 0));
                        assert_eq!(depots(), initial);
                    }
                    Epoque => UNITES.lock()[0].domaines[0].epoque += 1,
                    Identite => UNITES.lock()[0].domaines[0].incarnation += 1,
                    _ => unreachable!(),
                }
                let retour = ipc::reprendre();
                match cas {
                    DeuxReprises => {
                        assert_eq!(retour, Issue::Maintenu);
                        assert_eq!(historique.visites.load(SeqCst), 5);
                        ipc::fermeture();
                    }
                    FermetureIntercalee | Sortie | Remplacement | Revocation => {
                        assert_eq!(retour, Issue::Refus);
                        assert_eq!(historique.visites.load(SeqCst), 4);
                    }
                    _ => assert_eq!(retour, Issue::Conserve(Phase::Reprise)),
                }
                assert_eq!(debut, cadres());
                assert_eq!(depots(), initial);
            }
        }
    }
    ipc::conserve(n - 5);
    ipc::ancienne_annulation();
    assert!(ouvrir(NIC, 8).is_err());
    assert!(retirer_ferme(token).is_err());
    assert_eq!(avant, bilan());
    let slot = UNITES.lock();
    let u = &slot[0];
    voisin(u);
    let d = &u.domaines[0];
    assert_eq!(d.token, Some(token));
    assert_eq!(d.irq, Some((6, 0x56)));
    assert_eq!(d.pages.len() + d.arbre.len(), n);
    assert!(!d.moteurs && !d.emprunt);
    let commandes: Vec<_> = depots().iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
    let attendues = match cas {
        AnnulationIncertaine | OrigineAbsente | DejaScelle => vec![],
        Partiel => vec![48],
        _ => vec![48, 80],
    };
    assert_eq!(commandes, attendues);
    assert_eq!(d.did_present, !attendues.is_empty());
    assert_eq!(d.route.is_some(), attendues.len() == 2);
    println!(
        "OEM detenu alx={alx} {cas:?} avant={avant:?} apres={:?} visites={} retenus={n} rendu=0 qi={commandes:?} voisin=ok",
        bilan(),
        historique.visites.load(SeqCst)
    );
}

#[test]
fn refus_suivi_irq_deja_scelle() {
    for alx in [false, true] {
        std::thread::spawn(move || exercer_duree(alx, Cas::DejaScelle))
            .join()
            .unwrap();
    }
}

#[test]
fn detention_persistante() {
    use Cas::*;
    for alx in [false, true] {
        for cas in [
            DeuxReprises,
            FermetureAvant,
            AnnulationIncertaine,
            OrigineAbsente,
            Partiel,
            RuptureReparee,
            FermetureIntercalee,
            Sortie,
            Remplacement,
            Revocation,
            FermetureEnCours,
            FermetureAuRetour,
            DernierePage,
            Route,
            Epoque,
            Identite,
            Historique,
        ] {
            std::thread::spawn(move || exercer_duree(alx, cas))
                .join()
                .unwrap();
        }
    }
}

// Cette sonde appartient uniquement à la régie de test. Le port reste
// propriété du transport. Aucun accès de production par son adresse.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum CasPlan {
    Nominal,
    SansDroit,
    Etranger,
    DernierMot,
    AvantFermeture,
    Sortie,
    RuptureAvant,
    RuptureApres,
    RupturePendant,
    RuptureRetour,
    PrisePerdue,
    Omission,
    FermerPendant,
    Retour,
    ConflitFerme,
    PortVide,
    Occupe,
    Etat,
    Feuille,
    Sem,
    Source,
    Image,
    ApresFermeture,
}
struct SondePlan {
    cas: CasPlan,
    historique: Arc<Observations>,
    adresse: AtomicUsize,
    prises: AtomicUsize,
    controles: AtomicUsize,
    ecrits: AtomicUsize,
    lus: AtomicUsize,
}
impl reservation::ProgrammationPersistante<u64> for Regie {
    fn consulter_port(&self, action: impl FnOnce(&Port<'_, u64>) -> Option<()>) -> Option<()> {
        let t = self.transport();
        let h = t.sonde.as_ref()?;
        let i = h.controles.fetch_add(1, SeqCst);
        if h.cas == CasPlan::Omission && i == 1 {
            // Le fournisseur rapporte le succès sans avoir présenté le port.
            return Some(());
        }
        let _occupe = if h.cas == CasPlan::Occupe && i == 1 {
            Some(t.port.try_borrow_mut().ok()?)
        } else {
            None
        };
        let p = t.port.try_borrow().ok()?;
        let port = p.as_ref()?;
        assert_eq!(h.adresse.load(SeqCst), std::ptr::from_ref(port).addr());
        assert_eq!(t.emprunts.get(), 1);
        assert!(!t.actif.get());
        action(port)
    }
}
impl Transport {
    fn continuite(&self, borne: BorneDetention) -> Option<()> {
        use CasPlan::*;
        let s = self.sonde.as_ref()?;
        if borne == BorneDetention::Programmation(Etape::Acces(4)) && s.cas == RupturePendant {
            s.historique.ruptures.fetch_add(1, SeqCst);
        }
        if borne == BorneDetention::Reprise && s.controles.load(SeqCst) == 1 {
            // Injections du banc avant consultation, jamais dans le port.
            match s.cas {
                PrisePerdue => {
                    if self.alx {
                        self.cfg.poser(4, 0x80100002);
                    } else {
                        self.bar.poser(0xf00, 0);
                    }
                }
                PortVide => {
                    let p = self.port.try_borrow_mut().ok()?.take()?;
                    assert!(self.ecarte.try_borrow_mut().ok()?.replace(p).is_none());
                }
                Etat => {
                    let mut p = self.port.try_borrow_mut().ok()?;
                    assert!(
                        p.as_mut()?
                            .appliquer(&72, super::super::super::port_oem::Ordre::Prendre, None)
                            .is_none()
                    );
                }
                _ => (),
            }
        }
        if borne == BorneDetention::PortPris {
            (self.cfg.lire(4) == 0x80100402 && self.ecrits.get() == 10 && self.emprunts.get() == 1)
                .then_some(())?;
            if self.alx {
                (self.image.get()? == core::array::from_fn(|j| self.attendu()[j].2))
                    .then_some(())?;
            } else {
                (self.bar.lire(0xf00) == 32).then_some(())?;
            }
            if s.cas == RuptureRetour && s.controles.load(SeqCst) == 1 {
                s.historique.ruptures.fetch_add(1, SeqCst);
            }
            if s.cas == Retour && s.controles.load(SeqCst) == 1 {
                ipc::fermer_prochain_retour();
            }
        }
        Some(())
    }
}
fn exercer_plan(alx: bool, cas: CasPlan) {
    use CasPlan::*;
    let (token, lot) = preparer(alx, Panne::Aucune);
    let initial = bilan();
    let n = if alx { 264 } else { 263 };
    let c = lot.cible;
    let (mut pilote, bail) = ouvrir_pilote(alx, &lot);
    let h = Arc::new(SondePlan {
        cas,
        historique: Arc::default(),
        adresse: 0.into(),
        prises: 0.into(),
        controles: 0.into(),
        ecrits: 0.into(),
        lus: 0.into(),
    });
    let faute = match cas {
        FermerPendant => Faute::Fin(Etape::Acces(4)),
        Feuille => Faute::FeuilleModifiee,
        Sem => Faute::Sem,
        Source => Faute::SansSource,
        Image => Faute::Image,
        _ => Faute::Aucune,
    };
    let mut r = regie(None);
    let mut t = Transport::neuf(c, alx, faute);
    let attendu = t.attendu();
    t.sonde = Some(h.clone());
    r.ram = Some(t);
    let preuve = Intervalle {
        origine: 0,
        historique: h.historique.clone(),
        veto: None,
    };
    let objet = if cas == SansDroit {
        Detention::nouvelle(71, r, lot, preuve)
    } else {
        Detention::avec_anneaux(71, r, lot, preuve)
    };
    assert_eq!(ipc::installer(Box::new(objet)), Issue::Publie);
    let cadres = || {
        let slot = UNITES.lock();
        let d = &slot[0].domaines[0];
        assert!(!d.moteurs && !d.emprunt && d.did_present);
        assert_eq!(d.token, Some(token));
        assert_eq!(d.route, Some((0x56, 1)));
        assert_eq!(d.irq, Some((6, 0x56)));
        voisin(&slot[0]);
        d.pages
            .iter()
            .chain(&d.arbre)
            .map(|p| p.pa)
            .collect::<Vec<_>>()
    };
    let originaux = cadres();
    assert_eq!(originaux.len(), n);
    assert_eq!(h.historique.visites.load(SeqCst), 3);
    ipc::perimes();
    let demande = reservation::Proposition(c, attendu);
    ipc::refuser_programme_etranger(demande);
    match cas {
        AvantFermeture => ipc::fermeture(),
        Sortie => ipc::perte_processus(),
        RuptureAvant => {
            h.historique.ruptures.fetch_add(1, SeqCst);
        }
        Nominal => ipc::conflit(false),
        ConflitFerme => ipc::conflit(true),
        _ => (),
    }
    let mut issue = None;
    let accepte = pilote.soumettre_anneaux(bail, |mots| {
        let mut plan = mots.map(|m| (m.offset, m.bits, m.valeur));
        assert_eq!(plan, attendu);
        let mut origine = c;
        if cas == Etranger {
            origine.incarnation += 1;
        }
        if cas == DernierMot {
            plan[9].2 ^= 1;
        }
        let res = ipc::programmer_detenu(reservation::Proposition(origine, plan));
        issue = Some(res);
        res == Issue::Programme
    });
    let res = issue.unwrap();
    let e = match cas {
        SansDroit | Etranger | DernierMot | AvantFermeture | Sortie | RuptureAvant
        | ConflitFerme | Source => 0,
        Sem | Feuille | RupturePendant | FermerPendant => 1,
        _ => 10,
    };
    assert_eq!(h.ecrits.load(SeqCst), e, "{alx} {cas:?} {res:?}");
    assert_eq!(h.prises.load(SeqCst), usize::from(e > 0));
    assert_eq!(accepte.is_ok(), res == Issue::Programme);
    assert_eq!(cadres(), originaux);
    let mut reprise = None;
    match cas {
        AvantFermeture | Sortie => assert_eq!(res, Issue::Refus),
        SansDroit => {
            assert_eq!(res, Issue::Refus);
            assert_eq!(ipc::reprendre(), Issue::Maintenu);
            ipc::fermeture();
        }
        Nominal | PortVide | Occupe | Etat | RuptureApres | ApresFermeture | PrisePerdue
        | Omission => {
            assert_eq!(res, Issue::Programme);
            assert_eq!(h.lus.load(SeqCst), if alx { 18 } else { 20 });
            assert_eq!(h.controles.load(SeqCst), 1);
            if cas == RuptureApres {
                h.historique.ruptures.fetch_add(1, SeqCst);
            }
            if cas == ApresFermeture {
                ipc::fermeture();
            }
            let revu = ipc::reprendre();
            reprise = Some(revu);
            if cas == Nominal {
                assert_eq!(revu, Issue::Maintenu);
                assert_eq!(h.controles.load(SeqCst), 2);
                ipc::perimes();
                assert_eq!(ipc::programmer_detenu(demande), Issue::Refus);
                assert_eq!(ipc::reprendre(), Issue::Maintenu);
                assert_eq!(h.controles.load(SeqCst), 4);
                ipc::fermeture();
            } else if cas == ApresFermeture {
                assert_eq!(revu, Issue::Refus);
            } else {
                assert!(matches!(revu, Issue::Conserve(_)));
            }
        }
        _ => assert!(matches!(res, Issue::Conserve(_)), "{cas:?} {res:?}"),
    }
    assert_eq!(ipc::programmer_detenu(demande), Issue::Refus);
    ipc::conserve(n - 5);
    ipc::ancienne_annulation();
    assert!(ouvrir(NIC, 8).is_err() && retirer_ferme(token).is_err());
    assert_eq!(cadres(), originaux);
    assert_eq!(bilan(), initial);
    assert_eq!(h.ecrits.load(SeqCst), e);
    assert_eq!(h.prises.load(SeqCst), usize::from(e > 0));
    let qi: Vec<_> = depots().iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
    assert_eq!(qi, [48, 80]);
    println!(
        "OEM plan alx={alx} {cas:?} publication=ok programme={res:?} reprise={reprise:?} prises={} consultations={} ecrits={e} lus={} retenus={n} rendu=0 qi={qi:?} voisin=ok",
        h.prises.load(SeqCst),
        h.controles.load(SeqCst),
        h.lus.load(SeqCst)
    );
}
#[test]
fn programmation_entre_deux_reprises() {
    use CasPlan::*;
    for alx in [false, true] {
        for cas in [
            Nominal,
            SansDroit,
            Etranger,
            DernierMot,
            AvantFermeture,
            Sortie,
            RuptureAvant,
            RuptureApres,
            RupturePendant,
            RuptureRetour,
            PrisePerdue,
            Omission,
            FermerPendant,
            Retour,
            ConflitFerme,
            PortVide,
            Occupe,
            Etat,
            Feuille,
            Sem,
            Source,
            Image,
            ApresFermeture,
        ] {
            if !alx && matches!(cas, Source | Image) {
                continue;
            }
            std::thread::spawn(move || exercer_plan(alx, cas))
                .join()
                .unwrap();
        }
    }
}

// Seul fournisseur de fin persistante. Le journal d'activité est
// indépendant des compteurs de file et des échantillons de la carte.
impl reservation::FinPersistante<'static, u64> for Regie {
    fn extraire_port_pris(&mut self) -> Option<Port<'static, u64>> {
        self.extraire_exclusif()
    }
    fn verifier_histoire(
        &self,
        cle: &u64,
        lot: &Lot,
        temoin: &Intervalle,
        v: &VuePubliee<'_>,
        plan: &PlanAnneaux,
        borne: Borne,
    ) -> Option<()> {
        let t = self.transport();
        let h = t.sonde.as_ref()?;
        let suivi = &temoin.historique;
        assert_eq!(bilan(), self.initial);
        assert!(Arc::ptr_eq(&h.historique, suivi));
        for (case, p) in suivi.positions.iter().zip([
            std::ptr::from_ref(self).addr(),
            std::ptr::from_ref(lot).addr(),
            std::ptr::from_ref(temoin).addr(),
            lot.pages.as_ptr().addr(),
            v.cartes.as_ptr().addr(),
        ]) {
            assert_eq!(case.load(SeqCst), p);
        }
        let mut charge = t.attendu();
        if self.ecart == Ecart::PlanEtranger {
            charge[9].2 ^= 1;
        }
        if self.ecart == Ecart::Droit
            || !suivi.couvert.load(SeqCst)
            || suivi.ruptures.load(SeqCst) != temoin.origine
            || suivi.activites.load(SeqCst) != 0
            || *plan != charge
            || t.cible != v.cible
            || self.alias != v.cible.sid
            || self.verifier_lot(cle, lot, v.canal, v.cible, v.destination, v.cartes)? != v.bar
        {
            return None;
        }
        if borne == Rendre {
            assert_eq!(suivi.ranges.load(SeqCst), 1);
            assert!(!t.pointeurs.get() && !t.source.get());
            assert_eq!(t.ordres.get(), if t.alx { 4 } else { 3 });
            assert_eq!(self.ordre.get(), 11);
            // Après RetourPort, seules les observations épinglées subsistent.
            assert_eq!(
                t.derniere_borne.get(),
                Some(if self.etapes.get() == bornes(t.alx).count() {
                    Rendre
                } else {
                    RetourPort
                })
            );
            suivi.scelles.fetch_add(1, SeqCst);
        }
        Some(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum FinCas {
    Nominal,
    SansFin,
    FermeAvant,
    Mort,
    Conflit,
    DecisionPuisMort,
    ScellementInterrompu,
    Rupture,
    Inconnu,
    Activite,
    Mapping,
    Identite,
    Indisponible,
    Ecart(Ecart),
    Panne(Panne),
}

fn exercer_fin(alx: bool, cas: FinCas) {
    use FinCas as F;
    let panne = if let F::Panne(p) = cas {
        p
    } else {
        Panne::Aucune
    };
    let (token, lot) = preparer(alx, panne);
    let initial = bilan();
    let n = if alx { 264 } else { 263 };
    let c = lot.cible;
    let (mut pilote, bail) = ouvrir_pilote(alx, &lot);
    let h = Arc::new(SondePlan {
        cas: if cas == F::Indisponible {
            CasPlan::Occupe
        } else {
            CasPlan::Nominal
        },
        historique: Arc::default(),
        adresse: 0.into(),
        prises: 0.into(),
        controles: 0.into(),
        ecrits: 0.into(),
        lus: 0.into(),
    });
    let mut r = regie(None);
    if let F::Ecart(e) = cas {
        r.ecart = e;
    }
    let mut t = Transport::neuf(c, alx, Faute::Aucune);
    let attendu = t.attendu();
    t.sonde = Some(h.clone());
    r.ram = Some(t);
    let suivi = &h.historique;
    suivi.couvert.store(true, SeqCst);
    let preuve = Intervalle {
        origine: 0,
        historique: suivi.clone(),
        veto: None,
    };
    let objet = if cas == F::SansFin {
        Detention::avec_anneaux(71, r, lot, preuve)
    } else {
        Detention::avec_fin(71, r, lot, preuve)
    };
    assert_eq!(ipc::installer(Box::new(objet)), Issue::Publie);
    let cadres = || {
        let slot = UNITES.lock();
        voisin(&slot[0]);
        let d = &slot[0].domaines[0];
        assert!(!d.moteurs && !d.emprunt);
        assert_eq!(d.token, Some(token));
        assert_eq!(d.irq, Some((6, 0x56)));
        assert_eq!(d.destination_privee, Some(1));
        d.pages
            .iter()
            .chain(&d.arbre)
            .map(|p| p.pa)
            .collect::<Vec<_>>()
    };
    let debut = cadres();
    assert_eq!(debut.len(), n);
    assert_eq!(ipc::retirer_detenu(), Issue::Refus);
    pilote
        .soumettre_anneaux(bail, |mots| {
            let p = mots.map(|m| (m.offset, m.bits, m.valeur));
            assert_eq!(p, attendu);
            ipc::programmer_detenu(reservation::Proposition(c, p)) == Issue::Programme
        })
        .unwrap();
    assert_eq!(cadres(), debut);
    assert_eq!(h.controles.load(SeqCst), 1);
    ipc::refuser_retrait_etranger();
    match cas {
        F::FermeAvant => ipc::fermeture(),
        F::Mort => ipc::perte_processus(),
        F::Conflit => ipc::conflit(true),
        F::Nominal => ipc::conflit(false),
        F::DecisionPuisMort => ipc::mort_apres_decision(),
        F::ScellementInterrompu => suivi.rouvrir_apres_scellement.store(true, SeqCst),
        F::Rupture => {
            suivi.ruptures.fetch_add(1, SeqCst);
        }
        F::Inconnu => suivi.couvert.store(false, SeqCst),
        F::Activite => {
            let mut dette = 0;
            for evenement in [1, -1] {
                dette += evenement;
                suivi.activites.fetch_add(1, SeqCst);
            }
            assert_eq!(dette, 0);
        }
        F::Mapping => UNITES.lock()[0].domaines[0]
            .arbre
            .last()
            .unwrap()
            .mem
            .w64(4088, 1),
        F::Identite => UNITES.lock()[0].domaines[0].incarnation += 1,
        _ => (),
    }
    let issue = ipc::retirer_detenu();
    let ok = matches!(cas, F::Nominal | F::DecisionPuisMort);
    let rendu = if ok { n } else { 0 };
    let solde = bilan();
    assert_eq!(solde, (initial.0 - rendu, initial.1 + rendu));
    let coups = depots();
    let qi: Vec<_> = coups.iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
    let prets = suivi.extraits.load(SeqCst);
    assert_eq!(prets, suivi.ranges.load(SeqCst));
    let transfert = matches!(cas, F::Nominal | F::DecisionPuisMort | F::ScellementInterrompu | F::Panne(_))
        || matches!(cas,F::Ecart(e) if !matches!(e,Ecart::Droit | Ecart::PretOmis | Ecart::PlanEtranger));
    assert_eq!(prets, usize::from(transfert));
    let commandes = match cas {
        F::Panne(Panne::Attente(i) | Panne::Relire(i)) => i as usize,
        F::Nominal
        | F::DecisionPuisMort
        | F::ScellementInterrompu
        | F::Ecart(
            Ecart::TraitementTardif
            | Ecart::SourcesOuvertes
            | Ecart::PerteAuRetour
            | Ecart::FermetureAuRetour
            | Ecart::Fin(Rendre)
            | Ecart::Veto(Rendre)
            | Ecart::FeuilleFinale,
        ) => 5,
        _ => 2,
    };
    assert_eq!(qi, &[48, 80, 112, 160, 208][..commandes]);
    assert_eq!(h.prises.load(SeqCst), 1);
    assert_eq!(h.ecrits.load(SeqCst), 10);
    assert_eq!(h.lus.load(SeqCst), if alx { 18 } else { 20 });
    if ok {
        assert_eq!(issue, Issue::Rendu);
        assert_eq!(qi, [48, 80, 112, 160, 208]);
        assert_eq!(prets, 1);
        assert_eq!(suivi.scelles.load(SeqCst), 2);
        ipc::vide();
        if cas == F::DecisionPuisMort {
            ipc::mort_confirmee();
        }
        let slot = UNITES.lock();
        let u = &slot[0];
        voisin(u);
        let d = &u.domaines[0];
        assert!(d.token.is_none() && d.pages.is_empty() && d.arbre.is_empty());
        assert!(
            !d.quarantaine
                && !d.did_present
                && d.route.is_none()
                && d.irq.is_none()
                && d.destination_privee.is_none()
        );
        assert_eq!((u.queue, u.sequence), (208, 5));
        u.verifier().unwrap();
    } else {
        if matches!(cas, F::FermeAvant | F::Mort | F::SansFin) {
            assert_eq!(issue, Issue::Refus);
            if cas == F::SansFin {
                ipc::fermeture();
            }
        } else {
            assert!(matches!(issue, Issue::Conserve(_)), "{cas:?} {issue:?}");
        }
        assert_eq!(cadres(), debut);
        ipc::conserve(n - 5);
        ipc::ancienne_annulation();
        assert!(ouvrir(NIC, 8).is_err());
    }
    assert_eq!(ipc::retirer_detenu(), Issue::Refus);
    assert_eq!(ipc::reprendre(), Issue::Refus);
    assert!(retirer_ferme(token).is_err());
    assert_eq!(depots(), coups);
    assert_eq!(bilan(), solde);
    println!(
        "OEM fin alx={alx} cas={cas:?} issue={issue:?} prises=1 ecrits=10 transfert={prets} ranges={} qi={qi:?} rendu={rendu} reserve={} voisin=ok double=refus",
        suivi.ranges.load(SeqCst),
        n - rendu
    );
}

#[test]
fn refus_suivi_irq_rouvert_apres_retour() {
    for alx in [false, true] {
        std::thread::spawn(move || exercer_fin(alx, FinCas::ScellementInterrompu))
            .join()
            .unwrap();
    }
}

#[test]
fn retrait_persistant_sans_activite() {
    use FinCas as F;
    for alx in [false, true] {
        let mut cas = vec![
            F::Nominal,
            F::SansFin,
            F::FermeAvant,
            F::Mort,
            F::Conflit,
            F::DecisionPuisMort,
            F::Rupture,
            F::Inconnu,
            F::Activite,
            F::Mapping,
            F::Identite,
            F::Indisponible,
        ];
        for e in [
            Ecart::Droit,
            Ecart::PretOmis,
            Ecart::PlanEtranger,
            Ecart::Pointeurs,
            Ecart::Cause,
            Ecart::TraitementTardif,
            Ecart::SourcesOuvertes,
            Ecart::PerteAuRetour,
            Ecart::FermetureAuRetour,
            Ecart::Fin(Drainage),
            Ecart::Fin(Rendre),
            Ecart::Veto(Rendre),
            Ecart::FeuilleFinale,
            Ecart::ActiviteBme,
            Ecart::ArmePuisArrete,
            Ecart::TraficSolde,
            Ecart::PretRendu,
        ] {
            cas.push(F::Ecart(e));
        }
        if alx {
            cas.extend([
                F::Ecart(Ecart::ImageAbsente),
                F::Ecart(Ecart::ImageDivergente),
            ]);
        }
        for i in 3..=5 {
            cas.extend([F::Panne(Panne::Attente(i)), F::Panne(Panne::Relire(i))]);
        }
        for c in cas {
            std::thread::spawn(move || exercer_fin(alx, c))
                .join()
                .unwrap();
        }
    }
}

impl Regie {
    fn extraire_exclusif(&mut self) -> Option<Port<'static, u64>> {
        let t = self.transport();
        let h = t.sonde.as_ref()?;
        if t.actif.get()
            || t.emprunts.get() != 1
            || self.ecart == Ecart::PretOmis
            || h.historique.extraits.load(SeqCst) != 0
        {
            return None;
        }
        let mut place = t.port.try_borrow_mut().ok()?;
        let p = place.as_ref()?;
        if std::ptr::from_ref(p).addr() != h.adresse.load(SeqCst) {
            return None;
        }
        let port = place.take()?;
        h.historique.extraits.fetch_add(1, SeqCst);
        t.actif.set(true);
        Some(port)
    }
    fn ranger_exclusif(&mut self, port: Port<'static, u64>) -> Option<()> {
        // Le déplacement est définitif. Même un échec du rangement
        // normal laisse le port en propriété de la régie du dépôt.
        let Some(t) = self.ram.as_mut() else {
            self.secours = Some(port);
            return None;
        };
        let actif = t.actif.replace(false);
        if let Some(h) = &t.sonde {
            h.historique.ranges.fetch_add(1, SeqCst);
            if h.historique.rouvrir_apres_scellement.load(SeqCst) {
                // Imposer une rupture après RetourPort. Le même compteur et
                // l'absence d'incident ne rétablissent pas le scellement.
                assert!(self.suivi.ouvrir());
                assert!(self.suivi.geler());
                assert!(!self.suivi.incident() && !self.suivi.ouvert());
                assert_eq!(self.suivi.nombre(), 0);
            }
        }
        if !actif
            || t.port.get_mut().is_some()
            || (t.sonde.is_some() && self.ecart == Ecart::PerteAuRetour)
        {
            self.secours = Some(port);
            return None;
        }
        *t.port.get_mut() = Some(port);
        if self.ecart == Ecart::FermetureAuRetour {
            ipc::fermeture();
        }
        (self.ecart != Ecart::PerteAuRetour).then_some(())
    }
}
