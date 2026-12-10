// SPDX-License-Identifier: MIT
//! Deux images résidentes de test. Un seul contrôleur par image.
//! Contexte statique valable jusqu'à la fin de la VM, callbacks sérialisés.
#![no_std]
#![no_main]
mod commun;
use commun::*;
use core::{fmt::Write, ptr::null_mut};
use r_efi::{
    efi::*,
    protocols::{device_path, driver_binding, driver_binding::Protocol as Binding},
};
const I: usize = if cfg!(feature = "bus") { 0 } else { 1 };
static mut BS: *mut BootServices = null_mut();
static mut PARC: *mut Parc = null_mut();
static mut B: Binding = Binding {
    supported,
    start,
    stop,
    version: 0x10,
    image_handle: null_mut(),
    driver_binding_handle: null_mut(),
};
unsafe extern "efiapi" fn supported(
    _: *mut Binding,
    h: Handle,
    _: *mut device_path::Protocol,
) -> Status {
    if !PARC.is_null() {
        return Status::UNSUPPORTED;
    }
    let mut found: Handle = null_mut();
    let mut size = core::mem::size_of::<Handle>();
    if ((*BS).locate_handle)(
        BY_PROTOCOL,
        &mut guid(I as u32),
        null_mut(),
        &mut size,
        &mut found,
    ) == Status::SUCCESS
        && found == h
    {
        Status::SUCCESS
    } else {
        Status::UNSUPPORTED
    }
}
unsafe extern "efiapi" fn start(
    _: *mut Binding,
    h: Handle,
    _: *mut device_path::Protocol,
) -> Status {
    let bs = &*BS;
    let a = B.driver_binding_handle;
    let mut data = null_mut();
    let s = (bs.open_protocol)(
        h,
        &mut guid(I as u32),
        &mut data,
        a,
        h,
        OPEN_PROTOCOL_BY_DRIVER,
    );
    if s != Status::SUCCESS {
        return s;
    }
    PARC = data.cast();
    if (*PARC).h[I] != h || poser(bs, PARC, I + 1) != Status::SUCCESS {
        return Status::DEVICE_ERROR;
    }
    if I == 1
        && (bs.open_protocol)(
            (*PARC).h[3],
            &mut guid(3),
            &mut data,
            a,
            (*PARC).h[3],
            OPEN_PROTOCOL_BY_DRIVER,
        ) != Status::SUCCESS
    {
        return Status::DEVICE_ERROR;
    }
    (bs.open_protocol)(
        h,
        &mut guid(I as u32),
        &mut data,
        a,
        (*PARC).h[I + 1],
        OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
    )
}
unsafe extern "efiapi" fn stop(_: *mut Binding, h: Handle, n: usize, child: *mut Handle) -> Status {
    let s = retirer(h, n, child);
    let _ = writeln!(Trace, "STOP {n} {}", s.as_usize());
    s
}
unsafe fn retirer(h: Handle, n: usize, child: *mut Handle) -> Status {
    let bs = &*BS;
    let a = B.driver_binding_handle;
    if I != 1 || PARC.is_null() || h != (*PARC).h[1] {
        return Status::DEVICE_ERROR;
    }

    if n == 1 && !child.is_null() && *child == (*PARC).h[2] {
        (*PARC).stops[0] += 1;
        if (bs.close_protocol)(h, &mut guid(1), a, *child) != Status::SUCCESS {
            return Status::DEVICE_ERROR;
        }
        return (bs.uninstall_protocol_interface)(*child, &mut guid(2), PARC.cast());
    }
    if n != 0 {
        return Status::DEVICE_ERROR;
    }
    (*PARC).stops[1] += 1;
    if (*PARC).cas == 1 {
        return Status::DEVICE_ERROR;
    }
    let x = (*PARC).h[3];
    if (*PARC).cas != 2 && (bs.close_protocol)(x, &mut guid(3), a, x) != Status::SUCCESS {
        return Status::DEVICE_ERROR;
    }
    (bs.close_protocol)(h, &mut guid(1), a, h)
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    if !labo() {
        return Status::UNSUPPORTED;
    }
    BS = (*st).boot_services;
    B.image_handle = image;
    B.driver_binding_handle = image;
    let mut h = image;
    ((*BS).install_protocol_interface)(
        &mut h,
        &mut driver_binding::PROTOCOL_GUID.clone(),
        NATIVE_INTERFACE,
        (&raw mut B).cast(),
    )
}
