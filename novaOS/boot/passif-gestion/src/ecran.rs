// SPDX-License-Identifier: MIT
use core::fmt;
use r_efi::efi;

// ASCII court pour les consoles 80x25. Aucune modification du mode vidéo.
pub struct Ecran(pub *mut r_efi::protocols::simple_text_output::Protocol);
impl fmt::Write for Ecran {
    fn write_str(&mut self, s: &str) -> fmt::Result {
        if self.0.is_null() {
            return Err(fmt::Error);
        }
        for part in s.as_bytes().chunks(64) {
            let mut texte = [0u16; 129];
            let mut i = 0;
            for &c in part {
                if c == 10 {
                    texte[i] = 13;
                    i += 1
                } else if !(32..127).contains(&c) {
                    return Err(fmt::Error);
                }
                texte[i] = c as u16;
                i += 1;
            }
            // SAFETY: ConOut UEFI reste valide avant toute sortie des services.
            if unsafe { ((*self.0).output_string)(self.0, texte.as_mut_ptr()) }
                != efi::Status::SUCCESS
            {
                return Err(fmt::Error);
            }
        }
        Ok(())
    }
}
