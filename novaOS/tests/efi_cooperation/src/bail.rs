// SPDX-License-Identifier: MIT
//! Contrat interne aux deux PE de laboratoire. Rappels synchrones, un BSP.
use r_efi::efi::*;
pub const BASE: u64 = 0x0600_0000;
pub const PAGE: u64 = BASE + 4096;
pub const LOT: u64 = 17;
#[repr(C)]
pub struct Site {
    pub h: [Handle; 4], // cible, autre parent, enfant partagé, interface annexe
    pub agents: [Handle; 2],
    pub cas: u32,
    pub point: unsafe extern "efiapi" fn(u32),
    pub fiche_rendue: unsafe extern "efiapi" fn(),
    pub rendre: unsafe extern "efiapi" fn(u64, u64) -> Status,
}
pub fn id(i: usize) -> Guid {
    Guid::from_fields(
        0xd547b290 + i as u32,
        0x927c,
        0x42c8,
        0xa9,
        0x11,
        &[1, 8, 2, 7, 9, 3],
    )
}
