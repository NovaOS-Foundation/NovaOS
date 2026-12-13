// SPDX-License-Identifier: MIT
// Projection hôte privée. La sonde modifie seulement la copie de l'emprunt
// entre sa lecture chez le superviseur et le contrôle commun d'attribution.
mod affectation_nvme {
    use super::*;
    use remise_froide::relais_froid::MotifAttribution as Motif;

    const fn fenetre(debut: u64, octets: u64) -> p::Fenetre {
        p::Fenetre {
            pci: Plage { debut, octets },
            cpu: debut,
        }
    }

    #[derive(Debug, Clone, Copy)]
    enum Ecart {
        Conforme,
        Mot64,
        Adjacent,
        Absence,
        DemiHaute,
        Index,
        Fonction,
        Destinataire,
        Derniere,
        SansZone,
        Debordement,
        Epoque,
        Demarrage,
        SansRoute,
    }

    impl Ecart {
        fn injecter(self, vue: &mut Attribution<'_>) {
            const ADJACENTES: [p::Fenetre; 2] =
                [fenetre(0x9000_0000, 16384), fenetre(0x9000_4000, 4096)];
            const COURTE: [p::Fenetre; 1] = [fenetre(0x9000_0000, 12288)];
            const DEBORDE: [p::Fenetre; 1] = [fenetre(0x9000_0000, u64::MAX - 4095)];

            let preuve = vue.preuve_bar.as_mut().unwrap();
            assert_eq!(preuve.mots, [0x9000_0000, 0, 0, 0, 0, 0]);
            assert_eq!(preuve.fonction, adresse(24));
            assert_eq!(preuve.affectation.adresse, adresse(24));
            assert_eq!(preuve.affectation.pci, ADJACENTES[0].pci);
            assert_eq!(preuve.zones, &ADJACENTES[..1]);
            assert_eq!(preuve.bail, (0x423e, 1));
            assert_eq!(Some(preuve.origine), vue.origine);
            assert!(vue.route.is_some());

            match self {
                Self::Conforme => {}
                // Deux mots, même fonction et même base basse. Seule la
                // moitié haute diffère entre ces deux cas.
                Self::Mot64 => preuve.mots = [0x9000_0004, 0, 0, 0, 0, 0],
                Self::DemiHaute => preuve.mots = [0x9000_0004, 1, 0, 0, 0, 0],
                Self::Index => preuve.mots.swap(0, 2),
                Self::Fonction => preuve.fonction = adresse(16),
                Self::Destinataire => preuve.affectation.adresse = adresse(16),
                Self::Adjacent => preuve.zones = &ADJACENTES,
                Self::Derniere => preuve.zones = &COURTE,
                Self::SansZone => preuve.zones = &[],
                Self::Debordement => preuve.zones = &DEBORDE,
                Self::Epoque => preuve.bail.1 += 1,
                Self::Demarrage => preuve.origine.0[31] ^= 1,
                Self::Absence => vue.preuve_bar = None,
                Self::SansRoute => vue.route = None,
            }
        }
    }

