// SPDX-License-Identifier: MIT
// Projection hôte uniquement. Un contrôleur, un second domaine fermé et
// un voisin AHCI synthétique sur la même unité pour les deux familles.
use super::*;
use crate::memory::firmware::mmio::mac_passif::delegation::{Enfant, Epoque};
use crate::{amont::remise_mac_tests, hardware::physical_dma::continuite as chaine};
use novaos_vtd_multi::{Plage, Traduction, remise_plateforme as remise};
use p::cooperation as c;
use remise::partage as p;
use std::cell::RefCell;

// Injection ordonnée sur le seul fil propriétaire du témoin. Les autres
// épreuves peuvent déplacer leur propre régie sur un autre fil sans ce témoin.
thread_local! {
    static A_ROMPRE: RefCell<Option<std::rc::Rc<chaine::Periode>>> = const { RefCell::new(None) };
}
pub(super) fn intercaler() {
    if let Some(p) = A_ROMPRE.take() {
        p.rompre();
    }
}

const EFI: [u8; 32] = [
    13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    1, 1, 1, 1, 1, 1,
];
const BAR: Plage = Plage {
    debut: 0x80000000,
    octets: 0x20000,
};
const BUS: c::Agent = c::Agent {
    binding: 4,
    image: 4,
    mesure: [40; 32],
};
const NIC_EFI: c::Agent = c::Agent {
    binding: 5,
    image: 6,
    mesure: [60; 32],
};
const AGENTS: c::Cible = c::Cible {
    racine: 1,
    nic: 2,
    enfant: 3,
    bus: BUS,
    pilote: NIC_EFI,
};
const RELATIONS: [(c::Ouverture, u32); 3] = [
    (
        c::Ouverture::Enfant {
            controleur: 1,
            agent: 4,
            enfant: 2,
        },
        1,
    ),
    (
        c::Ouverture::Gestion {
            controleur: 2,
            agent: 5,
        },
        1,
    ),
    (
        c::Ouverture::Enfant {
            controleur: 2,
            agent: 5,
            enfant: 3,
        },
        1,
    ),
];
// Références opaques du journal RAM, distinctes de la comparaison octet
// par octet de la carte finale. Aucun condensat ne sert d'authentification.
const SORTIES: [(u64, [u8; 32], bool); 2] = [(39, [7; 32], false), (40, [8; 32], true)];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Cas {
    Conforme,
    SansPiece,
    Prefixe,
    Court,
    Cle,
    Carte,
    Pas,
    Producteur,
    Generation,
    Decision,
    Capacite,
    EtatUnite,
    Fonction,
    Parent,
    Etendue,
    Agent,
    Journal,
    AvantSortie,
    ActiviteBoot,
    Trou,
    Perte,
    Retour,
    Intervalle,
    Canal,
    Alias,
    Titulaire,
    Incarnation,
    Route,
    Service,
    Unite,
    Cadre,
    DernierePage,
    Voisin,
    VoisinModifie,
    Fermeture,
    Registre,
    Rejeu,
    Historique,
}
use self::Cas::*;

