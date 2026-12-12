// SPDX-License-Identifier: MIT
//! Titulaire de test du domaine fermé. La table du noyau reste la seule
//! autorité du titre SEND. Ce programme n'émet aucune commande de carte.
#![no_std]
#![no_main]

#[cfg(not(all(oem_ferme_ram, target_arch = "x86_64", target_os = "none")))]
compile_error!("Le témoin de remise fermée exige le profil privé x86_64 invité");

#[allow(dead_code)]
#[path = "../../user/ethernet/canal.rs"]
mod canal;
#[allow(dead_code)]
#[path = "../../user/storage/runtime.rs"]
mod runtime;

use runtime::*;

// Borne du banc contre un superviseur absent. Les deux attentes portent
// exclusivement sur les mots de synchronisation de la page du témoin.
fn attendre(index: usize) {
    for _ in 0..1_000_000 {
        match config(index) {
            1 => return,
            0 if call(THREAD_YIELD, 0, 0, 0).status == OK => {}
            _ => exit(41),
        }
    }
    exit(42)
}

#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    attendre(0);
    let cle = config(1);
    let pid = config(2);
    let cs: u16;
    // Lecture du sélecteur courant, sans accès mémoire ni changement de niveau.
    unsafe {
        core::arch::asm!("mov {0:x}, cs", out(reg) cs, options(nomem, nostack, preserves_flags))
    }
    if cs & 3 != 3 || pid == 0 || value(call(PROCESS_ID, 0, 0, 0)) != Ok(pid) {
        exit(43);
    }
    if cle == 0 || receive_for(cle, 0).err() != Some(DENIED) {
        exit(44);
    }
    if config(3) != 0 || config(4) != 0 {
        exit(45);
    }
    // Le superviseur attend cette marque avant de provoquer une révocation ou
    // d'ordonner la sortie. Aucun droit n'est déduit de sa valeur.
    canal::mark(3, u64::from(cs & 3));
    attendre(4);
    exit(OK)
}
