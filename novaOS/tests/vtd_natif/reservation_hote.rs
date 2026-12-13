// SPDX-License-Identifier: MIT
//! Hôte uniquement. Aucune adresse de cette mémoire ne désigne du matériel.
#![allow(dead_code)]
extern crate alloc;
mod sched {
    pub mod process {
        pub mod ipc {
            // IPC
        }
    }
    pub mod sync {
        pub struct Mutex<T>(std::sync::Mutex<T>);
        impl<T> Mutex<T> {
            pub const fn new(t: T) -> Self {
                Self(std::sync::Mutex::new(t))
            }
            pub fn lock(&self) -> std::sync::MutexGuard<'_, T> {
                self.0.try_lock().expect("attente imbriquée")
            }
        }
    }
}
mod hal {
    pub fn log(_: std::fmt::Arguments) {
        panic!("activation")
    }
}
mod boot_id {
    pub fn current() -> Option<[u8; 16]> {
        Some([13; 16])
    }
}
mod memory {
    pub unsafe fn release_dma(pa: u64) {
        crate::hardware::block::io::rendre(pa)
    }
    #[cfg(not(remise_fermee))]
    pub fn vue_io_exacte(pa: u64, va: usize) -> bool {
        crate::hardware::block::io::feuille(pa, va)
    }
    #[cfg(remise_fermee)]
    pub fn vue_io_exacte(_: u64, _: usize) -> bool {
        panic!("BAR")
    }
}
mod hardware {
    pub mod block {
        pub mod io {
            use std::{cell::RefCell, collections::BTreeSet};
            #[derive(Default)]
            struct Ram {
                pages: Vec<[u64; 512]>,
                alloues: BTreeSet<u64>,
                proteges: usize,
                limite: Option<usize>,
                rendus: usize,
                unite: Option<UniteTest>,
            }
            thread_local! {static RAM:RefCell<Ram>=RefCell::new(Ram::default());}
            // Seulement pour la transition OEM. Interdire toute autre écriture
            // sur les pages de service, les voisins et les vues PCI.
            struct UniteTest {
                pages: [usize; 6],
                panne: Panne,
                depots: Vec<(usize, usize, u64)>,
            }
            #[derive(Clone, Copy, PartialEq, Eq, Debug)]
            pub enum Panne {
                Aucune,
                Attente(u32),
                Relire(u32),
                Fermeture(u32),
            }
            pub fn simuler(pages: [Region; 6], panne: Panne) {
                RAM.with_borrow_mut(|r| {
                    assert!(r.unite.is_none());
                    r.unite = Some(UniteTest {
                        pages: pages.map(|v| v.0),
                        panne,
                        depots: Vec::new(),
                    });
                })
            }
            pub fn depots() -> Vec<(usize, usize, u64)> {
                RAM.with_borrow(|r| r.unite.as_ref().unwrap().depots.clone())
            }
            impl Ram {
                fn service(&mut self, p: usize, i: usize, v: u64) -> bool {
                    let u = self.unite.as_mut().expect("écriture publiée ou voisine");
                    let [ctx, ir, qi, statut, reg, _racine] = u.pages;
                    let role = u.pages.iter().position(|&x| x == p).expect("voisin ou PCI");
                    assert!(matches!(
                        (role, i),
                        (0, 128 | 136) | (1, 96 | 104) | (2, 0..=200) | (3, 0) | (4, 136)
                    ));
                    u.depots.push((role, i, v));
                    self.pages[p][i / 8] = v;
                    if p != reg {
                        return false;
                    }
                    // File du SID 8, DID 1, index 6. Le double ne complète
                    // que les commandes exactes suivies d'un WAIT frais.
                    let q = &self.pages[qi];
                    let seq: u32 = match (self.pages[reg][16], v) {
                        (0, 48) => {
                            assert_eq!(&q[..4], &[(8 << 32) | 0x31, 0, (1 << 16) | 0xe2, 0]);
                            1
                        }
                        (48, 80) => {
                            assert_eq!(&q[6..8], &[(6 << 32) | 0x14, 0]);
                            2
                        }
                        // Retrait : IRTE nulle avant IEC, contexte encore
                        // présent pour le premier drainage, nul au suivant.
                        (80, 112) => {
                            assert_eq!(&q[10..12], &[(6 << 32) | 0x14, 0]);
                            assert_eq!(&self.pages[ir][12..14], &[0, 0]);
                            assert_eq!(self.pages[ctx][16] & 1, 1);
                            3
                        }
                        (112, 160) | (160, 208) => {
                            let j = if v == 160 { 14 } else { 20 };
                            assert_eq!(&self.pages[ir][12..14], &[0, 0]);
                            assert_eq!(self.pages[ctx][16] & 1, u64::from(v == 160));
                            assert_eq!(
                                &q[j..j + 4],
                                &[(8 << 32) | (1 << 16) | 0x31, 0, (1 << 16) | 0xe2, 0]
                            );
                            if v == 160 { 4 } else { 5 }
                        }
                        _ => panic!("progression QI"),
                    };
                    let j = v as usize / 8;
                    assert_eq!(q[j - 2], (u64::from(seq) << 32) | 0x65);
                    assert_eq!(q[j - 1], (statut as u64 + 1) * 4096);
                    assert_eq!(self.pages[statut][0], 0);
                    if u.panne != Panne::Attente(seq) {
                        self.pages[reg][16] = v;
                        self.pages[statut][0] = u64::from(seq);
                    }
                    if u.panne == Panne::Relire(seq) {
                        let (page, mot) = if matches!(seq, 2 | 3) {
                            (ir, 13)
                        } else {
                            (ctx, 17)
                        };
                        self.pages[page][mot] ^= 1;
                    }
                    u.panne == Panne::Fermeture(seq)
                }
            }
            pub fn initialiser() {
                RAM.with_borrow_mut(|r| *r = Ram::default());
            }
            pub fn figer() {
                RAM.with_borrow_mut(|r| r.proteges = r.pages.len());
            }
            pub fn panne(n: Option<usize>) {
                RAM.with_borrow_mut(|r| r.limite = n);
            }
            pub fn bilan() -> (usize, usize) {
                RAM.with_borrow(|r| (r.alloues.len(), r.rendus))
            }
            pub fn rendre(pa: u64) {
                RAM.with_borrow_mut(|r| {
                    assert!(
                        pa > (r.proteges as u64) * 4096 && r.alloues.remove(&pa),
                        "rendu interdit"
                    );
                    r.rendus += 1;
                })
            }
            #[repr(align(4096))]
            pub struct RegionRam(pub std::cell::UnsafeCell<[u32; 32768]>);
            impl RegionRam {
                pub fn adresse(&self) -> usize {
                    self.0.get().cast::<u32>() as usize
                }
                pub fn lire(&self, o: usize) -> u32 {
                    assert!(o % 4 == 0 && o < 131072);
                    unsafe { self.0.get().cast::<u32>().add(o / 4).read_volatile() }
                }
                pub fn poser(&self, o: usize, v: u32) {
                    assert!(o % 4 == 0 && o < 131072);
                    unsafe { self.0.get().cast::<u32>().add(o / 4).write_volatile(v) }
                }
            }
            // RAM du banc de réservation. Les zones restent possédées par
            // le fil d'essai jusqu'au retour du courtier, y compris au refus.
            struct Vues {
                cfg: Region,
                ecam: Box<RegionRam>,
                bar: Box<RegionRam>,
                pages: Vec<(usize, Region)>,
                controles: usize,
            }
            thread_local! {
                static VUES: RefCell<Option<Vues>> = const { RefCell::new(None) };
            }
            pub fn preter<const N: usize>(
                cfg: Region,
                ecam: Box<RegionRam>,
                bar: Box<RegionRam>,
                offsets: [usize; N],
            ) -> [(usize, Region); N] {
                let pages = offsets.map(|o| (o, Region::neuve()));
                VUES.with_borrow_mut(|v| {
                    assert!(v.is_none());
                    *v = Some(Vues {
                        cfg,
                        ecam,
                        bar,
                        pages: pages.to_vec(),
                        controles: 0,
                    });
                });
                pages
            }
            pub fn reprendre() -> (usize, Box<RegionRam>) {
                let v = VUES.take().unwrap();
                (v.controles, v.bar)
            }
            pub fn feuille(pa: u64, va: usize) -> bool {
                VUES.with_borrow_mut(|v| {
                    let v = v.as_mut().expect("BAR non prêté");
                    v.controles += 1;
                    v.pages
                        .iter()
                        .any(|&(o, _)| pa == 0x80000000 + o as u64 && va == v.bar.adresse() + o)
                })
            }
            #[derive(Clone, Copy)]
            pub struct Region(usize);
            impl Region {
                pub fn neuve() -> Self {
                    RAM.with_borrow_mut(|r| {
                        r.pages.push([0; 512]);
                        Self(r.pages.len() - 1)
                    })
                }
                pub fn map(_: u64, _: usize, _: usize) -> Result<Self, ()> {
                    panic!("publication MMIO")
                }
                fn pret(self) -> Option<usize> {
                    VUES.with_borrow(|v| {
                        let v = v.as_ref()?;
                        if self.0 == v.cfg.0 {
                            return Some(v.ecam.adresse());
                        }
                        let (o, _) = v.pages.iter().find(|(_, r)| r.0 == self.0)?;
                        Some(v.bar.adresse() + o)
                    })
                }
                pub fn sub(self, o: usize, n: usize) -> Result<Self, ()> {
                    assert!(o == 0 && n == 4096 && self.pret().is_some(), "sous-vue BAR");
                    Ok(self)
                }
                pub fn base(self) -> usize {
                    self.pret().unwrap_or_else(|| (self.0 + 1) * 4096)
                }
                pub fn r64(self, i: usize) -> u64 {
                    assert_eq!(i % 8, 0);
                    if let Some(mot) = VUES.with_borrow(|v| {
                        let cfg = &v.as_ref().filter(|v| v.cfg.0 == self.0)?.ecam;
                        assert!(i < 4096);
                        Some(u64::from(cfg.lire(i)) | u64::from(cfg.lire(i + 4)) << 32)
                    }) {
                        return mot;
                    }
                    RAM.with_borrow(|r| r.pages[self.0][i / 8])
                }
                fn lire(self, i: usize) -> u64 {
                    self.r64(i & !7) >> ((i % 8) * 8)
                }
                pub fn r32(self, i: usize) -> u32 {
                    self.lire(i) as u32
                }
                pub fn r16(self, i: usize) -> u16 {
                    self.lire(i) as u16
                }
                pub fn r8(self, i: usize) -> u8 {
                    self.lire(i) as u8
                }
                pub fn w64(self, i: usize, v: u64) {
                    assert_eq!(i % 8, 0);
                    let fermer = RAM.with_borrow_mut(|r| {
                        if self.0 < r.proteges {
                            return r.service(self.0, i, v);
                        }
                        r.pages[self.0][i / 8] = v;
                        false
                    });
                    if fermer {
                        crate::sched::process::ipc::fermeture();
                    }
                }
                pub fn bytes(self, off: usize, out: &mut [u8]) {
                    assert!(off.checked_add(out.len()).is_some_and(|end| end <= 4096));
                    for (i, v) in out.iter_mut().enumerate() { *v = self.r8(off + i); }
                }
                pub fn put(self, off: usize, input: &[u8]) {
                    assert!(off.checked_add(input.len()).is_some_and(|end| end <= 4096));
                    RAM.with_borrow_mut(|r| {
                        assert!(self.0 >= r.proteges);
                        for (i, &v) in input.iter().enumerate() {
                            let j = off + i;
                            let mot = &mut r.pages[self.0][j / 8];
                            let shift = (j % 8) * 8;
                            *mot = (*mot & !(255u64 << shift)) | (u64::from(v) << shift);
                        }
                    })
                }
                pub fn w32(self, i: usize, v: u32) {
                    assert_eq!(i % 4, 0);
                    let n = (i % 8) * 8;
                    self.w64(
                        i & !7,
                        (self.r64(i & !7) & !(0xffff_ffffu64 << n)) | (u64::from(v) << n),
                    );
                }
            }
            #[derive(Clone, Copy)]
            pub struct Frame {
                pub pa: u64,
                pub mem: Region,
            }
            pub const EMPTY: Frame = Frame {
                pa: 0,
                mem: Region(usize::MAX),
            };
            impl Frame {
                pub fn allocate() -> Result<Self, ()> {
                    RAM.with_borrow_mut(|r| {
                        if let Some(n) = &mut r.limite {
                            *n = n.checked_sub(1).ok_or(())?;
                        }
                        Ok::<_, ()>(())
                    })?;
                    let mem = Region::neuve();
                    let pa = mem.base() as u64;
                    RAM.with_borrow_mut(|r| assert!(r.alloues.insert(pa)));
                    Ok(Self { pa, mem })
                }
            }
            pub fn barrier() {
                std::sync::atomic::fence(std::sync::atomic::Ordering::SeqCst)
            }
            pub fn wait(mut pret: impl FnMut() -> bool) -> Result<(), ()> {
                RAM.with_borrow(|r| assert!(r.unite.is_some(), "attente matérielle"));
                pret().then_some(()).ok_or(())
            }
        }
    }
    pub mod physical_dma {
        // TYPES
        // MODULES
    }
}
