// SPDX-License-Identifier: MIT
// Le relais ne reçoit que la passe acceptée entière. Les trois contrôles
// suivants réempruntent le domaine courant sans réénumérer le bus.
mod passe_froide {
    use super::*;
    use crate::amont::{
        mmio::{ClePasse, PasseNvme},
        passe_nvme::{Essai, soumettre},
    };
    use remise_froide::relais_froid::{MotifAttribution as Motif, PeriodeBar};

    struct Source<'a, 'k, 'p> {
        entree: Cell<Option<(ClePasse<'k>, PasseNvme<'p>)>>,
        domaine: Option<&'a Stockage>,
        appels: Cell<usize>,
        consommations: Cell<usize>,
        motif: Cell<Option<Motif>>,
    }

    impl Superviseur for Source<'_, '_, '_> {
        fn observer(&self) -> Option<Detention<'_>> {
            use BorneStockage::{Decision, Entree, Passage, Retour};
            let rang = self.appels.get();
            let borne = self.domaine.map(|s| s.borne.get());
            assert!(matches!(
                (rang, borne),
                (0, Some(Entree) | None)
                    | (1, Some(Passage))
                    | (2, Some(Decision))
                    | (3, Some(Retour))
            ));
            assert!(self.motif.get().is_none());
            self.appels.set(rang + 1);
            if rang != 0 {
                assert!(self.entree.take().is_none());
                return self.domaine?.observer();
            }
            let (cle, passe) = self.entree.take()?;
            self.consommations.set(self.consommations.get() + 1);
            let resultat = Attribution::examiner_passe(
                self.domaine.and_then(Stockage::instantane),
                Some(PeriodeBar {
                    bail: (0x423e, 1),
                    origine: (EFI, [6; 32]),
                }),
                cle,
                passe,
            );
            self.motif.set(resultat.as_ref().err().copied());
            resultat.ok()
        }
    }

    #[test]
    fn inventaire_indivisible() {
        use Essai::*;
        for cas in [
            Conforme,
            SansStockage,
            Etrangere,
            Abandon,
            Tardif,
            Retrait,
            Incertain,
            Epuise,
            Veto,
            Absente,
            Manquante,
            Aval,
            Instable,
            Reentree,
        ] {
            let mut bornes = [0; 4];
            let mut appels = 0;
            let mut consommations = 0;
            let mut decision = None;
            let (mesure, resultat) = soumettre(cas, |cle, passe| {
                // Un contexte distinct par essai, y compris sans référence.
                // L'omission ne touche que l'emprunt remis au consommateur.
                let stockage = Stockage::detenu(EcartNvme::Conforme);
                let source = Source {
                    entree: Cell::new(Some((cle, passe))),
                    domaine: (!matches!(cas, SansStockage | Aval)).then_some(&stockage),
                    appels: Cell::new(0),
                    consommations: Cell::new(0),
                    motif: Cell::new(None),
                };
                let (issue, etapes) = exercer_source(
                    Cas::Conforme,
                    EcartNvme::Conforme,
                    Some(&source),
                    Some(&stockage),
                );
                bornes = [
                    etapes.preparations,
                    etapes.confrontations,
                    etapes.decisions,
                    etapes.retours,
                ];
                appels = source.appels.get();
                consommations = source.consommations.get();
                decision = Some((source.motif.get(), issue));
                if etapes.preparations != 0 {
                    verifier_nvme_apres_relais();
                }
            });
            let motif = match (resultat, decision) {
                (Ok(()), Some((None, Ok(())))) => "Accord",
                (Ok(()), Some((Some(Motif::SansAffectation), Err("reference NVMe absente")))) => {
                    "Stockage"
                }
                (Ok(()), Some((Some(Motif::PasseEtrangere), Err("reference NVMe absente")))) => {
                    "PasseEtrangere"
                }
                (Ok(()), None) => "Abandon",
                (Err("decodeur PCI perime"), None) => "Parcours",
                (Err("BAR ou commande modifies entre inventaires"), None) => "Instable",
                (
                    Err("reentree pendant la passe NVMe"),
                    Some((Some(Motif::PasseEtrangere), Err("reference NVMe absente"))),
                ) => "Reentree",
                (Err("mapping temporaire BSP"), None) => "Retrait",
                (Err("inventaire NVMe incertain"), None) => "Incertitude",
                (Err("memoire visites NVMe"), None) => "Epuisement",
                (Err("veto final de test"), None) => "Veto",
                (Err("absence NVMe observee"), None) => "Absence",
                (Err("cible NVMe non visitee"), None) => "Manque",
                autre => panic!("{cas:?} issue inattendue {autre:?}"),
            };
            mesure.tracer(cas, consommations, appels, bornes, motif);
            let attendu = match cas {
                Conforme => "Accord",
                SansStockage | Aval => "Stockage",
                Instable => "Instable",
                Reentree => "Reentree",
                Etrangere => "PasseEtrangere",
                Abandon => "Abandon",
                Tardif => "Parcours",
                Retrait => "Retrait",
                Incertain => "Incertitude",
                Epuise => "Epuisement",
                Veto => "Veto",
                Absente => "Absence",
                Manquante => "Manque",
            };
            assert_eq!(motif, attendu, "{cas:?}");
            let effet = match cas {
                Conforme => (1, 4, [1; 4]),
                SansStockage | Etrangere | Aval | Reentree => (1, 1, [0; 4]),
                _ => (0, 0, [0; 4]),
            };
            assert_eq!((consommations, appels, bornes), effet);
        }
    }
}
