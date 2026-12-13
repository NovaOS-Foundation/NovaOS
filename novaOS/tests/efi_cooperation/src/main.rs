// SPDX-License-Identifier: MIT
//! EFI x64 sous TCG uniquement. Le modèle VT-d ne confère aucun titre Live.
#![no_std]
#![no_main]
extern crate alloc;
mod commun;

use alloc::{boxed::Box, vec, vec::Vec};
use commun::*;
use core::{
    alloc::{GlobalAlloc, Layout},
    fmt::Write,
    ptr::null_mut,
    sync::atomic::{AtomicUsize, Ordering::SeqCst},
};
use p::cooperation::*;
use r_efi::{
    efi::*,
    protocols::{driver_binding as db, loaded_image as li},
};
use sha2::{Digest, Sha256};
use vtd::remise_plateforme::{self as remise, partage as p};
macro_rules! log {($($x:tt)*)=>{writeln!(Trace,$($x)*).unwrap()}}
mod modele;
mod usages;
fn ok(s: Status) -> Option<()> {
    if s == Status::SUCCESS {
        Some(())
    } else {
        log!("EFI {:?}", s);
        None
    }
}
fn hash(x: &[u8]) -> [u8; 32] {
    Sha256::digest(x).into()
}
fn empreinte(x: [u8; 32]) {
    for v in x {
        write!(Trace, "{v:02x}").unwrap()
    }
    log!("")
}

