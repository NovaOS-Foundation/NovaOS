// SPDX-License-Identifier: MIT
//! Observation x64, avant toute tentative de sortie EFI. Firmware conforme
//! requis pour la validité et la durée de vie de ses pointeurs de protocole.
#![no_std]
#![no_main]
extern crate alloc;
use alloc::{format, string::String, vec, vec::Vec};
use core::{
    alloc::{GlobalAlloc, Layout},
    fmt::Write,
    mem,
    ptr::{self, null_mut},
    slice,
    sync::atomic::{AtomicPtr, AtomicUsize, Ordering::SeqCst},
};
use p252::*;
use r_efi::{
    efi::*,
    protocols::{driver_binding, loaded_image, pci_io},
};
use sha2::{Digest, Sha256};
mod ecran;
use ecran::Ecran;

const VERSION: &str = if cfg!(feature = "complement") {
    "P25-2B"
} else {
    "P25-2"
};
const HAUTEUR: usize = {
    #[cfg(feature = "complement")]
    {
        complement::HAUTEUR
    }
    #[cfg(not(feature = "complement"))]
    {
        LIGNES
    }
};
static ST: AtomicPtr<SystemTable> = AtomicPtr::new(null_mut());
fn arret() -> ! {
    let st = ST.load(SeqCst);
    if !st.is_null() {
        unsafe {
            ((*(*st).runtime_services).reset_system)(RESET_SHUTDOWN, Status::SUCCESS, 0, null_mut())
        }
    }
    loop {
        core::hint::spin_loop()
    }
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    arret()
}
// Arène privée de cette application à durée bornée. Aucun recyclage.
const MAX: usize = 16 << 20;
static mut RAM: [u8; MAX] = [0; MAX];
struct Tas(AtomicUsize);
unsafe impl GlobalAlloc for Tas {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = (&raw mut RAM).cast::<u8>();
        let mut i = self.0.load(SeqCst);
        loop {
            let pad = p.add(i).align_offset(l.align());
            let Some(end) = i
                .checked_add(pad)
                .and_then(|n| n.checked_add(l.size()))
                .filter(|n| *n <= MAX)
            else {
                return null_mut();
            };
            match self.0.compare_exchange(i, end, SeqCst, SeqCst) {
                Ok(_) => return p.add(i + pad),
                Err(j) => i = j,
            }
        }
    }
    unsafe fn dealloc(&self, _: *mut u8, _: Layout) {}
}
#[global_allocator]
static TAS: Tas = Tas(AtomicUsize::new(0));
fn ok(s: Status, e: &'static str) -> R<()> {
    check(s == Status::SUCCESS, e)
}
fn valide<T>(p: *const T) -> bool {
    !p.is_null() && p.is_aligned() && (p as usize).checked_add(mem::size_of::<T>()).is_some()
}
struct Sonde<'a> {
    bs: &'a BootServices,
    moi: Handle,
    limite: Event,
    carte: core::cell::RefCell<Vec<u64>>,
}
impl Sonde<'_> {
    unsafe fn temps(&self) -> R<()> {
        check(
            (self.bs.check_event)(self.limite) == Status::NOT_READY,
            "DELAI OU EVENEMENT",
        )
    }
    // Chaque liste EFI de sortie est libérée même lorsque le lecteur la refuse.
    unsafe fn liste<T, V>(
        &self,
        p: *mut T,
        n: usize,
        max: usize,
        f: impl FnOnce(&[T]) -> R<V>,
    ) -> R<V> {
        if p.is_null() {
            check(n == 0, "LISTE NULLE")?;
            return f(&[]);
        }
        let r = if n > max
            || !valide(p)
            || n.checked_mul(mem::size_of::<T>())
                .is_none_or(|z| z > isize::MAX as usize || (p as usize).checked_add(z).is_none())
        {
            Err("LISTE HORS BORNES")
        } else {
            f(slice::from_raw_parts(p, n))
        };
        ok((self.bs.free_pool)(p.cast()), "LIBERATION LISTE")?;
        r
    }
    unsafe fn lignes(&self, h: H, g: G) -> R<Vec<Ligne>> {
        let mut p = null_mut();
        let mut n = 0;
        ok(
            (self.bs.open_protocol_information)(h as _, &mut Guid::from_bytes(&g), &mut p, &mut n),
            "INFO OUVERTURE",
        )?;
        self.liste(p, n, 4096, |xs| {
            Ok(xs
                .iter()
                .map(|x| Ligne {
                    h,
                    g,
                    agent: x.agent_handle as H,
                    ctrl: x.controller_handle as H,
                    attr: x.attributes,
                    n: x.open_count,
                })
                .collect())
        })
    }
    unsafe fn base(&self) -> R<Base> {
        let mut b = Base::default();
        let mut p = null_mut();
        let mut n = 0;
        ok(
            (self.bs.locate_handle_buffer)(ALL_HANDLES, null_mut(), null_mut(), &mut n, &mut p),
            "HANDLES",
        )?;
        self.liste(p, n, 4096, |hs| {
            for &h in hs {
                self.temps()?;
                check(!h.is_null() && b.handles.insert(h as H), "HANDLE AMBIGU")?;
                let mut q = null_mut();
                let mut m = 0;
                ok(
                    (self.bs.protocols_per_handle)(h, &mut q, &mut m),
                    "PROTOCOLES",
                )?;
                self.liste(q, m, 1024, |gs| {
                    for &gp in gs {
                        check(valide(gp), "GUID NUL")?;
                        let g = *(*gp).as_bytes();
                        check(
                            b.proto.len() < 16384 && b.proto.insert((h as H, g)),
                            "PROTOCOLE DOUBLE OU LIMITE",
                        )?;
                        for l in self.lignes(h as H, g)? {
                            check(
                                b.lignes.len() < 16384 && b.lignes.insert(l),
                                "OUVERTURE DOUBLE OU LIMITE",
                            )?
                        }
                    }
                    Ok(())
                })?
            }
            Ok(())
        })?;
        Ok(b)
    }
    // CloseProtocol porte sur le triplet, indépendamment des attributs.
    // Refuser une ouverture préexistante. Vérifier la seule ligne créée puis
    // la disparition de cette ligne. Aucun retrait de ligne étrangère.
    unsafe fn avec<T, V>(&self, h: H, g: G, f: impl FnOnce(*mut T) -> R<V>) -> R<V> {
        self.temps()?;
        let propre = |l: &Ligne| l.agent == self.moi as H && l.ctrl == 0;
        let mut avant = self.lignes(h, g)?;
        avant.sort();
        check(!avant.iter().any(propre), "OBSERVATEUR DEJA PRESENT")?;
        let mut p = null_mut();
        let mut guid = Guid::from_bytes(&g);
        ok(
            (self.bs.open_protocol)(
                h as _,
                &mut guid,
                &mut p,
                self.moi,
                null_mut(),
                OPEN_PROTOCOL_GET_PROTOCOL,
            ),
            "GET PROTOCOL",
        )?;
        let mut pendant = self.lignes(h, g)?;
        ouverture_propre(&pendant, self.moi as H)?;
        let r = (|| {
            pendant.retain(|l| !propre(l));
            pendant.sort();
            stable(&avant, &pendant)?;
            // Le protocole de chemin complet peut publier une interface nulle.
            check(
                valide(p.cast::<T>()) || (g == COMPLET && p.is_null()),
                "INTERFACE INVALIDE",
            )?;
            f(p.cast())
        })();
        ok(
            (self.bs.close_protocol)(h as _, &mut guid, self.moi, null_mut()),
            "FERMETURE OBSERVATEUR",
        )?;
        let mut apres = self.lignes(h, g)?;
        apres.sort();
        stable(&avant, &apres)?;
        r
    }
    unsafe fn cible(&self, b: &Base) -> R<(H, u16, [u32; 4])> {
        let mut cible = None;
        let mut vus = alloc::collections::BTreeSet::new();
        for &(h, g) in &b.proto {
            if g != PCI {
                continue;
            }
            let x = self.avec::<pci_io::Protocol, _>(h, g, |p| {
                let (mut s, mut bus, mut d, mut f) = (usize::MAX, 0, 0, 0);
                ok(
                    ((*p).get_location)(p, &mut s, &mut bus, &mut d, &mut f),
                    "POSITION PCI",
                )?;
                check(
                    bus <= 255 && d <= 31 && f <= 7 && s <= 65535,
                    "POSITION INVALIDE",
                )?;
                let rid = (bus * 256 + d * 8 + f) as u16;
                if s != 0 || !matches!(rid, 0xfe | 0x300) {
                    return Ok(None);
                }
                check(vus.insert(rid), "POSITION DOUBLE")?;
                let mut mots = [0u32; 4];
                for (i, o) in [0, 8, 12, 44].into_iter().enumerate() {
                    if i == 1 && !matches!((rid, mots[0]), (0xfe, 0x15fc8086) | (0x300, 0xe0a11969))
                    {
                        return Ok(None);
                    }
                    if i == 2 {
                        check(
                            mots[1] == if rid == 0xfe { 0x02000020 } else { 0x02000010 },
                            "CLASSE OU REVISION",
                        )?
                    }
                    if i == 3 {
                        check(mots[2] & 0x7f0000 == 0, "TYPE PCI")?
                    }
                    ok(
                        ((*p).pci.read)(p, pci_io::WIDTH_UINT32, o, 1, (&raw mut mots[i]).cast()),
                        "LECTURE IDENTITE PCI",
                    )?;
                }
                Ok(Some((h, rid, mots)))
            })?;
            if let Some(x) = x {
                check(cible.replace(x).is_none(), "PLUSIEURS CIBLES")?
            }
        }
        cible.ok_or("PROFIL PCI ABSENT")
    }
    // Interdire les chemins hors mémoire EFI ordinaire. Ne lire ni le contenu
    // d'un fichier, ni les pages de code, ni les chaînes sous forme de texte.
    unsafe fn chemin(&self, p: *const u8) -> R<Vec<u8>> {
        if p.is_null() {
            return Ok(vec![]);
        }
        let mut carte = self.carte.borrow_mut();
        let mut n = carte.len() * 8;
        let (mut cle, mut pas, mut version) = (0, 0, 0);
        ok(
            (self.bs.get_memory_map)(
                &mut n,
                carte.as_mut_ptr().cast(),
                &mut cle,
                &mut pas,
                &mut version,
            ),
            "CARTE POUR CHEMIN",
        )?;
        check(
            n <= carte.len() * 8 && pas >= 40 && n % pas == 0 && version == 1,
            "FORMAT CARTE",
        )?;
        let map = slice::from_raw_parts(carte.as_ptr().cast::<u8>(), n);
        let couvre = |a: usize, len: usize| -> bool {
            let Some(fin) = a.checked_add(len) else {
                return false;
            };
            map.chunks_exact(pas).any(|d| {
                let base = u64::from_le_bytes(d[8..16].try_into().unwrap());
                let pages = u64::from_le_bytes(d[24..32].try_into().unwrap());
                matches!(u32::from_le_bytes(d[..4].try_into().unwrap()), 1..=6)
                    && base <= a as u64
                    && pages
                        .checked_mul(4096)
                        .and_then(|n| base.checked_add(n))
                        .is_some_and(|x| x >= fin as u64)
            })
        };
        let mut v = vec![];
        for _ in 0..128 {
            let a = (p as usize).checked_add(v.len()).ok_or("ADRESSE CHEMIN")?;
            check(couvre(a, 4), "ENTETE CHEMIN HORS RAM EFI")?;
            let h = ptr::read_unaligned(a as *const [u8; 4]);
            let n = u16::from_le_bytes([h[2], h[3]]) as usize;
            check(
                n >= 4 && n <= 4096 - v.len() && couvre(a, n),
                "NOEUD HORS BORNES",
            )?;
            v.extend_from_slice(slice::from_raw_parts(a as *const u8, n));
            if h[0] == 127 {
                chemin(&v)?;
                return Ok(v);
            }
        }
        Err("CHEMIN SANS FIN")
    }
    unsafe fn vue(&self, b: &Base, c: H) -> R<Vue> {
        let mut v = Vue::default();
        v.boot = self.avec::<loaded_image::Protocol, _>(self.moi as H, LI, |p| {
            Ok((*p).device_handle as H)
        })?;
        for &(h, g) in &b.proto {
            if g == DB {
                let d = self.avec::<driver_binding::Protocol, _>(h, g, |p| {
                    Ok(Binding {
                        declare: (*p).driver_binding_handle as H,
                        image: (*p).image_handle as H,
                        version: (*p).version,
                        // Observer les mots sans construire ni appeler de pointeur de fonction.
                        appels: [
                            (&raw const (*p).supported).cast::<usize>().read(),
                            (&raw const (*p).start).cast::<usize>().read(),
                            (&raw const (*p).stop).cast::<usize>().read(),
                        ],
                    })
                })?;
                v.bindings.insert(h, d);
            }
        }
        for h in impliques(b, c, &v.bindings) {
            if !b.proto.contains(&(h, LI)) {
                continue;
            }
            let i = self.avec::<loaded_image::Protocol, _>(h, LI, |p| {
                Ok(Image {
                    parent: (*p).parent_handle as H,
                    device: (*p).device_handle as H,
                    base: (*p).image_base as usize,
                    taille: (*p).image_size as usize,
                    chemin: self.chemin((*p).file_path.cast())?,
                })
            })?;
            if b.proto.contains(&(i.device, DP)) && !v.origines.contains_key(&i.device) {
                let chemin = self.avec::<u8, _>(i.device, DP, |p| self.chemin(p))?;
                v.origines.insert(i.device, chemin);
            }
            if b.proto.contains(&(h, COMPLET)) {
                let dp = self.avec::<u8, _>(h, COMPLET, |p| self.chemin(p))?;
                v.complets.insert(h, dp);
            }
            v.images.insert(h, i);
        }
        Ok(v)
    }
    unsafe fn relever(&self) -> R<Vec<String>> {
        let b = self.base()?;
        let x = self.cible(&b)?;
        profil(x.1, x.2, x.2)?; // Filtre avant consultation des gestionnaires. La seconde lecture reste obligatoire.
        #[cfg(feature = "complement")]
        complement::cibler(x.1)?;
        let v = self.vue(&b, x.0)?;
        stable(&b, &self.base()?)?;
        let y = self.cible(&b)?;
        stable(&x, &y)?;
        let (pc, carte) = profil(x.1, x.2, y.2)?;
        stable(&v, &self.vue(&b, y.0)?)?;
        stable(&b, &self.base()?)?;
        #[cfg(feature = "complement")]
        use complement::rapport;
        let mut lignes = rapport(&b, x.0, &v, pc, &carte)?;
        lignes.insert(
            1,
            format!(
                "SEG 0000 ID {:08X} CLASSE/REV {:08X} SS BRUT {:08X}",
                x.2[0], x.2[1], x.2[3]
            ),
        );
        lignes.push("DEUX LECTURES CONCORDANTES / FIRMWARE A CONFIRMER".into());
        self.temps()?;
        Ok(lignes)
    }
}
unsafe fn essai(bs: &BootServices, image: Handle) -> R<Vec<String>> {
    let mut ev = null_mut();
    ok(
        (bs.create_event)(EVT_TIMER, TPL_APPLICATION, None, null_mut(), &mut ev),
        "CREATION DELAI",
    )?;
    let r = ok((bs.set_timer)(ev, TIMER_RELATIVE, 450_000_000), "DELAI").and_then(|_| {
        Sonde {
            bs,
            moi: image,
            limite: ev,
            carte: core::cell::RefCell::new(vec![0; 32768]),
        }
        .relever()
    });
    ok((bs.close_event)(ev), "FERMETURE DELAI")?;
    r
}
unsafe fn montrer(st: *mut SystemTable, image: Handle) -> R<()> {
    let bs = &*(*st).boot_services;
    let con = (*st).con_out;
    check(valide(con) && valide((*con).mode), "CONSOLE")?;
    let (mut cols, mut rows) = (0, 0);
    let mode = (*(*con).mode).mode;
    check(mode >= 0, "MODE")?;
    ok(
        ((*con).query_mode)(con, mode as usize, &mut cols, &mut rows),
        "MODE",
    )?;
    check(cols >= 80 && rows >= 25, "CONSOLE PETITE")?;
    let mut w = Ecran(con);
    writeln!(w, "NOVAOS {VERSION} / OBSERVATION / A8 FERME").map_err(|_| "AFFICHAGE")?;
    let mut lignes = essai(bs, image).unwrap_or_else(|e| vec![format!("STOP {e}")]);
    #[cfg(feature = "complement")]
    let tronque = {
        complement::cadrer(&mut lignes);
        false
    };
    #[cfg(not(feature = "complement"))]
    let tronque = borner(&mut lignes);
    let digest = hex(&Sha256::digest(lignes.join("\n").as_bytes()));
    let total = lignes.len().div_ceil(HAUTEUR);
    for (i, page) in lignes.chunks(HAUTEUR).enumerate() {
        ok(((*con).clear_screen)(con), "ECRAN")?;
        writeln!(
            w,
            "{VERSION}  PAGE {}/{}  ID {}  A8 FERME  PHOTO / 18 S {}",
            i + 1,
            total,
            &digest[..12],
            if tronque { "STOP TRONQUE" } else { "" }
        )
        .map_err(|_| "TITRE")?;
        for s in page {
            writeln!(w, "{s}").map_err(|_| "TEXTE")?
        }
        if i + 1 == total {
            writeln!(w, "SHA256 {digest}").map_err(|_| "SOMME")?;
            writeln!(w, "FIN {VERSION} / EXTINCTION DEMANDEE APRES CET ECRAN")
                .map_err(|_| "FIN")?;
        }
        writeln!(w, "PHOTO {}/{} PRETE", i + 1, total).map_err(|_| "PHOTO")?;
        for _ in 0..18 {
            ok((bs.stall)(1_000_000), "ATTENTE")?
        }
    }
    Ok(())
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    ST.store(st, SeqCst);
    if let Err(e) = montrer(st, image) {
        let con = (*st).con_out;
        if valide(con) {
            let _ = writeln!(Ecran(con), "STOP {VERSION} {e}");
        }
        let _ = ((*(*st).boot_services).stall)(8_000_000);
    }
    arret()
}
