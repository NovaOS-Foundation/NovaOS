// SPDX-License-Identifier: MIT
//! Voisin jetable Q35, initialisé séparément avant le prêt. Aucun accès Live.
//! Un seul contrôleur direct choisi à la construction. Secteurs fictifs en lecture.
use super::*;
use r_efi::protocols::pci_io;
const NV: bool = cfg!(feature = "nvme");
const S: u64 = T + 65536;
const SID: u32 = 48;
const DATA: u64 = S + 7 * 4096;
const MSG: u32 = 0xfee00078;
static MM: AtomicUsize = AtomicUsize::new(0);
static NB: AtomicU32 = AtomicU32::new(0);
static CAUSE: AtomicU32 = AtomicU32::new(0);
fn base() -> u64 {
    MM.load(SeqCst) as u64
}
unsafe fn get(o: u64) -> u32 {
    rd(base() + o)
}
unsafe fn set(o: u64, x: u32) {
    wr(base() + o, x)
}
unsafe fn cfg(o: u32, x: u32) {
    pci(SID, o);
    core::arch::asm!("out dx,eax",in("dx")0xcfcu16,in("eax")x)
}
unsafe fn cap(id: u32) -> u32 {
    let mut c = lire(SID, 0x34) & 255;
    for _ in 0..48 {
        assert!(c >= 64 && c <= 240 && c % 4 == 0);
        let x = lire(SID, c);
        if x & 255 == id {
            return c;
        }
        c = (x >> 8) & 255;
    }
    panic!("capacité absente")
}
unsafe fn commande_pci(x: u32) {
    cfg(4, x);
    assert_eq!(lire(SID, 4) & 65535, x)
}
unsafe fn fonction(bs: &BootServices) -> Handle {
    let mut h = null_mut();
    let mut n = 0;
    ok((bs.locate_handle_buffer)(
        BY_PROTOCOL,
        &mut pci_io::PROTOCOL_GUID.clone(),
        null_mut(),
        &mut n,
        &mut h,
    ))
    .unwrap();
    assert!(!h.is_null() && (1..=16).contains(&n));
    let mut unique = None;
    for &p in core::slice::from_raw_parts(h, n) {
        let io = protocol(bs, Some(p), pci_io::PROTOCOL_GUID)
            .unwrap()
            .cast::<pci_io::Protocol>();
        let (mut s, mut b, mut d, mut f) = (0, 0, 0, 0);
        ok(((*io).get_location)(io, &mut s, &mut b, &mut d, &mut f)).unwrap();
        if (s, b, d, f) == (0, 0, 6, 0) {
            assert!(unique.replace(p).is_none())
        }
    }
    ok((bs.free_pool)(h.cast())).unwrap();
    unique.unwrap()
}
unsafe fn arret() {
    if NV {
        set(0x14, 0);
        patienter(|| get(0x1c) & 1 == 0);
        assert_eq!(get(0x1c) & 2, 0);
    } else {
        assert_eq!(get(0xc) & 63, 63);
        set(4, 1 << 31);
        for i in 0..6 {
            let p = 0x100 + i * 128;
            assert_eq!(get(p + 0x34) | get(p + 0x38), 0);
            set(p + 20, 0);
            set(p + 24, get(p + 24) & !1);
            patienter(|| get(p + 24) & 0x8001 == 0);
            set(p + 24, get(p + 24) & !16);
            patienter(|| get(p + 24) & 0xc011 == 0);
            set(p + 16, u32::MAX);
            set(8, 1 << i);
        }
    }
}
// Amorçage dédié, en dehors de l'intervalle qualifié. Jamais de reprise
// d'un disque système. Le support Limine indépendant reste en RAM.
pub unsafe fn preparer(bs: &BootServices) {
    let id = lire(SID, 0);
    let classe = lire(SID, 8) >> 8;
    let bar = lire(SID, if NV { 16 } else { 36 });
    log!("DISQUE PCI {id:x} {classe:x} {bar:x} {:x}", lire(SID, 4));
    assert_eq!(id, if NV { 0x00101b36 } else { 0x29228086 });
    assert_eq!(classe, if NV { 0x010802 } else { 0x010601 });
    let haut = if NV { lire(SID, 20) } else { 0 };
    let addr = (u64::from(haut) << 32) | u64::from(bar & !15);
    log!("DISQUE BAR {addr:x}");
    // Fenêtres propres au Q35 fermé. Ne jamais tronquer le BAR 64 bits.
    if NV {
        assert_eq!(bar & 15, 4);
        assert!(addr % 16384 == 0 && (0xc000000000..0xd000000000).contains(&addr));
    } else {
        assert_eq!(bar & 4095, 0);
        assert!((0x80000000..0xfec00000).contains(&addr));
    }
    MM.store(addr as usize, SeqCst);
    let h = fonction(bs);
    let g = pci_io::PROTOCOL_GUID;
    let avant = ouvertures(bs, h, 20, g).unwrap();
    // Le banc fermé ne reprend aucun contrôleur déjà géré. Les seules
    // ouvertures tolérées ici sont les consultations BY_HANDLE_PROTOCOL.
    assert!(!avant.is_empty() && avant.iter().all(|x| x.2 == 1 && x.1 == 0 && x.3 > 0));
    commande_pci(0x402);
    log!(
        "DISQUE INITIAL {:x} {:x}",
        get(if NV { 0x14 } else { 4 }),
        get(if NV { 0x1c } else { 0x118 })
    );
    // Ne jamais arrêter une queue trouvée en activité pour rendre le profil admissible.
    if NV {
        assert_eq!(get(0x14) | get(0x1c), 0);
        assert_eq!(lire(SID, cap(17)) & 0x80000000, 0);
    } else {
        assert_eq!(get(4), 1 << 31);
        assert_eq!(get(12), 63);
        assert_eq!(lire(SID, cap(5)) & 0x10000, 0);
        for i in 0..6 {
            let p = 256 + i * 128;
            assert_eq!(get(p + 24) & 0xc011, 0);
            assert_eq!(get(p + 20) | get(p + 52) | get(p + 56), 0);
        }
    }
    assert_eq!(ouvertures(bs, h, 21, g).unwrap(), avant);
    assert_eq!(lire(SID, if NV { 16 } else { 36 }), bar);
    if NV {
        assert_eq!(lire(SID, 20), haut)
    }
    rappel(bs, 2, Some(interruption));
    log!("DISQUE PREPARE {}", NV as u8);
}
pub unsafe fn reserver_pages(bs: &BootServices) {
    reserver(bs, S, 8)
}
pub unsafe fn installer() {
    let droits = if NV { [1, 2, 1, 2, 2] } else { [3, 2, 1, 0, 2] };
    w(S, S + 4096 + 3);
    w(S + 4096, S + 8192 + 3);
    for (j, d) in droits.into_iter().enumerate() {
        if d != 0 {
            w(S + 8192 + 8 * (j as u64 + 1), S + 4096 * (3 + j as u64) + d)
        }
    }
    w(T + 4096 + 16 * 48 + 8, 769);
    w(T + 4096 + 16 * 48, S + 1);
    w(IR + 56, 0x40030);
    w(IR + 48, 0xe30001);
    publier(S, 8 * 4096);
}
unsafe extern "efiapi" fn interruption(v: usize, _: *mut core::ffi::c_void) {
    let cause = if NV {
        1
    } else {
        let is = get(8);
        let port = get(0x110);
        set(0x110, port);
        set(8, is);
        if is != 1 || port & 1 == 0 || port & 0xfd800000 != 0 {
            u32::MAX
        } else {
            port
        }
    };
    CAUSE.store(if v == 227 { cause } else { u32::MAX }, SeqCst);
    NB.fetch_add(1, SeqCst);
    wr(0xfee000b0, 0)
}
unsafe fn attendre_irq(avant: u32) {
    patienter(|| NB.load(SeqCst) != avant);
    assert_eq!(NB.load(SeqCst), avant + 1);
    assert!(!matches!(CAUSE.load(SeqCst), 0 | u32::MAX));
}
unsafe fn nv_cmd(admin: bool, idx: u32, op: u32, ns: u32, prp: u64, a: u32, b: u32) {
    // Huit entrées, une commande à la fois, sans tour complet.
    assert!(idx < 7);
    let q = if admin { 0 } else { 1 };
    let sq = S + 12288 + 8192 * q;
    let cq = sq + 4096;
    let i = idx as u64;
    let p = sq + 64 * i;
    let c = cq + 16 * i;
    let cid = idx + 1;
    wr(p, op | (cid << 16));
    wr(p + 4, ns);
    w(p + 24, prp);
    wr(p + 40, a);
    wr(p + 44, b);
    let avant = NB.load(SeqCst);
    publier(sq, 8192);
    set(0x1000 + 8 * q, cid);
    attendre_irq(avant);
    publier(cq, 4096);
    assert_eq!(rd(c + 12), cid | 65536);
    core::sync::atomic::fence(SeqCst);
    assert_eq!(rd(c + 8), cid | (q as u32) << 16);
    set(0x1004 + 8 * q, cid);
    log!("DISQUE CQ {q} {cid} {}", avant + 1);
}
unsafe fn msix() -> u64 {
    let c = cap(17);
    let t = lire(SID, c + 4);
    assert_eq!(t & 7, 0);
    assert!(t >= 0x2000 && t <= 0x4000 - 32);
    base() + t as u64
}
pub unsafe fn ouvrir() {
    if NV {
        let c = cap(17);
        let table = msix();
        let k = lire(SID, c);
        assert_eq!((k >> 16) & 2047, 1);
        cfg(c, k | 0xc0000000);
        wr(table + 28, 1);
        wr(table + 12, 1);
        wr(table, MSG);
        wr(table + 4, 0);
        wr(table + 8, 0);
        wr(table + 12, 0);
        cfg(c, (k | 0x80000000) & !0x40000000);
        assert_eq!(get(0x14) & 1, 0);
        assert!(get(0) & 65535 >= 7 && get(4) & 15 == 0);
        set(0x24, 0x70007);
        w(base() + 0x28, 0x1000);
        w(base() + 0x30, 0x2000);
        commande_pci(0x406);
        set(0x14, 0x460001);
        patienter(|| get(0x1c) & 3 == 1);
        nv_cmd(true, 0, 5, 0, 0x4000, 0x70001, 3);
        nv_cmd(true, 1, 1, 0, 0x3000, 0x70001, 0x10001);
    } else {
        let c = cap(5);
        let k = lire(SID, c);
        assert_ne!(k & 0x800000, 0);
        cfg(c, k & !0x10000);
        cfg(c + 4, MSG);
        cfg(c + 8, 0);
        cfg(c + 12, 0);
        cfg(c, k | 0x10000);
        assert_eq!(get(0x128) & 15, 3);
        set(0x100, 0x1000);
        set(0x104, 0);
        set(0x108, 0x2000);
        set(0x10c, 0);
        commande_pci(0x406);
        set(0x118, 0x16);
        patienter(|| get(0x118) & 0x4000 != 0);
        set(0x110, u32::MAX);
        set(8, 1);
        set(0x114, 1);
        set(4, 0x80000002);
        set(0x118, 0x17);
        patienter(|| get(0x118) & 0xc011 == 0xc011);
    }
    log!("DISQUE OUVERT {}", NB.load(SeqCst));
}
pub unsafe fn lire_temoin(n: u32) {
    let lba = 8 + n;
    assert_eq!(lire(SID, 4) & 0x80407, 0x406);
    assert_eq!((r(IR + 48), r(IR + 56)), (0xe30001, 0x40030));
    for j in 0..512 {
        ptr::write_volatile((DATA + j) as *mut u8, 0)
    }
    publier(DATA, 4096);
    let avant = NB.load(SeqCst);
    assert_eq!(avant, n + if NV { 2 } else { 0 });
    if NV {
        let m = msix();
        assert_eq!(lire(SID, cap(17)) & 0xc0000000, 0x80000000);
        assert_eq!(rd(m + 28) & 1, 1);
        assert_eq!((r(m), r(m + 8)), (MSG as u64, 0));
        nv_cmd(false, n, 2, 1, 0x5000, lba, 0);
    } else {
        let c = cap(5);
        assert_eq!(
            (
                lire(SID, c + 4),
                lire(SID, c + 8),
                lire(SID, c + 12) & 65535
            ),
            (MSG, 0, 0)
        );
        assert_ne!(lire(SID, c) & 0x10000, 0);
        assert_eq!(get(0x138) | get(0x134), 0);
        let h = S + 12288;
        let t = S + 20480;
        wr(h, 0x10005);
        wr(h + 4, 0);
        w(h + 8, 0x3000);
        wr(t, 0x00258027);
        wr(t + 4, 0x40000000 | lba);
        wr(t + 12, 1);
        w(t + 128, 0x5000);
        wr(t + 140, 511);
        publier(h, 12288);
        set(0x138, 1);
        attendre_irq(avant);
        publier(h, 8192);
        assert_eq!(get(0x138) | get(0x134) | get(0x130), 0);
        assert_eq!(get(0x120) & 0x89, 0);
        assert_eq!(rd(h + 4), 512);
        assert_eq!(ptr::read_volatile((h + 4096 + 64) as *const u8), 0x34);
    }
    publier(DATA, 4096);
    for j in 0..512 {
        assert_eq!(
            ptr::read_volatile((DATA + j) as *const u8),
            (lba as u64 * 19 + j * 7) as u8
        )
    }
    assert_eq!(NB.load(SeqCst), avant + 1);
    log!("DISQUE LU {n} {lba} {} {}", avant + 1, CAUSE.load(SeqCst));
}
pub unsafe fn fermer(bs: &BootServices) {
    arret();
    commande_pci(0x402);
    let c = cap(if NV { 17 } else { 5 });
    cfg(c, lire(SID, c) & if NV { !0x80000000 } else { !0x10000 });
    assert_eq!(lire(SID, c) & if NV { 0x80000000 } else { 0x10000 }, 0);
    assert_eq!(NB.load(SeqCst), if NV { 7 } else { 5 });
    rappel(bs, 2, None);
    log!("DISQUE PARQUE {}", NB.load(SeqCst));
}
