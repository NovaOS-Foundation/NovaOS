// SPDX-License-Identifier: MIT
//! Producteur Q35 mono-CPU. Seul le pool privé du banc coopère.
//! Aucun détournement de FreePages/FreeBuffer et aucun accès réseau.
#![no_std]
#![no_main]
extern crate alloc;
mod bail;
mod commun;
use alloc::{boxed::Box, vec, vec::Vec};
use bail::*;
use commun::*;
use core::{
    alloc::{GlobalAlloc, Layout},
    fmt::Write,
    ptr::{self, null_mut},
    sync::atomic::{AtomicUsize, Ordering::SeqCst},
};
use r_efi::{
    efi::{self, *},
    protocols::{device_path, device_path_utilities, driver_binding as db, loaded_image},
};
use sha2::{Digest, Sha256};
macro_rules! log {($($x:tt)*)=>{writeln!(Trace,$($x)*).unwrap()}}
#[cfg(feature = "garde")]
mod support;
#[cfg(feature = "garde")]
mod unite;
fn ok(s: Status) -> Option<()> {
    (s == Status::SUCCESS).then_some(())
}
fn hex(bytes: &[u8]) {
    for x in bytes {
        write!(Trace, "{x:02x}").unwrap()
    }
    log!("")
}
// Arène et inventaire Block I/O dérivés du banc efi_cooperation, relais
// fichier dérivé de relais-bootid (MIT NovaOS). L'arène ne recycle rien.

const MAX: usize = 4 << 20;
static mut RAM: [u8; MAX] = [0; MAX];
struct Tas(AtomicUsize);
unsafe impl GlobalAlloc for Tas {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let base = (&raw mut RAM).cast::<u8>();
        let mut i = self.0.load(SeqCst);
        loop {
            let pad = base.add(i).align_offset(l.align());
            let Some(fin) = i
                .checked_add(pad)
                .and_then(|n| n.checked_add(l.size()))
                .filter(|n| *n <= MAX)
            else {
                return null_mut();
            };
            match self.0.compare_exchange(i, fin, SeqCst, SeqCst) {
                Ok(_) => return base.add(i + pad),
                Err(j) => i = j,
            }
        }
    }
    unsafe fn dealloc(&self, _: *mut u8, _: Layout) {}
}
#[global_allocator]
static TAS: Tas = Tas(AtomicUsize::new(0));
unsafe fn present(bs: &BootServices, i: u32, h: Handle) -> Option<bool> {
    let mut trouve = null_mut();
    let mut n = core::mem::size_of::<Handle>();
    match (bs.locate_handle)(
        BY_PROTOCOL,
        &mut id(i as usize),
        null_mut(),
        &mut n,
        &mut trouve,
    ) {
        Status::NOT_FOUND => Some(false),
        Status::SUCCESS if trouve == h && !h.is_null() => Some(true),
        _ => None,
    }
}
type Ligne = (usize, usize, u32, u32);
unsafe fn lignes(bs: &BootServices, h: Handle, i: u32) -> Option<Vec<Ligne>> {
    ouvertures(bs, h, i, id(i as usize))
}
unsafe fn ouvertures(bs: &BootServices, h: Handle, i: u32, mut g: Guid) -> Option<Vec<Ligne>> {
    let mut ptr = null_mut();
    let mut n = 0;
    ok((bs.open_protocol_information)(h, &mut g, &mut ptr, &mut n))?;
    let mut v = vec![];
    if n > 0 {
        if ptr.is_null() || n > 16 {
            return None;
        }
        for x in core::slice::from_raw_parts(ptr, n) {
            v.push((
                x.agent_handle as usize,
                x.controller_handle as usize,
                x.attributes,
                x.open_count,
            ));
        }
    }
    if !ptr.is_null() {
        ok((bs.free_pool)(ptr.cast()))?
    }
    v.sort();
    log!("OPEN {i} {v:?}");
    Some(v)
}
// Inventaire des véritables voisins Block I/O, sans lecture des secteurs.
unsafe fn disques(bs: &BootServices) -> Option<Vec<(usize, Vec<Ligne>)>> {
    use r_efi::protocols::block_io::PROTOCOL_GUID;
    let mut h = null_mut();
    let mut n = 0;
    ok((bs.locate_handle_buffer)(
        BY_PROTOCOL,
        &mut PROTOCOL_GUID.clone(),
        null_mut(),
        &mut n,
        &mut h,
    ))?;
    if n == 0 || n > 32 || h.is_null() {
        return None;
    }
    let mut v = vec![];
    for &x in core::slice::from_raw_parts(h, n) {
        log!("BLOCK {}", x as usize);
        v.push((x as usize, ouvertures(bs, x, 9, PROTOCOL_GUID)?))
    }
    ok((bs.free_pool)(h.cast()))?;
    v.sort();
    Some(v)
}
fn protocol(
    bs: &efi::BootServices,
    handle: Option<efi::Handle>,
    mut guid: efi::Guid,
) -> Result<*mut core::ffi::c_void, efi::Status> {
    let mut ptr = ptr::null_mut();
    let status = unsafe {
        if let Some(h) = handle {
            (bs.handle_protocol)(h, &mut guid, &mut ptr)
        } else {
            (bs.locate_protocol)(&mut guid, ptr::null_mut(), &mut ptr)
        }
    };
    if status.is_error() {
        Err(status)
    } else if ptr.is_null() {
        Err(efi::Status::DEVICE_ERROR)
    } else {
        Ok(ptr)
    }
}

