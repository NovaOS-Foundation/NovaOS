//! dlmalloc gère les blocs privés. Le noyau attribue et retire seulement des pages entières.
use crate::runtime::{HEAP_RESIZE, OK, call};
use core::alloc::{GlobalAlloc, Layout};
use core::ptr::null_mut;
use dlmalloc::{Allocator, Dlmalloc};
use spin::Mutex;

use core::sync::atomic::{AtomicUsize,Ordering};
static LIVE:AtomicUsize=AtomicUsize::new(0);
static BLOCKS:AtomicUsize=AtomicUsize::new(0);
static GROW:AtomicUsize=AtomicUsize::new(0);
static SHRINK:AtomicUsize=AtomicUsize::new(0);
static CALLS:AtomicUsize=AtomicUsize::new(0);
static LAST_START:AtomicUsize=AtomicUsize::new(0);
static LAST_END:AtomicUsize=AtomicUsize::new(0);
static REUSE_CALLS:AtomicUsize=AtomicUsize::new(0);
static REUSE_BYTES:AtomicUsize=AtomicUsize::new(0);
static LAST_LIVE:AtomicUsize=AtomicUsize::new(0);
pub(crate) fn memory_reuse()->[usize;3] {[REUSE_CALLS.load(Ordering::Relaxed),REUSE_BYTES.load(Ordering::Relaxed),LAST_LIVE.load(Ordering::Relaxed)]}
pub(crate) fn memory_snapshot()->[usize;5] {
    [LIVE.load(Ordering::Relaxed),BLOCKS.load(Ordering::Relaxed),GROW.load(Ordering::Relaxed),SHRINK.load(Ordering::Relaxed),CALLS.load(Ordering::Relaxed)]
}
struct Pages;
fn resize(old: usize, new: usize) -> bool {
    let ok=call(HEAP_RESIZE,old as u64,new as u64,0).status==OK;
    if ok {if new>old {GROW.fetch_add((new-old)/4096,Ordering::Relaxed);LAST_START.store(old,Ordering::Relaxed);LAST_END.store(new,Ordering::Relaxed);REUSE_CALLS.store(0,Ordering::Relaxed);REUSE_BYTES.store(0,Ordering::Relaxed);LAST_LIVE.store(0,Ordering::Relaxed);} else {SHRINK.fetch_add((old-new)/4096,Ordering::Relaxed);}}
    ok
}
// Sûreté : le noyau valide la borne courante du processus et garantit des pages privées zéro.
unsafe impl Allocator for Pages {
    fn alloc(&self, size: usize) -> (*mut u8, usize, u32) {
        let r = call(HEAP_RESIZE, 0, 0, 0);
        let base = r.value as usize;
        if r.status == OK
            && let Some(n) = size.checked_next_multiple_of(4096)
            && let Some(end) = base.checked_add(n)
            && resize(base, end)
        {
            // Profil de panne du lanceur : les pages sont attribuées et malloc est encore actif.
            crate::allocation_probe();
            return (base as *mut u8, n, 0);
        }
        (null_mut(), 0, 0)
    }
    fn remap(&self, _: *mut u8, _: usize, _: usize, _: bool) -> *mut u8 {
        null_mut()
    }
    fn free_part(&self, p: *mut u8, old: usize, new: usize) -> bool {
        let base = p as usize;
        new < old
            && base
                .checked_add(old)
                .is_some_and(|end| resize(end, base + new))
    }
    fn free(&self, p: *mut u8, size: usize) -> bool {
        self.free_part(p, size, 0)
    }
    fn can_release_part(&self, _: u32) -> bool {
        true
    }
    fn allocates_zeros(&self) -> bool {
        true
    }
    fn page_size(&self) -> usize {
        4096
    }
}
struct Heap(Mutex<Dlmalloc<Pages>>);
#[global_allocator]
static HEAP: Heap = Heap(Mutex::new(Dlmalloc::new_with_allocator(Pages)));
// Sûreté : un verrou par image protège les métadonnées. Le backend ne réentre pas dans alloc.
unsafe impl GlobalAlloc for Heap {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        // Sûreté : taille et alignement proviennent d'un Layout valide.
        let p=unsafe { self.0.lock().malloc(l.size(), l.align()) };
        if !p.is_null() {LIVE.fetch_add(l.size(),Ordering::Relaxed);BLOCKS.fetch_add(1,Ordering::Relaxed);CALLS.fetch_add(1,Ordering::Relaxed);let low=(p as usize).max(LAST_START.load(Ordering::Relaxed));let high=(p as usize).saturating_add(l.size()).min(LAST_END.load(Ordering::Relaxed));if high>low {REUSE_CALLS.fetch_add(1,Ordering::Relaxed);REUSE_BYTES.fetch_add(high-low,Ordering::Relaxed);LAST_LIVE.fetch_add(high-low,Ordering::Relaxed);}}
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        // Sûreté : GlobalAlloc exige le bloc vivant et son Layout d'origine.
        unsafe { self.0.lock().free(p, l.size(), l.align()) };
        LIVE.fetch_sub(l.size(),Ordering::Relaxed);BLOCKS.fetch_sub(1,Ordering::Relaxed);let low=(p as usize).max(LAST_START.load(Ordering::Relaxed));let high=(p as usize).saturating_add(l.size()).min(LAST_END.load(Ordering::Relaxed));if high>low {LAST_LIVE.fetch_sub(high-low,Ordering::Relaxed);}
    }
}
