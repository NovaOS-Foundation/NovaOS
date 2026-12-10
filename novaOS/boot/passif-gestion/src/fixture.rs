// SPDX-License-Identifier: MIT
//! Réservé au banc TCG sans carte réseau. Publie des relations artificielles
//! dans la vraie base de handles OVMF puis lance le PE livré, inchangé.
#![no_std]
#![no_main]
use core::{ffi::c_void as C, ptr::null_mut as nul};
use r_efi::{
    efi::*,
    protocols::{block_io, device_path, driver_binding as d, pci_io as p},
};
type P = *mut p::Protocol;
type V = *mut C;
const CAS: u8 = env!("CAS").as_bytes()[0];
const AUX: Guid = Guid::from_fields(0xa0171001, 0x2435, 0x4ab0, 0x88, 0x28, &[1, 2, 3, 4, 5, 6]);
const ROOT: Guid = Guid::from_fields(
    0x2f707ebb,
    0x4a1a,
    0x11d4,
    0x9a,
    0x38,
    &[0, 0x90, 0x27, 0x3f, 0xc1, 0x4d],
);
macro_rules! refus{($n:ident,$($t:ty),*)=>{unsafe extern "efiapi" fn $n($(_:$t),*)->Status{Status::UNSUPPORTED}}}
refus!(poll, P, p::Width, u8, u64, u64, u64, u64, *mut u64);
refus!(io, P, p::Width, u8, u64, usize, V);
refus!(config, P, p::Width, u32, usize, V);
refus!(copy, P, p::Width, u8, u64, u8, u64, usize);
refus!(map, P, p::Operation, V, *mut usize, *mut u64, *mut V);
refus!(unmap, P, V);
refus!(
    alloc,
    P,
    AllocateType,
    MemoryType,
    usize,
    *mut V,
    p::Attribute
);
refus!(free, P, usize, V);
refus!(flush, P);
refus!(
    attr,
    P,
    p::AttributeOperation,
    p::Attribute,
    *mut p::Attribute
);
refus!(get, P, u8, *mut p::Attribute, *mut V);
refus!(set, P, p::Attribute, u8, *mut u64, *mut u64);
refus!(start, *mut d::Protocol, Handle, *mut device_path::Protocol);
refus!(stop, *mut d::Protocol, Handle, usize, *mut Handle);
unsafe extern "efiapi" fn location(
    _: P,
    s: *mut usize,
    b: *mut usize,
    x: *mut usize,
    f: *mut usize,
) -> Status {
    (*s, *b, *x, *f) = if CAS == b'M' {
        (0, 3, 0, 0)
    } else {
        (0, 0, 31, 6)
    };
    Status::SUCCESS
}
unsafe extern "efiapi" fn lire(_: P, w: p::Width, o: u32, n: usize, v: V) -> Status {
    if n != 1 || w != p::WIDTH_UINT32 || v.is_null() {
        return Status::UNSUPPORTED;
    }
    let m = CAS == b'M';
    v.cast::<u32>().write_unaligned(match o {
        0 if m => 0xe0a11969,
        0 => 0x15fc8086,
        8 if m => 0x02000010,
        8 => 0x02000020,
        12 => 0,
        44 if CAS == b'Y' => 0x0001ffee,
        44 if m => 0x115a1462,
        44 => 0x00013100,
        _ => return Status::UNSUPPORTED,
    });
    Status::SUCCESS
}
static mut NIC: p::Protocol = p::Protocol {
    poll_mem: poll,
    poll_io: poll,
    mem: p::Access {
        read: io,
        write: io,
    },
    io: p::Access {
        read: io,
        write: io,
    },
    pci: p::ConfigAccess {
        read: lire,
        write: config,
    },
    copy_mem: copy,
    map,
    unmap,
    allocate_buffer: alloc,
    free_buffer: free,
    flush,
    get_location: location,
    attributes: attr,
    get_bar_attributes: get,
    set_bar_attributes: set,
    rom_size: 0,
    rom_image: nul(),
};
static mut AGENTS: [d::Protocol; 2] = [const {
    d::Protocol {
        supported: start,
        start,
        stop,
        version: 0x252,
        image_handle: nul(),
        driver_binding_handle: nul(),
    }
}; 2];
fn ok(s: Status) {
    assert!(s == Status::SUCCESS)
}
unsafe fn premier(b: &BootServices, mut g: Guid) -> Handle {
    let mut p = nul();
    let mut n = 0;
    ok((b.locate_handle_buffer)(
        BY_PROTOCOL,
        &mut g,
        nul(),
        &mut n,
        &mut p,
    ));
    assert!(n > 0);
    let h = *p;
    ok((b.free_pool)(p.cast()));
    h
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    loop {
        core::hint::spin_loop()
    }
}
#[no_mangle]
pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
    let cpu = core::arch::x86_64::__cpuid(0x40000000);
    if [cpu.ebx, cpu.ecx, cpu.edx] != [0x54474354, 0x43544743, 0x47435447] {
        return Status::UNSUPPORTED;
    }
    let b = &*(*st).boot_services;
    let poser = |mut g: Guid, p: V| {
        let mut h = nul();
        ok((b.install_protocol_interface)(
            &mut h,
            &mut g,
            NATIVE_INTERFACE,
            p,
        ));
        h
    };
    let agent = |i: usize| {
        let p = &raw mut AGENTS[i];
        (*p).image_handle = image;
        let h = poser(d::PROTOCOL_GUID, p.cast());
        (*p).driver_binding_handle = h;
        h
    };
    let ouvrir = |h, mut g: Guid, a, c, t| {
        let mut p = nul();
        ok((b.open_protocol)(h, &mut g, &mut p, a, c, t))
    };
    let nic = poser(p::PROTOCOL_GUID, (&raw mut NIC).cast());
    let enfant = poser(AUX, (&raw mut NIC).cast());
    let a = agent(0);
    // Relation de test sur la racine virtuelle. Aucun appel de son interface.
    ouvrir(
        premier(b, ROOT),
        ROOT,
        a,
        nic,
        OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
    );
    ouvrir(nic, p::PROTOCOL_GUID, a, nic, OPEN_PROTOCOL_BY_DRIVER);
    ouvrir(
        nic,
        p::PROTOCOL_GUID,
        a,
        enfant,
        OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
    );
    if CAS == b'M' {
        let autre = agent(1);
        let aux = poser(AUX, (&raw mut NIC).cast());
        ouvrir(aux, AUX, autre, aux, OPEN_PROTOCOL_BY_DRIVER);
        ouvrir(
            aux,
            AUX,
            autre,
            premier(b, block_io::PROTOCOL_GUID),
            OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
        );
        let second = poser(AUX, (&raw mut NIC).cast());
        ouvrir(
            nic,
            p::PROTOCOL_GUID,
            a,
            second,
            OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
        );
    }
    #[cfg(feature = "complement")]
    if CAS == b'D' {
        // Relations artificielles. Deux agents d'une même image, un lien
        // sortant vers un marqueur de stockage du banc, sans appel au bloc.
        let autre = agent(1);
        ouvrir(enfant, AUX, autre, enfant, OPEN_PROTOCOL_BY_DRIVER);
        for i in 0..640 {
            let h = poser(AUX, (&raw mut NIC).cast());
            ouvrir(h, AUX, a, h, OPEN_PROTOCOL_GET_PROTOCOL);
            ouvrir(h, AUX, image, h, OPEN_PROTOCOL_GET_PROTOCOL);
            if i < 45 {
                ouvrir(enfant, AUX, autre, h, OPEN_PROTOCOL_BY_CHILD_CONTROLLER);
            }
        }
        let partage = poser(AUX, (&raw mut NIC).cast());
        ouvrir(
            partage,
            AUX,
            autre,
            premier(b, block_io::PROTOCOL_GUID),
            OPEN_PROTOCOL_BY_CHILD_CONTROLLER,
        );
    }
    if CAS == b'X' {
        poser(p::PROTOCOL_GUID, (&raw mut NIC).cast());
    }
    let pe = include_bytes!(env!("OBS"));
    let mut h = nul();
    ok((b.load_image)(
        false.into(),
        image,
        nul(),
        pe.as_ptr() as V,
        pe.len(),
        &mut h,
    ));
    let _ = (b.start_image)(h, nul(), nul());
    ((*(*st).runtime_services).reset_system)(RESET_SHUTDOWN, Status::ABORTED, 0, nul());
    Status::ABORTED
}