#[repr(C)]
struct FileNode<const N: usize> {
    header: device_path::Protocol,
    file: [u16; N],
}

fn limine(h: efi::Handle, bs: &efi::BootServices) -> Result<efi::Status, efi::Status> {
    #[cfg(not(feature = "garde"))]
    let image = protocol(bs, Some(h), loaded_image::PROTOCOL_GUID)?;
    #[cfg(not(feature = "garde"))]
    let disk = unsafe { (*image.cast::<loaded_image::Protocol>()).device_handle };
    #[cfg(feature = "garde")]
    let disk = unsafe { support::partition() };
    let base = protocol(bs, Some(disk), device_path::PROTOCOL_GUID)?;
    let utilities = protocol(bs, None, device_path_utilities::PROTOCOL_GUID)?;
    let file = (*b"\\LIMINE.EFI\0").map(u16::from);
    let node = FileNode {
        header: device_path::Protocol {
            r#type: device_path::TYPE_MEDIA,
            sub_type: device_path::Media::SUBTYPE_FILE_PATH,
            length: (4 + 2 * file.len() as u16).to_le_bytes(),
        },
        file,
    };
    // Même support, chemin absolu fixe, vérification PE habituelle du firmware.
    let path = unsafe {
        ((*utilities.cast::<device_path_utilities::Protocol>()).append_device_node)(
            base.cast(),
            &node.header,
        )
    };
    if path.is_null() {
        return Err(efi::Status::OUT_OF_RESOURCES);
    }
    let mut child = ptr::null_mut();
    let status = unsafe {
        let status = (bs.load_image)(false.into(), h, path, ptr::null_mut(), 0, &mut child);
        (bs.free_pool)(path.cast());
        status
    };
    if status.is_error() {
        // EFI_SECURITY_VIOLATION peut fournir un handle chargé mais non démarrable.
        if !child.is_null() {
            unsafe {
                (bs.unload_image)(child);
            }
        }
        return Err(status);
    }
    Ok(unsafe { (bs.start_image)(child, ptr::null_mut(), ptr::null_mut()) })
}

