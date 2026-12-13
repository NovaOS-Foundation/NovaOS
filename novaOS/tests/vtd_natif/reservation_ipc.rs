// SPDX-License-Identifier: MIT
//! Façade hôte de la table des processus et des noeuds, sans ordonnanceur.
use crate::hardware::physical_dma::natif::RecuPrive;
use std::cell::RefCell;
const SEND: u32 = 1;
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub(super) struct Pid {
    slot: usize,
    number: u64,
}
pub(super) struct Child(Pid);
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct Reference(u64);
impl Reference {
    fn slot(self) -> usize {
        self.0 as u8 as usize
    }
}
#[derive(Clone, Copy)]
struct Node {
    id: Reference,
    endpoint: Reference,
    rights: u32,
    reserved: bool,
}
struct End {
    id: Reference,
    root: Reference,
    owner: u64,
}
struct Ends(End);
impl Ends {
    fn has(&self, slot: usize) -> bool {
        slot == 1
    }
    fn get(&self, slot: usize) -> &End {
        assert_eq!(slot, 1);
        &self.0
    }
}
struct Domain {
    oem: Option<depot_prive::Depot<RecuPrive>>,
    node: Node,
    ends: Ends,
}
struct Process {
    pid: Pid,
    outcome: Option<()>,
    space: Option<()>,
}
struct Table {
    slots: [Option<Process>; 1],
}
struct Core {
    ipc: Domain,
    processes: Table,
}
const PIL: Pid = Pid { slot: 0, number: 8 };
const AUTRE: Pid = Pid { slot: 0, number: 9 };
const KEY: u64 = 43;
impl Domain {
    fn lookup(&self, p: Pid, key: u64, need: u32) -> Result<Node, ()> {
        (p == PIL && key == KEY && need == SEND)
            .then_some(self.node)
            .ok_or(())
    }
}
use std::sync::{Arc, Mutex};
thread_local! {
    static CORE: RefCell<Arc<Mutex<Option<Core>>>> = RefCell::new(Arc::new(Mutex::new(None)));
    static RETOUR: std::cell::Cell<u8> = const { std::cell::Cell::new(0) };
    static APRES: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
    static CONFLIT: std::cell::Cell<Option<bool>> = const { std::cell::Cell::new(None) };
}
thread_local! { static FERMER: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
// Injecter la fermeture au retour dans le dépôt après la deuxième donnée MDIO.
pub(crate) fn fermer_au_retour_phy() {
    RETOUR.set(4);
}
pub(crate) fn programmer_fermeture() {
    FERMER.set(true);
}
fn with<T>(f: impl FnOnce(&mut Core) -> T) -> T {
    let partage = CORE.with_borrow(Arc::clone);
    let mut s = partage.try_lock().expect("garde imbriquée");
    let c = s.as_mut().unwrap();
    if FERMER.get()
        && c.ipc
            .oem
            .as_ref()
            .is_some_and(|d| d.etat == depot_prive::EtatPrive::Verification)
    {
        FERMER.set(false);
        c.ipc.clore_prive(depot_prive::SignalPrive::Mort(PIL));
    }
    let r = RETOUR.get();
    if r > 0 {
        RETOUR.set(r - 1);
        if r == 1 {
            assert_eq!(
                c.ipc.oem.as_ref().unwrap().etat,
                depot_prive::EtatPrive::Exposition
            );
            c.ipc.clore_prive(depot_prive::SignalPrive::Mort(PIL));
        }
    }
    let resultat = f(c);
    // Fermeture ordonnée après la décision, avant le retour sous UNITES.
    if APRES.get()
        && c.ipc
            .oem
            .as_ref()
            .is_some_and(|d| d.etat == depot_prive::EtatPrive::Controle)
    {
        APRES.set(false);
        c.ipc.clore_prive(depot_prive::SignalPrive::Mort(PIL));
        c.processes.slots[0] = None;
    }
    // Ordre imposé après la prise exclusive, avant UNITES. Un second
    // thread reçoit le même dépôt, sans copie du reçu ou de l'autorité.
    let conflit = CONFLIT.take();
    if conflit.is_some() {
        assert_eq!(
            c.ipc.oem.as_ref().unwrap().etat,
            depot_prive::EtatPrive::Exposition
        );
    }
    drop(s);
    if let Some(fermer) = conflit {
        std::thread::spawn(move || {
            CORE.set(partage);
            assert_eq!(reprendre(), depot_prive::Issue::Refus);
            if fermer {
                fermeture();
            }
        })
        .join()
        .unwrap();
    }
    resultat
}
mod hal {
    pub mod interrupts {
        thread_local! { pub static MASQUE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
        pub struct Guard;
        impl Guard {
            pub fn new() -> Self {
                Self
            }
            pub fn was_enabled(&self) -> bool {
                !MASQUE.get()
            }
        }
        impl Drop for Guard {
            fn drop(&mut self) {}
        }
    }
}
pub(crate) fn masquer() {
    hal::interrupts::MASQUE.set(true);
}
// DEPOT
fn core_neuf(id: Reference, endpoint: Reference) -> Core {
    Core {
        processes: Table {
            slots: [Some(Process {
                pid: PIL,
                outcome: None,
                space: Some(()),
            })],
        },
        ipc: Domain {
            oem: None,
            ends: Ends(End {
                id: endpoint,
                root: id,
                owner: PIL.number,
            }),
            node: Node {
                id,
                endpoint,
                rights: SEND,
                reserved: false,
            },
        },
    }
}

// Une projection locale de la table pour le titulaire créé après l'origine.
// L'emprunt exclusif interdit une substitution pendant le contrôle du domaine.
// Pas de dépôt, d'ordonnanceur, d'attente ni de prise de Core sous UNITES.
#[cfg(prise_froide)]
pub(crate) mod froid {
    use super::*;

    pub(crate) struct Session {
        coeur: Core,
        enfant: Child,
    }

    impl Session {
        pub(crate) fn creer() -> Self {
            Self {
                coeur: core_neuf(Reference(258), Reference(257)),
                enfant: Child(PIL),
            }
        }

        pub(crate) fn constater(&self) -> Option<(u64, u64, u64, u64)> {
            let pid = self.enfant.0;
            let p = self.coeur.processes.slots.get(pid.slot)?.as_ref()?;
            let d = &self.coeur.ipc;
            if p.pid != pid || p.space.is_none() || p.outcome.is_some() || d.oem.is_some() {
                return None;
            }
            d.titre_prive(pid, KEY)?;
            Some((pid.number, KEY, d.node.id.0, d.node.endpoint.0))
        }

        pub(crate) fn sortir(&mut self) {
            self.coeur.processes.slots[0].as_mut().unwrap().outcome = Some(());
        }

        pub(crate) fn revoquer(&mut self) {
            self.coeur.ipc.node.rights = 0;
        }

        pub(crate) fn remplacer(&mut self) {
            let d = &mut self.coeur.ipc;
            d.node.id.0 += 256;
            d.ends.0.root = d.node.id;
            assert!(self.constater().is_some());
        }
    }
}

pub(crate) fn rattacher(mut r: RecuPrive, cas: u8) {
    use depot_prive::*;
    let id = Reference(258);
    let endpoint = Reference(257);
    CORE.with_borrow(|partage| {
        let mut s = partage.try_lock().unwrap();
        assert!(s.as_ref().is_none_or(|c| c.ipc.oem.is_none()));
        *s = Some(core_neuf(id, endpoint))
    });
    let pilote = Child(PIL);
    r = confier_oem(&Child(AUTRE), KEY, r).err().unwrap();
    r = confier_oem(&pilote, KEY + 1, r).err().unwrap();
    with(|s| s.processes.slots[0].as_mut().unwrap().pid = AUTRE);
    r = confier_oem(&pilote, KEY, r).err().unwrap();
    with(|s| {
        s.processes.slots[0].as_mut().unwrap().pid = PIL;
        s.ipc.node.rights |= 2;
    });
    r = confier_oem(&pilote, KEY, r).err().unwrap();
    with(|s| s.ipc.node.rights = SEND);
    assert!(confier_oem(&pilote, KEY, r).is_ok());
    with(|s| {
        let d = &mut s.ipc;
        let titre = d.titre_prive(PIL, KEY).unwrap();
        let ancien = Reference(id.0 + 256);
        d.node.id = ancien;
        d.ends.0.root = ancien;
        let mauvais = d.titre_prive(PIL, KEY).unwrap();
        d.clore_prive(SignalPrive::Fermeture(mauvais));
        d.clore_prive(SignalPrive::Mort(AUTRE));
        d.clore_prive(SignalPrive::Retrait(ancien));
        d.node.id = id;
        d.ends.0.root = id;
        assert!(d.oem.as_ref().unwrap().courant(titre).is_some());
    });
    assert_eq!(solder_oem(&Child(PIL)), None);
    if cas == 3 {
        return;
    }
    with(|s| {
        let d = &mut s.ipc;
        let t = d.titre_prive(PIL, KEY).unwrap();
        let fin = match cas {
            0 => {
                d.clore_prive(SignalPrive::Fermeture(t));
                FinPrivee::Demande
            }
            1 => {
                d.clore_prive(SignalPrive::Retrait(id));
                FinPrivee::Revocation
            }
            _ => {
                d.clore_prive(SignalPrive::Mort(PIL));
                FinPrivee::Sortie
            }
        };
        d.clore_prive(SignalPrive::Retrait(id));
        d.clore_prive(SignalPrive::Mort(PIL));
        let r = d.oem.as_ref().unwrap();
        assert_eq!(r.etat, EtatPrive::Attente(fin));
        assert!(r.courant(t).is_none());
        s.processes.slots[0] = None;
    });
}
pub(crate) fn traiter(certain: bool) {
    assert_eq!(depot_prive::solder_oem(&Child(AUTRE)), None);
    assert_eq!(depot_prive::solder_oem(&Child(PIL)), Some(certain));
    assert_eq!(depot_prive::solder_oem(&Child(PIL)), None);
    with(|s| {
        assert_eq!(s.ipc.oem.is_none(), certain);
        if !certain {
            let d = s.ipc.oem.as_mut().unwrap();
            assert_eq!(d.etat, depot_prive::EtatPrive::Conserve);
            assert!(d.reprendre().is_none());
        }
    })
}

pub(crate) fn fermeture() {
    with(|s| {
        let t = s.ipc.titre_prive(PIL, KEY).unwrap();
        s.ipc.clore_prive(depot_prive::SignalPrive::Fermeture(t));
    });
}
pub(crate) fn lancer<A: depot_prive::Publication<u64>>(
    a: Option<(&mut A, &mut A::Lot)>,
    cle: u64,
    tiers: bool,
) -> depot_prive::Issue {
    depot_prive::publier_oem(
        &Child(if tiers { AUTRE } else { PIL }),
        KEY,
        &cle,
        a,
        depot_prive::Cycle::PublicationSeule,
    )
}
pub(crate) fn cycle<A: depot_prive::Publication<u64>>(
    a: &mut A,
    l: &mut A::Lot,
) -> depot_prive::Issue {
    depot_prive::publier_oem(
        &Child(PIL),
        KEY,
        &71,
        Some((a, l)),
        depot_prive::Cycle::Immediat,
    )
}
pub(crate) fn expose(publie: bool) {
    use depot_prive::EtatPrive::*;
    with(|s| {
        let d = s.ipc.oem.as_ref().unwrap();
        assert_eq!(d.etat, if publie { Publie } else { Conserve });
    });
    fermeture();
    assert_eq!(depot_prive::solder_oem(&Child(PIL)), None);
    with(|s| assert_eq!(s.ipc.oem.as_ref().unwrap().etat, Conserve));
}
pub(crate) fn vide() {
    with(|s| assert!(s.ipc.oem.is_none()));
}

pub(crate) fn ancienne_annulation() {
    depot_prive::tenter_annulation();
}

pub(crate) fn refuser_ancien(r: RecuPrive) {
    assert!(depot_prive::confier_oem(&Child(PIL), KEY, r).is_err());
}

pub(crate) fn programmer<A: depot_prive::Publication<u64>>(
    a: &mut A,
    l: &mut A::Lot,
    cycle: depot_prive::Cycle<u64, A>,
) -> depot_prive::Issue {
    depot_prive::publier_oem(&Child(PIL), KEY, &71, Some((a, l)), cycle)
}

pub(crate) fn installer<A>(objet: Box<depot_prive::Detention<u64, A>>) -> depot_prive::Issue
where
    A: depot_prive::Persistance<u64> + Send + 'static,
    A::Lot: Send + 'static,
    A::Temoin: Send + 'static,
{
    depot_prive::installer_oem(&Child(PIL), KEY, objet)
}
pub(crate) fn reprendre() -> depot_prive::Issue {
    depot_prive::reprendre_oem(&Child(PIL), KEY)
}
pub(crate) fn conflit(fermer: bool) {
    CONFLIT.set(Some(fermer));
}
pub(crate) fn perimes() {
    use depot_prive::*;
    assert_eq!(reprendre_oem(&Child(AUTRE), KEY), Issue::Refus);
    assert_eq!(reprendre_oem(&Child(PIL), KEY + 1), Issue::Refus);
    with(|s| {
        let d = &mut s.ipc;
        d.node.id.0 += 256;
        d.ends.0.root = d.node.id;
    });
    assert_eq!(reprendre(), Issue::Refus);
    with(|s| {
        let d = &mut s.ipc;
        d.node.id.0 -= 256;
        d.ends.0.root = d.node.id;
        assert_eq!(d.oem.as_ref().unwrap().etat, EtatPrive::Detenu);
    });
}
pub(crate) fn perte_processus() {
    with(|s| {
        s.ipc.clore_prive(depot_prive::SignalPrive::Mort(PIL));
        s.processes.slots[0] = None;
    });
}
pub(crate) fn remplacer_processus() {
    with(|s| s.processes.slots[0].as_mut().unwrap().pid = AUTRE);
}
pub(crate) fn conserve(pages: usize) {
    for _ in 0..2 {
        assert_eq!(depot_prive::retenu_oem(), Some((PIL, pages)));
        assert_eq!(reprendre(), depot_prive::Issue::Refus);
        assert_eq!(depot_prive::solder_oem(&Child(PIL)), None);
        with(|s| {
            let d = s.ipc.oem.as_ref().unwrap();
            assert_eq!(d.etat, depot_prive::EtatPrive::Conserve);
        });
    }
}

pub(crate) fn fermer_au_retour() {
    // Extraction, borne sous UNITES, puis restitution de l'objet au dépôt.
    RETOUR.set(3);
}
pub(crate) fn revoquer() {
    with(|s| {
        s.ipc
            .clore_prive(depot_prive::SignalPrive::Retrait(s.ipc.node.id))
    });
}

pub(crate) fn identifier_phy() -> depot_prive::Issue {
    depot_prive::identifier_phy_oem(&Child(PIL), KEY)
}
pub(crate) fn refuser_phy_etranger() {
    assert_eq!(
        depot_prive::identifier_phy_oem(&Child(AUTRE), KEY),
        depot_prive::Issue::Refus
    );
    assert_eq!(
        depot_prive::identifier_phy_oem(&Child(PIL), KEY + 1),
        depot_prive::Issue::Refus
    );
}

pub(crate) fn programmer_detenu(plan: depot_prive::Proposition) -> depot_prive::Issue {
    depot_prive::programmer_oem(&Child(PIL), KEY, plan)
}
pub(crate) fn refuser_programme_etranger(plan: depot_prive::Proposition) {
    use depot_prive::*;
    assert_eq!(programmer_oem(&Child(AUTRE), KEY, plan), Issue::Refus);
    assert_eq!(programmer_oem(&Child(PIL), KEY + 1, plan), Issue::Refus);
}
pub(crate) fn fermer_prochain_retour() {
    // Dernière décision sous UNITES puis remise au dépôt.
    RETOUR.set(2);
}

pub(crate) fn retirer_detenu() -> depot_prive::Issue {
    depot_prive::retirer_programme_oem(&Child(PIL), KEY)
}
pub(crate) fn refuser_retrait_etranger() {
    use depot_prive::*;
    assert_eq!(retirer_programme_oem(&Child(AUTRE), KEY), Issue::Refus);
    assert_eq!(retirer_programme_oem(&Child(PIL), KEY + 1), Issue::Refus);
}
pub(crate) fn mort_apres_decision() {
    APRES.set(true);
}
pub(crate) fn mort_confirmee() {
    assert!(!APRES.get());
    with(|s| assert!(s.processes.slots[0].is_none()));
}

pub(crate) fn agir(q: depot_prive::DemandeActive) -> depot_prive::Issue {
    depot_prive::activite_oem(&Child(PIL), KEY, q)
}

// Injection ordonnée avant le point de décision. Aucun appel de with ici.
pub(crate) fn fermer_a_la_decision() {
    RETOUR.set(1);
}
pub(crate) fn refuser_actif_etranger(q: depot_prive::DemandeActive) {
    use depot_prive::*;
    assert_eq!(activite_oem(&Child(AUTRE), KEY, q), Issue::Refus);
    assert_eq!(activite_oem(&Child(PIL), KEY + 1, q), Issue::Refus);
}
