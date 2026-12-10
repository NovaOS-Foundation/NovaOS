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
}
impl Firmware<'_> {
    fn graphe(&self) -> Graphe<'_> {
        Graphe {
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
        if self.cas != GelAbsent {
            self.poste.gel.set(Some(t))
        }
        true
    }
    fn inventaire(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
        assert!(self.appels.is_empty());
        Some((self.observer(q)?, self.graphe()))
    }
    fn detacher(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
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
        Some((self.observer(q)?, self.graphe()))
    }
    fn avancer(&mut self, q: Point) -> Option<(Constat, Reponse)> {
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
        solde: Solde {
            restes: [1; 5],
            repos: false,
            dma_invalide: false,
            irq_invalidee: false,
            droits_retires: false,
        },
    };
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
        Image | Declaration | Double | Incomplet | Dependance | NonBorne => 1,
        Erreur | EnfantSeul | Racine | Inconnu | Reste(_) | Repos | Dma | Irq | Droits => 2,
        Rejeu | Cle | Rupture(_) => 5,
        Direct => 6,
        Generation | Trou => 9,
        Perte(i) => i as usize,
        _ => 10,
    };
    assert_eq!(f.appels.len(), n, "{cas:?}");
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
