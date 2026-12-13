// SPDX-License-Identifier: MIT
//! Titulaire de contrôle privé. Aucun descripteur réseau ou de stockage.
#![no_std]
#![no_main]
#[allow(dead_code)]
#[path = "storage/runtime.rs"]
mod runtime;
use runtime::*;

fn essayer() -> Result<()> {
    let pid = value(call(PROCESS_ID, 0, 0, 0))?;
    let cs: u16;
    // Sûreté : lecture du seul sélecteur courant, sans accès mémoire.
    unsafe {
        core::arch::asm!("mov {0:x}, cs", out(reg) cs, options(nomem, nostack, preserves_flags))
    }
    let niveau = u64::from(cs & 3);
    if niveau != 3 || pid == 0 {
        return Err(DENIED);
    }
    let cle = value(call(IPC_BOOTSTRAP, 0, 0, 0))?;
    if !matches!(receive_for(cle, 0), Err(DENIED)) {
        return Err(BAD_ARGUMENT);
    }
    let mut annonce = [0; 16];
    annonce[..8].copy_from_slice(&pid.to_le_bytes());
    annonce[8..].copy_from_slice(&niveau.to_le_bytes());
    send_frame(cle, 1, &annonce, 0, false)?;
    // La suppression de la racine retire aussi le canal d'amorçage.
    // Borne de défaillance du banc, indépendante des résultats du stockage.
    for _ in 0..1_000_000 {
        call(THREAD_YIELD, 0, 0, 0);
        match value(call(IPC_BOOTSTRAP, 0, 0, 0)) {
            Err(DENIED) => return Ok(()),
            Ok(k) if k == cle => (),
            _ => return Err(BAD_ARGUMENT),
        }
    }
    Err(TIMED_OUT)
}

#[unsafe(no_mangle)]
pub extern "C" fn run() -> ! {
    exit(essayer().err().unwrap_or(OK))
}
