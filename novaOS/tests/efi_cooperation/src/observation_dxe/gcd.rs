// SPDX-License-Identifier: MIT
//! PI 1.8, EFI_DXE_SERVICES et EFI_GCD_MEMORY_SPACE_DESCRIPTOR, ABI x64.
//! Même GUID, signature, CRC et garde du code que ressources_mmio.h.
//! Consultation locale de GetMemorySpaceDescriptor, sans carte allouée.
use super::*;

const DXE: Guid = Guid::from_fields(
    0x05ad34ba,
    0x6f02,
    0x4214,
    0x95,
    0x2e,
    &[0x4d, 0xa0, 0x39, 0x8e, 0x2b, 0xb9],
);
const DESCRIPTEUR: usize = 56;
const ENTETE: usize = 24;
const MAX_ENTETE: usize = 4096;

#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq, Default)]
struct Brut {
    base: u64,
    octets: u64,
    capacites: u64,
    attributs: u64,
    genre: u32,
    image: Handle,
    appareil: Handle,
}
type Lire = unsafe extern "efiapi" fn(u64, *mut Brut) -> Status;
const _: () = {
    assert!(size_of::<Brut>() == 56 && core::mem::offset_of!(Brut, image) == 40);
    assert!(size_of::<efi::TableHeader>() == ENTETE);
    assert!(DESCRIPTEUR == ENTETE + 4 * size_of::<usize>());
};

// ISO-HDLC, octets du CRC à zéro pendant le calcul, sans modifier la table.
fn crc32(d: &[u8]) -> u32 {
    let mut crc = !0u32;
    for (i, &v) in d.iter().enumerate() {
        if !(16..20).contains(&i) {
            crc ^= u32::from(v);
        }
        for _ in 0..8 {
            crc = (crc >> 1) ^ if crc & 1 == 0 { 0 } else { 0xedb88320 };
        }
    }
    !crc
}

unsafe fn service(m: &Carte<'_>, tables: *const efi::ConfigurationTable, n: usize) -> R<Lire> {
    let taille = n
        .checked_mul(size_of::<efi::ConfigurationTable>())
        .ok_or((15, INCONNU))?;
    exiger(
        taille <= super::super::amont_carte::BUDGET && m.couvre(tables.addr(), taille, false),
        15,
    )?;
    let mut table = None;
    for i in 0..n {
        let c = tables.add(i).read_unaligned();
        if c.vendor_guid == DXE {
            exiger(
                !c.vendor_table.is_null() && table.replace(c.vendor_table).is_none(),
                15,
            )?;
        }
    }
    let table = table.ok_or((15, INCONNU))?;
    let h = m.lire(table.cast::<[u8; ENTETE]>(), 16)?;
    let n = u32::from_le_bytes(h[12..16].try_into().unwrap()) as usize;
    exiger(
        h[..8] == *b"DXE_SERV"
            && h[20..] == [0; 4]
            && (80..=MAX_ENTETE).contains(&n)
            && m.couvre(table.addr(), n, false),
        16,
    )?;
    let octets = slice::from_raw_parts(table.cast::<u8>(), n);
    exiger(crc32(octets).to_le_bytes() == h[16..20], 16)?;
    m.methode(table, DESCRIPTEUR, 17)
}

pub(super) type Detenteurs = [(Handle, Handle); 4];

// Comparer les handles eux-mêmes avant de les classer. Deux producteurs
// inconnus différents donneraient le même code de sortie « autre ».
fn relever(
    o: &mut ObservationDxe,
    pci: Handle,
    racine: Handle,
    mut lire: impl FnMut(u64) -> R<Brut>,
) -> R<Detenteurs> {
    let mut notes = [Brut::default(); 4];
    let borne = o.hote.checked_add(o.octets).ok_or((19, INCONNU))?;
    exiger(o.hote < borne, 19)?;
    let mut nombre = 0;
    for tour in 0..2 {
        let mut p = o.hote;
        let mut i = 0;
        while p < borne {
            let note = notes.get_mut(i).ok_or((20, INCONNU))?;
            let courant = lire(p)?;
            let z = courant
                .base
                .checked_add(courant.octets)
                .ok_or((19, INCONNU))?;
            // Les extrémités du BAR peuvent couper les descripteurs.
            // À l'intérieur, exiger des étendues entières contiguës.
            exiger(
                courant.genre <= 6 && courant.base <= p && z > p && (i == 0 || courant.base == p),
                19,
            )?;
            let suivant = z.min(borne);
            exiger(lire(suivant - 1)? == courant, 21)?;
            if tour == 0 {
                *note = courant;
            } else {
                exiger(*note == courant, 21)?;
            }
            p = suivant;
            i += 1;
        }
        if tour == 0 {
            nombre = i;
        } else {
            exiger(nombre == i, 21)?;
        }
    }
    let role = |h: Handle| {
        if h.is_null() {
            0
        } else if h == pci {
            1
        } else if h == racine {
            2
        } else {
            3
        }
    };
    for (entree, e) in o.gcd.iter_mut().zip(&notes[..nombre]) {
        *entree = Gcd {
            base: e.base,
            octets: e.octets,
            capacites: e.capacites,
            attributs: e.attributs,
            genre: e.genre.into(),
            image: role(e.image),
            appareil: role(e.appareil),
        };
    }
    o.nombre = nombre as u64;
    Ok(notes.map(|e| (e.image, e.appareil)))
}

