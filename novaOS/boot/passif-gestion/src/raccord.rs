// SPDX-License-Identifier: MIT
//! Point de raccord privé commun aux deux choix d'écran et à la sonde hôte.
use alloc::{string::String, vec::Vec};
use core::{
    alloc::{GlobalAlloc, Layout},
    cell::UnsafeCell,
    ptr::null_mut,
    sync::atomic::{AtomicBool, AtomicUsize, Ordering::SeqCst},
};
use p252::{dependances::Diagnostic, Base, Vue, H, R};

// Même capacité que le programme d'origine. Sur hôte, seul le témoin
// autonome mono-fil instancie ce type comme allocateur global.
pub(super) const MAX: usize = 16 << 20;
#[cfg_attr(not(target_os = "uefi"), allow(dead_code))]
pub(super) struct Tas {
    ram: UnsafeCell<[u8; MAX]>,
    curseur: AtomicUsize,
    actif: AtomicBool,
}

// SAFETY: les allocations successives sont disjointes par le CAS ci-dessous.
// Seul l'appel exclusif documenté de temporaire peut faire reculer le curseur.
unsafe impl Sync for Tas {}
unsafe impl GlobalAlloc for Tas {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = self.ram.get().cast::<u8>();
        let mut i = self.curseur.load(SeqCst);
        loop {
            let pad = p.add(i).align_offset(l.align());
            let Some(end) = i
                .checked_add(pad)
                .and_then(|n| n.checked_add(l.size()))
                .filter(|n| *n <= MAX)
            else {
                return null_mut();
            };
            match self.curseur.compare_exchange(i, end, SeqCst, SeqCst) {
                Ok(_) => return p.add(i + pad),
                Err(j) => i = j,
            }
        }
    }
    unsafe fn dealloc(&self, _: *mut u8, _: Layout) {}
}

#[cfg_attr(not(target_os = "uefi"), allow(dead_code))]
impl Tas {
    pub(super) const fn neuf() -> Self {
        Self {
            ram: UnsafeCell::new([0; MAX]),
            curseur: AtomicUsize::new(0),
            actif: AtomicBool::new(false),
        }
    }

    #[cfg(not(target_os = "uefi"))]
    pub(super) fn occupation(&self) -> usize {
        self.curseur.load(SeqCst)
    }

    // Sur l'hôte autonome uniquement. Simuler une borne déjà occupée,
    // puis s'assurer du refus avant tout recul ou déverrouillage d'autrui.
    #[cfg(not(target_os = "uefi"))]
    pub(super) unsafe fn verifier_reentree(&'static self, b: &Base, v: &Vue) {
        assert!(!self.actif.swap(true, SeqCst));
        let debut = self.occupation();
        assert!(self.temporaire(b, 2, v, 9).is_none());
        assert_eq!(debut, self.occupation());
        assert!(self.actif.swap(false, SeqCst));
    }
    // SAFETY: l'appelant doit être seul à utiliser le tas global pendant cet
    // appel. La garde de réentrée n'établit pas à elle seule cette exclusivité.
    // Action fixe sans service ni rappel. L'analyse ne modifie aucun stockage
    // de durée plus longue et ne renvoie que des scalaires copiés. Ses Vec
    // sont détruits à son retour, y compris si une réservation échoue.
    pub(super) unsafe fn temporaire(
        &'static self,
        b: &Base,
        nic: H,
        v: &Vue,
        collecteur: H,
    ) -> Option<Diagnostic> {
        self.actif
            .compare_exchange(false, true, SeqCst, SeqCst)
            .ok()?;
        let debut = self.curseur.load(SeqCst);
        let d = p252::dependances::observer(b, nic, v, collecteur);
        self.curseur.store(debut, SeqCst);
        self.actif.store(false, SeqCst);
        Some(d)
    }
}

#[cfg(target_os = "uefi")]
#[global_allocator]
static TAS: Tas = Tas::neuf();

pub(super) fn observer_puis_rapport(
    b: &Base,
    nic: H,
    v: &Vue,
    collecteur: H,
    pc: &str,
    carte: &str,
) -> (Diagnostic, R<Vec<String>>) {
    #[cfg(target_os = "uefi")]
    // SAFETY: seule application sur le BSP, aucun AP démarré, seul événement
    // créé sans fonction de notification. Aucun appel de service ni rappel
    // d'allocateur tiers entre la prise de la borne et sa restitution.
    let Some(d) = (unsafe { TAS.temporaire(b, nic, v, collecteur) }) else {
        return (Diagnostic::indisponible(), Err("REENTREE ANALYSE"));
    };
    #[cfg(not(target_os = "uefi"))]
    let d = p252::dependances::observer(b, nic, v, collecteur);
    // Conserver l'observation jusque dans le programme optimisé, même si
    // le rapport d'origine échoue. Aucun ajout à l'écran ou à son empreinte.
    core::hint::black_box(&d);
    #[cfg(feature = "complement")]
    use p252::complement::rapport;
    #[cfg(not(feature = "complement"))]
    use p252::rapport;
    (d, rapport(b, nic, v, pc, carte))
}