// La première exclusion précède la demande de déconnexion ciblée. Le
// consommateur exige aussi le préfixe complet et un intervalle neuf par appel.
struct Banc<'a> {
    cas: Cas,
    a: p::Patrimoine<'a>,
    b: p::Bail,
    cartes: &'a [Mapping],
    gel: Option<c::Portee>,
    dettes: [u32; 5],
    journal: RefCell<p::Chronique>,
    temps: Cell<u64>,
    operations: usize,
    reserve: bool,
    ferme: bool,
    rang: usize,
    consultations: Cell<usize>,
    invalide: Cell<bool>,
    interrompre: &'a Cell<Option<usize>>,
}
impl Banc<'_> {
    fn graphe(&self, n: usize) -> c::Graphe<'_> {
        c::Graphe {
            lignes: &RELATIONS[..n],
            liaisons: &[(4, 4), (5, 6)],
            images: &[BUS, NIC_EFI],
            complet: true,
            enfant_present: n == 3,
            dependance_demarrage: false,
        }
    }
    fn constat(&mut self, q: c::Point) -> Option<c::Constat> {
        if q.rang != (self.operations + 1) as u64 || self.gel != Some(q.portee) {
            return None;
        }
        self.operations += 1;
        let vide = self.dettes == [0; 5];
        Some(c::Constat {
            point: q,
            gel_exclusif: self.gel == Some(q.portee),
            fermeture_autorisee: q.portee.cible == AGENTS,
            agents_bornes: self.cas != ActiviteBoot,
            pertes: u64::from(self.invalide.get()),
            solde: Some(c::Solde {
                restes: self.dettes.map(u64::from),
                repos: vide,
                dma_invalide: self.dettes[0] == 0,
                irq_invalidee: self.dettes[1] == 0,
                droits_retires: vide,
            }),
        })
    }
    fn borne(&self, ev: p::Evenement, id: [u8; 32]) -> Option<[p::Mesure; 4]> {
        let debut = self.temps.get();
        let fin = debut.checked_add(1)?;
        let mesures = std::array::from_fn(|i| {
            let mut piece = [0; 32];
            piece[..8].copy_from_slice(&fin.to_le_bytes());
            piece[8] = i as u8;
            p::Mesure {
                debut,
                fin,
                generation: self.b.epoque,
                incidents: u64::from(self.invalide.get()),
                piece,
            }
        });
        self.journal.borrow_mut().ajouter(ev, id, mesures)?;
        self.temps.set(fin);
        Some(mesures)
    }
}
impl c::Producteur for Banc<'_> {
    fn geler(&mut self, t: c::Portee, a: p::Patrimoine<'_>, cartes: &[Mapping]) -> bool {
        if self.operations != 0
            || t.cible != AGENTS
            || t.bail != self.b
            || cartes != self.cartes
            || t.origine != a.vue.lien
            || self.gel.is_some()
        {
            return false;
        }
        self.gel = Some(t);
        true
    }
    fn inventaire(&mut self, q: c::Point) -> Option<(c::Constat, c::Graphe<'_>)> {
        (q.operation == c::Operation::Inventaire).then_some(())?;
        Some((self.constat(q)?, self.graphe(3)))
    }
    fn detacher(&mut self, q: c::Point) -> Option<(c::Constat, c::Graphe<'_>)> {
        (q.operation
            == c::Operation::Detacher {
                nic: 2,
                binding: 5,
                enfant: 3,
            })
        .then_some(())?;
        for dette in &mut self.dettes {
            *dette = dette.checked_sub(1)?;
        }
        Some((self.constat(q)?, self.graphe(1)))
    }
    fn avancer(&mut self, q: c::Point) -> Option<(c::Constat, c::Reponse)> {
        use c::{Operation as O, Reponse as R};
        let &(cle, empreinte, fin) =
            SORTIES.get(usize::try_from(q.tentative.checked_sub(1)?).ok()?)?;
        let r = match q.operation {
            O::Carte => R::Carte { cle, empreinte },
            O::Sortir { cle: k } if k == cle && !fin => R::CleRefusee,
            O::Sortir { cle: k } if k == cle && fin => R::Sortie,
            O::Relais if fin => R::Relais,
            O::Controle if fin => R::Controle,
            _ => return None,
        };
        Some((self.constat(q)?, r))
    }
    fn sceller(&mut self, ev: p::Evenement, id: [u8; 32]) -> Option<[p::Mesure; 4]> {
        if self.cas == AvantSortie && matches!(ev, p::Evenement::Sortie { .. }) {
            return None;
        }
        self.borne(ev, id)
    }
}