pub(super) unsafe fn observer(
    st: &SystemTable,
    m: &Carte<'_>,
    cible: &pci::Cible,
    o: &mut ObservationDxe,
) -> R<Detenteurs> {
    let get = service(m, st.configuration_table, st.number_of_table_entries)?;
    relever(o, cible.enfant, cible.racine, |p| {
        let mut d = Brut::default();
        succes(get(p, &mut d), 18)?;
        Ok(d)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn lot() -> ObservationDxe {
        ObservationDxe {
            hote: 0x8000,
            octets: 0x1000,
            ..Default::default()
        }
    }

    #[test]
    fn deux_releves_conservent_aussi_les_extremites_hors_bar() {
        let pci = core::ptr::without_provenance_mut(42);
        let racine = core::ptr::without_provenance_mut(90);
        let mut o = lot();
        let mut appels = Vec::new();
        let proprietaires = relever(&mut o, pci, racine, |p| {
            appels.push(p);
            let d = Brut {
                capacites: 1 << 60,
                attributs: 1 << 62,
                genre: 3,
                image: racine,
                appareil: pci,
                ..Default::default()
            };
            Ok(if p < 0x8800 {
                Brut {
                    base: 0x7000,
                    octets: 0x1800,
                    ..d
                }
            } else {
                Brut {
                    base: 0x8800,
                    octets: 0x4800,
                    ..d
                }
            })
        })
        .unwrap();
        assert_eq!(appels, [0x8000, 0x87ff, 0x8800, 0x8fff].repeat(2));
        assert_eq!(o.nombre, 2);
        assert_eq!(&proprietaires[..2], &[(racine, pci); 2]);
        assert_eq!(&proprietaires[2..], &[(null_mut(), null_mut()); 2]);
        assert_eq!((o.gcd[0].base, o.gcd[1].octets), (0x7000, 0x4800));
        assert_eq!((o.gcd[0].capacites, o.gcd[1].attributs), (1 << 60, 1 << 62));
        assert_eq!((o.gcd[0].image, o.gcd[0].appareil), (2, 1));
    }

    #[test]
    fn pas_de_releve_partiel_sur_defaut_ou_depassement() {
        for (defaut, etape) in [
            (0, 18),
            (1, 19),
            (2, 19),
            (3, 19),
            (4, 20),
            (5, 21),
            (6, 21),
        ] {
            let mut o = lot();
            let mut n = 0;
            let r = relever(&mut o, null_mut(), null_mut(), |p| {
                n += 1;
                let mut d = Brut {
                    base: p & !0x7ff,
                    octets: 0x800,
                    genre: 3,
                    ..Default::default()
                };
                match defaut {
                    0 => return Err((18, 42)),
                    1 => d.octets = u64::MAX,
                    2 if n == 3 => d.base -= 1,
                    3 if n == 3 => d.base += 1,
                    4 => {
                        d.base = p & !255;
                        d.octets = 256;
                    }
                    5 if n == 2 => d.attributs = 8,
                    // Deux handles tous deux classés « autre ».
                    6 => d.image = core::ptr::without_provenance_mut(if n <= 4 { 71 } else { 72 }),
                    _ => {}
                }
                Ok(d)
            });
            assert_eq!(r, Err((etape, if defaut == 0 { 42 } else { INCONNU })));
            assert_eq!(o, lot());
        }
    }

    #[test]
    fn entete_controle_avant_adresse_de_service() {
        assert_eq!(crc32(b"123456789"), 0xcbf43926);
        #[repr(align(4096))]
        struct Donnees {
            t: [u8; 80],
            entrees: [efi::ConfigurationTable; 2],
        }
        let mut data = Donnees {
            t: [0; 80],
            entrees: [efi::ConfigurationTable {
                vendor_guid: DXE,
                vendor_table: null_mut(),
            }; 2],
        };
        for c in &mut data.entrees {
            c.vendor_table = data.t.as_mut_ptr().cast();
        }
        data.t[..8].copy_from_slice(b"DXE_SERV");
        data.t[12..16].copy_from_slice(&80u32.to_le_bytes());
        let addr = data.t.as_ptr().addr();
        data.t[56..64].copy_from_slice(&addr.to_le_bytes());
        let brut = page_test(addr, efi::BOOT_SERVICES_DATA, 0);
        let m = Carte {
            brute: &brut,
            pas: 48,
        };
        let p = data.entrees.as_ptr();
        assert_eq!(unsafe { service(&m, p, 0) }.err(), Some((15, INCONNU)));
        assert_eq!(unsafe { service(&m, p, 2) }.err(), Some((15, INCONNU)));
        assert_eq!(unsafe { service(&m, p, 1) }.err(), Some((16, INCONNU)));
        let crc = crc32(&data.t);
        data.t[16..20].copy_from_slice(&crc.to_le_bytes());
        // L'adresse désigne des données. Le contrôle arrête la lecture
        // sans créer de fonction ni exécuter le contenu.
        assert_eq!(unsafe { service(&m, p, 1) }.err(), Some((17, INCONNU)));
    }
}
