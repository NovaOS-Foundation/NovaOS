// SPDX-License-Identifier: MIT
//! Un seul enfant terminal. Les identifiants, mesures et transitions EFI
//! sont fictifs. L'observateur du Poste relit les tables installées en RAM.
use super::{Ancien, Inventaire, Mapping, Panne, Poste, Profil, p, parcours, remise};
use Ouverture::*;
use p::cooperation::*;

const BUS: Agent = Agent {
    binding: 4,
    image: 4,
    mesure: [40; 32],
};
const NIC: Agent = Agent {
    binding: 5,
    image: 6,
    mesure: [60; 32],
};
const C: Cible = Cible {
    racine: 1,
    nic: 2,
    enfant: 3,
    bus: BUS,
    pilote: NIC,
};
const STOP: Operation = Operation::Detacher {
    nic: 2,
    binding: 5,
    enfant: 3,
};
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Cas {
    Bon,
    VetoAvant(Defaut),
    VetoApres(Defaut),
    Direct,
    Rupture(usize),
    Image,
    Declaration,
    Double,
    Incomplet,
    Dependance,
    NonBorne,
    Erreur,
    EnfantSeul,
    Reconnexion,
    Racine,
    Inconnu,
    Reste(usize),
    Repos,
    Dma,
    Irq,
    Droits,
    Perte(u64),
    Rejeu,
    Generation,
    Cle,
    Carte,
    Journal,
    Trou,
    Reservation,
    Voisin,
    GelAbsent,
    MauvaiseCible,
}
use self::Cas::*;

// Les deux listes sont propres au modèle hôte. Le contrat du superviseur
// et la table du producteur sont conservés séparément dès le gel.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Defaut {
    Boot,
    Generation,
    Incarnation,
    Rang,
    Reference,
    Lecture,
    MemeTable,
    Omission,
    EcartStockage,
    Residuel,
    Consultation,
    Gestion,
    Successeur,
    AutreParent,
    Partage,
    Demarrage,
    Stockage,
    HorsChamp,
}

struct Releve {
    origine: OrigineUsages,
    usages: Vec<Usage>,
    liaisons: Vec<(u64, u64)>,
    stockage: Vec<u64>,
    demarrage: Vec<u64>,
    complet: bool,
    sans_cible: bool,
}

fn usage(hote: u64, agent: u64, cible: u64, protocole: Protocole, attribut: u32) -> Usage {
    Usage {
        hote,
        agent,
        controleur: Some(cible),
        protocole,
        attribut,
        compte: 1,
    }
}

impl Releve {
    fn vue(&self) -> InventaireUsages<'_> {
        InventaireUsages {
            origine: self.origine,
            usages: &self.usages,
            liaisons: &self.liaisons,
            stockage: &self.stockage,
            demarrage: &self.demarrage,
            complet: self.complet,
            sans_cible: self.sans_cible,
        }
    }

    fn injecter(&mut self, defaut: Defaut) {
        use Defaut::*;
        match defaut {
            // Les deux vues concordent mais ne correspondent plus au Point.
            Boot => self.origine.boot[31] ^= 1,
            Generation => self.origine.generation += 1,
            Incarnation => self.origine.incarnation += 1,
            Rang => self.origine.rang += 1,
            Consultation | Omission => self.usages.push(usage(2, 7, 2, Protocole::Pci, 2)),
            Gestion => self.usages.push(usage(2, 7, 2, Protocole::Autre(4), 16)),
            Successeur => self.usages.push(usage(3, 5, 8, Protocole::Autre(4), 8)),
            AutreParent => self.usages.push(usage(8, 7, 3, Protocole::Autre(4), 8)),
            Partage => self.liaisons.push((7, NIC.image)),
            Demarrage => self.demarrage.push(C.nic),
            Stockage => self.stockage.push(C.nic),
            HorsChamp => self.sans_cible = true,
            EcartStockage => {
                self.stockage.pop();
            }
            Residuel => self.demarrage.push(15),
            Reference | Lecture | MemeTable => {}
        }
    }
}