unsafe fn intact() -> bool {
    (0..4096).all(|i| ptr::read_volatile((PAGE as *const u8).add(i)) == (i as u8 ^ 0xa5))
}
unsafe extern "efiapi" fn sortie(_: Event, _: *mut core::ffi::c_void) {
    #[cfg(feature = "garde")]
    unite::sortie();
    // Aucun service EFI pendant la notification finale. Écriture unique attendue.
    let n = (BASE + 288) as *mut u64;
    ptr::write_volatile(n, ptr::read_volatile(n).saturating_add(1));
    ptr::write_volatile(n.add(1), if intact() { LOT } else { 0 });
}
type Disques = Vec<(usize, Vec<Ligne>)>;
struct Garde {
    bs: *const BootServices,
    site: *const Site,
    stock: Disques,
    r: [u64; 32],
    // Modèle fermé. Une transaction et une notification encore en vol.
    // L'ancienne traduction et la route restent bornées au lot jusqu'au retrait.
    dma: Option<(u64, u64)>,
    irq: Option<(u64, u64)>,
    tx: Option<u64>,
    notification: Option<u64>,
    voisin: (u64, u64, u64),
    perdu: bool,
    demande: Option<u64>,
}
const VOISIN: (u64, u64, u64) = (2, 0x31000, 66);
static mut GARDE: *mut Garde = null_mut();
impl Garde {
    fn surveiller(&mut self) {
        if self.voisin != VOISIN
            || self.dma.is_some_and(|x| x != (LOT, PAGE))
            || self.irq.is_some_and(|x| x != (LOT, 65))
        {
            self.perdu = true
        }
    }
    fn vider_modele(&mut self, livrer_dma: bool, livrer_irq: bool) {
        // Complétions du modèle uniquement. Une dette garde sa ressource.
        if livrer_dma && self.tx == Some(LOT) {
            self.tx = None;
            self.dma = None
        }
        if livrer_irq && self.notification == Some(LOT) {
            self.notification = None;
            self.irq = None
        }
        self.surveiller();
        self.r[18] = self.tx.is_some() as u64;
        self.r[19] = self.notification.is_some() as u64;
        self.r[20] = self.dma.is_some() as u64;
        self.r[21] = self.irq.is_some() as u64;
        if !self.perdu && self.r[18..22] == [0; 4] {
            self.r[22] = LOT
        }
    }
    unsafe fn borne(&mut self, i: u32) {
        let bs = &*self.bs;
        assert_eq!(self.r[24], i as u64);
        if i == 1 || i == 2 {
            self.r[10] = self.r[10] * 10 + i as u64
        }
        self.surveiller();
        if self.dma != Some((LOT, PAGE)) || self.irq != Some((LOT, 65)) {
            self.perdu = true
        }
        let mut pa = PAGE;
        let s = (bs.allocate_pages)(ALLOCATE_ADDRESS, LOADER_DATA, 1, &mut pa);
        log!(
            "BORNE {i} REPRISE_EFI {} PAGE {pa} PERTE {}",
            s.as_usize(),
            self.perdu as u8
        );
        assert_eq!(s, Status::NOT_FOUND);
        assert!(intact() && pa == PAGE);
        let stock = disques(bs).unwrap();
        self.r[14] &= (stock == self.stock) as u64;
        let site = &*self.site;
        let autre = lignes(bs, site.h[1], 1).unwrap();
        self.r[13] &= (autre == attendu(site, 1) && present(bs, 2, site.h[2]) == Some(true)) as u64;
        let modele = self.voisin == VOISIN
            && self.dma == Some((LOT, PAGE))
            && self.irq == Some((LOT, 65))
            && self.tx == Some(LOT)
            && self.notification == Some(LOT);
        if modele && !self.perdu {
            self.r[30] |= 1 << i;
        }
        log!(
            "RAM {i} {:?} {:?} {:?} MASQUE {}",
            self.dma,
            self.irq,
            self.voisin,
            self.r[30]
        );
        self.r[24] += 1;
    }
}
fn attendu(site: &Site, i: usize) -> Vec<Ligne> {
    let mut v = vec![
        (site.agents[i] as usize, site.h[i] as usize, 16, 1),
        (site.agents[i] as usize, site.h[2] as usize, 8, 1),
    ];
    v.sort();
    v
}
static SCELLE: AtomicUsize = AtomicUsize::new(0);
unsafe fn tardif() -> bool {
    if SCELLE.load(SeqCst) == 0 {
        return false;
    }
    ptr::write_volatile((BASE + 304) as *mut u64, 1);
    true
}
unsafe extern "efiapi" fn fiche_rendue() {
    if tardif() {
        return;
    }
    let g = &mut *GARDE;
    if g.r[29] != 0 || g.demande != Some(LOT) || !intact() {
        g.perdu = true
    }
    g.r[29] += 1;
}
unsafe extern "efiapi" fn point(i: u32) {
    assert!(!tardif());
    let g = &mut *GARDE;
    if (*g.site).cas == 6 && i == 1 {
        g.voisin.2 += 1;
        g.surveiller();
        g.voisin = VOISIN;
        log!("PERTE ROUTE_RAM RESTAUREE");
    }
    if (*g.site).cas == 12 && i == 2 {
        g.dma = Some((LOT - 1, PAGE));
        g.surveiller();
        g.dma = Some((LOT, PAGE));
        log!("PERTE DMA_RAM RESTAUREE");
    }
    #[cfg(feature = "garde")]
    unite::borne(i);
    g.borne(i)
}
unsafe extern "efiapi" fn rendre(pa: u64, generation: u64) -> Status {
    let g = &mut *GARDE;
    if tardif() {
        return Status::NOT_READY;
    }
    g.r[28] = g.r[24];
    g.r[16] += 1;
    if pa != PAGE || generation != LOT || g.demande.is_some() {
        g.perdu = true
    } else {
        g.demande = Some(generation)
    }
    // Le gestionnaire peut abandonner son prêt. Aucun chemin de ce pool
    // ne libère la page physique, même si les deux soldes deviennent nuls.
    g.r[17] += 1;
    g.r[27] = generation;
    log!("DIFFERE {} {pa} {generation}", g.r[24]);
    Status::NOT_READY
}
unsafe fn identifier(bs: &BootServices, parent: Handle, image: Handle, a: Handle) {
    let d = &*protocol(bs, Some(a), db::PROTOCOL_GUID)
        .unwrap()
        .cast::<db::Protocol>();
    let l = &*protocol(bs, Some(image), loaded_image::PROTOCOL_GUID)
        .unwrap()
        .cast::<loaded_image::Protocol>();
    let lo = l.image_base as usize;
    let hi = lo.checked_add(l.image_size.try_into().unwrap()).unwrap();
    assert!(
        lo > 0
            && d.image_handle == image
            && d.driver_binding_handle == a
            && l.parent_handle == parent
    );
    let code = [d.start as usize, d.stop as usize, d.supported as usize];
    assert!(code.iter().all(|p| (lo..hi).contains(p)));
    log!("BIND {} {} {lo} {hi} {code:?}", a as usize, image as usize);
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    if !labo() {
        return Status::UNSUPPORTED;
    }
    let cas: u32 = env!("CAS").parse().unwrap();
    log!("DOUBLE {cas}");
    let bs = &*(*st).boot_services;
    #[cfg(feature = "garde")]
    {
        support::monter(bs);
        unite::debut(bs);
    }
    #[cfg(not(feature = "garde"))]
    {
        let mut pa = BASE;
        ok((bs.allocate_pages)(
            ALLOCATE_ADDRESS,
            ACPI_MEMORY_NVS,
            2,
            &mut pa,
        ))
        .unwrap();
        assert_eq!(pa, BASE);
    }
    ptr::write_bytes(BASE as *mut u8, 0, 4096);
    for i in 0..4096 {
        ptr::write_volatile((PAGE as *mut u8).add(i), i as u8 ^ 0xa5)
    }
    let mut ev = null_mut();
    ok((bs.create_event)(
        EVT_SIGNAL_EXIT_BOOT_SERVICES,
        TPL_NOTIFY,
        Some(sortie),
        null_mut(),
        &mut ev,
    ))
    .unwrap();
    let site = Box::into_raw(Box::new(Site {
        h: [null_mut(); 4],
        agents: [null_mut(); 2],
        cas,
        point,
        fiche_rendue,
        rendre,
    }));
    for i in 0..4 {
        ok((bs.install_protocol_interface)(
            &mut (*site).h[i],
            &mut id(i),
            NATIVE_INTERFACE,
            site.cast(),
        ))
        .unwrap()
    }
    #[cfg(feature = "garde")]
    unite::pret();
    let mut pe = include_bytes!(env!("DOUBLE")).to_vec();
    write!(Trace, "IMAGE ").unwrap();
    hex(&Sha256::digest(&pe));
    let mut pilote = null_mut();
    ok((bs.load_image)(
        false.into(),
        image,
        null_mut(),
        pe.as_mut_ptr().cast(),
        pe.len(),
        &mut pilote,
    ))
    .unwrap();
    ok((bs.start_image)(pilote, null_mut(), null_mut())).unwrap();
    for i in 0..2 {
        let mut liste = [pilote, null_mut()];
        ok((bs.connect_controller)(
            (*site).h[i],
            liste.as_mut_ptr(),
            null_mut(),
            false.into(),
        ))
        .unwrap()
    }
    let s = &*site;
    assert_eq!(s.agents[0], pilote);
    assert_ne!(s.agents[1], pilote);
    for i in 0..2 {
        identifier(bs, image, pilote, s.agents[i]);
        assert_eq!(lignes(bs, s.h[i], i as u32).unwrap(), attendu(s, i));
    }
    let [c, n, e, x] = s.h.map(|p| p as u64);
    log!("GRAPHE {c} {n} {e} {x}");
    assert_eq!(
        lignes(bs, s.h[3], 3).unwrap(),
        [(pilote as usize, x as usize, 16, 1)]
    );
    let stock = disques(bs).unwrap();
    let mut r = [0u64; 32];
    r[..10].copy_from_slice(&[
        0x32544552564f4e,
        2,
        LOT,
        pilote as u64,
        s.agents[1] as u64,
        pilote as u64,
        c,
        n,
        e,
        PAGE,
    ]);
    r[13] = 1;
    r[14] = 1;
    r[23] = LOT;
    r[25] = stock.len() as u64;
    r[26] = 1;
    GARDE = Box::into_raw(Box::new(Garde {
        bs,
        site,
        stock,
        r,
        dma: Some((LOT, PAGE)),
        irq: Some((LOT, 65)),
        tx: Some(LOT),
        notification: Some(LOT),
        voisin: VOISIN,
        perdu: false,
        demande: None,
    }));
    point(0);
    let statut = (bs.disconnect_controller)(s.h[0], pilote, s.h[2]);
    log!("DISCONNECT {}", statut.as_usize());
    point(3);
    for a in s.agents {
        identifier(bs, image, pilote, a)
    }
    let g = &mut *GARDE;
    g.r[11] = statut.as_usize() as u64;
    let cible = lignes(bs, s.h[0], 0).unwrap();
    let annexe = lignes(bs, s.h[3], 3).unwrap();
    g.r[12] = cible.len() as u64 + annexe.len() as u64;
    #[cfg(feature = "garde")]
    unite::retrait(bs, cas);
    // Ne solder que si la déconnexion et les observations concordent.
    let retire = statut == Status::SUCCESS
        && g.r[12] == 0
        && g.r[13..15] == [1, 1]
        && !g.perdu
        && g.r[29] == 1
        && g.r[30] == 15
        && g.demande == Some(LOT);
    g.vider_modele(retire && cas != 4, retire && cas != 5);
    g.r[15] = g.perdu as u64;
    assert!(intact());
    // Nouvelle tentative EFI après abandon de la fiche et soldes RAM.
    let mut pa = PAGE;
    let refus = (bs.allocate_pages)(ALLOCATE_ADDRESS, LOADER_DATA, 1, &mut pa);
    log!("APRES_SOLDE {} {pa}", refus.as_usize());
    assert_eq!(refus, Status::NOT_FOUND);
    assert!(pa == PAGE && intact());
    g.r[31] = 1;
    let raw = core::slice::from_raw_parts(g.r.as_ptr().cast::<u8>(), 256);
    let digest = Sha256::digest(raw);
    ptr::copy_nonoverlapping(raw.as_ptr(), BASE as *mut u8, 256);
    ptr::copy_nonoverlapping(digest.as_ptr(), (BASE + 256) as *mut u8, 32);
    if cas == 7 {
        ptr::write_volatile((BASE + 256) as *mut u8, digest[0] ^ 1)
    }
    log!("DOSSIER {:?}", g.r);
    write!(Trace, "SHA ").unwrap();
    hex(&digest);
    SCELLE.store(1, SeqCst);
    if cas == 13 {
        // Injection du banc, distincte des deux appels réels de Stop.
        assert_eq!(rendre(PAGE, LOT), Status::NOT_READY);
        log!("INJECTION RAPPEL_APRES_SCELLEMENT");
    }
    log!("RELAIS LIMINE");
    let _ = limine(image, bs);
    fin(31)
}
