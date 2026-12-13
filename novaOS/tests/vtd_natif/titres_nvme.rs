// SPDX-License-Identifier: MIT
// Projection hôte privée. Les deux jeux de titres sont fixés par le test
// indépendamment de l'admission PCI et du bail du moteur. Aucun n'est
// présenté comme une délégation reçue du contrôleur ou de la plateforme.
use p::voisin::CouvertureBar::{Absente, Invalide};
use remise_froide::relais_froid::MotifAttribution;

#[test]
fn titres_nvme_q35_avant_route() {
    use MotifAttribution::{Route, Titres};

    // Gestionnaire fictif séparé. La fonction 00:06.0 de la projection
    // PCI a un BAR0 64 bits. Rien n'est déduit de l'emprunt du domaine.
    const FENETRES: [p::Fenetre; 1] = [p::Fenetre {
        pci: Plage {
            debut: 0xc0_0000_0000,
            octets: 0x4000,
        },
        cpu: 0xc0_0000_0000,
    }];
    let gestion = remise_froide::relais_froid::PreuveBar {
        mots: [4, 0xc0, 0, 0, 0, 0],
        fonction: adresse(48),
        affectation: AffectationBar {
            adresse: adresse(48),
            pci: Plage {
                debut: 0xc0_0000_0000,
                octets: 0x4000,
            },
        },
        zones: &FENETRES,
        bail: (83, 7),
        origine: ([47; 32], [46; 32]),
    };
    struct Sonde<'a> {
        gestion: remise_froide::relais_froid::PreuveBar<'a>,
        domaine: &'a nvme_domain::Domain,
        titres: Option<&'a [TitreBar]>,
        appels: Cell<usize>,
        motif: Cell<Option<MotifAttribution>>,
    }

    impl Superviseur for Sonde<'_> {
        fn observer(&self) -> Option<Detention<'_>> {
            self.appels.set(self.appels.get() + 1);
            let mut vue = Attribution::du_domaine(self.domaine)?;
            assert!(vue.titres.is_none() && vue.route.is_none() && vue.origine.is_none());
            assert_eq!(vue.adresse, adresse(48));
            assert_eq!((vue.did, vue.bail), (Some(1), (83, 7)));
            assert_eq!((vue.bar.debut, vue.bar.octets), (0xc0_0000_0000, 16384));
            assert_eq!(
                (vue.mapping.debut, vue.mapping.octets),
                (vue.bar.debut, 8192)
            );

            // Seulement sur cette copie hôte, conserver tous les témoins
            // qui isolaient le refus de route avant le contrôle d'affectation.
            assert!(vue.preuve_bar.is_none());
            vue.titres = self.titres;
            vue.preuve_bar = Some(self.gestion);
            vue.origine = Some(([47; 32], [46; 32]));
            let resultat = vue.examiner();
            self.motif.set(resultat.as_ref().err().copied());
            resultat.ok()
        }
    }

    let titre = |debut, octets| TitreBar {
        adresse: adresse(48),
        did: 1,
        proprietaire: 83,
        generation: 7,
        plage: Plage { debut, octets },
    };
    let prefixe = titre(0xc0_0000_0000, 8192);
    let suivant = titre(0xc0_0000_2000, 4096);
    let dernier = titre(0xc0_0000_3000, 4096);
    let integral = titre(0xc0_0000_0000, 16384);
    let adjacent = TitreBar {
        adresse: adresse(56),
        did: 2,
        proprietaire: 84,
        ..titre(0xc0_0000_4000, 4096)
    };

    UNITES.lock().clear();
    initialiser();
    let domaine = nvme_domain::exemple(EcartEmprunt::Prepare);
    figer();
    // Une couverture isolée ne donne ni affectation ni provenance.
    // Deux vues distinctes, sur le même emprunt partiel, sans repli.
    for avec_gestion in [false, true] {
        let complet = [integral];
        let mut v = Attribution::du_domaine(&domaine).unwrap();
        assert!(v.preuve_bar.is_none() && v.origine.is_none() && v.route.is_none());
        v.titres = Some(&complet);
        let attendu = if avec_gestion {
            v.preuve_bar = Some(gestion);
            MotifAttribution::Origine
        } else {
            MotifAttribution::SansAffectation
        };
        let refus = v.examiner().err().unwrap();
        println!("provenance NVMe gestion={avec_gestion} origine=false motif={refus:?}");
        assert_eq!(refus, attendu);
    }
    let mesurer = |cas: &str, titres: Option<&[TitreBar]>, attendu| {
        let sonde = Sonde {
            gestion,
            domaine: &domaine,
            titres,
            appels: Cell::new(0),
            motif: Cell::new(None),
        };
        let (issue, etapes) =
            exercer_source(Cas::Conforme, EcartNvme::Conforme, Some(&sonde), None);
        let bornes = [
            etapes.preparations,
            etapes.confrontations,
            etapes.decisions,
            etapes.retours,
        ];
        let vue = domaine.emprunter_voisin().expect("NVMe toujours détenu");
        let cpu = vue.mapping().1;
        let pci = vue.bar_pci().1;
        let plages = titres.map_or(0, <[TitreBar]>::len);
        let appels = sonde.appels.get();
        let motif = sonde.motif.get().expect("refus du premier emprunt");
        let bilan = crate::hardware::block::io::bilan();
        println!(
            "titres NVMe cas={cas} cpu={cpu} pci={pci} plages={plages} motif={motif:?} appels={appels} bornes={bornes:?} issue={issue:?} bilan={bilan:?}"
        );
        assert_eq!((cpu, pci), (8192, 16384));
        assert_eq!((motif, appels), (attendu, 1), "{cas}");
        assert_eq!(issue, Err("reference NVMe absente"), "{cas}");
        assert_eq!(bornes, [0; 4], "{cas}");
        assert_eq!(bilan, (0, 0), "{cas}");
        assert!(UNITES.lock().is_empty(), "{cas}");
    };

    mesurer("Absence", None, Titres(Absente));
    let invalide = Titres(Invalide);
    mesurer("Vide", Some(&[]), invalide);
    mesurer("Prefixe", Some(&[prefixe]), invalide);
    mesurer("Trou", Some(&[prefixe, dernier]), invalide);
    mesurer(
        "Chevauchement",
        Some(&[prefixe, titre(0xc0_0000_1000, 12288)]),
        invalide,
    );
    for (cas, fin) in [
        (
            "Derniere",
            TitreBar {
                proprietaire: 84,
                ..dernier
            },
        ),
        (
            "Fonction",
            TitreBar {
                adresse: adresse(49),
                ..dernier
            },
        ),
        (
            "Segment",
            TitreBar {
                adresse: Adresse {
                    segment: 1,
                    rid: 48,
                },
                ..dernier
            },
        ),
        ("Domaine", TitreBar { did: 2, ..dernier }),
        (
            "Epoque",
            TitreBar {
                generation: 6,
                ..dernier
            },
        ),
        ("Depassement", titre(0xc0_0000_3000, 8192)),
    ] {
        mesurer(cas, Some(&[prefixe, suivant, fin]), invalide);
    }
    mesurer("Integral", Some(&[integral]), Route);
    mesurer("Fractionne", Some(&[prefixe, suivant, dernier]), Route);
    mesurer("Adjacent", Some(&[integral, adjacent]), Route);
}