impl remise::Plateforme for Banc<'_> {
    fn constater(&self) -> Option<remise::Vue<'_>> {
        let slot = UNITES.lock();
        let u = slot.first()?;
        let v = &u.domaines[2];
        (u.base == self.a.vue.lien.unite
            && u.service[0].pa == self.a.vue.lien.rtaddr
            && u.registres.r32(0x1c) == self.a.vue.lien.gsts
            && v.pages[0].pa == self.a.voisins[0].traduction.ram.debut
            && v.pages[0].mem.r64(0) == 0xabc123
            && v.irq == Some((5, 0x51))
            && v.route == Some((0x51, 3))
            && v.moteurs
            && v.did == 3
            && !self.invalide.get())
        .then_some(self.a.vue)
    }
    fn reserver_ferme(&mut self, v: remise::Vue<'_>) -> remise::Reservation {
        if self.reserve || self.a.vue != v || self.gel.is_some() {
            return remise::Reservation::Refus;
        }
        self.reserve = true;
        remise::Reservation::Gelee
    }
    fn achever(&mut self, e: remise::Etape, n: u64) -> Option<remise::Accuse<'_>> {
        if !self.reserve
            || remise::ORDRE.get(self.rang) != Some(&e)
            || n != self.rang as u64 + 1
            || self.dettes != [0; 5]
        {
            return None;
        }
        self.rang += 1;
        Some(remise::Accuse {
            vue: self.constater()?,
            etape: e,
            numero: n,
            termines: &[8, 16, 24],
        })
    }
    fn sceller_ferme(&mut self, v: remise::Vue<'_>) -> bool {
        self.reserve && self.rang == remise::ORDRE.len() && self.constater() == Some(v)
    }
}
impl c::Destinataire for Banc<'_> {
    fn consommer_gel(&mut self, t: c::Portee) -> bool {
        self.operations == 8 && self.gel.take() == Some(t)
    }
}
impl p::Surveillance for Banc<'_> {
    fn consulter(&self, lire: impl FnOnce(p::Observation<'_>)) {
        let n = self.consultations.get();
        self.consultations.set(n + 1);
        if self.cas == Trou && n == 0 {
            return;
        }
        if self.cas == Intervalle && self.reserve && self.rang == 2 {
            return;
        }
        if let Some(reste) = self.interrompre.get() {
            if reste == 0 {
                return;
            }
            self.interrompre.set(Some(reste - 1));
        }
        if self
            .borne(p::Evenement::Controle, self.a.vue.lien.carte_finale)
            .is_none()
        {
            return;
        }
        let j = self.journal.borrow();
        let maintenant = self.temps.get();
        let Some(intervalles) = j.lire(maintenant) else {
            return;
        };
        lire(p::Observation {
            patrimoine: self.a,
            bail: self.b,
            lot: self.cartes,
            intervalles,
            maintenant,
            incident: None,
        })
    }
    fn isoler(&mut self, l: remise::Liaison) {
        assert_eq!(l, self.a.vue.lien);
        self.ferme = true
    }
}

