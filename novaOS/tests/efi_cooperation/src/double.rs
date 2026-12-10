// SPDX-License-Identifier: MIT
//! Deux DriverBinding d'une seule image, deux parents, même enfant.
//! Aucun protocole réseau, accès périphérique ou droit Live.
#![no_std]
#![no_main]
mod bail;
mod commun;
use bail::*;
use commun::*;
use core::{fmt::Write, ptr::null_mut};
use r_efi::{
    efi::*,
    protocols::{
        device_path,
        driver_binding::{Protocol as Binding, PROTOCOL_GUID},
    },
};
static mut BS: *mut BootServices = null_mut();
static mut SITE: *mut Site = null_mut();
// Fiche privée CPU, jamais accessible par DMA. La page décrite appartient
// à la garde, qui survit à la destruction de cette fiche par le pilote.
static mut FICHE: *mut [u64; 2] = null_mut();
unsafe fn abandonner(generation: u64) {
    assert!(!FICHE.is_null());
    let [pa, lot] = FICHE.read();
    assert_eq!((pa, lot), (PAGE, LOT));
    assert!(
        (0..4096).all(|i| core::ptr::read_volatile((pa as *const u8).add(i)) == (i as u8 ^ 0xa5))
    );
    assert_eq!(((*SITE).rendre)(pa, generation), Status::NOT_READY);
    let status = ((*BS).free_pool)(FICHE.cast());
    writeln!(Trace, "FREE_POOL_CPU {}", status.as_usize()).unwrap();
    assert_eq!(status, Status::SUCCESS);
    FICHE = null_mut();
    ((*SITE).fiche_rendue)();
}
const B: Binding = Binding {
    supported,
    start,
    stop,
    version: 16,
    image_handle: null_mut(),
    driver_binding_handle: null_mut(),
};
static mut AG: [Binding; 2] = [B, B];
unsafe fn indice(p: *mut Binding) -> usize {
    if p == &raw mut AG[0] {
        0
    } else if p == &raw mut AG[1] {
        1
    } else {
        panic!()
    }
}
unsafe extern "efiapi" fn supported(
    p: *mut Binding,
    h: Handle,
    _: *mut device_path::Protocol,
) -> Status {
    let i = indice(p);
    if !SITE.is_null() && !(*SITE).agents[i].is_null() {
        return Status::UNSUPPORTED;
    }
    let mut n = core::mem::size_of::<Handle>();
    let mut f = null_mut();
    if ((*BS).locate_handle)(BY_PROTOCOL, &mut id(i), null_mut(), &mut n, &mut f) == Status::SUCCESS
        && f == h
    {
        Status::SUCCESS
    } else {
        Status::UNSUPPORTED
    }
}
unsafe extern "efiapi" fn start(
    p: *mut Binding,
    h: Handle,
    _: *mut device_path::Protocol,
) -> Status {
    let i = indice(p);
    if !SITE.is_null() && !(*SITE).agents[i].is_null() {
        return Status::ACCESS_DENIED;
    }
    let a = (*p).driver_binding_handle;
    let mut data = null_mut();
    let open = (*BS).open_protocol;
    let s = open(h, &mut id(i), &mut data, a, h, OPEN_PROTOCOL_BY_DRIVER);
    if s != Status::SUCCESS {
        return s;
    }
    assert!(!data.is_null() && (SITE.is_null() || SITE == data.cast()));
    SITE = data.cast();
    assert_eq!((*SITE).h[i], h);
    (*SITE).agents[i] = a;
    if i == 0 {
        let mut f = null_mut();
        assert_eq!(
            ((*BS).allocate_pool)(BOOT_SERVICES_DATA, 16, &mut f),
            Status::SUCCESS
        );
        FICHE = f.cast();
        assert!(!FICHE.is_null());
        FICHE.write([PAGE, LOT]);
        let x = (*SITE).h[3];
        assert_eq!(
            open(x, &mut id(3), &mut data, a, x, OPEN_PROTOCOL_BY_DRIVER),
            Status::SUCCESS
        );
    }
    open(
        h,
        &mut id(i),
        &mut data,
        a,
        (*SITE).h[2],
        OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
    )
}
unsafe extern "efiapi" fn stop(p: *mut Binding, h: Handle, n: usize, child: *mut Handle) -> Status {
    if indice(p) != 0 || SITE.is_null() || h != (*SITE).h[0] {
        return Status::DEVICE_ERROR;
    }
    let a = (*p).driver_binding_handle;
    let cas = (*SITE).cas;
    let point = (*SITE).point;
    let rendre = (*SITE).rendre;
    let close = (*BS).close_protocol;
    let s = if n == 1 && !child.is_null() && *child == (*SITE).h[2] {
        point(1);
        if cas == 3 {
            abandonner(LOT)
        }
        // L'enfant reste installé sous son autre parent.
        if cas == 11 {
            Status::SUCCESS
        } else {
            close(h, &mut id(0), a, *child)
        }
    } else if n == 0 {
        point(2);
        if cas != 3 && cas != 14 {
            abandonner(if cas == 9 { LOT - 1 } else { LOT })
        }
        if cas == 10 {
            assert_eq!(rendre(PAGE, LOT), Status::NOT_READY)
        }
        if cas == 1 {
            Status::DEVICE_ERROR
        } else if cas == 2 || cas == 11 {
            Status::SUCCESS
        } else {
            let x = (*SITE).h[3];
            if cas != 8 {
                assert_eq!(close(x, &mut id(3), a, x), Status::SUCCESS)
            }
            close(h, &mut id(0), a, h)
        }
    } else {
        Status::DEVICE_ERROR
    };
    writeln!(Trace, "STOP {n} {}", s.as_usize()).unwrap();
    s
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    if !labo() {
        return Status::UNSUPPORTED;
    }
    BS = (*st).boot_services;
    for i in 0..2 {
        let mut h = if i == 0 { image } else { null_mut() };
        let p = &raw mut AG[i];
        (*p).image_handle = image;
        assert_eq!(
            ((*BS).install_protocol_interface)(
                &mut h,
                &mut PROTOCOL_GUID.clone(),
                NATIVE_INTERFACE,
                p.cast()
            ),
            Status::SUCCESS
        );
        (*p).driver_binding_handle = h;
    }
    Status::SUCCESS
}