#[test]
fn titres_nvme_partitions_sous_emprunt() {
    use MotifAttribution::{Route, Titres};

    // Second jeu, distinct du SID 48. Éprouver toutes les découpes en
    // plages contiguës des deux BAR du témoin historique complet. Le
    // nombre de pages de ces exemples ne borne pas le contrat.
    for (ecart, pages) in [(EcartNvme::Conforme, 4u64), (EcartNvme::BarEtendu, 8)] {
        let source = Stockage::detenu(ecart);
        let local = source.local.borrow();
        let domaine = local.as_ref().unwrap();
        let examiner = |titres: &[TitreBar], sans_route: bool| {
            let mut vue = source.attribution(domaine).unwrap();
            vue.titres = Some(titres);
            if sans_route {
                vue.route = None;
            }
            vue.examiner().err()
        };

        let cpu = source.mapping.octets;
        let pci = source.pci.pci.octets;
        assert_eq!((cpu, pci), (8192, pages * 4096));
        let mut completes = 0;
        let mut lacunes = 0;
        for coupures in 0..(1u64 << (pages - 1)) {
            let mut titres = Vec::new();
            let mut debut = 0;
            for fin in 1..=pages {
                if fin == pages || coupures & (1 << (fin - 1)) != 0 {
                    titres.push(TitreBar {
                        adresse: adresse(24),
                        did: 3,
                        proprietaire: 0x423e,
                        generation: 1,
                        plage: Plage {
                            debut: 0x9000_0000 + debut * 4096,
                            octets: (fin - debut) * 4096,
                        },
                    });
                    debut = fin;
                }
            }
            assert_eq!(examiner(&titres, false), None);
            completes += 1;
            // Ici seule la route manque, y compris avec une origine fournie.
            assert_eq!(examiner(&titres, true), Some(Route));

            // Omettre exactement la dernière page, hors de la fenêtre CPU.
            let dernier = titres.last_mut().unwrap();
            dernier.plage.octets -= 4096;
            if dernier.plage.octets == 0 {
                titres.pop();
            }
            assert_eq!(examiner(&titres, false), Some(Titres(Invalide)));
            lacunes += 1;
        }
        println!("partitions NVMe cpu={cpu} pci={pci} completes={completes} lacunes={lacunes}");
    }
}
