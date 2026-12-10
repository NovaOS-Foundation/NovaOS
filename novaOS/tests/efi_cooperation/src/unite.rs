// SPDX-License-Identifier: MIT
//! Producteur réservé au Q35 TCG fermé de garde.py, sans pilote physique.
//! Deux EDU directs, deux DID, même IOVA, une page chacun. Aucun recyclage.
//! Le démarrage de cette VM et le modèle EDU sans DMA spontané sont des prérequis.
//! La configuration initiale d'une machine inconnue ne peut être adoptée ici.
use super::*;
use core::sync::atomic::{fence, AtomicU32};
#[cfg(feature = "voisin")]
#[path = "stockage.rs"]
mod stockage;
const V: u64 = 0xfed90000;
const T: u64 = BASE + 0x20000;
const IR: u64 = T + 8 * 4096;
const Q: u64 = T + 9 * 4096;
const W: u64 = T + 10 * 4096;
const G: u32 = 0x87000000;
const RID: [u32; 2] = [0x20, 0x28];
static IRQ: [AtomicU32; 2] = [AtomicU32::new(0), AtomicU32::new(0)];
static BAR: [AtomicUsize; 2] = [AtomicUsize::new(0), AtomicUsize::new(0)];
unsafe fn rd(a: u64) -> u32 {
    ptr::read_volatile(a as *const u32)
}
unsafe fn wr(a: u64, x: u32) {
    ptr::write_volatile(a as *mut u32, x)
}
unsafe fn r(a: u64) -> u64 {
    ptr::read_volatile(a as *const u64)
}
unsafe fn w(a: u64, x: u64) {
    ptr::write_volatile(a as *mut u64, x)
}
unsafe fn pci(s: u32, o: u32) {
    assert!(o < 256 && o % 4 == 0);
    core::arch::asm!("out dx,eax",in("dx")0xcf8u16,in("eax")0x80000000u32|(s<<8)|o)
}
unsafe fn lire(s: u32, o: u32) -> u32 {
    pci(s, o);
    let v;
    core::arch::asm!("in eax,dx",in("dx")0xcfcu16,out("eax")v);
    v
}
unsafe fn poser(i: usize, o: u32, x: u32) {
    pci(RID[i], o);
    core::arch::asm!("out dx,eax",in("dx")0xcfcu16,in("eax")x)
}
fn patienter(mut ok: impl FnMut() -> bool) {
    let t = unsafe { core::arch::x86_64::_rdtsc() };
    while !ok() {
        assert!(
            unsafe { core::arch::x86_64::_rdtsc() }.wrapping_sub(t) < 5_000_000_000,
            "borne dépassée"
        );
        core::hint::spin_loop()
    }
}
// ECAP.C=0 sur le Q35 mesuré. Ne jamais supposer la cohérence des
// structures. Publier les lignes entières alignées, y compris QI et WAIT.
// TCG ne reproduit pas un cache physique non cohérent.
unsafe fn publier(pa: u64, octets: u64) {
    assert_eq!(pa % 64, 0);
    fence(SeqCst);
    for a in (pa..pa.checked_add(octets).unwrap()).step_by(64) {
        core::arch::x86_64::_mm_clflush(a as *const u8)
    }
    core::arch::x86_64::_mm_mfence();
}
unsafe fn commande(cmd: u32, bit: u32) {
    fence(SeqCst);
    wr(V + 0x18, cmd);
    patienter(|| rd(V + 0x1c) & bit == bit);
}
unsafe fn reserver(bs: &BootServices, p: u64, n: usize) {
    let mut a = p;
    assert_eq!(
        (bs.allocate_pages)(ALLOCATE_ADDRESS, ACPI_MEMORY_NVS, n, &mut a),
        Status::SUCCESS
    );
    assert_eq!(a, p);
    ptr::write_bytes(a as *mut u8, 0, n * 4096)
}
// Une file QI neuve non circulée. Chaque barrière possède son propre mot.
// CC puis IOTLB puis IEC puis WAIT avec fence et écriture de statut.
// Le témoin négatif omet volontairement le dernier WAIT, sans jamais
// transformer IQH == IQT en acquittement ni libérer les pages.
unsafe fn invalider(n: u64, sans_attente: bool) {
    assert!((1..=3).contains(&n));
    let off = (n - 1) * 64;
    let dst = W + n * 8;
    let id = (LOT << 8) | n;
    assert_eq!((r(V + 0x80), r(V + 0x88), r(dst)), (off, off, 0));
    let (cc, io, iec) = if n <= 2 {
        (0x11, 0x12, 4)
    } else {
        (0x21 | (1 << 16), 0x22 | (1 << 16), 0x14 | (1u64 << 32))
    };
    let cap = r(V + 8);
    let io = io | (((cap >> 54) & 1) << 6) | (((cap >> 55) & 1) << 7);
    for (j, (lo, hi)) in [(cc, 0), (io, 0), (iec, 0), ((id << 32) | 0x65, dst)]
        .into_iter()
        .enumerate()
    {
        if sans_attente && j == 3 {
            break;
        }
        w(Q + off + j as u64 * 16, lo);
        w(Q + off + j as u64 * 16 + 8, hi)
    }
    let fin = off + if sans_attente { 48 } else { 64 };
    fence(SeqCst);
    publier(T, 11 * 4096);
    w(V + 0x88, fin);
    patienter(|| {
        publier(W, 64);
        r(V + 0x80) == fin && (sans_attente || r(dst) == id)
    });
    fence(SeqCst);
    assert_eq!(r(V + 0x88), fin);
    assert_eq!(rd(V + 0x34), 0);
    assert_eq!(r(dst), if sans_attente { 0 } else { id });
    log!("QI {n} {fin} {}", r(dst));
}
fn table(i: usize) -> u64 {
    T + (2 + 3 * i as u64) * 4096
}
fn cadre(i: usize) -> u64 {
    PAGE + i as u64 * 4096
}
fn route(i: usize) -> u64 {
    IR + 16 * (i as u64 + 1)
}
unsafe fn installer(i: usize) {
    let p = table(i);
    let c = T + 4096 + RID[i] as u64 * 16;
    w(p, (p + 4096) | 3);
    w(p + 4096, (p + 8192) | 3);
    w(p + 8192 + 8, cadre(i) | (1 + 2 * i as u64));
    w(c + 8, ((i as u64 + 1) << 8) | 1);
    w(c, p | 1);
    w(route(i) + 8, 0x40000 | RID[i] as u64);
    w(route(i), ((0xe1 + i as u64) << 16) | 1);
}
unsafe fn etat(n: u32) {
    assert_eq!(rd(V + 0x1c) & 0x87800000, G);
    assert_eq!(rd(V + 0x34), 0);
    assert_eq!((r(V + 0x20), r(V + 0x90), r(V + 0xb8)), (T, Q, IR | 7));
    assert_eq!(r(V + 0x80), r(V + 0x88));
    assert_eq!(r(T), T + 4097);
    for i in 0..2 {
        let admis = i == 1 || n < 4;
        let p = table(i);
        let c = T + 4096 + RID[i] as u64 * 16;
        assert_eq!(r(c), if admis { p | 1 } else { 0 });
        assert_eq!(r(c + 8), if admis { ((i as u64 + 1) << 8) | 1 } else { 0 });
        assert_eq!(
            r(p + 8192 + 8),
            if admis {
                cadre(i) | (1 + 2 * i as u64)
            } else {
                0
            }
        );
        assert_eq!(
            r(route(i)),
            if admis {
                ((0xe1 + i as u64) << 16) | 1
            } else {
                0
            }
        );
        assert_eq!(
            r(route(i) + 8),
            if admis { 0x40000 | RID[i] as u64 } else { 0 }
        );
    }
    log!(
        "UNITE {n} {} {} {} {} {}",
        rd(V + 0x1c),
        r(V + 0x20),
        r(V + 0xb8),
        r(V + 0x80),
        rd(V + 0x34)
    );
}
type Handler = unsafe extern "efiapi" fn(usize, *mut core::ffi::c_void);
unsafe extern "efiapi" fn irq(v: usize, _: *mut core::ffi::c_void) {
    let i = v - 0xe1;
    let bar = BAR[i].load(SeqCst) as u64;
    if rd(bar + 0x24) == 1 {
        wr(bar + 0x64, 1);
        IRQ[i].fetch_add(1, SeqCst);
    } else {
        IRQ[i].store(u32::MAX, SeqCst);
    }
    wr(0xfee000b0, 0);
}
unsafe fn rappel(bs: &BootServices, i: usize, f: Option<Handler>) {
    let id = Guid::from_fields(
        0x26baccb1,
        0x6f42,
        0x11d4,
        0xbc,
        0xe7,
        &[0, 0x80, 0xc7, 0x3c, 0x88, 0x81],
    );
    let cpu = protocol(bs, None, id).unwrap();
    let register: unsafe extern "efiapi" fn(
        *mut core::ffi::c_void,
        usize,
        Option<Handler>,
    ) -> Status = core::mem::transmute(*cpu.cast::<usize>().add(5));
    assert_eq!(register(cpu, 0xe1 + i, f), Status::SUCCESS)
}
unsafe fn msi(i: usize) -> u32 {
    let c = lire(RID[i], 0x34) & 255;
    assert!(c >= 64 && c <= 240);
    assert_eq!(lire(RID[i], c) & 0x00fe00ff, 0x00800005);
    c
}
unsafe fn ouvrir(i: usize) {
    let c = msi(i);
    let ctrl = lire(RID[i], c);
    assert_eq!(ctrl & 0x10000, 0);
    poser(i, 4, 0x402);
    let bar = BAR[i].load(SeqCst) as u64;
    assert_eq!(rd(bar), 0x010000ed);
    assert_eq!(rd(bar + 0x24), 0);
    // MSI remappable avec SHV et sous-index nul. Sans SHV le modèle
    // suit le format IOAPIC et signale un vecteur source incohérent.
    let adresse = 0xfee00018 | ((i as u32 + 1) << 5);
    poser(i, c + 4, adresse);
    poser(i, c + 8, 0);
    poser(i, c + 12, 0);
    poser(i, c, ctrl | 0x10000);
    assert_eq!(lire(RID[i], c), ctrl | 0x10000);
    assert_eq!(lire(RID[i], c + 4), adresse);
    assert_eq!(lire(RID[i], c + 8), 0);
    assert_eq!(lire(RID[i], c + 12) & 65535, 0);
    poser(i, 4, 0x406);
    assert_eq!(lire(RID[i], 4) & 0xffff, 0x406);
}
unsafe fn repos(i: usize) {
    let b = BAR[i].load(SeqCst) as u64;
    assert_eq!(r(b + 0x98) & 1, 0);
    assert_eq!(rd(b + 0x24), 0);
    for a in [0xfee00170, 0xfee00270] {
        assert_eq!(rd(a) & (2 << i), 0)
    }
}
unsafe fn fermer(i: usize) {
    repos(i);
    let c = msi(i);
    poser(i, 4, 0x402);
    poser(i, c, lire(RID[i], c) & !0x10000);
    assert_eq!(lire(RID[i], 4) & 0xffff, 0x402);
    assert_eq!(lire(RID[i], c) & 0x10000, 0);
    repos(i);
}
unsafe fn exercice(i: usize, n: u32) {
    let b = BAR[i].load(SeqCst) as u64;
    let p = cadre(i);
    let marque = if i == 0 {
        r(p)
    } else {
        0x5041495200000000 | n as u64
    };
    if i == 1 {
        w(p, marque);
        w(p + 256, 0)
    }
    repos(i);
    publier(p, 4096);
    for (src, dst, cmd) in [(0x1000, 0x40000, 1), (0x40000, 0x1100, 3)] {
        if i == 0 && cmd == 3 {
            break;
        }
        w(b + 0x80, src);
        w(b + 0x88, dst);
        w(b + 0x90, 8);
        fence(SeqCst);
        w(b + 0x98, cmd);
        patienter(|| r(b + 0x98) & 1 == 0);
        fence(SeqCst);
    }
    publier(p, 4096);
    assert_eq!(r(p + 256), marque);
    let avant = IRQ[i].load(SeqCst);
    assert_eq!(avant, n);
    wr(b + 0x60, 1);
    patienter(|| IRQ[i].load(SeqCst) != avant);
    assert_eq!(IRQ[i].load(SeqCst), n + 1);
    repos(i);
    log!("EDU {i} {n} {marque} {}", n + 1);
}
// Le port privé Q35 ne transporte aucun titre. Le lecteur extérieur suspend le BSP,
// lit les tables et les registres via QMP et rend la main. Le profil
// ne réemploie rien, même après un signal de reprise valide.
unsafe fn borne_externe(n: u8) {
    unsafe fn entree(p: u16) -> u8 {
        let x;
        core::arch::asm!("in al,dx",in("dx")p,out("al")x);
        x
    }
    if n == 0 {
        core::arch::asm!("out dx,al",in("dx")0x5e3u16,in("al")3u8);
        core::arch::asm!("out dx,al",in("dx")0x5e1u16,in("al")0u8);
    }
    log!("BORNE_VTD {n}");
    patienter(|| entree(0x5e5) & 32 != 0);
    core::arch::asm!("out dx,al",in("dx")0x5e0u16,in("al")65+n);
    patienter(|| entree(0x5e5) & 1 != 0);
    assert_eq!(entree(0x5e0), 97 + n);
}
pub unsafe fn debut(bs: &BootServices) {
    assert_eq!(lire(0, 0), 0x29c08086);
    for slot in 0..32 {
        let id = lire(slot * 8, 0);
        if id != u32::MAX {
            log!("PCI {slot} {id:x}");
            assert!(matches!(slot, 0 | 4 | 5 | 31) || (cfg!(feature = "voisin") && slot == 6))
        }
    }
    assert_eq!(rd(0xfee00020), 0);
    #[cfg(feature = "voisin")]
    stockage::preparer(bs);
    for i in 0..2 {
        let s = RID[i];
        assert_eq!(lire(s, 0), 0x11e81234);
        // OVMF peut avoir laissé BME. EDU neuf ne lance rien sans commande.
        // Cette propriété du modèle fermé ne vaut pour aucune carte Live.
        let initial = lire(s, 4) & 0xffff;
        log!("AVANT_GARDE {s} {initial}");
        assert_eq!(lire(s, msi(i)) & 0x10000, 0);
        poser(i, 4, 0x402);
        assert_eq!(lire(s, 4) & 0xffff, 0x402);
        let bar = lire(s, 16);
        assert!(bar >= 0x80000000 && bar & 0xfffff == 0 && bar < 0xfed00000);
        BAR[i].store(bar as usize, SeqCst);
        assert_eq!(rd(bar as u64), 0x010000ed);
        for o in [0x80, 0x88, 0x90, 0x98] {
            assert_eq!(r(bar as u64 + o), 0)
        }
        repos(i);
        rappel(bs, i, Some(irq));
    }
    assert_ne!(BAR[0].load(SeqCst), BAR[1].load(SeqCst));
    log!("CAP {:x} {:x} {:x}", r(V + 8), r(V + 16), rd(V + 0x1c));
    assert_eq!(rd(V + 0x1c), 0);
    assert_eq!(rd(V + 0x34), 0);
    assert_eq!(r(V + 8) & (1 << 9), 1 << 9);
    assert_eq!(r(V + 16), 0xf00f4a);
    assert_eq!(r(V + 8), 0x80d2008c222f0606);
    let cpu = core::arch::x86_64::__cpuid(1);
    assert!(cpu.edx & (1 << 19) != 0 && (cpu.ebx >> 8) & 255 == 8);
    reserver(bs, T, 11);
    w(T, T + 4097);
    publier(T, 11 * 4096);
    w(V + 0x20, T);
    commande(1 << 30, 1 << 30);
    w(V + 0x90, Q);
    commande(1 << 26, 1 << 26);
    w(V + 0xb8, IR | 7);
    commande((1 << 26) | (1 << 24), 1 << 24);
    invalider(1, false);
    commande(G & !(1 << 24), 0x82000000);
    assert_eq!(rd(V + 0x1c) & 0x87800000, G);
    // La page du bail n'est allouée qu'après installation du refus par défaut.
    log!("AVANT_ALLOCATION {}", rd(V + 0x1c));
    borne_externe(0);
    reserver(bs, BASE, 3);
    #[cfg(feature = "voisin")]
    stockage::reserver_pages(bs);
}
pub unsafe fn pret() {
    borne_externe(1);
    installer(0);
    installer(1);
    #[cfg(feature = "voisin")]
    stockage::installer();
    invalider(2, false);
    etat(0);
    borne_externe(2);
    for i in 0..2 {
        ouvrir(i)
    }
    #[cfg(feature = "voisin")]
    stockage::ouvrir();
    log!("PRET {LOT}");
}
pub unsafe fn borne(n: u32) {
    etat(n);
    if n == 0 {
        exercice(0, n);
        fermer(0)
    }
    exercice(1, n);
    #[cfg(feature = "voisin")]
    stockage::lire_temoin(n);
    etat(n);
    borne_externe(3 + n as u8);
}
pub unsafe fn retrait(bs: &BootServices, cas: u32) {
    repos(0);
    let c = T + 4096 + RID[0] as u64 * 16;
    w(c, 0);
    w(c + 8, 0);
    w(table(0) + 8192 + 8, 0);
    w(route(0), 0);
    w(route(0) + 8, 0);
    invalider(3, cas == 15);
    borne(4);
    // Fin de l'observation du voisin, qui garde sa table et sa route.
    fermer(1);
    #[cfg(feature = "voisin")]
    stockage::fermer(bs);
    for i in 0..2 {
        rappel(bs, i, None)
    }
}
pub unsafe fn sortie() {
    etat(5);
    w(W + 32, r(W + 32) + 1);
    borne_externe(8)
}
