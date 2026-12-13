// SPDX-License-Identifier: MIT
//! Témoin de démarrage du seul Q35. L'appelant a vérifié le profil privé.
//! Ne suit aucun pointeur de BAR. Les adresses de périphérique restent
//! des entiers. Les seuls pointeurs consultés viennent des services EFI.
use super::liaison::dxe::{Gcd, ObservationDxe};
use core::{ffi::c_void, mem::size_of, ptr::null_mut, slice};
use r_efi::efi::{self, BootServices, Guid, Handle, Status, SystemTable};

mod agents;
mod gcd;
mod pci;
mod utilisateurs;

type R<T> = Result<T, (u64, u64)>;
const INCONNU: u64 = u64::MAX;

fn exiger(condition: bool, etape: u64) -> R<()> {
    condition.then_some(()).ok_or((etape, INCONNU))
}

fn succes(s: Status, etape: u64) -> R<()> {
    (s == Status::SUCCESS)
        .then_some(())
        .ok_or((etape, s.as_usize() as u64))
}

// Même séparation code/données que nova_disponible de ressources_mmio.h.
// La couverture est vérifiée sur l'intégralité de la plage demandée.
struct Carte<'a> {
    brute: &'a [u8],
    pas: usize,
}

impl Carte<'_> {
    fn couvre(&self, p: usize, n: usize, code: bool) -> bool {
        let Some(z) = p.checked_add(n) else {
            return false;
        };
        if p == 0 || n == 0 || n > isize::MAX as usize {
            return false;
        }
        let mut vu = false;
        for d in self.brute.chunks_exact(self.pas) {
            // Le pas a été contrôlé avant l'emprunt. Aucune hypothèse
            // d'alignement ni de pas égal à la taille C.
            let d = unsafe { d.as_ptr().cast::<efi::MemoryDescriptor>().read_unaligned() };
            let b = d.physical_start;
            let Some(fin) = d
                .number_of_pages
                .checked_mul(4096)
                .and_then(|n| b.checked_add(n))
            else {
                return false;
            };
            if b % 4096 != 0 || b == fin {
                return false;
            }
            if b >= z as u64 || fin <= p as u64 {
                continue;
            }
            let permis = match d.r#type {
                efi::BOOT_SERVICES_CODE | efi::RUNTIME_SERVICES_CODE => {
                    !code || d.attribute & efi::MEMORY_XP == 0
                }
                efi::BOOT_SERVICES_DATA
                | efi::RUNTIME_SERVICES_DATA
                | efi::LOADER_DATA
                | efi::ACPI_RECLAIM_MEMORY
                | efi::ACPI_MEMORY_NVS => !code,
                _ => false,
            };
            if vu || !permis || b > p as u64 || fin < z as u64 || d.attribute & efi::MEMORY_RP != 0
            {
                return false;
            }
            vu = true;
        }
        vu
    }

    // L'appelant précise un champ de type T de l'interface EFI en cours.
    // Les handles sont opaques. Aucune adresse de la carte PCI ne passe ici.
    unsafe fn lire<T: Copy>(&self, p: *const T, etape: u64) -> R<T> {
        exiger(self.couvre(p.addr(), size_of::<T>(), false), etape)?;
        Ok(p.read_unaligned())
    }

    // T est la signature EFIAPI de la méthode convenue à cet offset.
    // Contrôler l'adresse avant même de former le pointeur de fonction.
    unsafe fn methode<T: Copy>(&self, table: *const c_void, offset: usize, etape: u64) -> R<T> {
        let p = table.wrapping_byte_add(offset);
        let cible = self.lire(p.cast::<*const c_void>(), etape)?;
        exiger(
            size_of::<T>() == size_of::<usize>() && self.couvre(cible.addr(), 1, true),
            etape,
        )?;
        // Conserver la cible lue, sans relecture indirecte de la table.
        Ok((&raw const cible).cast::<T>().read_unaligned())
    }
}

// Le tampon est réutilisé avant les deux cartes destinées aux pages NVS.
// En cas de manque de place, BUFFER_TOO_SMALL reste observable sans repli.
unsafe fn carte<'a>(bs: &BootServices, tampon: &'a mut [u64], etape: u64) -> R<Carte<'a>> {
    let budget = core::mem::size_of_val(tampon);
    exiger(budget != 0 && budget <= super::amont_carte::BUDGET, etape)?;
    tampon.fill(0);
    let p = tampon.as_mut_ptr();
    let (mut taille, mut cle, mut pas, mut version) = (budget, 0, 0, 0);
    succes(
        (bs.get_memory_map)(&mut taille, p.cast(), &mut cle, &mut pas, &mut version),
        etape,
    )?;
    exiger(
        taille != 0
            && taille <= budget
            && version == efi::MEMORY_DESCRIPTOR_VERSION
            && (size_of::<efi::MemoryDescriptor>()..=256).contains(&pas)
            && pas % 8 == 0
            && taille % pas == 0,
        etape,
    )?;
    Ok(Carte {
        brute: slice::from_raw_parts(p.cast(), taille),
        pas,
    })
}

