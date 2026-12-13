// SPDX-License-Identifier: MIT
#![no_std]
#![no_main]
mod console;
mod fixture;
mod roles_dependances;
mod transport;

// Sur le seul LPC virtuel Q35, exercer aussi les services de rattachement
// du même adaptateur. Ne transférer aucune valeur à la fixture des deux PC.
fn q35(b: &mut impl Bus) -> R<()> {
    let h = b.trouver()?;
    if h[LPC] == 0 || b.lire(LPC, 0)? != 0x29188086 {
        return Err(Erreur("Q35", 0));
    }
    let r = b.racine(LPC)?;
    let o = b.ouverts(LPC)?;
    if r.lignes != 1
        || r.total == 0
        || b.trouver()? != h
        || b.racine(LPC)? != r
        || b.ouverts(LPC)? != o
    {
        return Err(Erreur("RACINE Q35", 0));
    }
    Ok(())
}

use core::fmt::Write;
use novapassif::*;
use r_efi::efi;

#[unsafe(no_mangle)]
pub unsafe extern "efiapi" fn efi_main(
    image: efi::Handle,
    st: *mut efi::SystemTable,
) -> efi::Status {
    // SAFETY: application témoin réservée à OVMF, services de démarrage actifs.
    unsafe {
        let mut w = console::Ecran((*st).con_out);
        writeln!(w, "LAB Q35 SEUL").unwrap();
        let r = transport::relever(|releve| {
            let mut suivi = roles_dependances::Suivi::neuf();
            let mut bus = transport::Efi::nouveau(&*(*st).boot_services, image, releve, &mut suivi);
            let resultat = q35(&mut bus);
            // Le format historique ne transporte pas ce diagnostic privé.
            core::hint::black_box(suivi.terminer());
            resultat
        });
        if let Err(e) = r {
            writeln!(w, "STOP LAB {:?}", e).unwrap();
            console::terminer(st, 5)
        }
        writeln!(w, "Q35 LPC 29188086 / RACINE UNIQUE").unwrap();
        for mut b in [
            fixture::Modele(true, 0x84410001, 0),
            fixture::Modele(false, 0xf08, 0x2000),
        ] {
            writeln!(w, "LAB UNIQUEMENT / DONNEES FICTIVES").unwrap();
            afficher(&mut w, observer(&mut b)).unwrap();
        }
        writeln!(w, "FIN LAB FICTIF").unwrap();
        console::terminer(st, 5)
    }
}
