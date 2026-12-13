// SPDX-License-Identifier: MIT
// Superviseur privé du banc hôte. Il détient la fonction avant le relais.
// Le registre RAM reprend ce même Domaine, y compris sa page PCI figée.
// L'affectation, le préfixe mappé et le registre des titres sont des données
// de test du stockage. Aucun n'est reconstruit à partir de Source ou de Nvme.
use super::super::{Domaine, Group, domaine, figer, initialiser};
use p::{
    AffectationBar,
    voisin::{Detention, TitreBar},
};
use remise_froide::relais_froid::{Attribution, Superviseur};
use std::cell::{Cell, RefCell};

#[derive(PartialEq, Eq, Clone, Copy)]
enum BorneStockage {
    Entree,
    Passage,
    Decision,
    Retour,
}

struct Stockage {
    local: RefCell<Option<Domaine>>,
    pci: AffectationBar,
    mapping: Plage,
    // Source distincte de l'admission et des titres, uniquement sur le banc.
    gestion: AffectationBar,
    decodeur: [p::Fenetre; 1],
    // Deux fragments et un voisin adjacent dans cet exemple. Le contrat
    // emprunte une tranche sans quota de titres.
    titres: [TitreBar; 3],
    titres_alteres: [TitreBar; 2],
    injection: EcartNvme,
    borne: Cell<BorneStockage>,
}

impl Stockage {
    fn detenu(injection: EcartNvme) -> Self {
        use self::EcartNvme::*;
        // Un cas neuf, avant toute observation. Aucune réinitialisation
        // lors du transfert vers le registre protégé ni sur refus.
        UNITES.lock().clear();
        initialiser();
        let d = domaine(
            Group {
                unit: 0xfed9_1000,
                group: 24,
            },
            3,
            false,
            true,
            true,
        );
        figer();
        let pci = AffectationBar {
            adresse: adresse(24),
            pci: Plage {
                debut: 0x9000_0000,
                octets: if injection == BarEtendu {
                    32 * 1024
                } else {
                    16 * 1024
                },
            },
        };
        let mapping = Plage {
            debut: 0x9000_0000,
            octets: 8192,
        };
        // Le superviseur fournit ses titres indépendamment de la longueur
        // mappée. Le dernier est toujours au-delà de la fenêtre CPU.
        let fin = if injection == BarEtendu {
            0x9000_8000
        } else {
            0x9000_4000
        };
        let titre = |debut, octets| TitreBar {
            adresse: adresse(24),
            did: 3,
            proprietaire: 0x423e,
            generation: 1,
            plage: Plage { debut, octets },
        };
        let premier = titre(0x9000_0000, fin - 4096 - 0x9000_0000);
        let dernier = titre(fin - 4096, 4096);
        let adjacent = TitreBar {
            adresse: adresse(16),
            did: 2,
            proprietaire: 16,
            ..titre(fin, 4096)
        };
        // Injecter les écarts sur la copie livrée après l'emprunt pour
        // continuer à éprouver la seconde vérification par confronter.
        // La même famille de défauts est testée dès la demande de référence.
        let mut titres_alteres = [premier, dernier];
        match injection {
            Trou => titres_alteres[0].plage.octets -= 4096,
            Recouvrement => titres_alteres[0].plage.octets += 4096,
            GenerationDerniere => titres_alteres[1].generation += 1,
            DerniereEtrangere | TransitionDerniere | RetourDerniere => {
                titres_alteres[1].proprietaire = 0x423f
            }
            _ => {}
        }
        Self {
            local: RefCell::new(Some(d)),
            pci,
            mapping,
            // Le jeu du gestionnaire est fixé indépendamment de pci, du
            // mapping CPU et de la valeur encodée dans la page du domaine.
            gestion: AffectationBar {
                adresse: adresse(24),
                pci: Plage {
                    debut: 0x9000_0000,
                    octets: if injection == BarEtendu {
                        0x8000
                    } else {
                        0x4000
                    },
                },
            },
            decodeur: [p::Fenetre {
                pci: Plage {
                    debut: 0x9000_0000,
                    octets: if injection == BarEtendu {
                        0x8000
                    } else {
                        0x4000
                    },
                },
                cpu: 0x9000_0000,
            }],
            titres: [premier, dernier, adjacent],
            titres_alteres,
            injection,
            borne: Cell::new(BorneStockage::Entree),
        }
    }

    fn proteger(&self) -> Token {
        let d = self
            .local
            .borrow_mut()
            .take()
            .expect("unique transfert du voisin");
        let token = peupler(false, false, Some(d));
        self.borne.set(BorneStockage::Passage);
        token
    }

