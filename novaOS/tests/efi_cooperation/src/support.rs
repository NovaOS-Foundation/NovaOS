// SPDX-License-Identifier: MIT
//! Support GPT immuable du seul banc TCG. Aucun maître PCI de stockage.
//! Les blocs nuls ne sont pas embarqués. Les adresses de prêt ne sont
//! jamais des adresses du support. Aucun accès à un disque de l'hôte.
use super::*;
use core::ffi::c_void;
use r_efi::protocols::{block_io as io, simple_file_system};
const SIZE: usize = 68 << 20;
static DATA: &[u8] = include_bytes!(env!("BLOCS"));
static MEDIA: io::Media = io::Media {
    media_id: 1,
    removable_media: false,
    media_present: true,
    logical_partition: false,
    read_only: true,
    write_caching: false,
    block_size: 512,
    io_align: 1,
    last_block: (SIZE / 512 - 1) as u64,
    lowest_aligned_lba: 0,
    logical_blocks_per_physical_block: 1,
    optimal_transfer_length_granularity: 1,
};
extern "efiapi" fn reset(_: *mut io::Protocol, _: Boolean) -> Status {
    Status::SUCCESS
}
extern "efiapi" fn flush(_: *mut io::Protocol) -> Status {
    Status::SUCCESS
}
extern "efiapi" fn ecrire(
    _: *mut io::Protocol,
    _: u32,
    _: u64,
    _: usize,
    _: *mut c_void,
) -> Status {
    Status::WRITE_PROTECTED
}
extern "efiapi" fn lire(
    _: *mut io::Protocol,
    id: u32,
    lba: u64,
    n: usize,
    p: *mut c_void,
) -> Status {
    if id != 1 {
        return Status::MEDIA_CHANGED;
    }
    if n % 512 != 0 {
        return Status::BAD_BUFFER_SIZE;
    }
    if n == 0 {
        return Status::SUCCESS;
    }
    let Some(off) = (lba as usize).checked_mul(512) else {
        return Status::INVALID_PARAMETER;
    };
    if p.is_null() || off.checked_add(n).is_none_or(|x| x > SIZE) {
        return Status::INVALID_PARAMETER;
    }
    let mut i = 0;
    while i < n {
        let x = off + i;
        let k = x / 4096 * 4;
        let page = u32::from_le_bytes(DATA[k..k + 4].try_into().unwrap()) as usize;
        let j = x % 4096;
        let len = (4096 - j).min(n - i);
        unsafe {
            let dest = p.cast::<u8>().add(i);
            if page == 0 {
                ptr::write_bytes(dest, 0, len)
            } else {
                let pos = SIZE / 1024 + (page - 1) * 4096 + j;
                ptr::copy_nonoverlapping(DATA[pos..pos + len].as_ptr(), dest, len)
            }
        }
        i += len;
    }
    Status::SUCCESS
}
static mut ESP: Handle = null_mut();
pub unsafe fn monter(bs: &BootServices) {
    let mut h = null_mut();
    let io = Box::into_raw(Box::new(io::Protocol {
        revision: io::REVISION3,
        media: &MEDIA,
        reset,
        read_blocks: lire,
        write_blocks: ecrire,
        flush_blocks: flush,
    }));
    let dp = Box::into_raw(Box::new([
        1u8, 4, 20, 0, 0x45, 0x23, 0xac, 0x78, 0x31, 0x82, 0x40, 0x11, 0x88, 0x14, 0xb0, 0x03, 0,
        0, 0, 1, 0x7f, 0xff, 4, 0,
    ]));
    assert_eq!(
        (bs.install_protocol_interface)(
            &mut h,
            &mut device_path::PROTOCOL_GUID.clone(),
            NATIVE_INTERFACE,
            dp.cast()
        ),
        Status::SUCCESS
    );
    assert_eq!(
        (bs.install_protocol_interface)(
            &mut h,
            &mut io::PROTOCOL_GUID.clone(),
            NATIVE_INTERFACE,
            io.cast()
        ),
        Status::SUCCESS
    );
    assert_eq!(
        (bs.connect_controller)(h, null_mut(), null_mut(), true.into()),
        Status::SUCCESS
    );
    let mut n = 0;
    let mut files = null_mut();
    assert_eq!(
        (bs.locate_handle_buffer)(
            BY_PROTOCOL,
            &mut simple_file_system::PROTOCOL_GUID.clone(),
            null_mut(),
            &mut n,
            &mut files
        ),
        Status::SUCCESS
    );
    assert!(n > 0 && n <= 3);
    for &f in core::slice::from_raw_parts(files, n) {
        let p = protocol(bs, Some(f), device_path::PROTOCOL_GUID)
            .unwrap()
            .cast::<u8>();
        if *p == 1
            && *p.add(1) == 4
            && *p.add(2) == 20
            && *p.add(3) == 0
            && core::slice::from_raw_parts(p, 20) == &(&*dp)[..20]
            && *p.add(20) == 4
            && *p.add(21) == 1
            && ptr::read_unaligned(p.add(24).cast::<u32>()) == 1
        {
            assert!(ESP.is_null());
            ESP = f;
        }
    }
    assert!(!ESP.is_null());
    assert_eq!((bs.free_pool)(files.cast()), Status::SUCCESS);
    log!("SUPPORT RAM LECTURE_SEULE {}", n);
}
pub unsafe fn partition() -> Handle {
    ESP
}
