// SPDX-License-Identifier: MIT
//! Validation de la carte réellement lue par l'application EFI.
//! Le chargeur suivant peut encore l'altérer. Aucune clé de sortie n'en est déduite.
use r_efi::efi;

// Même budget de travail que le relais de coopération EFI (65 536 u64).
// Le dépassement interdit l'émission, sans troncature ni essai supplémentaire.
pub const BUDGET: usize = 65536 * 8;

pub fn paire(carte: &[u8], pas: usize, version: u32, base: u64) -> bool {
    couverture(carte, pas, version, base).is_some()
        && base
            .checked_add(4096)
            .is_some_and(|page| couverture(carte, pas, version, page).is_some())
}

fn couverture(carte: &[u8], pas: usize, version: u32, page: u64) -> Option<efi::MemoryDescriptor> {
    let fin = page.checked_add(4096)?;
    if page == 0
        || page % 4096 != 0
        || version != efi::MEMORY_DESCRIPTOR_VERSION
        || !(core::mem::size_of::<efi::MemoryDescriptor>()..=256).contains(&pas)
        || pas % 8 != 0
        || carte.is_empty()
        || carte.len() > BUDGET
        || carte.len() % pas != 0
    {
        return None;
    }
    let mut nvs = None;
    for entree in carte.chunks_exact(pas) {
        // Le pas a été validé. La structure ne contient que des champs entiers.
        let d = unsafe {
            entree
                .as_ptr()
                .cast::<efi::MemoryDescriptor>()
                .read_unaligned()
        };
        let debut = d.physical_start;
        let borne = debut.checked_add(d.number_of_pages.checked_mul(4096)?)?;
        if debut % 4096 != 0 || debut == borne {
            return None;
        }
        if debut < fin && page < borne {
            if debut > page
                || borne < fin
                || d.r#type != efi::ACPI_MEMORY_NVS
                || d.attribute & (efi::MEMORY_RP | efi::MEMORY_RO | efi::MEMORY_RUNTIME) != 0
                || nvs.is_some()
            {
                return None;
            }
            nvs = Some(d);
        }
    }
    nvs
}

#[cfg(test)]
mod tests {
    use super::*;
    const PAGE: u64 = 0x06100000;

    fn segment(base: u64, pages: u64, genre: u32, attributs: u64) -> [u8; 48] {
        let mut d = [0; 48];
        d[0..4].copy_from_slice(&genre.to_le_bytes());
        d[8..16].copy_from_slice(&base.to_le_bytes());
        d[24..32].copy_from_slice(&pages.to_le_bytes());
        d[32..40].copy_from_slice(&attributs.to_le_bytes());
        d
    }

    #[test]
    fn couverture_unique_avec_voisins() {
        let r = [
            segment(PAGE + 4096, 1, efi::LOADER_DATA, 0),
            segment(PAGE - 4096, 2, efi::ACPI_MEMORY_NVS, 0xf),
            segment(PAGE - 8192, 1, efi::LOADER_DATA, 0),
        ]
        .concat();
        let d = couverture(&r, 48, 1, PAGE).unwrap();
        assert_eq!(
            (d.physical_start, d.number_of_pages, d.attribute),
            (PAGE - 4096, 2, 0xf)
        );
        assert!(couverture(&r, 48, 1, PAGE + 4096).is_none());
        assert!(couverture(&r, 48, 1, PAGE + 8192).is_none());
    }

    #[test]
    fn aucune_couverture_ambigue_ni_protegee() {
        let d = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, 0);
        for autre in [d, segment(PAGE, 1, efi::LOADER_DATA, 0)] {
            assert!(couverture(&[d, autre].concat(), 48, 1, PAGE).is_none());
        }
        for a in [efi::MEMORY_RP, efi::MEMORY_RO, efi::MEMORY_RUNTIME] {
            let r = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, a);
            assert!(couverture(&r, 48, 1, PAGE).is_none());
        }
    }

    #[test]
    fn rejeter_carte_incomplete_ou_hors_budget() {
        let d = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, 0);
        for (taille, pas, version) in [
            (0, 48, 1),
            (48, 0, 1),
            (48, 24, 1),
            (48, 48, 2),
            (47, 48, 1),
            (41, 41, 1),
        ] {
            assert!(couverture(&d[..taille], pas, version, PAGE).is_none());
        }
        assert!(couverture(&[0; 264], 264, 1, PAGE).is_none());
        assert!(couverture(&vec![0; BUDGET + 16], 48, 1, PAGE).is_none());
        assert!(couverture(&d[..40], 40, 1, PAGE).is_some());
        assert!(couverture(&d, 48, 1, PAGE + 1).is_none());
        assert!(couverture(&d, 48, 1, u64::MAX - 4095).is_none());
    }

    #[test]
    fn paire_entiere_dans_une_ou_deux_plages() {
        let a = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, 0);
        let b = segment(PAGE + 4096, 1, efi::ACPI_MEMORY_NVS, 0);
        let c = segment(PAGE - 4096, 3, efi::ACPI_MEMORY_NVS, 0);
        assert!(paire(&[a, b].concat(), 48, 1, PAGE));
        assert!(paire(&c, 48, 1, PAGE));
        assert!(!paire(&a, 48, 1, PAGE));
        assert!(!paire(&b, 48, 1, PAGE));
        assert!(!paire(&[c, b].concat(), 48, 1, PAGE));
    }

    #[test]
    fn refuser_aussi_un_voisin_en_debordement() {
        let d = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, 0);
        for (base, n) in [(1, 1), (0, 0), (0, 1 << 52), (u64::MAX - 4095, 1)] {
            let r = [d, segment(base, n, efi::LOADER_DATA, 0)].concat();
            assert!(couverture(&r, 48, 1, PAGE).is_none());
        }
    }
}