    fn attribution(&self, d: &Domaine) -> Option<Attribution<'_>> {
        let [id] = d.identites.as_slice() else {
            return None;
        };
        let a = self.pci.adresse;
        let mots = core::array::from_fn::<_, 6, _>(|i| id.vue.r32(16 + 4 * i));
        if id.rid != a.rid
            || d.sid != id.rid
            || d.groupe.group != (u32::from(a.segment) << 16 | u32::from(id.rid))
            || d.alias.as_slice() != [id.rid]
            || !id.correspond(!d.moteurs)
            || id.classe_revision >> 8 != 0x010802
            || d.quarantaine
            || d.emprunt
        {
            return None;
        }
        // L'affectation d'entrée ne prétend pas qu'une IRQ est déjà publiée.
        // Après la transition on emprunte la route effective du domaine.
        let (index, destination) = if self.borne.get() == BorneStockage::Entree {
            if d.did_present || d.moteurs || d.irq.is_some() || d.route.is_some() {
                return None;
            }
            (5, 3)
        } else {
            let (index, vecteur) = d.irq?;
            let (v, destination) = d.route?;
            if !d.did_present || !d.moteurs || vecteur != d.vecteur || v != vecteur {
                return None;
            }
            (u16::try_from(index).ok()?, destination)
        };
        Some(Attribution {
            adresse: a,
            unite: (d.groupe.unit, 48),
            bail: (d.titulaire, d.incarnation),
            did: Some(d.did),
            bar: self.pci.pci,
            mapping: self.mapping,
            route: Some((index, d.vecteur, destination)),
            titres: Some(&self.titres[..2]),
            preuve_bar: Some(remise_froide::relais_froid::PreuveBar {
                mots,
                fonction: Adresse {
                    segment: (d.groupe.group >> 16) as u16,
                    rid: id.rid,
                },
                affectation: self.gestion,
                zones: &self.decodeur,
                bail: (0x423e, 1),
                origine: (EFI, [6; 32]),
            }),
            origine: Some((EFI, [6; 32])),
        })
    }

    // La lecture du domaine fournit des scalaires. La confrontation a lieu
    // après libération du registre, sans second verrou ni appel sous UNITES.
    fn instantane(&self) -> Option<(Attribution<'_>, (u32, u32))> {
        let extraire = |d: &Domaine| {
            let [id] = d.identites.as_slice() else {
                return None;
            };
            Some((self.attribution(d)?, (id.id, id.classe_revision)))
        };
        if self.borne.get() == BorneStockage::Entree {
            let local = self.local.borrow();
            extraire(local.as_ref()?)
        } else {
            let slot = UNITES.lock();
            let [u] = slot.as_slice() else { return None };
            let mut candidats = u.domaines.iter().filter(|d| d.sid == self.pci.adresse.rid);
            let d = candidats.next()?;
            if candidats.next().is_some()
                || d.groupe.unit != u.base
                || u.segment != self.pci.adresse.segment
                || u.boot != [13; 16]
            {
                return None;
            }
            extraire(d)
        }
    }

    fn examiner_avec<'a>(
        &'a self,
        modifier: impl FnOnce(&mut Attribution<'a>),
    ) -> Option<core::result::Result<Detention<'a>, remise_froide::relais_froid::MotifAttribution>>
    {
        let (mut vue, _) = self.instantane()?;
        modifier(&mut vue);
        Some(vue.examiner())
    }
}

impl Superviseur for Stockage {
    fn observer(&self) -> Option<Detention<'_>> {
        self.verdict(self.examiner_avec(|_| {})?.ok()?)
    }

    #[cfg(vues_voisines)]
    fn observer_decodeur(&self) -> Option<(Detention<'_>, (u32, u32), p::Fenetre)> {
        let (source, id) = self.instantane()?;
        let [fenetre] = source.preuve_bar?.zones else {
            return None;
        };
        Some((self.verdict(source.examiner().ok()?)?, id, *fenetre))
    }
}

impl Stockage {
    fn verdict<'a>(&'a self, mut vue: Detention<'a>) -> Option<Detention<'a>> {
        use self::BorneStockage::*;
        use self::EcartNvme::*;
        let borne = self.borne.get();
        // Contre-épreuves sur copies. Le contrôleur ne reçoit ni la borne
        // d'injection ni le résultat attendu.
        match (borne, self.injection) {
            (Entree, SansReference) | (Retour, RetourSansReference) => return None,
            (Entree, DerniereEtrangere | GenerationDerniere | Trou | Recouvrement)
            | (Passage, TransitionDerniere)
            | (Retour, RetourDerniere) => vue.titres = &self.titres_alteres,
            (_, Adjacente) => vue.titres = &self.titres,
            (Entree, BarTronque) => vue.ressources.bar.octets /= 2,
            (Entree, MappingCourt) => vue.mapping.octets /= 2,
            (Entree, MappingDeborde) => vue.mapping.octets = u64::MAX - 4095,
            (Entree, BarDebordement) => vue.ressources.bar.octets = u64::MAX - 4095,
            (Entree, Titulaire) | (Retour, RetourTitulaire) => vue.proprietaire += 1,
            (Entree, Generation) | (Decision, DecisionGeneration) => vue.ressources.generation += 1,
            (Entree, Domaine) => vue.ressources.did += 1,
            (Entree, Route) | (Retour, RetourRoute) => vue.ressources.destination += 1,
            (Entree, Demarrage) => vue.boot[31] ^= 1,
            (Entree, Producteur) => vue.producteur[31] ^= 1,
            _ => {}
        }
        Some(vue)
    }
}