// La retenue du Poste survit à la disparition de cet adaptateur.
// La déconnexion du dernier enfant doit aussi retirer la gestion de la NIC.
struct Firmware<'a> {
    poste: &'a Poste,
    cas: Cas,
    appels: Vec<Operation>,
    lignes: Vec<(Ouverture, u32)>,
    images: [Agent; 2],
    liaisons: [(u64, u64); 2],
    enfant: bool,
    solde: Solde,
    sorties: usize,
    detachements: usize,
    avances: usize,
    scellements: usize,
    reference: Releve,
    lecture: Releve,
}
impl Firmware<'_> {
    fn dependances(&mut self, avant: bool) {
        // La référence du superviseur et le relevé de la régie proviennent de
        // listes différentes. Seule la liaison pont vers NIC demeure après l'arrêt.
        if !avant {
            self.lecture.origine.rang += 1;
            self.reference.origine.rang += 1;
            self.lecture.usages.retain(|u| u.hote != C.nic);
            self.reference.usages.truncate(1);
        }
        let faute = match self.cas {
            VetoAvant(d) if avant => d,
            VetoApres(d) if !avant => d,
            _ => return,
        };
        self.reference.injecter(faute);
        if !matches!(faute, Defaut::Omission | Defaut::EcartStockage) {
            self.lecture.injecter(faute);
        }
        self.reference.complet = faute != Defaut::Reference;
        self.lecture.complet = faute != Defaut::Lecture;
    }
    fn graphe(&self) -> Graphe<'_> {
        let lecture = self.lecture.vue();
        let mut reference = self.reference.vue();
        if matches!(
            (self.cas, self.enfant),
            (VetoAvant(Defaut::MemeTable), true) | (VetoApres(Defaut::MemeTable), false)
        ) {
            reference.usages = lecture.usages;
        }
        Graphe {
            dependances: Dependances { lecture, reference },
            lignes: &self.lignes,
            images: &self.images,
            liaisons: &self.liaisons,
            complet: self.cas != Incomplet,
            enfant_present: self.enfant,
            dependance_demarrage: self.cas == Dependance,
        }
    }
    fn observer(&mut self, mut q: Point) -> Option<Constat> {
        self.appels.push(q.operation);
        if q.rang == 5 {
            if let Rupture(i) = self.cas {
                self.poste.rupture(i)
            }
        }
        self.poste.inspecter()?;
        assert_eq!(q.rang, self.appels.len() as u64);
        if self.cas == Rejeu && q.tentative == 2 {
            q.tentative = 1
        }
        if self.cas == Generation && q.operation == Operation::Relais {
            q.portee.bail.epoque -= 1
        }
        let mut solde = self.solde;
        if self.cas == Reconnexion && q.operation == Operation::Controle {
            solde.droits_retires = false
        }
        Some(Constat {
            point: q,
            gel_exclusif: self.poste.retenue.get(),
            fermeture_autorisee: true,
            agents_bornes: self.cas != NonBorne,
            pertes: u64::from(self.cas == Perte(q.rang)),
            solde: (self.cas != Inconnu).then_some(solde),
        })
    }
}
impl Destinataire for Ancien<'_> {
    fn consommer_gel(&mut self, t: Portee) -> bool {
        self.poste.retenue.get() && self.poste.gel.take() == Some(t)
    }
}
impl Producteur for Firmware<'_> {
    fn geler(&mut self, t: Portee, p: p::Patrimoine<'_>, lot: &[Mapping]) -> bool {
        if t.cible != C || self.poste.retenue.replace(true) || !self.poste.preparer(p, t.bail, lot)
        {
            return false;
        }
        self.lecture.origine = OrigineUsages {
            boot: t.origine.boot,
            generation: t.origine.generation,
            incarnation: t.bail.incarnation,
            rang: 1,
        };
        if self.cas != GelAbsent {
            self.poste.gel.set(Some(t))
        }
        true
    }
    fn inventaire(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
        assert!(self.appels.is_empty());
        self.dependances(true);
        Some((self.observer(q)?, self.graphe()))
    }
    fn detacher(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
        self.detachements += 1;
        assert_eq!(self.appels, [Operation::Inventaire]);
        assert_eq!(q.operation, STOP);
        self.enfant = false;
        self.lignes.pop()?;
        if self.cas == Erreur {
            self.appels.push(STOP);
            return None;
        }
        if self.cas != EnfantSeul {
            self.lignes.pop()?;
        }
        if self.cas == Racine {
            self.lignes.clear()
        }
        // Soldes modélisés séparément du statut de l'appel. Chaque file
        // commence avec une opération en vol. Laisser une dette sur panne.
        for (i, n) in self.solde.restes.iter_mut().enumerate() {
            if self.cas != Reste(i) {
                *n = n.checked_sub(1)?;
            }
        }
        self.solde.repos = self.cas != Repos;
        self.solde.dma_invalide = self.cas != Dma;
        self.solde.irq_invalidee = self.cas != Irq;
        self.solde.droits_retires = self.cas != Droits;
        self.dependances(false);
        Some((self.observer(q)?, self.graphe()))
    }
    fn avancer(&mut self, q: Point) -> Option<(Constat, Reponse)> {
        self.avances += 1;
        let keys = [41, 9, 13];
        let r = match q.operation {
            Operation::Carte => {
                assert_eq!(q.tentative, self.sorties as u64 + 1);
                let cle = if self.cas == Cle && self.sorties == 1 {
                    41
                } else {
                    keys[self.sorties]
                };
                Reponse::Carte {
                    cle,
                    empreinte: if self.cas == Direct {
                        [2; 32]
                    } else {
                        [[1; 32], [3; 32], [2; 32]][self.sorties]
                    },
                }
            }
            Operation::Sortir { cle } => {
                assert_eq!(cle, keys[self.sorties]);
                self.sorties += 1;
                if self.cas == Direct || self.sorties == 3 {
                    Reponse::Sortie
                } else {
                    Reponse::CleRefusee
                }
            }
            Operation::Relais => Reponse::Relais,
            Operation::Controle => Reponse::Controle,
            _ => return None,
        };
        Some((self.observer(q)?, r))
    }
    fn sceller(&mut self, e: p::Evenement, carte: [u8; 32]) -> Option<[p::Mesure; 4]> {
        self.scellements += 1;
        let mut m = self.poste.mesurer(e, carte)?;
        if e == p::Evenement::Relais {
            if self.cas == Journal {
                m[1].piece = [88; 32]
            }
            if self.cas == Trou {
                m[0].debut += 1
            }
        }
        Some(m)
    }
}