unsafe fn examiner(
    st: &SystemTable,
    profil: pci::Profil,
    tampon: &mut [u64],
    o: &mut ObservationDxe,
    mut suivi: Option<&mut utilisateurs::Suivi>,
) -> R<()> {
    exiger(!st.boot_services.is_null(), 1)?;
    if let pci::Profil::Disque(disque) = profil {
        exiger(!disque.is_null(), 1)?;
    }
    let bs = &*st.boot_services;
    let cible = pci::identifier(bs, profil, tampon, o, suivi.as_deref_mut())?;
    cible.ressources(bs, tampon, o)?;
    let m = carte(bs, tampon, 15)?;
    let detenteurs = gcd::observer(st, &m, &cible, o)?;
    cible.reverifier(&m, o)?;
    if let Some(s) = suivi {
        s.apres(bs, tampon, detenteurs);
    }
    Ok(())
}

unsafe fn collecter(
    st: &SystemTable,
    profil: pci::Profil,
    tampon: &mut [u64],
    suivi: Option<&mut utilisateurs::Suivi>,
) -> ObservationDxe {
    let mut o = ObservationDxe::default();
    (o.etape, o.statut) = match examiner(st, profil, tampon, &mut o, suivi) {
        Ok(()) => (100, 0),
        Err(arret) => arret,
    };
    o
}

/// # Safety
/// Depuis le PE privé mono-BSP, avant StartImage. Table système, services
/// de Boot, handle du volume chargé et tampon exclusif valides pour la durée
/// de l'appel. Le matériel représenté n'acquiert aucun droit par ce relevé.
#[cfg_attr(test, allow(dead_code))]
pub unsafe fn observer(st: &SystemTable, disque: Handle, tampon: &mut [u64]) -> ObservationDxe {
    collecter(st, pci::Profil::Disque(disque), tampon, None)
}

/// # Safety
/// Mêmes préconditions que pour observer. Image est le handle du PE
/// appelant, conservé par le chargeur pendant tout le relevé.
#[cfg_attr(test, allow(dead_code))]
pub unsafe fn observer_ouverts(
    st: &SystemTable,
    disque: Handle,
    image: Handle,
    tampon: &mut [u64],
) -> (ObservationDxe, crate::liaison::ouvertures::Ouverts) {
    let mut suivi = utilisateurs::Suivi::nouveau(image);
    let o = collecter(st, pci::Profil::Disque(disque), tampon, Some(&mut suivi));
    (o, suivi.terminer(&o))
}

/// # Safety
/// Depuis le PE privé Q35 à la demande AGT001 avant StartImage. Le PE
/// conserve son handle, la table de Boot et l'usage exclusif du tampon.
/// La sélection de la fonction réseau ne dépend pas du volume d'amorçage.
#[cfg_attr(test, allow(dead_code))]
pub unsafe fn observer_agents(
    st: &SystemTable,
    image: Handle,
    tampon: &mut [u64],
) -> (
    ObservationDxe,
    crate::liaison::ouvertures::Ouverts,
    crate::liaison::agents::Agents,
) {
    let mut suivi = utilisateurs::Suivi::nouveau(image);
    let o = collecter(st, pci::Profil::Ethernet, tampon, Some(&mut suivi));
    let ouverts = suivi.terminer(&o);
    let liens = agents::relever(st, tampon, &mut suivi, &ouverts);
    (o, ouverts, liens)
}

#[cfg(test)]
fn page_test(base: usize, genre: u32, attributs: u64) -> [u8; 48] {
    super::amont_carte::segment((base as u64) & !4095, 1, genre, attributs)
}

#[test]
fn plages_efi_entieres_et_code_separe_des_donnees() {
    let a = page_test(4096, efi::BOOT_SERVICES_DATA, efi::MEMORY_XP);
    let b = page_test(8192, efi::BOOT_SERVICES_CODE, 0);
    let c = page_test(12288, efi::BOOT_SERVICES_CODE, efi::MEMORY_XP);
    let d = page_test(16384, efi::LOADER_DATA, efi::MEMORY_RP);
    let brute = [a, b, c, d].concat();
    let m = Carte {
        brute: &brute,
        pas: 48,
    };
    assert!(m.couvre(4096, 4096, false));
    assert!(!m.couvre(4096, 1, true));
    assert!(!m.couvre(8191, 2, false));
    assert!(m.couvre(8192, 1, true));
    assert!(!m.couvre(12288, 1, true));
    assert!(!m.couvre(16384, 1, false));
    assert!(!m.couvre(usize::MAX, 1, false));
    let double = [a, a].concat();
    assert!(!(Carte {
        brute: &double,
        pas: 48
    })
    .couvre(4096, 1, false));
    assert_eq!(
        succes(Status::UNSUPPORTED, 10),
        Err((10, Status::UNSUPPORTED.as_usize() as u64))
    );
}