// L'unité protégée doit aussi conserver toutes les traductions hors du
// décodeur PCI du voisin. Contrôler les adresses de bus et CPU séparément.
fn hors_bar(u: &crate::hardware::physical_dma::natif::Unite, bar: Plage) -> bool {
    let zone = [p::Fenetre {
        pci: bar,
        cpu: bar.debut,
    }];
    let Ok(exclusions) = p::Exclusions::verifier(&zone, u.largeur, bar) else {
        return false;
    };
    let page = |debut| Plage {
        debut,
        octets: 4096,
    };
    let libres = |pa| exclusions.traduction(page(pa), page(pa)).is_ok();
    u.service.iter().all(|f| libres(f.pa))
        && u.contextes.iter().all(|(_, f)| libres(f.pa))
        && u.domaines.iter().all(|d| {
            d.pages.iter().chain(&d.arbre).all(|f| libres(f.pa))
                && d.feuilles
                    .iter()
                    .all(|f| exclusions.traduction(page(f.iova), page(f.cadre)).is_ok())
        })
}

#[test]
fn limites_des_titres_nvme_sans_mapping_integral() {
    // Ces essais visent directement le contrat descriptif. Le test de
    // jonction ne revendique pas un BAR haut dans son registre PCI 32 bits.
    let s = Stockage::detenu(EcartNvme::Conforme);
    let fs = [8, 24].map(|rid| Fonction {
        adresse: adresse(rid),
        titulaire: Some(adresse(rid)),
        classe: if rid == 8 { 0x020000 } else { 0x010802 },
        pont: None,
    });
    let inv = Inventaire::decouvrir_groupes(&[&table()], &fs).unwrap();
    let usagers = [usager(8, 0), usager(24, 3)];
    let vue = remise::Vue {
        lien: remise::Liaison {
            boot: EFI,
            carte_finale: [2; 32],
            generation: 1,
            titulaire: [3; 32],
            segment: 0,
            unite: UNITE,
            cible: 8,
            rtaddr: 0x40000,
            gsts: 1 << 30,
            perimetre: [4; 32],
        },
        consommateurs: &usagers,
        irq: &[],
        reservations: &[],
    };
    let controle = |base, octets, mapping, titres: &[TitreBar]| {
        let mut d = s.observer().unwrap();
        d.titres = titres;
        d.ressources.bar = Plage {
            debut: base,
            octets,
        };
        d.mapping = Plage {
            debut: base,
            octets: mapping,
        };
        d.confronter(
            &inv,
            vue,
            Ressources {
                bar: Plage {
                    debut: base,
                    octets,
                },
                ..voisin(octets)
            },
            0x423e,
        )
    };
    let quatre = 4 * 4096;
    let base = (1u64 << 48) - quatre;
    let titre = TitreBar {
        plage: Plage {
            debut: base,
            octets: quatre,
        },
        ..s.titres[0]
    };
    assert!(controle(base, quatre, 8192, &[titre]));
    assert!(controle(base, quatre, quatre, &[titre]));
    for longueur in [0, 4095, 5 * 4096, u64::MAX - 4095] {
        assert!(!controle(base, quatre, longueur, &[titre]));
    }
    for debut in [1u64 << 48, u64::MAX - 4095, UNITE, 0x40000] {
        let page = TitreBar {
            plage: Plage {
                debut,
                octets: 4096,
            },
            ..titre
        };
        assert!(!controle(debut, 4096, 4096, &[page]));
    }
    assert!(!controle(base, quatre, 8192, &[]));
    for invalide in [
        TitreBar {
            adresse: adresse(16),
            ..titre
        },
        TitreBar { did: 2, ..titre },
        TitreBar {
            plage: Plage {
                debut: base,
                octets: 8192,
            },
            ..titre
        },
        TitreBar {
            plage: Plage {
                debut: base,
                octets: quatre + 4096,
            },
            ..titre
        },
    ] {
        assert!(!controle(base, quatre, 8192, &[invalide]));
    }
}

#[test]
fn traductions_du_voisin_hors_du_bar() {
    let s = Stockage::detenu(EcartNvme::Conforme);
    let _token = s.proteger();
    let avant = relever();
    {
        let unites = UNITES.lock();
        let u = &unites[0];
        let f = &u.domaines[2].feuilles[0];
        assert_ne!(f.iova, f.cadre);
        assert!(hors_bar(u, s.pci.pci));
        for debut in [f.iova, f.cadre, u.service[4].pa, u.domaines[2].arbre[0].pa] {
            assert!(!hors_bar(
                u,
                Plage {
                    debut,
                    octets: 4096
                }
            ));
        }
    }
    intact(&avant);
}