pub(super) fn relever<'a>(
    cas: Cas,
    poste: &Poste,
    inv: &Inventaire<'_>,
    mut avant: p::Patrimoine<'a>,
    b: p::Bail,
    lot: &'a [Mapping],
) -> Option<Remise<'a>> {
    avant.vue.lien.carte_finale = [0; 32];
    let mut f = Firmware {
        poste,
        cas,
        appels: vec![],
        lignes: vec![
            (
                Enfant {
                    controleur: 1,
                    agent: 4,
                    enfant: 2,
                },
                1,
            ),
            (
                Gestion {
                    controleur: 2,
                    agent: 5,
                },
                1,
            ),
            (
                Enfant {
                    controleur: 2,
                    agent: 5,
                    enfant: 3,
                },
                1,
            ),
        ],
        images: [BUS, NIC],
        liaisons: [(4, 4), (5, 6)],
        enfant: true,
        sorties: 0,
        detachements: 0,
        avances: 0,
        scellements: 0,
        // Aucune comparaison d'ordre. Les témoins utilisent des dispositions opposées.
        reference: Releve {
            origine: OrigineUsages {
                boot: avant.vue.lien.boot,
                generation: avant.vue.lien.generation,
                incarnation: b.incarnation,
                rang: 1,
            },
            usages: vec![
                usage(1, 4, 2, Protocole::Racine, 8),
                usage(2, 5, 2, Protocole::Pci, 16),
                usage(2, 5, 3, Protocole::Pci, 8),
            ],
            liaisons: vec![(4, 4), (5, 6)],
            stockage: vec![11, 12],
            demarrage: vec![13, 14],
            complet: true,
            sans_cible: false,
        },
        lecture: Releve {
            // Le gel installe l'identité du relevé de la régie.
            origine: OrigineUsages {
                boot: [0; 32],
                generation: 0,
                incarnation: 0,
                rang: 0,
            },
            usages: vec![
                usage(C.nic, NIC.binding, C.enfant, Protocole::Pci, 8),
                usage(C.nic, NIC.binding, C.nic, Protocole::Pci, 16),
                usage(C.racine, BUS.binding, C.nic, Protocole::Racine, 8),
            ],
            liaisons: vec![(NIC.binding, NIC.image), (BUS.binding, BUS.image)],
            stockage: vec![12, 11],
            demarrage: vec![14, 13],
            complet: true,
            sans_cible: false,
        },
        solde: Solde {
            restes: [1; 5],
            repos: false,
            dma_invalide: false,
            irq_invalidee: false,
            droits_retires: false,
        },
    };
    let trio: [_; 3] = f.lignes.as_slice().try_into().unwrap();
    match cas {
        Image => f.images[1].mesure = [0; 32],
        Declaration => f.liaisons[1] = (5, 4),
        Double => f.lignes.push(f.lignes[1]),
        _ => (),
    }
    let temoin = poste.temoin();
    let piece = produire(inv, &mut f, C, avant, b, lot, &[], false);
    assert!(poste.retenue.get());
    let n = match cas {
        VetoAvant(_) => 1,
        VetoApres(_) => 2,
        Image | Declaration | Double | Incomplet | Dependance | NonBorne => 1,
        Erreur | EnfantSeul | Racine | Inconnu | Reste(_) | Repos | Dma | Irq | Droits => 2,
        Rejeu | Cle | Rupture(_) => 5,
        Direct => 6,
        Generation | Trou => 9,
        Perte(i) => i as usize,
        _ => 10,
    };
    assert_eq!(f.appels.len(), n, "{cas:?}");
    // Le compteur est posé à l'entrée de detacher, pas au retour de l'observation.
    assert_eq!(f.detachements, usize::from(n >= 2), "{cas:?}");
    if matches!(cas, VetoAvant(_) | VetoApres(_)) {
        let avant = matches!(cas, VetoAvant(_));
        assert_eq!(f.enfant, avant);
        assert_eq!(f.appels, [Operation::Inventaire, STOP][..n]);
        assert_eq!((f.avances, f.scellements, f.sorties), (0, 0, 0));
        assert!(poste.gel.get().is_some() && poste.retenue.get());
        assert_eq!(f.solde.restes, [u64::from(avant); 5]);
        assert!(
            f.solde.repos == !avant
                && f.solde.dma_invalide == !avant
                && f.solde.irq_invalidee == !avant
                && f.solde.droits_retires == !avant
        );
        let g = f.graphe();
        assert!(g.complet && !g.dependance_demarrage && g.enfant_present == avant);
        assert!(g.lignes == &trio[..if avant { 3 } else { 1 }]);
        assert!(g.images == [BUS, NIC] && g.liaisons == [(4, 4), (5, 6)]);
        if matches!(
            cas,
            VetoAvant(Defaut::EcartStockage) | VetoApres(Defaut::EcartStockage | Defaut::Residuel)
        ) {
            // Les deux inventaires pris isolément restent cohérents. Le refus
            // exige leur confrontation ou celle du reliquat entre les deux phases.
            for v in [g.dependances.reference, g.dependances.lecture] {
                assert_eq!(
                    analyser_usages(C.racine, C.nic, C.enfant, (4, 4), (5, 6), v, avant, None),
                    AnalyseUsages::default()
                );
            }
        }
    }
    assert_eq!(
        f.appels.iter().filter(|x| **x == STOP).count(),
        usize::from(n >= 2)
    );
    assert_eq!(
        piece.is_some(),
        matches!(
            cas,
            Bon | Direct | Carte | Journal | Reservation | Voisin | GelAbsent | MauvaiseCible
        ),
        "{cas:?}"
    );
    assert!(produire(inv, &mut f, C, avant, b, lot, &[], false).is_none());
    assert_eq!(f.appels.len(), n);
    assert_eq!(f.detachements, usize::from(n >= 2));
    let incident = if let Rupture(i) = cas { Some(i) } else { None };
    temoin(incident, cas == Cle);
    assert_eq!(
        poste.inspecter().is_some(),
        incident.is_none() && cas != Cle,
        "{cas:?}"
    );
    piece.map(|piece| {
        let sorties = [
            (41, [1; 32], false),
            (9, [3; 32], false),
            (13, [2; 32], true),
        ];
        let directe = [(41, [2; 32], true)];
        let attendu: &[_] = if cas == Direct { &directe } else { &sorties };
        piece
            .recouper_sorties(attendu, 1)
            .expect("cartes successives")
    })
}
pub(super) fn consommer<'a, P: Destinataire>(
    cas: Cas,
    preuve: Remise<'_>,
    inv: &Inventaire<'_>,
    source: &'a mut P,
    mut attendu: p::Patrimoine<'a>,
    b: p::Bail,
    lot: &'a [Mapping],
) -> Option<p::GardeRam<'a, P>> {
    let mut cible = C;
    match cas {
        Carte => attendu.vue.lien.carte_finale = [3; 32],
        Reservation => attendu.vue.reservations = &[],
        Voisin => attendu.stockage = [9; 32],
        MauvaiseCible => cible.pilote.image = 7,
        _ => (),
    }
    let r = inv.reprendre_cooperative_ram(preuve, cible, source, attendu, b, lot, &[], false);
    if matches!(cas, Bon | Direct) {
        return Some(r.unwrap());
    }
    assert!(matches!(r, Err(remise::Issue::Quarantaine)), "{cas:?}");
    None
}

