// SPDX-License-Identifier: MIT
// Projection hôte privée. Les seuls octets d'entrée sont ceux de la copie
// 5725 désignée par le lecteur, ou ceux de la maquette indépendante ci-dessous.
mod projection {
    use super::*;
    use crate::rapport::{Fonction as F, ObservationPcie, natives as n};
    use remise_froide::relais_froid::{MotifAttribution as Motif, PeriodeBar};
    use std::collections::BTreeMap;

    #[derive(Default)]
    struct Annexe {
        octets: Vec<u8>,
        exclusions: Vec<u8>,
    }

    impl Annexe {
        fn ajouter(&mut self, a: n::Adresse, cpu: u64, bus: u64, taille: u64, codes: [u8; 3]) {
            for x in [cpu, bus, taille] {
                self.octets.extend(x.to_le_bytes());
            }
            self.octets.extend(a.0.to_le_bytes());
            self.octets
                .extend([a.1, a.2, codes[0], codes[1], codes[2], 0]);
            for x in [cpu, taille] {
                self.exclusions.extend(x.to_le_bytes());
            }
        }

        fn registre(&self, fs: &[F]) -> n::Registre<'_> {
            n::Registre::lire(&self.octets, &self.exclusions, &[], fs).unwrap()
        }
    }

    fn fonction(
        (segment, bus, devfn): n::Adresse,
        ident: u32,
        classe: u32,
        pont: Option<(u8, u8)>,
    ) -> F {
        F {
            segment,
            bus,
            devfn,
            ident,
            classe,
            pont,
            config_eth: None,
            pcie: None,
        }
    }

    // La lecture sur copie reste du côté du producteur. La projection
    // n'accepte qu'une vue déjà observée, sans rappel de lecture.
    fn observer(r: n::Registre<'_>, f: &F, lire: impl Fn(usize) -> u32) -> n::Vue {
        let a = (f.segment, f.bus, f.devfn);
        n::observer_attribue(
            lire,
            |_, _| {},
            Some(Some(f)),
            &Cell::new(None),
            Some((a, r)),
            &Cell::new(None),
        )
        .unwrap()
        .unwrap()
    }

    #[cfg(projection_perimee)]
    fn interdire_la_fuite(releve: n::ReleveNvme<'_>) {
        let local = n::projeter_nvme(&releve, &[], &Cell::new(None)).unwrap();
        let _ = Attribution::examiner_parcours(None, None, &[], releve, &[], |_| Ok(None));
        let _ = local.bar0();
    }

    // Le relevé du modèle est établi séparément du superviseur, sans lire
    // son BAR, ses titres, son identité ou sa route pour alimenter l'inventaire.
    const CIBLE: n::Adresse = (0, 0, 24);
    const RACINE: n::Adresse = (0, 0, 0);
    const PCI: u64 = 0x9000_0000;

    fn controleur(offset: usize) -> u32 {
        match offset {
            0 => 0x0001_1e0f,
            8 => 0x0108_0200,
            16 => 0x9000_0000,
            _ => 0,
        }
    }

    fn ambigu() -> ObservationPcie {
        ObservationPcie {
            etat: 2,
            commande: 0,
            type_port: 0,
            acs: None,
            disponibles: 0,
            actifs: 0,
        }
    }

    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    enum Ecart {
        Conforme,
        ParentOmis,
        Emplacement,
        Translation,
        TranslationRacine,
        Taille,
        Tardif,
        Tronque,
        Incertain,
        VoisinIncertain,
        Identite,
        SansEpoque,
        Epoque,
        SansStockage,
        SansTitres,
        SansRoute,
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
            use BorneStockage::{Decision, Entree, Passage, Retour};
            use Ecart::*;
            let borne = self.stockage.borne.get();
            let rang = self.appels.get();
            assert!(matches!(
                (rang, borne),
                (0, Entree) | (1, Passage) | (2, Decision) | (3, Retour)
            ));
            assert_eq!(self.motif.get(), None, "reprise après refus");
            self.appels.set(rang + 1);
            let cas = if borne == self.cible {
                self.injections.set(self.injections.get() + 1);
                self.cas
            } else {
                Conforme
            };
            let mut fs = [
                fonction((0, 0, 8), 0x15fc_8086, 0x0200_0020, None),
                fonction((0, 0, 16), 0x15fc_8086, 0x0200_0020, None),
                fonction(CIBLE, 0x0001_1e0f, 0x0108_0200, None),
            ];
            if cas == Incertain {
                fs[2].pcie = Some(ambigu());
            }
            if cas == VoisinIncertain {
                fs[1].pcie = Some(ambigu());
            }
            let mut annexe = Annexe::default();
            if cas != ParentOmis {
                let base = if cas == TranslationRacine {
                    0x8100_0000
                } else {
                    0x8000_0000
                };
                annexe.ajouter(RACINE, base, 0x8000_0000, 0x2000_0000, [0, 4, 0]);
            }
            annexe.ajouter((0, 0, 8), 0x8000_0000, 0x8000_0000, 0x20000, [1, 1, 16]);
            let cpu = if cas == Translation {
                PCI + 0x4000
            } else {
                PCI
            };
            let taille = if cas == Taille { 8192 } else { 16384 };
            let offset = if cas == Emplacement { 24 } else { 16 };
            annexe.ajouter(CIBLE, cpu, PCI, taille, [1, 1, offset]);
            let detail = Cell::new(None);
            let r = annexe.registre(&fs);
            let vue_pci = observer(r, &fs[2], controleur);
            let releve = n::relever_nvme(r, &fs, CIBLE, &vue_pci).unwrap();
            // Diagnostic local uniquement. Aucune référence ne quitte la visite.
            let local = n::projeter_nvme(&releve, &[], &detail).err();
            assert_eq!(
                local,
                match cas {
                    ParentOmis => Some("route BAR0 incomplete"),
                    Translation => Some("titre BAR0 ambigu"),
                    TranslationRacine => Some("translation PCI incertaine"),
                    Emplacement => Some("decodeur vif sans borne"),
                    Incertain => Some("corroboration NVMe incertaine"),
                    _ => None,
                }
            );
            let mut stockage = self.stockage.instantane();
            let (vue, identite) = stockage.as_mut().expect("domaine NVMe disponible");
            assert_eq!((vue.mapping.octets, vue.bar.octets), (8192, 16384));
            let mut periode = Some(PeriodeBar {
                bail: (0x423e, 1),
                origine: (EFI, [6; 32]),
            });
            match cas {
                Identite => identite.0 ^= 1,
                Epoque => periode.as_mut().unwrap().origine.0[31] ^= 1,
                SansEpoque => periode = None,
                SansStockage => stockage = None,
                SansTitres => vue.titres = None,
                SansRoute => vue.route = None,
                _ => {}
            }
            let mut apres = false;
            let resultat =
                Attribution::examiner_parcours(stockage, periode, &[(0, 0, 0)], releve, &[], |a| {
                    assert_ne!(a, CIBLE, "seconde acquisition de la cible");
                    match a {
                        (0, 0, 16) if cas == Tronque => Ok(None),
                        (0, 0, dev @ (8 | 16)) => n::observer(|o| match o {
                            0 => 0x15fc_8086,
                            8 => 0x0200_0020,
                            16 if dev == 8 => 0x8000_0000,
                            _ => 0,
                        }),
                        (0, 0, 32) => {
                            apres = true;
                            if cas == Tardif {
                                Err("retrait du mapping suivant inconnu")
                            } else {
                                Ok(None)
                            }
                        }
                        _ => Ok(None),
                    }
                });
            if borne == self.cible {
                assert_eq!(apres, cas != Emplacement);
                println!("geometrie NVMe cas={cas:?} rang={rang} local={local:?} apres={apres}");
            }
            self.motif.set(resultat.as_ref().err().copied());
            resultat.ok()
        }
    }

    #[test]
    fn parcours_global_avant_reference() {
        use BorneStockage::{Entree, Retour};
        use Ecart::*;
        for (cible, phase) in [("Entree", Entree), ("Retour", Retour)] {
            for (cas, attendu) in [
                (Conforme, None),
                (Tardif, Some(Motif::Parcours)),
                (Tronque, Some(Motif::Parcours)),
                (Emplacement, Some(Motif::Parcours)),
                (Incertain, Some(Motif::Incertitude)),
                (VoisinIncertain, Some(Motif::Incertitude)),
                (ParentOmis, Some(Motif::Projection)),
                (Translation, Some(Motif::Projection)),
                (TranslationRacine, Some(Motif::Projection)),
                (Taille, Some(Motif::Projection)),
                (Identite, Some(Motif::Projection)),
                (SansEpoque, Some(Motif::Periode)),
                (Epoque, Some(Motif::Periode)),
                (SansStockage, Some(Motif::SansAffectation)),
                (
                    SansTitres,
                    Some(Motif::Titres(p::voisin::CouvertureBar::Absente)),
                ),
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
                    "projection NVMe cas={cas:?} cible={cible} appels={appels} motif={motif:?} bornes={bornes:?} issue={issue:?}"
                );
                assert_eq!(sonde.injections.get(), 1);
                assert_eq!(motif, attendu);
                let effet = match (attendu, phase) {
                    (None, _) => (4, [1, 1, 1, 1], Ok(())),
                    (Some(_), Entree) => (1, [0; 4], Err("reference NVMe absente")),
                    (Some(_), Retour) => (4, [1, 1, 1, 0], Err("reference NVMe absente")),
                    _ => unreachable!(),
                };
                assert_eq!((appels, bornes, issue), effet);
                if etapes.preparations != 0 {
                    verifier_nvme_apres_relais();
                }
            }
        }
    }

    #[test]
    fn appel_pi_separe_de_la_position() {
        let fs = [fonction(CIBLE, 0x0001_1e0f, 0x0108_0200, None)];
        let mut a = Annexe::default();
        a.ajouter(RACINE, PCI, PCI, 16384, [0, 4, 0]);
        a.ajouter(CIBLE, PCI, PCI, 16384, [1, 1, 16]);
        let detail = Cell::new(None);
        let r = a.registre(&fs);
        let vue_pci = observer(r, &fs[0], controleur);
        let relever = || n::relever_nvme(r, &fs, CIBLE, &vue_pci).unwrap();
        for (f, index, offset) in [(CIBLE, 1, 16), (CIBLE, 0, 20), ((0, 0, 8), 0, 16)] {
            assert_eq!(
                relever().avec_appel_bar0(f, index, offset).err(),
                Some("appel PI NVMe discordant")
            );
        }
        let lie = relever().avec_appel_bar0(CIBLE, 0, 16).unwrap();
        assert_eq!(
            n::projeter_nvme(&lie, &[], &detail).unwrap().index_pi(),
            Some(0)
        );
        assert!(lie.avec_appel_bar0(CIBLE, 0, 16).is_err());
    }

    #[test]
    fn filiation_et_couvertures_independantes() {
        let pont = (0, 0, 8);
        let cible = (0, 1, 0);
        let fs = [
            fonction(pont, 0x1111_8086, 0x0604_0000, Some((1, 1))),
            fonction(cible, 0x0001_1e0f, 0x0108_0200, None),
        ];
        for (cas, local, global) in [
            ("Complet", None, Motif::SansAffectation),
            ("Parent", Some("fonction PCI absente"), Motif::Projection),
            ("SansPont", Some("route BAR0 incomplete"), Motif::Parcours),
            (
                "SansRacine",
                Some("route BAR0 incomplete"),
                Motif::Projection,
            ),
            ("Derniere", Some("alias BAR0"), Motif::Projection),
        ] {
            let mut annexe = Annexe::default();
            if cas != "SansRacine" {
                let fin = if cas == "Derniere" { 12288 } else { 0x100000 };
                annexe.ajouter(RACINE, PCI, PCI, fin, [0, 4, 0]);
            }
            if cas != "SansPont" {
                annexe.ajouter(pont, PCI, PCI, 0x100000, [4, 4, 32]);
            }
            annexe.ajouter(cible, PCI, PCI, 16384, [1, 1, 16]);
            let chemin = [if cas == "Parent" { (0, 0, 16) } else { pont }];
            let detail = Cell::new(None);
            let r = annexe.registre(&fs);
            let vue_pci = observer(r, &fs[1], controleur);
            let releve = n::relever_nvme(r, &fs, cible, &vue_pci).unwrap();
            let vue = n::projeter_nvme(&releve, &chemin, &detail);
            if let Ok(p) = &vue {
                assert_eq!(p.ponts(), &[pont]);
                assert_eq!(
                    p.fenetres().map(|e| e.titulaire).collect::<Vec<_>>(),
                    [RACINE, pont]
                );
                assert_eq!(p.emplacement(), 0);
                assert_eq!(p.index_pi(), None);
            }
            let motif = vue.err();
            assert_eq!(motif, local);
            // Aucun stockage attribué à cette autre fonction. Même une
            // filiation complète ne peut aboutir seule à une référence.
            let refus =
                Attribution::examiner_parcours(None, None, &[(0, 0, 1)], releve, &chemin, |a| {
                    if a != pont {
                        return Ok(None);
                    }
                    n::observer(|offset| match offset {
                        0 => 0x1111_8086,
                        8 => 0x0604_0000,
                        12 => 1 << 16,
                        24 => 0x0001_0100,
                        32 => 0x9000_9000,
                        36 => 0xfff0,
                        _ => 0,
                    })
                })
                .err();
            println!("filiation NVMe cas={cas} local={motif:?} global={refus:?}");
            assert_eq!(refus, Some(global));
        }
    }

    // Test sur copie. Un mot manquant interdit le rejeu, même si sa
    // valeur probable est zéro. Les relectures portent sur la même archive.
    fn mot(page: &BTreeMap<usize, u32>, o: usize) -> u32 {
        *page.get(&o).expect("mot R05 absent")
    }

    fn lire_nombre<T: TryFrom<u64>>(flux: &mut std::str::SplitWhitespace<'_>) -> T {
        let x = flux.next().unwrap().parse::<u64>().unwrap();
        T::try_from(x).ok().expect("largeur de champ R05")
    }

    #[test]
    #[ignore = "uniquement par projection_r05.py avec la pièce privée 5725"]
    fn r05_dynabook() {
        let entree = std::io::read_to_string(std::io::stdin()).unwrap();
        let mut flux = entree.split_whitespace();
        assert_eq!(lire_nombre::<u32>(&mut flux), 5725);
        let segment: u16 = lire_nombre(&mut flux);
        let nvme: u16 = lire_nombre(&mut flux);
        let pont: u16 = lire_nombre(&mut flux);
        // Deux provenances distinctes dans le contexte GetBarAttributes.
        let index: u8 = lire_nombre(&mut flux);
        let offset: u8 = lire_nombre(&mut flux);
        assert_eq!((index, offset), (0, 16));
        let bdf = |sid: u16| {
            let [bus, devfn] = sid.to_be_bytes();
            (segment, bus, devfn)
        };
        let mut fs = Vec::new();
        for _ in 0..lire_nombre::<usize>(&mut flux) {
            let adresse = bdf(lire_nombre(&mut flux));
            let id = lire_nombre(&mut flux);
            let classe = lire_nombre(&mut flux);
            let entete: u32 = lire_nombre(&mut flux);
            let [_, debut, fin, _] = lire_nombre::<u32>(&mut flux).to_le_bytes();
            let route = match (entete >> 16) & 127 {
                0 => None,
                1 => Some((debut, fin)),
                _ => panic!("type PCI inconnu"),
            };
            fs.push(fonction(adresse, id, classe, route));
        }
        let mut pages = BTreeMap::new();
        for _ in 0..fs.len() {
            let sid = lire_nombre::<u16>(&mut flux);
            let mut mots = BTreeMap::new();
            for _ in 0..lire_nombre::<usize>(&mut flux) {
                let o: usize = lire_nombre(&mut flux);
                assert!(o <= 4092 && o % 4 == 0);
                assert_eq!(mots.insert(o, lire_nombre::<u32>(&mut flux)), None);
            }
            assert!(pages.insert(bdf(sid), mots).is_none());
        }
        assert!(
            fs.iter()
                .all(|f| pages.contains_key(&(f.segment, f.bus, f.devfn)))
        );
        let amont = &pages[&bdf(pont)];
        let enfant = &pages[&bdf(nvme)];
        let mut annexe = Annexe::default();
        for _ in 0..lire_nombre::<usize>(&mut flux) {
            let cpu = lire_nombre(&mut flux);
            let bus = lire_nombre(&mut flux);
            let n = lire_nombre(&mut flux);
            assert_eq!(lire_nombre::<u16>(&mut flux), segment);
            let a = bdf(lire_nombre(&mut flux));
            annexe.ajouter(
                a,
                cpu,
                bus,
                n,
                core::array::from_fn(|_| lire_nombre(&mut flux)),
            );
        }
        let racines = [(segment, lire_nombre(&mut flux), lire_nombre(&mut flux))];
        assert_eq!(flux.next(), None);
        let r = annexe.registre(&fs);
        let chemin = [bdf(pont)];
        let f = fs
            .iter()
            .find(|f| (f.segment, f.bus, f.devfn) == chemin[0])
            .unwrap();
        let detail = Cell::new(None);
        let stockage = fs
            .iter()
            .find(|f| (f.segment, f.bus, f.devfn) == bdf(nvme))
            .unwrap();
        let vue_pci = observer(r, stockage, |o| mot(enfant, o));
        let releve = n::relever_nvme(r, &fs, bdf(nvme), &vue_pci)
            .unwrap()
            .avec_appel_bar0(bdf(nvme), index, offset)
            .unwrap();
        let vue = n::projeter_nvme(&releve, &chemin, &detail).unwrap();
        assert_eq!(vue.emplacement(), 0);
        assert_eq!(vue.index_pi(), Some(index));
        assert_eq!(vue.bar0().registre, offset);
        let octets = vue.bar0().octets;
        assert_eq!(vue.bar0().cpu, vue.bar0().bus);
        assert_eq!(vue.fenetres().map(|e| e.source).collect::<Vec<_>>(), [0, 4]);
        for (i, &v) in vue.mots().iter().enumerate() {
            assert_eq!(v, mot(enfant, usize::from(offset) + 4 * i));
        }
        let v = n::observer_attribue(
            |o| mot(amont, o),
            |_, _| {},
            Some(Some(f)),
            &detail,
            Some((chemin[0], r)),
            &Cell::new(None),
        )
        .unwrap()
        .unwrap();
        assert!(!n::corroborer(r, &fs, chemin[0], &v, &detail).unwrap() && v.opaque.is_none());
        // La projection ciblée ne documente pas chaque visite de slot.
        // Pas d'absence PCI déduite d'un champ ou d'une ligne manquants.
        let mut lacune = None;
        let resultat = Attribution::examiner_parcours(None, None, &racines, releve, &chemin, |a| {
            if a == chemin[0] {
                return Ok(Some(v));
            }
            if let Some(page) = pages.get(&a) {
                return n::observer(|o| mot(page, o));
            }
            lacune = Some(a);
            Err("visite non fournie par la projection R05")
        });
        assert_eq!(lacune, Some((0, 0, 8)));
        assert_eq!(resultat.err(), Some(Motif::Parcours));
        println!(
            "R05 projection segment={segment} nvme={nvme} pont={pont} index_pi={index} offset={offset} mots=6 octets={octets} local=accord visite_absente=8 rejeu_global=incomplet periode=absente stockage=absent reference=refus"
        );
    }
}