// Arène propre à cette image, conservée jusqu'au debug-exit. Aucune allocation
// EFI par Rust entre la lecture de carte et la sortie, ni après la sortie.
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
static SORTIES: AtomicUsize = AtomicUsize::new(0);
unsafe extern "efiapi" fn sortie(_: Event, _: *mut core::ffi::c_void) {
    SORTIES.fetch_add(1, SeqCst);
}
unsafe fn protocole<T>(bs: &BootServices, h: Handle, mut g: Guid) -> Option<*mut T> {
    let mut ptr = null_mut();
    ok((bs.handle_protocol)(h, &mut g, &mut ptr))?;
    (!ptr.is_null()).then_some(ptr.cast())
}
unsafe fn identifier(
    bs: &BootServices,
    parent: Handle,
    h: Handle,
    mesure: [u8; 32],
) -> Option<Agent> {
    let d = &*protocole::<db::Protocol>(bs, h, db::PROTOCOL_GUID)?;
    let l = &*protocole::<li::Protocol>(bs, d.image_handle, li::PROTOCOL_GUID)?;
    let debut = l.image_base as usize;
    let fin = debut.checked_add(l.image_size.try_into().ok()?)?;
    if d.driver_binding_handle != h
        || d.image_handle != h
        || l.parent_handle != parent
        || debut == 0
        || ![d.start as usize, d.stop as usize, d.supported as usize]
            .iter()
            .all(|x| (debut..fin).contains(x))
    {
        return None;
    }
    log!(
        "BIND {:x} {:x} {:x} {:x}",
        h as usize,
        d.image_handle as usize,
        debut,
        fin
    );
    Some(Agent {
        binding: h as u64,
        image: d.image_handle as u64,
        mesure,
    })
}
unsafe fn charger(bs: &BootServices, parent: Handle, pe: &[u8], ctrl: Handle) -> Option<Agent> {
    let mut h = null_mut();
    let mut src = pe.to_vec();
    let digest = hash(&src);
    ok((bs.load_image)(
        false.into(),
        parent,
        null_mut(),
        src.as_mut_ptr().cast(),
        src.len(),
        &mut h,
    ))?;
    if hash(&src) != digest {
        return None;
    }
    ok((bs.start_image)(h, null_mut(), null_mut()))?;
    write!(Trace, "IMAGE ").ok()?;
    empreinte(digest);
    let a = identifier(bs, parent, h, digest)?;
    let mut liste = [h, null_mut()];
    ok((bs.connect_controller)(
        ctrl,
        liste.as_mut_ptr(),
        null_mut(),
        false.into(),
    ))?;
    Some(a)
}
unsafe fn present(bs: &BootServices, i: u32, h: Handle) -> Option<bool> {
    let mut trouve = null_mut();
    let mut n = core::mem::size_of::<Handle>();
    match (bs.locate_handle)(BY_PROTOCOL, &mut guid(i), null_mut(), &mut n, &mut trouve) {
        Status::NOT_FOUND => Some(false),
        Status::SUCCESS if trouve == h && !h.is_null() => Some(true),
        _ => None,
    }
}
type Ligne = (usize, usize, u32, u32);
unsafe fn lignes(bs: &BootServices, h: Handle, i: u32) -> Option<Vec<Ligne>> {
    ouvertures(bs, h, i, guid(i))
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
// Témoin réellement alloué par EFI. Il ne contient aucun secret et ne sera
// ni mappé pour DMA ni rendu au firmware. Le relire aussi en cas de refus.
unsafe fn intact(page: u64) -> bool {
    (0..4096).all(|i| core::ptr::read_volatile((page as *const u8).add(i)) == (i as u8 ^ 0x5a))
}
struct Transport<'a> {
    page: u64,
    st: *mut SystemTable,
    disques: Vec<(usize, Vec<Ligne>)>,
    bs: *mut BootServices,
    image: Handle,
    parc: *mut Parc,
    c: Cible,
    agents: [Agent; 2],
    liens: [(u64, u64); 2],
    lignes: Vec<(Ouverture, u32)>,
    auxiliaire: u64,
    origine_gel: Option<OrigineUsages>,
    reference: usages::Vue,
    lecture: usages::Vue,
    enfant: bool,
    solde: Option<Solde>,
    mon: &'a modele::Moniteur,
    carte: Vec<u64>,
    brut: [u8; 32],
    cle: usize,
    appels: Vec<(u64, [u8; 32], bool)>,
    termine: bool,
}
impl Transport<'_> {
    unsafe fn relire(&mut self, q: Point, avant: bool) -> Option<()> {
        let bs = &*self.bs;
        let releve = disques(bs)?;
        if releve != self.disques {
            return None;
        }
        let [root, nic, leaf, aux] = (*self.parc).h;
        if [root as u64, nic as u64, aux as u64] != [self.c.racine, self.c.nic, self.auxiliaire]
            || (avant && leaf as u64 != self.c.enfant)
        {
            return None;
        }
        for i in [0, 1, 3] {
            if !present(bs, i as u32, (*self.parc).h[i])? {
                return None;
            }
        }
        self.enfant = present(bs, 2, leaf)?;
        let mut agents = self.agents;
        for a in &mut agents {
            *a = identifier(bs, self.image, a.binding as Handle, a.mesure)?
        }
        if agents != self.agents {
            return None;
        }
        let b = agents[0].binding as usize;
        let d = agents[1].binding as usize;
        let gestion = |a, h: Handle| (a, h as usize, OPEN_PROTOCOL_BY_DRIVER, 1);
        let enfant = |a, h: Handle| (a, h as usize, OPEN_PROTOCOL_BY_CHILD_CONTROLLER, 1);
        let r = lignes(bs, root, 0)?;
        let n = lignes(bs, nic, 1)?;
        let x = lignes(bs, aux, 3)?;
        // Les deux vues conservent les usages complets avant la sélection
        // historique du trio. Ni ouverture nouvelle ni seconde lecture EFI.
        let origine = OrigineUsages {
            boot: q.portee.origine.boot,
            generation: q.portee.origine.generation,
            incarnation: q.portee.bail.incarnation,
            rang: q.rang,
        };
        self.lecture.initialiser(agents, origine);
        self.lecture.voisin(&releve)?;
        self.lecture.ajouter(root as u64, Protocole::Racine, &r)?;
        self.lecture.ajouter(nic as u64, Protocole::Pci, &n)?;
        self.lecture.ajouter(aux as u64, Protocole::Auxiliaire, &x)?;
        self.reference.initialiser(self.agents, OrigineUsages {
            rang: if avant { 1 } else { 2 },
            ..self.origine_gel?
        });
        self.reference.voisin(&self.disques)?;
        self.reference.plan(self.c, self.auxiliaire, avant)?;
        let mut attendu = [gestion(b, root), enfant(b, nic)];
        attendu.sort();
        let voisin = r == attendu;
        log!(
            "ETAT {} {} {} {} {} {:?}",
            avant as u8,
            self.enfant as u8,
            n.len(),
            x.len(),
            voisin as u8,
            (*self.parc).stops
        );
        if !voisin || self.enfant != avant {
            return None;
        }
        self.lignes = vec![(
            Ouverture::Enfant {
                controleur: root as u64,
                agent: b as u64,
                enfant: nic as u64,
            },
            1,
        )];
        if avant {
            let mut cible = [gestion(d, nic), enfant(d, leaf)];
            cible.sort();
            if n != cible || x != [gestion(d, aux)] || !lignes(bs, leaf, 2)?.is_empty() {
                return None;
            }
            self.lignes.push((
                Ouverture::Gestion {
                    controleur: nic as u64,
                    agent: d as u64,
                },
                1,
            ));
            self.lignes.push((
                Ouverture::Enfant {
                    controleur: nic as u64,
                    agent: d as u64,
                    enfant: leaf as u64,
                },
                1,
            ));
        } else if !n.is_empty() || !x.is_empty() || (*self.parc).stops != [1, 1] {
            return None;
        }
        Some(())
    }
    fn graphe(&self) -> Option<Graphe<'_>> {
        Some(Graphe {
            dependances: Dependances {
                lecture: self.lecture.inventaire()?,
                reference: self.reference.inventaire()?,
            },
            lignes: &self.lignes,
            images: &self.agents,
            liaisons: &self.liens,
            complet: true,
            enfant_present: self.enfant,
            dependance_demarrage: false,
        })
    }
    fn constater(&self, q: Point) -> Constat {
        self.mon.constat(q, self.solde)
    }
    unsafe fn carte(&mut self) -> Option<Reponse> {
        let mut n = self.carte.len() * 8;
        let mut taille = 0;
        let mut version = 0;
        self.carte.fill(0);
        ok(((*self.bs).get_memory_map)(
            &mut n,
            self.carte.as_mut_ptr().cast(),
            &mut self.cle,
            &mut taille,
            &mut version,
        ))?;
        if n == 0
            || n > self.carte.len() * 8
            || taille < core::mem::size_of::<MemoryDescriptor>()
            || n % taille != 0
            || version != 1
        {
            return None;
        }
        let raw = core::slice::from_raw_parts(self.carte.as_ptr().cast::<u8>(), n);
        let mut couvert = 0;
        for d in raw.chunks_exact(taille) {
            let base = u64::from_le_bytes(d[8..16].try_into().ok()?);
            let pages = u64::from_le_bytes(d[24..32].try_into().ok()?);
            let fin = base.checked_add(pages.checked_mul(4096)?)?;
            if base < self.page.checked_add(4096)? && self.page < fin {
                if d[..4] != LOADER_DATA.to_le_bytes() || base > self.page || fin < self.page + 4096
                {
                    return None;
                }
                couvert += 1;
            }
        }
        if couvert != 1 || !intact(self.page) {
            return None;
        }
        self.brut = hash(raw);
        write!(Trace, "MAP {} {n} {taille} ", self.cle).ok()?;
        empreinte(self.brut);
        write!(Trace, "RAW ").ok()?;
        for x in core::slice::from_raw_parts(self.carte.as_ptr().cast::<u8>(), n) {
            write!(Trace, "{x:02x}").ok()?
        }
        log!("");
        Some(Reponse::Carte {
            cle: self.cle as u64,
            empreinte: self.brut,
        })
    }
    unsafe fn sortir(&mut self, cle: u64) -> Option<Reponse> {
        if cle != self.cle as u64 || self.appels.len() >= 2 {
            return None;
        }
        let cas = (*self.parc).cas;
        if self.appels.is_empty() && matches!(cas, 3 | 4 | 5) {
            let mut page = 0;
            ok(((*self.bs).allocate_pages)(
                ALLOCATE_ANY_PAGES,
                LOADER_DATA,
                1,
                &mut page,
            ))?;
            log!("INVALIDATION");
        }
        let s = ((*self.bs).exit_boot_services)(self.image, self.cle);
        if s == Status::SUCCESS {
            core::arch::asm!("cli");
            self.termine = true;
            self.bs = null_mut();
            let cs: u16;
            core::arch::asm!("mov {0:x}, cs",out(reg)cs,options(nomem,nostack,preserves_flags));
            if cs & 3 != 0
                || !core::ptr::read_volatile(&raw const (*self.st).boot_services).is_null()
                || !intact(self.page)
            {
                return None;
            }
            log!("APRES CPL0 BS_NUL PAGE_INTACTE")
        }
        log!("EXIT {cle} {} {}", s.as_usize(), SORTIES.load(SeqCst));
        self.appels.push((cle, self.brut, self.termine));
        match s {
            Status::SUCCESS => Some(Reponse::Sortie),
            Status::INVALID_PARAMETER if self.appels.len() == 1 => {
                if cas == 4 {
                    self.mon.perte()
                }
                Some(Reponse::CleRefusee)
            }
            _ => None,
        }
    }
}
impl Producteur for Transport<'_> {
    fn auxiliaire(&self) -> Option<u64> {
        Some(self.auxiliaire)
    }
    fn geler(&mut self, t: Portee, p: p::Patrimoine<'_>, lot: &[vtd::Mapping]) -> bool {
        if self.origine_gel.is_some() || t.cible != self.c || !self.mon.geler(t, p, lot) {
            return false;
        }
        self.origine_gel = Some(OrigineUsages {
            boot: p.vue.lien.boot,
            generation: p.vue.lien.generation,
            incarnation: t.bail.incarnation,
            rang: 0,
        });
        true
    }
    fn inventaire(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
        unsafe { self.relire(q, true)? }
        Some((self.constater(q), self.graphe()?))
    }
    fn detacher(&mut self, q: Point) -> Option<(Constat, Graphe<'_>)> {
        if q.operation
            != (Operation::Detacher {
                nic: self.c.nic,
                binding: self.c.pilote.binding,
                enfant: self.c.enfant,
            })
        {
            return None;
        }
        unsafe {
            let s = ((*self.bs).disconnect_controller)(
                self.c.nic as Handle,
                self.c.pilote.binding as Handle,
                self.c.enfant as Handle,
            );
            log!("DISCONNECT {}", s.as_usize());
            self.relire(q, false)?;
            ok(s)?;
        }
        self.solde = self.mon.vider();
        Some((self.constater(q), self.graphe()?))
    }
    fn avancer(&mut self, q: Point) -> Option<(Constat, Reponse)> {
        let r = match q.operation {
            Operation::Carte if !self.termine => unsafe { self.carte()? },
            Operation::Sortir { cle } if !self.termine => unsafe { self.sortir(cle)? },
            Operation::Relais if self.termine => Reponse::Relais,
            Operation::Controle if self.termine => Reponse::Controle,
            _ => return None,
        };
        Some((self.constater(q), r))
    }
    fn sceller(&mut self, e: p::Evenement, c: [u8; 32]) -> Option<[p::Mesure; 4]> {
        self.mon.mesurer(e, c)
    }
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    if !labo() {
        return Status::UNSUPPORTED;
    }
    let cas: u32 = env!("CAS").parse().unwrap();
    log!("DEBUT {cas}");
    let bs = &*(*st).boot_services;
    let parc = Box::into_raw(Box::new(Parc {
        h: [null_mut(); 4],
        cas,
        stops: [0; 2],
    }));
    for i in [0, 3] {
        ok(poser(bs, parc, i)).unwrap()
    }
    let bus = charger(bs, image, include_bytes!(env!("BUS")), (*parc).h[0]).unwrap();
    let pilote = charger(bs, image, include_bytes!(env!("NIC")), (*parc).h[1]).unwrap();
    let [r, n, e, aux] = (*parc).h;
    log!(
        "CIBLE {} {} {} {}",
        r as usize,
        n as usize,
        e as usize,
        aux as usize
    );
    let c = Cible {
        racine: r as u64,
        nic: n as u64,
        enfant: e as u64,
        bus,
        pilote,
    };
    let mut ev = null_mut();
    ok((bs.create_event)(
        EVT_SIGNAL_EXIT_BOOT_SERVICES,
        TPL_NOTIFY,
        Some(sortie),
        null_mut(),
        &mut ev,
    ))
    .unwrap();
    let mut page = 0;
    ok((bs.allocate_pages)(
        ALLOCATE_ANY_PAGES,
        LOADER_DATA,
        1,
        &mut page,
    ))
    .unwrap();
    assert!(page != 0 && page % 4096 == 0);
    for i in 0..4096 {
        core::ptr::write_volatile((page as *mut u8).add(i), i as u8 ^ 0x5a)
    }
    log!("RESERVE {page}");
    let mon = modele::Moniteur::new();
    let mut t = Transport {
        page,
        st,
        disques: disques(bs).unwrap(),
        bs: bs as *const _ as *mut _,
        image,
        parc,
        c,
        agents: [bus, pilote],
        liens: [(bus.binding, bus.image), (pilote.binding, pilote.image)],
        lignes: vec![],
        auxiliaire: aux as u64,
        origine_gel: None,
        reference: usages::Vue::default(),
        lecture: usages::Vue::default(),
        enfant: false,
        solde: None,
        mon: &mon,
        carte: vec![0; 65536],
        brut: [0; 32],
        cle: 0,
        appels: vec![],
        termine: false,
    };
    let accepte = modele::passer(&mut t, cas);
    assert!(intact(page));
    log!("RETENU {page}");
    assert_eq!(accepte, matches!(cas, 0 | 3));
    log!(
        "FIN {} RETENUE SANS_LIVE",
        if accepte { "FERME" } else { "REFUS" }
    );
    fin(16)
}
