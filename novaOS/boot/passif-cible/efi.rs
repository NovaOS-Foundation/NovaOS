// SPDX-License-Identifier: MIT
#![no_std]
#![no_main]
mod console;
mod roles_dependances;
mod transport;
use core::fmt::Write;
use novapassif::*;
use r_efi::efi;

#[unsafe(no_mangle)]
pub unsafe extern "efiapi" fn efi_main(
    image: efi::Handle,
    st: *mut efi::SystemTable,
) -> efi::Status {
    // SAFETY: table et services fournis à l'entrée de l'application UEFI x64.
    unsafe {
        let mut w = console::Ecran((*st).con_out);
        if writeln!(w, "\nNOVAOS P25-1 PASSIF / ARRET DEMANDE APRES 90 S").is_ok() {
            let r = transport::relever(|releve| {
                let mut suivi = roles_dependances::Suivi::neuf();
                let mut bus =
                    transport::Efi::nouveau(&*(*st).boot_services, image, releve, &mut suivi);
                let resultat = observer(&mut bus);
                // Le format historique ne transporte pas ce diagnostic privé.
                core::hint::black_box(suivi.terminer());
                resultat
            });
            if afficher(&mut w, r).is_err() {
                let _ = writeln!(w, "STOP ECRAN");
            }
        }
        console::terminer(st, 90)
    }
}
