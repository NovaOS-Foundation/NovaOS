// SPDX-License-Identifier: MIT
//! Protocole privé du banc mono-CPU. Aucun GUID PCI, réseau ou stockage.
use core::{ffi::c_void, fmt::Write};
use r_efi::efi::*;
pub fn guid(i: u32) -> Guid {
    Guid::from_fields(
        0xd547b220 + i,
        0x927c,
        0x42c8,
        0xa9,
        0x11,
        &[1, 8, 2, 7, 9, 3],
    )
}
#[repr(C)]
pub struct Parc {
    pub h: [Handle; 4],
    pub cas: u32,
    pub stops: [u32; 2],
}
pub struct Trace;
impl Write for Trace {
    fn write_str(&mut self, s: &str) -> core::fmt::Result {
        for x in s.bytes() {
            unsafe { core::arch::asm!("out dx,al",in("dx")0xe9u16,in("al")x) }
        }
        Ok(())
    }
}
pub fn labo() -> bool {
    let c = core::arch::x86_64::__cpuid(0x40000000);
    [c.ebx, c.ecx, c.edx] == [0x54474354, 0x43544743, 0x47435447]
}
pub fn fin(x: u32) -> ! {
    if labo() {
        unsafe { core::arch::asm!("out dx,eax",in("dx")0xf4u16,in("eax")x) }
    }
    loop {
        core::hint::spin_loop()
    }
}
#[panic_handler]
fn panique(i: &core::panic::PanicInfo) -> ! {
    if labo() {
        let _ = writeln!(Trace, "PANIC {i}");
    }
    fin(31)
}
pub unsafe fn poser(bs: &BootServices, p: *mut Parc, i: usize) -> Status {
    (bs.install_protocol_interface)(
        &mut (*p).h[i],
        &mut guid(i as u32),
        NATIVE_INTERFACE,
        p as *mut c_void,
    )
}
