//! Laboratoire QEMU Q35 seulement. Donne à OVMF le comportement VT-d relevé
//! sur le Dynabook : traduction active pendant la phase EFI, plages PMR vides,
//! traduction coupée pendant ExitBootServices. Lance ensuite LIMINE.EFI.
//! Variante choisie par `-fw_cfg name=opt/nova/imitateur,string=...`.
#![no_std]
#![no_main]
use core::{arch::asm, ffi::c_void, ptr};
use r_efi::{
    efi,
    protocols::{device_path, device_path_utilities, loaded_image},
};

const VTD: u64 = 0xfed9_0000;
static mut VARIANTE: u8 = 0;
static mut BAR: u64 = 0;

fn w32(o: u64, v: u32) { unsafe { ((VTD + o) as *mut u32).write_volatile(v) } }
fn w64(o: u64, v: u64) { unsafe { ((VTD + o) as *mut u64).write_volatile(v) } }
fn r32(o: u64) -> u32 { unsafe { ((VTD + o) as *const u32).read_volatile() } }
fn r64(o: u64) -> u64 { unsafe { ((VTD + o) as *const u64).read_volatile() } }
fn attendre(o: u64, masque: u32, v: u32) { while r32(o) & masque != v { core::hint::spin_loop() } }
fn out32(p: u16, v: u32) { unsafe { asm!("out dx,eax", in("dx") p, in("eax") v) } }
fn in32(p: u16) -> u32 { let v; unsafe { asm!("in eax,dx", in("dx") p, out("eax") v) } v }
fn out16(p: u16, v: u16) { unsafe { asm!("out dx,ax", in("dx") p, in("ax") v) } }
fn in8(p: u16) -> u8 { let v; unsafe { asm!("in al,dx", in("dx") p, out("al") v) } v }
fn cfg(devfn: u32, o: u32) -> u32 { out32(0xcf8, 0x8000_0000 | devfn << 8 | o); in32(0xcfc) }
fn cfgw(devfn: u32, o: u32, v: u32) { out32(0xcf8, 0x8000_0000 | devfn << 8 | o); out32(0xcfc, v) }
fn repere(v: u32) { unsafe { if BAR != 0 { (BAR as *mut u32).write_volatile(v) } } }

/// Premier caractère de la variante, ou zéro.
fn variante() -> u8 {
    out16(0x510, 0x19);
    let mut n = 0u32;
    for _ in 0..4 { n = n << 8 | u32::from(in8(0x511)) }
    for _ in 0..n.min(256) {
        let mut e = [0u8; 64];
        for b in &mut e { *b = in8(0x511) }
        if e[8..].starts_with(b"opt/nova/imitateur\0") {
            out16(0x510, u16::from_be_bytes([e[4], e[5]]));
            return in8(0x511);
        }
    }
    0
}

/// Les variantes nommées ici doivent toutes être détectées par la suite.
extern "efiapi" fn sortie(_: efi::Event, _: *mut c_void) {
    repere(0xeb5);
    match unsafe { VARIANTE } {
        // h : firmware qui laisse sa traduction active au relais.
        b'h' => {}
        // p : firmware qui retire les PMR d'autrui pendant la sortie.
        b'p' => { w32(0x18, 0); attendre(0x1c, 1 << 31, 0); w32(0x64, 0); attendre(0x64, 1, 0) }
        // b : firmware qui attend une carte (USB, SSD) pendant la sortie, et se
        // fige si on l'a coupée avant. Gel observé sur le Dynabook le 23/12/2026.
        b'b' => {
            while unsafe { ((BAR + 8) as *const u32).read_volatile() } == 0 { core::hint::spin_loop() }
            w32(0x18, 0);
            attendre(0x1c, 1 << 31, 0)
        }
        // Cas du Dynabook (EDK2) : traduction coupée, PMR intactes.
        _ => { w32(0x18, 0); attendre(0x1c, 1 << 31, 0) }
    }
    repere(0xeb6);
}

fn page(bs: &efi::BootServices) -> Option<u64> {
    let mut a = 0xffff_ffff;
    let s = unsafe { (bs.allocate_pages)(efi::ALLOCATE_MAX_ADDRESS, efi::BOOT_SERVICES_DATA, 1, &mut a) };
    if s.is_error() { return None }
    unsafe { (a as *mut u8).write_bytes(0, 4096) }
    Some(a)
}