fn essai(alx: bool, cas: Cas) {
    // Une réservation neuve par épreuve indépendante. Aucun réemploi au
    // cours d'une épreuve, y compris après un veto tardif.
    let token = fixture(alx);
    let recu = demander(token, alx).unwrap();
    let (cible, _, pages) = recu.vue(token).unwrap();
    let mut contrat = lot(alx, Panne::Aucune);
    let mut regie = regie((cas == Fermeture).then_some(Phase::Avant));
    let initial = bilan();
    let origine = std::rc::Rc::new(chaine::Periode::laboratoire());
    if cas == Decision {
        assert!(A_ROMPRE.replace(Some(origine.clone())).is_none());
    }
    let adresse = |rid| Adresse { segment: 0, rid };
    let fonctions = [8, 16, 24].map(|rid| novaos_vtd_multi::Fonction {
        adresse: adresse(rid),
        titulaire: Some(adresse(rid)),
        classe: if rid == 24 { 0x010601 } else { 0x020000 },
        pont: None,
    });
    let mut table = [0u8; 64];
    table[..4].copy_from_slice(b"DMAR");
    table[4] = 64;
    table[8] = 1;
    table[36] = 47;
    table[37] = 1;
    table[50] = 16;
    table[52] = 1;
    table[56..].copy_from_slice(&UNITE.to_le_bytes());
    table[9] = 0u8.wrapping_sub(table.iter().copied().fold(0u8, u8::wrapping_add));
    let inv = Inventaire::decouvrir_groupes(&[&table], &fonctions).unwrap();
    let consommateurs = [(8, 1), (16, 2), (24, 3)].map(|(sid, domaine)| remise::Consommateur {
        sid,
        alias: sid,
        domaine,
        contrat: [domaine as u8; 32],
    });
    let page = |debut| Plage {
        debut,
        octets: 4096,
    };
    let (service, voisin, protegees) = {
        let slot = UNITES.lock();
        let u = &slot[0];
        let f = u.service;
        let v = &u.domaines[2];
        (
            [f[0].pa, f[2].pa | 7, f[3].pa, f[4].pa],
            Mapping {
                domaine: novaos_vtd_multi::Domaine {
                    unite: u.base,
                    did: v.did,
                },
                traduction: Traduction {
                    iova: v.feuilles[0].iova,
                    ram: page(v.pages[0].pa),
                    droits: Droits::Lecture,
                },
            },
            f.map(|z| page(z.pa)),
        )
    };
    let mut p = p::Patrimoine {
        commutation_ram: None,
        vue: remise::Vue {
            lien: remise::Liaison {
                boot: EFI,
                carte_finale: [0; 32],
                generation: 1,
                titulaire: [3; 32],
                segment: 0,
                unite: UNITE,
                cible: 8,
                rtaddr: service[0],
                gsts: ACTIF,
                perimetre: [4; 32],
            },
            consommateurs: &consommateurs,
            irq: &[],
            reservations: &[],
        },
        voisins: &[voisin],
        protegees: &protegees,
        registres_bar: &[8, 16, 24].map(|rid| p::RegistresBar {
            adresse: adresse(rid),
            mots: if rid == 8 {
                &[0x80000000, 0, 0, 0, 0, 0]
            } else {
                &[0; 6]
            },
        }),
        barres: &[p::AffectationBar {
            adresse: adresse(8),
            pci: BAR,
        }],
        decodages: &[p::Fenetre {
            pci: BAR,
            cpu: BAR.debut,
        }],
        routes: &[(24, 5, 0x51)],
        stockage: [6; 32],
        garde: [9; 32],
    };
    let pci = if alx {
        (0xe0a1_1969, 0x0200_0010)
    } else {
        (0x15fc_8086, 0x0200_0020)
    };
    // Fixé séparément du boot long et également lu depuis boot_id::current().
    let mut bail = p::Bail {
        source: adresse(8),
        incarnation: 1,
        bar: BAR,
        epoque: 1,
        titulaire: 8,
        demarrage: [13; 16],
        pci,
        service,
        did: 1,
        index: 6,
        vecteur: 0x56,
    };
    if cas == Historique {
        bail.demarrage[0] ^= 1;
    }
    let interrompre = Cell::new(None);
    let mut banc = Banc {
        interrompre: &interrompre,
        cas,
        a: p,
        b: bail,
        cartes: pages,
        gel: None,
        dettes: [1; 5],
        journal: RefCell::new(p::Chronique::nouvelle(p.vue.lien, p.garde)),
        temps: Cell::new(0),
        operations: 0,
        reserve: false,
        ferme: false,
        rang: 0,
        consultations: Cell::new(0),
        invalide: Cell::new(false),
    };
    let preuve = c::produire(&inv, &mut banc, AGENTS, p, bail, pages, &[], false);
    let mut sorties = SORTIES;
    p.vue.lien.carte_finale = SORTIES[1].1;
    banc.a = p;
    let mut carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
    // Employer le plan du superviseur et ses allocations, indépendamment
    // des valeurs descriptives que renvoie le reçu.
    let mut attendues: Vec<_> = {
        let slot = UNITES.lock();
        let cadres = &slot[0].domaines[0].pages;
        let n = if alx { 259 } else { 258 };
        assert_eq!(cadres.len(), n);
        cadres
            .iter()
            .enumerate()
            .map(|(i, f)| {
                let (iova, droits) = match i {
                    0 | 1 => (
                        (i as u64 + 1) * 4096,
                        if alx {
                            Droits::Lecture
                        } else {
                            Droits::LectureEcriture
                        },
                    ),
                    2 if alx => (12288, Droits::Ecriture),
                    _ if i < n - 128 => (TX + (i + 256 - n) as u64 * 4096, Droits::Lecture),
                    _ => (RX + (i + 128 - n) as u64 * 4096, Droits::Ecriture),
                };
                Mapping {
                    domaine: novaos_vtd_multi::Domaine {
                        unite: UNITE,
                        did: 1,
                    },
                    traduction: Traduction {
                        iova,
                        ram: page(f.pa),
                        droits,
                    },
                }
            })
            .collect()
    };
    if cas == Carte {
        carte[9] ^= 1;
    }
    if cas == Cadre {
        attendues.last_mut().unwrap().traduction.ram.debut += 4096;
    }
    let mut d = chaine::Designation {
        epoque: Epoque {
            boot: EFI,
            generation: 1,
            cle_efi: 40,
            producteur: [3; 32],
        },
        carte: &carte,
        pas: 40,
        enfant: Enfant {
            racine: (0x6a00_0000, 0x1a42_0000),
            bar: (BAR.debut, BAR.octets),
            adresse: (0, 0, 8),
            ident: pci.0,
            classe: pci.1,
        },
        agents: AGENTS,
        patrimoine: p,
        bail,
        lot: &attendues,
        destination: 1,
        canal: 43,
    };
    match cas {
        Prefixe => d.epoque.boot[31] ^= 1,
        Court => d.bail.demarrage[15] ^= 1,
        Cle => d.epoque.cle_efi += 1,
        Pas => d.pas = 48,
        Producteur => d.epoque.producteur[31] ^= 1,
        Generation => d.epoque.generation += 1,
        Fonction => d.enfant.adresse.2 = 16,
        Parent => d.enfant.racine.0 += 4096,
        Etendue => d.enfant.bar.1 -= 4096,
        Agent => d.agents.enfant = 101,
        Journal => sorties[0].0 += 3,
        Canal => d.canal += 1,
        Alias => regie.alias = 16,
        Titulaire => d.bail.titulaire = 16,
        Incarnation => d.bail.incarnation += 1,
        Route => d.destination += 1,
        Service => d.bail.service[3] += 4096,
        Unite => d.patrimoine.vue.lien.unite += 4096,
        DernierePage => contrat.pages.last_mut().unwrap().1 += 4096,
        Voisin => d.patrimoine.stockage[0] ^= 1,
        VoisinModifie => p.stockage[0] ^= 1,
        _ => (),
    }
    let mut piece = if cas == SansPiece {
        None
    } else {
        origine.simuler(d)
    };
    let resultat = preuve.ok_or("cooperation producteur").and_then(|preuve| {
        let suivi = chaine::recevoir(
            &mut piece,
            &inv,
            preuve,
            &sorties,
            1,
            &mut banc,
            p,
            &[],
            false,
            token,
            &recu,
        )?;
        let mut registres = {
            let slot = UNITES.lock();
            let r = slot[0].registres;
            [0, 8, 16, 24, 32, 48, 0x90, 0xb8].map(|off| r.r64(off))
        };
        match cas {
            Capacite => registres[1] ^= 1,
            EtatUnite => registres[3] ^= 1u64 << 63,
            _ => (),
        }
        remise_mac_tests::avec_unite(
            alx,
            registres,
            |etat| suivi.confronter(etat),
            |suivi, mac| {
                match cas {
                    Registre => UNITES.lock()[0].domaines[0].titulaire = 16,
                    Retour => interrompre.set(Some(1)),
                    Perte => {
                        let mut e = mac.epoque();
                        e.generation += 1;
                        if e != mac.epoque() {
                            origine.rompre();
                        }
                        e.generation -= 1;
                        assert!(e == mac.epoque());
                    }
                    _ => (),
                }
                suivi.controler(mac, 43, &71, &mut regie, &mut contrat)
            },
        )
    });
    let attendu = match cas {
        Conforme | Rejeu => Ok(()),
        Historique | AvantSortie | ActiviteBoot => Err("cooperation producteur"),
        SansPiece => Err("provenance absente ou consommee"),
        Prefixe | Cle | Pas | Generation | Unite | Voisin | VoisinModifie => {
            Err("origine, periode ou sortie EFI")
        }
        Court | Fonction | Etendue | Titulaire | Incarnation | Route | Service | Cadre => {
            Err("enfant, titulaire ou ressources")
        }
        Journal => Err("journal EFI"),
        Trou | Intervalle | Agent => Err("cooperation sans continuite"),
        Perte | Canal => Err("transfert et domaine discordants"),
        EtatUnite => Err("etat DRHD discordant"),
        Carte | Parent | Producteur => Err("designation du gestionnaire"),
        Registre => Err("lot perime"),
        Retour => Err("historique au retour"),
        Decision | Capacite | Alias | DernierePage | Fermeture => Err("veto du domaine ferme"),
    };
    assert_eq!(
        resultat,
        attendu,
        "{cas:?} regie={} n={} phases={} jeton={token:?}",
        regie.appels.get(),
        banc.operations,
        banc.rang
    );
    if !matches!(cas, Historique | AvantSortie | ActiviteBoot) {
        assert!(piece.is_none());
    }
    if cas == Decision {
        assert!(A_ROMPRE.take().is_none());
        assert_eq!(regie.appels.get(), 1);
    }
    if cas == Rejeu {
        let mut initial = p;
        initial.vue.lien.carte_finale = [0; 32];
        assert!(c::produire(&inv, &mut banc, AGENTS, initial, bail, pages, &[], false).is_none());
        assert_eq!(banc.operations, 8);
        assert!(
            origine
                .simuler(chaine::Designation {
                    epoque: Epoque {
                        boot: EFI,
                        generation: 1,
                        cle_efi: 40,
                        producteur: [3; 32]
                    },
                    carte: &carte,
                    pas: 40,
                    enfant: Enfant {
                        racine: (0x6a00_0000, 0x1a42_0000),
                        bar: (BAR.debut, BAR.octets),
                        adresse: (0, 0, 8),
                        ident: pci.0,
                        classe: pci.1
                    },
                    agents: AGENTS,
                    patrimoine: p,
                    bail,
                    lot: &attendues,
                    destination: 1,
                    canal: 43
                })
                .is_none()
        );
        println!(
            "Seconde remise {} refus producteur et piece deja consommee",
            if alx { "ALX" } else { "TGP" }
        );
    }
    if cas == Registre {
        let mut slot = UNITES.lock();
        slot[0].domaines[0].titulaire = 8;
        assert!(slot[0].domaines[0].quarantaine);
    }
    if resultat.is_ok() {
        assert_eq!((banc.operations, banc.rang, regie.appels.get()), (8, 11, 1));
        assert!(banc.ferme && banc.reserve && banc.gel.is_none());
    }
    assert!(depots().is_empty());
    assert_eq!(initial, bilan());
    assert_eq!(pages.len(), if alx { 259 } else { 258 });
    temoin();
    let slot = UNITES.lock();
    let u = &slot[0];
    let d = &u.domaines[0];
    assert!(!d.moteurs && d.route.is_none() && d.pages.len() == pages.len());
    println!(
        "Continuité {} {cas:?} efi={} reprise={} phase={} bornes={} titulaire={} incarnation={} epoque={} unite={:x} sid={} did={} index={} vecteur={:x} pages={} verifications={} depots=0 rendus=0 voisin=intact {resultat:?}",
        if alx { "ALX" } else { "TGP" },
        banc.operations,
        banc.reserve,
        banc.rang,
        banc.temps.get(),
        cible.titulaire,
        cible.incarnation,
        cible.epoque,
        cible.unite,
        cible.sid,
        cible.did,
        cible.index,
        cible.vecteur,
        d.pages.len(),
        regie.appels.get()
    );
}

#[test]
fn du_gestionnaire_au_domaine_sans_publication() {
    for alx in [false, true] {
        for cas in [
            Conforme,
            SansPiece,
            Prefixe,
            Court,
            Cle,
            Carte,
            Pas,
            Producteur,
            Generation,
            Decision,
            Capacite,
            EtatUnite,
            Fonction,
            Parent,
            Etendue,
            Agent,
            Journal,
            AvantSortie,
            ActiviteBoot,
            Trou,
            Perte,
            Retour,
            Intervalle,
            Canal,
            Alias,
            Titulaire,
            Incarnation,
            Route,
            Service,
            Unite,
            Cadre,
            DernierePage,
            Voisin,
            VoisinModifie,
            Fermeture,
            Registre,
            Rejeu,
            Historique,
        ] {
            essai(alx, cas)
        }
    }
}
