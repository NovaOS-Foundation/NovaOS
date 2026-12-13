// SPDX-License-Identifier: MIT
//! Validation de la carte réellement lue par l'application EFI.
//! Le chargeur suivant peut encore l'altérer. Aucune clé de sortie n'en est déduite.
use super::liaison::{Carte, Plage, BASE, TAILLE};
use r_efi::efi;
use sha2::{Digest, Sha256};

// Même budget de travail que le relais de coopération EFI (65 536 u64).
// Le dépassement interdit l'émission, sans troncature ni essai supplémentaire.
pub const BUDGET: usize = 65536 * 8;

// Les emplacements 0 et 1 désignent toujours la pièce et le témoin.
// Un même descripteur peut recouvrir les deux pages. Conserver alors deux
// fois sa pleine étendue, sans lui substituer celle d'une seule page.
pub struct Observation {
    pub carte: Carte,
    pub plages: [Plage; 2],
}

pub fn observer(brute: &[u8], cle: usize, pas: usize, version: u32) -> Option<Observation> {
    let plages = [
        couverture(brute, pas, version, BASE)?,
        couverture(brute, pas, version, BASE.checked_add(TAILLE as u64)?)?,
    ];
    Some(Observation {
        carte: Carte {
            cle: cle as u64,
            taille: brute.len() as u64,
            pas: pas as u64,
            version,
            empreinte: Sha256::digest(brute).into(),
        },
        plages,
    })
}

// Source des lignes : les lectures d'origine, indépendantes des éventuelles
// altérations du format déposé par le banc. Ni clé ni repère de démarrage.
pub fn tracer(
    sortie: &mut impl core::fmt::Write,
    lectures: &[Observation; 2],
) -> core::fmt::Result {
    for (i, lecture) in lectures.iter().enumerate() {
        let [p, t] = lecture.plages;
        let c = &lecture.carte;
        writeln!(
            sortie,
            "NVS amont lecture={} taille={} pas={} version={} piece={},{},{},{} temoin={},{},{},{}",
            i + 1,
            c.taille,
            c.pas,
            c.version,
            p.genre,
            p.debut,
            p.octets,
            p.attributs,
            t.genre,
            t.debut,
            t.octets,
            t.attributs,
        )?;
    }
    Ok(())
}

fn couverture(carte: &[u8], pas: usize, version: u32, page: u64) -> Option<Plage> {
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
        let octets = d.number_of_pages.checked_mul(4096)?;
        let borne = debut.checked_add(octets)?;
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
            nvs = Some(Plage {
                debut,
                octets,
                genre: d.r#type,
                attributs: d.attribute,
            });
        }
    }
    nvs
}

#[cfg(test)]
pub(super) fn segment(base: u64, pages: u64, genre: u32, attributs: u64) -> [u8; 48] {
    let mut d = [0; 48];
    d[0..4].copy_from_slice(&genre.to_le_bytes());
    d[8..16].copy_from_slice(&base.to_le_bytes());
    d[24..32].copy_from_slice(&pages.to_le_bytes());
    d[32..40].copy_from_slice(&attributs.to_le_bytes());
    d
}

#[cfg(test)]
mod tests {
    use super::*;
    const PAGE: u64 = BASE;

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
            (d.debut, d.octets, d.genre, d.attributs),
            (PAGE - 4096, 8192, efi::ACPI_MEMORY_NVS, 0xf)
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
        let morcelee = observer(&[b, a].concat(), 42, 48, 1).unwrap();
        let commune = observer(&c, 43, 48, 1).unwrap();
        let nvs = |debut, octets| Plage {
            debut,
            octets,
            genre: efi::ACPI_MEMORY_NVS,
            attributs: 0,
        };
        assert_eq!(morcelee.plages, [nvs(PAGE, 4096), nvs(PAGE + 4096, 4096)]);
        assert_eq!(commune.plages, [nvs(PAGE - 4096, 12288); 2]);
        assert!(observer(&a, 42, 48, 1).is_none());
        assert!(observer(&b, 42, 48, 1).is_none());
        for autre in [a, b, segment(PAGE + 4096, 1, efi::LOADER_DATA, 0)] {
            assert!(observer(&[c, autre].concat(), 42, 48, 1).is_none());
        }
    }

    #[test]
    fn instantanes_distincts_sur_tampon_reemploye() {
        let mut tampon = [segment(PAGE - 4096, 4, efi::ACPI_MEMORY_NVS, 15), [0; 48]];
        let avant = observer(&tampon[0], 12, 48, 1).unwrap();
        tampon[0] = segment(PAGE + 4096, 4, efi::ACPI_MEMORY_NVS, 0x1_0000_000f);
        tampon[1] = segment(PAGE - 4096, 2, efi::ACPI_MEMORY_NVS, 8);
        let apres = observer(tampon.as_flattened(), 34, 48, 1).unwrap();
        assert_ne!(avant.carte.empreinte, apres.carte.empreinte);
        assert_eq!((avant.carte.cle, apres.carte.cle), (12, 34));
        let mut texte = String::new();
        tracer(&mut texte, &[avant, apres]).unwrap();
        assert_eq!(texte, concat!(
            "NVS amont lecture=1 taille=48 pas=48 version=1 piece=10,101707776,16384,15 temoin=10,101707776,16384,15\n",
            "NVS amont lecture=2 taille=96 pas=48 version=1 piece=10,101707776,8192,8 temoin=10,101715968,16384,4294967311\n",
        ));
    }

    #[test]
    fn voisin_hors_des_deux_pages_et_pas_etendu() {
        let mut carte = [[0u8; 256]; 2];
        carte[0][..48].copy_from_slice(&segment(PAGE, 2, efi::ACPI_MEMORY_NVS, 15));
        carte[1][..48].copy_from_slice(&segment(PAGE + 8192, 1, efi::LOADER_DATA, 0));
        let a = observer(carte.as_flattened(), 1, 256, 1).unwrap();
        carte[1][..48].copy_from_slice(&segment(PAGE + 8192, 2, efi::LOADER_DATA, 0));
        let b = observer(carte.as_flattened(), 1, 256, 1).unwrap();
        assert_ne!(a.carte.empreinte, b.carte.empreinte);
        assert_eq!(a.plages, b.plages);
        let mut trop_long = [0; 264];
        trop_long[..256].copy_from_slice(&carte[0]);
        assert!(observer(&trop_long, 1, 264, 1).is_none());
    }

    #[test]
    fn le_second_descripteur_doit_lui_aussi_rester_nvs_et_accessible() {
        let nvs = segment(PAGE, 1, efi::ACPI_MEMORY_NVS, 0);
        for (genre, attributs) in [
            (efi::LOADER_DATA, 0),
            (efi::ACPI_MEMORY_NVS, efi::MEMORY_RO),
            (efi::ACPI_MEMORY_NVS, efi::MEMORY_RP),
            (efi::ACPI_MEMORY_NVS, efi::MEMORY_RUNTIME),
        ] {
            let mauvais = segment(PAGE + 4096, 1, genre, attributs);
            assert!(observer(&[nvs, mauvais].concat(), 1, 48, 1).is_none());
        }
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