#[test]
fn deux_profils_relais_reprises_et_retrait() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        parcours(p, 384, Panne::Aucune, Some(Direct));
        for mio in [384, 4096, 16384, 32768, 65536, 131072] {
            parcours(p, mio, Panne::Aucune, Some(Bon))
        }
        for panne in [Panne::Feuille, Panne::Irte, Panne::Exclusion, Panne::Pret] {
            parcours(p, 384, panne, Some(Bon))
        }
    }
}
#[test]
fn refus_avant_cession() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for cas in [
            Image,
            Declaration,
            Double,
            Incomplet,
            Dependance,
            NonBorne,
            Erreur,
            EnfantSeul,
            Reconnexion,
            Racine,
            Inconnu,
            Repos,
            Dma,
            Irq,
            Droits,
            Rejeu,
            Generation,
            Cle,
            Carte,
            Journal,
            Trou,
            Reservation,
            Voisin,
            GelAbsent,
            MauvaiseCible,
        ]
        .into_iter()
        .chain((0..4).map(Rupture))
        .chain((0..5).map(Reste))
        .chain((1..=10).map(Perte))
        {
            parcours(p, 384, Panne::Aucune, Some(cas))
        }
    }
}

#[test]
fn veto_usages_avant_detacher_et_au_retour() {
    // Mêmes anciennes conditions que le nominal. Seuls changent les usages
    // et leur provenance. Un refus au retour interdit déjà la première carte.
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for d in [
            Defaut::Boot,
            Defaut::Generation,
            Defaut::Incarnation,
            Defaut::Rang,
            Defaut::Lecture,
            Defaut::Reference,
            Defaut::MemeTable,
            Defaut::Omission,
            Defaut::EcartStockage,
            Defaut::Consultation,
            Defaut::Gestion,
            Defaut::Successeur,
            Defaut::AutreParent,
            Defaut::Partage,
            Defaut::Demarrage,
            Defaut::Stockage,
            Defaut::HorsChamp,
        ] {
            parcours(p, 384, Panne::Aucune, Some(VetoAvant(d)));
            parcours(p, 384, Panne::Aucune, Some(VetoApres(d)));
        }
        // Deux vues saines et concordantes, mais le marqueur 15 n'existait
        // pas dans le reliquat figé par le noyau avant detacher.
        parcours(p, 384, Panne::Aucune, Some(VetoApres(Defaut::Residuel)));
    }
}