    struct Sonde<'a> {
        stockage: &'a Stockage,
        cible: BorneStockage,
        cas: Ecart,
        appels: Cell<usize>,
        injections: Cell<usize>,
        motif: Cell<Option<Motif>>,
    }

    impl Superviseur for Sonde<'_> {
        fn observer(&self) -> Option<Detention<'_>> {
            use super::BorneStockage::{Decision, Entree, Passage, Retour};
            let borne = self.stockage.borne.get();
            let rang = self.appels.get();
            assert!(matches!(
                (rang, borne),
                (0, Entree) | (1, Passage) | (2, Decision) | (3, Retour)
            ));
            self.appels.set(rang + 1);
            let resultat = self
                .stockage
                .examiner_avec(|vue| {
                    // Relire les deux titres tels que présentés, y compris
                    // la dernière page au-delà du préfixe CPU.
                    let [a, b] = vue.titres.unwrap() else {
                        panic!("titres du témoin")
                    };
                    assert_eq!(a.plage, fenetre(0x9000_0000, 12288).pci);
                    assert_eq!(b.plage, fenetre(0x9000_3000, 4096).pci);
                    for t in [a, b] {
                        assert_eq!((t.adresse, t.did), (adresse(24), 3));
                        assert_eq!((t.proprietaire, t.generation), (0x423e, 1));
                    }
                    assert_eq!(vue.mapping.octets, 8192);
                    if borne == self.cible {
                        self.injections.set(self.injections.get() + 1);
                        self.cas.injecter(vue);
                    }
                })
                .expect("superviseur disponible avant le contrôle");
            assert!(self.motif.get().is_none(), "seconde tentative après refus");
            self.motif.set(resultat.as_ref().err().copied());
            resultat.ok()
        }
    }

    #[test]
    fn affectation_controlee_a_l_entree_et_au_retour() {
        use BorneStockage::{Entree, Retour};
        use Ecart::*;
        for (cible, phase) in [("Entree", Entree), ("Retour", Retour)] {
            for (cas, attendu) in [
                (Conforme, None),
                (Mot64, None),
                (Adjacent, None),
                (Absence, Some(Motif::SansAffectation)),
                (DemiHaute, Some(Motif::Affectation)),
                (Index, Some(Motif::Affectation)),
                (Fonction, Some(Motif::Affectation)),
                (Destinataire, Some(Motif::Affectation)),
                (Derniere, Some(Motif::Affectation)),
                (SansZone, Some(Motif::Affectation)),
                (Debordement, Some(Motif::Affectation)),
                (Epoque, Some(Motif::Periode)),
                (Demarrage, Some(Motif::Periode)),
                (SansRoute, Some(Motif::Route)),
            ] {
                let stockage = Stockage::detenu(EcartNvme::Conforme);
                let sonde = Sonde {
                    stockage: &stockage,
                    cible: phase,
                    cas,
                    appels: Cell::new(0),
                    injections: Cell::new(0),
                    motif: Cell::new(None),
                };
                let (issue, etapes) = exercer_source(
                    Cas::Conforme,
                    EcartNvme::Conforme,
                    Some(&sonde),
                    Some(&stockage),
                );
                let bornes = [
                    etapes.preparations,
                    etapes.confrontations,
                    etapes.decisions,
                    etapes.retours,
                ];
                let appels = sonde.appels.get();
                let motif = sonde.motif.get();
                println!(
                    "affectation NVMe cas={cas:?} cible={cible} appels={appels} motif={motif:?} bornes={bornes:?} issue={issue:?}"
                );
                assert_eq!(sonde.injections.get(), 1);
                assert_eq!(motif, attendu);
                let (nombre, succes) = match (attendu, phase) {
                    (None, _) => (4, [1, 1, 1, 1]),
                    (Some(_), Entree) => (1, [0; 4]),
                    (Some(_), Retour) => (4, [1, 1, 1, 0]),
                    _ => unreachable!(),
                };
                assert_eq!((appels, bornes), (nombre, succes));
                if attendu.is_some() {
                    assert_eq!(issue, Err("reference NVMe absente"));
                } else {
                    assert_eq!(issue, Ok(()));
                }
                if etapes.preparations != 0 {
                    verifier_nvme_apres_relais();
                }
            }
        }
    }

    #[test]
    fn limites_inclusives_sur_copie_de_l_emprunt() {
        // Ces deux géométries sont des contrôles isolés de la formation
        // d'une référence. Le registre du relais conserve son BAR 32 bits.
        let stockage = Stockage::detenu(EcartNvme::Conforme);
        for bits in [32u8, 64] {
            let dernier = u64::MAX >> (64 - bits);
            let debut = dernier - 16383;
            let titres = [TitreBar {
                adresse: adresse(24),
                did: 3,
                proprietaire: 0x423e,
                generation: 1,
                plage: Plage {
                    debut,
                    octets: 16384,
                },
            }];
            let examiner = |octets| {
                let zones = [fenetre(debut, octets)];
                stockage
                    .examiner_avec(|vue| {
                        vue.unite.1 = bits;
                        vue.bar.debut = debut;
                        vue.mapping.debut = debut;
                        vue.titres = Some(&titres);
                        let preuve = vue.preuve_bar.as_mut().unwrap();
                        preuve.affectation.pci.debut = debut;
                        preuve.mots = if bits == 32 {
                            [0xffff_c000, 0, 0, 0, 0, 0]
                        } else {
                            [0xffff_c004, u32::MAX, 0, 0, 0, 0]
                        };
                        preuve.zones = &zones;
                    })
                    .unwrap()
                    .err()
            };
            let exact = examiner(16384);
            let debordement = examiner(16384 + 4096);
            println!(
                "limite affectation NVMe bits={bits} dernier={dernier} exact={exact:?} debordement={debordement:?}"
            );
            assert_eq!(exact, None);
            assert_eq!(debordement, Some(Motif::Affectation));
        }
    }
}
