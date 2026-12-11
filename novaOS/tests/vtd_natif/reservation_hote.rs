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
            }
            thread_local! {static RAM:RefCell<Ram>=RefCell::new(Ram::default());}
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
                pub fn sub(self, _: usize, _: usize) -> Result<Self, ()> {
                    panic!("sous-vue BAR")
                }
                pub fn base(self) -> usize {
                    (self.0 + 1) * 4096
                }
                pub fn r64(self, i: usize) -> u64 {
                    assert_eq!(i % 8, 0);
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
                    RAM.with_borrow_mut(|r| {
                        assert!(self.0 >= r.proteges, "écriture publiée ou voisine");
                        r.pages[self.0][i / 8] = v;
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
            pub fn wait(_: impl FnMut() -> bool) -> Result<(), ()> {
                panic!("attente matérielle")
            }
        }
    }
    pub mod physical_dma {
        // TYPES
        // MODULES
    }
}