fn preparer(bs: &efi::BootServices) -> Option<()> {
    let temoin = (0..256).find(|&d| cfg(d, 0) == 0x4e44_1234)?;
    let (racine, ctx) = (page(bs)?, page(bs)?);
    unsafe {
        (racine as *mut u64).write_volatile(ctx | 1);
        for d in (0..256u64).filter(|&d| d != u64::from(temoin)) {
            ((ctx + d * 16 + 8) as *mut u64).write_volatile(1 << 8 | 2);
            ((ctx + d * 16) as *mut u64).write_volatile(2 << 2 | 1);
        }
        VARIANTE = variante();
        BAR = u64::from(cfg(temoin, 0x10) & !15);
    }
    cfgw(temoin, 4, 2);
    if unsafe { VARIANTE } != b's' {
        // Plages vides relevées sur l'unité de l'I219 et du SSD.
        w32(0x68, 0xfff0_0000);
        w32(0x6c, 0x5a70_0000);
        w64(0x70, 0x7f_fff0_0000);
        w64(0x78, 0x4_9f70_0000);
    }
    w64(0x20, racine);
    w32(0x18, 1 << 30);
    attendre(0x1c, 1 << 30, 1 << 30);
    w64(0x28, 5 << 61);
    while r64(0x28) >> 63 != 0 {}
    let iotlb = ((r64(16) >> 8) & 0x3ff) * 16 + 8;
    w64(iotlb, 9 << 60);
    while r64(iotlb) >> 63 != 0 {}
    w32(0x18, 1 << 31);
    attendre(0x1c, 1 << 31, 1 << 31);
    // Périphérique hostile lâché : seul un remappeur peut encore l'arrêter.
    cfgw(temoin, 4, 6);
    repere(0xf1);
    let mut e = ptr::null_mut();
    let s = unsafe { (bs.create_event)(efi::EVT_SIGNAL_EXIT_BOOT_SERVICES, efi::TPL_NOTIFY, Some(sortie), ptr::null_mut(), &mut e) };
    (!s.is_error()).then_some(())
}

fn protocole(bs: &efi::BootServices, h: Option<efi::Handle>, mut g: efi::Guid) -> Option<*mut c_void> {
    let mut p = ptr::null_mut();
    let s = unsafe {
        match h {
            Some(h) => (bs.handle_protocol)(h, &mut g, &mut p),
            None => (bs.locate_protocol)(&mut g, ptr::null_mut(), &mut p),
        }
    };
    (!s.is_error() && !p.is_null()).then_some(p)
}

#[repr(C)]
struct Noeud { h: device_path::Protocol, f: [u16; 21] }

fn limine(h: efi::Handle, bs: &efi::BootServices) -> Option<efi::Status> {
    let image = protocole(bs, Some(h), loaded_image::PROTOCOL_GUID)?;
    let disque = unsafe { (*image.cast::<loaded_image::Protocol>()).device_handle };
    let base = protocole(bs, Some(disque), device_path::PROTOCOL_GUID)?;
    let u = protocole(bs, None, device_path_utilities::PROTOCOL_GUID)?;
    let f = (*b"\\EFI\\BOOT\\LIMINE.EFI\0").map(u16::from);
    let n = Noeud {
        h: device_path::Protocol {
            r#type: device_path::TYPE_MEDIA,
            sub_type: device_path::Media::SUBTYPE_FILE_PATH,
            length: (4 + 2 * f.len() as u16).to_le_bytes(),
        },
        f,
    };
    unsafe {
        let c = ((*u.cast::<device_path_utilities::Protocol>()).append_device_node)(base.cast(), &n.h);
        let mut fils = ptr::null_mut();
        let s = (bs.load_image)(false.into(), h, c, ptr::null_mut(), 0, &mut fils);
        if s.is_error() { return Some(s) }
        Some((bs.start_image)(fils, ptr::null_mut(), ptr::null_mut()))
    }
}

#[unsafe(no_mangle)]
extern "efiapi" fn efi_main(h: efi::Handle, st: *mut efi::SystemTable) -> efi::Status {
    let bs = unsafe { &*(*st).boot_services };
    if preparer(bs).is_none() { return efi::Status::DEVICE_ERROR }
    limine(h, bs).unwrap_or(efi::Status::NOT_FOUND)
}

#[panic_handler]
fn panique(_: &core::panic::PanicInfo) -> ! { loop { core::hint::spin_loop() } }
