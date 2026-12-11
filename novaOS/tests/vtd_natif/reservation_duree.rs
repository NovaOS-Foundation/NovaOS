// SPDX-License-Identifier: MIT
// Inclus seulement par la régie hôte. Aucun appel de processus invité.
use reservation::{BorneDetention, Detention, Persistance};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::SeqCst};

#[derive(Default)]
struct Observations {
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
        (t.veto != Some(borne)
            && h.ruptures.load(SeqCst) == t.origine
            && attendu == vue.bar
            && self.alias == vue.cible.sid
            && self.ram.is_none()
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
        let objet = Box::new(Detention::nouvelle(71, regie(None), l, temoin_duree));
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
            AnnulationIncertaine | OrigineAbsente => {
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
        AnnulationIncertaine | OrigineAbsente => vec![],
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
