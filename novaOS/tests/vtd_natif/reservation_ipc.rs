// SPDX-License-Identifier: MIT
//! Façade hôte de la table des processus et des noeuds, sans ordonnanceur.
use crate::hardware::physical_dma::natif::RecuPrive;
use std::cell::RefCell;
const SEND: u32 = 1;
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct Pid {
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
thread_local! { static CORE: RefCell<Option<Core>> = const { RefCell::new(None) }; }
thread_local! { static FERMER: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
pub(crate) fn programmer_fermeture() {
    FERMER.set(true);
}
fn with<T>(f: impl FnOnce(&mut Core) -> T) -> T {
    CORE.with_borrow_mut(|s| {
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
        f(c)
    })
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
pub(crate) fn rattacher(mut r: RecuPrive, cas: u8) {
    use depot_prive::*;
    let id = Reference(258);
    let endpoint = Reference(257);
    CORE.with_borrow_mut(|s| {
        assert!(s.as_ref().is_none_or(|c| c.ipc.oem.is_none()));
        *s = Some(Core {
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
        })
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