#[test]
fn echo_prive_avant_acquittement() {
    use ethernet_pci::port::remise_ram::echo_avant_irq;
    let tx = [9; 16];
    let mut trame = [7; 60];
    trame[..14].copy_from_slice(&[2, 0, 0, 0, 0, 2, 2, 0, 0, 0, 0, 1, 0x88, 0xb5]);
    trame[14..22].copy_from_slice(&3u64.to_le_bytes());
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for n in [1u64, 255, 256, 257] {
            let mut w = [0; 128];
            w[0] = 2;
            w[8] = 3;
            trame[22..30].copy_from_slice(&n.to_le_bytes());
            w[48..108].copy_from_slice(&trame);
            w[53] = 1;
            w[59] = 2;
            for x in &mut w[70..108] {
                *x ^= 0xa5;
            }
            w[112..120].copy_from_slice(&n.to_le_bytes());
            if p == Profil::I219Tgp {
                w[16..32].copy_from_slice(&tx);
                w[28] = 1;
                w[40] = 3;
                w[44] = 60;
                w[108] = 0x81;
            } else {
                w[16] = n as u8;
                let index = (n - 1) as u8;
                w[34] = (index << 4) | 1;
                w[35] = index >> 4;
                w[44] = 64;
                w[47] = 128;
                w[109] = 128;
                w[110] = 1;
            }
            assert!(echo_avant_irq(p, 3, n, &tx, &trame, &w));
            let mut brut = w;
            brut[48..108].copy_from_slice(&trame);
            assert!(!echo_avant_irq(p, 3, n, &tx, &trame, &brut));
            assert!(!echo_avant_irq(p, 2, n, &tx, &trame, &w));
            assert!(!echo_avant_irq(p, 3, n + 256, &tx, &trame, &w));
            for i in 0..128 {
                let mut faux = w;
                faux[i] ^= 1;
                assert!(!echo_avant_irq(p, 3, n, &tx, &trame, &faux));
            }
        }
    }
}
